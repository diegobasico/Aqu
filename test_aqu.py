import json
import math
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from aqu.data import example_case
from aqu.plots import fs_figure, settlement_figure
from aqu.report import export_results, settlement_bands
from aqu.safety_factor.youd import youd
from aqu.settlement.ishihara_yoshimine import ishihara_yoshimine, reconsolidation


class AquTests(unittest.TestCase):
    def test_base_unchanged(self) -> None:
        rows = youd(example_case())
        self.assertEqual(len(rows), 20)
        self.assertAlmostEqual(rows[2]['effective'], 39.795, places=6)
        ncs = rows[2]['ncs']
        assert ncs is not None
        self.assertAlmostEqual(ncs, math.sqrt(100/39.795)*5*(70/60)*.8, places=5)
        self.assertAlmostEqual(min(fs for r in rows if (fs := r['fs']) is not None), .2435, delta=.0001)

    def test_reconsolidation_equations(self) -> None:
        x = 7.4
        r = reconsolidation(x, .307)
        self.assertAlmostEqual(r['dr'], math.sqrt(x/46))
        self.assertAlmostEqual(r['gamma_max'], r['gamma_lim'])
        self.assertAlmostEqual(r['strain'], .12*math.exp(-.369*math.sqrt(x)))
        self.assertGreater(reconsolidation(29, 1.19)['strain'], 0)
        self.assertEqual(reconsolidation(29, 2)['strain'], 0)
        with self.assertRaises(ValueError):
            reconsolidation(47, .5)

    def test_exclusions_and_missing(self) -> None:
        data = example_case()
        original = youd(data)
        rows = ishihara_yoshimine(data, original)
        self.assertNotIn('settlement', original[0])
        for i in (0,1,9,10):
            self.assertEqual(rows[i]['settlement'], 0)
        for i in (18,19):
            self.assertIsNone(rows[i]['settlement'])
            self.assertFalse(rows[i]['cumulative_complete'])
        self.assertTrue(rows[17]['cumulative_complete'])
        self.assertAlmostEqual(rows[-1]['cumulative'], .38469, places=5)
        bands = settlement_bands(rows)
        self.assertAlmostEqual(sum(b[2] for b in bands), rows[-1]['cumulative'])
        self.assertEqual(sum(b[3] for b in bands), 2)

    def test_water_split_and_thickness(self) -> None:
        data = example_case()
        data['water'] = .5
        rows = ishihara_yoshimine(data, youd(data))
        self.assertEqual(len(rows), 21)
        self.assertEqual(rows[0]['settlement'], 0)
        self.assertEqual(rows[1]['top'], .5)
        self.assertEqual(rows[1]['ncs'], rows[0]['ncs'])
        self.assertEqual(rows[1]['layer_index'], rows[0]['layer_index'])
        strain = rows[1]['strain']
        assert strain is not None
        self.assertAlmostEqual(rows[1]['settlement'], strain*.5)

    def test_missing_mid_profile_stays_incomplete(self) -> None:
        data = example_case()
        original = youd(data)
        original[3]['fs'] = None
        rows = ishihara_yoshimine(data, original)
        self.assertIsNone(rows[3]['settlement'])
        self.assertFalse(rows[4]['cumulative_complete'])
        self.assertGreater(rows[4]['cumulative'], rows[3]['cumulative'])

    def test_input_independence_and_validation(self) -> None:
        data = example_case()
        data['layers'][0]['n'] = 99
        self.assertEqual(example_case()['layers'][0]['n'], 8)
        data['limite_fs_superior'] = .5
        with self.assertRaises(ValueError):
            youd(data)
        data = example_case()
        data['layers'][1]['top'] = 1.1
        with self.assertRaises(ValueError):
            youd(data)

    def test_exports_and_figures(self) -> None:
        data = example_case()
        fs = youd(data)
        settlement = ishihara_yoshimine(data, fs)
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            export_results(fs, folder/'fs.json')
            export_results(settlement, folder/'s.csv')
            saved = json.loads((folder/'fs.json').read_text(encoding='utf-8'))
            self.assertIsNone(saved[18]['fs'])
            self.assertTrue((folder/'s.csv').is_file())
            figure = fs_figure(fs, lower=data['limite_fs_inferior'], upper=data['limite_fs_superior'], water=data['water'])
            figure.savefig(folder/'fs.png')
            figure = settlement_figure(settlement, water=data['water'])
            figure.savefig(folder/'s.png')
            self.assertGreater((folder/'s.png').stat().st_size, 0)

    def test_observations_and_sources(self) -> None:
        data = example_case()
        fs = youd(data)
        settlements = ishihara_yoshimine(data, fs)
        for row in [*fs, *settlements]:
            self.assertTrue(row['observation'])
            self.assertTrue(row['source'])
        self.assertIn('820', fs[18]['source'])
        self.assertIn('828', fs[11]['source'])
        self.assertIn('CN incierto', fs[19]['warning'])
        self.assertIn('826', fs[17]['source'])
        self.assertIn('Finos', settlements[5]['observation'])
        self.assertIn('FS > 1', settlements[17]['observation'])
        self.assertEqual('Sin FS', settlements[18]['observation'])

    def test_compatibility(self) -> None:
        from aqu.compatibility import selection_error, toggle_error, selection_notices, settlement_pairs
        self.assertIsNone(selection_error(['youd','boulanger-idriss-2014'], ['ishihara-yoshimine']))
        self.assertIsNone(selection_error(['youd','tokimatsu-yoshimi-1983'], ['ishihara-yoshimine']))
        self.assertIsNotNone(selection_error(['tokimatsu-yoshimi-1983'], ['ishihara-yoshimine']))
        self.assertTrue(selection_notices(['youd','tokimatsu-yoshimi-1983'], ['ishihara-yoshimine']))
        self.assertFalse(selection_notices(['youd'], ['ishihara-yoshimine']))
        self.assertEqual(settlement_pairs(['youd','boulanger-idriss-2014','tokimatsu-yoshimi-1983'], ['ishihara-yoshimine','tokimatsu-seed']), [('ishihara-yoshimine','youd'), ('ishihara-yoshimine','boulanger-idriss-2014'), ('tokimatsu-seed','independiente')])
        self.assertIsNone(selection_error(['tokimatsu-yoshimi-1983'], ['tokimatsu-seed']))
        self.assertIsNone(selection_error([], ['tokimatsu-seed']))
        self.assertIsNotNone(toggle_error('fs:youd', {'fs:youd','s:ishihara-yoshimine'}))
        self.assertIsNone(toggle_error('fs:tokimatsu-yoshimi-1983', {'fs:youd','s:ishihara-yoshimine'}))
        self.assertIsNone(toggle_error('s:ishihara-yoshimine', {'fs:youd','s:ishihara-yoshimine'}))

    def test_added_methods(self) -> None:
        from aqu.safety_factor import METHODS
        from aqu.indices import iwasaki_lpi
        from aqu.settlement.tokimatsu_seed import tokimatsu_seed
        data = example_case()
        for name, method in METHODS.items():
            rows = method(data)
            self.assertEqual(len(rows), 20)
            self.assertTrue(any(r['fs'] is not None for r in rows))
            self.assertEqual(rows[9]['state'], 'not_applicable')
            lpi = iwasaki_lpi(rows)[-1]
            self.assertTrue(0 <= lpi['cumulative_min'] <= lpi['cumulative_max'] <= 100)
        ts = tokimatsu_seed(data, [])
        self.assertEqual(ts[5]['state'], 'unknown')
        self.assertTrue(any(r['settlement'] is not None and r['settlement'] > 0 for r in ts))
        with self.assertRaises(ValueError):
            ishihara_yoshimine(data, METHODS['tokimatsu-yoshimi-1983'](data))

    def test_mismatched_profile(self) -> None:
        data = example_case()
        fs = youd(data)
        data['water'] = .5
        with self.assertRaises(ValueError):
            ishihara_yoshimine(data, fs)


    def test_selector_observations(self) -> None:
        from aqu.selector import selector_lines
        options = [('fs:youd', 'youd'), ('fs:tokimatsu-yoshimi-1983', 'tokimatsu-yoshimi-1983'),
                   ('s:ishihara-yoshimine', 'ishihara-yoshimine'), ('s:tokimatsu-seed', 'tokimatsu-seed')]
        default = {'fs:youd', 's:ishihara-yoshimine'}
        lines = selector_lines(options, default, 0)
        self.assertIn('Observaciones', lines)
        self.assertTrue(any('al menos un cálculo de FS' in line for line in lines))
        self.assertFalse(any('normalización SPT distinta' in line for line in lines))
        mixed = selector_lines(options, default | {'fs:tokimatsu-yoshimi-1983'}, 0)
        self.assertIn('Compatibilidad de métodos', mixed)
        self.assertTrue(any('Se omite Tokimatsu y Yoshimi' in line for line in mixed))
        self.assertNotIn('Observaciones', selector_lines(options, {'fs:youd'}, 0))
        self.assertTrue(any('[-]' in line and 'ishihara-yoshimine' in line for line in selector_lines(options, {'fs:tokimatsu-yoshimi-1983'}, 0)))

    def test_public_headers_roundtrip(self):
        from aqu.presentation import HEADERS, internal_headers
        from aqu.report import presentation_rows
        from aqu.safety_factor import METHODS
        from aqu.indices import iwasaki_lpi
        from aqu.memorias import read_csv
        import csv
        data = example_case()
        for fn in METHODS.values():
            fs = fn(data)
            for rows in (fs, iwasaki_lpi(fs)):
                with TemporaryDirectory() as temp:
                    path = Path(temp)/'individual.csv'
                    export_results(rows, path)
                    public = presentation_rows(rows)
                    with path.open(encoding='utf-8-sig') as f:
                        reader = csv.DictReader(f)
                        values = list(reader)
                    self.assertNotIn('layer_index', reader.fieldnames)
                    self.assertNotIn('layer_id', reader.fieldnames)
                    self.assertNotIn('fs', reader.fieldnames)
                    self.assertIn('Factor de seguridad', reader.fieldnames)
                    if 'layer_index' in rows[0]:
                        self.assertIs(type(public[0]['Estrato']), int)
                        self.assertEqual(values[0]['Estrato'], str(rows[0]['layer_index']))
                    restored = read_csv(path)
                    self.assertEqual(float(restored[2]['fs']), rows[2]['fs'])
                    self.assertEqual(restored[2]['top'], str(rows[2]['top']))
        self.assertEqual(internal_headers({'Desde (m)': '1', 'Hasta (m)': '2'}, summary=True), {'top (m)': '1', 'bottom (m)': '2'})
        self.assertEqual(internal_headers({'top': '1', 'fs': '0.7'}), {'top': '1', 'fs': '0.7'})
        for name in ('Estrato', 'layer_id', 'layer_index'):
            self.assertEqual(internal_headers({name: '2'}), {'layer_index': '2'})

    def test_workbook_and_comparison(self) -> None:
        import csv
        from openpyxl import load_workbook
        from aqu.excel import comparison_tables, worksheet_tables, export_workbook
        from aqu.plots import comparison_figure, settlement_comparison_figure
        from aqu.safety_factor import METHODS
        from aqu.indices import iwasaki_lpi
        data = example_case()
        fs = {name: METHODS[name](data) for name in ('youd', 'boulanger-idriss-2014')}
        settlements = {f'ishihara-yoshimine_{name}': ishihara_yoshimine(data, rows) for name, rows in fs.items()}
        lpi = {name: iwasaki_lpi(rows) for name, rows in fs.items()}
        tables = comparison_tables(fs, settlements, lpi)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'resultados.xlsx'
            export_workbook(worksheet_tables(tables, fs, settlements, lpi), path)
            workbook = load_workbook(path)
            self.assertEqual(workbook.sheetnames[:4], ['resumen_fs', 'resumen_asent_parcial', 'resumen_asent_acumulado', 'resumen_lpi'])
            sheet = workbook['fs_youd']
            headers = [cell.value for cell in sheet[4]]
            self.assertIn('Referencia', headers)
            self.assertNotIn('source', headers)
            self.assertIn('Estrato', headers)
            self.assertNotIn('layer_id', headers)
            self.assertIs(type(sheet.cell(5, headers.index('Estrato')+1).value), int)
            self.assertEqual(sheet.cell(5, headers.index('Estrato')+1).number_format, '0')
            from openpyxl.utils import get_column_letter
            for index, header in enumerate(headers, 1):
                self.assertGreaterEqual(sheet.column_dimensions[get_column_letter(index)].width, len(header))
            self.assertIsNone(sheet.cell(23, headers.index('Factor de seguridad') + 1).value)
            self.assertAlmostEqual(sheet.cell(7, headers.index('Factor de seguridad') + 1).value, fs['youd'][2]['fs'])
            self.assertIsNotNone(workbook['resumen_asent_acumulado'].cell(24, 4).comment)
            self.assertEqual(sheet.cell(16, 1).fill.fgColor.rgb[-6:], 'F4EBD8')
            self.assertTrue(all(not isinstance(c.value, bool) for ws in workbook for row in ws for c in row))
            self.assertFalse(any('preliminar' in str(c.value) for c in workbook['resumen_fs'][4]))
            # 11–12 m: Youd tiene advertencia de confinamiento; BI2014 no.
            for name in ('resumen_fs', 'resumen_asent_parcial', 'resumen_asent_acumulado'):
                summary = workbook[name]
                self.assertEqual(summary.cell(16, 4).fill.fgColor.rgb[-6:], 'F4EBD8')
                self.assertIsNone(summary.cell(16, 5).fill.patternType)
                self.assertIsNone(summary.cell(16, 1).fill.patternType)
            summary = workbook['resumen_lpi']
            self.assertIsNone(summary.cell(5, 1).fill.patternType)
            for col in (2, 3):
                self.assertEqual(summary.cell(5, col).fill.fgColor.rgb[-6:], 'F4EBD8')
            self.assertTrue(all(ws.freeze_panes is None and ws['A2'].value and ws['A1'].value is None and ws['A3'].value is None for ws in workbook))
            workbook.close()
            csv_path = Path(tmp) / 'fs.csv'
            export_results(fs['youd'], csv_path)
            with csv_path.open(encoding='utf-8-sig', newline='') as handle:
                self.assertIn('Referencia', next(csv.reader(handle)))
        figure = comparison_figure(fs, water=2, lower=.9, upper=1.1)
        self.assertEqual([line.get_label() for line in figure.axes[0].lines if line.get_label().startswith('FS =')], ['FS = 0.9', 'FS = 1.1'])
        settlement = settlement_comparison_figure(settlements, water=2)
        self.assertEqual(len(settlement.axes), 3)
        self.assertEqual(settlement.axes[1].get_xlabel(), 'Asentamiento parcial (cm)')
        for fig in (figure, settlement):
            for axis in fig.axes:
                self.assertTrue(any(text.get_text() == 'NF = 2.00 m' for text in axis.texts))
                self.assertTrue(all(line.get_marker() in (None, 'None', '', ' ') for line in axis.lines))


    def test_run_generates_lpi_per_fs_and_memory(self) -> None:
        import csv
        import io
        from contextlib import redirect_stdout
        from unittest.mock import patch
        from openpyxl import load_workbook
        from aqu.main import run
        from aqu.indices import iwasaki_lpi
        from aqu.safety_factor import METHODS
        methods = ['youd', 'boulanger-idriss-2014', 'tokimatsu-yoshimi-1983']
        with TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            with patch('aqu.main.generate', side_effect=lambda path: path/'memoria'/'memoria.pdf') as generate:
                folder = run(example_case(), methods, ['ishihara-yoshimine','tokimatsu-seed'], Path(tmp))
                generate.assert_called_once_with(folder)
            for name in methods:
                self.assertTrue((folder/'png'/f'lpi_iwasaki_{name}.png').is_file())
                with (folder/'csv'/f'lpi_iwasaki_{name}.csv').open(encoding='utf-8-sig') as handle:
                    rows = list(csv.DictReader(handle))
                expected = iwasaki_lpi(METHODS[name](example_case()))[-1]
                self.assertAlmostEqual(float(rows[-1]['LPI mínimo acumulado']), expected['cumulative_min'])
                self.assertAlmostEqual(float(rows[-1]['LPI máximo acumulado']), expected['cumulative_max'])
            wb = load_workbook(folder/'excel'/'resultados.xlsx')
            self.assertIn('lpi_youd', wb.sheetnames)
            self.assertIn('lpi_boulanger-idriss-2014', wb.sheetnames)
            self.assertIn('lpi_tokimatsu-yoshimi-1983', wb.sheetnames)
            self.assertEqual({p.stem for p in (folder/'csv').glob('settlement_*.csv')}, {'settlement_ishihara-yoshimine_youd','settlement_ishihara-yoshimine_boulanger-idriss-2014','settlement_tokimatsu-seed_independiente'})
            wb.close()
            log = (folder/'aqu.log').read_text(encoding='utf-8')
            self.assertEqual(log.count('Calculando índice de Iwasaki:'), 3)
            self.assertIn('Corrida completada', log)
            self.assertIn('Se omite Tokimatsu y Yoshimi', log)

    def test_run_settlement_only_has_no_lpi(self) -> None:
        import io
        from contextlib import redirect_stdout
        from unittest.mock import patch
        from aqu.main import run
        with TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            with patch('aqu.main.generate', side_effect=lambda path: path/'memoria'/'memoria.pdf'):
                folder = run(example_case(), [], ['tokimatsu-seed'], Path(tmp))
            self.assertFalse(list((folder/'csv').glob('*lpi*')))


    def test_available_methods_and_vim_navigation(self) -> None:
        import io
        from contextlib import redirect_stdout
        from unittest.mock import patch
        from aqu.safety_factor import METHODS
        from aqu.selector import select_methods
        from aqu.compatibility import DEPENDENCIES
        self.assertEqual(set(METHODS), {'youd', 'boulanger-idriss-2014', 'tokimatsu-yoshimi-1983'})
        self.assertEqual(DEPENDENCIES['ishihara-yoshimine'], {'youd', 'boulanger-idriss-2014'})
        options = [('fs:youd', 'Youd'), ('fs:boulanger-idriss-2014', 'BI2014'), ('fs:tokimatsu-yoshimi-1983', 'TY1983')]
        with redirect_stdout(io.StringIO()), patch('aqu.selector._read_key', side_effect=['j', 'j', 'k', ' ', '\r']):
            self.assertEqual(select_methods(options, {'fs:youd'}), ['fs:youd', 'fs:boulanger-idriss-2014'])

    def test_ts_tabulation(self) -> None:
        from aqu.settlement.tokimatsu_seed_table import chart_strain, TABLE, STRAINS, REFERENCE_P6
        for csr, values in TABLE:
            for n, expected in zip(values, STRAINS, strict=True):
                if n is not None:
                    self.assertAlmostEqual(chart_strain(n, csr), expected / 100)
        self.assertIsNone(chart_strain(20, .6))
        self.assertIsNone(chart_strain(40, .25))
        self.assertIsNone(chart_strain(2, .25))
        self.assertIsNone(chart_strain(3.2, .44))
        # Ejemplos publicados: comparación independiente, sin calibrar con ellos.
        # Solo 2 puntos quedan dentro del dominio. No se certifica el perfil completo.
        # Tabla 3, pág. 871: P1 es un conjunto de contraste, no un dato del motor.
        reference_p1 = ((18.,.185,.3),(17.,.22,1.5),(36.,.24,0.),(60.,.24,0.))
        evaluated = [(n,c,e,chart_strain(n,c)) for n,c,e in reference_p1+REFERENCE_P6]
        numeric = [(n,c,e,v) for n,c,e,v in evaluated if v is not None]
        self.assertEqual(len(numeric), 2)
        for _,_,expected,v in numeric:
            self.assertLess(abs(v*100-expected), .15)  # puntos porcentuales, no error relativo


    def test_ts_completed_regions(self) -> None:
        from aqu.settlement.tokimatsu_seed_table import estimate_strain
        from aqu.settlement.tokimatsu_seed import tokimatsu_seed
        for n,c,e in ((.7,.155,.1),(2.9,.21,.055),(6.8,.215,.032)):
            result = estimate_strain(n,c)
            self.assertIsNotNone(result)
            self.assertAlmostEqual(result[0],e)
        self.assertEqual(estimate_strain(40,.25),(.001,'Cota superior 0.1 %'))
        self.assertIsNone(estimate_strain(60,.24))
        self.assertIsNone(estimate_strain(20,.6))
        self.assertEqual(estimate_strain(20,.12)[1], 'Interpolación fig. 8')
        rows = tokimatsu_seed(example_case(), [])
        self.assertEqual([r['top'] for r in rows if r['settlement'] is None], [4,5,6,7,13,14])
        for row in rows[-2:]:
            self.assertEqual(row['status'], 'Estimado')
            self.assertEqual(row['observation'], 'Cota superior 0.1 %')
            self.assertAlmostEqual(row['settlement'],.001)
        self.assertAlmostEqual(rows[-1]['cumulative']*100,15.590,places=3)
        self.assertFalse(any(r['state']=='preliminary' for r in rows))

    def test_formula_steps_have_references(self) -> None:
        from aqu.memorias.formulas import REFERENCES, STEPS
        self.assertEqual(set(REFERENCES), set(STEPS))
        for steps in STEPS.values():
            self.assertTrue(steps)
            for title, application, reference, equation in steps:
                self.assertTrue(all((title, application, reference, equation)))

    def test_report_numbered_tables_and_figures(self) -> None:
        import re
        from jinja2 import Environment, FileSystemLoader
        from aqu.memorias import ASSETS
        table = dict(title="Resultados", html="<table></table>")
        sections = [dict(title=name, description="Método", reference="Referencia",
                         steps=[dict(title="Ecuación", application="Aplicación", image="formula.svg", reference="Ref")],
                         tables=[table], plots=[dict(path="perfil.png", title="Perfil de resultados — "+name)], orientation="portrait")
                    for name in ("Youd (2001)", "Boulanger e Idriss (2014)")]
        template = Environment(loader=FileSystemLoader(ASSETS)).get_template("memoria.html")
        html = template.render(parameters=[], profile="<table></table>", notation=[], sections=sections,
                               summaries=[table], comparisons=[dict(title="Comparación", path="comparacion.png", orientation="landscape")])
        self.assertEqual(re.findall(r'class="table-caption">Tabla (\d+)\.', html), ["1", "2", "3", "4", "5", "6", "7"])
        self.assertEqual(re.findall(r'<figcaption>Figura (\d+)\.', html), ["1", "2", "3"])
        self.assertIn("Tabla 5. Resultados — Youd (2001)", html)
        self.assertIn("Figura 2. Perfil de resultados — Boulanger e Idriss (2014)", html)
        self.assertIn("Figura 3. Comparación", html)

    def test_general_methodology_and_susceptibility(self):
        from jinja2 import Environment, FileSystemLoader
        from aqu.memorias import ASSETS, methodology_summary, formula_display_width
        from aqu.memorias.formulas import STEPS
        fs = ['youd', 'boulanger-idriss-2014', 'tokimatsu-yoshimi-1983']
        settlements = ['ishihara-yoshimine', 'tokimatsu-seed']
        summary = methodology_summary(fs, settlements)
        self.assertEqual(len(summary['pairs']), 3)
        self.assertTrue(summary['notices'])
        self.assertTrue(all('Tokimatsu y Yoshimi' not in f for _, f in summary['pairs']))
        template = Environment(loader=FileSystemLoader(ASSETS)).get_template('memoria.html')
        html = template.render(methodology=summary, parameters=[], profile='', notation=[], sections=[], summaries=[], comparisons=[], exclusions=[dict(method='Test', intervals='9–10', status='Excluido', reason='CL', reference='Referencia')])
        self.assertLess(html.index('1.4. Métodos'), html.index('1.5. Susceptibilidad'))
        self.assertLess(html.index('Se omite Tokimatsu y Yoshimi'), html.index('1.5. Susceptibilidad'))
        self.assertIn('1.6. Notación', html)
        self.assertIn('Justificación de intervalos excluidos o sin estimación por método', html)
        self.assertNotIn('Evidencia de laboratorio', html)
        self.assertNotIn('Aqu', html)
        for steps in STEPS.values():
            for *_, f in steps:
                self.assertGreater(formula_display_width(f), 0)
        only_ts = methodology_summary([], ['tokimatsu-seed'])
        self.assertFalse(only_ts['notices'])
        self.assertEqual(only_ts['pairs'], [('Tokimatsu y Seed (1987)', 'Cálculo independiente del FS')])

    def test_susceptibility_exclusions(self):
        from aqu.memorias.susceptibility import applicability_rows
        from aqu.memorias import read_csv
        from aqu.report import export_results
        from aqu.settlement.tokimatsu_seed import tokimatsu_seed
        data = example_case()
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/'settlement_tokimatsu-seed_independiente.csv'
            export_results(tokimatsu_seed(data, []), path)
            rows = applicability_rows('Tokimatsu y Seed', 'tokimatsu-seed', read_csv(path))
            self.assertTrue(any('FC > 5' in r['reason'] and '4–5' in r['intervals'] and r['status']=='Sin estimar' for r in rows))
            self.assertTrue(any('Boulanger e Idriss (2006)' in r['reference'] and '9–10' in r['intervals'] for r in rows))
            self.assertTrue(any('no saturado' in r['reason'] and '0–1' in r['intervals'] for r in rows))

    def test_comparison_cell_shading_html(self) -> None:
        from aqu.memorias import table_html, fields
        rows = [{'z': 11, 'a': .243, 'b': .279, 'c': None,
                 '_preliminary_columns': {'a', 'c'}, 'state': 'preliminary'}]
        html = table_html(rows, fields('z', 'a', 'b', 'c'), summary=True)
        self.assertIn('<tr><td>11.000</td><td class="preliminary-cell">0.243</td><td>0.279</td><td>—</td></tr>', html)
        self.assertNotIn('<tr class="preliminary">', html)
        self.assertIn('<tr class="preliminary">', table_html(rows, fields('z', 'a', 'b')))

if __name__ == '__main__':
    unittest.main()

import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch
from aqu.data import example_case
from aqu.gui.inputs import COLUMNS, build_input, paste_cells, parse_cell
from aqu.main import run


class GUIInputTests(unittest.TestCase):
    def setUp(self):
        self.case = example_case()
        self.rows = [[layer.get(key) for key,_ in COLUMNS] for layer in self.case['layers']]

    def test_example_roundtrip(self):
        self.assertEqual(build_input(self.case, self.rows), self.case)

    def test_excel_paste_expands(self):
        rows = paste_cells([],0,0,'0\t1\tsp\t8\t3\t17,5\t19\r\n1\t2\tSM\t9\t8\t18\t20\r\n')
        data = build_input(self.case, rows)
        self.assertEqual(len(data['layers']), 2)
        self.assertEqual(data['layers'][0]['gamma_nat'],17.5)
        self.assertEqual(data['layers'][0]['soil'],'SP')
        self.assertIsInstance(data['layers'][0]['n'],float)

    def test_invalid_paste_atomic(self):
        before = [r.copy() for r in self.rows]
        with self.assertRaises(ValueError):
            paste_cells(self.rows,0,2,'CL\t12\nincorrecto\t5')
        self.assertEqual(self.rows,before)

    def test_invalid_inputs(self):
        for col,value in [(0,'NaN'),(2,'CH'),(4,'120'),(5,'0'),(3,'-1')]:
            with self.subTest(col=col,value=value), self.assertRaises(ValueError):
                parse_cell(col,value)
        self.rows[1][0] = 1.5
        with self.assertRaises(ValueError):
            build_input(self.case,self.rows)

    def test_missing_value(self):
        self.rows[0][3] = None
        with self.assertRaisesRegex(ValueError,'Fila 1'):
            build_input(self.case,self.rows)

    def test_sucs_normalization(self):
        for value in ('sp - sm', 'Sp.SM', 'sp/sm', 'SP–SM', 's p s m'):
            self.assertEqual(parse_cell(2,value),'SP-SM')
        with self.assertRaises(ValueError): parse_cell(2,'CH')

    def test_equipment_and_advanced_options(self):
        from aqu.safety_factor import METHODS
        from aqu.parameters import equipment_factors, fs_criteria
        base=build_input(self.case,self.rows)
        self.assertEqual(equipment_factors(base,2.5),(1.,.8,1.))
        self.case['spt_options'].update(borehole_mm=150,liner=False,cs_unlined=1.2,rod_mode='fixed',rod_value=8.)
        data=build_input(self.case,self.rows)
        self.assertEqual(equipment_factors(data,2.5),(1.05,.95,1.2))
        for name in ('youd','boulanger-idriss-2014'):
            row=METHODS[name](data)[2]
            self.assertAlmostEqual(row['n60'],5*(70/60)*1.05*.95*1.2)
        self.assertEqual(METHODS['tokimatsu-yoshimi-1983'](data),METHODS['tokimatsu-yoshimi-1983'](base))
        base['advanced'].update(youd_ksigma=.8,kalpha=.9)
        row=METHODS['youd'](base)[2]
        self.assertAlmostEqual(row['crr'],row['crr75']*row['msf']*.8*.9)
        base['advanced']['bi_ksigma']=.7
        row=METHODS['boulanger-idriss-2014'](base)[2]
        self.assertAlmostEqual(row['crr'],row['crr75']*row['msf']*.7*.9)
        self.assertEqual(fs_criteria(base)[1][0],'1.000 < FS ≤ 1.200')
        self.case['spt_options']['borehole_mm']=120
        with self.assertRaises(ValueError): build_input(self.case,self.rows)

    def test_display_and_metadata(self):
        from aqu.gui.exports import display_value
        self.assertEqual(display_value('0.123456789'),'0.123')
        self.assertEqual(display_value(1),'1.000')
        self.assertEqual(display_value('1', 'Estrato'), '1')
        self.assertEqual(display_value('1', 'layer_id'), '1')
        self.assertEqual(display_value('1.0', 'Estrato'), '1')
        self.assertEqual(display_value('SP-SM'),'SP-SM')
        self.case['project']={'name':'Proyecto A','engineer':'Profesional','date':'2026-12-10'}
        self.assertEqual(build_input(self.case,self.rows)['project'],self.case['project'])

    def test_obsolete_project_metadata_ignored(self):
        self.case['project']['susceptibility_note'] = 'Texto anterior'
        self.assertEqual(set(build_input(self.case, self.rows)['project']), {'name', 'engineer', 'date'})

    def test_gui_run_defers_pdf(self):
        with TemporaryDirectory() as tmp, redirect_stdout(StringIO()), patch('aqu.main.generate') as generate:
            events = []
            folder = run(self.case,['youd'],['ishihara-yoshimine'],Path(tmp),generate_memory=False, progress=lambda p,m: events.append((p,m)))
            self.assertEqual(events[0][0], 0)
            self.assertEqual(events[-1][0], 100)
            self.assertEqual([p for p,_ in events], sorted(p for p,_ in events))
            self.assertTrue(any('LPI' in m for _,m in events))
            self.assertTrue((folder/'png/lpi_iwasaki_youd.png').is_file())
            self.assertTrue((folder/'png/lpi_iwasaki.png').is_file())
            generate.assert_not_called()
            self.assertTrue((folder/'entrada.json').is_file())
            self.assertTrue((folder/'excel/resultados.xlsx').is_file())
            self.assertTrue((folder/'png/fs_youd.png').is_file())
            self.assertTrue((folder/'png/fs_youd.pdf').is_file())
            self.assertTrue((folder/'png/diagnostico_youd.png').is_file())
            from PIL import Image
            with Image.open(folder/'png/fs_youd.png') as image:
                self.assertAlmostEqual(image.info['dpi'][0],600,places=0)
            from aqu.gui.exports import export_table
            import csv
            source=folder/'csv/fs_youd.csv'
            with source.open(encoding='utf-8-sig') as f:
                reader=csv.reader(f); headers=next(reader); rows=list(reader)
            destination=Path(tmp)/'tabla.xlsx'
            export_table(source,destination,'FS',headers,rows,set())
            from openpyxl import load_workbook
            wb=load_workbook(destination); self.assertAlmostEqual(wb.active.cell(7,headers.index('Factor de seguridad')+1).value,float(rows[2][headers.index('Factor de seguridad')]),places=14); self.assertIsNone(wb.active.freeze_panes); self.assertIn('Youd',wb.active['A2'].value); self.assertEqual(wb.active['A4'].value,headers[0]); wb.close()
            export_table(source,Path(tmp)/'tabla.csv','FS',headers,rows,set())
            self.assertEqual(source.read_bytes(),(Path(tmp)/'tabla.csv').read_bytes())
            export_table(source,Path(tmp)/'tabla.pdf','FS',headers,rows,set())
            self.assertTrue((Path(tmp)/'tabla.pdf').is_file())
            self.assertTrue((folder/'csv/resumen_asent_parcial.csv').is_file())
            self.assertFalse((folder/'memoria').exists())


if __name__ == '__main__':
    unittest.main()

"""Pruebas de integridad de recursos y presentación después de la limpieza."""
import unittest
from contextlib import redirect_stdout
from io import StringIO
from importlib.metadata import version, PackageNotFoundError
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from alf.data import example_case
from alf.gui.inputs import COLUMNS, build_input, paste_cells
from alf.memorias import FORMULA_CACHE, formula_cache_key, render_formulas
from alf.memorias.formulas import STEPS
from alf.excel import worksheet_name
from alf.gui.exports import validate_export_destination, export_table
from alf.main import main


class CleanupTests(unittest.TestCase):
    def test_static_formulas_complete(self):
        formulas = list(dict.fromkeys(f for steps in STEPS.values() for _, _, _, f in steps))
        expected = {formula_cache_key(f) + '.svg' for f in formulas}
        self.assertEqual(expected, {p.name for p in FORMULA_CACHE.glob('*.svg')})
        with TemporaryDirectory() as tmp, patch('subprocess.run', side_effect=AssertionError('Compilación no permitida')):
            paths = render_formulas(formulas, Path(tmp))
            self.assertEqual(set(paths), set(formulas))
            for formula, relative in paths.items():
                self.assertEqual((Path(tmp) / Path(relative).name).read_bytes(),
                                 (FORMULA_CACHE / (formula_cache_key(formula) + '.svg')).read_bytes())

    def test_seven_active_spt_columns(self):
        self.assertEqual([key for key, _ in COLUMNS], ['top','bottom','soil','n','fc','gamma_nat','gamma_sat'])
        data = example_case()
        rows = [[layer[k] for k, _ in COLUMNS] for layer in data['layers']]
        self.assertEqual(build_input(data, rows)['layers'], data['layers'])
        with self.assertRaises(ValueError):
            paste_cells(rows, 0, len(COLUMNS), '1')

    def test_temporary_cli_workspace(self):
        with patch('sys.argv', ['alf']), patch('sys.stdin.isatty', return_value=False), patch('alf.main.run') as run, redirect_stdout(StringIO()):
            def fake_run(data, fs, settlements, root, **kwargs):
                self.assertTrue(root.is_dir())
                (root/'result.csv').write_text('data')
                self.assertFalse(kwargs['generate_memory'])
                return root
            run.side_effect = fake_run
            main()
            root = run.call_args.args[3]
            self.assertFalse(root.exists())

    def test_cli_explicit_destination(self):
        with TemporaryDirectory() as tmp, patch('sys.argv', ['alf', tmp]), patch('sys.stdin.isatty', return_value=False), patch('alf.main.run') as run:
            main()
            self.assertEqual(run.call_args.args[3], Path(tmp))
            self.assertNotIn('generate_memory', run.call_args.kwargs)

    def test_export_survives_temporary_workspace(self):
        with TemporaryDirectory() as destination, TemporaryDirectory() as session:
            root = Path(session)
            with TemporaryDirectory(dir=root) as workspace:
                source = Path(workspace)/'tabla.csv'
                source.write_text('Estrato,FS\n1,0.243456789\n')
                target = validate_export_destination(Path(destination)/source.name, root)
                with self.assertRaises(ValueError):
                    validate_export_destination(source, root)
                with self.assertRaises(ValueError):
                    validate_export_destination(root/'other'/'tabla.csv', root)
                export_table(source, target, 'Tabla', [], [], set())
            self.assertFalse(source.exists())
            self.assertEqual(target.read_text(), 'Estrato,FS\n1,0.243456789\n')

    def test_qt_native_modules_import(self):
        try:
            version('PySide6-Essentials')
        except PackageNotFoundError:
            self.skipTest('Qt no está instalado en el entorno de pruebas')
        # Si Essentials está instalado pero una DLL falta, la prueba debe fallar.
        from PySide6 import QtCore, QtGui, QtWidgets, QtSvg
        self.assertTrue(QtCore.qVersion())
        self.assertTrue(QtGui.QPixmap and QtWidgets.QApplication and QtSvg.QSvgRenderer)

    def test_shared_worksheet_names(self):
        self.assertEqual(worksheet_name('settlement_ishihara-yoshimine_boulanger-idriss-2014'), 'asent_iy_bi2014')
        self.assertEqual(worksheet_name('settlement_tokimatsu-seed_independiente'), 'asent_ts_ind')
        self.assertEqual(worksheet_name('lpi_iwasaki_youd'), 'lpi_youd')


if __name__ == '__main__':
    unittest.main()

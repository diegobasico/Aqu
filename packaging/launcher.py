"""Punto de entrada del ejecutable Windows y prueba integral del bundle."""
import csv
import json
import logging
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import traceback


def local_dir():
    return Path(os.environ.get('LOCALAPPDATA') or Path.home() / 'AppData' / 'Local') / 'ALF'


def self_test(report: Path) -> int:
    report.parent.mkdir(parents=True, exist_ok=True)
    result = {'ok': False}
    try:
        from PySide6.QtWidgets import QApplication
        from PySide6.QtGui import QPixmap
        from alf import __version__
        from alf.gui.window import MainWindow, ResultsWindow, configure_application
        from alf.main import run
        from alf.data import example_case
        from alf.memorias import generate
        from alf.gui.exports import export_table
        from openpyxl import load_workbook
        app = QApplication(['ALF self-test'])
        configure_application(app)
        if __version__ == 'desarrollo' or app.applicationVersion() != __version__ or app.windowIcon().isNull():
            raise RuntimeError('No se incluyeron correctamente los metadatos o el icono de ALF.')
        with TemporaryDirectory(prefix='ALF-smoke-', ignore_cleanup_errors=True) as session:
            session_root = Path(session)
            window = MainWindow(session_root)
            workspace = TemporaryDirectory(prefix='corrida-', dir=session_root, ignore_cleanup_errors=True)
            try:
                root = Path(workspace.name)
                folder = run(example_case(), ['youd'], ['ishihara-yoshimine', 'tokimatsu-seed'], root, generate_memory=False)
                results = ResultsWindow(folder, workspace, window)
                image = QPixmap(str(folder / 'png' / 'fs_youd.png'))
                if image.isNull():
                    raise RuntimeError('Qt no puede cargar el PNG.')
                pdf = generate(folder)
                if not pdf.read_bytes().startswith(b'%PDF-'):
                    raise RuntimeError('Memoria PDF inválida.')
                source = folder / 'csv' / 'fs_youd.csv'
                with source.open(encoding='utf-8-sig', newline='') as fh:
                    rows = list(csv.reader(fh))
                table = folder / 'tabla_prueba.pdf'
                export_table(source, table, 'Prueba de exportación', rows[0], rows[1:], set())
                if not table.read_bytes().startswith(b'%PDF-'):
                    raise RuntimeError('Tabla PDF inválida.')
                wb = load_workbook(folder / 'excel' / 'resultados.xlsx', read_only=True)
                try:
                    if not wb.sheetnames:
                        raise RuntimeError('Excel inválido.')
                    result.update(version=__version__, sheets=wb.sheetnames, memory_bytes=pdf.stat().st_size,
                                  image_size=[image.width(), image.height()], qt_platform=app.platformName())
                finally:
                    wb.close()
                results.close()
                if root.exists():
                    raise RuntimeError('El directorio temporal no fue eliminado al cerrar resultados.')
                window.close()
            finally:
                workspace.cleanup()
        result['ok'] = True
    except Exception:
        result['error'] = traceback.format_exc()
    report.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    return 0 if result['ok'] else 1


def main():
    local = local_dir()
    local.mkdir(parents=True, exist_ok=True)
    # Los ejecutables windowed no disponen de stdout/stderr.
    # Rotar un único registro para no acumular archivos por corrida.
    log = local / 'startup.log'
    if sys.stdout is None or sys.stderr is None:
        stream = log.open('w', encoding='utf-8', buffering=1)
        if sys.stdout is None: sys.stdout = stream
        if sys.stderr is None: sys.stderr = stream
    logging.basicConfig(stream=sys.stderr, level=logging.WARNING)
    if len(sys.argv) == 3 and sys.argv[1] == '--self-test':
        return self_test(Path(sys.argv[2]).resolve())
    try:
        from alf.gui import main as launch
        launch()
    except Exception:
        logging.exception('Error de inicio de ALF')
        try:
            from PySide6.QtWidgets import QApplication, QMessageBox
            app = QApplication.instance() or QApplication([])
            QMessageBox.critical(None, 'ALF', f'No se pudo iniciar ALF. Consulte {log}.')
        except Exception:
            pass
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

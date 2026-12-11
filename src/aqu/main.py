import logging
from datetime import datetime
from collections.abc import Sequence
from pathlib import Path
import sys
import json
from tempfile import TemporaryDirectory

from .data import example_case
from .parameters import project_info
from .progress import ProgressCallback, notify
from .presentation import method_label
from .models import AnalysisInput, FSResult, SettlementResult
from .plots import (plot_fs, plot_settlement, comparison_figure, settlement_comparison_figure, lpi_figure, save_figure, diagnostic_figure)
from .report import export_results, print_fs, print_settlement
from .excel import export_workbook, comparison_tables, worksheet_tables
from .safety_factor import METHODS as FS_METHODS
from .indices import LPIResult, iwasaki_lpi
from .settlement import METHODS as SETTLEMENT_METHODS
from .selector import select_methods
from .memorias import generate
from .compatibility import selection_error, settlement_pairs, selection_notices

DEFAULT_FS=['youd']
DEFAULT_SETTLEMENT=['ishihara-yoshimine']


def run(data: AnalysisInput, fs_methods: list[str], settlement_methods: list[str], output: Path, *, generate_memory: bool = True, progress: ProgressCallback | None = None) -> Path:
    """Motor de corrida reutilizable desde GUI; no lee el terminal."""
    if 'project' in data:
        data = {**data, 'project': project_info(data)}
    fs_methods = list(dict.fromkeys(fs_methods))
    settlement_methods = list(dict.fromkeys(settlement_methods))
    if not fs_methods and not settlement_methods:
        raise ValueError('Seleccione al menos un método')
    if error := selection_error(fs_methods, settlement_methods):
        raise ValueError(error)
    folder=output/datetime.now().strftime('resultados_%Y%m%d_%H%M%S_%f')
    folder.mkdir(parents=True,exist_ok=False)
    logger = logging.Logger('aqu.run', level=logging.INFO)
    formatter = logging.Formatter('%(asctime)s | %(levelname)s | %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
    handler = logging.FileHandler(folder / 'aqu.log', encoding='utf-8')
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    try:
        logger.info('Inicio de corrida: FS=%s; asentamientos=%s', fs_methods, settlement_methods)
        logger.info('Entrada: Mw=%s; PGA=%s g; NF=%.2f m', data['mw'], data['pga'], data['water'])
        _execute(data, fs_methods, settlement_methods, folder, logger, generate_memory=generate_memory, progress=progress)
        logger.info('Corrida completada')
        notify(progress, 100, 'Análisis completado')
        print(f'\nResultados: {folder}\nRegistro: {folder / "aqu.log"}')
        return folder
    except BaseException:
        logger.exception('Corrida interrumpida')
        print(f'Corrida incompleta. Consulte {folder / "aqu.log"}', file=sys.stderr)
        raise
    finally:
        handler.close()
        logger.removeHandler(handler)


def _execute(data: AnalysisInput, fs_methods: list[str], settlement_methods: list[str], folder: Path, logger: logging.Logger, *, generate_memory: bool = True, progress: ProgressCallback | None = None) -> None:
    # Cada paso representa trabajo completado, no tiempo transcurrido.
    pairs = settlement_pairs(fs_methods, settlement_methods)
    pairs_count = len(pairs)
    for notice in selection_notices(fs_methods, settlement_methods):
        logger.warning(notice)
        print(f'Observación: {notice}')
    total = 2 * len(fs_methods) + pairs_count + 3 + int(generate_memory)
    completed = 0

    def stage(message: str) -> None:
        notify(progress, int(100 * completed / total), message)

    def advance() -> None:
        nonlocal completed
        completed += 1

    stage('Preparando corrida')
    csv_dir, excel_dir, png_dir = (folder / name for name in ('csv', 'excel', 'png'))
    for directory in (csv_dir, excel_dir, png_dir):
        directory.mkdir()
    fs_groups: dict[str,list[FSResult]]={}
    settlement_groups: dict[str,list[SettlementResult]]={}
    indices: list[LPIResult] = []
    lpi_groups: dict[str, Sequence[LPIResult]] = {}
    for name in fs_methods:
        stage(f"Calculando FS: {method_label(name)}")
        logger.info("Calculando FS: %s", method_label(name))
        rows=FS_METHODS[name](data)
        fs_groups[name]=rows
        print_fs(rows,data)
        plot_fs(rows,png_dir/f'fs_{name}.png',lower=data['limite_fs_inferior'],upper=data['limite_fs_superior'],water=data['water'])
        save_figure(diagnostic_figure(rows, water=data['water']), png_dir/f'diagnostico_{name}.png')
        export_results(rows,csv_dir/f'fs_{name}.csv')
        advance()
    # Índices complementarios: una evaluación por cada perfil de FS.
    for name, rows in fs_groups.items():
        stage(f"Calculando LPI: {method_label(name)}")
        logger.info("Calculando índice de Iwasaki: %s", method_label(name))
        lpi=iwasaki_lpi(rows)
        indices.extend(lpi)
        lpi_groups[name] = lpi
        export_results(lpi, csv_dir / f"lpi_iwasaki_{name}.csv")
        save_figure(lpi_figure({name: lpi}, water=data['water']), png_dir / f"lpi_iwasaki_{name}.png")
        advance()
        logger.info("LPI %s: %.3f–%.3f", name, lpi[-1]["cumulative_min"], lpi[-1]["cumulative_max"])
        print(f"Índice de potencial de licuefacción (LPI) — Iwasaki et al. (1984): {lpi[-1]['cumulative_min']:.3f}–{lpi[-1]['cumulative_max']:.3f} (FS: {method_label(name)}; intervalo por datos faltantes, no incertidumbre estadística)")
    for name, fs_name in pairs:
        rs = fs_groups[fs_name] if fs_name != 'independiente' else []
        stage(f"Calculando asentamientos: {method_label(name)} | {method_label(fs_name)}")
        logger.info("Calculando asentamientos: %s | FS: %s", method_label(name), method_label(fs_name))
        results=SETTLEMENT_METHODS[name](data,rs)
        key=f'{name}_{fs_name}'
        settlement_groups[key]=results
        print_settlement(results,data)
        plot_settlement(results,png_dir/f'settlement_{key}.png',water=data['water'])
        export_results(results,csv_dir/f'settlement_{key}.csv')
        advance()
    stage('Generando gráficos y tablas comparativas')
    if fs_groups:
        export_results([r for rs in fs_groups.values() for r in rs],csv_dir/'fs_todos.csv')
        export_results(indices,csv_dir/'lpi_iwasaki.csv')
        save_figure(lpi_figure(lpi_groups, water=data['water']), png_dir/'lpi_iwasaki.png')
    if settlement_groups:
        export_results([r for rs in settlement_groups.values() for r in rs],csv_dir/'asentamientos_todos.csv')
    if len(fs_groups)>1:
        save_figure(comparison_figure(fs_groups,water=data['water'],lower=data['limite_fs_inferior'],upper=data['limite_fs_superior']), png_dir/'comparacion_fs.png')
    if len(settlement_groups)>1:
        save_figure(settlement_comparison_figure(settlement_groups,water=data['water']), png_dir/'comparacion_asentamientos.png')
    # CSV general con unión de columnas; method y fs_method identifican cada fila.
    export_results([r for rs in fs_groups.values() for r in rs]+[r for rs in settlement_groups.values() for r in rs]+indices,csv_dir/'resultados_todos.csv')
    summaries = comparison_tables(fs_groups, settlement_groups, lpi_groups)
    for name, table in summaries.items():
        export_results(table, csv_dir / f'{name}.csv')
    advance()
    stage('Generando libro de Excel')
    export_workbook(worksheet_tables(summaries, fs_groups, settlement_groups, lpi_groups),
                    excel_dir / 'resultados.xlsx')
    advance()
    stage('Guardando entradas y registro')
    (folder/'entrada.json').write_text(json.dumps({'data':data,'fs':fs_methods,'settlement':settlement_methods},ensure_ascii=False,indent=2),encoding='utf-8')
    logger.info('Tablas y gráficos exportados')
    for name, rows in [*fs_groups.items(), *settlement_groups.items()]:
        for row in rows:
            if row.get('warning'):
                logger.warning('%s | %.2f–%.2f m | %s', name, row['top'], row['bottom'], row['warning'])
    advance()
    if generate_memory:
        stage('Generando memoria de cálculo')
        logger.info('Generando memoria de cálculo (SVG, HTML y PDF)')
        print('\nGenerando memoria de cálculo...', flush=True)
        if progress is None:
            pdf = generate(folder)
        else:
            pdf = generate(folder, progress=lambda p, msg: notify(
                progress, int(100 * (completed + p / 100) / total), msg))
        advance()
        logger.info('Memoria generada: %s', pdf)
        print(f'\nMemoria: {pdf}')


def main() -> None:
    if len(sys.argv) > 2 or (len(sys.argv) == 2 and sys.argv[1].startswith('-')):
        raise SystemExit('Uso: uv run aqu [directorio_de_resultados]')
    destination = Path(sys.argv[1]) if len(sys.argv) == 2 else None
    fs = DEFAULT_FS.copy()
    settlements = DEFAULT_SETTLEMENT.copy()
    if sys.stdin.isatty() and sys.stdout.isatty():
        options = [(f'fs:{n}', method_label(n)) for n in FS_METHODS] + [(f's:{n}', method_label(n)) for n in SETTLEMENT_METHODS]
        chosen = select_methods(options, {'fs:youd', 's:ishihara-yoshimine'})
        if not chosen:
            return
        fs = [x[3:] for x in chosen if x.startswith('fs:')]
        settlements = [x[2:] for x in chosen if x.startswith('s:')]
    if destination is not None:
        run(example_case(), fs, settlements, destination)
    else:
        with TemporaryDirectory(prefix='Aqu-cli-') as directory:
            run(example_case(), fs, settlements, Path(directory), generate_memory=False)
        print('Corrida temporal eliminada. Para conservar los archivos y generar la memoria, indique un directorio al ejecutar Aqu.')


if __name__ == '__main__':
    main()

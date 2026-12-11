"""Exportación tabular independiente del motor y de la interfaz."""
from collections.abc import Mapping, Sequence
from pathlib import Path

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .models import FSResult, SettlementResult
from .report import presentation_rows
from .presentation import method_label, preliminary, notes_for, GENERAL_NOTE, NOTES, column_label
from .indices import LPIResult


type Table = Sequence[Mapping[str, object]]


def comparison_tables(
    fs_groups: Mapping[str, Sequence[FSResult]],
    settlement_groups: Mapping[str, Sequence[SettlementResult]],
    lpi_groups: Mapping[str, Sequence[LPIResult]],
) -> dict[str, Table]:
    """Comparaciones por intervalo, sin sustituir datos ausentes por cero."""
    tables: dict[str, Table] = {}
    fs: dict[tuple[float, float], dict[str, object]] = {}
    for name, rows in fs_groups.items():
        for r in rows:
            a, b = r['top'], r['bottom']
            row = fs.setdefault((a, b), {'top (m)': a, 'bottom (m)': b, 'SUCS': r['soil']})
            row[method_label(name)] = r['fs']
            row[f'{name} preliminar'] = bool(r['warning']) if r['fs'] is not None else None
    if fs:
        tables['resumen_fs'] = [fs[k] for k in sorted(fs)]
    partial: dict[tuple[float, float], dict[str, object]] = {}
    cumulative: dict[tuple[float, float], dict[str, object]] = {}
    for name, rows in settlement_groups.items():
        for r in rows:
            a, b = r['top'], r['bottom']
            for target in (partial, cumulative):
                target.setdefault((a,b), {'top (m)': a, 'bottom (m)': b, 'SUCS': r['soil']})
            value = r['settlement']
            partial[a,b][f'{method_label(name)} (cm)'] = None if value is None else value * 100
            partial[a,b][f'{name} preliminar'] = (r['state'] == 'preliminary') if value is not None else None
            cumulative[a,b][f'{method_label(name)} — conocido (cm)'] = r['cumulative'] * 100
            cumulative[a,b][f'{name} preliminar'] = r['state'] == 'preliminary' or any(p['state'] == 'preliminary' and p['bottom'] <= b for p in rows)
            cumulative[a,b][f'{name} completo'] = r['cumulative_complete']
    if partial:
        tables['resumen_asent_parcial'] = [partial[k] for k in sorted(partial)]
        tables['resumen_asent_acumulado'] = [cumulative[k] for k in sorted(cumulative)]
    if lpi_groups:
        tables['resumen_lpi'] = [
            {'Método FS': name, 'LPI mínimo': rows[-1]['cumulative_min'],
             'LPI máximo': rows[-1]['cumulative_max'], 'LPI preliminar': any(preliminary(r) for r in rows), 'Observación': 'Rango por FS sin estimar' if rows[-1]['cumulative_min'] != rows[-1]['cumulative_max'] else 'Aporte integrado'}
            for name, rows in lpi_groups.items() if rows
        ]
    return tables


def worksheet_tables(
    summaries: Mapping[str, Table],
    fs_groups: Mapping[str, Sequence[FSResult]],
    settlement_groups: Mapping[str, Sequence[SettlementResult]],
    lpi_groups: Mapping[str, Sequence[LPIResult]],
) -> dict[str, Table]:
    tables = dict(summaries)
    tables.update({worksheet_name(f'fs_{name}'): rows for name, rows in fs_groups.items()})
    tables.update({worksheet_name(f'settlement_{name}'): rows for name, rows in settlement_groups.items()})
    tables.update({worksheet_name(f'lpi_iwasaki_{name}'): rows for name, rows in lpi_groups.items()})
    return tables


def worksheet_name(stem):
    if stem.startswith('lpi_iwasaki_'):
        return 'lpi_' + stem.removeprefix('lpi_iwasaki_')
    if stem.startswith('settlement_'):
        method, _, fs = stem.removeprefix('settlement_').partition('_')
        short = {'ishihara-yoshimine': 'iy', 'tokimatsu-seed': 'ts'}.get(method, method)
        fs = {'boulanger-idriss-2014': 'bi2014', 'independiente': 'ind'}.get(fs, fs)
        return f'asent_{short}_{fs}'
    return stem


HEADER_ROW = 4
DATA_ROW = HEADER_ROW + 1


def worksheet_title(name, rows):
    summaries = {'resumen_fs': 'Comparación de factores de seguridad',
                 'resumen_asent_parcial': 'Comparación de asentamientos parciales',
                 'resumen_asent_acumulado': 'Comparación de acumulados conocidos',
                 'resumen_lpi': 'Comparación del índice de potencial de licuefacción (LPI)'}
    if name in summaries:
        return summaries[name]
    if not rows:
        return name
    row = rows[0]
    method = str(row.get('method', ''))
    fs = str(row.get('fs_method', ''))
    if name.startswith('fs_'):
        return 'Resultados del factor de seguridad — ' + method_label(method)
    if name.startswith('asent_'):
        return 'Resultados de reconsolidación — ' + method_label(method + '_' + fs)
    if name.startswith('lpi_'):
        return 'Aportes al índice de potencial de licuefacción — ' + method_label(fs)
    return method_label(method or name)


def export_workbook(tables: Mapping[str, Table], path: Path) -> None:
    """Un libro por corrida; números reales y celdas vacías para None."""
    if not tables:
        raise ValueError('No hay tablas para exportar')
    workbook = Workbook()
    workbook.remove(workbook.worksheets[0])
    # Garantizar los resúmenes al principio incluso si se invoca desde GUI.
    ordered = sorted(tables, key=lambda name: not name.startswith('resumen_'))
    for name in ordered:
        rows = presentation_rows(tables[name])
        headers = list(dict.fromkeys(key for row in rows for key in row))
        sheet = workbook.create_sheet(name[:31])
        sheet.cell(2, 1, worksheet_title(name, tables[name])).font = Font(bold=True, size=12, color='253F59')
        sheet.row_dimensions[2].height = 24
        if len(headers) > 1:
            sheet.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(headers))
        for i, header in enumerate(headers, 1):
            sheet.cell(HEADER_ROW, i, header)
        for row in rows:
            sheet.append([row.get(key) for key in headers])
        sheet.auto_filter.ref = f'A{HEADER_ROW}:{get_column_letter(len(headers))}{sheet.max_row}'
        sheet.sheet_view.showGridLines = False
        for i, header in enumerate(headers, 1):
            cell = sheet.cell(HEADER_ROW,i)
            cell.font = Font(bold=True, color='FFFFFF')
            cell.fill = PatternFill('solid', fgColor='253F59')
            cell.alignment = Alignment(wrap_text=True, vertical='center')
            # Excel usa unidades aproximadas de caracteres, con máximo de 255.
            # Considerar tanto el encabezado como el contenido (incluido el número mostrado).
            def content_width(value):
                if value is None:
                    return 0
                if isinstance(value, float):
                    return max(len(str(value)), len(f'{value:.4f}'))
                return max(map(len, str(value).splitlines()), default=0)
            width = max(len(header), *(content_width(row.get(header)) for row in rows), 9)
            sheet.column_dimensions[get_column_letter(i)].width = min(width + 3, 255)
            for row_index in range(DATA_ROW, sheet.max_row + 1):
                cell = sheet.cell(row_index,i)
                if header == column_label('layer_index') and isinstance(cell.value, int):
                    cell.number_format = '0'
                elif isinstance(cell.value,float):
                    cell.number_format = '0.0000'
                elif isinstance(cell.value,str):
                    cell.alignment = Alignment(wrap_text=True, vertical='center')
        sheet.row_dimensions[HEADER_ROW].height = 48 if name.startswith('resumen_') else 32
        for idx in range(DATA_ROW,sheet.max_row + 1):
            sheet.row_dimensions[idx].height = max(16, min(110, 16 * max((1 + len(str(c.value)) // 42 for c in sheet[idx] if isinstance(c.value,str)), default=1)))
        for idx, original in enumerate(tables[name], DATA_ROW):
            if name.startswith('resumen_'):
                # Cada indicador corresponde exclusivamente a su propia serie.
                marked = set()
                for key, value in original.items():
                    if not key.endswith(' preliminar') or value is not True:
                        continue
                    if key == 'LPI preliminar':
                        marked.update(('LPI mínimo', 'LPI máximo'))
                    else:
                        label = method_label(key.removesuffix(' preliminar'))
                        marked.update((label, f'{label} (cm)', f'{label} — conocido (cm)'))
                for cell in sheet[idx]:
                    if headers[cell.column - 1] in marked and cell.value is not None:
                        cell.fill = PatternFill('solid', fgColor='F4EBD8')
            elif preliminary(original):
                for cell in sheet[idx]:
                    cell.fill = PatternFill('solid', fgColor='F4EBD8')
            # Preservar la advertencia sin columnas booleanas.
            if original.get('cumulative_complete') is False:
                for cell in sheet[idx]:
                    if headers[cell.column-1] == column_label('cumulative'):
                        cell.comment = Comment('Acumulado incompleto: suma de aportes conocidos.', 'Aqu')
            for key, value in original.items():
                if key.endswith(' completo') and value is False:
                    label = f'{method_label(key.removesuffix(" completo"))} — conocido (cm)'
                    if label in headers:
                        sheet.cell(idx, headers.index(label)+1).comment = Comment('Acumulado incompleto.', 'Aqu')
        note = notes_for(tables[name])
        if name.startswith('resumen_'):
            note = GENERAL_NOTE + ' ' + ' '.join(dict.fromkeys(NOTES[k] for k in NOTES if any(k in h for r in tables[name] for h in r if h.endswith((' preliminar', ' completo')))))
        if name == 'resumen_lpi' or name.startswith('lpi_'):
            sheet.oddHeader.center.text = 'LPI\nÍndice de potencial de licuefacción (Liquefaction Potential Index)'
            note = 'LPI: índice de potencial de licuefacción (Liquefaction Potential Index). ' + note + ' Rango por intervalos sin FS, no intervalo estadístico.'
        if name.startswith(('asent_', 'resumen_asent')):
            note += ' Acumulado conocido: suma de aportes disponibles.'
        # Separar símbolo gráfico, significado de datos ausentes y nota técnica.
        # En Excel se conservan celdas vacías en vez de introducir guiones en datos numéricos.
        width = max(2, min(7, len(headers)))
        def footnote(text: str, *, symbol: str | None = None, swatch: bool = False) -> None:
            idx = sheet.max_row + 2 if symbol is not None or swatch else sheet.max_row + 1
            start = 2 if symbol is not None or swatch else 1
            if swatch:
                sheet.cell(idx, 1).fill = PatternFill('solid', fgColor='F4EBD8')
            elif symbol is not None:
                sheet.cell(idx, 1, symbol).alignment = Alignment(horizontal='center', vertical='center')
            if width > start:
                sheet.merge_cells(start_row=idx, start_column=start, end_row=idx, end_column=width)
            cell = sheet.cell(idx, start, text)
            cell.font = Font(color='555555', size=10)
            cell.alignment = Alignment(wrap_text=True, vertical='center')
            sheet.row_dimensions[idx].height = 60 if start == 1 else 28
        footnote('Estimación preliminar' + (' (solo celdas del método afectado).' if name.startswith('resumen_') else '.'), swatch=True)
        footnote('Celda vacía: valor sin estimar o no aplicable; no equivale a cero.', symbol='□')
        footnote(note)
    path.parent.mkdir(parents=True,exist_ok=True)
    workbook.save(path)

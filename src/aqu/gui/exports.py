"""Exportación de vistas; no modifica datos de cálculo ni redondea CSV/XLSX."""
from html import escape
from math import isfinite
from pathlib import Path
import shutil
from ..excel import worksheet_name, HEADER_ROW, DATA_ROW


def validate_export_destination(path: Path, workspace: Path) -> Path:
    """No permitir exportaciones dentro del espacio temporal de la sesión."""
    destination = path.resolve()
    if destination.is_relative_to(workspace.resolve()):
        raise ValueError("El destino pertenece a los archivos temporales de Aqu. Seleccione otra carpeta para conservar la exportación.")
    return destination


def display_value(value, header=None):
    if value is None or value == '':
        return ''
    if isinstance(value, bool):
        return str(value)
    try:
        n = float(value)
        if isfinite(n):
            if header in ('Estrato', 'layer_id', 'layer_index') and n.is_integer():
                return str(int(n))
            return f'{n:.3f}'
    except (ValueError, TypeError):
        pass
    return str(value)


def export_table(source, destination, title, headers, rows, shades):
    suffix = destination.suffix.lower()
    if suffix == '.csv':
        if source.resolve() != destination.resolve():
            shutil.copy2(source, destination)
    elif suffix == '.xlsx':
        # Copiar valores numéricos y formato de la hoja original, sin pasar por el display.
        from copy import copy
        from openpyxl import Workbook, load_workbook
        from openpyxl.utils import get_column_letter
        workbook = load_workbook(source.parent.parent/'excel'/'resultados.xlsx')
        try:
            original = workbook[worksheet_name(source.stem)[:31]]
            out = Workbook(); sheet = out.active; sheet.title = original.title
            # Copiar también títulos, notas, combinaciones de celdas y comentarios.
            for row in original.iter_rows():
                for cell in row:
                    dest = sheet.cell(cell.row, cell.column, cell.value)
                    dest.font=copy(cell.font); dest.fill=copy(cell.fill); dest.alignment=copy(cell.alignment)
                    dest.number_format=cell.number_format; dest.border=copy(cell.border)
                    if cell.comment: dest.comment=copy(cell.comment)
            for merged in original.merged_cells.ranges:
                sheet.merge_cells(str(merged))
            for key, dim in original.column_dimensions.items():
                sheet.column_dimensions[key].width=dim.width
            for idx, dim in original.row_dimensions.items():
                sheet.row_dimensions[idx].height=dim.height
            sheet.sheet_view.showGridLines = False
            sheet.auto_filter.ref=original.auto_filter.ref
            out.save(destination)
        finally:
            workbook.close()
    elif suffix == '.pdf':
        from weasyprint import HTML
        # Dividir tablas anchas en bloques de columnas; repetir las columnas de identificación.
        fixed = min(3, len(headers))
        indices = list(range(len(headers)))
        groups = [indices] if len(headers) <= 10 else [indices[:fixed] + indices[i:i+7] for i in range(fixed,len(headers),7)]
        html = ['<!doctype html><meta charset="utf-8"><style>@page{size:A4 landscape;margin:13mm}body{font:10pt sans-serif;color:#253f59}table{width:100%;border-collapse:collapse;table-layout:fixed;font-size:8pt}th,td{border:1px solid #c5cbd0;padding:3pt;overflow-wrap:anywhere}th{background:#edf0f3}tr{break-inside:avoid}thead{display:table-header-group}.prelim{background:#F4EBD8}section+section{break-before:page}</style>']
        for group in groups:
            html.append('<section><h2>'+escape(title)+'</h2><table><thead><tr>'+''.join('<th>'+escape(headers[c])+'</th>' for c in group)+'</tr></thead><tbody>')
            for r,row in enumerate(rows):
                html.append('<tr>'+''.join('<td'+(' class="prelim"' if (r,c) in shades else '')+'>'+escape(display_value(row[c], headers[c]) or '—')+'</td>' for c in group)+'</tr>')
            html.append('</tbody></table><p>■ Estimación preliminar (sombreado crema). —: valor no disponible o no aplicable.</p></section>')
        HTML(string=''.join(html)).write_pdf(destination)
    else:
        raise ValueError('Formato de tabla no admitido.')
    return destination

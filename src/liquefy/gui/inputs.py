"""Conversión de entradas de interfaz, sin dependencia de Qt."""
import csv
import io
import re
from ..parameters import spt_options, advanced_options, project_info
from collections.abc import Sequence, Mapping
from math import isfinite
from typing import cast
from ..models import AnalysisInput, Layer, Soil
from ..profile import validate_input

COLUMNS = (
    ('top', 'Desde (m)'), ('bottom', 'Hasta (m)'), ('soil', 'SUCS'),
    ('n', 'N-SPT'), ('fc', 'FC (%)'), ('gamma_nat', 'γ nat (kN/m³)'),
    ('gamma_sat', 'γ sat (kN/m³)'), ('d50', 'D50 (mm) — opc.'),
    ('ip', 'IP (%) — opc.'),
)
PARAMETERS = (
    ('mw', 'Magnitud Mw'), ('pga', 'PGA (g)'), ('water', 'Napa freática (m)'),
    ('test_water', 'NF durante el SPT (m)'), ('er', 'Eficiencia energética (%)'),
    ('pa', 'Presión de referencia (kPa)'), ('gamma_w', 'Peso unitario del agua (kN/m³)'),
    ('limite_fs_inferior', 'FS de desencadenamiento'),
    ('limite_fs_superior', 'FS límite de condición marginal'),
)
SOILS = ('SP', 'SW', 'SM', 'SP-SM', 'SW-SM', 'CL')
type Cell = float | str | None


def number(value: object) -> float:
    if isinstance(value, bool):
        raise ValueError('Se requiere un número, no un booleano.')
    try:
        n = float(str(value).strip().replace(',', '.'))
    except (TypeError, ValueError) as exc:
        raise ValueError(f'Número inválido: {value!r}') from exc
    if not isfinite(n):
        raise ValueError('Se requiere un número finito.')
    return n


def parse_cell(col: int, value: object) -> Cell:
    if value is None or not str(value).strip():
        return None  # Se admite un borrador incompleto; no ejecutar así.
    key = COLUMNS[col][0]
    if key == 'soil':
        normalized = re.sub(r'[^A-Z0-9]', '', str(value).upper())
        soil = next((s for s in SOILS if s.replace('-', '') == normalized), None)
        if soil is None:
            raise ValueError(f'SUCS inválido: {value}. Admitidos: {", ".join(SOILS)}')
        return soil
    n = number(value)
    if n < 0 or (key in {'fc', 'ip'} and n > 100):
        raise ValueError(f'{COLUMNS[col][1]}: fuera del rango permitido.')
    if key in {'gamma_nat', 'gamma_sat', 'd50'} and n <= 0:
        raise ValueError(f'{COLUMNS[col][1]} debe ser positivo.')
    return n


def build_input(parameters: Mapping[str, object], rows: Sequence[Sequence[Cell]]) -> AnalysisInput:
    layers: list[Layer] = []
    for i, row in enumerate(rows, 1):
        if len(row) != len(COLUMNS):
            raise ValueError(f'Fila {i}: número incorrecto de columnas.')
        if all(v is None or v == '' for v in row):
            continue
        values = [parse_cell(c, v) for c, v in enumerate(row)]
        for c in range(7):
            if values[c] is None:
                raise ValueError(f'Fila {i}: falta {COLUMNS[c][1]}.')
        layer = Layer(top=number(values[0]), bottom=number(values[1]),
                      soil=cast(Soil, values[2]), n=number(values[3]),
                      fc=number(values[4]), gamma_nat=number(values[5]), gamma_sat=number(values[6]))
        if values[7] is not None:
            layer['d50'] = number(values[7])
        if values[8] is not None:
            layer['ip'] = number(values[8])
        layers.append(layer)
    data = AnalysisInput(layers=layers, mw=number(parameters['mw']), pga=number(parameters['pga']),
                         water=number(parameters['water']), test_water=number(parameters['test_water']),
                         er=number(parameters['er']), pa=number(parameters['pa']), gamma_w=number(parameters['gamma_w']),
                         limite_fs_inferior=number(parameters['limite_fs_inferior']),
                         limite_fs_superior=number(parameters['limite_fs_superior']))
    opts = spt_options(parameters)
    data['spt_options'] = {**opts, **{k: number(opts[k]) for k in ('borehole_mm', 'rod_value', 'cs_unlined')}}
    adv = advanced_options(parameters)
    data['advanced'] = {k: (None if k == 'bi_ksigma' and v in (None, '') else number(v)) for k,v in adv.items()}
    data['project'] = project_info(parameters)
    validate_input(data)
    return data


def paste_cells(rows: Sequence[Sequence[Cell]], top: int, left: int, text: str) -> list[list[Cell]]:
    """Pegado rectangular TSV, transaccional: no modifica los datos de origen."""
    block = list(csv.reader(io.StringIO(text), delimiter='\t'))
    if top < 0 or left < 0 or left >= len(COLUMNS) or any(left+len(r)>len(COLUMNS) for r in block):
        raise ValueError('El bloque excede las columnas del perfil.')
    result = [list(row) for row in rows]
    for r, values in enumerate(block):
        parsed = []
        for c, value in enumerate(values):
            try:
                parsed.append(parse_cell(left+c, value))
            except ValueError as exc:
                raise ValueError(f'Fila {top+r+1}, {COLUMNS[left+c][1]}: {exc}') from exc
        while len(result) <= top+r:
            result.append([None]*len(COLUMNS))
        result[top+r][left:left+len(parsed)] = parsed
    return result

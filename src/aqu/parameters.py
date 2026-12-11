"""Configuración de ensayo y correcciones explícitas (NCEER, tabla 2)."""
from datetime import date
from math import isfinite
from .models import AnalysisInput

SPT_DEFAULTS = dict(borehole_mm=100., liner=True, cs_unlined=1.2, rod_mode='offset', rod_value=1.)
ADVANCED_DEFAULTS = dict(youd_ksigma=1., bi_ksigma=None, kalpha=1.)


def spt_options(data):
    return {**SPT_DEFAULTS, **data.get('spt_options', {})}


def advanced_options(data):
    return {**ADVANCED_DEFAULTS, **data.get('advanced', {})}


def project_info(data):
    defaults = {'name': '', 'engineer': '', 'date': date.today().isoformat()}
    return {key: data.get('project', {}).get(key, value) for key, value in defaults.items()}


def rod_length(data, z_spt):
    opts = spt_options(data)
    return z_spt + opts['rod_value'] if opts['rod_mode'] == 'offset' else opts['rod_value']


def equipment_factors(data, z_spt):
    """CB, CR, CS; solo para procedimientos de normalización NCEER."""
    opts = spt_options(data)
    d = opts['borehole_mm']
    cb = 1. if 65 <= d <= 115 else 1.05 if d == 150 else 1.15 if d == 200 else None
    if cb is None:
        raise ValueError('Diámetro SPT fuera de la tabla 2 de Youd: 65–115, 150 o 200 mm.')
    length = rod_length(data, z_spt)
    if not 0 < length <= 30:
        raise ValueError('Longitud de barras fuera del rango implementado (0–30 m).')
    cr = .75 if length < 3 else .8 if length < 4 else .85 if length < 6 else .95 if length < 10 else 1.
    return cb, cr, 1. if opts['liner'] else opts['cs_unlined']


def validate_options(data: AnalysisInput):
    opts = spt_options(data)
    if opts['rod_mode'] not in ('offset', 'fixed') or type(opts['liner']) is not bool:
        raise ValueError('Configuración SPT inválida.')
    if not all(isinstance(opts[k], (int,float)) and not isinstance(opts[k],bool) and isfinite(opts[k]) for k in ('borehole_mm','rod_value','cs_unlined')):
        raise ValueError('Parámetros SPT no finitos.')
    if opts['rod_value'] < 0 or not 1.1 <= opts['cs_unlined'] <= 1.3:
        raise ValueError('Longitud de barras o CS sin revestimiento inválidos.')
    for layer in data['layers']:
        equipment_factors(data, (layer['top'] + layer['bottom']) / 2)
    for key, v in advanced_options(data).items():
        if key == 'bi_ksigma' and v is None:
            continue
        if not isinstance(v,(float,int)) or isinstance(v,bool) or not isfinite(v) or v <= 0:
            raise ValueError(f'Factor avanzado {key}: debe ser positivo y finito.')
    info = project_info(data)
    if not all(isinstance(info[k],str) for k in ('name','engineer','date')):
        raise ValueError('Datos del proyecto inválidos.')
    date.fromisoformat(info['date'])


def fs_criteria(data):
    lo, hi = (data[k] for k in ('limite_fs_inferior','limite_fs_superior'))
    return [(f'FS ≤ {lo:.3f}', 'Ocurrencia estimada de licuación según el criterio adoptado'),
            (f'{lo:.3f} < FS ≤ {hi:.3f}', 'Condición marginal'),
            (f'FS > {hi:.3f}', 'Sin ocurrencia estimada de licuación para el escenario analizado')]

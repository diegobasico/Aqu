"""Etiquetas y criterios de presentación; no intervienen en el cálculo."""
from collections.abc import Mapping, Sequence

NAMES = {
    'youd': 'Youd et al. (2001)',
    'boulanger-idriss-2014': 'Boulanger e Idriss (2014)',
    'tokimatsu-yoshimi-1983': 'Tokimatsu y Yoshimi (1983)',
    'ishihara-yoshimine': 'Ishihara y Yoshimine (1992)',
    'tokimatsu-seed': 'Tokimatsu y Seed (1987)',
    'iwasaki-1984-lpi': 'Iwasaki et al. (1984)',
    'independiente': 'Independiente',
}
NOTES = {
    'youd': 'Preliminar: confinamiento sin corregir (Kσ = 1) o incertidumbre de las correlaciones con profundidad y esfuerzo efectivo.',
    'boulanger-idriss-2014': 'Preliminar: incertidumbre de la demanda sísmica a grandes profundidades (factor rd).',
    'tokimatsu-yoshimi-1983': 'Preliminar: eficiencia energética japonesa de referencia aproximada (80 %).',
    'tokimatsu-seed': 'Las estimaciones de Tokimatsu y Seed incluyen cotas superiores de 0,1 % donde se indica. Las hipótesis de tabulación y correcciones SPT/rd se describen en la memoria.',
    'ishihara-yoshimine': 'Preliminar: limitaciones heredadas del método de FS.',
    'iwasaki-1984-lpi': 'Preliminar: el índice hereda las limitaciones del FS empleado.',
}
GENERAL_NOTE = 'Preliminar: estimación numérica con limitaciones metodológicas; no es una probabilidad ni un intervalo de confianza.'
MISSING_NOTE = 'Gris: sin cálculo o mecanismo no aplicable. Un valor sin estimar no equivale a cero. Acumulado conocido: suma de aportes disponibles.'


def method_label(key: str) -> str:
    if key in NAMES:
        return NAMES[key]
    method, sep, fs = key.partition('_')
    if sep and method in NAMES:
        return f'{NAMES[method]} — FS: {NAMES.get(fs, fs)}' if fs != 'independiente' else NAMES[method]
    return key


def preliminary(row: Mapping[str, object]) -> bool:
    return (row.get('state') == 'preliminary'
            or (row.get('fs') is not None and 'settlement' not in row and bool(row.get('warning')))
            or row.get('observation') == 'FS preliminar'
            or any(v is True for k, v in row.items() if k.endswith(' preliminar')))


def notes_for(rows: Sequence[Mapping[str, object]]) -> str:
    methods = {str(r.get('method', '')) for r in rows}
    methods |= {str(r.get('fs_method', '')) for r in rows}
    notes = list(dict.fromkeys(NOTES[key] for key in NAMES if key in methods and key in NOTES))
    return '; '.join(n.rstrip('.') for n in notes) + '.' if notes else GENERAL_NOTE

# Etiquetas públicas: las claves del motor y las unidades no cambian.
HEADERS = {
    'layer_index': 'Estrato', 'top': 'Desde (m)', 'bottom': 'Hasta (m)',
    'top (m)': 'Desde (m)', 'bottom (m)': 'Hasta (m)',
    'z': 'Profundidad de cálculo (m)', 'z_spt': 'Profundidad SPT (m)',
    'soil': 'SUCS', 'n': 'N-SPT de campo (golpes)', 'fc': 'FC (%)',
    'sigma': 'σv (kPa)', 'u': 'u (kPa)', 'effective': 'σ′v (kPa)',
    'effective_test': 'σ′v durante SPT (kPa)',
    'method': 'Método', 'fs_method': 'Método FS',
    'ce': 'CE', 'cb': 'CB', 'cr': 'CR', 'cs': 'CS', 'cn': 'CN',
    'n60': 'N60', 'n1': 'N1 / (N1)60', 'ncs': 'Ncs', 'na': 'Na',
    'rd': 'rd', 'csr': 'CSR', 'crr75': 'CRR7.5', 'msf': 'MSF',
    'ksigma': 'Kσ', 'kalpha': 'Kα', 'crr': 'CRR', 'fs': 'Factor de seguridad',
    'csr75': 'CSR7.5', 'dr': 'Dr (decimal)', 'gamma_lim': 'γlim (decimal)',
    'f_alpha': 'Fα', 'gamma_max': 'γmáx (decimal)', 'strain': 'εv (decimal)',
    'settlement': 'ΔS (m)', 'cumulative': 'S conocido (m)',
    'state': 'Código de estado', 'status': 'Estado', 'warning': 'Advertencia',
    'observation': 'Observación', 'source': 'Referencia',
    'lpi_min': 'Aporte mínimo al LPI', 'lpi_max': 'Aporte máximo al LPI',
    'cumulative_min': 'LPI mínimo acumulado', 'cumulative_max': 'LPI máximo acumulado',
    'gamma_nat': 'γnat (kN/m³)', 'gamma_sat': 'γsat (kN/m³)',
    'd50': 'D50 (mm)', 'ip': 'IP (%)',
}


def column_label(key: str) -> str:
    return HEADERS.get(key, key)


def internal_headers(row: Mapping[str, str], *, summary: bool = False) -> dict[str, str]:
    """Recuperar claves originales de CSV nuevos o anteriores para las memorias."""
    if summary:
        inverse = {'Desde (m)': 'top (m)', 'Hasta (m)': 'bottom (m)'}
    else:
        inverse = {v: k for k, v in HEADERS.items() if k not in
                   {'top (m)', 'bottom (m)', 'status', 'observation', 'source'}}
        inverse['Método del índice'] = 'method'
        inverse['layer_id'] = 'layer_index'  # Corridas anteriores.
    return {inverse.get(key, key): value for key, value in row.items()}

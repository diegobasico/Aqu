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

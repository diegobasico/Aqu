"""Índice de potencial de licuación (Iwasaki et al., 1984).
No sustituye el cálculo de FL propio de Iwasaki, que requiere D50.
Tatsuoka et al. (1980), p. 107, ec. 29a, misma integral.
"""
from collections.abc import Sequence
from typing import TypedDict
from ..models import FSResult


class LPIResult(TypedDict):
    method: str
    fs_method: str
    top: float
    bottom: float
    fs: float | None
    lpi_min: float
    lpi_max: float
    cumulative_min: float
    cumulative_max: float
    status: str
    observation: str
    source: str


def iwasaki_lpi(rows: Sequence[FSResult]) -> list[LPIResult]:
    """Integral exacta del peso lineal dentro de cada intervalo de FS constante.
    Sin FS: rango de aporte [0, integral del peso], excepto exclusiones físicas.
    No es un intervalo de confianza; refleja solo tramos no evaluados.
    """
    if not rows:
        raise ValueError('Perfil vacío')
    method = rows[0]['method']
    out: list[LPIResult] = []
    low = high = 0.
    for r in rows:
        a, b = max(0., r['top']), min(20., r['bottom'])
        if b <= a:
            continue
        weight = 10*(b-a)-.25*(b*b-a*a)
        fs = r['fs']
        if fs is not None:
            l = h = max(0., 1-fs)*weight
            status, observation = 'Estimado', 'FS preliminar' if r['warning'] else 'Aporte ponderado'
        elif r['state'] in ('unsaturated','not_applicable'):
            l = h = 0.
            status, observation = 'Excluido', 'Suelo no saturado' if r['state']=='unsaturated' else 'Suelo tipo arcilla'
        else:
            l, h = 0., weight
            status, observation = 'Sin FS', 'Aporte indeterminado'
        low += l
        high += h
        out.append(LPIResult(method='iwasaki-1984-lpi', fs_method=method, top=a, bottom=b, fs=fs,
                             lpi_min=l, lpi_max=h, cumulative_min=low, cumulative_max=high,
                             status=status, observation=observation, source='Iwasaki et al. (1984), pág. 49–50'))
    if rows[-1]['bottom'] < 20:
        a = rows[-1]['bottom']
        h = 100-(10*a-.25*a*a)
        out.append(LPIResult(method='iwasaki-1984-lpi',fs_method=method,top=a,bottom=20.,fs=None,
                            lpi_min=0.,lpi_max=h,cumulative_min=low,cumulative_max=high+h,
                            status='Sin datos',observation='Perfil menor de 20 m',source='Iwasaki et al. (1984), pág. 49–50'))
    return out

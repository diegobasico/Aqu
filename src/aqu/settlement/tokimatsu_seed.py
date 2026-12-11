"""Tokimatsu y Seed (1987), rama saturada, fig. 5 y tabla 1.
Tabulación de contornos y ejemplos publicados; interpolación y cota gráfica.
No representa compactación de suelo seco ni arenas con finos.
"""
from collections.abc import Sequence
from math import sqrt
from ..models import AnalysisInput, FSResult, SettlementResult, SettlementState
from ..profile import discretize
from ..parameters import equipment_factors

from .tokimatsu_seed_table import estimate_strain, interpolate


def tokimatsu_seed(data: AnalysisInput, rows: Sequence[FSResult]) -> list[SettlementResult]:
    """No necesita FS: CSR y N1_60 propios, sin corrección por finos.
    La firma conserva compatibilidad con otros métodos. Se usa la normalización
    instrumental y aproximación rd del procedimiento NCEER (Youd 2001), que
    conserva las magnitudes de entrada de las ecs. 1–2 de TS1987.
    """
    intervals = discretize(data)
    rm = interpolate(data['mw'], ((5.25,1.5),(6.,1.32),(6.75,1.13),(7.5,1.),(8.5,.89)))
    out: list[SettlementResult] = []
    cumulative = 0.
    complete = True
    for i in intervals:
        strain: float | None = None
        settlement: float | None = None
        state: SettlementState
        cb, cr, cs = equipment_factors(data, i['z_spt'])
        n1 = i['n']*data['er']/60*cb*cr*cs*min(1.7,sqrt(data['pa']/i['effective_test']))
        rd = 1-.00765*i['z'] if i['z'] <= 9.15 else 1.174-.0267*i['z']
        csr75 = None if rm is None else .65*data['pga']*i['sigma']/i['effective']*rd/rm
        source = 'Tokimatsu y Seed (1987), págs. 864, 866, 869'
        warning = ''
        if i['soil']=='CL' or not i['saturated']:
            strain=settlement=0.
            state,status,observation='excluded','Excluido','Suelo tipo arcilla' if i['soil']=='CL' else 'Suelo no saturado'
            source = 'Boulanger e Idriss (2006), pág. 1424' if i['soil']=='CL' else 'Tokimatsu y Seed (1987), pág. 862–864'
        elif i['fc'] > 5:
            state,status,observation='unknown','Sin estimar','Arena con finos'
        elif csr75 is None or i['z'] > 23 or (estimate := estimate_strain(n1,csr75)) is None:
            state,status,observation='unknown','Sin estimar','Fuera del ábaco'
        else:
            strain, observation = estimate
            settlement=strain*(i['bottom']-i['top'])
            state,status='estimated','Estimado'
            # Las hipótesis generales se documentan en la memoria, no se
            # convierten en un estado preliminar automático por intervalo.
            if observation == 'Interpolación fig. 5 / tabla 3':
                source = 'Tokimatsu y Seed (1987), págs. 866, 871'
            elif observation != 'Interpolación fig. 5':
                source = 'Tokimatsu y Seed (1987), págs. 866–869'
        if settlement is None:
            complete=False
        else:
            cumulative+=settlement
        out.append(SettlementResult(**i,method='tokimatsu-seed',fs_method='independiente',ncs=None,fs=None,
                   n1=n1,csr75=csr75,dr=None,gamma_lim=None,f_alpha=None,gamma_max=None,strain=strain,
                   settlement=settlement,cumulative=cumulative,cumulative_complete=complete,state=state,
                   status=status,warning=warning,observation=observation,source=source))
    return out

"""Boulanger e Idriss (2014), procedimiento SPT determinístico."""
from math import exp, log, sin, sqrt
from ..models import AnalysisInput, FSResult
from ..profile import discretize
from .common import result
from ..parameters import equipment_factors, advanced_options

# Criterio conservador del código basado en el alcance de casos históricos.
RD_WARNING_DEPTH = 12.0


def normalize(n60: float, fc: float, effective: float, pa: float) -> tuple[float, float, float]:
    """Ecs. 2.9 y 2.12; resolver CN por bisección, sin extrapolar el exponente."""
    dn = exp(1.63 + 9.7/(fc+.01) - (15.7/(fc+.01))**2)
    def residual(cn: float) -> float:
        x = cn*n60+dn
        exponent = .784-.0768*sqrt(min(x, 46.))
        return cn-min(1.7, (pa/effective)**exponent)
    lo, hi = 0., 1.7
    for _ in range(80):
        mid = (lo+hi)/2
        if residual(mid) > 0:
            hi = mid
        else:
            lo = mid
    cn = (lo+hi)/2
    return cn, cn*n60, cn*n60+dn


def boulanger_idriss(data: AnalysisInput) -> list[FSResult]:
    rows: list[FSResult] = []
    mw, pa = data['mw'], data['pa']
    intervals = discretize(data)
    if not 5.5 <= mw <= 8.5 or data['layers'][-1]['bottom'] > 23:
        raise ValueError('Dominio de implementación BI2014: Mw 5.5–8.5, z ≤ 23 m')
    options = advanced_options(data)
    kalpha = options['kalpha']
    method = "boulanger-idriss-2014"
    citation = "Boulanger e Idriss (2014), pág. 17"
    for i in intervals:
        z = i['z']
        ce = data['er']/60
        cb, cr, cs = equipment_factors(data, i['z_spt'])
        n60 = i['n']*ce*cb*cr*cs
        cn, n1, x = normalize(n60, i['fc'], i['effective_test'], pa)
        rd = exp(-1.012-1.126*sin(z/11.73+5.133)+mw*(.106+.118*sin(z/11.28+5.142)))
        csr = .65*data['pga']*i['sigma']/i['effective']*rd
        msf_max = min(2.2, 1.09+(x/31.5)**2)
        msf = 1+(msf_max-1)*(exp(-mw/4)-exp(-7.5/4))/(exp(-5.25/4)-exp(-7.5/4))
        crr75: float | None = None
        crr: float | None = None
        ksigma: float | None = None
        # Pág. 9, §2.2: base SPT hasta ~10–12 m; no es un corte de validez.
        warning = 'Incertidumbre de rd (profundidad)' if z > RD_WARNING_DEPTH else ''
        if i['soil'] != 'CL' and i['saturated'] and x <= 40:
            c_sigma = min(.3, 1/(18.9-2.55*sqrt(min(x,37.))))
            ksigma = min(1.1, 1-c_sigma*log(i['effective']/pa))
            if options['bi_ksigma'] is not None:
                ksigma = options['bi_ksigma']
            if ksigma > 0:
                crr75 = exp(x/14.1+(x/126)**2-(x/23.6)**3+(x/25.4)**4-2.8)
                crr = crr75*msf*ksigma*kalpha
        if x > 40 and i['soil'] != 'CL' and i['saturated']:
            warning = '; '.join(filter(None, [warning, 'Ncs > 40; sin extrapolar']))
        rows.append(result(i, method, data,
                           "Boulanger e Idriss (2014), pág. 9, 17" if z > RD_WARNING_DEPTH else citation,
                           ce=ce, cb=cb, cr=cr, cs=cs, cn=cn, n60=n60, n1=n1,
                           ncs=None if i['soil']=='CL' else x, rd=rd, csr=csr,
                           crr75=crr75, msf=msf, ksigma=ksigma, kalpha=kalpha, crr=crr,
                           reason='Ncs > 40 o Kσ no positivo', warning=warning))
    return rows


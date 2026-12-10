from math import log10, sqrt
from ..models import AnalysisInput, FSResult
from ..profile import discretize
from .common import result


def tokimatsu_yoshimi(data: AnalysisInput) -> list[FSResult]:
    """1983, ecs. 6, 10, 13, 21–23; gamma de referencia 2%.
    Conversión energética a tonbi japonés: referencia ERj≈80%, p. 70.
    Na NO equivale a Ncs de Youd/IB; se conserva en n1 solo N1.
    """
    rows: list[FSResult] = []
    mw = data['mw']
    intervals = discretize(data)
    if not 5.5 <= mw <= 8.5 or data['layers'][-1]['bottom'] > 23:
        raise ValueError('Dominio de implementación TY1983: Mw 5.5–8.5, z ≤ 23 m')
    for i in intervals:
        ce = data['er']/80
        cn = 1.7/(i['effective_test']/98.0665+.7)
        n1 = i['n']*ce*cn
        fc = i['fc']
        dn = 0. if fc <= 5 else 1.0*(fc-5) if fc < 10 else .1*fc+4
        na = n1+dn
        rd = 1-.015*i['z']
        csr = .1*(mw-1)*data['pga']*i['sigma']/i['effective']*rd
        crr = None
        if i['soil'] != 'CL' and i['saturated'] and fc <= 60 and na <= 50 and i['effective_test'] <= 275:
            cs = 94-19*log10(2.)
            dr = 16*sqrt(na)
            crr = .45*.57*(dr/100+(dr/cs)**14)
        rows.append(result(i, 'tokimatsu-yoshimi-1983', data, 'Tokimatsu y Yoshimi (1983), pág. 68–70',
                           ce=ce, cn=cn, n1=n1, na=na, rd=rd, csr=csr, crr=crr,
                           reason='FC, Na o confinamiento fuera de alcance', warning='ERj ≈ 80%'))
    return rows

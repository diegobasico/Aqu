from ..models import AnalysisInput, FSResult, FSState, IntervalResult


def rod_factor(z_spt: float) -> float:
    length = z_spt + 1
    return .75 if length < 3 else .8 if length < 4 else .85 if length < 6 else .95 if length < 10 else 1.


def result(interval: IntervalResult, method: str, data: AnalysisInput, citation: str, *,
           ce: float | None = None, cb: float | None = None, cr: float | None = None,
           cs: float | None = None, cn: float | None = None, n60: float | None = None,
           n1: float | None = None, na: float | None = None, ncs: float | None = None, rd: float | None = None,
           csr: float | None = None, crr75: float | None = None, msf: float | None = None,
           ksigma: float | None = None, kalpha: float | None = None, crr: float | None = None,
           reason: str = 'Fuera del dominio', warning: str = '') -> FSResult:
    fs: float | None = None
    state: FSState
    if interval['soil'] == 'CL':
        state, status, observation = 'not_applicable', 'Excluido', 'Suelo tipo arcilla'
        citation = 'Boulanger e Idriss (2006), pág. 1424'
    elif not interval['saturated']:
        state, status, observation = 'unsaturated', 'Excluido', 'Suelo no saturado'
    elif crr is None or csr is None or csr <= 0:
        state, status, observation = 'out_of_range', 'Sin FS', reason
    else:
        fs = crr / csr
        lower, upper = data['limite_fs_inferior'], data['limite_fs_superior']
        if fs <= lower:
            state, status, observation = 'liquefaction', 'Licuación', f'FS ≤ {lower:g}'
        elif fs <= upper:
            state, status, observation = 'marginal', 'Marginal', f'{lower:g} < FS ≤ {upper:g}'
        else:
            state, status, observation = 'no_triggering', 'No licuación', f'FS > {upper:g}'
    if warning and state not in ('unsaturated', 'not_applicable'):
        observation += '; ' + warning if fs is not None else ''
    return FSResult(**interval, method=method, ce=ce, cb=cb, cr=cr, cs=cs, cn=cn,
                    n60=n60, n1=n1, ncs=ncs, na=na, rd=rd, csr=csr, crr75=crr75,
                    msf=msf, ksigma=ksigma, kalpha=kalpha, crr=crr, fs=fs, state=state,
                    status=status, warning=warning, observation=observation, source=citation)

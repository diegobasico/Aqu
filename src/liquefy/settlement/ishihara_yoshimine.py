from collections.abc import Sequence
from math import exp, isfinite, sqrt

from ..models import (
    AnalysisInput,
    FSResult,
    ReconsolidationResult,
    SettlementResult,
    SettlementState,
)
from ..profile import discretize
from ..compatibility import selection_error


def reconsolidation(ncs: float, fs: float) -> ReconsolidationResult:
    """IY1992 / IB2008, ecs. 87, 90–93, 96. Dr y deformaciones en decimal."""
    if not (isfinite(ncs) and 0 <= ncs <= 46 and isfinite(fs) and fs >= 0):
        raise ValueError("Ncs o FS fuera del dominio de la correlación")
    dr = sqrt(ncs / 46)
    gamma_lim = max(0.0, 1.859 * (1.1 - dr) ** 3)
    x = max(7.0, ncs)
    f_alpha = 0.032 + 0.69 * sqrt(x) - 0.13 * x
    if fs >= 2:
        gamma_max = 0.0
    elif fs <= f_alpha:
        gamma_max = gamma_lim
    else:
        gamma_max = min(gamma_lim, 0.035 * (2 - fs) * (1 - f_alpha) / (fs - f_alpha))
    strain = 1.5 * exp(-0.369 * sqrt(ncs)) * min(0.08, gamma_max)
    return ReconsolidationResult(dr=dr, gamma_lim=gamma_lim, f_alpha=f_alpha,
                                 gamma_max=gamma_max, strain=strain)


def ishihara_yoshimine(
    data: AnalysisInput, rows: Sequence[FSResult]
) -> list[SettlementResult]:
    """Consume FS del mismo escenario; no modifica sus diccionarios.

    Ncs de Youd como equivalente de IB2008 es una aproximación, no una
    calibración conjunta. CL y no saturados: aporte cero solo al mecanismo.
    """
    intervals = discretize(data)
    if len(intervals) != len(rows):
        raise ValueError("Los resultados FS no corresponden al perfil")
    if len({r['method'] for r in rows}) != 1:
        raise ValueError("Se requiere un solo método FS por perfil")
    if error := selection_error({r["method"] for r in rows}, ["ishihara-yoshimine"]):
        raise ValueError(error)
    results: list[SettlementResult] = []
    cumulative = 0.0
    complete = True
    for interval, source in zip(intervals, rows, strict=True):
        if any((interval['top'] != source['top'], interval['bottom'] != source['bottom'],
                interval['soil'] != source['soil'], interval['n'] != source['n'],
                interval['fc'] != source['fc'], interval['effective'] != source['effective'],
                interval['effective_test'] != source['effective_test'],
                interval['saturated'] != source['saturated'])):
            raise ValueError("Los resultados FS no corresponden al perfil")
        fs, ncs = source['fs'], source['ncs']
        dr: float | None = None
        gamma_lim: float | None = None
        f_alpha: float | None = None
        gamma_max: float | None = None
        strain: float | None = None
        settlement: float | None = None
        state: SettlementState
        if interval['soil'] == 'CL' or not interval['saturated']:
            strain = settlement = 0.0
            state, status = 'excluded', 'Excluido'
        elif fs is None or ncs is None or not (isfinite(fs) and fs >= 0 and isfinite(ncs) and 0 <= ncs <= 46):
            state, status = 'unknown', 'No evaluado'
            complete = False
        else:
            values = reconsolidation(ncs, fs)
            dr, gamma_lim = values['dr'], values['gamma_lim']
            f_alpha, gamma_max = values['f_alpha'], values['gamma_max']
            strain_value = values['strain']
            settlement_value = strain_value * (interval['bottom'] - interval['top'])
            strain, settlement = strain_value, settlement_value
            if source['warning']:
                state, status = 'preliminary', 'Preliminar'
            else:
                state, status = 'estimated', 'Estimado'
        observation, citation = describe_settlement(state, source, dr, gamma_max, strain)
        if settlement is not None:
            cumulative += settlement
        results.append(SettlementResult(
            **interval, method='ishihara-yoshimine', fs_method=source['method'],
            fs=fs, ncs=ncs, dr=dr, gamma_lim=gamma_lim, f_alpha=f_alpha,
            gamma_max=gamma_max, strain=strain, settlement=settlement,
            cumulative=cumulative, cumulative_complete=complete,
            state=state, status=status, warning=source['warning'],
            observation=observation, source=citation,
        ))
    return results


def describe_settlement(
    state: SettlementState, fs_row: FSResult, dr: float | None,
    gamma_max: float | None, strain: float | None,
) -> tuple[str, str]:
    if state == "excluded":
        if fs_row["soil"] == "CL":
            return "Suelo tipo arcilla", "Boulanger e Idriss (2006), pág. 1424"
        return "Suelo no saturado", "Ishihara y Yoshimine (1992), pág. 173–174"
    if state == "unknown":
        return "Sin FS" if fs_row["fs"] is None else "Ncs no aplicable", "Ishihara y Yoshimine (1992), pág. 182"
    notes = []
    pages = ["180"]
    fs = fs_row["fs"]
    if fs is not None and fs >= 2:
        notes.append("FS ≥ 2")
        pages.append("181")
    elif fs is not None and fs > 1:
        notes.append("FS > 1; deformación")
    else:
        notes.append("Reconsolidación")
    if fs_row["fc"] > 5:
        notes.append("Finos")
        pages.append("182")
    if (dr is not None and dr < .4) or (gamma_max is not None and 0 < gamma_max < .03):
        notes.append("Datos limitados")
        pages.append("181")
    if fs_row["warning"]:
        notes.append("FS preliminar")
    return "; ".join(notes), "Ishihara y Yoshimine (1992), pág. " + ", ".join(dict.fromkeys(pages))

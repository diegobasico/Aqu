from math import exp, sqrt

from ..models import AnalysisInput, FSResult, FSState
from ..profile import discretize, validate_input


def youd(data: AnalysisInput) -> list[FSResult]:
    """Youd et al. (2001).

    PGA en g, profundidades en m y esfuerzos en kPa.
    Ksigma = Kalpha = 1.
    """

    validate(data)

    mw = data["mw"]
    pga = data["pga"]
    er = data["er"]
    pa = data["pa"]

    lower = data["limite_fs_inferior"]
    upper = data["limite_fs_superior"]

    msf = 10**2.24 / mw**2.56

    rows: list[FSResult] = []

    for interval in discretize(data):
        z = interval["z"]
        z_spt = interval["z_spt"]
        soil = interval["soil"]
        n = interval["n"]
        fc = interval["fc"]

        sigma = interval["sigma"]
        effective = interval["effective"]
        effective_test = interval["effective_test"]

        # Corrección instrumental del SPT.
        length = z_spt + 1

        ce = er / 60
        cb = 1.0
        cs = 1.0

        cr = (
            0.75
            if length < 3
            else 0.80
            if length < 4
            else 0.85
            if length < 6
            else 0.95
            if length < 10
            else 1.0
        )

        n60 = n * ce * cb * cr * cs

        # Corrección por confinamiento.
        cn = min(1.7, sqrt(pa / effective_test))
        n1 = cn * n60

        # Corrección por contenido de finos.
        alpha, beta = (
            (0.0, 1.0)
            if fc <= 5
            else (5.0, 1.2)
            if fc >= 35
            else (
                exp(1.76 - 190 / fc**2),
                0.99 + fc**1.5 / 1000,
            )
        )

        ncs: float | None = None if soil == "CL" else alpha + beta * n1

        # Demanda sísmica.
        rd = 1 - 0.00765 * z if z <= 9.15 else 1.174 - 0.0267 * z

        csr: float = 0.65 * pga * sigma / effective * rd

        crr75: float | None = None
        crr: float | None = None
        fs: float | None = None

        state: FSState
        status: str

        if ncs is None:
            state = "not_applicable"
            status = "Excluido"

        elif not interval["saturated"]:
            state = "unsaturated"
            status = "Excluido"

        elif ncs >= 30:
            state = "out_of_range"
            status = "Sin FS"

        else:
            crr75_value: float = (
                1 / (34 - ncs) + ncs / 135 + 50 / (10 * ncs + 45) ** 2 - 1 / 200
            )

            crr_value: float = crr75_value * msf
            fs_value: float = crr_value / csr

            crr75 = crr75_value
            crr = crr_value
            fs = fs_value

            if fs_value <= lower:
                state = "liquefaction"
                status = "Licuación"

            elif fs_value <= upper:
                state = "marginal"
                status = "Marginal"

            else:
                state = "no_triggering"
                status = "No licuación"

        # La clasificación y sus referencias son independientes del cálculo.
        observation, citation = describe_state(state, lower, upper)
        observations = [observation]
        sources = [citation]
        warnings: list[str] = []

        if z > 15:
            warnings.append("z>15m")
            observations.append("z > 15 m")
            sources.append("818")

        if soil != "CL" and interval["saturated"] and effective > pa:
            warnings.append("Ksigma no evaluado")
            observations.append("Kσ = 1 asumido")
            sources.append("828")

        if effective_test > 200:
            warnings.append("CN incierto")
            observations.append("CN incierto > 200 kPa")
            sources.append("820–821")

        rows.append(
            FSResult(
                **interval,
                method="youd",
                ce=ce,
                cb=cb,
                cr=cr,
                cs=cs,
                cn=cn,
                n60=n60,
                n1=n1,
                ncs=ncs,
                rd=rd,
                csr=csr,
                crr75=crr75,
                msf=msf,
                ksigma=1.0,
                kalpha=1.0,
                crr=crr,
                fs=fs,
                state=state,
                status=status,
                warning="; ".join(warnings),
                observation="; ".join(observations) if fs is not None else observation,
                source=compact_source(citation, sources[1:]) if fs is not None else citation,
            )
        )

    return rows


def validate(data: AnalysisInput) -> None:
    validate_input(data)
    if not 5.5 <= data["mw"] <= 8.5 or data["layers"][-1]["bottom"] > 23:
        raise ValueError("Mw o profundidad fuera del alcance de Youd")


def compact_source(citation: str, pages: list[str]) -> str:
    if not pages:
        return citation
    if citation.startswith("Youd et al."):
        return citation + ", " + ", ".join(dict.fromkeys(pages))
    return citation + "; Youd et al. (2001), pág. " + ", ".join(dict.fromkeys(pages))


def describe_state(state: FSState, lower: float, upper: float) -> tuple[str, str]:
    fs_ref = "Youd et al. (2001), pág. 826"
    if state == "liquefaction":
        return f"FS ≤ {lower:g}", fs_ref
    if state == "marginal":
        return f"{lower:g} < FS ≤ {upper:g}", fs_ref
    if state == "no_triggering":
        return f"FS > {upper:g}", fs_ref
    if state == "unsaturated":
        return "Suelo no saturado", "Youd et al. (2001), pág. 818, 824"
    if state == "not_applicable":
        return "Suelo tipo arcilla", "Boulanger e Idriss (2006), pág. 1424"
    return "Ncs ≥ 30", "Youd et al. (2001), pág. 820"

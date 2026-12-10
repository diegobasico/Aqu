from collections.abc import Callable, Sequence
from typing import Literal, NotRequired, TypedDict


type Soil = Literal["SP", "SW", "SM", "SP-SM", "SW-SM", "CL"]

type Stresses = tuple[float, float, float]

type SettlementState = Literal["estimated", "preliminary", "excluded", "unknown"]

type FSState = Literal[
    "liquefaction",
    "marginal",
    "no_triggering",
    "unsaturated",
    "not_applicable",
    "out_of_range",
]


# ENTRADAS


class Layer(TypedDict):
    top: float
    bottom: float
    soil: Soil
    n: float
    fc: float
    gamma_nat: float
    gamma_sat: float
    d50: NotRequired[float]
    ip: NotRequired[float]


class ProjectInfo(TypedDict):
    name: str
    engineer: str
    date: str


class SPTOptions(TypedDict):
    borehole_mm: float
    liner: bool
    cs_unlined: float
    rod_mode: Literal['offset', 'fixed']
    rod_value: float


class AdvancedOptions(TypedDict):
    youd_ksigma: float
    bi_ksigma: float | None
    kalpha: float


class AnalysisInput(TypedDict):
    layers: list[Layer]
    project: NotRequired[ProjectInfo]
    spt_options: NotRequired[SPTOptions]
    advanced: NotRequired[AdvancedOptions]
    mw: float
    pga: float
    water: float
    test_water: float
    er: float
    pa: float
    gamma_w: float
    limite_fs_inferior: float
    limite_fs_superior: float


# RESULTADOS COMUNES


class IntervalResult(TypedDict):
    layer_index: int
    top: float
    bottom: float
    z: float
    z_spt: float
    soil: Soil
    n: float
    fc: float
    sigma: float
    u: float
    effective: float
    effective_test: float
    saturated: bool


# FACTOR DE SEGURIDAD


class FSResult(IntervalResult):
    method: str

    ce: float | None
    cb: float | None
    cr: float | None
    cs: float | None
    cn: float | None

    n60: float | None
    n1: float | None
    ncs: float | None
    na: NotRequired[float | None]

    rd: float | None
    csr: float | None
    crr75: float | None
    msf: float | None
    ksigma: float | None
    kalpha: float | None

    crr: float | None
    fs: float | None

    state: FSState
    status: str
    warning: str
    observation: str
    source: str


# ASENTAMIENTOS


class SettlementResult(IntervalResult):
    method: str
    fs_method: str
    n1: NotRequired[float | None]
    csr75: NotRequired[float | None]

    ncs: float | None
    fs: float | None
    dr: float | None
    gamma_lim: float | None
    f_alpha: float | None
    gamma_max: float | None
    strain: float | None
    settlement: float | None
    cumulative: float  # Suma de aportes conocidos, en m.
    cumulative_complete: bool
    state: SettlementState

    status: str
    warning: str
    observation: str
    source: str


class ReconsolidationResult(TypedDict):
    dr: float
    gamma_lim: float
    f_alpha: float
    gamma_max: float
    strain: float


type SettlementBand = tuple[float, float, float, float]


# FIRMAS COMUNES DE LOS MÉTODOS


type FSMethod = Callable[
    [AnalysisInput],
    list[FSResult],
]

type SettlementMethod = Callable[
    [AnalysisInput, Sequence[FSResult]],
    list[SettlementResult],
]

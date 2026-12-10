from copy import deepcopy

from .models import AnalysisInput, Layer
from .parameters import SPT_DEFAULTS, ADVANCED_DEFAULTS, project_info

# Perfil de la Tarea 03. Unidades: m, kN/m³ y FC en porcentaje.
SPT: list[Layer] = [
    Layer(top=0, bottom=1, soil='SM', n=8, fc=18, gamma_nat=17.5, gamma_sat=19.0),
    Layer(top=1, bottom=2, soil='SM', n=10, fc=16, gamma_nat=17.8, gamma_sat=19.2),
    Layer(top=2, bottom=3, soil='SP', n=5, fc=3, gamma_nat=17.0, gamma_sat=18.8),
    Layer(top=3, bottom=4, soil='SP', n=6, fc=4, gamma_nat=17.2, gamma_sat=19.0),
    Layer(top=4, bottom=5, soil='SP-SM', n=8, fc=9, gamma_nat=17.5, gamma_sat=19.2),
    Layer(top=5, bottom=6, soil='SM', n=10, fc=20, gamma_nat=17.8, gamma_sat=19.5),
    Layer(top=6, bottom=7, soil='SM', n=12, fc=24, gamma_nat=18.0, gamma_sat=19.7),
    Layer(top=7, bottom=8, soil='SP-SM', n=15, fc=8, gamma_nat=18.2, gamma_sat=19.8),
    Layer(top=8, bottom=9, soil='SP', n=18, fc=4, gamma_nat=18.5, gamma_sat=20.0),
    Layer(top=9, bottom=10, soil='CL', n=9, fc=88, gamma_nat=18.0, gamma_sat=19.2),
    Layer(top=10, bottom=11, soil='CL', n=12, fc=90, gamma_nat=18.2, gamma_sat=19.4),
    Layer(top=11, bottom=12, soil='SP', n=8, fc=3, gamma_nat=17.5, gamma_sat=19.3),
    Layer(top=12, bottom=13, soil='SP', n=10, fc=4, gamma_nat=17.8, gamma_sat=19.5),
    Layer(top=13, bottom=14, soil='SP-SM', n=14, fc=10, gamma_nat=18.0, gamma_sat=19.7),
    Layer(top=14, bottom=15, soil='SM', n=18, fc=22, gamma_nat=18.5, gamma_sat=20.0),
    Layer(top=15, bottom=16, soil='SP', n=23, fc=4, gamma_nat=18.8, gamma_sat=20.3),
    Layer(top=16, bottom=17, soil='SP', n=28, fc=3, gamma_nat=19.0, gamma_sat=20.5),
    Layer(top=17, bottom=18, soil='SW', n=34, fc=3, gamma_nat=19.2, gamma_sat=20.7),
    Layer(top=18, bottom=19, soil='SW', n=42, fc=2, gamma_nat=19.5, gamma_sat=21.0),
    Layer(top=19, bottom=20, soil='SW', n=48, fc=2, gamma_nat=19.8, gamma_sat=21.2),
]


CASE: AnalysisInput = {
    "layers": SPT,
    "mw": 8.0,
    "pga": 0.35,
    "water": 2.0,
    "test_water": 2.0,
    "er": 70.0,
    "pa": 100.0,
    "gamma_w": 9.81,
    "limite_fs_inferior": 1.00,
    "limite_fs_superior": 1.20,
}


def example_case() -> AnalysisInput:
    """Copia independiente para CLI, pruebas o una futura GUI."""
    data = deepcopy(CASE)
    data["spt_options"] = dict(SPT_DEFAULTS)
    data["advanced"] = dict(ADVANCED_DEFAULTS)
    data["project"] = project_info(data)
    return data

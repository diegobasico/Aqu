from collections.abc import Sequence
from math import isfinite
from .parameters import validate_options

from .models import (
    AnalysisInput,
    IntervalResult,
    Layer,
    Stresses,
)


def stresses(
    layers: Sequence[Layer],
    z: float,
    water: float,
    gamma_w: float,
) -> Stresses:

    sigma: float = 0.0

    for layer in layers:
        a = layer["top"]
        b = layer["bottom"]

        h = max(0.0, min(b, z) - a)
        dry = max(0.0, min(a + h, water) - a)

        sigma += layer["gamma_nat"] * dry + layer["gamma_sat"] * (h - dry)

    u = gamma_w * max(0.0, z - water)

    return sigma, u, sigma - u


def discretize(data: AnalysisInput) -> list[IntervalResult]:
    validate_input(data)

    layers = data["layers"]
    water = data["water"]
    test_water = data["test_water"]
    gamma_w = data["gamma_w"]

    rows: list[IntervalResult] = []

    for layer_index, layer in enumerate(layers):
        a = layer["top"]
        b = layer["bottom"]

        z_spt = (a + b) / 2

        effective_test = stresses(layers, z_spt, test_water, gamma_w)[2]

        cuts = [a, water, b] if a < water < b else [a, b]

        for top, bottom in zip(cuts, cuts[1:]):
            z = (top + bottom) / 2

            sigma, u, effective = stresses(layers, z, water, gamma_w)

            rows.append(
                IntervalResult(
                    layer_index=layer_index,
                    top=top,
                    bottom=bottom,
                    z=z,
                    z_spt=z_spt,
                    soil=layer["soil"],
                    n=layer["n"],
                    fc=layer["fc"],
                    sigma=sigma,
                    u=u,
                    effective=effective,
                    effective_test=effective_test,
                    saturated=top >= water,
                )
            )

    return rows


def validate_input(data: AnalysisInput) -> None:
    """Validación física común; los dominios empíricos son propios de cada método."""
    mw, pga = data["mw"], data["pga"]
    water, test_water = data["water"], data["test_water"]
    er, pa, gamma_w = data["er"], data["pa"], data["gamma_w"]
    lower, upper = data["limite_fs_inferior"], data["limite_fs_superior"]
    if not all(isfinite(v) for v in (mw, pga, water, test_water, er, pa, gamma_w, lower, upper)):
        raise ValueError("Parámetros no finitos")
    if not 0 < lower < upper:
        raise ValueError("Límites de FS inválidos")
    if not (mw > 0 and pga > 0 and water >= 0 and test_water >= 0 and 0 < er <= 100 and pa > 0 and gamma_w > 0):
        raise ValueError("Parámetros físicos inválidos")
    if not data["layers"]:
        raise ValueError("Perfil vacío")
    end = 0.0
    for layer in data["layers"]:
        a, b = layer["top"], layer["bottom"]
        n, fc = layer["n"], layer["fc"]
        gn, gs = layer["gamma_nat"], layer["gamma_sat"]
        if not all(isfinite(v) for v in (a, b, n, fc, gn, gs)):
            raise ValueError("Dato de estrato no finito")
        if abs(a-end) > 1e-8 or a < 0 or b <= a or n < 0 or not 0 <= fc <= 100 or not gamma_w < gn <= gs:
            raise ValueError(f"Estrato inválido: {a}-{b} m")
        if layer["soil"] not in {"SP", "SW", "SM", "SP-SM", "SW-SM", "CL"}:
            raise ValueError("SUCS fuera del alcance")
        end = b

    validate_options(data)

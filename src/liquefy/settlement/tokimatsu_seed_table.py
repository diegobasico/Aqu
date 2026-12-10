"""Tabulación manual de las isolíneas visibles de TS1987, figura 5, p. 866.

Ejes rectificados a 0–50 golpes y CSR 0–0.60; lecturas de centros de
trazo (aprox. 0.1 golpe). Filas: CSR de referencia; columnas: εv en %;
celdas: (N1)60. None significa que no se identifica el trazo en la imagen,
no que la deformación sea cero. Los trazos cortos de 4, 5 y 10 % se
conservan solo en el rango donde aparecen dibujados. Sin ajuste de curvas,
ni extensión de los trazos, ni ajuste a los ejemplos de la tabla 3.
"""
from collections.abc import Sequence

STRAINS = (0.1, 0.2, 0.5, 1.0, 2.0, 3.0, 4.0, 5.0, 10.0)
# CSR,     .1%,  .2%,  .5%,   1%,   2%,  3%,  4%,  5%, 10%
TABLE: tuple[tuple[float, tuple[float | None, ...]], ...] = (
    (.100, (11.0, 10.1, None, None, None, 6.7, None, None, None)),
    (.125, (13.6, 12.5, None, None, 11.0, 7.0, None, None, None)),
    (.150, (16.5, 15.0, None, 13.7, 12.5, 7.1, None, None, None)),
    (.175, (19.2, 17.6, None, 15.9, 13.3, 7.2, None, None, None)),
    (.200, (21.6, 19.8, None, 18.2, 13.7, 7.2, None, None, None)),
    (.225, (24.0, 21.9, 20.6, 20.3, 13.9, 7.2, None, None, None)),
    (.250, (26.3, 24.3, 22.8, 22.1, 13.9, 7.2, None, None, None)),
    (.275, (27.9, 26.5, 24.6, 23.5, 13.9, 7.2, None, None, None)),
    (.300, (29.4, 28.1, 26.4, 24.8, 13.9, 7.2, None, None, None)),
    (.325, (30.6, 29.5, 27.6, 25.8, 13.9, 7.2, None, None, None)),
    (.350, (None, 30.3, 28.8, 26.6, 13.9, 7.2, None, None, None)),
    (.375, (None, 31.1, 29.8, 27.2, 13.9, 7.2, None, None, None)),
    (.400, (None, 31.5, 30.8, 27.6, 13.9, 7.2, None, None, None)),
    (.425, (None, None, 31.4, 27.8, 13.9, 7.2, None, None, None)),
    (.450, (None, None, 31.9, 27.9, 13.9, 7.2, 5.0, 3.2, 1.0)),
    (.475, (None, None, 32.2, 28.0, 13.9, 7.2, 5.0, 3.2, 1.0)),
    (.500, (None, None, 32.4, 28.0, 13.9, 7.2, 5.0, 3.2, 1.0)),
)


def interpolate(x: float, points: Sequence[tuple[float, float]]) -> float | None:
    """Interpolación lineal de una tabla ordenada, sin extrapolación."""
    if not points or x < points[0][0] or x > points[-1][0]:
        return None
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return points[-1][1] if x == points[-1][0] else None


def section(csr75: float) -> list[tuple[float, float]]:
    """Pares (N1_60, εv %) en una sección horizontal del ábaco.

    No se interpola un contorno a través de una celda no identificable.
    Se admite interpolar en εv entre las isolíneas identificadas.
    """
    for csr, values in TABLE:
        if csr75 == csr:
            return [(n, e) for n, e in zip(values, STRAINS, strict=True) if n is not None]
    for (lo, left), (hi, right) in zip(TABLE, TABLE[1:]):
        if lo < csr75 < hi:
            t = (csr75 - lo) / (hi - lo)
            return [(n0 + (n1 - n0) * t, e)
                    for n0, n1, e in zip(left, right, STRAINS, strict=True)
                    if n0 is not None and n1 is not None]
    return []


def chart_strain(n1: float, csr75: float) -> float | None:
    """Interpolar sucesivamente en CSR y entre isolíneas, en decimal."""
    points = list(reversed(section(csr75)))  # mayor εv a menor εv
    if any(b[0] <= a[0] for a, b in zip(points, points[1:])):
        raise ValueError('Contornos de la figura 5 no ordenados')
    value = interpolate(n1, points)
    return None if value is None else value / 100


# Tabla 3, p. 871: valores impresos (N1_60, CSR de la tabla, εv en %).
# La tabulación de la figura 5 no se ajusta a estos puntos. La rama de alta
# deformación usa los puntos positivos P6 como apoyo; P1 no se utiliza para ello.
REFERENCE_P6 = ((0.7,.155,10.),(.6,.185,10.),(.8,.20,10.),(2.9,.21,5.5),
                (6.8,.215,3.2),(32.,.22,0.),(44.,.225,0.),(35.,.225,0.),(39.,.225,0.))
REFERENCE_P1 = ((18.,.185,.3),(17.,.22,1.5),(36.,.24,0.),(60.,.24,0.))


# Figura 8, p. 868: tramo común de la curva para R <= 0.8, en %.
# Lectura gráfica aproximada; el texto de p. 868 confirma el punto R=0.8.
INCOMPLETE = ((0.,0.),(.5,0.),(.6,.005),(.7,.035),(.8,.1))


def _high_strain(n1: float, csr75: float) -> float | None:
    """Interpolación local en la región de gran deformación.

    Los ejemplos P6 de la tabla 3 (p. 871) complementan los trazos cortos
    de 4, 5 y 10 % y el contorno de 3 % de la figura 5. No son datos de
    validación independiente de esta rama. Sin extrapolar el casco convexo.
    """
    from matplotlib.tri import Triangulation, LinearTriInterpolator
    points = [(n,c,e) for n,c,e in REFERENCE_P6 if e > 3]
    for c, vals in TABLE:
        for n,e in zip(vals, STRAINS, strict=True):
            if n is not None and e >= 3:
                points.append((n,c,e))
    tri = Triangulation([p[0] for p in points], [p[1] for p in points])
    values = LinearTriInterpolator(tri, [p[2] for p in points])
    value = values(n1, csr75)
    if bool(value.mask):
        return None
    return float(value) / 100


def estimate_strain(n1: float, csr75: float) -> tuple[float, str] | None:
    """Estimación y procedencia: interpolación, figura 8 o cota gráfica.

    La cota 0.1 % es condicional a la tendencia del ábaco, no estadística.
    Para N superior al eje de la figura 5, o regiones sin respaldo, None.
    """
    if not (0 <= n1 <= 50 and 0 <= csr75 <= .5):
        return None
    value = chart_strain(n1, csr75)
    if value is not None:
        return value, 'Interpolación fig. 5'
    # La isolínea de 0.1 % permite identificar su lado de menor deformación.
    # Para magnitudes menores que el primer CSR tabulado, la monotonía
    # respecto de CSR permite usar la primera sección como cota suficiente.
    contour = [(c, vals[0]) for c, vals in TABLE if vals[0] is not None]
    boundary = interpolate(max(csr75, contour[0][0]), contour)
    if boundary is not None and n1 > boundary:
        # Figura 8 ya sirve de base a las líneas discontinuas de figura 5.
        # Cuando se puede invertir la isolínea 0.1 %, R≈0.8*CSR/CSR_0.1
        # (p. 868). No se extrapola una CRR para arenas densas.
        csr_at_point = interpolate(n1, [(n,c) for c,n in contour])
        if csr_at_point is not None:
            r = .8*csr75/csr_at_point
            ev = interpolate(r, INCOMPLETE)
            if ev is not None:
                return ev/100, 'Interpolación fig. 8'
        return .001, 'Cota superior 0.1 %'
    # Solo se interpola la región de alta deformación con soporte publicado.
    value = _high_strain(n1, csr75)
    if value is not None:
        return value, 'Interpolación fig. 5 / tabla 3'
    return None

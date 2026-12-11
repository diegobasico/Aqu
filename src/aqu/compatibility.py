"""Política de combinaciones, compartida por CLI, motor, GUI y memoria."""
from collections.abc import Collection

# Ncs equivalente de arena limpia requerido por la aproximación IY/IB2008.
# Youd es una transferencia aproximada, no calibración conjunta.
DEPENDENCIES: dict[str, frozenset[str]] = {
    'ishihara-yoshimine': frozenset({'youd', 'boulanger-idriss-2014'}),
}

IY = 'ishihara-yoshimine'
TY = 'tokimatsu-yoshimi-1983'
IY_TY_NOTICE = ('Ishihara y Yoshimine se calcula solo con los FS compatibles (Youd y '
                'Boulanger e Idriss). Se omite Tokimatsu y Yoshimi por su '
                'normalización SPT distinta (Na, no (N1)60cs).')
IY_TY_REFERENCE = ('Tokimatsu y Yoshimi (1983), ecs. 10, 21–23 y tabla 5; '
                   'Ishihara y Yoshimine (1992), figs. 9–10; Idriss y Boulanger '
                   '(2008), ecs. 87, 90–93 y 96 (aproximación implementada). '
                   'La resistencia Na y el FS de referencia de Tokimatsu y Yoshimi '
                   'no se han calibrado para la correlación de reconsolidación adoptada. '
                   'Esta es una restricción de compatibilidad de la implementación, no una prohibición '
                   'general de los artículos. La transferencia de Ncs de Youd es aproximada. '
                   'El FS de Tokimatsu y Yoshimi y su LPI permanecen disponibles.')


def selection_error(fs: Collection[str], settlements: Collection[str]) -> str | None:
    for name in settlements:
        compatible = DEPENDENCIES.get(name)
        if compatible is None:
            continue
        if not fs:
            return 'Ishihara y Yoshimine requieren al menos un cálculo de FS compatible.'
        if not compatible.intersection(fs):
            return ('Ishihara y Yoshimine requieren Youd o Boulanger e Idriss: '
                    'Tokimatsu y Yoshimi utiliza una normalización SPT distinta.')
    return None


def settlement_pairs(fs: Collection[str], settlements: Collection[str]) -> list[tuple[str, str]]:
    """Una ejecución por pareja compatible o por método independiente."""
    return [(name, f) for name in settlements for f in
            ([f for f in fs if f in DEPENDENCIES[name]]
             if name in DEPENDENCIES else ['independiente'])]


def selection_notices(fs: Collection[str], settlements: Collection[str]) -> list[str]:
    if IY in settlements and TY in fs and DEPENDENCIES[IY].intersection(fs):
        return [IY_TY_NOTICE]
    return []


def selected_methods(selected: Collection[str]) -> tuple[set[str], set[str]]:
    return ({k[3:] for k in selected if k.startswith('fs:')},
            {k[2:] for k in selected if k.startswith('s:')})


def toggle_error(key: str, selected: set[str]) -> str | None:
    return selection_error(*selected_methods(selected.symmetric_difference({key})))

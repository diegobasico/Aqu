"""Política de combinaciones, compartida por CLI, motor y futura GUI."""
from collections.abc import Collection

# Ncs equivalente de arena limpia requerido por la aproximación IY/IB2008.
# Youd es una transferencia aproximada, no calibración conjunta.
DEPENDENCIES: dict[str, frozenset[str]] = {
    'ishihara-yoshimine': frozenset({'youd', 'boulanger-idriss-2014'}),
}


def selection_error(fs: Collection[str], settlements: Collection[str]) -> str | None:
    for name in settlements:
        compatible = DEPENDENCIES.get(name)
        if compatible is None:
            continue  # Método de asentamiento independiente de FS.
        if not fs:
            return 'Ishihara y Yoshimine requieren al menos un cálculo de FS.'
        if any(method not in compatible for method in fs):
            return 'Tokimatsu y Yoshimi utilizan una normalización SPT distinta de la requerida por Ishihara y Yoshimine en esta implementación.'
    return None


def toggle_error(key: str, selected: set[str]) -> str | None:
    proposed = selected.symmetric_difference({key})
    return selection_error({k[3:] for k in proposed if k.startswith('fs:')},
                           {k[2:] for k in proposed if k.startswith('s:')})

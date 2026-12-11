"""Notificación de etapas completadas, independiente de la interfaz."""
from collections.abc import Callable

type ProgressCallback = Callable[[int, str], None]


def notify(callback: ProgressCallback | None, percent: int, message: str) -> None:
    if callback is not None:
        callback(percent, message)

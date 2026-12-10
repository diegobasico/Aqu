"""Identidad de ALF; la versión se toma de los metadatos del paquete."""
from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version('alf')
except PackageNotFoundError:
    # Ejecución directa desde fuentes sin instalar (no es un release).
    __version__ = 'desarrollo'

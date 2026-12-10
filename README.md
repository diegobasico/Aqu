# ALF — Análisis de Licuefacción

Herramienta técnica para evaluar el desencadenamiento de licuefacción a partir del SPT, estimar asentamientos por reconsolidación granular saturada y calcular el índice LPI de Iwasaki. Implementa Youd et al. (2001), Boulanger e Idriss (2014), Tokimatsu y Yoshimi (1983), Ishihara y Yoshimine (1992) y Tokimatsu y Seed (1987), con restricciones y referencias detalladas en las memorias. No sustituye la evaluación del profesional responsable.

## Requerimientos y dependencias

- Python 3.12 o posterior y uv.
- PySide6-Essentials (Qt), Matplotlib, openpyxl, Jinja2 y WeasyPrint; versiones fijadas en `uv.lock`. PySide6-Essentials incluye los módulos Qt utilizados; no se requieren Addons, PDF ni WebEngine.
- Para memorias: SVG precompilados incluidos y bibliotecas del sistema requeridas por WeasyPrint (Pango y sus dependencias; en Windows, configurar `WEASYPRINT_DLL_DIRECTORIES` si corresponde).

## Instalación

Para el usuario final en Windows x64: descargar el ZIP de [GitHub Releases](https://github.com/diegobasico/ALF/releases), cuando se publique, extraer la carpeta completa y abrir `ALF.exe`. No requiere instalar Python, uv, TeX Live ni MSYS2.

Para desarrollo, desde la raíz del repositorio:

```powershell
uv sync
```

Si QtCore no carga después de migrar desde PySide6 completo, reinstalar los paquetes compartidos con `uv sync --locked --reinstall-package pyside6-essentials --reinstall-package shiboken6` y verificar `uv run python -c "from PySide6.QtCore import qVersion; print(qVersion())"`. Si persiste, cerrar ALF, eliminar `.venv` y ejecutar `uv sync --locked` de nuevo.

## Comandos

- `uv run alf-gui`: interfaz gráfica. Ingresar datos del proyecto, elegir métodos, configurar parámetros y pegar el perfil SPT desde Excel. Ejecutar y exportar las tablas, figuras o memoria. Los campos avanzados prescriben Kσ y Kα; no calculan estabilidad de pendientes. La normalización japonesa de Tokimatsu–Yoshimi no usa los factores instrumentales NCEER.
- `uv run alf`: interfaz de terminal (flechas o j/k, espacio, Tab y Enter). Usa el caso de ejemplo de `data.py`. Sin destino, calcula en una carpeta temporal y muestra los resultados en la terminal. Para conservar todos los archivos y generar la memoria, use `uv run alf <directorio_de_resultados>`.

La GUI utiliza archivos temporales de trabajo (entradas, registro, CSV, Excel, PNG de 600 dpi y PDF vectoriales); se eliminan al cerrar la ventana de resultados o al salir normalmente de ALF. La memoria PDF se genera bajo demanda; solo se conservan las exportaciones guardadas fuera de esa carpeta. El programa no crea `output/` automáticamente ni borra corridas antiguas. Las tablas de pantalla y memoria muestran tres decimales, sin redondear los valores de cálculo para CSV/XLSX (sujetos a la precisión nativa de Excel). El LPI integra FS con umbral 1, independientemente de los límites de presentación.

### Desarrollo y mantenimiento

- `src/alf/` es el paquete de código. Los antiguos comandos e importaciones `liquefy` ya no se mantienen.
- Los artículos de `papers/` son referencias de desarrollo; se conservan en el repositorio (verificar permisos de redistribución pública) y no se incluyen en el ejecutable ni en el ZIP del release.
- `uv run python -m unittest -v`: pruebas.
- `powershell -ExecutionPolicy Bypass -File .\packaging\build.ps1`: preparar la distribución Windows x64. Requisitos y validación en [RELEASE.md](RELEASE.md).
- `uv version <versión>`: cambiar la versión del paquete. La GUI y el nombre del release la obtienen de los metadatos, sin editar las ventanas.
- `uv run python -m alf.memorias <ruta_de_corrida>`: regenerar la memoria de una corrida conservada explícitamente.
- Solo al cambiar ecuaciones: instalar TeX Live (`latexmk`, `lualatex`, `standalone`, `amsmath`, `amssymb`) y ejecutar `uv run --with "pymupdf>=1.24,<2" python tools/prepare_formulas.py`. PyMuPDF y TeX no son requisitos del usuario.

## TODO — versiones futuras

- Incorporar más métodos de desencadenamiento, asentamientos e índices; documentar y verificar sus dominios de aplicación, normalizaciones y compatibilidades, y actualizar la matriz de selección.

- Implementar criterios de susceptibilidad de finos y arcillas (NP, LL, LP, IP y humedad natural), con referencias y validación; los valores de la tarea para CL son LL/LP/IP/w = 42/20/22/28 y 45/22/23/30 %. Mantener su contribución a los esfuerzos aun si se excluyen del mecanismo granular.
- Ampliar y validar el dominio de suelos y correcciones específicas de cada método; verificar la compatibilidad de la normalización SPT de Tokimatsu–Seed y la interpolación frente a casos independientes. No extrapolar a arenas con finos sin sustento.
- Automatizar escenarios de sensibilidad A–E y comparación cuantitativa con Liquefy (incluidos asentamientos por bandas de 5 m y perfiles superpuestos).
- Guardar y recuperar proyectos de análisis; importar perfiles y resultados de referencia.
- Validar el empaquetado PyInstaller en Windows limpio; preparar instalador y firma digital en una versión futura.
- Ampliar verificación con casos publicados, pruebas GUI y ensayos de sensibilidad; considerar cálculo explícito de Kα para condiciones con esfuerzo cortante estático y sobrecargas con formulación compatible, sin aplicar correcciones duplicadas.

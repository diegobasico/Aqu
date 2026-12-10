# ALF — Análisis de Licuefacción

Herramienta técnica para evaluar el desencadenamiento de licuefacción a partir del SPT, estimar asentamientos por reconsolidación granular saturada y calcular el índice LPI de Iwasaki. Implementa Youd et al. (2001), Boulanger e Idriss (2014), Tokimatsu y Yoshimi (1983), Ishihara y Yoshimine (1992) y Tokimatsu y Seed (1987), con restricciones y referencias detalladas en las memorias. No sustituye la evaluación del profesional responsable.

## Requerimientos y dependencias

- Python 3.12 o posterior y uv.
- PySide6 (Qt), Matplotlib, openpyxl, Jinja2, WeasyPrint, PyMuPDF; versiones fijadas en `uv.lock`.
- Para memorias: TeX Live con `latexmk`, `lualatex`, `standalone`, `amsmath` y `amssymb` disponibles en PATH, más bibliotecas del sistema requeridas por WeasyPrint (Pango y sus dependencias; en Windows, configurar `WEASYPRINT_DLL_DIRECTORIES` si corresponde).

## Instalación

Desde la raíz del repositorio:

```powershell
uv sync
uv run python -m unittest -v
```

## Comandos

- `uv run alf-gui`: interfaz gráfica. Ingresar datos del proyecto, elegir métodos, configurar parámetros y pegar el perfil SPT desde Excel. Ejecutar y exportar las tablas, figuras o memoria. Los campos avanzados prescriben Kσ y Kα; no calculan estabilidad de pendientes. La normalización japonesa de Tokimatsu–Yoshimi no usa los factores instrumentales NCEER.
- `uv run alf`: interfaz de terminal (flechas o j/k, espacio, Tab y Enter). Usa el caso de ejemplo de `data.py`, genera los resultados y la memoria automáticamente.
- `uv run python -m liquefy.memorias`: regenera la memoria de la última corrida; acepta opcionalmente la ruta de una corrida existente.
- `uv run liquefy` y `uv run liquefy-gui`: alias de transición.

Cada corrida guarda entradas, registro, CSV, Excel y gráficos PNG de 600 dpi y PDF vectoriales en `output/resultados_*`. La memoria PDF se genera bajo demanda en la GUI. Las tablas de pantalla y memoria muestran tres decimales, sin redondear los valores de cálculo para CSV/XLSX (sujetos a la precisión nativa de Excel). El LPI integra FS con umbral 1, independientemente de los límites de presentación.

## TODO — versiones futuras

- Incorporar más métodos de desencadenamiento, asentamientos e índices; documentar y verificar sus dominios de aplicación, normalizaciones y compatibilidades, y actualizar la matriz de selección.

- Implementar criterios de susceptibilidad de finos y arcillas (NP, LL, LP, IP y humedad natural), con referencias y validación; los valores de la tarea para CL son LL/LP/IP/w = 42/20/22/28 y 45/22/23/30 %. Mantener su contribución a los esfuerzos aun si se excluyen del mecanismo granular.
- Ampliar y validar el dominio de suelos y correcciones específicas de cada método; verificar la compatibilidad de la normalización SPT de Tokimatsu–Seed y la interpolación frente a casos independientes. No extrapolar a arenas con finos sin sustento.
- Automatizar escenarios de sensibilidad A–E y comparación cuantitativa con Liquefy (incluidos asentamientos por bandas de 5 m y perfiles superpuestos).
- Guardar y recuperar proyectos de análisis; importar perfiles y resultados de referencia.
- Empaquetar para Windows (PyInstaller/Nuitka), resolver dependencias externas de TeX y WeasyPrint, diseñar icono e instalador, y comprobar instalación en equipo limpio.
- Ampliar verificación con casos publicados, pruebas GUI y ensayos de sensibilidad; considerar cálculo explícito de Kα para condiciones con esfuerzo cortante estático y sobrecargas con formulación compatible, sin aplicar correcciones duplicadas.

# ALF — Análisis de Licuefacción

[![Download ALF](https://img.shields.io/github/v/release/diegobasico/ALF?label=Download%20ALF&color=blue)](https://github.com/diegobasico/ALF/releases/latest)

Herramienta de análisis geotécnico para evaluar el potencial de licuefacción, estimar asentamientos poslicuefacción y calcular el índice de potencial de licuefacción (LPI) a partir de ensayos SPT.

## Metodologías

| Análisis | Método |
|---|---|
| Licuefacción | Youd et al. (2001) |
| Licuefacción | Boulanger e Idriss (2014) |
| Licuefacción | Tokimatsu y Yoshimi (1983) |
| Asentamientos | Ishihara y Yoshimine (1992) |
| Asentamientos | Tokimatsu y Seed (1987) |
| LPI | Iwasaki et al. (1984) |

Consulta las referencias bibliográficas en `papers/`.

## Instalación

ALF se distribuye como una aplicación standalone para Windows x64, con todas sus dependencias incorporadas.

1. Descarga la última versión desde [GitHub Releases](https://github.com/diegobasico/ALF/releases/latest).
2. Descomprime el archivo ZIP.
3. Ejecuta `ALF.exe`.

## Ejecución desde el código fuente

Utiliza Python 3.12 o posterior y [uv](https://docs.astral.sh/uv/).

| Comando | Función |
|---|---|
| `uv run alf-gui` | Abrir la aplicación. |
| `uv run alf` | Ejecutar el análisis en terminal. |
| `uv run alf <directorio>` | Ejecutar y guardar todos los resultados. |

En la CLI, utiliza las flechas o `j/k` para navegar, Espacio para seleccionar, Tab para seleccionar y avanzar, y Enter para confirmar.

## Características

- Ingreso de datos SPT compatible con Excel.
- Comparación de metodologías.
- Gráficos de 600 dpi.
- Exportación en CSV, XLSX, PNG y PDF.
- Generación automática de memorias de cálculo con formulaciones matemáticas y referencias bibliográficas.

## TODO

- [ ] Incorporar nuevas metodologías y ampliar la matriz de compatibilidad.
- [ ] Implementar criterios de susceptibilidad de finos y arcillas.
- [ ] Ampliar y validar los dominios de aplicación de las metodologías existentes.
- [ ] Validar la normalización SPT y las interpolaciones de Tokimatsu y Seed.
- [ ] Automatizar el análisis de sensibilidad.
- [ ] Incorporar herramientas de comparación con Liquefy.
- [ ] Implementar el guardado y recuperación de proyectos.
- [ ] Importar perfiles estratigráficos y resultados de referencia.
- [ ] Ampliar las correcciones por confinamiento, sobrecarga y esfuerzo cortante estático.
- [ ] Ampliar las pruebas y verificaciones mediante casos publicados.
- [ ] Validar la distribución en instalaciones limpias de Windows.
- [ ] Incorporar un instalador y firma digital.

# Aqu — Análisis de licuefacción

[![Descargar Aqu](https://img.shields.io/github/v/release/diegobasico/Aqu?label=Descargar%20Aqu&color=blue)](https://github.com/diegobasico/Aqu/releases/latest)

Herramienta geotécnica para evaluar el potencial de licuefacción, estimar asentamientos poslicuefacción y calcular el LPI a partir de ensayos SPT.

## Metodologías

| Análisis | Método |
|---|---|
| Licuefacción | Youd et al. (2001) |
| Licuefacción | Boulanger e Idriss (2014) |
| Licuefacción | Tokimatsu y Yoshimi (1983) |
| Asentamientos | Ishihara y Yoshimine (1992) |
| Asentamientos | Tokimatsu y Seed (1987) |
| LPI | Iwasaki et al. (1984) |

Consulta las referencias en `papers/` y las formulaciones en las memorias de cálculo.

## Instalación

Aqu se distribuye como una aplicación standalone para Windows x64 con sus dependencias incorporadas.

1. Descarga la última versión desde [GitHub Releases](https://github.com/diegobasico/Aqu/releases/latest).
2. Descomprime el ZIP completo.
3. Ejecuta `Aqu.exe`.

## Ejecución desde el código fuente

Utiliza Python 3.12 o posterior y [uv](https://docs.astral.sh/uv/). Para generar memorias desde el código fuente, instala las bibliotecas nativas de [WeasyPrint](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html).

| Comando | Función |
|---|---|
| `uv run aqu-gui` | Abrir la aplicación. |
| `uv run aqu` | Ejecutar el análisis en terminal. |
| `uv run aqu <directorio>` | Ejecutar y guardar todos los resultados. |

En la CLI, utiliza las flechas o `j/k` para navegar, Espacio para seleccionar, Tab para seleccionar y avanzar, y Enter para confirmar.

## Características

- Ingreso SPT compatible con Excel.
- Comparación de metodologías y gráficos de 600 dpi.
- Exportación CSV, XLSX, PNG y PDF.
- Generación automática de memorias con formulaciones y referencias bibliográficas.

## TODO

- [ ] Incorporar nuevas metodologías y ampliar la matriz de compatibilidad.
- [ ] Implementar criterios de susceptibilidad de finos y arcillas.
- [ ] Ampliar y validar los dominios de aplicación de los métodos.
- [ ] Validar la normalización SPT e interpolaciones de Tokimatsu y Seed.
- [ ] Automatizar el análisis de sensibilidad y la comparación con Liquefy.
- [ ] Guardar y recuperar proyectos; importar perfiles y resultados de referencia.
- [ ] Ampliar correcciones por confinamiento, sobrecarga y esfuerzo cortante estático.
- [ ] Ampliar las verificaciones mediante casos publicados y pruebas GUI.
- [ ] Validar la distribución en instalaciones limpias de Windows.
- [ ] Incorporar un instalador y firma digital.

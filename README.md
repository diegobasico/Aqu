# Aqu — Análisis de licuefacción

[![Descargar Aqu](https://img.shields.io/github/v/release/diegobasico/Aqu?label=Descargar%20Aqu&color=blue)](https://github.com/diegobasico/Aqu/releases/latest)

Herramienta geotécnica para evaluar el potencial de licuefacción, estimar asentamientos poslicuefacción y calcular el índice de potencial de licuefacción (LPI) a partir de ensayos SPT.

## Metodologías

| Análisis | Método |
|---|---|
| Licuefacción | Youd et al. (2001) |
| Licuefacción | Boulanger e Idriss (2014) |
| Licuefacción | Tokimatsu y Yoshimi (1983) |
| Asentamientos | Ishihara y Yoshimine (1992) |
| Asentamientos | Tokimatsu y Seed (1987) |
| LPI | Iwasaki et al. (1984) |

Consulta las referencias bibliográficas en `papers/` y las formulaciones en las memorias de cálculo.

## Instalación

Aqu se distribuye como una aplicación standalone para Windows x64 con sus dependencias incorporadas.

1. Descarga la última versión desde [GitHub Releases](https://github.com/diegobasico/Aqu/releases/latest).
2. Descomprime el ZIP completo.
3. Ejecuta `Aqu.exe`.

## Ejecución desde el código fuente

Utiliza Python 3.12 o posterior, [uv](https://docs.astral.sh/uv/) y las bibliotecas nativas de [WeasyPrint](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html).

| Comando | Función |
|---|---|
| `uv run aqu-gui` | Abrir la aplicación. |
| `uv run aqu` | Ejecutar el análisis en terminal. |
| `uv run aqu <directorio>` | Ejecutar y guardar todos los resultados. |

En la CLI, utiliza las flechas o `j/k` para navegar, Espacio para seleccionar, Tab para seleccionar y avanzar, y Enter para confirmar.

## Características

- Ingreso de datos SPT compatible con Excel.
- Comparación de metodologías.
- Gráficos de 600 dpi.
- Exportación en CSV, XLSX, PNG y PDF.
- Generación automática de memorias de cálculo con formulaciones y referencias bibliográficas.

## Build

### Requisitos

- Windows x64.
- Python 3.12 o posterior (x64).
- [uv](https://docs.astral.sh/uv/).
- [MSYS2](https://www.msys2.org/) con entorno UCRT64.
- Pango y sus dependencias nativas.

Desde la terminal MSYS2 UCRT64, ejecuta:

```bash
pacman -Syu
pacman -S --needed mingw-w64-ucrt-x86_64-pango
```

Desde PowerShell, en la raíz del repositorio, ejecuta:

```powershell
powershell -ExecutionPolicy Bypass -File .\packaging\build.ps1
```

El script instala las dependencias, ejecuta las pruebas y construye la distribución standalone mediante PyInstaller.

Encuentra el ejecutable, el ZIP distribuible y su checksum SHA-256 en `dist/`.

## TODO

- [ ] Incorporar nuevas metodologías y ampliar la matriz de compatibilidad.
- [ ] Implementar criterios de susceptibilidad de finos y arcillas.
- [ ] Ampliar y validar los dominios de aplicación de los métodos.
- [ ] Validar la normalización SPT e interpolaciones de Tokimatsu y Seed.
- [ ] Automatizar el análisis de sensibilidad y la comparación con Liquefy.
- [ ] Implementar el guardado y recuperación de proyectos.
- [ ] Importar perfiles estratigráficos y resultados de referencia.
- [ ] Ampliar las correcciones por confinamiento, sobrecarga y esfuerzo cortante estático.
- [ ] Ampliar las verificaciones mediante casos publicados y pruebas de interfaz.
- [ ] Validar la distribución en instalaciones limpias de Windows.
- [ ] Incorporar un instalador y firma digital.

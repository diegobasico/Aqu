# Liquefy — 0.2.0 (ampliación de métodos)

```powershell
uv sync
uv run liquefy
```

Selector interactivo: flechas arriba/abajo o j/k para navegar, Tab para marcar y avanzar, espacio para marcar sin avanzar, Enter para ejecutar, Q para salir. `[x]` seleccionado, `[ ]` disponible, `[-]` incompatible. Youd + Ishihara–Yoshimine preseleccionados. Si el último FS sostiene un método de asentamiento, desmarca primero el asentamiento. Sin terminal interactivo se ejecutan los valores predeterminados.

```powershell
uv run python -m unittest -v
```

`uv run liquefy` ejecuta toda la corrida, incluida la memoria PDF. Cada corrida crea `output/resultados_YYYYMMDD_HHMMSS_microsegundos/`, con `entrada.json`, `liquefy.log`, CSV, Excel, PNG y memoria. El LPI se calcula una vez por cada FS seleccionado, con CSV y hoja de detalle por método. No sobrescribe corridas. No se requieren opciones de línea de comandos.

## Métodos y compatibilidad

| FS | Ishihara–Yoshimine | Tokimatsu–Seed (independiente) |
|---|---|---|
| Youd (2001) | Aproximada (transferencia Ncs) | Sí |
| Boulanger–Idriss (2014) | Sí, con límites de correlación | Sí |
| Tokimatsu–Yoshimi (1983) | No | Sí |

La matriz `compatibility.py` es reutilizable por GUI, se aplica al menú, CLI y `run`. No se convierte Na de TY1983 a Ncs. IY se ejecuta por separado con cada FS elegido; TS no consume FS y se ejecuta una sola vez. Compatibilidad significa que existe una transferencia de las magnitudes requeridas, no validación conjunta de todas las correlaciones.

- BI2014: UCD/CGM-14/01, pp. 8–17, ecs. 2.14–2.25. Se conserva solo la revisión de 2014. CN iterativo, Kσ, rd dependiente de Mw y MSF revisado. El corte Ncs>40 es una restricción del código. La advertencia de z>12 m se basa en la profundidad aproximada (10–12 m) de la base de datos SPT y en la incertidumbre de rd (pág. 9, §2.2), no en un límite de validez de las ecuaciones. Kα=1 por campo libre.
- TY1983: pp. 59–60, 68–70, ecs. 6, 10, 13, 21–23. γ de referencia 2%, ER japonés ≈80% (p. 70). Este valor es la referencia energética publicada, no un ensayo medido en el proyecto. Na se exporta por separado. No es Ncs.
- TS1987: pp. 864–866, fig. 5, tabla 1; tabulación de contornos visibles e interpolación lineal de isolíneas de deformación de arenas limpias saturadas, sin extrapolar. Normalización y rd NCEER como aproximación explícita; sin corrección por finos. FC>5% se excluye del cálculo numérico por decisión de implementación; no es umbral universal de TS. No se calcula compactación seca. Resultados parciales y preliminares, no equivalentes al total de otros métodos.
- Iwasaki et al. (1984), *Simplified procedures for assessing soil liquefaction during earthquakes*, Soil Dynamics and Earthquake Engineering 3(1), 49–58. Se calcula el LPI a partir de cada FS, con integral y peso lineal publicados también en Tatsuoka et al. (1980), p. 107, ec. 29. LPI = integral de max(0,1-FS)·(10-0.5z) entre 0 y 20 m. Para arena sin FS se presenta el rango de contribuciones entre cero y el peso integrado; no es intervalo de confianza ni certifica ausencia de licuación. CL y no saturados se excluyen solo del mecanismo granular.

## Métodos no disponibles

- FS propio de Iwasaki (1984) y Tatsuoka (1980): falta D50 por estrato (granulometría); no se deduce de SUCS o FC.
- Tsukamoto–Ishihara–Sawada (2004) y Tsukamoto–Ishihara (2010): faltan relaciones de vacíos e, emax, emin o densidad relativa medida/justificada y propiedades de granulometría para las correlaciones de arenas con finos. No se inventan.
- Seed–Idriss (1982): PDF escaneado; no se ha completado la digitalización/validación de las curvas y correcciones históricas. Puede ser viable con los datos actuales, pero no se registra como disponible hasta verificarlo.
- Bray–Sancio (2006) y BI2006: criterios de susceptibilidad, no métodos FS SPT autónomos. Para generalizarlos se necesitan límites de Atterberg (LL, IP), humedad natural (Bray–Sancio), y evaluación de comportamiento tipo arena/arcilla. CL se excluye bajo la hipótesis del ejercicio.
- Cetin: publicaciones originales no incluidas. Se requiere revisar sus variables y sus incertidumbres, no se sustituye por otra correlación.

## Arquitectura y uso desde una futura GUI

- `models.py`: diccionarios tipados, firmas de métodos y estados. `None` significa
  no evaluado/no aplicable, no cero. `layer_index` identifica el estrato original.
- `data.py`: caso académico con los 20 intervalos. `example_case()` devuelve una
  copia independiente; `SPT_DATA.py` queda como referencia histórica y no se importa.
- `profile.py`: validación física, esfuerzos y subdivisión por NF, común a los métodos.
- `safety_factor/` y `settlement/`: ecuaciones y registro `METHODS`. Solo se registran los métodos disponibles.
- `report.py`: tablas, bandas y exportación independientes del método.
- `plots.py`: `fs_figure()` y `settlement_figure()` devuelven objetos `Figure`
  que se pueden incrustar en Qt/Tk; `plot_fs()` y `plot_settlement()` guardan PNG.
- `main.py`: solo CLI, selección de métodos y coordinación.

```python
from liquefy.data import example_case
from liquefy.safety_factor import METHODS as FS_METHODS
from liquefy.settlement import METHODS as SETTLEMENT_METHODS
from liquefy.plots import fs_figure

case = example_case()  # una GUI construirá su propio AnalysisInput
fs = FS_METHODS["youd"](case)
settlements = SETTLEMENT_METHODS["ishihara-yoshimine"](case, fs)
figure = fs_figure(fs, lower=case["limite_fs_inferior"],
                   upper=case["limite_fs_superior"], water=case["water"])
```

La GUI debe convertir texto a números, validar los datos y recalcular FS y
asentamiento a partir de una misma copia del escenario. `TypedDict` no valida
los tipos durante la ejecución. Los resultados se mantienen en SI (asentamientos
m; deformaciones y Dr en decimal); la presentación convierte a cm y porcentaje.
Los campos opcionales `d50` e `ip` permiten ampliar entradas sin cambiar el
formato de las filas; cada método accederá al estrato original con `layer_index`.
Los parámetros específicos de otros métodos se añadirán cuando se implementen.
No se incluye GUI todavía.

## Base metodológica

- Alva Hurtado, *Fenómeno de licuación de suelos y ocurrencias en el mundo*, diapositivas 25–32 y 37–40: fundamento Seed–Idriss y normalización SPT. Los coeficientes numéricos se toman del artículo original de Youd, no se mezclan con los de las diapositivas.
- Tarea 3. Licuacion.pdf, §§3 y 4.1: datos y criterio de clasificación.
- Youd et al. (2001), JGGE 127(10), 817–833, DOI 10.1061/(ASCE)1090-0241(2001)127:10(817): ec. 1 (CSR), 2a–b (rd), 4 (CRR), 5–7 (finos), 8–9 y tabla 2 (SPT), 23–24 (FS y MSF revisado de Idriss). https://www.ce.memphis.edu/7137/PDFs/Liquefaction/Youd_et_al___liquefaction_consensus_paper.pdf

## Hipótesis y límites

Campo libre horizontal, presión hidrostática, sin sobrecarga, finos no plásticos en arenas. Diámetro 100 mm y muestreador estándar con revestimiento. El agua durante el SPT se adopta igual al NF base (2 m); `test_water` permite conservarlo cuando cambia el escenario. La corrección CN se hace al punto medio original del SPT. Si el NF corta un estrato se subdivide para demanda y saturación, conservando la resistencia del ensayo original. La curva se usa únicamente para Ncs < 30; los estratos densos no reciben FS arbitrario. CL se excluye de la evaluación granular, no de esfuerzos. Sobre NF no se estima FS (sin capilaridad).

Se usa el procedimiento rutinario ec. 23 con Kalpha = Ksigma = 1. El artículo limita su validación principalmente a z < 15 m y contempla corrección por alto confinamiento (ec. 30–31), que requiere una selección justificada del exponente f en función de compacidad, historia tensional, etc. No se dispone de esos datos directos: se marca explícitamente cada FS con sigma' > 100 kPa o z > 15 m como preliminar. Ksigma=1 no garantiza conservadurismo. CN a sigma' de ensayo >200 kPa es incierto. No usar los resultados profundos para diseño definitivo.

La tabla usa el umbral académico 1.20 para condición marginal. El gráfico usa los dos límites de AnalysisInput (1.00 y 1.20 en el caso base) sin una referencia adicional fija. Los espacios grises no son FS=0 ni infinito. El análisis es determinístico, no calcula probabilidad de licuación. Comparación con Liquefy pendiente.

## Reconsolidación: Ishihara y Yoshimine (1992)

Tarea 03, §§4.2, 6 y 8: se requiere deformación volumétrica, aportes por intervalo y acumulado desde la superficie. Las diapositivas 15 aportadas explican el desencadenamiento y sus consecuencias, pero no contienen el desarrollo analítico de esta correlación de asentamientos. Se utiliza la fuente complementaria siguiente, sin atribuirla a las clases:

- Ishihara, K. y Yoshimine, M. (1992), *Evaluation of Settlements in Sand Deposits Following Liquefaction During Earthquakes*, Soils and Foundations 32(1), 173–188. https://doi.org/10.3208/sandf1972.32.173
- Idriss, I. M. y Boulanger, R. W. (2008), *Soil Liquefaction During Earthquakes*, EERI MNO-12. Ecs. 87, 90–93 (pp. 141–142), 95–96 (p. 153), 98 y apéndice C (pp. 242–243). Aproximación de Yoshimine et al. (2006). https://studylib.net/doc/28460397/2008-idriss-boulanger-soil-liquefaction-during-earthquake...

Con x = (N1)60cs (golpes) y FS del escenario calculado con Youd:

1. Dr = sqrt(x/46), densidad relativa equivalente (decimal, no medida).
2. gamma_lim = max(0, 1.859*(1.1-Dr)^3), ec. 87. No se aplica el tope adicional de 0.5 usado en el ejemplo de LDI del apéndice C, porque no afecta la deformación volumétrica (que se limita a 0.08 de cortante).
3. F_alpha = 0.032 + 0.69*sqrt(max(7,x)) - 0.13*max(7,x), ec. 93. El límite inferior de x=7 solo afecta este parámetro.
4. gamma_max = 0 si FS >= 2 (ec. 90); gamma_lim si FS <= F_alpha (ec. 92); de lo contrario min(gamma_lim, 0.035*(2-FS)*(1-F_alpha)/(FS-F_alpha)), ec. 91.
5. ev = 1.5*exp(-0.369*sqrt(x))*min(0.08,gamma_max), ec. 96 (decimal). Se utiliza la expresión directa SPT y los coeficientes redondeados publicados en lugar de volver a ajustarlos.
6. dS = ev*(bottom-top), S = suma de dS (m), ec. 98; reconsolidación unidimensional. Las tablas muestran cm y deformaciones en %.

**Compatibilidad y límites:** el procedimiento Youd se mantiene íntegro. El modelo posterior usa un FS y una resistencia equivalente a arena limpia referidos al mismo escenario y ensayo. Sin embargo, los factores de normalización y la corrección por finos de IB2008 no son idénticos a Youd2001; utilizar el Ncs de Youd como sustituto en las correlaciones de IB2008 es una aproximación explícita, no una calibración conjunta ni una validación de equivalencia. Comparar con LiquefyPro y posteriormente con el par IB2008/IB2008 o la actualización BI2014. La aplicación a SM y SP-SM con finos NP es aproximada (correlación de arena limpia equivalente); los asentamientos heredan las advertencias de alto confinamiento y profundidad del FS. No se calcula asentamiento de cimentaciones cargadas, desplazamiento lateral ni ablandamiento cíclico de arcillas. El intervalo de aplicación de la implementación de reconsolidación se restringe a 0 <= x <= 46 para no interpretar Dr > 1; en el análisis actual Youd ya deja sin FS los valores x >= 30.

**Ausencia de datos:** FS > 1 no implica deformación cero. FS >= 2 sí produce cero por la ec. 90. En estratos CL y no saturados se registra aporte cero solo para este mecanismo excluido. Si una arena saturada carece de FS numérico (por ejemplo Ncs >= 30), se conserva `None` para ev y dS, y se reporta la suma de aportes conocidos como parcial. El campo `cumulative_complete` distingue un acumulado completo de uno con intervalos pendientes. No se asigna FS=2 ni se extrapola CRR para completar el perfil.

## Verificación del caso base

- FS mínimo: 0.2435 a z=11.5 m (preliminar por confinamiento), sin modificar resultados de la versión 0.1.0.
- Asentamiento por bandas: 11.991, 9.471, 12.895, 4.111 cm; última banda parcial. Suma conocida: 38.469 cm (2 m de arena saturada sin estimación, 18–20 m).
- Pruebas unitarias con la biblioteca estándar: cálculo manual de esfuerzos/normalización; ramas de gamma_max y FS>1; exclusiones; acumulado incompleto; subdivisión por NF; suma por bandas. No sustituyen validación contra casos publicados o LiquefyPro.
- Se conserva la versión 0.2.0. Se añade openpyxl para exportar Excel; ejecutar `uv sync` para actualizar el lock.

## Trazabilidad de estados

Los campos `observation` y `source` son obligatorios en ambos resultados y se
exportan automáticamente como `Observación` y `Referencia` en CSV y Excel; la salida stdout usa los mismos encabezados. Las páginas son las impresas en las revistas. Los
textos separan las conclusiones de los autores de las hipótesis y umbrales del
programa. Las ecuaciones de Youd y los resultados numéricos base se conservan. Las advertencias
adicionales de Ishihara–Yoshimine (finos, baja densidad y deformación cortante
pequeña) aparecen en observación, no reclasifican el estado ni modifican el FS.
FC > 5 % es un disparador informativo del programa, no un límite publicado por
Ishihara y Yoshimine. El original de 1992 usa curvas gráficas y otra correlación
SPT (ec. 6); la expresión algebraica adoptada procede de IB2008, cuya edición
completa conviene incorporar a la biblioteca para auditar las ecuaciones.

## Presentación y archivos de salida

El selector agrupa FS y asentamientos; `Observaciones` enumera las razones de
bloqueo y se oculta si no existen. Los números junto a las opciones indican
la observación asociada. Las reglas se mantienen en `compatibility.py`, y
`selector_lines()` en `selector.py` controla la presentación. Para retirar
el último FS requerido, desmarcar primero Ishihara–Yoshimine.

Cada corrida conserva `entrada.json` y distribuye las tablas y figuras en
`csv/`, `excel/` y `png/`. El único libro `excel/resultados.xlsx` comienza
con las hojas `resumen_fs`, `resumen_asent_parcial`, `resumen_asent_acumulado`
y `resumen_lpi`, según los métodos ejecutados. A continuación contiene
una hoja por método FS, una por combinación de asentamiento/FS y el detalle
LPI. En resúmenes, las longitudes y asentamientos se identifican en m y cm
respectivamente; las tablas de detalle conservan las unidades internas
(m, kPa, deformaciones decimales). Las celdas sin cálculo permanecen vacías.
Los acumulados conocidos se acompañan de un indicador de integridad.

El gráfico de comparación de asentamientos contiene tres paneles: deformación
volumétrica, asentamiento parcial y acumulado conocido. Los gráficos usan
segmentos escalonados sin marcadores y dejan huecos en tramos desconocidos.
La napa freática está rotulada directamente. Los dos límites de FS se toman
de `AnalysisInput`; no hay referencia 1.25 añadida.

### Presentación de resultados y memoria de cálculo

Los nombres académicos se centralizan en `presentation.py`; los identificadores de CLI no cambian. CSV y Excel no exportan columnas booleanas. En Excel y la memoria, las tablas individuales sombrean filas preliminares; los resúmenes sombrean únicamente las celdas numéricas del método afectado, sin colorear los identificadores ni las otras series. Las notas explican las limitaciones específicas; los acumulados incompletos se identifican mediante observación y comentarios de Excel. Los datos de entrada JSON y las estructuras Python conservan sus indicadores originales.

En los perfiles de asentamiento el gris agrupa los intervalos excluidos y sin cálculo, pero no implica que su asentamiento sea cero. Las líneas discontinuas indican resultados preliminares; trazo y punto, suma acumulada incompleta. Tokimatsu y Seed (1987) informa Estimado para lecturas, interpolaciones y cotas identificadas; la falta de validación conjunta y las hipótesis generales se detallan en la memoria. Las leyendas gráficas describen los trazos; las notas de aplicación aparecen en las tablas, no se repiten bajo las imágenes.

El LPI (*Liquefaction Potential Index*, índice de potencial de licuefacción) integra `max(0, 1-FS)*(10-0.5*z)` entre 0 y 20 m (Iwasaki et al., 1984, pp. 49–50). Mayor valor indica mayor severidad potencial ponderada por profundidad. Se calcula con cada FS seleccionado, no con la correlación FL propia de Iwasaki. El rango de valores solo refleja aportes indeterminados por intervalos sin FS; no es una probabilidad ni un intervalo de confianza.

Generación automática de todos los productos (dependencias de memoria incluidas por defecto):

```powershell
uv run liquefy
```

El registro `liquefy.log` documenta fechas, métodos, advertencias por intervalo y errores. Si falla la memoria, la corrida no se declara completada y se conservan los archivos ya generados. El módulo `indices/iwasaki.py` contiene la lógica del LPI, separada de los métodos de FS. Se genera una tabla de aportes por perfil y un resumen comparativo. La memoria contiene tablas de parámetros e hipótesis, perfil SPT y notación; los pies de tablas y gráficos explican únicamente sus convenciones correspondientes.

Requiere TeX Live con `latexmk`, `lualatex`, `standalone`, `amsmath`, `amssymb`, y el entorno de WeasyPrint para Windows (como en muros). Se usa Jinja2 → HTML/CSS → PDF y LuaLaTeX → PDF multipágina → SVG vectorial (PyMuPDF). No requiere Ghostscript ni dvisvgm. La memoria lee los CSV, PNG y `entrada.json` de una corrida nueva; no recalcula ni modifica sus datos. Salida en `memoria/`: PDF, HTML, assets, gráficos copiados y `formulas/` (SVG y fuente `.tex`). Las tablas de resultados usan páginas A4 horizontales; se repiten encabezados. Los gráficos de asentamiento también usan páginas horizontales. Las fórmulas describen el código vigente; no representan una validación independiente de sus modelos. Los umbrales se toman del caso. Si se desea utilizar una corrida anterior al parche, conviene regenerarla primero para actualizar etiquetas y estructura de los CSV.

## Tabulación de Tokimatsu y Seed (1987)

`settlement/tokimatsu_seed_table.py` conserva la tabulación de la figura 5 (p. 866), con interpolación en CSR y entre isolíneas. Las regiones de alta deformación se complementan con los puntos positivos de P6 de la tabla 3 (p. 871) y los trazos cortos de la figura 5, mediante interpolación triangular lineal dentro del casco convexo; no se ajustan curvas. Los puntos P6 utilizados no sirven como validación independiente. En la región de deformación pequeña se usa la figura 8 (p. 868) mediante el anclaje aproximado R≈0.8 en la isolínea 0.1 %, cuando puede invertirse esta última. Si no se puede invertir, pero el punto se ubica del lado de deformación menor que 0.1 %, se informa esa cota superior, explícitamente identificada en Observación. No se extrapola fuera de los ejes o regiones respaldadas.

Caso base: 15.590 cm de suma parcial, incluidos 0.200 cm de cotas superiores; quedan 6 m de arenas con finos sin evaluar. No es una cota del asentamiento de todo el perfil. Las correcciones modernas NCEER adoptadas no se han recalibrado con TS1987. La etiqueta Estimado significa que existe una estimación o cota numérica, no validación independiente.

La memoria describe cada paso y su referencia, distingue las decisiones del programa de las correlaciones originales e identifica las limitaciones generales de aplicación.

Las memorias numeran de forma correlativa e independiente todas las tablas y figuras de resultados, incluyendo las comparaciones. Las ecuaciones SVG no forman parte de la numeración de figuras.

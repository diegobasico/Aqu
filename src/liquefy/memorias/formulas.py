"""Formulaciones del código actual; no constituyen una validación independiente."""
COMMON = (
    'Los esfuerzos se integran sobre el perfil estratigráfico completo, separando los intervalos atravesados por la napa freática. El SPT se normaliza con el esfuerzo efectivo correspondiente a las condiciones del ensayo.',
    [r'\sigma_v(z)=\int_0^z\gamma(\zeta)\,d\zeta,\qquad u=\gamma_w\max(0,z-z_w),\qquad\sigma_v^{\prime}=\sigma_v-u',
     r'z_{SPT}=(z_a+z_b)/2,\qquad N_{60}=N\,C_E C_B C_R C_S',
     r'C_E=ER/60,\quad C_B=C_B(D),\quad C_S=C_S(\mathrm{muestreador}),\quad L_R=z_{SPT}+\Delta L\ \mathrm{o}\ L_{\rm fijo}',
     r'C_R=\begin{cases}0.75&L_R<3\\0.80&3\le L_R<4\\0.85&4\le L_R<6\\0.95&6\le L_R<10\\1&L_R\ge10\end{cases}'],
)
CSR = r'CSR=0.65\frac{a_{\max}}g\frac{\sigma_v}{\sigma_v^{\prime}}r_d'
RD = r'r_d=\begin{cases}1-0.00765z&z\le9.15\\1.174-0.0267z&9.15<z\le23\end{cases}'
CN = r'C_N=\min\left(1.7,\sqrt{P_a/\sigma_{v,SPT}^{\prime}}\right),\qquad (N_1)_{60}=C_N N_{60}'
BI = [CSR,
      r'r_d=\exp[\alpha(z)+M_w\beta(z)]',
      r'\alpha=-1.012-1.126\sin(z/11.73+5.133),\quad\beta=0.106+0.118\sin(z/11.28+5.142)',
      r'x=(N_1)_{60cs}=C_N N_{60}+\Delta N,\qquad C_N=\min[1.7,(P_a/\sigma_{v,SPT}^{\prime})^m]',
      r'm=0.784-0.0768\sqrt{\min(x,46)},\qquad\Delta N=\exp\left[1.63+\frac{9.7}{FC+0.01}-\left(\frac{15.7}{FC+0.01}\right)^2\right]',
      r'CRR_{7.5}=\exp\left[\frac{x}{14.1}+\left(\frac{x}{126}\right)^2-\left(\frac{x}{23.6}\right)^3+\left(\frac{x}{25.4}\right)^4-2.8\right]',
      r'C_\sigma=\min\left(0.3,\frac{1}{18.9-2.55\sqrt{\min(x,37)}}\right),\quad K_\sigma=\min(1.1,1-C_\sigma\ln(\sigma_v^{\prime}/P_a))']
FS = r'FS_L=CRR_{7.5}\,MSF\,K_\sigma K_\alpha/CSR'
SUM = r'\Delta S_i=\varepsilon_{v,i}H_i,\qquad S_{\rm conocido}=\sum_{i\ \rm evaluados}\Delta S_i'
METHODS = {
 'youd': ('Procedimiento simplificado determinístico con corrección por finos, energía y confinamiento. Se adopta el MSF revisado de Idriss y Kσ y Kα valen 1 por defecto o se introducen manualmente. No se extrapola la ecuación de CRR para x ≥ 30. Los límites de clasificación provienen de la entrada, no del artículo.',
          'Youd et al. (2001), tabla 2, ecuaciones 1–9 y 23–24; pp. 818–828.',
          [CSR,RD,CN,r'x=\alpha+\beta(N_1)_{60}',
           r'\alpha=\begin{cases}0&FC\le5\\e^{1.76-190/FC^2}&5<FC<35\\5&FC\ge35\end{cases}\qquad\beta=\begin{cases}1&FC\le5\\0.99+FC^{1.5}/1000&5<FC<35\\1.2&FC\ge35\end{cases}',
           r'CRR_{7.5}=\frac{1}{34-x}+\frac{x}{135}+\frac{50}{(10x+45)^2}-\frac{1}{200}',r'MSF=10^{2.24}/M_w^{2.56}',FS]),
 'boulanger-idriss-2014': ('Se conserva la curva SPT y se actualiza el factor de magnitud en función de la resistencia normalizada. La implementación limita x a 40 para evaluar CRR y advierte resultados a z > 12 m.',
    'Boulanger e Idriss (2014), capítulo 2, ecs. 2.2 y 2.14–2.25.',BI+[r'MSF_{\max}=\min[2.2,1.09+(x/31.5)^2]',r'MSF=1+(MSF_{\max}-1)\frac{e^{-M_w/4}-e^{-7.5/4}}{e^{-5.25/4}-e^{-7.5/4}}',FS]),
 'tokimatsu-yoshimi-1983': ('Correlación SPT japonesa con ajuste energético referido a 80 %, no equivalente a la normalización NCEER. Deformación cortante de referencia de 2 %. El valor Na no se transfiere a Ishihara–Yoshimine.',
    'Tokimatsu y Yoshimi (1983), pp. 59–70, ecs. 6, 10, 13 y 21–23.',[
     r'C_N=\frac{1.7}{\sigma_{v,SPT}^{\prime}/98.0665+0.7},\quad N_1=N(ER/80)C_N,\quad N_a=N_1+\Delta N',
     r'\Delta N=\begin{cases}0&FC\le5\\FC-5&5<FC<10\\0.1FC+4&FC\ge10\end{cases}',
     r'r_d=1-0.015z,\quad CSR=0.1(M_w-1)\frac{a_{\max}}g\frac{\sigma_v}{\sigma_v^{\prime}}r_d',
     r'D_r=16\sqrt{N_a},\quad C_s=94-19\log_{10}(2),\quad CRR=0.45(0.57)[D_r/100+(D_r/C_s)^{14}]',r'FS_L=CRR/CSR']),
 'ishihara-yoshimine': ('Reconsolidación granular saturada mediante las relaciones de Ishihara y Yoshimine y su aproximación algebraica posterior. La densidad se estima con Ncs; el uso del Ncs de Youd es una aproximación, no una calibración conjunta. No incluye asentamientos de arenas secas, arcillas ni desplazamiento lateral.',
    'Ishihara y Yoshimine (1992), pp. 179–182, figs. 9–10; Idriss y Boulanger (2008), ecs. 87, 90–93, 96 y 98 (referencia de la aproximación implementada).',[
     r'D_r=\sqrt{x/46},\quad\gamma_{\lim}=\max[0,1.859(1.1-D_r)^3]',r'y=\max(7,x),\quad F_\alpha=0.032+0.69\sqrt y-0.13y',
     r'G=0.035\frac{(2-FS_L)(1-F_\alpha)}{FS_L-F_\alpha}',r'\gamma_{\max}=\begin{cases}0&FS_L\ge2\\\gamma_{\lim}&FS_L\le F_\alpha\\\min(\gamma_{\lim},G)&\text{en otro caso}\end{cases}',
     r'\varepsilon_v=1.5e^{-0.369\sqrt x}\min(0.08,\gamma_{\max})',SUM]),
 'tokimatsu-seed': ('Rama saturada para arenas limpias. El código emplea la normalización y rd de Youd, y la corrección por magnitud tabulada por Tokimatsu y Seed; interpola linealmente los contornos tabulados de la figura 5. No extrapola ni evalúa FC > 5 % (criterio de implementación). Las estimaciones incluyen cotas identificadas; las hipótesis generales se documentan por separado.',
    'Tokimatsu y Seed (1987), pp. 863–869, tabla 1 y figura 5; Youd et al. (2001), para la normalización y rd adoptados.',[CN,CSR,RD,r'CSR_{7.5}=CSR/R_M,\quad R_M=\operatorname{interp}(M_w;\mathrm{tabla\ 1})',r'\varepsilon_v=\operatorname{interp}_{\mathrm{fig.\ 5}}((N_1)_{60},CSR_{7.5})',SUM]),
 'iwasaki-1984-lpi': ('Índice integrado de severidad con mayor ponderación de estratos someros. Se aplica al FS de cada método disponible; no es el cálculo de FL propio de Iwasaki. En los tramos sin FS se acota el aporte entre cero y el peso íntegro del intervalo. No es probabilidad ni intervalo de confianza.',
    'Iwasaki et al. (1984), pp. 49–50, ec. 5 y fig. 1.',[r'LPI=\int_0^{20}\max(0,1-FS_L(z))(10-0.5z)\,dz',r'W_i=10(b_i-a_i)-0.25(b_i^2-a_i^2),\quad 0\le LPI\le100']),
}

# Síntesis conceptual de las publicaciones; las restricciones del código se
# identifican por separado, sin atribuirlas a los autores.
DESCRIPTIONS = {
 'youd': 'El informe de consenso NCEER y NCEER/NSF actualiza el procedimiento simplificado de Seed e Idriss mediante evidencia de campo y correlaciones empíricas. La resistencia cíclica se estima a partir de la penetración SPT normalizada y corregida por finos, y se compara con la demanda sísmica equivalente. La formulación incorpora correcciones para magnitud, confinamiento y esfuerzo cortante estático inicial.',
 'boulanger-idriss-2014': 'El informe actualiza las correlaciones empíricas de desencadenamiento basadas en SPT y CPT utilizando bases de datos de casos históricos. Conserva el marco de comparación entre demanda y resistencia cíclicas, con correcciones de confinamiento y contenido de finos coherentes con la calibración. Revisa el factor de escala de magnitud para representar su dependencia de la resistencia a la penetración del suelo.',
 'tokimatsu-yoshimi-1983': 'El método correlaciona observaciones de licuefacción y daños con resultados SPT, contenido de finos y amplitud de deformación cortante. A partir de casos históricos japoneses y ensayos cíclicos, establece relaciones empíricas entre la resistencia a la penetración corregida y la relación de esfuerzos cíclicos que produce una deformación de referencia.',
 'ishihara-yoshimine': 'La metodología relaciona la deformación volumétrica producida al disiparse las presiones de poros con la densidad inicial de la arena y el factor de seguridad frente a licuefacción. Se fundamenta en ensayos de corte cíclico y reconsolidación, y estima el asentamiento superficial integrando las deformaciones a lo largo del depósito. Los autores contrastan el procedimiento con observaciones del terremoto de Niigata de 1964.',
 'tokimatsu-seed': 'Los autores desarrollan procedimientos simplificados para estimar la densificación sísmica en arenas saturadas y no saturadas. Para arenas saturadas relacionan la deformación volumétrica posterior a la disipación de presiones de poros con la demanda cíclica, la resistencia SPT normalizada y la magnitud sísmica. El procedimiento emplea ábacos empíricos y se contrasta con asentamientos observados en campo.',
 'iwasaki-1984-lpi': 'El índice integra la severidad del desencadenamiento de licuefacción a lo largo de los primeros veinte metros de suelo. La contribución de cada intervalo depende del déficit del factor de seguridad respecto de la unidad y de un peso decreciente con la profundidad. El propósito es caracterizar el potencial de licuefacción del perfil y sus efectos en superficie, en complemento de la evaluación puntual por estratos.',
}
ASSUMPTIONS = {
 'youd': 'MSF revisado de Idriss; Kσ y Kα valen 1 por defecto o se introducen manualmente. No se extrapola la curva CRR para x ≥ 30. Los umbrales de clasificación son parámetros de entrada. Se advierte si z > 15 m, el confinamiento supera Pa sin corregir Kσ, o el esfuerzo efectivo del ensayo supera 200 kPa (Youd et al., 2001, pp. 818, 820–821, 828).',
 'boulanger-idriss-2014': 'Kα = 1 por defecto; se admite un valor manual. Kσ se calcula por BI2014 salvo sustitución explícita por el usuario. Se evalúa CRR únicamente para x ≤ 40; este corte es una restricción del código. Se advierte para z > 12 m por el alcance aproximado (10–12 m) de la base histórica SPT y la incertidumbre de rd (pág. 9, §2.2); no es un límite de validez de las ecuaciones.',
 'tokimatsu-yoshimi-1983': 'Eficiencia de referencia japonesa aproximada de 80 %; deformación cortante de referencia de 2 %. Na no se transfiere como Ncs.',
 'ishihara-yoshimine': 'Aproximación algebraica recogida por Idriss y Boulanger (2008). Se limita a reconsolidación granular saturada; la transferencia de Ncs de Youd es aproximada.',
 'tokimatsu-seed': 'Solo reconsolidación de arenas limpias saturadas (FC ≤ 5 % es un criterio de implementación). La normalización SPT y rd se toman de Youd et al. (2001): equivalencia de referencia energética y tensional, no recalibración conjunta con TS1987. Las figuras 5 y 8 se tabulan mediante lecturas aproximadas; para deformaciones altas se complementan con la tabla 3. Los puntos P6 de alta deformación de la tabla 3 usados en la interpolación no son validación independiente. Para P1, las lecturas de 0,431 % y 1,478 % se comparan con 0,3 % y 1,5 % publicados; no se reproduce íntegramente P1 por N1,60 = 60 fuera de la figura. Los autores reconocen errores del orden de ±25 % en las correlaciones iniciales (pág. 863). Se reporta Estimado cuando existe una lectura, interpolación o cota identificada; no implica exactitud demostrada. Los tramos no respaldados quedan sin estimar. Los acumulados incluyen las cotas superiores de 0,1 % cuando corresponda.',
 'iwasaki-1984-lpi': 'Se aplica a cada perfil de FS disponible, no al cálculo de FL propio de Iwasaki. Los tramos desconocidos se acotan entre cero y el peso completo. Las exclusiones del mecanismo granular aportan cero por hipótesis.',
}


# Cada paso explica su finalidad y distingue las hipótesis del código de la
# fuente original. La monografía IB2008 no está incluida en papers/; se conserva
# su referencia como procedencia documentada de la aproximación ya implementada.
# Formato: (título, aplicación, referencia, ecuación LaTeX).
STRESS = ("Esfuerzos iniciales", "Se integra el peso de todos los estratos, incluso los excluidos del mecanismo. Se supone presión de poros hidrostática y se evalúan los esfuerzos en el centro del intervalo.", "Principio de esfuerzos efectivos; discretización e hipótesis hidrostática del programa.", COMMON[1][0])
SPT = [
    ("Normalización instrumental", "Se toma el centro del estrato como profundidad del ensayo. El número de golpes se transforma a la eficiencia de referencia de 60 % antes de corregir el confinamiento.", "Youd et al. (2001), ec. 8 y tabla 2, pp. 820–822; posición del ensayo: hipótesis del programa.", COMMON[1][1]),
    ("Energía y equipo", "Se emplea ER en porcentaje. CB vale 1,00 para 65–115 mm, 1,05 para 150 mm y 1,15 para 200 mm. CS vale 1,00 con revestimiento y 1,10–1,30 sin revestimiento (valor elegido por el profesional). La longitud es zSPT más una longitud adicional o una longitud fija. Los valores usados figuran en parámetros de análisis.", "Youd et al. (2001), tabla 2; geometría del equipo y longitud adicional: hipótesis del programa.", COMMON[1][2]),
    ("Longitud de barras", "Se selecciona el factor correspondiente a la longitud de barras estimada, sin modificar el dato N de campo.", "Youd et al. (2001), tabla 2.", COMMON[1][3]),
]
Y_REF = 'Youd et al. (2001)'
B_REF = 'Boulanger e Idriss (2014)'
TY_REF = 'Tokimatsu y Yoshimi (1983)'
TS_REF = 'Tokimatsu y Seed (1987)'
IY_REF = 'Ishihara y Yoshimine (1992)'
IB_REF = 'Idriss y Boulanger (2008; aproximación algebraica, referencia de la implementación previa)'

def step(title, application, reference, formula):
    return title, application, reference, formula

STEPS = {
 'youd': [STRESS, *SPT,
    step('Demanda cíclica', 'Se estima la relación de esfuerzo cortante cíclico equivalente a partir de la aceleración máxima superficial y el cociente entre esfuerzos total y efectivo del escenario sísmico.', Y_REF+', ec. 1, pág. 818.', CSR),
    step('Reducción de esfuerzos', 'El factor rd representa la flexibilidad del depósito; se selecciona por profundidad en metros.', Y_REF+', ecs. 2a–2b, pág. 818.', RD),
    step('Normalización por confinamiento', 'Se refiere la resistencia SPT a la presión Pa. Se utiliza el esfuerzo efectivo durante el ensayo, no el de una napa hipotética del sismo.', Y_REF+', ecs. 8–9, pp. 820–821.', CN),
    step('Resistencia equivalente de arena limpia', 'El número normalizado se ajusta por el contenido porcentual de finos para entrar en la curva de resistencia.', Y_REF+', ec. 5, pág. 820.', METHODS['youd'][2][3]),
    step('Coeficientes de finos', 'Los coeficientes empíricos dependen de FC en puntos porcentuales; no se aplican a arcillas excluidas del mecanismo granular.', Y_REF+', ecs. 6–7, pág. 820.', METHODS['youd'][2][4]),
    step('Resistencia cíclica de referencia', 'Se evalúa la curva de arena limpia para magnitud 7,5. Si x ≥ 30 no se extrapola y no se asigna un FS numérico.', Y_REF+', ec. 4, pág. 820.', METHODS['youd'][2][5]),
    step('Escala de magnitud', 'Se adoptan los factores revisados de Idriss para modificar la resistencia según la duración representativa del sismo.', Y_REF+', ec. 24 y tabla 3, pp. 826–827.', METHODS['youd'][2][6]),
    step('Factor de seguridad', 'Se divide la resistencia corregida entre la demanda. Se toma Kσ y Kα igual a 1 por defecto o se usan los factores manuales de entrada; se identifican las limitaciones por confinamiento, profundidad y los umbrales académicos de entrada.', Y_REF+', ec. 23 y correcciones por confinamiento e inclinación, pp. 826–828.', FS),
 ],
 'boulanger-idriss-2014': [STRESS, *SPT,
    step('Demanda cíclica', 'Se calcula la demanda normalizada por el esfuerzo efectivo del escenario sísmico.', B_REF+', ec. 2.2.', CSR),
    step('Reducción de esfuerzos', 'Se incorpora la dependencia de rd respecto de profundidad y magnitud.', B_REF+', ec. 2.14a, §2.2.', BI[1]),
    step('Coeficientes de profundidad', 'Se evalúan las funciones trigonométricas en radianes. La base de casos SPT se concentra hasta unos 10–12 m; el código advierte a partir de 12 m.', B_REF+', ecs. 2.14b–c y pág. 9.', BI[2]),
    step('Normalización iterativa', 'CN depende de x, que a su vez depende de CN. Se resuelve el residual por bisección entre 0 y 1,7 usando el confinamiento del ensayo.', B_REF+', ecs. 2.15a y 2.23; bisección: implementación numérica.', BI[3]),
    step('Exponente y ajuste por finos', 'El exponente limita x a 46 únicamente para CN; ΔN corrige por finos no plásticos, con FC en porcentaje.', B_REF+', ecs. 2.15c y 2.23.', BI[4]),
    step('Resistencia cíclica', 'Se evalúa la curva determinística para magnitud 7,5 y presión de referencia. El código no asigna CRR para x > 40.', B_REF+', ec. 2.25, pág. 17; corte x > 40: criterio del programa.', BI[5]),
    step('Corrección de confinamiento', 'Se ajusta la resistencia al esfuerzo efectivo del sismo, distinto de la corrección CN del ensayo; se aplica el tope indicado para Cσ y Kσ salvo sustitución explícita de Kσ por un valor manual.', B_REF+', ecs. 2.16a y 2.16c.', BI[6]),
    step('Escala máxima de magnitud', 'La amplitud de la corrección de magnitud depende de la resistencia SPT equivalente.', B_REF+', ec. 2.21.', METHODS['boulanger-idriss-2014'][2][-3]),
    step('Escala de magnitud', 'Se transforma la resistencia de referencia a la magnitud del escenario con la forma no redondeada de la ecuación.', B_REF+', ecs. 2.18–2.19.', METHODS['boulanger-idriss-2014'][2][-2]),
    step('Factor de seguridad', 'Se combina CRR, MSF y Kσ. Kα = 1 por defecto corresponde a terreno horizontal sin esfuerzo cortante estático inicial; un valor manual es un factor prescrito, no un cálculo de pendiente.', B_REF+', capítulo 2, marco de normalización y corrección de demanda/resistencia; hipótesis de campo libre.', FS),
 ],
 'tokimatsu-yoshimi-1983': [STRESS,
    step('Normalización japonesa del SPT', 'Se corrige el confinamiento en kgf/cm² (98,0665 kPa) y se aproxima la energía del sistema tonbi por ER/80. Na corresponde a la corrección propia del método, no a Ncs de Youd.', TY_REF+', ec. 10, pág. 60; ec. 21, pág. 69; conversión energética aproximada: hipótesis del programa.', METHODS['tokimatsu-yoshimi-1983'][2][0]),
    step('Corrección por finos', 'Se aplica el ajuste aditivo de N1 por FC; la forma lineal por tramos es la representación adoptada por el código de los valores de corrección.', TY_REF+', tabla 5, pág. 69.', METHODS['tokimatsu-yoshimi-1983'][2][1]),
    step('Demanda cíclica', 'La magnitud modifica directamente el esfuerzo cíclico equivalente; rd decrece linealmente con la profundidad.', TY_REF+', ec. 6, pág. 59.', METHODS['tokimatsu-yoshimi-1983'][2][2]),
    step('Resistencia a deformación de referencia', 'Se adopta una amplitud de corte de 2 % para determinar Cs. El término Dr = 16√Na es un auxiliar de la correlación, no una densidad relativa medida.', TY_REF+', ecs. 13 y 22, pp. 66, 69; criterio γ = 2 %.', METHODS['tokimatsu-yoshimi-1983'][2][3]),
    step('Factor de seguridad', 'Se compara la resistencia para la deformación de referencia con la demanda. Su FS no se transfiere a la aproximación de Ishihara–Yoshimine por la distinta normalización.', TY_REF+', ec. 23, pág. 69.', METHODS['tokimatsu-yoshimi-1983'][2][4]),
 ],
 'ishihara-yoshimine': [
    step('Densidad relativa equivalente y deformación límite', 'Se utiliza x = Ncs del método de FS compatible. La densidad equivalente se estima por correlación; γlim representa la deformación cortante máxima límite.', IY_REF+', figs. 9–10, pp. 179–181; '+IB_REF+', ec. 87 y apéndice C.', METHODS['ishihara-yoshimine'][2][0]),
    step('Parámetro de transición', 'Se limita inferiormente x a 7 solo para Fα. Este parámetro determina la transición entre deformación límite y deformación dependiente del FS.', IB_REF+', ecs. 90–93.', METHODS['ishihara-yoshimine'][2][1]),
    step('Deformación dependiente del FS', 'Se calcula G únicamente en la rama intermedia, evitando la división cuando FS ≤ Fα.', IB_REF+', ecs. 90–93.', METHODS['ishihara-yoshimine'][2][2]),
    step('Deformación cortante máxima', 'Se escoge la rama de la correlación según FS; se admite deformación para FS superior a 1 hasta el umbral de 2 de la aproximación.', IY_REF+', fig. 10, pp. 180–181; '+IB_REF+', ecs. 90–93.', METHODS['ishihara-yoshimine'][2][3]),
    step('Reconsolidación volumétrica', 'La deformación volumétrica depende de la compacidad y de la deformación cortante máxima, con saturación de la función a γmáx = 0,08.', IB_REF+', ec. 96; fundamento experimental: '+IY_REF+', figs. 9–10.', METHODS['ishihara-yoshimine'][2][4]),
    step('Integración de asentamientos', 'Se multiplica la deformación decimal por el espesor y se suman los aportes evaluados. Los intervalos sin FS o fuera de dominio no se sustituyen por cero.', IY_REF+', pág. 182; '+IB_REF+', ec. 98.', SUM),
 ],
 'tokimatsu-seed': [STRESS, *SPT,
    step('Normalización por confinamiento', 'Se usa el esfuerzo efectivo durante el SPT. La ecuación 2 del artículo requiere N1,60; el código adopta la corrección moderna NCEER para obtenerlo, no la calibración instrumental original.', TS_REF+', ec. 2, pág. 864; '+Y_REF+', ecs. 8–9.', CN),
    step('Demanda sísmica', 'La solicitación cíclica se estima sin utilizar el FS de otro módulo, a partir del estado de esfuerzos y la aceleración de superficie.', TS_REF+', ec. 1, pág. 863.', CSR),
    step('Reducción de esfuerzos', 'Se representa la variación de rd con la profundidad mediante las expresiones NCEER; es una sustitución explícita de la aproximación descrita por TS1987.', TS_REF+', pp. 863–864; '+Y_REF+', ecs. 2a–2b.', RD),
    step('Magnitud equivalente', 'El ábaco está referido a magnitud 7,5. Se interpola rm de la tabla 1 y se divide la demanda del evento por ese factor. Los pares (Mw, rm) son (5,25; 1,50), (6; 1,32), (6,75; 1,13), (7,5; 1,00) y (8,5; 0,89).', TS_REF+', ec. 4 y tabla 1, pág. 869.', r'CSR_{7.5}=CSR/r_m,\qquad r_m=\operatorname{interp}(M_w;\mathrm{tabla\ 1})'),
    step('Deformación entre isolíneas', 'Se interpolan en CSR las coordenadas de cada isolínea de la figura 5 y luego se interpola la deformación entre los valores N1,60 que encierran el punto. Para arenas muy sueltas se interpola dentro del casco convexo de contornos y ejemplos de la tabla 3, sin ajuste de curvas.', TS_REF+', fig. 5, pág. 866, y tabla 3, pág. 871; interpolación: implementación numérica.', r'\varepsilon_v=\operatorname{interp}_{\mathrm{fig.\ 5,\ tabla\ 3}}((N_1)_{60},CSR_{7.5})'),
    step('Deformación pequeña sin licuefacción inicial', 'Las líneas discontinuas de la figura 5 derivan de la figura 8. Si puede invertirse la isolínea de 0,1 %, se estima R mediante la aproximación siguiente y se interpola la figura 8 hasta R = 0,8. Al lado de menor deformación sin posibilidad de inversión se adopta 0,1 % como cota superior de lectura, no como deformación exacta. No se extrapola CRR.', TS_REF+', figs. 5 y 8, pp. 866–869; anclaje en R ≈ 0,8 y εv ≈ 0,1 %; regla de inversión/cota: implementación numérica.', r'R\simeq0.8\frac{CSR_{7.5}}{CSR_{0.1\%}},\qquad \varepsilon_v=\operatorname{interp}_{\mathrm{fig.\ 8}}(R)'),
    step('Integración de asentamientos', 'El producto de la deformación decimal y el espesor aporta el asentamiento de cada intervalo. Se suman estimaciones y cotas identificadas, sin asignar cero a arenas con finos ni regiones no evaluadas.', TS_REF+', pág. 871, tabla 3; suma discretizada del programa.', SUM),
 ],
 'iwasaki-1984-lpi': [
    step('Índice integrado de potencial de licuefacción', 'Se pondera la deficiencia del FS respecto de la unidad; el peso decrece hasta cero a 20 m. Se repite la integración para cada perfil de FS seleccionado, sin emplear el método propio de FS de Iwasaki.', 'Iwasaki et al. (1984), ec. 5 y fig. 1, pp. 49–50.', METHODS['iwasaki-1984-lpi'][2][0]),
    step('Aporte por intervalo', 'Se integra exactamente el peso lineal entre los límites del intervalo; se multiplica por max(0, 1−FS). Si el FS es desconocido, se asigna un rango de aporte entre cero y el peso íntegro; no es un intervalo estadístico.', 'Iwasaki et al. (1984), ec. 5; integración por intervalos y cotas: implementación numérica.', METHODS['iwasaki-1984-lpi'][2][1]),
 ],
}

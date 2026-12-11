"""Trazabilidad de la selección de intervalos, sin alterar el motor."""

def applicability_rows(title, key, rows):
    """Agrupar motivos reales de exclusión/no evaluación de la corrida."""
    grouped = {}
    for row in rows:
        state = row.get('state', '')
        status = row.get('Estado', '')
        if state not in ('unsaturated', 'not_applicable', 'out_of_range', 'excluded', 'unknown') and status not in ('Excluido', 'Sin FS', 'Sin estimar', 'No evaluado'):
            continue
        observation = row.get('Observación', '').split(';')[0]
        reference = row.get('Referencia', '')
        if observation == 'Suelo tipo arcilla':
            reason = 'CL: comportamiento tipo arcilla según el criterio de selección adoptado. Se excluye del mecanismo granular; no se descarta ablandamiento cíclico.'
            reference = 'Boulanger e Idriss (2006), pp. 1422–1424, figs. 14–15.'
        elif observation == 'Suelo no saturado':
            reason = 'Intervalo sobre la napa del escenario, idealizado como no saturado. No se evalúa licuefacción/reconsolidación de arena saturada; densificación no saturada fuera del alcance.'
            reference = ('Tokimatsu y Seed (1987), pp. 862–864; ' + reference)
        elif observation == 'Arena con finos':
            reason = 'FC > 5 %: la implementación del ábaco de arena limpia no estima este intervalo. No implica ausencia de licuefacción ni asentamiento cero.'
            reference = 'Tokimatsu y Seed (1987), fig. 5, p. 866; FC ≤ 5 %: restricción de la implementación.'
        elif observation == 'Sin FS' and key == 'ishihara-yoshimine':
            reason = 'No se dispone de FS numérico del método de desencadenamiento asociado. No es una exclusión física y el asentamiento queda indeterminado.'
            reference = 'Ishihara y Yoshimine (1992), figs. 9–10; dominio del método de FS asociado.'
        else:
            reason = (observation or status) + '. Fuera del dominio o sin datos suficientes según el procedimiento implementado; no se asigna un resultado arbitrario.'
        group = (title, status, reason, reference)
        grouped.setdefault(group, []).append(f"{float(row['top']):g}–{float(row['bottom']):g}")
    return [dict(method=m, status=s, reason=r, reference=ref, intervals=', '.join(intervals)) for (m,s,r,ref),intervals in grouped.items()]

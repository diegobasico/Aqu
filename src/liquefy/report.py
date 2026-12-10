import csv
import json
from collections.abc import Mapping, Sequence
from math import isfinite
from pathlib import Path

from .presentation import method_label, column_label
from .models import AnalysisInput, FSResult, SettlementBand, SettlementResult


def fmt(value: float | None, digits: int = 3, scale: float = 1.0) -> str:
    return '—' if value is None else f'{value * scale:.{digits}f}'


def scenario_label(data: AnalysisInput) -> str:
    return f"Mw={data['mw']:g} | PGA={data['pga']:g} g | NF={data['water']:.2f} m"


def print_fs(rows: Sequence[FSResult], data: AnalysisInput) -> None:
    if not rows:
        print('Sin resultados FS.')
        return
    print(f"{method_label(rows[0]['method'])} | {scenario_label(data)}")
    print("Umbrales de clasificación: Tarea 03 / configuración del usuario.")
    print('* FS preliminar si existen advertencias. —: sin valor numérico.')
    effective_header = "sv'(kPa)"
    print(f"{'z (m)':>11} {'SUCS':>6} {'N':>5} {'sv(kPa)':>8} {'u(kPa)':>8} "
          f"{effective_header:>9} {'CN':>6} {'N60':>7} {'N1_60':>7} {'Ncs':>7} "
          f"{'rd':>6} {'CSR':>7} {'CRR7.5':>7} {'MSF':>7} {'CRR':>7} {'FS':>8}  {'Estado':<14} | {'Observación':<36} | Referencia")
    valid: list[tuple[float, FSResult]] = []
    critical = missing = 0.0
    for r in rows:
        fs = r['fs']
        interval = f"{r['top']:g}-{r['bottom']:g}"
        fs_text = fmt(fs) + ('*' if fs is not None and r['warning'] else '')
        print(f"{interval:>11} {r['soil']:>6} {r['n']:5g} {r['sigma']:8.2f} {r['u']:8.2f} "
              f"{r['effective']:9.2f} {fmt(r['cn']):>6} {fmt(r['n60'], 2):>7} "
              f"{fmt(r['n1'], 2):>7} {fmt(r['ncs'], 2):>7} {fmt(r['rd']):>6} "
              f"{fmt(r['csr']):>7} {fmt(r['crr75']):>7} {fmt(r['msf']):>7} "
              f"{fmt(r['crr']):>7} {fs_text:>8}  {r['status']:<14} | {r['observation']:<36} | {r['source']}")
        if fs is not None:
            valid.append((fs, r))
            if fs <= data['limite_fs_inferior']:
                critical += r['bottom'] - r['top']
        elif r['state'] == 'out_of_range':
            missing += r['bottom'] - r['top']
    if valid:
        minimum, worst = min(valid, key=lambda item: item[0])
        flag = ' (preliminar)' if worst['warning'] else ''
        print(f"\nFS mínimo numérico = {minimum:.4f} a z = {worst['z']:g} m{flag}")
    else:
        print('\nNo existen FS numéricos.')
    print(f"Espesor con FS ≤ {data['limite_fs_inferior']:g}: {critical:g} m")
    print(f'Espesor fuera de dominio FS: {missing:g} m')


def settlement_bands(rows: Sequence[SettlementResult], width: float = 5.0) -> list[SettlementBand]:
    """(top, bottom, suma conocida en m, espesor sin estimar en m)."""
    if not isfinite(width) or width <= 0:
        raise ValueError('Ancho de banda inválido')
    bands: list[SettlementBand] = []
    if not rows:
        return bands
    top = rows[0]['top']
    end = rows[-1]['bottom']
    while top < end:
        bottom = min(top + width, end)
        if bottom <= top:
            raise ValueError('Ancho de banda demasiado pequeño')
        total = missing = 0.0
        for row in rows:
            h = max(0.0, min(bottom, row['bottom']) - max(top, row['top']))
            settlement = row['settlement']
            if settlement is None:
                missing += h
            else:
                total += settlement * h / (row['bottom'] - row['top'])
        bands.append((top, bottom, total, missing))
        top = bottom
    return bands


def print_settlement(rows: Sequence[SettlementResult], data: AnalysisInput) -> None:
    if not rows:
        print('Sin resultados de asentamiento.')
        return
    print(f"\n{method_label(rows[0]['method'])} | FS: {method_label(rows[0]['fs_method'])} | {scenario_label(data)}")
    if rows[0]['method'] == 'tokimatsu-seed':
        print(f"{'z (m)':>11} {'SUCS':>6} {'N1_60':>7} {'CSR7.5':>7} {'ev (%)':>8} {'dS (cm)':>9} {'S (cm)':>9} {'Estado':<12} | {'Observación':<30} | Referencia")
        for r in rows:
            print(f"{r['top']:g}-{r['bottom']:g} {r['soil']:>6} {fmt(r.get('n1'),2):>7} {fmt(r.get('csr75')):>7} {fmt(r['strain'],scale=100):>8} {fmt(r['settlement'],scale=100):>9} {(fmt(r['cumulative'],scale=100) + ('' if r['cumulative_complete'] else '*')):>9} {r['status']:<12} | {r['observation']:<30} | {r['source']}")
    else:
        print(f"{'z (m)':>11} {'SUCS':>6} {'Ncs':>7} {'FS':>7} {'Dr (%)':>8} "
          f"{'g_lim (%)':>10} {'F_alpha':>8} {'g_max (%)':>10} {'ev (%)':>8} "
          f"{'dS (cm)':>9} {'S (cm)':>9}  {'Estado':<14} | {'Observación':<36} | Referencia")
        for r in rows:
            interval = f"{r['top']:g}-{r['bottom']:g}"
            accumulated = fmt(r['cumulative'], scale=100) + ('' if r['cumulative_complete'] else '*')
            print(f"{interval:>11} {r['soil']:>6} {fmt(r['ncs'], 2):>7} {fmt(r['fs']):>7} "
                  f"{fmt(r['dr'], scale=100):>8} {fmt(r['gamma_lim'], scale=100):>10} "
                  f"{fmt(r['f_alpha']):>8} {fmt(r['gamma_max'], scale=100):>10} "
                  f"{fmt(r['strain'], scale=100):>8} {fmt(r['settlement'], scale=100):>9} "
                  f"{accumulated:>9}  {r['status']:<14} | {r['observation']:<36} | {r['source']}")
    print('\nAsentamientos por bandas:')
    for a, b, total, missing in settlement_bands(rows):
        flag = f' (parcial; {missing:g} m sin evaluar)' if missing else ''
        print(f'  {a:g}-{b:g} m: {total*100:.3f} cm{flag}')
    missing = sum(r['bottom']-r['top'] for r in rows if r['settlement'] is None)
    label = 'Suma parcial estimada' if missing else 'Asentamiento total estimado'
    print(f"{label} = {rows[-1]['cumulative']*100:.3f} cm")
    print(f'Espesor sin estimar: {missing:g} m')
    if any(r['observation'] == 'Cota superior 0.1 %' for r in rows):
        print('Tokimatsu y Seed: el acumulado incluye las cotas superiores de 0.1 % indicadas; no es una cota del perfil completo.')
    print('CL y no saturados: cero únicamente para la reconsolidación granular saturada.')
    if missing:
        print('* Acumulado incompleto; no equivale al asentamiento total.')


LPI_HEADERS = {
    'method': 'Método del índice', 'fs_method': 'Método FS',
    'top': 'Desde (m)', 'bottom': 'Hasta (m)', 'fs': 'Factor de seguridad',
    'lpi_min': 'Aporte mínimo al LPI', 'lpi_max': 'Aporte máximo al LPI',
    'cumulative_min': 'LPI mínimo acumulado', 'cumulative_max': 'LPI máximo acumulado',
}


def presentation_rows(rows: Sequence[Mapping[str, object]]) -> list[dict[str, object]]:
    """Nombres de las tres columnas de interpretación en formatos tabulares."""
    headers = {}
    if rows and all(r.get('method') == 'iwasaki-1984-lpi' for r in rows):
        headers.update(LPI_HEADERS)
    result = []
    for row in rows:
        clean = {}
        for k, v in row.items():
            if k in {'saturated', 'cumulative_complete'} or k.endswith((' preliminar', ' completo')) or isinstance(v, bool):
                continue
            if k in {'method', 'fs_method', 'Método FS'} and isinstance(v, str):
                v = method_label(v)
            if k == 'layer_index':
                v = int(v) if v is not None else None
            clean[headers.get(k, column_label(k))] = v
        if row.get('cumulative_complete') is False:
            clean['Observación'] = '; '.join(filter(None, [str(clean.get('Observación', '')), 'Acumulado incompleto']))
        incomplete = [method_label(k.removesuffix(' completo')) for k, v in row.items() if k.endswith(' completo') and v is False]
        if incomplete:
            clean['Observación'] = 'Acumulado incompleto: ' + '; '.join(incomplete)
        result.append(clean)
    return result


def export_results(rows: Sequence[Mapping[str, object]], path: Path) -> None:
    """CSV o JSON; None se conserva como celda vacía o null, respectivamente."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix.lower() == '.json':
        path.write_text(json.dumps([dict(row) for row in rows], ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')
    elif path.suffix.lower() == '.csv':
        rows = presentation_rows(rows)
        fields = list(dict.fromkeys(key for row in rows for key in row))
        with path.open('w', encoding='utf-8-sig', newline='') as file:
            writer = csv.DictWriter(file, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
    else:
        raise ValueError('Formato de exportación no admitido; usar .csv o .json')

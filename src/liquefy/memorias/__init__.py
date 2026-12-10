"""Memorias de cálculo reproducibles a partir de una corrida guardada."""
import argparse
import csv
import json
import re
from html import escape
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from ..parameters import project_info, spt_options, advanced_options, fs_criteria
from ..progress import ProgressCallback, notify
from ..presentation import method_label, NOTES, GENERAL_NOTE, column_label, internal_headers
from ..report import LPI_HEADERS
from .formulas import METHODS, DESCRIPTIONS, ASSUMPTIONS, STEPS
from .notation import NOTATION

ASSETS = Path(__file__).resolve().parent / 'assets'


def render_formulas(formulas: list[str], folder: Path) -> dict[str, str]:
    """Mismo flujo de muros: LuaLaTeX, PDF multipágina y SVG vectorial MuPDF."""
    import pymupdf
    if not shutil.which('latexmk') or not shutil.which('lualatex'):
        raise RuntimeError('Se requiere TeX Live: latexmk, lualatex, standalone, amsmath y amssymb.')
    unique = list(dict.fromkeys(formulas))
    folder.mkdir(parents=True, exist_ok=True)
    tex = '\n'.join([r'\documentclass[12pt,border=2pt,multi=formula]{standalone}',r'\usepackage{amsmath,amssymb}',r'\newenvironment{formula}{}{}',r'\begin{document}', *[r'\begin{formula}$\displaystyle '+f+r'$\end{formula}' for f in unique], r'\end{document}'])
    (folder/'formulas.tex').write_text(tex, encoding='utf-8')
    with TemporaryDirectory() as temp:
        root = Path(temp)
        (root/'formulas.tex').write_text(tex,encoding='utf-8')
        result = subprocess.run(['latexmk','-norc','-lualatex','-interaction=nonstopmode','-halt-on-error','formulas.tex'],cwd=root,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180)
        if result.returncode:
            raise RuntimeError('Error en LuaLaTeX:\n'+result.stdout[-5000:])
        with pymupdf.open(root/'formulas.pdf') as pdf:
            if len(pdf) != len(unique):
                raise RuntimeError('Número incorrecto de páginas de fórmulas.')
            result_paths = {}
            for index,(f,page) in enumerate(zip(unique,pdf,strict=True),1):
                path = folder/f'formula_{index:03}.svg'
                # MuPDF entrega dimensiones en puntos PDF, pero sin unidades SVG;
                # el navegador/WeasyPrint las interpreta como píxeles (75% de tamaño).
                # Declarar unidades físicas, preservando viewBox y proporciones.
                image = page.get_svg_image(text_as_path=True)
                image = re.sub(r'(<svg\b[^>]*?\bwidth=")([0-9.]+)(")', r'\g<1>\g<2>pt\3', image, count=1)
                image = re.sub(r'(<svg\b[^>]*?\bheight=")([0-9.]+)(")', r'\g<1>\g<2>pt\3', image, count=1)
                path.write_text(image, encoding='utf-8')
                result_paths[f] = 'formulas/'+path.name
    return result_paths


def read_csv(path: Path) -> list[dict[str,str]]:
    with path.open(encoding='utf-8-sig',newline='') as handle:
        return [internal_headers(row, summary=path.stem.startswith('resumen_')) for row in csv.DictReader(handle)]


def table_html(rows: list[dict], fields: list[tuple[str,str,float]], *, shaded: bool = True, summary: bool = False) -> str:
    def cell(row, key, scale):
        value = row.get(key)
        if value is None or value == '': return '—'
        try:
            return f'{float(value)*scale:.3f}'
        except (ValueError, TypeError):
            return escape(str(value))
    head = ''.join(f'<th>{escape(label)}</th>' for _,label,_ in fields)
    body = []
    for row in rows:
        prelim = row.get('state') == 'preliminary' or (row.get('fs') not in (None,'') and bool(row.get('warning')) and 'settlement' not in row) or row.get('Observación') == 'FS preliminar'
        cls = ' class="preliminary"' if shaded and prelim and not summary else ''
        marked = row.get('_preliminary_columns', set()) if shaded and summary else set()
        cells = []
        for key, _, scale in fields:
            cell_cls = ' class="preliminary-cell"' if key in marked and row.get(key) not in (None, '') else ''
            cells.append(f'<td{cell_cls}>{cell(row,key,scale)}</td>')
        body.append(f'<tr{cls}>'+''.join(cells)+'</tr>')
    weights = [3.5 if key in ('Referencia','Observación') else 1.65 if key in ('Estado','fs_method','Método FS') else 2.0 if len(label)>25 else 1.0 for key,label,_ in fields]
    cols = '<colgroup>'+''.join(f'<col style="width:{100*w/sum(weights):.2f}%">' for w in weights)+'</colgroup>'
    return '<table>'+cols+'<thead><tr>'+head+'</tr></thead><tbody>'+''.join(body)+'</tbody></table>'


def fields(*spec):
    return [(v,column_label(v),1.) if isinstance(v,str) else v for v in spec]


BASE = fields(('top','Desde (m)',1),('bottom','Hasta (m)',1),('soil','SUCS',1))
INTERPRET = fields('Estado','Observación','Referencia')
FS_CORR = BASE+fields(('n','N',1),('fc','FC (%)',1),('ce','CE',1),('cb','CB',1),('cr','CR',1),('cs','CS',1),('cn','CN',1),('n60','N60',1),('n1','N1 / (N1)60',1),('ncs','Ncs',1),('na','Na',1))
FS_RESULT = BASE+fields(('sigma','σv (kPa)',1),('u','u (kPa)',1),('effective','σ′v (kPa)',1),('rd','rd',1),('csr','CSR',1),('crr75','CRR7.5',1),('msf','MSF',1),('ksigma','Kσ',1),('kalpha','Kα',1),('crr','CRR',1),('fs','FS',1))+INTERPRET
SET_RESULT = BASE+fields(('ncs','Ncs',1),('fs','FS',1),('dr','Dr (%)',100),('gamma_lim','γlim (%)',100),('f_alpha','Fα',1),('gamma_max','γmáx (%)',100),('strain','εv (%)',100),('settlement','ΔS (cm)',100),('cumulative','S conocido (cm)',100))+INTERPRET
TS_RESULT = BASE+fields(('n1','(N1)60',1),('csr75','CSR7.5',1),('strain','εv (%)',100),('settlement','ΔS (cm)',100),('cumulative','S conocido (cm)',100))+INTERPRET


def make_table(title, rows, columns, *, summary=False):
    return {'title':title,'html':table_html(rows,[c for c in columns if any(r.get(c[0]) not in (None,'') for r in rows)], summary=summary)}


def generate(run: Path, *, progress: ProgressCallback | None = None) -> Path:
    from jinja2 import Environment, FileSystemLoader, select_autoescape
    from weasyprint import HTML
    notify(progress, 0, 'Leyendo resultados y preparando memoria')
    run = run.resolve()
    data = json.loads((run/'entrada.json').read_text(encoding='utf-8'))['data']
    out = run/'memoria'
    out.mkdir(exist_ok=True)
    shutil.copytree(ASSETS, out/'assets', dirs_exist_ok=True)
    csv_dir, png_dir = run/'csv', run/'png'
    sections = []
    all_formulas = []
    for path in sorted(csv_dir.glob('*.csv')):
        stem = path.stem
        if stem in {'fs_todos','asentamientos_todos','resultados_todos'} or stem.startswith(('resumen_', 'lpi_iwasaki_')): continue
        if stem.startswith('fs_'):
            key = stem[3:]; title = method_label(key); fs_key = None
        elif stem.startswith('settlement_'):
            key, _, fs_key = stem[len('settlement_'):].partition('_'); title = method_label(stem[len('settlement_'):])
        elif stem == 'lpi_iwasaki':
            key = 'iwasaki-1984-lpi'; title = 'Iwasaki et al. (1984) — Índice de potencial de licuefacción (LPI)'; fs_key = None
        else: continue
        _, reference, _ = METHODS[key]
        steps = STEPS[key]
        formulas = [f for _, _, _, f in steps]
        description = DESCRIPTIONS[key]
        rows = read_csv(path)
        # Tokimatsu–Yoshimi usa su propia corrección; no atribuirle N60 NCEER.
        if stem.startswith('fs_'):
            tables = [make_table('Correcciones del SPT',rows,FS_CORR),make_table('Resultados del factor de seguridad',rows,FS_RESULT)]
        elif key == 'iwasaki-1984-lpi':
            inverse = {v: k for k, v in LPI_HEADERS.items()}
            rows = [{inverse.get(k, k): v for k, v in row.items()} for row in rows]
            lpi_columns = fields(('top','Desde (m)',1), ('bottom','Hasta (m)',1), ('fs','Factor de seguridad',1), ('lpi_min','Aporte mínimo al LPI',1), ('lpi_max','Aporte máximo al LPI',1), ('cumulative_min','LPI mínimo acumulado',1), ('cumulative_max','LPI máximo acumulado',1)) + INTERPRET
            tables = [make_table(f'Aportes al índice por intervalo — {label}', [r for r in rows if r['fs_method'] == label], lpi_columns) for label in dict.fromkeys(r['fs_method'] for r in rows)]
        else:
            tables = [make_table('Resultados de reconsolidación',rows,TS_RESULT if key=='tokimatsu-seed' else SET_RESULT)]
        table_note = NOTES[key]
        if fs_key in NOTES:
            table_note = table_note.rstrip('.') + '; ' + NOTES[fs_key].removeprefix('Preliminar: ')
        if key == 'ishihara-yoshimine' and fs_key == 'youd':
            table_note += ' La compatibilidad de Ncs es aproximada.'
        if stem.startswith('settlement_'):
            table_note += ' Un valor sin estimar no equivale a cero; el acumulado conocido suma solo los aportes disponibles.'
        if key == 'iwasaki-1984-lpi':
            table_note += ' Los extremos representan aportes por FS no disponible; no son intervalos de confianza.'
        for table in tables:
            table['note'] = table_note
        plot = png_dir/f'{stem}.png'
        if not plot.is_file(): raise FileNotFoundError(plot)
        (out/'graficos').mkdir(exist_ok=True)
        shutil.copy2(plot,out/'graficos'/plot.name)
        if key == 'iwasaki-1984-lpi':
            title = 'Iwasaki et al. (1984) — LPI'
        assumptions = ASSUMPTIONS[key]
        if key == 'ishihara-yoshimine' and fs_key != 'youd':
            assumptions = assumptions.replace(' La transferencia de Ncs de Youd es aproximada.', '').replace('; la transferencia de Ncs de Youd es aproximada.', '.')
        plots = [dict(path='graficos/'+plot.name, title='Perfil de resultados — '+title)]
        if stem.startswith('fs_'):
            diagnostic=png_dir/f'diagnostico_{key}.png'
            if diagnostic.is_file():
                shutil.copy2(diagnostic,out/'graficos'/diagnostic.name)
                plots.append(dict(path='graficos/'+diagnostic.name,title='SPT, esfuerzos y demanda/resistencia — '+title,orientation='landscape'))
        if key == 'iwasaki-1984-lpi':
            individual = sorted(png_dir.glob('lpi_iwasaki_*.png'))
            if individual:
                plots = []
                for item in individual:
                    shutil.copy2(item, out/'graficos'/item.name)
                    plots.append(dict(path='graficos/'+item.name, title='Perfil del LPI — '+method_label(item.stem.removeprefix('lpi_iwasaki_'))))
        sections.append(dict(plots=plots,title=title,description=description,reference=reference,formulas=formulas,steps=steps,assumptions=assumptions,tables=tables,plot='graficos/'+plot.name,orientation='landscape' if stem.startswith('settlement_') else 'portrait',subtitle='Índice de potencial de licuefacción (Liquefaction Potential Index)' if key=='iwasaki-1984-lpi' else ''))
        all_formulas.extend(formulas)
    if not sections: raise ValueError('No se encontraron resultados individuales.')
    # Orden: desencadenamiento, asentamiento, índice complementario.
    sections.sort(key=lambda s: 2 if s['title'].startswith('Iwasaki') else 1 if 'Reconsolidación' in s['tables'][0]['title'] or s['tables'][0]['title']=='Resultados de reconsolidación' else 0)
    notify(progress, 25, 'Compilando formulaciones LaTeX y SVG')
    svg = render_formulas(all_formulas,out/'formulas')
    for section in sections:
        section['steps'] = [dict(title=t, application=a, reference=r, image=svg[f]) for t,a,r,f in section['steps']]
    notify(progress, 50, 'Preparando tablas comparativas')
    names = {'resumen_fs':'Comparación de factores de seguridad','resumen_asent_parcial':'Comparación de asentamientos parciales','resumen_asent_acumulado':'Comparación de acumulados conocidos','resumen_lpi':'Comparación del LPI'}
    summaries = []
    prelim_by_label = {}
    for path in csv_dir.glob('fs_*.csv'):
        if path.stem == 'fs_todos': continue
        prelim_by_label[method_label(path.stem[3:])] = {(float(r['top']),float(r['bottom'])) for r in read_csv(path) if r.get('fs') and r.get('warning')}
    for path in csv_dir.glob('settlement_*.csv'):
        rows = read_csv(path)
        label = method_label(path.stem[len('settlement_'):])
        prelim_by_label[label+' (cm)'] = {(float(r['top']),float(r['bottom'])) for r in rows if r.get('state')=='preliminary'}
        prelim_by_label[label+' — conocido (cm)'] = {(float(r['top']),float(r['bottom'])) for r in rows if any(p.get('state')=='preliminary' and float(p['bottom'])<=float(r['bottom']) for p in rows)}
    lpi_preliminary = {
        r['fs_method'] for r in read_csv(csv_dir/'lpi_iwasaki.csv')
        if r.get('Observación') == 'FS preliminar'
    } if (csv_dir/'lpi_iwasaki.csv').exists() else set()
    for key,title in names.items():
        path = csv_dir/f'{key}.csv'
        if not path.exists(): continue
        rows = read_csv(path)
        if not rows: continue
        columns = list(rows[0])
        for row in rows:
            if 'top (m)' in row:
                interval = (float(row['top (m)']),float(row['bottom (m)']))
                row['_preliminary_columns'] = {c for c in columns if interval in prelim_by_label.get(c,set())}
            elif key=='resumen_lpi' and row.get('Método FS') in lpi_preliminary:
                row['_preliminary_columns'] = {'LPI mínimo', 'LPI máximo'}
        # Limitar la anchura; repetir identificadores si hay muchas series.
        fixed = [c for c in ('top (m)','bottom (m)','SUCS','Método FS') if c in columns]
        variable = [c for c in columns if c not in fixed]
        for start in range(0,len(variable),5):
            table = make_table(title,rows,fields(*(fixed+variable[start:start+5])), summary=True)
            table['subtitle'] = 'Índice de potencial de licuefacción (Liquefaction Potential Index)' if key=='resumen_lpi' else ''
            table['summary'] = True
            table['note'] = GENERAL_NOTE
            if key == 'resumen_asent_acumulado': table['note'] += ' Los acumulados conocidos suman solo los aportes disponibles.'
            if key.startswith('resumen_asent') and any('Tokimatsu y Seed (1987)' in c for c in columns): table['note'] += ' Tokimatsu y Seed incluye cotas superiores de deformación donde se indican en su tabla individual.'
            if key == 'resumen_lpi': table['note'] += ' Los extremos del LPI reflejan aportes por FS sin estimar, no incertidumbre estadística.'
            summaries.append(table)
    comparisons = []
    for name,title in [('comparacion_fs','Comparación de factores de seguridad'),('comparacion_asentamientos','Comparación de asentamientos')]:
        path = png_dir/f'{name}.png'
        if path.is_file():
            shutil.copy2(path,out/'graficos'/path.name)
            comparisons.append(dict(title=title,path='graficos/'+path.name,orientation='landscape' if name=='comparacion_asentamientos' else 'portrait'))
    if len(list(png_dir.glob('lpi_iwasaki_*.png'))) > 1:
        comparisons.append(dict(title='Comparación del índice de potencial de licuefacción (LPI)', path='graficos/lpi_iwasaki.png', orientation='portrait'))
    notify(progress, 65, 'Construyendo memoria HTML')
    params = [('Magnitud Mw',data['mw']),('Aceleración máxima PGA (g)',data['pga']),('Napa freática (m)',data['water']),('NF durante el ensayo (m)',data['test_water']),('Eficiencia energética (%)',data['er']),('Presión de referencia (kPa)',data['pa']),('Peso unitario del agua (kN/m³)',data['gamma_w'])]
    params += [('Inclinación del terreno', '0° (campo libre)'), ('Sobrecarga superficial', '0 kPa'), ('Presión de poros', 'Hidrostática'), ('Punto de evaluación', 'Centro de cada intervalo'), ('Alcance de asentamientos', 'Reconsolidación granular saturada')]
    info=project_info(data); opts=spt_options(data); adv=advanced_options(data)
    general=[('Nombre del proyecto',info['name'] or '—'),('Profesional responsable',info['engineer'] or '—'),('Fecha',info['date'])]
    params += [('Diámetro de perforación (mm)',opts['borehole_mm']),('Muestreador','Cuchara partida estándar '+('con revestimiento' if opts['liner'] else 'sin revestimiento')),('CS',1. if opts['liner'] else opts['cs_unlined']),('Longitud de barras (m)',f"zSPT + {opts['rod_value']:g}" if opts['rod_mode']=='offset' else f"{opts['rod_value']:g} (fija)"),('Kσ — Youd',adv['youd_ksigma']),('Kσ — BI2014', 'Automático' if adv['bi_ksigma'] is None else adv['bi_ksigma']),('Kα — Youd y BI2014',adv['kalpha']),('Profundidad investigada (m)',data['layers'][-1]['bottom']),('Discretización','Intervalos del perfil; división en la napa freática')]
    params = [(k, f'{v:.3f}' if isinstance(v,(int,float)) else v) for k,v in params]
    criteria=fs_criteria(data)
    profile = table_html(data['layers'],BASE+fields(('n','N',1),('fc','FC (%)',1),('gamma_nat','γnat (kN/m³)',1),('gamma_sat','γsat (kN/m³)',1)))
    env = Environment(loader=FileSystemLoader(ASSETS),autoescape=select_autoescape(['html']))
    html = env.get_template('memoria.html').render(run=run.name,parameters=params,general=general,criteria=criteria,profile=profile,notation=NOTATION,sections=sections,summaries=summaries,comparisons=comparisons)
    path = out/'memoria.html'; path.write_text(html,encoding='utf-8')
    notify(progress, 75, 'Renderizando memoria PDF')
    pdf = out/'memoria.pdf'; HTML(filename=str(path)).write_pdf(pdf)
    notify(progress, 100, 'Memoria generada')
    return pdf


def cli() -> None:
    parser = argparse.ArgumentParser(description='Generar memoria de una corrida existente.')
    parser.add_argument('run',nargs='?',type=Path)
    args = parser.parse_args()
    runs = sorted(p for p in Path("output").glob('resultados_*') if (p/'entrada.json').is_file())
    run = args.run or (runs[-1] if runs else None)
    if run is None: parser.error('No hay corridas; ejecutar uv run alf primero.')
    print(f'Memoria: {generate(run)}')

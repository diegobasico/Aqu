from collections.abc import Sequence
from pathlib import Path

from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from .presentation import method_label
from .models import FSResult, SettlementResult
from .indices import LPIResult


def _profile_axis(ax: Axes, bottom: float, water: float | None) -> None:
    ax.set_ylim(bottom, 0)
    ax.grid(axis='y', alpha=0.22)
    if water is not None and 0 <= water <= bottom:
        ax.axhline(water, color='#346e9c', linestyle=':', linewidth=1.4, zorder=4)
        ax.annotate(f'NF = {water:.2f} m', xy=(.98, water),
                    xycoords=ax.get_yaxis_transform(), xytext=(0, 4),
                    textcoords='offset points', ha='right', va='bottom',
                    fontsize=8, color='#346e9c', zorder=5)


def _legend(figure: Figure, water: float | None, bottom: float, *, cumulative: bool = False) -> None:
    handles: list[Line2D | Patch] = [
        Line2D([], [], color='#253f59', lw=2, label='Estimado'),
        Line2D([], [], color='#253f59', ls='--', label='Preliminar'),
        Patch(facecolor='#eeeeee', label='Excluido / sin cálculo' if cumulative else 'Excluido del mecanismo'),
    ]
    if not cumulative:
        handles.append(Patch(facecolor='#bdbdbd', hatch='//', label='Sin estimación'))
    if cumulative:
        handles.append(Line2D([], [], color='#253f59', ls='-.', label='Acumulado incompleto'))
    if water is not None and 0 <= water <= bottom:
        handles.append(Line2D([], [], color='#346e9c', ls=':', label=f'NF = {water:.2f} m'))
    figure.legend(handles=handles, loc='lower center', bbox_to_anchor=(.5,.012), ncol=2, fontsize=8, frameon=False)


def _step_profile(ax: Axes, segments: Sequence[tuple[float, float, float | None, str]], color: str) -> None:
    """Conectar únicamente intervalos numéricos contiguos, sin marcadores."""
    previous: tuple[float, float, str] | None = None
    for top, bottom, value, style in segments:
        if value is None:
            previous = None
            continue
        if previous is not None:
            end, last, last_style = previous
            if abs(top - end) < 1e-8 and value != last:
                ax.plot([last, value], [top, top], color=color,
                        ls='--' if '--' in (last_style, style) else style, lw=1.6)
        ax.plot([value, value], [top, bottom], color=color, ls=style, lw=2)
        previous = (bottom, value, style)


def fs_figure(
    rows: Sequence[FSResult], lower: float = 1.0, upper: float = 1.20,
    *, water: float | None = None,
) -> Figure:
    """Figura reutilizable en una GUI, sin pyplot ni backend interactivo global."""
    if not rows:
        raise ValueError('Sin resultados FS')
    if not 0 < lower < upper:
        raise ValueError('Límites FS inválidos')
    figure = Figure(figsize=(7.2, 8.2))
    ax = figure.add_subplot(111)
    values = [fs for row in rows if (fs := row['fs']) is not None]
    xmax = max(1.6, upper * 1.1, max(values, default=0) * 1.1)
    for lo, hi, color in ((0, lower, '#f8dedc'), (lower, upper, '#fff0c7'), (upper, xmax, '#e4f1e4')):
        ax.axvspan(lo, hi, color=color, zorder=0)
    for limit in (lower, upper):
        ax.axvline(limit, color='#6b5b53', ls='--', lw=1)
        ax.text(limit, .98, f'{limit:.2f}', transform=ax.get_xaxis_transform(), rotation=90, ha='right', va='top', fontsize=8)
    for row in rows:
        a, b, fs = row['top'], row['bottom'], row['fs']
        if fs is None:
            excluded = row['state'] in ('unsaturated', 'not_applicable')
            ax.axhspan(a, b, facecolor='#eeeeee' if excluded else '#bdbdbd', hatch=None if excluded else '//', alpha=0.9 if excluded else 0.65)
            continue
    _step_profile(ax, [(r['top'], r['bottom'], r['fs'], '--' if r['warning'] else '-') for r in rows], '#253f59')
    ax.set(xlim=(0, xmax), xlabel='Factor de seguridad', ylabel='Profundidad (m)')
    _profile_axis(ax, rows[-1]['bottom'], water)
    figure.suptitle(f"Factor de seguridad — {method_label(rows[0]['method'])}")
    _legend(figure, water, rows[-1]['bottom'])
    figure.tight_layout(rect=(0, 0.10, 1, 0.94))
    return figure


def settlement_figure(rows: Sequence[SettlementResult], *, water: float | None = None) -> Figure:
    """Deformación (%), aporte (cm) y acumulado conocido (cm)."""
    if not rows:
        raise ValueError('Sin resultados de asentamiento')
    figure = Figure(figsize=(10.5, 8.2))
    ax_strain = figure.add_subplot(131)
    ax_settlement = figure.add_subplot(132, sharey=ax_strain)
    ax_cumulative = figure.add_subplot(133, sharey=ax_strain)
    axes = (ax_strain, ax_settlement, ax_cumulative)
    previous = 0.0
    for row in rows:
        a, b = row['top'], row['bottom']
        state = row['state']
        linestyle = '--' if state == 'preliminary' else '-'
        for ax in axes:
            if state in ('unknown', 'excluded'):
                ax.axhspan(a, b, color='#eeeeee', alpha=.9)
        cumulative = row['cumulative']
        if row['cumulative_complete']:
            ax_cumulative.plot([100*previous,100*cumulative], [a,b], color='#253f59', linestyle=linestyle, lw=2)
        elif row['settlement'] is not None:
            ax_cumulative.plot([100*previous,100*cumulative], [a,b], color='#253f59', linestyle='-.', lw=2)
        previous = cumulative
    for ax, values in ((ax_strain, [r['strain'] for r in rows]), (ax_settlement, [r['settlement'] for r in rows])):
        segments = [(r['top'], r['bottom'], None if v is None else 100*v, '--' if r['state'] == 'preliminary' else '-') for r, v in zip(rows, values, strict=True)]
        _step_profile(ax, segments, '#253f59')
    for ax, label in zip(axes, ('Deformación volumétrica (%)', 'Asentamiento parcial (cm)', 'Acumulado conocido (cm)')):
        ax.set(xlabel=label, xlim=(0,None))
        _profile_axis(ax, rows[-1]['bottom'], water)
    ax_strain.set_ylabel('Profundidad (m)')
    ax_settlement.tick_params(labelleft=False)
    ax_cumulative.tick_params(labelleft=False)
    figure.suptitle(f"Reconsolidación — {method_label(rows[0]['method'])}\nFactor de seguridad: {method_label(rows[0]['fs_method'])}")
    _legend(figure, water, rows[-1]['bottom'], cumulative=True)
    figure.tight_layout(rect=(0,.11,1,.91))
    return figure


GRAPH_DPI = 600


def save_figure(figure, path):
    # El PDF conserva líneas y texto vectoriales; PNG conserva resolución de 600 dpi.
    figure.savefig(path, dpi=GRAPH_DPI)
    figure.savefig(path.with_suffix('.pdf'), dpi=GRAPH_DPI)
    figure.clear()


def plot_fs(rows: Sequence[FSResult], path: Path, lower: float = 1.00, upper: float = 1.20,
            *, water: float | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    save_figure(fs_figure(rows, lower, upper, water=water), path)


def plot_settlement(rows: Sequence[SettlementResult], path: Path, *, water: float | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    save_figure(settlement_figure(rows, water=water), path)


def comparison_figure(groups: dict[str, Sequence[FSResult]], *, water: float,
                      lower: float = 1., upper: float = 1.2) -> Figure:
    """Perfil comparativo; no unir intervalos sin resultado."""
    fig = Figure(figsize=(9,8))
    ax = fig.add_subplot(111)
    for j,(label,rows) in enumerate(groups.items()):
        color = f'C{j%10}'
        ax.plot([],[],color=color,label=method_label(label))
        _step_profile(ax, [(r['top'], r['bottom'], r['fs'], '--' if r['warning'] else '-') for r in rows], color)
    for x in (lower,upper):
        ax.axvline(x,color='0.4',ls=':',lw=1,label=f'FS = {x:g}')
    ax.set(xlabel='Factor de seguridad',ylabel='Profundidad (m)',xlim=(0,None))
    _profile_axis(ax,max(r[-1]['bottom'] for r in groups.values()),water)
    ax.legend(loc='best',fontsize=8)
    ax.set_xlim(0, max(upper * 1.1, ax.get_xlim()[1]))
    fig.suptitle('Comparación de FS')
    fig.text(.5,.936,'FS: factor de seguridad',ha='center',fontsize=9)
    ax.plot([], [], color='0.3', ls='--', label='Preliminar')
    ax.legend(loc='best',fontsize=8)
    fig.tight_layout(rect=(0,.02,1,.91))
    return fig


def settlement_comparison_figure(groups: dict[str, Sequence[SettlementResult]], *, water: float) -> Figure:
    fig = Figure(figsize=(13, 8))
    strain, partial, acc = fig.subplots(1, 3, sharey=True)
    for j, (label, rows) in enumerate(groups.items()):
        color = f'C{j%10}'
        strain.plot([], [], color=color, label=method_label(label))
        for axis, values in ((strain, [r['strain'] for r in rows]), (partial, [r['settlement'] for r in rows])):
            _step_profile(axis, [(r['top'], r['bottom'], None if v is None else 100*v, '--' if r['state'] == 'preliminary' else '-') for r, v in zip(rows, values, strict=True)], color)
        previous = 0.
        for r in rows:
            a, b = r['top'], r['bottom']
            ls = '--' if r['state'] == 'preliminary' else '-'
            current = r['cumulative']
            # No unir tramos desconocidos ni representarlos como cero.
            if r['settlement'] is not None:
                acc.plot([100*previous, 100*current], [a, b], color=color,
                         ls=ls if r['cumulative_complete'] else '-.', lw=2)
            previous = current
    intervals = {(r['top'],r['bottom']) for rows in groups.values() for r in rows}
    for a,b in sorted(intervals):
        matching = [r for rows in groups.values() for r in rows if (r['top'],r['bottom']) == (a,b)]
        if len(matching) == len(groups) and all(r['state'] in ('excluded','unknown') for r in matching):
            for axis in (strain,partial,acc):
                axis.axhspan(a,b,color='#eeeeee',zorder=0)
    for axis, xlabel in ((strain, 'Deformación volumétrica (%)'),
                         (partial, 'Asentamiento parcial (cm)'),
                         (acc, 'Acumulado conocido (cm)')):
        axis.set(xlabel=xlabel, xlim=(0, None))
        _profile_axis(axis, max(r[-1]['bottom'] for r in groups.values()), water)
    strain.set_ylabel('Profundidad (m)')
    handles = strain.get_legend_handles_labels()[0]
    handles.extend([Line2D([], [], color='0.3', ls='--', label='Preliminar'),
                    Line2D([], [], color='0.3', ls='-.', label='Acumulado incompleto'),
                    Patch(facecolor='#eeeeee', label='Excluido / sin cálculo en todos'),
                    Line2D([], [], color='0.3', ls='none', label='Huecos: sin estimación')])
    fig.legend(handles=handles, loc='lower center', bbox_to_anchor=(.5,.012), fontsize=8, ncol=2, frameon=False)
    fig.suptitle('Comparación de asentamientos')
    fig.tight_layout(rect=(0, .16, 1, .95))
    return fig


def lpi_figure(groups: dict[str, Sequence[LPIResult]], *, water: float | None = None) -> Figure:
    """Aporte acumulado mínimo/máximo; bandas por FS faltantes."""
    fig = Figure(figsize=(8, 8))
    ax = fig.add_subplot(111)
    for j, (name, rows) in enumerate(groups.items()):
        z = [0.] + [r['bottom'] for r in rows]
        low = [0.] + [r['cumulative_min'] for r in rows]
        high = [0.] + [r['cumulative_max'] for r in rows]
        ax.plot(low, z, color=f'C{j%10}', label=method_label(name))
        ax.plot(high, z, color=f'C{j%10}', ls='--')
        ax.fill_betweenx(z, low, high, color=f'C{j%10}', alpha=.1)
    ax.set(xlabel='LPI acumulado', ylabel='Profundidad (m)', ylim=(20,0), xlim=(0,None))
    _profile_axis(ax, 20., water)
    handles, _ = ax.get_legend_handles_labels()
    handles.append(Patch(facecolor='#dddddd', label='Rango por FS sin estimar (no estadístico)'))
    ax.legend(handles=handles, fontsize=8)
    fig.suptitle('Iwasaki et al. (1984) — LPI')
    fig.text(.5,.935,'Índice de potencial de licuefacción (Liquefaction Potential Index)',ha='center',fontsize=9)
    fig.tight_layout(rect=(0,.02,1,.91))
    return fig


def diagnostic_figure(rows: Sequence[FSResult], *, water: float | None = None) -> Figure:
    """Perfiles requeridos por la tarea: SPT, tensiones y demanda/resistencia."""
    if not rows:
        raise ValueError('Sin resultados FS')
    fig = Figure(figsize=(11.4, 8.2))
    axes = fig.subplots(1, 3, sharey=True)
    specs = [
        [('n', 'N-SPT campo'), ('n60', 'N60'), ('n1', 'N1' if rows[0]['method']=='tokimatsu-yoshimi-1983' else '(N1)60'), ('ncs', '(N1)60cs'), ('na', 'Na')],
        [('sigma', 'σv'), ('effective', 'σ′v'), ('u', 'u')],
        [('csr', 'CSR'), ('crr', 'CRR corregida')],
    ]
    for axis, fields, xlabel in zip(axes, specs, ['Golpes', 'Esfuerzo (kPa)', 'Relación de esfuerzos'], strict=True):
        for j,(key,label) in enumerate(fields):
            if not any(r.get(key) is not None for r in rows):
                continue
            color=f'C{j}'
            axis.plot([], [], color=color, label=label)
            _step_profile(axis, [(r['top'],r['bottom'],r.get(key),'--' if key=='crr' and r['warning'] else '-') for r in rows],color)
        _profile_axis(axis, rows[-1]['bottom'], water)
        axis.set(xlabel=xlabel, xlim=(0,None)); axis.legend(loc='best',fontsize=8)
    axes[0].set_ylabel('Profundidad (m)')
    fig.suptitle('SPT, esfuerzos y demanda/resistencia — '+method_label(rows[0]['method']))
    fig.text(.5,.02,'CSR y CRR corresponden al escenario sísmico analizado; discontinuidades: valor no disponible.',ha='center',fontsize=8)
    fig.tight_layout(rect=(0,.045,1,.95))
    return fig

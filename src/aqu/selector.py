"""Selector de consola sin dependencias, Windows y POSIX."""
from collections.abc import Sequence
import os
import sys
from shutil import get_terminal_size
from textwrap import wrap

from .compatibility import toggle_error, selection_notices, selected_methods


def _read_key() -> str:
    if os.name == 'nt':
        import msvcrt
        key = msvcrt.getwch()
        if key in ('\x00','\xe0'):
            return {'H':'up','P':'down'}.get(msvcrt.getwch(),'')
        return key
    import termios
    import tty
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)
        key = sys.stdin.read(1)
        if key == '\x1b':
            second = sys.stdin.read(1)
            if second == '[':
                return {'A':'up','B':'down'}.get(sys.stdin.read(1),'')
            return ''
        return key
    finally:
        termios.tcsetattr(fd,termios.TCSADRAIN,old)


def selector_lines(
    options: Sequence[tuple[str, str]], selected: set[str], cursor: int,
) -> list[str]:
    """Representación pura: se puede probar sin un terminal."""
    lines = [
        'Análisis de Licuefacción',
        '↑/↓ o j/k navegar | Espacio marcar | Tab marcar/avanzar | Enter ejecutar | Q salir | [-] bloqueado',
    ]
    reasons: list[str] = []
    for prefix, heading in (('fs:', 'Factor de Seguridad'), ('s:', 'Estimación de Asentamientos')):
        lines.extend(('', heading))
        for j, (key, label) in enumerate(options):
            if not key.startswith(prefix):
                continue
            reason = toggle_error(key, selected)
            mark = 'x' if key in selected else '-' if reason else ' '
            if reason and reason not in reasons:
                reasons.append(reason)
            # Una opción marcada puede estar bloqueada para desmarcarse.
            lock = ''
            if reason:
                number = reasons.index(reason) + 1
                lock = f' (bloqueado; {number})' if key in selected else f' ({number})'
            lines.append(f'{">" if j == cursor else " "} [{mark}] {label}{lock}')
    if reasons:
        lines.extend(('', 'Observaciones'))
        lines.extend(f'{i}. {reason}' for i, reason in enumerate(reasons, 1))
    notices = selection_notices(*selected_methods(selected))
    if notices:
        lines.extend(('', 'Compatibilidad de métodos', *notices))
    return lines


def select_methods(options: Sequence[tuple[str, str]], defaults: set[str]) -> list[str]:
    if not options:
        return []
    selected = set(defaults)
    cursor = 0
    previous_lines = 0
    while True:
        if previous_lines:
            # Eliminar también Observaciones cuando desaparecen bloqueos.
            sys.stdout.write(f'\x1b[{previous_lines}A\r\x1b[J')
        width = max(20, get_terminal_size((100, 24)).columns - 1)
        lines = [part for line in selector_lines(options, selected, cursor)
                 for part in ([line] if len(line) <= width else wrap(
                     line, width=width, subsequent_indent='  ', replace_whitespace=False))]
        sys.stdout.write('\n'.join(lines) + '\n')
        sys.stdout.flush()
        previous_lines = len(lines)
        key = _read_key()
        if key in ('up', 'k'):
            cursor = (cursor - 1) % len(options)
        elif key in ('down', 'j'):
            cursor = (cursor + 1) % len(options)
        elif key in ('\t', ' '):
            item = options[cursor][0]
            if toggle_error(item, selected) is None:
                selected.symmetric_difference_update({item})
            if key == '\t':
                cursor = (cursor + 1) % len(options)
        elif key in ('\r', '\n'):
            if selected:
                return [k for k, _ in options if k in selected]
        elif key.lower() == 'q' or key == '\x03':
            return []

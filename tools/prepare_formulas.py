"""Regenerar SVG solo al modificar ecuaciones: uv run --with 'pymupdf>=1.24,<2' python tools/prepare_formulas.py."""
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from alf.memorias import FORMULA_CACHE, formula_cache_key
from alf.memorias.formulas import STEPS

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



def main():
    formulas = list(dict.fromkeys(f for steps in STEPS.values() for _, _, _, f in steps))
    with TemporaryDirectory() as tmp:
        folder = Path(tmp) / 'formulas'
        paths = render_formulas(formulas, folder)
        FORMULA_CACHE.mkdir(parents=True, exist_ok=True)
        names = set()
        for formula, path in paths.items():
            dest = FORMULA_CACHE / (formula_cache_key(formula) + '.svg')
            shutil.copyfile(folder / Path(path).name, dest)
            names.add(dest.name)
        for old in FORMULA_CACHE.glob('*.svg'):
            if old.name not in names:
                old.unlink()
    print(f'{len(formulas)} SVG actualizados.')

if __name__ == '__main__':
    main()

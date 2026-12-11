"""Build a relocatable Windows x64 desktop bundle from the locked project."""
import argparse
from collections import deque
from importlib import metadata
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tomllib
import zipfile
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
DLL_ROOTS = ('libgobject-2.0-0.dll', 'libpango-1.0-0.dll', 'libharfbuzz-0.dll',
             'libharfbuzz-subset-0.dll', 'libfontconfig-1.dll', 'libpangoft2-1.0-0.dll')


def native_closure(bin_dir: Path):
    """Resolve imports and delay imports of the DLLs loaded by WeasyPrint."""
    import pefile
    available = {p.name.lower(): p for p in bin_dir.glob('*.dll')}
    system = Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32'
    visited = set(); result = []; pending = deque(DLL_ROOTS)
    # Optional in newer WeasyPrint releases; include when available.
    if 'libharfbuzz-vector-0.dll' in available:
        pending.append('libharfbuzz-vector-0.dll')
    while pending:
        name = pending.popleft().lower()
        if name in visited: continue
        visited.add(name)
        if name not in available:
            if name.startswith(('api-ms-win-', 'ext-ms-win-')) or (system / name).is_file():
                if name not in DLL_ROOTS: continue
            raise RuntimeError(f'DLL no encontrada en {bin_dir}: {name}')
        path = available[name]
        pe = pefile.PE(str(path), fast_load=True)
        try:
            if pe.FILE_HEADER.Machine != 0x8664:
                raise RuntimeError(f'DLL no x64: {path}')
            pe.parse_data_directories(directories=[1, 13])
            for key in ('DIRECTORY_ENTRY_IMPORT', 'DIRECTORY_ENTRY_DELAY_IMPORT'):
                pending.extend(entry.dll.decode('ascii') for entry in getattr(pe, key, []))
        finally:
            pe.close()
        result.append(path)
    return sorted(result)


def collect_notices(bundle: Path, prefix: Path):
    """Collect installed notices, not an automatic public-distribution clearance."""
    target = bundle / 'third_party_notices'; target.mkdir()
    versions = {}
    for dist in metadata.distributions():
        name = dist.metadata.get('Name')
        if not name: continue
        versions[name] = dist.version
        for file in dist.files or []:
            text = str(file).replace('\\', '/')
            base = file.name.lower()
            if '.dist-info/' not in text: continue
            if '/licenses/' not in text.lower() and not base.startswith(('license','copying','notice','copyright','authors')): continue
            source = dist.locate_file(file)
            if source.is_file():
                dest = target / 'python' / name / text.split('.dist-info/', 1)[-1]
                dest.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(source, dest)
    licenses = prefix / 'share' / 'licenses'
    if not licenses.is_dir():
        raise RuntimeError(f'No se encontraron licencias de MSYS2: {licenses}')
    shutil.copytree(licenses, target / 'msys2', dirs_exist_ok=True)
    (target / 'python-versions.json').write_text(json.dumps(versions, indent=2, sort_keys=True), encoding='utf-8')
    pacman = prefix.parent / 'usr' / 'bin' / 'pacman.exe'
    if pacman.is_file():
        proc = subprocess.run([str(pacman), '-Q'], capture_output=True, text=True, encoding='utf-8', errors='replace', check=True)
        (target / 'msys2-versions.txt').write_text(proc.stdout, encoding='utf-8')
    (target / 'README.txt').write_text('Avisos de las dependencias instaladas durante la construcción (pueden incluir dependencias no distribuidas). Ver RELEASE.md para los requisitos de redistribución y revisión de licencias.\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--msys2-prefix', type=Path, default=Path(r'C:\msys64\ucrt64'))
    args = parser.parse_args()
    if sys.platform != 'win32' or platform.machine().lower() not in ('amd64', 'x86_64') or sys.maxsize <= 2**32:
        raise SystemExit('Construir en Windows x64 con Python x64.')
    os.chdir(ROOT)
    import PyInstaller.__main__
    from aqu import __version__
    from aqu.memorias import FORMULA_CACHE, formula_cache_key
    from aqu.memorias.formulas import STEPS
    project = tomllib.loads((ROOT / 'pyproject.toml').read_text(encoding='utf-8'))['project']
    version = project['version']
    if __version__ != version:
        raise SystemExit('Metadatos de Aqu desactualizados; ejecute uv sync --locked.')
    formulas = {f for steps in STEPS.values() for _, _, _, f in steps}
    missing = [f for f in formulas if not (FORMULA_CACHE / (formula_cache_key(f)+'.svg')).is_file()]
    if missing: raise SystemExit('SVG faltantes: ejecutar tools/prepare_formulas.py en desarrollo.')
    args.msys2_prefix = args.msys2_prefix.resolve()
    dlls = native_closure(args.msys2_prefix / 'bin')
    print(f'Dependencias nativas de WeasyPrint: {len(dlls)} DLL.')
    dist = ROOT / 'dist'; dist.mkdir(exist_ok=True)
    archive = dist / f'Aqu-{version}-windows-x64.zip'
    checksum = archive.with_suffix('.zip.sha256')
    # Do not leave an old archive masquerading as this build if a later stage fails.
    archive.unlink(missing_ok=True); checksum.unlink(missing_ok=True)
    icon = ROOT / 'src/aqu/gui/assets/aqu.ico'
    PyInstaller.__main__.run([
        '--noconfirm', '--clean', '--onedir', '--windowed', '--noupx', '--name', 'Aqu',
        '--paths', str(ROOT / 'src'), '--distpath', str(dist), '--workpath', str(ROOT/'build'/'pyinstaller'),
        '--specpath', str(ROOT/'build'), '--runtime-hook', str(ROOT/'packaging'/'runtime_hook.py'),
        '--add-data', f'{ROOT / "src/aqu/memorias/assets"}:aqu/memorias/assets',
        '--add-data', f'{ROOT / "src/aqu/gui/assets"}:aqu/gui/assets',
        '--icon', str(icon), '--copy-metadata', 'aqu',
        '--collect-data', 'weasyprint', '--copy-metadata', 'weasyprint', '--hidden-import', '_cffi_backend',
        '--hidden-import', 'matplotlib.backends.backend_agg', '--hidden-import', 'matplotlib.backends.backend_pdf',
        '--exclude-module', 'pymupdf', '--exclude-module', 'fitz', '--exclude-module', 'tkinter',
        str(ROOT/'packaging'/'launcher.py'),
    ])
    bundle = dist/'Aqu'; native = bundle/'_internal'/'aqu_native'; native.mkdir(parents=True, exist_ok=True)
    for path in dlls: shutil.copy2(path, native/path.name)
    if any(p.name.lower() == 'papers' for p in bundle.rglob('*') if p.is_dir()):
        raise RuntimeError('El bundle contiene papers/; revisar la configuración.')
    collect_notices(bundle, args.msys2_prefix)
    shutil.copy2(ROOT/'RELEASE.md', bundle/'RELEASE.md')
    for license_name in ('LICENSE', 'LICENSE.md', 'LICENSE.txt', 'COPYING'):
        if (ROOT / license_name).is_file():
            shutil.copy2(ROOT / license_name, bundle / license_name)
    def git(*args):
        try:
            return subprocess.check_output(['git', *args], cwd=ROOT, text=True, encoding='utf-8', errors='replace', stderr=subprocess.DEVNULL).strip()
        except (OSError, subprocess.CalledProcessError):
            return None
    provenance = dict(version=version, python=sys.version, pyinstaller=metadata.version('pyinstaller'),
                      git_commit=git('rev-parse','HEAD'), git_status=git('status','--porcelain'),
                      uv_lock_sha256=hashlib.sha256((ROOT/'uv.lock').read_bytes()).hexdigest(),
                      native_dll_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dlls})
    (bundle/'build-info.json').write_text(json.dumps(provenance, indent=2), encoding='utf-8')
    # Fresh report; executable runs in an unrelated working directory, without
    # MSYS2/TeX/Python developer PATH entries. Windows VM test still required.
    smoke = ROOT/'build'/'smoke'; smoke.mkdir(parents=True, exist_ok=True)
    report = smoke/'report.json'; report.unlink(missing_ok=True)
    env = os.environ.copy()
    system = Path(env.get('SystemRoot', r'C:\Windows'))
    env['PATH'] = os.pathsep.join(map(str, (system/'System32', system)))
    for key in ('PYTHONPATH','PYTHONHOME','WEASYPRINT_DLL_DIRECTORIES','FONTCONFIG_FILE','FONTCONFIG_PATH'):
        env.pop(key, None)
    process = subprocess.run([str(bundle/'Aqu.exe'), '--self-test', str(report)], cwd=smoke, env=env, timeout=600)
    if process.returncode or not report.is_file() or not json.loads(report.read_text(encoding='utf-8')).get('ok'):
        raise RuntimeError(f'La prueba del ejecutable falló. Consulte {report} y %LOCALAPPDATA%\\Aqu\\startup.log.')
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for path in sorted(bundle.rglob('*')):
            if path.is_file(): z.write(path, Path('Aqu') / path.relative_to(bundle))
    with archive.open('rb') as handle:
        digest = hashlib.file_digest(handle, 'sha256').hexdigest()
    checksum.write_text(f'{digest}  {archive.name}\n', encoding='ascii')
    size_mib = archive.stat().st_size / 1024**2
    print(f'Release local: {archive} ({size_mib:.1f} MiB)\nSHA-256: {checksum}\nPrueba: {report}')


if __name__ == '__main__': main()

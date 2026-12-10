param([string]$Msys2Prefix = 'C:\msys64\ucrt64')
$ErrorActionPreference = 'Stop'
Push-Location (Join-Path $PSScriptRoot '..')
try {
    $bin = Join-Path $Msys2Prefix 'bin'
    if (-not (Test-Path (Join-Path $bin 'libpango-1.0-0.dll'))) {
        throw "Pango no encontrado en $bin. Instala mingw-w64-ucrt-x86_64-pango desde MSYS2 UCRT64."
    }
    $env:WEASYPRINT_DLL_DIRECTORIES = $bin
    uv sync --locked
    if ($LASTEXITCODE -ne 0) { throw 'uv sync falló' }
    uv run --locked python -c "from PySide6.QtCore import qVersion; from PySide6 import QtGui, QtWidgets, QtSvg; from weasyprint import HTML; print('Qt:', qVersion()); assert HTML(string='<p>ALF</p>').write_pdf().startswith(b'%PDF-')"
    if ($LASTEXITCODE -ne 0) { throw 'Fallo de importación Qt o WeasyPrint' }
    uv run --locked python -m unittest -v
    if ($LASTEXITCODE -ne 0) { throw 'Pruebas fallidas' }
    # PyInstaller queda fuera del entorno de ejecución y del lock de ALF.
    uv run --locked --with 'pyinstaller==6.22.3' python packaging/build_windows.py --msys2-prefix $Msys2Prefix
    if ($LASTEXITCODE -ne 0) { throw 'Construcción fallida' }
} finally {
    Pop-Location
}

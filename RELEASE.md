# Aqu — Distribución portable para Windows x64

## Construcción local (desarrollador)

Se utiliza PyInstaller `onedir`: `Aqu.exe` y `_internal/` deben permanecer juntos. La versión se obtiene de `pyproject.toml` y de los metadatos instalados de `aqu`; no hay que editar las ventanas. PyInstaller se instala en un entorno temporal de uv, no como dependencia del usuario. El proyecto apunta a Windows x64 con Python x64 (incluido Python 3.14). El usuario final no necesita Python, uv, MSYS2, TeX Live ni Excel para generar archivos.

1. Instalar [MSYS2](https://www.msys2.org/) y abrir su terminal **UCRT64**. Ejecutar `pacman -Syu` y repetir si solicita reiniciar la terminal. Instalar `pacman -S --needed mingw-w64-ucrt-x86_64-pango`. No mezclar bibliotecas de UCRT64, MINGW64 ni GTK de otro origen.
2. En PowerShell, desde la raíz del repositorio, ejecutar `uv sync --locked` y `uv run aqu-gui`. Si Qt no importa tras una migración anterior, cerrar la aplicación, eliminar `.venv` y volver a ejecutar `uv sync --locked`.
3. Ejecutar:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\packaging\build.ps1
   ```

   Si MSYS2 está en otra ruta, añadir `-Msys2Prefix 'D:\msys64\ucrt64'`. La política de ejecución se limita al proceso invocado. Se comprueban Qt y WeasyPrint, las pruebas unitarias, los recursos SVG y la versión; luego se construye el bundle, se recopilan las DLL nativas y se ejecuta una prueba automática del binario. El archivo ZIP solo se genera cuando la prueba pasa. El script usa PyInstaller 6.22.3; sus dependencias indirectas se resuelven en ese entorno temporal, no están fijadas en el lock de Aqu.
4. Para la versión 1.2.1, los archivos resultantes son `dist/Aqu-1.2.1-windows-x64.zip`, su `.sha256` y la carpeta `dist/Aqu/`. El informe de la prueba está en `build/smoke/report.json`. El ZIP incluye metadatos de construcción y avisos de licencias, pero no incluye `papers/`, pruebas, TeX Live, PyMuPDF ni corridas anteriores. La carpeta `papers/` sigue siendo parte del repositorio fuente, sujeta a derechos de redistribución.

La prueba del ejecutable usa un perfil SPT, abre las ventanas, verifica el icono y la versión, genera gráficos, XLSX y PDF (memoria y tabla), y elimina los archivos temporales al cerrar resultados. Se ejecuta con PATH reducido, sin rutas del entorno Python o MSYS2. No sustituye una prueba en otro equipo. El icono original está en `src/aqu/gui/assets/aqu.svg` y `aqu.ico` contiene varios tamaños para Qt y Windows.

## Validación en Windows limpio

- Extraer el ZIP completo en otro equipo/VM Windows x64 sin Python, uv, MSYS2 ni TeX Live. Ejecutar `Aqu.exe` con cuenta sin permisos de administrador y sin conexión. No separar `_internal` del ejecutable.
- Comprobar el caso base, otros métodos compatibles, pegar SPT, exportar Excel/CSV/PNG/PDF, generar memoria, revisar fuentes y símbolos, y comprobar que el directorio temporal desaparece al cerrar resultados. Probar rutas con espacios y acentos.
- Revisar tamaño y tiempos reales; no se han medido en un equipo limpio todavía.
- Para repetir la prueba automática, desde la carpeta extraída:

  ```powershell
  $report = Join-Path $env:TEMP 'Aqu-release-test.json'
  Remove-Item $report -ErrorAction SilentlyContinue
  $p = Start-Process -FilePath .\Aqu.exe -ArgumentList @('--self-test', ('"' + $report + '"')) -Wait -PassThru
  Get-Content $report
  $p.ExitCode
  ```

  Debe devolver `ok: true` y código 0. Si falla, revisar el informe y `%LOCALAPPDATA%\Aqu\startup.log`. Aqu conserva únicamente el registro de inicio y cachés; las corridas son temporales. Si el programa es cerrado a la fuerza, puede quedar alguna carpeta temporal del sistema. Los resultados guardados explícitamente no se eliminan.

## Publicación

Verificar derechos de publicación de los PDFs que están en `papers/`. Una referencia académica no implica autorización de redistribución pública; si no existe permiso, sustituir el archivo público por DOI o enlace al repositorio autorizado. El empaquetado no toca esa carpeta. Revisar licencias de Qt/PySide6 y demás bibliotecas nativas; `third_party_notices/` no equivale a una revisión jurídica ni garantiza por sí solo el cumplimiento de las obligaciones de distribución de código fuente o bibliotecas LGPL. Elegir la licencia del proyecto propio si no existe. No se firma digitalmente el binario en este parche; Windows puede mostrar una advertencia de reputación.

Una vez validado, verificar que `v1.2.1` no existe apuntando a otra revisión, confirmar el commit y crear una etiqueta anotada. Publicar el ZIP y su SHA-256 en [GitHub Releases](https://github.com/diegobasico/Aqu/releases). No añadir `dist/` ni `build/` a Git. Si se usa GitHub CLI, después de iniciar sesión:

```powershell
git push origin main
git push origin v1.2.1
gh release create v1.2.1 .\dist\Aqu-1.2.1-windows-x64.zip .\dist\Aqu-1.2.1-windows-x64.zip.sha256 --verify-tag --title 'Aqu 1.2.1' --draft
```

Revisar el borrador antes de publicarlo. No se ha construido el ejecutable Windows ni validado PyInstaller con las DLL reales en el entorno Linux donde se preparó este parche.

"""Configure bundled native dependencies before importing Qt/WeasyPrint."""
import os
from pathlib import Path
import sys
from xml.sax.saxutils import escape

root = Path(sys._MEIPASS)
native = root / 'aqu_native'
local = Path(os.environ.get('LOCALAPPDATA') or Path.home() / 'AppData' / 'Local') / 'Aqu'
cache = local / 'cache'
cache.mkdir(parents=True, exist_ok=True)
os.environ['MPLCONFIGDIR'] = str(cache / 'matplotlib')
os.environ['MPLBACKEND'] = 'Agg'
# WeasyPrint skips its usual os.add_dll_directory calls in frozen mode.
# Keep the handles alive until process exit.
sys._aqu_dll_handles = [os.add_dll_directory(str(native))]
os.environ['WEASYPRINT_DLL_DIRECTORIES'] = str(native)
# Fontconfig must not depend on the developer's MSYS2 configuration or cache.
fonts = Path(os.environ.get('WINDIR', r'C:\Windows')) / 'Fonts'
font_cache = cache / 'fontconfig'
font_cache.mkdir(parents=True, exist_ok=True)
config = cache / 'fonts.conf'
config.write_text('<?xml version="1.0"?><fontconfig>'
                  f'<dir>{escape(fonts.as_posix())}</dir>'
                  f'<cachedir>{escape(font_cache.as_posix())}</cachedir>'
                  '<alias><family>sans-serif</family><prefer><family>Arial</family></prefer></alias>'
                  '<alias><family>serif</family><prefer><family>Times New Roman</family></prefer></alias>'
                  '<alias><family>monospace</family><prefer><family>Consolas</family></prefer></alias>'
                  '</fontconfig>', encoding='utf-8')
os.environ['FONTCONFIG_FILE'] = str(config)
os.environ['FONTCONFIG_PATH'] = str(cache)

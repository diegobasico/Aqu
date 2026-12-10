"""Integridad de recursos y metadatos utilizados en la distribución."""
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
import unittest
import tomllib
from PIL import Image
from alf import __version__

ROOT = Path(__file__).resolve().parent


class ReleaseTests(unittest.TestCase):
    def test_version_source(self):
        project = tomllib.loads((ROOT / 'pyproject.toml').read_text(encoding='utf-8'))
        lock = tomllib.loads((ROOT / 'uv.lock').read_text(encoding='utf-8'))
        locked_version = next(p['version'] for p in lock['package'] if p['name'] == 'alf')
        self.assertEqual(project['project']['version'], locked_version)
        try:
            installed = version('alf')
        except PackageNotFoundError:
            self.assertEqual(__version__, 'desarrollo')
        else:
            self.assertEqual(__version__, installed)
            self.assertEqual(installed, locked_version)

    def test_icon_resource(self):
        assets = ROOT / 'src' / 'alf' / 'gui' / 'assets'
        self.assertTrue((assets / 'alf.svg').is_file())
        with Image.open(assets / 'alf.ico') as image:
            self.assertEqual(image.format, 'ICO')
            self.assertTrue({(16, 16), (32, 32), (48, 48), (256, 256)} <= image.ico.sizes())

    def test_packaging_scripts_compile(self):
        for file in (ROOT / 'packaging').glob('*.py'):
            compile(file.read_text(encoding='utf-8'), str(file), 'exec')


if __name__ == '__main__':
    unittest.main()

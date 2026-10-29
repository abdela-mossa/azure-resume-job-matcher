"""Asset integrity checks; these do not replace rendered browser inspection."""
from io import BytesIO
from pathlib import Path
import unittest
from zipfile import ZipFile

from PIL import Image
from app import app
from scripts.recreation import app_package, read_sources


class BrandingTests(unittest.TestCase):
    def test_transparent_assets_load_with_preserved_proportions(self):
        client = app.test_client()
        for name, size in [('emerald-gem-original-green.webp', (1612, 976)),
                           ('emerald-rsjm-original-green.webp', (2138, 735))]:
            with self.subTest(name=name):
                data = (Path(__file__).resolve().parents[1] / 'static' / name).read_bytes()
                with Image.open(BytesIO(data)) as image:
                    self.assertEqual(image.size, size)
                    self.assertEqual(image.mode, 'RGBA')
                    self.assertEqual(image.getchannel('A').getextrema(), (0, 255))
                    self.assertEqual(image.getpixel((0, 0))[3], 0)
                    # A baked-in rectangular background would fill the outer corners.
                    for corner in ((image.width - 1, 0), (0, image.height - 1),
                                   (image.width - 1, image.height - 1)):
                        self.assertEqual(image.getpixel(corner)[3], 0)
                with client.get('/static/' + name) as response:
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.mimetype, 'image/webp')
                    self.assertEqual(response.data, data)

    def test_fresh_web_package_includes_current_brand_assets(self):
        sources = read_sources()
        with ZipFile(BytesIO(app_package(sources, 'Web'))) as archive:
            for name in ('static/emerald-gem-original-green.webp', 'static/emerald-rsjm-original-green.webp'):
                self.assertEqual(archive.read(name), sources[name])


if __name__ == '__main__':
    unittest.main()

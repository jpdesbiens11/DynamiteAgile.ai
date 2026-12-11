"""0.60.32 (D-O-040): the logo « DynamiteAgile », one word in two colours, Baloo 2 ExtraBold served by the team's server
(only the letters of the logo, SIL OFL licence alongside), in the tool, the showcase page and the website.
0.60.144 (D-O-157): beside it, one square mark everywhere (tools/brand_mark.py)."""
import sys
import unittest
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))


class LogoTest(unittest.TestCase):
    def test_01_font_local_and_small(self):
        font = BASE_DIR / "static" / "fonts" / "baloo2-logo.woff2"
        self.assertTrue(font.read_bytes().startswith(b"wOF2"))
        self.assertLess(font.stat().st_size, 8 * 1024)
        self.assertIn("SIL Open Font License", (BASE_DIR / "static" / "fonts" / "OFL-Baloo2.txt").read_text("utf-8-sig"))
        from core import router
        self.assertEqual(router.STATIC_TYPES[".woff2"], "font/woff2")

    def test_02_app(self):
        css = (BASE_DIR / "static" / "css" / "app.css").read_text("utf-8")
        self.assertIn('src: url("/fonts/baloo2-logo.woff2")', css)
        self.assertNotIn("fonts.googleapis", css)
        js = (BASE_DIR / "static" / "js" / "app.js").read_text("utf-8")
        self.assertNotIn('"brand-sep" }, "|"', js)
        self.assertIn('"aria-label": "Dynamite Agile"', js)

    def test_03_vitrine_and_site(self):
        for rel in ("static/apps/vitrine/index.html", "site/index.html", "site/en/index.html"):
            page = (BASE_DIR / rel).read_text("utf-8")
            self.assertIn("data:font/woff2;base64,", page, rel)
            self.assertIn('<span class="lw-d">Dynamite</span><span class="lw-a">Agile</span>', page, rel)

    def test_04_square_mark_everywhere(self):
        """0.60.144 (D-O-157): one mark -- a square with sharp corners, a black border, a bolt filled in black -- in the
        tool, the showcase page, the website (header and tab icon), the Word template and the PDF exports."""
        from tools import brand_mark
        mark = brand_mark.svg()
        for banned in ("rx=", "ry=", "round", "stroke", "Q", "C"):  # no rounded corner, no line, no curve
            self.assertNotIn(banned, brand_mark.body(), banned)
        self.assertIn('fill="#000000"/></svg>', mark)  # the bolt, last, filled black
        self.assertEqual((BASE_DIR / "static" / "favicon.svg").read_text("utf-8"), mark + "\n")
        inline, icon = brand_mark.svg("logo-mark"), '<link rel="icon" href="{}"'.format(brand_mark.data_uri())
        pages = [BASE_DIR / "static" / "apps" / "vitrine" / "index.html"] + sorted((BASE_DIR / "site").rglob("*.html"))
        for path in pages:
            page = path.read_text("utf-8")
            self.assertIn(icon, page, path)
            self.assertIn(inline, page, path)
            self.assertNotIn('stroke-linejoin="round"/></svg><span class="logo-word"', page, path)  # the old outlined bolt
        self.assertIn("brand_mark.svg()", (BASE_DIR / "tools" / "make_sketch_assets.py").read_text("utf-8"))

    def test_05_word_and_pdf_header(self):
        import zipfile
        from tools import brand_mark
        from modules.dynamite.export_pdf import png_to_rgb
        with zipfile.ZipFile(brand_mark.TEMPLATE) as z:
            picture, header = z.read("word/media/image1.png"), z.read("word/header1.xml").decode("utf-8")
        self.assertEqual(picture, brand_mark.png())
        self.assertEqual(brand_mark.square_header(header), header)  # drawn square in the Word header
        w, h, colors, rgb = png_to_rgb(picture)
        self.assertEqual((w, h, colors), (256, 256, 3))
        px = lambda x, y: tuple(rgb[(y * w + x) * 3:(y * w + x) * 3 + 3])  # noqa: E731
        self.assertEqual(px(15, 15), (255, 255, 255))  # outside: white
        self.assertEqual(px(16, 16), (0, 0, 0))  # the very corner of the border: sharp, black
        self.assertEqual(px(239, 239), (0, 0, 0))
        self.assertEqual(px(32, 32), (0xff, 0xd2, 0x3f))  # inside: yellow up to the corner
        self.assertEqual(px(128, 128), (0, 0, 0))  # the bolt, filled
        from modules.diamond import pdf_doc
        pdf_doc._LOGO.clear()
        self.assertEqual(pdf_doc._logo()[:2], (256, 256))


if __name__ == "__main__":
    unittest.main()

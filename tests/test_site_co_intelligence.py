"""0.60.145 (D-O-158): Co-Intelligence™ on the website -- a compact band on the first screen of the home page (the video in a
dialog, English first), the mine below it untouched, and the page co-intelligence.html in both languages."""
import re
import unittest
from pathlib import Path

from tools import build_site

BASE = Path(__file__).resolve().parent.parent
MEDIA = ("co-intelligence-en.mp4", "co-intelligence-fr.mp4", "guide-co-intelligence.pdf", "guide-co-intelligence-en.pdf",
         "presentation-co-intelligence.pptx", "presentation-co-intelligence-en.pptx")


class CoIntelligenceSiteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build_site.build()
        cls.home = {lang: (BASE / "site" / sub / "home.html").read_text(encoding="utf-8") for lang, sub in (("fr", ""), ("en", "en"))}
        cls.page = {lang: (BASE / "site" / sub / "co-intelligence.html").read_text(encoding="utf-8")
                    for lang, sub in (("fr", ""), ("en", "en"))}

    def test_band_on_the_first_screen_before_the_mine(self):
        for lang, home in self.home.items():
            with self.subTest(lang=lang):
                band, hint, mine = home.index('id="co-intelligence"'), home.index("scroll-hint ci-hint"), home.index('id="descente"')
                self.assertLess(home.index('class="hero hero-home"'), band)
                self.assertLess(band, hint)
                self.assertLess(hint, mine)  # the cue of the descent is still there, the mine below is unchanged
                self.assertIn('data-video="en"', home)
                self.assertIn('data-video="fr"', home)
                self.assertIn('class="ci-more" href="co-intelligence.html"', home)
                self.assertIn('href="co-intelligence.html"', home[:home.index("<main")])  # in the top bar of every page

    def test_page_in_both_languages_english_video_first(self):
        prefix = {"fr": "co-intelligence/", "en": "../co-intelligence/"}
        for lang, page in self.page.items():
            with self.subTest(lang=lang):
                self.assertRegex(page, r'<source src="{}co-intelligence-en\.mp4\?v=[0-9a-f]{{10}}"'.format(prefix[lang]))
                self.assertIn('data-ci-lang="fr" aria-pressed="false"', page)
                for name in MEDIA[2:]:
                    self.assertIn(prefix[lang] + name, page)
                self.assertIn('href="{}"'.format(build_site.DEMO_URL), page)
                self.assertEqual(page.count("<tr>"), 7)  # the header and passes 0 to 5
                self.assertNotIn("{{", page)
                self.assertNotRegex(page, r'<script[^>]+src=|url\((?:\'|")?http')

    def test_media_files_are_there(self):
        for name in MEDIA + ("thumb.jpg", "poster-en.jpg", "poster-fr.jpg"):
            with self.subTest(name=name):
                self.assertTrue((BASE / "site" / "co-intelligence" / name).is_file())

    def test_preview_english_is_added_at_once(self):
        """The English of a package shows on the preview lines drawn right after (the observer may already be due)."""
        js = (BASE / "static" / "js" / "tools" / "i18n_dom.js").read_text(encoding="utf-8")
        self.assertIn("if (dict) add(); else load().then(add);", js)
        imp = (BASE / "static" / "js" / "tools" / "aipack_import.js").read_text(encoding="utf-8")
        self.assertTrue(re.search(r'changeList\(e\.changes \|\| \[\], e\.code === "FR → EN"\)', imp))


if __name__ == "__main__":
    unittest.main()

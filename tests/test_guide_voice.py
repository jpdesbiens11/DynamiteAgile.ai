"""0.60.146-147 (D-O-159, D-O-160): the voice-over of the Co-Intelligence video in English and in French (tools/guide_ia/narration.json,
narrate.py, record.js), its captions on the website and the fingerprint of the media files."""
import hashlib
import json
import re
import unittest
from pathlib import Path

from tools import build_site
from tools.guide_ia import narrate

ROOT = Path(__file__).resolve().parent.parent
GUIDE = ROOT / "tools" / "guide_ia"
MEDIA = ROOT / "site" / "co-intelligence"
SCRIPT = json.loads((GUIDE / "narration.json").read_text(encoding="utf-8"))
CARDS = {"title", "loop", "review", "end", "chat_p0", "chat_p1", "chat_pn"} | {"card{}".format(n) for n in range(6)}


class NarrationScriptTest(unittest.TestCase):
    def test_every_caption_and_card_has_its_voice(self):
        captions = set(json.loads((GUIDE / "video_text.json").read_text(encoding="utf-8"))["captions"])
        beats = set(SCRIPT["beats"])
        self.assertEqual(captions - beats, set(), "a caption of the video without its voice")
        self.assertEqual(beats - captions - CARDS, set(), "a beat that record.js never starts")
        self.assertEqual(CARDS - beats, set())

    def test_sentences_in_both_languages(self):
        for lang in ("en", "fr"):
            self.assertTrue(SCRIPT["voice"][lang] and SCRIPT["speed"][lang])
            for key, beat in SCRIPT["beats"].items():
                self.assertTrue(beat[lang], (lang, key))
                for sentence in beat[lang]:
                    self.assertIsInstance(sentence, str)
                    self.assertTrue(sentence.strip(), (lang, key))
                    if lang == "en":
                        self.assertNotRegex(sentence, r"[àâçéèêëîïôûùœ]", key)
        self.assertIn("Space", SCRIPT["english"]["fr"])  # the French voice says the technical terms in English
        self.assertNotIn("en", SCRIPT["english"])

    def test_record_js_starts_each_beat(self):
        js = (GUIDE / "record.js").read_text(encoding="utf-8")
        for call in ('rec.mark(key)', 'rec.mark("card" + n)', 'rec.mark("chat_"', 'rec.mark("title")', 'rec.mark("loop")',
                     'rec.mark("review")', 'rec.mark("end")', "rec.setVoice("):
            self.assertIn(call, js)
        lib = (GUIDE / "rec_lib.js").read_text(encoding="utf-8")
        self.assertIn("marks.json", lib)
        self.assertIn("await this.until();", lib)  # a card or a caption leaves only once its voice has finished

    def test_spoken_rewrites_whole_words(self):
        say = SCRIPT["say"]["en"]
        self.assertEqual(narrate.spoken("In the DFMEA, every", say), "In the D F M E A, every")
        self.assertEqual(narrate.spoken("the ROVER Space", say), "the Rover Space")
        self.assertEqual(narrate.spoken("DFMEA-like DFMEAs", say), "DFMEA-like DFMEAs")

    def test_french_voice_reads_english_terms_in_english(self):
        class Tok:  # the phonemizer, seen from outside: the language each piece is read in
            @staticmethod
            def phonemize(text, code):
                return "(en)" * (code == "fr-fr") + "<{}:{}>".format(code, text)
        engine = type("E", (), {"tokenizer": Tok})()
        got = narrate.phonemes(engine, "Et voilà, le Space Rover existe.", "fr", SCRIPT["english"]["fr"])
        self.assertEqual(got, "<fr-fr:Et voilà, le> <en-us:Space> <en-us:Rover> <fr-fr:existe.>")

    def test_vtt_stamp(self):
        self.assertEqual(narrate.stamp_vtt(0.706), "00:00:00.706")
        self.assertEqual(narrate.stamp_vtt(3725.5), "01:02:05.500")


class SiteVoiceTest(unittest.TestCase):
    def test_both_videos_have_their_voice(self):
        for lang in ("en", "fr"):
            with open(MEDIA / "co-intelligence-{}.mp4".format(lang), "rb") as f:
                head = f.read(4 << 20)  # +faststart: the moov box, with its sample descriptions, comes first
            self.assertIn(b"mp4a", head, lang)

    def test_captions_files(self):
        for lang in ("en", "fr"):
            vtt = (MEDIA / "co-intelligence-{}.vtt".format(lang)).read_text(encoding="utf-8")
            self.assertTrue(vtt.startswith("WEBVTT\n"))
            cues = re.findall(r"^(\d\d:\d\d:\d\d\.\d{3}) --> (\d\d:\d\d:\d\d\.\d{3})$", vtt, re.M)
            self.assertEqual(len(cues), sum(len(b[lang]) for b in SCRIPT["beats"].values()), lang)
            self.assertEqual([a for a, _ in cues], sorted(a for a, _ in cues))
            self.assertTrue(all(a < b for a, b in cues))

    def test_pages_offer_the_captions_of_each_language(self):
        build_site.build()
        for page, prefix in (("co-intelligence.html", ""), ("en/co-intelligence.html", "../"), ("home.html", ""), ("en/home.html", "../")):
            html = (ROOT / "site" / page).read_text(encoding="utf-8")
            for lang in ("en", "fr"):
                self.assertRegex(html, r'data-vtt-{l}="{p}co-intelligence/co-intelligence-{l}\.vtt\?v=[0-9a-f]{{10}}"'.format(l=lang, p=prefix))
                self.assertRegex(html, r'data-vtt-label-{}="[^"]+"'.format(lang))
        js = (ROOT / "tools" / "site" / "site.js").read_text(encoding="utf-8")
        self.assertIn('track.kind = "captions";', js)
        self.assertIn("captions(video, player.dataset, lang);", js)
        self.assertIn("captions(video, band.dataset, lang);", js)

    def test_media_addresses_carry_the_fingerprint_of_the_file(self):
        build_site.build()
        html = (ROOT / "site" / "co-intelligence.html").read_text(encoding="utf-8")
        for name in ("co-intelligence-en.mp4", "co-intelligence-fr.mp4", "poster-fr.jpg", "guide-co-intelligence.pdf"):
            digest = hashlib.sha256((MEDIA / name).read_bytes()).hexdigest()[:10]
            self.assertIn("co-intelligence/{}?v={}".format(name, digest), html)
        self.assertNotRegex(html, r'co-intelligence/[\w.-]+\.(?:mp4|vtt|jpg|pdf|pptx)"')  # none left without it


if __name__ == "__main__":
    unittest.main()

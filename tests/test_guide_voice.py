"""0.60.146 (D-O-159): the English voice-over of the Co-Intelligence video (tools/guide_ia/narration.json, narrate.py, record.js)
and its captions on the website."""
import json
import re
import unittest
from pathlib import Path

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

    def test_sentences_in_english(self):
        self.assertTrue(SCRIPT["voice"]["en"] and SCRIPT["speed"]["en"])
        for key, beat in SCRIPT["beats"].items():
            self.assertTrue(beat["en"], key)
            for sentence in beat["en"]:
                self.assertIsInstance(sentence, str)
                self.assertTrue(sentence.strip(), key)
                self.assertNotRegex(sentence, r"[àâçéèêëîïôûùœ]", key)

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

    def test_vtt_stamp(self):
        self.assertEqual(narrate.stamp_vtt(0.706), "00:00:00.706")
        self.assertEqual(narrate.stamp_vtt(3725.5), "01:02:05.500")


class SiteVoiceTest(unittest.TestCase):
    def test_english_video_has_its_voice_and_the_french_none(self):
        def audio(name):
            with open(MEDIA / name, "rb") as f:
                head = f.read(4 << 20)  # +faststart: the moov box, with its sample descriptions, comes first
            return b"mp4a" in head
        self.assertTrue(audio("co-intelligence-en.mp4"))
        self.assertFalse(audio("co-intelligence-fr.mp4"))

    def test_captions_file(self):
        vtt = (MEDIA / "co-intelligence-en.vtt").read_text(encoding="utf-8")
        self.assertTrue(vtt.startswith("WEBVTT\n"))
        cues = re.findall(r"^(\d\d:\d\d:\d\d\.\d{3}) --> (\d\d:\d\d:\d\d\.\d{3})$", vtt, re.M)
        self.assertEqual(len(cues), sum(len(b["en"]) for b in SCRIPT["beats"].values()))
        self.assertEqual([a for a, _ in cues], sorted(a for a, _ in cues))
        self.assertTrue(all(a < b for a, b in cues))

    def test_pages_offer_the_captions(self):
        for page, prefix in (("co-intelligence.html", ""), ("en/co-intelligence.html", "../")):
            html = (ROOT / "site" / page).read_text(encoding="utf-8")
            self.assertIn('<track kind="captions" src="{}co-intelligence/co-intelligence-en.vtt" srclang="en"'.format(prefix), html)
        for page, prefix in (("home.html", ""), ("en/home.html", "../")):
            html = (ROOT / "site" / page).read_text(encoding="utf-8")
            self.assertIn('data-vtt-en="{}co-intelligence/co-intelligence-en.vtt"'.format(prefix), html)
        js = (ROOT / "tools" / "site" / "site.js").read_text(encoding="utf-8")
        self.assertIn('if (lang === "fr") track.remove(); else video.appendChild(track);', js)
        self.assertIn('track.kind = "captions";', js)


if __name__ == "__main__":
    unittest.main()

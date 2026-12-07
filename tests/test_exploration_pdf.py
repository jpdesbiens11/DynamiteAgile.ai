"""Exploration 0.60.143 (D-O-156): « PDF » of the plan -- Tabloid landscape, the Synthèse and the Gantt as on the screen
(filters, folded phases, meeting view, columns h · $, FR | EN), the header and footer of the platform's documents, a
guest may export it (GET); and the toolbar in two rows with « Exporter : Excel · PDF ».

    python -m unittest tests.test_exploration_pdf -v
"""
import json
import re
import sys
import tempfile
import threading
import unittest
import urllib.parse
import zlib
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from core import auth, db, modules, router  # noqa: E402
from core.config import load_config  # noqa: E402
from modules.exploration import gantt_pdf, pdf_shapes, pdf_synthesis  # noqa: E402
from tools.api_client import Client  # noqa: E402

JS = BASE_DIR / "static" / "js" / "exploration"


def pages_text(data):
    """The content streams of a PDF (one per page; the logo's stream is not « /FlateDecode >> »), decompressed, « \\( » and
    « \\) » of the strings unescaped."""
    streams = re.finditer(rb"/FlateDecode >>\nstream\n(.*?)\nendstream", data, re.S)
    return [zlib.decompress(m.group(1)).decode("cp1252").replace("\\(", "(").replace("\\)", ")") for m in streams]


class PdfUnitTest(unittest.TestCase):
    def test_flags_are_drawn_from_their_svg(self):
        for path in sorted((BASE_DIR / "static" / "img" / "flags").glob("*.svg")):
            ops = pdf_shapes.flag(path.stem, 10, 10)
            self.assertIn(b" cm 0 0 30 20 re W n", ops, path.stem)
            self.assertEqual(ops.count(b"q "), ops.count(b" Q"), path.stem)
        self.assertNotIn(b" cm ", pdf_shapes.flag("XX", 0, 0))  # no flag: a grey box

    def test_numbers_money_dates(self):
        S = pdf_synthesis
        self.assertEqual((S.num(1312, 0), S.num(32.8), S.num(40.0), S.num(1312, 0, "en"), S.num(32.8, 1, "en")),
                         ("1 312", "32,8", "40", "1,312", "32.8"))
        self.assertEqual((S.money(168720), S.money(168720, "USD"), S.money(5, "CHF"), S.money(168720, "CAD", "en"),
                          S.money(10, "EUR", "en"), S.money(10, "CHF", "en")),
                         ("168 720 $", "168 720 $ US", "5 CHF", "$168,720", "€10", "CHF 10"))
        self.assertEqual((S.date("2026-08-24"), S.date("2027-05-15", "en"), S.date("2026-12-01", "fr", False)),
                         ("24 août 26", "15 May 27", "01 déc."))

    def test_filters_mirror_the_screen(self):
        o = gantt_pdf.options({"view": "nope", "folded": "not json", "lang": "de", "money": "0", "compact": "1"})
        self.assertEqual((o["filters"]["view"], o["folded"], o["lang"], o["money"], o["compact"], o["synth"]),
                         ("all", set(), "fr", False, True, True))
        t = {"country": "CA, CH", "skill": "PCB, FW", "assignee_id": 3, "owner_id": 7, "status": "doing", "critical": False,
             "slack_days": 4, "late": False, "kind": "buy"}
        f = lambda **kw: dict({"country": "", "owner": "", "skill": "", "view": "all"}, **kw)  # noqa: E731
        m = gantt_pdf.matches
        self.assertTrue(all([m(t, f(country="CH")), m(t, f(owner="a3")), m(t, f(skill="FW")), m(t, f(view="near")),
                             m(t, f(view="buy"))]))
        self.assertFalse(any([m(t, f(country="-")), m(t, f(owner="u7")), m(t, f(skill="-")), m(t, f(view="critical")),
                              m(t, f(view="blocked"))]))


class PdfApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        data_dir = Path(cls.tmp.name)
        cfg = load_config(data_dir)
        cfg["port"] = 0
        cfg["require_initials"] = False
        db.init_db(data_dir / "p.db", modules.registered_schema(), modules.registered_migrations())
        with db.connect() as conn:
            auth.ensure_initial_admin(conn, data_dir, dev_password="admin")
        cls.server = router.create_server(cfg, BASE_DIR / "static", data_dir)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = "http://127.0.0.1:{}".format(cls.server.server_address[1])
        cls.admin = Client(cls.url)
        cls.admin.login("admin", "admin")
        cls.admin.post("/api/admin/projects", {"key": "PDF", "name": "Essai PDF", "description": ""})
        cls.pid = next(p["id"] for p in cls.admin.get("/api/admin/projects")["projects"] if p["key"] == "PDF")
        cls.base = "/api/exploration/p/{}".format(cls.pid)
        cls.admin.put(cls.base + "/plan", {"start_date": "2027-01-04"})
        cls.admin.put(cls.base + "/plan/settings", {"hourly_rate": 100, "country_rates": {"CH": 160}})
        for body in ({"code": "A", "phase": "Concept", "title": "Concept", "duration_weeks": 4, "predecessors": "J0", "country": "CA"},
                     {"code": "B", "phase": "Concept", "title": "Prototype", "duration_weeks": 2, "predecessors": "A", "country": "CH"},
                     {"code": "P1", "phase": "Achats", "title": "Moteurs", "kind": "buy", "lead_weeks": 6, "predecessors": "A"},
                     {"code": "FIN", "phase": "Achats", "title": "Fin", "duration_weeks": 0, "predecessors": "B, P1"}):
            cls.admin.post(cls.base + "/tasks", body)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def pdf(self, client=None, **query):
        status, headers, data = (client or self.admin).raw_get(self.base + "/export.pdf?" + urllib.parse.urlencode(query))
        return status, headers, data

    def test_01_whole_page(self):
        status, headers, data = self.pdf()
        self.assertEqual(status, 200)
        self.assertTrue(data.startswith(b"%PDF-1.4") and data.rstrip().endswith(b"%%EOF"))
        self.assertIn("application/pdf", headers.get("Content-Type", ""))
        self.assertIn("PDF_plan_", headers.get("Content-Disposition", ""))
        self.assertIn(b"/MediaBox [0 0 1224 792]", data)  # Tabloid landscape
        text = "\n".join(pages_text(data))
        for word in ("Plan du projet", "Synthèse", "RESSOURCES HUMAINES", "Par pays".upper(), "Concept", "Prototype", "Moteurs",
                     "Coût RH", "Doc.-No. : PDF-EXP-PLAN", "Co-Intelligence WorkFlow", "Chemin critique", "délai 6 sem.", "janv. 2027"):
            self.assertIn(word, text, word)

    def test_02_choices_and_filters(self):
        _s, _h, data = self.pdf(synth=0, money=0, lang="en", country="CH")
        text = "\n".join(pages_text(data))
        self.assertNotIn("Summary", text)
        self.assertNotIn("HR Cost", text)  # no h · $ columns
        self.assertIn("Prototype", text)
        self.assertNotIn("(Moteurs)", text)  # a task of another country
        self.assertIn("Filters: Country: Switzerland", text)
        self.assertIn("Document generated by Dynamite", text)
        _s, _h, data = self.pdf(synth=0, compact=1, folded=json.dumps(["Concept"]))
        text = "\n".join(pages_text(data))
        self.assertNotIn("(Prototype)", text)  # the folded phase keeps its line only
        self.assertIn("1 phase(s) repliée(s)", text)
        self.assertNotIn("(Owner)", text)  # meeting view: flag, ID, Task
        status, _h, data = self.pdf(owner="u99999")
        self.assertEqual(status, 400)
        self.assertIn("Aucune task", json.loads(data)["error"])
        self.assertIn("No task", json.loads(self.pdf(owner="u99999", lang="en")[2])["error"])

    def test_03_long_plan_on_several_pages(self):
        for n in range(1, 70):
            self.admin.post(self.base + "/tasks", {"code": "L{}".format(n), "phase": "Long", "title": "Tâche {}".format(n),
                                                   "duration_weeks": 1, "predecessors": "J0"})
        _s, _h, data = self.pdf(synth=0)
        pages = pages_text(data)
        self.assertGreaterEqual(len(pages), 2)
        for page in pages:  # the column titles on every page
            self.assertIn("(Duration)", page)
        self.assertIn("Page : 2 of", "\n".join(pages))
        for n in range(1, 70):
            tid = {t["code"]: t["id"] for t in self.admin.get(self.base + "/plan")["tasks"]}["L{}".format(n)]
            self.admin.delete(self.base + "/tasks/{}".format(tid))

    def test_04_guest_exports_it(self):
        self.admin.put("/api/admin/guest", {"enabled": True, "projects": [self.pid]})
        guest = Client(self.url)
        guest.post("/api/login/guest")
        status, _h, data = self.pdf(guest)
        self.assertEqual(status, 200)
        self.assertTrue(data.startswith(b"%PDF"))
        self.admin.put("/api/admin/guest", {"enabled": False, "projects": []})

    def test_05_screen(self):
        pdf_js = (JS / "plan_pdf.js").read_text("utf-8")
        page = (JS / "exploration.js").read_text("utf-8")
        for text in ("0.60.143-pdf", "/export.pdf?", "Synthèse (effort", "Vue réunion", "folded", "lang"):
            self.assertIn(text, pdf_js)
        for text in ("EX.pdfButton(ctx, st", "ex-viewbar", "ex-actions-right", '"Excel"', "...foldBtns"):
            self.assertIn(text, page)
        self.assertLess(page.index('"Excel"'), page.index("EX.pdfButton("))  # PDF right of Excel
        self.assertIn("/js/exploration/plan_pdf.js", (BASE_DIR / "core" / "modules.py").read_text("utf-8"))
        for path in [BASE_DIR / "modules" / "exploration" / n for n in ("gantt_pdf.py", "gantt_pdf_draw.py", "pdf_shapes.py",
                                                                       "pdf_synthesis.py")] + [JS / "plan_pdf.js", JS / "exploration.js"]:
            self.assertLess(len(path.read_text("utf-8").splitlines()), 500, path.name)


if __name__ == "__main__":
    unittest.main()

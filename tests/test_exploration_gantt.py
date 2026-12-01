"""Exploration 0.60.137 (D-O-150): country (flag), skill and effort of a task, critical path, « Synthèse » (effort, HR
cost, schedule and cost contingencies), Excel / CSV columns, and the screen pieces (frozen head, pan, folds, filters,
meeting view).

    python -m unittest tests.test_exploration_gantt -v
"""
import sys
import tempfile
import threading
import unittest
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from core import auth, db, modules, router  # noqa: E402
from core.config import load_config  # noqa: E402
from modules.exploration import countries, critical, xlsx  # noqa: E402
from tools.api_client import ApiFailure, Client  # noqa: E402

RULES = """
utilisateur nora | Nora Essai | utilisateur | actif
droit nora | GNT | editeur
"""
JS = BASE_DIR / "static" / "js" / "exploration"


class GanttTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        data_dir = Path(cls.tmp.name)
        cfg = load_config(data_dir)
        cfg["port"] = 0
        cfg["require_initials"] = False
        db.init_db(data_dir / "g.db", modules.registered_schema(), modules.registered_migrations())
        with db.connect() as conn:
            auth.ensure_initial_admin(conn, data_dir, dev_password="admin")
        cls.server = router.create_server(cfg, BASE_DIR / "static", data_dir)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = "http://127.0.0.1:{}".format(cls.server.server_address[1])
        cls.admin = Client(cls.url)
        cls.admin.login("admin", "admin")
        cls.admin.post("/api/admin/projects", {"key": "GNT", "name": "Essai Gantt", "description": ""})
        pid = next(p["id"] for p in cls.admin.get("/api/admin/projects")["projects"] if p["key"] == "GNT")
        cls.base = "/api/exploration/p/{}".format(pid)
        done = cls.admin.post("/api/admin/access-rules", {"text": RULES})
        c = done["created"][0]
        cls.nora = Client(cls.url)
        cls.nora.login(c["username"], c["temp_password"], "Plan-Essai-Gantt-2026")
        cls.admin.put(cls.base + "/plan", {"start_date": "2027-01-04"})
        # J0 -> A (4 wk) -> B (2 wk) -> FIN ; C (1 wk, after J0) has 5 weeks of slack.
        for body in ({"code": "A", "title": "Concept", "duration_weeks": 4, "predecessors": "J0", "country": "Canada",
                      "skill": "Mécanique"},
                     {"code": "B", "title": "Prototype", "duration_weeks": 2, "predecessors": "A", "country": "ch",
                      "skill": "Firmware", "effort_hours": "50"},
                     {"code": "C", "title": "Achats", "duration_weeks": 1, "predecessors": "J0", "country": "Suisse"},
                     {"code": "FIN", "title": "Fin", "duration_weeks": 0, "predecessors": "B, C"}):
            cls.admin.post(cls.base + "/tasks", body)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def plan(self):
        return self.admin.get(self.base + "/plan")

    def test_01_country_skill_effort(self):
        tasks = {t["code"]: t for t in self.plan()["tasks"]}
        self.assertEqual((tasks["A"]["country"], tasks["B"]["country"], tasks["C"]["country"]), ("CA", "CH", "CH"))
        self.assertEqual(tasks["A"]["skill"], "Mécanique")
        self.assertEqual((tasks["A"]["effort"], tasks["A"]["effort_auto"]), (160.0, True))  # 4 weeks x 40 h
        self.assertEqual((tasks["B"]["effort"], tasks["B"]["effort_auto"]), (50.0, False))
        self.assertEqual(tasks["FIN"]["effort"], 0.0)
        with self.assertRaises(ApiFailure) as bad:
            self.admin.patch(self.base + "/tasks/{}".format(tasks["A"]["id"]), {"country": "Atlantide"})
        self.assertEqual(bad.exception.status, 400)
        self.assertEqual(countries.country_key("États-Unis"), "US")
        self.assertEqual(countries.country_key(""), "")
        self.assertIsNone(countries.country_key("xx"))

    def test_02_critical_path(self):
        tasks = {t["code"]: t for t in self.plan()["tasks"]}
        self.assertEqual({c for c, t in tasks.items() if t["critical"]}, {"J0", "A", "B", "FIN"})
        self.assertEqual(tasks["C"]["slack_days"], 35)
        # Pure function: a lone task is critical; nothing breaks on an empty plan.
        lone = [{"code": "X", "start": "2027-01-04", "end": "2027-01-11", "predecessors": []}]
        critical.mark_critical(lone)
        self.assertTrue(lone[0]["critical"])
        self.assertIsNone(critical.mark_critical([]))

    def test_03_synthesis_and_settings(self):
        with self.assertRaises(ApiFailure) as denied:
            self.nora.put(self.base + "/plan/settings", {"hourly_rate": 90})
        self.assertEqual(denied.exception.status, 403)
        with self.assertRaises(ApiFailure) as bad:
            self.admin.put(self.base + "/plan/settings", {"currency": "XYZ"})
        self.assertEqual(bad.exception.status, 400)
        self.admin.put(self.base + "/plan/settings", {"hourly_rate": "100", "contingency_pct": 50,
                                                       "cost_contingency_pct": "10", "currency": "CHF"})
        plan = self.nora.get(self.base + "/plan")  # readers see the synthesis
        s, sm = plan["settings"], plan["summary"]
        self.assertEqual((s["hourly_rate"], s["currency"], s["hours_per_week"]), (100.0, "CHF", 40.0))
        self.assertEqual(sm["hours"], 160 + 50 + 40)
        self.assertEqual(sm["cost"], 25000.0)
        self.assertEqual((sm["cost_contingency"], sm["cost_total"]), (2500.0, 27500.0))
        self.assertEqual((sm["start"], sm["finish"], sm["weeks"]), ("2027-01-04", "2027-02-15", 6.0))
        self.assertEqual((sm["buffer_days"], sm["finish_with_contingency"]), (21, "2027-03-08"))
        by = {g["code"]: g for g in sm["by_country"]}
        self.assertEqual((by["CA"]["hours"], by["CH"]["hours"], by["CH"]["tasks"]), (160.0, 90.0, 2))
        self.assertEqual(by[""]["label"], "Sans pays")
        self.assertEqual(sm["critical_count"], 4)

    def test_04_excel_and_csv(self):
        with self.admin.opener.open(self.url + self.base + "/export.csv") as resp:
            text = resp.read().decode("utf-8-sig")
        head = text.splitlines()[0]
        self.assertIn("Owner,Country,Skill,Effort (h),Predecessors", head)
        self.assertIn("B,,Prototype,,,CH,Firmware,50.0,A", text)
        with self.admin.opener.open(self.url + self.base + "/export.xlsx") as resp:
            book = xlsx.read(resp.read())
        self.assertEqual(book["Plan"][0][5:8], ["Country", "Skill", "Effort (h)"])
        # An older file without the new columns keeps country, skill and effort.
        old = ("ID;Task;Predecessors;Duration (wk)\nJ0;Lancement — Essai Gantt;;0\nA;Concept;J0;4\nB;Prototype;A;2\n"
               "C;Achats;J0;1\nFIN;Fin;B, C;0\n")
        applied = self.admin.upload(self.base + "/import?dry_run=0", old.encode("utf-8"), filename="old.csv")
        self.assertTrue(applied["applied"], applied)
        tasks = {t["code"]: t for t in self.plan()["tasks"]}
        self.assertEqual((tasks["B"]["country"], tasks["B"]["skill"], tasks["B"]["effort_hours"]), ("CH", "Firmware", 50.0))
        new = ("ID;Pays;Compétence;Task;Predecessors;Duration (wk)\nJ0;;;Lancement — Essai Gantt;;0\nA;CA;Mécanique;Concept;J0;4\n"
               "B;;;Prototype;A;2\nC;France;Achats;Achats;J0;1\nFIN;;;Fin;B, C;0\n")
        self.admin.upload(self.base + "/import?dry_run=0", new.encode("utf-8"), filename="new.csv")
        tasks = {t["code"]: t for t in self.plan()["tasks"]}
        self.assertEqual((tasks["C"]["country"], tasks["C"]["skill"]), ("FR", "Achats"))
        self.assertEqual(tasks["B"]["country"], "")  # the column is in the file: its empty cell clears the country

    def test_05_screen(self):
        manifest = (BASE_DIR / "core" / "modules.py").read_text("utf-8")
        for name in ("plan_tools.js", "plan_grid.js", "plan_summary.js", "plan_edit.js"):
            self.assertIn("/js/exploration/" + name, manifest)
        code = {p.name: p.read_text("utf-8") for p in JS.glob("*.js")}
        for name, text in code.items():
            self.assertLess(len(text.splitlines()), 500, name)
            self.assertNotIn("innerHTML", text, name)
        everything = "\n".join(code.values())
        for marker in ("0.60.137-country-flag", "0.60.137-fold", "0.60.137-fold-all", "0.60.137-meeting-view",
                       "0.60.137-filters", "0.60.137-frozen-head", "0.60.137-pan", "0.60.137-critical-path",
                       "0.60.137-synthesis", "0.60.137-synth-settings", "0.60.137-country", "0.60.137-skill",
                       "0.60.137-effort", "0.60.137-title-width"):
            self.assertIn('"' + marker + '"', everything, marker)
        css = (BASE_DIR / "static" / "css" / "exploration.css").read_text("utf-8")
        for rule in (".ex-grid thead th { position: sticky; top: 0;", ".ex-grid .ex-left { position: sticky; left: 0;",
                     ".ex-critical-line", ".ex-buffer", ".ex-pan-thumb"):
            self.assertIn(rule, css)
        for code_ in countries.COUNTRIES:  # a local flag for every country (no emoji, no network)
            svg = (BASE_DIR / "static" / "img" / "flags" / (code_ + ".svg")).read_text("utf-8")
            self.assertTrue(svg.startswith("<svg") and "<text" not in svg and "http" not in svg.replace(
                'xmlns="http://www.w3.org/2000/svg"', ""), code_)


if __name__ == "__main__":
    unittest.main()

"""Exploration 0.60.144 (D-O-157): « HTML » of the plan -- the Gantt in one self-contained file, read only, to share
with people who have no account: styles, scripts, plan, flags, icons and the English it needs are inside; no address
of the platform, no account name; a guest may export it; the export is written in the register of extractions.

    python -m unittest tests.test_exploration_html -v
"""

import base64
import io
import zipfile
import json
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from datetime import date, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from core import auth, db, modules, router  # noqa: E402
from core.config import load_config  # noqa: E402
from modules.exploration import standalone, transfer, xlsx  # noqa: E402
from tools.api_client import Client  # noqa: E402


def bundle(html):
    m = re.search(r'<script type="application/json" id="da-standalone">(.*?)</script>', html, re.S)
    return json.loads(m.group(1))


class HtmlApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.data_dir = data_dir = Path(cls.tmp.name)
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
        cls.admin.post("/api/admin/projects", {"key": "HTM", "name": "Essai <HTML> & </script>", "description": ""})
        cls.pid = next(p["id"] for p in cls.admin.get("/api/admin/projects")["projects"] if p["key"] == "HTM")
        cls.base = "/api/exploration/p/{}".format(cls.pid)
        cls.admin.put(cls.base + "/plan", {"start_date": "2027-01-04"})
        for body in ({"code": "A", "phase": "Concept", "title": "Concept </script><b>x</b>", "duration_weeks": 4,
                      "country": "CA, CH", "skill": "PCB"},
                     {"code": "B", "phase": "Concept", "title": "Prototype", "duration_weeks": 2, "predecessors": "A"}):
            cls.admin.post(cls.base + "/tasks", body)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def html(self, client=None, query=""):
        return (client or self.admin).raw_get(self.base + "/export.html" + query)

    def test_01_one_file_that_needs_nothing(self):
        status, headers, data = self.html()
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers.get("Content-Type", ""))
        self.assertIn("HTM_gantt_", headers.get("Content-Disposition", ""))
        page = data.decode("utf-8")
        self.assertTrue(page.startswith("<!DOCTYPE html>"))
        # nothing to fetch: no <link>, no <script src>, no address of the platform in an attribute
        self.assertNotRegex(page, r"<link\b|<script[^>]+src=|(?:src|href)=\"/")
        self.assertIn("DA.standaloneBoot();", page)
        self.assertIn('id="k-', page)  # the competency sprite is in the page
        self.assertIn('data-sketch="carnet" data-module="exploration"', page)  # 0.60.146: the Carnet theme
        self.assertIn("data:font/woff2;base64,", page)  # the logo font travels in the file
        self.assertNotIn('url("/img/', page)  # 0.60.148: the pictures of the styles too (Carnet's empty plan)
        b = bundle(page)
        self.assertEqual(b["project"]["key"], "HTM")
        self.assertTrue({"A", "B"} <= {t["code"] for t in b["plan"]["tasks"]})
        self.assertIn("/img/flags/CH.svg", b["assets"])
        self.assertTrue(b["assets"]["/img/flags/CH.svg"].startswith("data:image/svg+xml;base64,"))
        self.assertIn("Plan du projet sur plusieurs mois : niveau abstrait, indépendant des tickets Agile.", b["dictionary"])
        self.assertLess(len(json.dumps(b["dictionary"])), 200000)  # a part of the dictionary, not the whole

    def test_02_read_only_and_nothing_private(self):
        page = self.html()[2].decode("utf-8")
        b = bundle(page)
        self.assertFalse(b["plan"]["can_admin"])
        self.assertEqual(b["plan"]["role"], "reader")
        self.assertIsNone(b["plan"]["me"])
        self.assertTrue(all(m["username"] == "" for m in b["plan"]["members"]))
        # the user's text never closes the JSON block nor makes markup
        self.assertNotIn("</script><b>", page)
        self.assertEqual(page.count('<script type="application/json" id="da-standalone">'), 1)
        self.assertEqual(next(t for t in b["plan"]["tasks"] if t["code"] == "A")["title"], "Concept </script><b>x</b>")

    def test_03_language_and_register(self):
        self.assertEqual(bundle(self.html(query="?lang=en")[2].decode("utf-8"))["lang"], "en")
        self.assertEqual(bundle(self.html(query="?lang=xx")[2].decode("utf-8"))["lang"], "fr")
        register = self.data_dir / "baselines" / "extracts.jsonl"
        lines = [json.loads(x) for x in register.read_text(encoding="utf-8").splitlines() if x.strip()]
        self.assertTrue(any(x["kind"] == "html" and x["route"].endswith("/export.html") for x in lines))

    def test_04_guest_exports_it(self):
        self.admin.put("/api/admin/guest", {"enabled": True, "projects": [self.pid]})
        guest = Client(self.url)
        guest.post("/api/login/guest")
        status, _h, data = self.html(guest)
        self.assertEqual(status, 200)
        self.assertIn(b"da-standalone", data)
        self.admin.put("/api/admin/guest", {"enabled": False, "projects": []})

    def test_05_button_and_scripts(self):
        js = (BASE_DIR / "static/js/exploration/exploration.js").read_text(encoding="utf-8")
        self.assertIn('"/export.html?lang="', js)
        self.assertIn("0.60.144-gantt-html", js)
        names = standalone._scripts()
        self.assertEqual(names[-1], "js/exploration/exploration.js")
        self.assertLess(names.index("js/exploration/standalone.js"), names.index("js/exploration/plan_tools.js"))

    def test_06_blank_file_holds_nothing_of_the_space(self):
        """0.60.148: « HTML vierge » -- a generic title, no task, no person, no workbook, no Space name or key."""
        status, headers, data = self.html(query="?blank=1")
        self.assertEqual(status, 200)
        self.assertIn("Gantt_", headers.get("Content-Disposition", ""))
        self.assertNotIn("HTM", headers.get("Content-Disposition", ""))
        page = data.decode("utf-8")
        text = json.dumps(bundle(page), ensure_ascii=False)
        for private in ("Essai <HTML>", '"HTM"', "Concept </script>", '"Prototype"', "Administrateur"):
            self.assertNotIn(private, text)
        self.assertIn("<title>Plan de projet (Gantt)</title>", page)
        b = bundle(page)
        self.assertTrue(b["blank"])
        self.assertEqual(b["project"], {"id": 0, "key": "GANTT", "name": "Plan de projet (Gantt)", "label": ""})
        self.assertEqual((b["plan"]["tasks"], b["plan"]["members"], b["plan"]["assignees"]), ([], [], []))
        self.assertIsNone(b["excel"])
        self.assertEqual(b["plan"]["summary"]["hours"], 0)
        self.assertEqual(bundle(self.html(query="?blank=1&lang=en")[2].decode("utf-8"))["project"]["name"],
                         "Project plan (Gantt)")
        js = (BASE_DIR / "static/js/exploration/exploration.js").read_text(encoding="utf-8")
        self.assertIn("0.60.148-gantt-blank", js)


if __name__ == "__main__":
    unittest.main()


class ExcelViewerTest(unittest.TestCase):
    """0.60.145 (D-O-158): the Excel workbook of a plan, read by the stand-alone file's own code (Node), gives the plan
    the server computes -- dates, late tasks, critical path, effort, costs, Synthèse -- figure by figure."""

    @classmethod
    def setUpClass(cls):
        if not shutil.which("node"):
            raise unittest.SkipTest("node is not installed")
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
        cls.admin = Client("http://127.0.0.1:{}".format(cls.server.server_address[1]))
        cls.admin.login("admin", "admin")
        cls.admin.post("/api/admin/projects", {"key": "XLV", "name": "Viewer", "description": ""})
        cls.pid = next(p["id"] for p in cls.admin.get("/api/admin/projects")["projects"] if p["key"] == "XLV")
        cls.base = "/api/exploration/p/{}".format(cls.pid)
        cls.admin.put(cls.base + "/plan", {"start_date": "2027-01-04"})
        cls.admin.put(cls.base + "/plan/settings", {"hourly_rate": 95, "country_rates": {"CH": 160, "CA": 110},
                                                    "hours_per_week": 37.5, "contingency_pct": 10,
                                                    "cost_contingency_pct": 20, "currency": "CHF",
                                                    # 0.60.150 (D-O-159): ITB in US$, its rate, a share per partner
                                                    "itb_usd": "1 333 333.33", "usd_rate": "0.8125", "itb_split": {"CA": 55.5, "CH": 30}})
        last = date.today() - timedelta(days=10)
        for body in (
                {"code": "A", "phase": "Concept", "title": "[Ca+Sa] Étude", "duration_weeks": 1.5, "skill": "PCB, firmware",
                 "status": "Done"},
                {"code": "B", "phase": "Concept", "title": "Prototype", "duration_weeks": 2.5, "predecessors": "A",
                 "country": "CH", "effort_hours": 50, "costs": [{"category": "MAT", "label": "Pièces", "amount": 1234.5},
                                                                {"category": "TRV", "label": "Vol", "amount": 900, "country": "CA"}]},
                {"code": "C", "phase": "Achats", "title": "Moteurs", "kind": "buy", "lead_weeks": 6, "predecessors": "A",
                 "country": "CA", "costs": [{"category": "SUB", "label": "Usinage", "amount": 5000}]},
                {"code": "D", "phase": "Achats", "title": "Retard", "duration_weeks": 0.5, "start_date": last.isoformat(),
                 "status": "In Progress", "progress": 40},
                {"code": "FIN", "phase": "Fin", "title": "Fin", "duration_weeks": 0, "predecessors": "B, C, D"}):
            cls.admin.post(cls.base + "/tasks", body)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def run_js(self, sheets, base, rules):
        payload = json.dumps({"sheets": sheets, "base": base, "rules": rules, "today": date.today().isoformat()})
        done = subprocess.run(["node", str(BASE_DIR / "tests/js/standalone_plan_run.js")], input=payload,
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def test_01_same_plan_as_the_server(self):
        server = self.admin.get(self.base + "/plan")
        _s, _h, workbook = self.admin.raw_get(self.base + "/export.xlsx")
        page = self.admin.raw_get(self.base + "/export.html")[2].decode("utf-8")
        b = bundle(page)
        self.assertEqual(base64.b64decode(b["excel"])[:2], b"PK")  # the workbook travels in the file
        out = self.run_js(xlsx.read(workbook), b["plan"], b["rules"])
        self.assertNotIn("error", out)
        self.assertEqual(out["report"], [])
        self.assertEqual(out["problems"], [])
        data = out["data"]
        self.assertEqual(data["start_date"], server["start_date"])
        self.assertEqual(data["settings"], server["settings"])
        mine = {t["code"]: t for t in data["tasks"]}
        self.assertEqual(list(mine), [t["code"] for t in server["tasks"]])
        keys = ("phase", "title", "description", "duration_weeks", "start_date", "predecessors", "status", "status_label",
                "progress", "country", "skill", "effort_hours", "kind", "burst_weeks", "lead_weeks", "receipt_weeks", "start",
                "end", "late", "slack_days", "critical", "costs", "non_hr", "effort", "effort_auto", "cost", "rate")
        for t in server["tasks"]:
            for k in keys:
                self.assertEqual(mine[t["code"]][k], t[k], "{} {}".format(t["code"], k))
        self.assertEqual(mine["A"]["title"], "Étude")
        self.assertEqual(mine["A"]["country"], "CA, CH")
        self.assertTrue(mine["D"]["late"])
        self.assertEqual(data["summary"], server["summary"])
        self.assertEqual([p["code"] for p in server["summary"]["itb"]["partners"]], ["CA", "CH", ""])
        self.assertEqual(out["project"], {"name": "Viewer", "key": "XLV"})  # 0.60.147: the title follows the workbook

    def test_03_workbook_written_in_the_file_is_the_export(self):
        """0.60.149: the workbook the stand-alone file writes (its changes saved into the Excel) has the structure and
        the cells of « Exporter : Excel », and the file reads it back as the same plan."""
        with db.connect() as conn:  # the export before the core's revision stamp (D-B-129)
            workbook = transfer.export_xlsx(conn, {"id": self.pid, "key": "XLV", "name": "Viewer"})
        server = self.admin.get(self.base + "/plan")
        b = bundle(self.admin.raw_get(self.base + "/export.html")[2].decode("utf-8"))
        payload = json.dumps({"data": server, "project": {"name": "Viewer", "key": "XLV"}, "rules": b["rules"],
                              "today": date.today().isoformat()})
        done = subprocess.run(["node", str(BASE_DIR / "tests/js/standalone_write_run.js")], input=payload,
                              capture_output=True, text=True, timeout=60)
        self.assertNotIn("error", done.stdout[:20], done.stdout)
        mine = base64.b64decode(done.stdout)
        with zipfile.ZipFile(io.BytesIO(mine)) as z:
            self.assertIsNone(z.testzip())
            with zipfile.ZipFile(io.BytesIO(workbook)) as theirs:
                self.assertEqual(sorted(z.namelist()), sorted(theirs.namelist()))
                for part in ("[Content_Types].xml", "_rels/.rels", "xl/workbook.xml", "xl/_rels/workbook.xml.rels", "xl/styles.xml"):
                    self.assertEqual(z.read(part), theirs.read(part), part)
                for i in (1, 2, 3):  # widths, frozen panes, Gantt fills, lists: byte for byte after the cells
                    tail = lambda data: data.decode("utf-8").split("</sheetData>")[1]
                    head = lambda data: data.decode("utf-8").split("<sheetData>")[0]
                    name = "xl/worksheets/sheet{}.xml".format(i)
                    self.assertEqual(tail(z.read(name)), tail(theirs.read(name)), name)
                    self.assertEqual(head(z.read(name)), head(theirs.read(name)), name)
        self.assertEqual(xlsx.read(mine), xlsx.read(workbook))
        out = self.run_js(xlsx.read(mine), b["plan"], b["rules"])
        self.assertEqual(out["report"], [])
        self.assertEqual(out["data"]["summary"], server["summary"])

    def test_02_bad_rows_are_reported(self):
        page = self.admin.raw_get(self.base + "/export.html")[2].decode("utf-8")
        b = bundle(page)
        sheets = {"Plan": [["ID", "Task", "Duration (wk)", "Predecessors", "Status", "Owner"],
                           ["T1", "Un", "2", "", "Done", "Nina"], ["T2", "", "1", "T1", "", ""],
                           ["T3", "Trois", "x", "", "", ""], ["T4", "Quatre", "1", "T1", "Fini?", "Nina"],
                           ["T5", "Cinq", "1,5", "T1", "en cours", "Hugo"]]}
        out = self.run_js(sheets, b["plan"], b["rules"])
        self.assertEqual([r["code"] for r in out["report"]], ["T2", "T3", "T4"])
        tasks = {t["code"]: t for t in out["data"]["tasks"]}
        self.assertEqual(sorted(tasks), ["T1", "T5"])
        self.assertEqual(tasks["T5"]["status"], "doing")
        self.assertEqual(tasks["T5"]["start"], tasks["T1"]["end"])
        self.assertEqual([a["name"] for a in out["data"]["assignees"]], ["Nina", "Hugo"])
        self.assertIsNone(out["project"])  # no « Lisez-moi » title: the file name names the plan (standalone.js)
        loop = {"Plan": [["ID", "Task", "Predecessors"], ["A", "a", "B"], ["B", "b", "A"]]}
        self.assertIn("Boucle", self.run_js(loop, b["plan"], b["rules"])["error"])
        self.assertIn("introuvables", self.run_js({"Plan": [["x"]]}, b["plan"], b["rules"])["error"])

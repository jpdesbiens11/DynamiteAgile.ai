"""Exploration 0.60.144 (D-O-157): « HTML » of the plan -- the Gantt in one self-contained file, read only, to share
with people who have no account: styles, scripts, plan, flags, icons and the English it needs are inside; no address
of the platform, no account name; a guest may export it; the export is written in the register of extractions.

    python -m unittest tests.test_exploration_html -v
"""

import json
import re
import sys
import tempfile
import threading
import unittest
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from core import auth, db, modules, router  # noqa: E402
from core.config import load_config  # noqa: E402
from modules.exploration import standalone  # noqa: E402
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
        self.assertEqual(page.count('id="da-standalone"'), 1)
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


if __name__ == "__main__":
    unittest.main()

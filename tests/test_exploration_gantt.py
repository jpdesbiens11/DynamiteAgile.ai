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
        self.assertEqual(tasks["A"]["skill"], "MECH")  # 0.60.138: a word of a competency of the grid becomes its code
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
        self.assertIn("B,,Prototype,,,CH,FW,50.0,A", text)
        with self.admin.opener.open(self.url + self.base + "/export.xlsx") as resp:
            book = xlsx.read(resp.read())
        self.assertEqual(book["Plan"][0][5:8], ["Country", "Skill", "Effort (h)"])
        # An older file without the new columns keeps country, skill and effort.
        old = ("ID;Task;Predecessors;Duration (wk)\nJ0;Lancement — Essai Gantt;;0\nA;Concept;J0;4\nB;Prototype;A;2\n"
               "C;Achats;J0;1\nFIN;Fin;B, C;0\n")
        applied = self.admin.upload(self.base + "/import?dry_run=0", old.encode("utf-8"), filename="old.csv")
        self.assertTrue(applied["applied"], applied)
        tasks = {t["code"]: t for t in self.plan()["tasks"]}
        self.assertEqual((tasks["B"]["country"], tasks["B"]["skill"], tasks["B"]["effort_hours"]), ("CH", "FW", 50.0))
        new = ("ID;Pays;Compétence;Task;Predecessors;Duration (wk)\nJ0;;;Lancement — Essai Gantt;;0\nA;CA;Mécanique;Concept;J0;4\n"
               "B;;;Prototype;A;2\nC;France;Achats;Achats;J0;1\nFIN;;;Fin;B, C;0\n")
        self.admin.upload(self.base + "/import?dry_run=0", new.encode("utf-8"), filename="new.csv")
        tasks = {t["code"]: t for t in self.plan()["tasks"]}
        self.assertEqual((tasks["C"]["country"], tasks["C"]["skill"]), ("FR", "Achats"))
        self.assertEqual(tasks["B"]["country"], "")  # the column is in the file: its empty cell clears the country

    def test_05_screen(self):
        manifest = (BASE_DIR / "core" / "modules.py").read_text("utf-8")
        for name in ("plan_tools.js", "plan_grid.js", "plan_summary.js", "plan_edit.js", "plan_pick.js", "plan_pan.js",
                     "plan_dialog.js", "plan_people.js"):
            self.assertIn("/js/exploration/" + name, manifest)
        code = {p.name: p.read_text("utf-8") for p in JS.glob("*.js")}
        for name, text in code.items():
            self.assertLess(len(text.splitlines()), 500, name)
            self.assertNotIn("innerHTML", text, name)
        everything = "\n".join(code.values())
        # 0.60.138: one [new] per function, never on an element repeated on every line (the badge covered the grid)
        for marker in ("0.60.137-fold-all", "0.60.137-meeting-view", "0.60.137-filters", "0.60.137-synthesis",
                       "0.60.137-synth-settings", "0.60.137-country", "0.60.137-effort", "0.60.137-title-width",
                       "0.60.138-pan-zoom", "0.60.138-fullscreen", "0.60.138-inline-edit", "0.60.138-critical-links",
                       "0.60.138-assignee", "0.60.138-skills", "0.60.138-people", "0.60.138-gantt-window"):
            self.assertIn('"' + marker + '"', everything, marker)
        css = (BASE_DIR / "static" / "css" / "exploration.css").read_text("utf-8")
        for rule in (".ex-grid thead th { position: sticky; top: 0;", ".ex-grid .ex-left { position: sticky; left: 0;",
                     ".ex-critical-line", ".ex-buffer", ".ex-pan-thumb", ".ex-grid thead th .ex-pan { position: sticky;",
                     ".ex-page.ex-full { position: fixed;", ".ex-pop { position: fixed;"):
            self.assertIn(rule, css)
        grid = (JS / "plan_grid.js").read_text("utf-8")
        self.assertIn('p.end === t.start', grid)  # the staircase follows the driving links
        self.assertIn('opts.open(t)', grid)  # a click on a bar opens the task
        pan = (JS / "plan_pan.js").read_text("utf-8")  # full screen = only the Gantt (screen's full screen, or its window)
        for text in ("requestFullscreen", "exitFullscreen", '"/full"', "fullscreenchange"):
            self.assertIn(text, pan)
        self.assertIn('ctx.view === "full"', (JS / "exploration.js").read_text("utf-8"))
        for code_ in countries.COUNTRIES:  # a local flag for every country (no emoji, no network)
            svg = (BASE_DIR / "static" / "img" / "flags" / (code_ + ".svg")).read_text("utf-8")
            self.assertTrue(svg.startswith("<svg") and "<text" not in svg and "http" not in svg.replace(
                'xmlns="http://www.w3.org/2000/svg"', ""), code_)


    def test_06_title_tags_and_several_countries(self):
        """0.60.138 (D-O-151): [Ca] / [Sa] / [Ca+Sa] at the start of a title -> flags, the tag leaves the title."""
        made = self.admin.post(self.base + "/tasks", {"code": "T1", "title": "[Ca+Sa] Essais conjoints", "duration_weeks": 1})
        made2 = self.admin.post(self.base + "/tasks", {"code": "T2", "title": "[Sa] Revue suisse", "duration_weeks": 1,
                                                       "country": "CA"})
        tasks = {t["code"]: t for t in self.plan()["tasks"]}
        self.assertEqual((tasks["T1"]["title"], tasks["T1"]["country"]), ("Essais conjoints", "CA, CH"))
        self.assertEqual((tasks["T2"]["title"], tasks["T2"]["country"]), ("Revue suisse", "CA, CH"))
        self.admin.patch(self.base + "/tasks/{}".format(made["id"]), {"title": "[ca] Essais"})
        self.assertEqual({t["code"]: t for t in self.plan()["tasks"]}["T1"]["country"], "CA, CH")  # kept, CA added
        self.assertEqual(countries.split_title("[Xy] Rien"), ([], "[Xy] Rien"))  # unknown tag: title unchanged
        self.assertEqual(countries.split_title("[Ca]"), ([], "[Ca]"))  # a title that is only a tag stays
        # The migration does the same for the titles already written (SQL only).
        with db.connect() as conn:
            conn.execute("UPDATE exploration_tasks SET title = '[Ca+Sa] Ancien', country = '' WHERE id = ?", (made2["id"],))
            conn.executescript(countries.MIGRATION_SQL)
            row = conn.execute("SELECT title, country FROM exploration_tasks WHERE id = ?", (made2["id"],)).fetchone()
        self.assertEqual((row["title"], row["country"]), ("Ancien", "CA, CH"))
        # Several countries share the effort of a task in the synthesis.
        by = {g["code"]: g for g in self.plan()["summary"]["by_country"]}
        self.assertEqual(by["CA"]["tasks"], 3)
        for tid in (made["id"], made2["id"]):
            self.admin.delete(self.base + "/tasks/{}".format(tid))

    def test_07_skills_of_the_competency_grid(self):
        plan = self.plan()
        codes = [s["code"] for s in plan["skills"]]
        self.assertTrue({"MECH", "PCB", "FW", "PWR", "TEST"} <= set(codes))
        self.assertTrue(plan["skills"][0]["grid"])  # the grid of the Space first
        task = next(t for t in plan["tasks"] if t["code"] == "C")
        self.admin.patch(self.base + "/tasks/{}".format(task["id"]), {"skill": "pcb, Firmware, Achats, pcb"})
        self.assertEqual({t["code"]: t for t in self.plan()["tasks"]}["C"]["skill"], "PCB, FW, Achats")
        with self.assertRaises(ApiFailure):
            self.admin.patch(self.base + "/tasks/{}".format(task["id"]), {"skill": ", ".join("S{}".format(i) for i in range(9))})

    def test_08_assignee_list(self):
        """0.60.138 (D-O-151): people without an account carry tasks; renaming renames, removing unassigns."""
        with self.assertRaises(ApiFailure) as denied:
            self.nora.post(self.base + "/people", {"name": "Équipe Lausanne"})
        self.assertEqual(denied.exception.status, 403)
        team = self.admin.post(self.base + "/people", {"name": "Équipe Lausanne", "country": "Suisse"})
        with self.assertRaises(ApiFailure) as twin:
            self.admin.post(self.base + "/people", {"name": "équipe lausanne"})
        self.assertEqual(twin.exception.status, 409)
        nora_id = next(m["id"] for m in self.plan()["members"] if m["username"] == "nora")
        linked = self.admin.post(self.base + "/people", {"name": "Nora (atelier)", "user_id": nora_id})
        tasks = {t["code"]: t for t in self.plan()["tasks"]}
        fin = tasks["FIN"]  # no country: takes the assignee's
        self.admin.patch(self.base + "/tasks/{}".format(fin["id"]), {"assignee_id": team["id"]})
        self.admin.patch(self.base + "/tasks/{}".format(tasks["A"]["id"]), {"assignee_id": linked["id"]})
        tasks = {t["code"]: t for t in self.plan()["tasks"]}
        self.assertEqual((tasks["FIN"]["owner_name"], tasks["FIN"]["owner_id"], tasks["FIN"]["country"]), ("Équipe Lausanne", None, "CH"))
        self.assertEqual((tasks["A"]["owner_id"], tasks["A"]["country"]), (nora_id, "CA"))  # the linked account follows up
        self.nora.patch(self.base + "/tasks/{}".format(tasks["A"]["id"]), {"progress": 40})  # allowed: she owns it
        self.admin.patch(self.base + "/people/{}".format(team["id"]), {"name": "Équipe EPFL"})
        self.assertEqual({t["code"]: t for t in self.plan()["tasks"]}["FIN"]["owner_name"], "Équipe EPFL")
        with self.assertRaises(ApiFailure):  # a person of another list
            self.admin.patch(self.base + "/tasks/{}".format(fin["id"]), {"assignee_id": 99999})
        listing = self.nora.get(self.base + "/people")
        self.assertEqual({p["name"]: p["tasks"] for p in listing["people"]}, {"Équipe EPFL": 1, "Nora (atelier)": 1})
        freed = self.admin.delete(self.base + "/people/{}".format(linked["id"]))
        self.assertEqual(freed["tasks_unassigned"], 1)
        tasks = {t["code"]: t for t in self.plan()["tasks"]}
        self.assertEqual((tasks["A"]["assignee_id"], tasks["A"]["owner_id"]), (None, None))
        # Import: an Owner that is no account joins the list, and the Excel export writes the names.
        csv_text = ("ID;Task;Owner;Predecessors;Duration (wk)\nJ0;Lancement — Essai Gantt;;;0\nA;Concept;Fournisseur X;J0;4\n"
                    "B;Prototype;Équipe EPFL;A;2\nC;Achats;;J0;1\nFIN;Fin;Équipe EPFL;B, C;0\n")
        dry = self.admin.upload(self.base + "/import?dry_run=1", csv_text.encode("utf-8"), filename="p.csv")
        self.assertIn("Fournisseur X", next(r["detail"] for r in dry["report"] if r["code"] == "A"))
        self.assertNotIn("_new_person", dry["report"][0])
        self.assertEqual(len(self.nora.get(self.base + "/people")["people"]), 1)  # the dry run wrote nothing
        self.admin.upload(self.base + "/import?dry_run=0", csv_text.encode("utf-8"), filename="p.csv")
        tasks = {t["code"]: t for t in self.plan()["tasks"]}
        self.assertEqual((tasks["A"]["owner_name"], tasks["B"]["owner_name"]), ("Fournisseur X", "Équipe EPFL"))
        self.assertEqual(tasks["B"]["country"], "CH")
        with self.admin.opener.open(self.url + self.base + "/export.csv") as resp:
            self.assertIn("Fournisseur X", resp.read().decode("utf-8-sig"))
        spacecopy = (BASE_DIR / "core" / "spacecopy.py").read_text("utf-8")
        self.assertIn('"exploration_people"', spacecopy)


    def test_09_rate_per_country(self):
        """0.60.139 (D-O-152): Switzerland 160 $/h, Canada 110 $/h, the plan's rate for the rest; each line its cost."""
        with self.assertRaises(ApiFailure) as denied:
            self.nora.put(self.base + "/plan/settings", {"country_rates": {"CA": 1}})
        self.assertEqual(denied.exception.status, 403)
        with self.assertRaises(ApiFailure) as bad:
            self.admin.put(self.base + "/plan/settings", {"country_rates": {"Atlantide": 5}})
        self.assertEqual(bad.exception.status, 400)
        saved = self.admin.put(self.base + "/plan/settings", {"hourly_rate": 100, "country_rates": {"CA": "110", "Suisse": 160, "US": ""}})
        self.assertEqual(saved["settings"]["country_rates"], {"CA": 110.0, "CH": 160.0})
        tasks = {t["code"]: t for t in self.plan()["tasks"]}
        both = self.admin.post(self.base + "/tasks", {"code": "X1", "title": "Commune", "duration_weeks": 1, "country": "CA, CH"})
        plain = self.admin.post(self.base + "/tasks", {"code": "X2", "title": "Sans pays", "duration_weeks": 1})
        plan = self.plan()
        tasks = {t["code"]: t for t in plan["tasks"]}
        self.assertEqual((tasks["X1"]["effort"], tasks["X1"]["cost"], tasks["X1"]["rate"]), (40.0, 20 * 110 + 20 * 160.0, 135.0))
        self.assertEqual((tasks["X2"]["cost"], tasks["X2"]["rate"]), (4000.0, 100.0))
        self.assertEqual(tasks["FIN"]["cost"], 0.0)  # a milestone
        sm = plan["summary"]
        self.assertEqual(sm["cost"], round(sum(t["cost"] for t in plan["tasks"]), 2))  # the total is the sum of the lines
        by = {g["code"]: g for g in sm["by_country"]}
        self.assertEqual((by["CH"]["rate"], by["CA"]["rate"], by[""]["rate"]), (160.0, 110.0, 100.0))
        self.assertEqual(round(by["CH"]["hours"] * 160, 2), by["CH"]["cost"])
        self.assertTrue(sm["priced"])
        with self.admin.opener.open(self.url + self.base + "/export.csv") as resp:
            text = resp.read().decode("utf-8-sig")
        self.assertIn(",Status Note,HR Cost,Non-HR Cost,", text.splitlines()[0])  # 0.60.140: Non-HR Cost
        self.assertTrue(text.splitlines()[0].endswith(",Type,Order (wk),Lead Time (wk),Receipt (wk)"))  # 0.60.142
        self.assertIn(",5400.0,0,", text)
        with self.admin.opener.open(self.url + self.base + "/export.xlsx") as resp:
            book = xlsx.read(resp.read())
        self.assertIn(["Hourly Rate CH", "160 CHF/h (Suisse)"], [r[:2] for r in book["Lisez-moi"]])
        for t in (both, plain):
            self.admin.delete(self.base + "/tasks/{}".format(t["id"]))
        js = (JS / "plan_grid.js").read_text("utf-8") + (JS / "plan_summary.js").read_text("utf-8")
        for text in ("country_rates", "0.60.139-country-rate", "ex-phase-total"):
            self.assertIn(text, js)


    def test_10_non_hr_costs(self):
        """0.60.140 (D-O-153): material, services… on the tasks, by tag, in the program total and in Excel."""
        tasks = {t["code"]: t for t in self.plan()["tasks"]}
        a, b = tasks["A"], tasks["B"]
        self.admin.patch(self.base + "/tasks/{}".format(a["id"]), {"costs": [
            {"category": "Matériel", "label": "Cellules 21700", "amount": "12 500"},
            {"category": "SRV", "label": "Analyse thermique", "amount": 8000}, {"category": "MAT", "label": "", "amount": ""}]})
        self.admin.patch(self.base + "/tasks/{}".format(b["id"]), {"costs": [{"category": "prototypes", "label": "Proto P1", "amount": 25000}]})
        with self.assertRaises(ApiFailure) as bad:
            self.admin.patch(self.base + "/tasks/{}".format(a["id"]), {"costs": [{"category": "Fusées", "amount": 1}]})
        self.assertEqual(bad.exception.status, 400)
        nora_id = next(m["id"] for m in self.plan()["members"] if m["username"] == "nora")
        self.admin.patch(self.base + "/tasks/{}".format(b["id"]), {"owner_id": nora_id, "assignee_id": None})
        with self.assertRaises(ApiFailure) as denied:  # the owner follows up, the administrators shape the costs
            self.nora.patch(self.base + "/tasks/{}".format(b["id"]), {"costs": []})
        self.assertEqual(denied.exception.status, 403)
        plan = self.plan()
        tasks = {t["code"]: t for t in plan["tasks"]}
        self.assertEqual((tasks["A"]["non_hr"], len(tasks["A"]["costs"])), (20500.0, 2))  # the empty line is dropped
        sm, s = plan["summary"], plan["settings"]
        self.assertEqual(sm["non_hr"], 45500.0)
        self.assertEqual([(g["code"], g["amount"]) for g in sm["non_hr_by_tag"]], [("MAT", 12500.0), ("SRV", 8000.0), ("PRO", 25000.0)])
        self.assertEqual(sm["program"], round(sm["cost"] + 45500, 2))
        self.assertEqual(sm["cost_total"], round(sm["program"] * (1 + s["cost_contingency_pct"] / 100), 2))  # reserve on the program
        self.assertEqual([c["code"] for c in plan["cost_tags"]][:2], ["MAT", "SRV"])
        # Excel: « Costs » sheet out, and back in (a file with the sheet replaces the costs; a CSV leaves them)
        with self.admin.opener.open(self.url + self.base + "/export.xlsx") as resp:
            data = resp.read()
        book = xlsx.read(data)
        self.assertEqual(book["Costs"][0], ["Task ID", "Tag", "Description", "Amount", "Country"])  # Country: 0.60.141
        self.assertIn(["A", "Matériel", "Cellules 21700", "12500"], [[str(c) if not isinstance(c, float) else "{:g}".format(c)
                                                                       for c in r[:4]] for r in book["Costs"]])
        self.assertIn("Non-HR Cost", book["Plan"][0])
        self.admin.patch(self.base + "/tasks/{}".format(a["id"]), {"costs": []})
        applied = self.admin.upload(self.base + "/import?dry_run=0", data, filename="plan.xlsx")
        self.assertTrue(applied["applied"], applied)
        self.assertEqual(applied["summary"]["coûts non-RH"], 3)
        self.assertEqual({t["code"]: t for t in self.plan()["tasks"]}["A"]["non_hr"], 20500.0)
        csv_text = self.admin.opener.open(self.url + self.base + "/export.csv").read()
        self.admin.upload(self.base + "/import?dry_run=0", csv_text, filename="plan.csv")
        self.assertEqual(self.plan()["summary"]["non_hr"], 45500.0)  # CSV: costs untouched
        # A task removed: its costs go with it
        made = self.admin.post(self.base + "/tasks", {"code": "X9", "title": "Achat", "duration_weeks": 1,
                                                       "costs": [{"category": "EQP", "label": "Banc", "amount": 999}]})
        self.assertEqual(self.plan()["summary"]["non_hr"], 46499.0)
        self.admin.delete(self.base + "/tasks/{}".format(made["id"]))
        self.assertEqual(self.plan()["summary"]["non_hr"], 45500.0)
        self.assertIn('"exploration_costs"', (BASE_DIR / "core" / "spacecopy.py").read_text("utf-8"))
        js = "".join((JS / n).read_text("utf-8") for n in ("plan_costs.js", "plan_summary.js", "plan_dialog.js"))
        for text in ("0.60.140-task-costs", "0.60.140-non-hr", "costs: costs.value()"):
            self.assertIn(text, js)


    def test_11_non_hr_per_country(self):
        """0.60.141 (D-O-154): a non-HR line may name the country that bears it; the synthesis adds up per country and tag."""
        tasks = {t["code"]: t for t in self.plan()["tasks"]}
        a, c = tasks["A"], tasks["C"]  # A: Canada ; C: another country
        self.admin.patch(self.base + "/tasks/{}".format(a["id"]), {"costs": [
            {"category": "SUB", "label": "Essais confiés à la Suisse", "amount": 30000, "country": "Suisse"},
            {"category": "MAT", "label": "Pièces", "amount": 4000}]})
        with self.assertRaises(ApiFailure) as bad:
            self.admin.patch(self.base + "/tasks/{}".format(a["id"]), {"costs": [{"category": "MAT", "amount": 1, "country": "Atlantide"}]})
        self.assertEqual(bad.exception.status, 400)
        plan = self.plan()
        tasks = {t["code"]: t for t in plan["tasks"]}
        self.assertEqual([x["country"] for x in tasks["A"]["costs"]], ["CH", ""])
        by = {g["code"]: g for g in plan["summary"]["by_country"]}
        ch, ca = by["CH"], by["CA"]
        self.assertEqual(ch["moved"], 30000.0)  # borne by Switzerland for a Canadian task
        self.assertIn({"code": "SUB", "label": "Sous-traitance", "amount": 30000.0}, ch["tags"])
        self.assertIn({"code": "MAT", "label": "Matériel", "amount": 4000.0}, ca["tags"])
        self.assertEqual(ca["moved"], 0.0)
        for g in by.values():
            self.assertEqual(g["total"], round(g["cost"] + g["non_hr"], 2))
            self.assertEqual(round(sum(t["amount"] for t in g["tags"]), 2), g["non_hr"])
        self.assertEqual(round(sum(g["non_hr"] for g in by.values()), 2), plan["summary"]["non_hr"])
        with self.admin.opener.open(self.url + self.base + "/export.xlsx") as resp:
            data = resp.read()
        rows = xlsx.read(data)["Costs"]
        self.assertIn(["A", "Sous-traitance", "Essais confiés à la Suisse", "CH"], [[r[0], r[1], r[2], r[4]] for r in rows if len(r) > 4])
        self.admin.patch(self.base + "/tasks/{}".format(a["id"]), {"costs": []})
        self.admin.upload(self.base + "/import?dry_run=0", data, filename="plan.xlsx")  # the Country column comes back
        self.assertEqual([x["country"] for x in {t["code"]: t for t in self.plan()["tasks"]}["A"]["costs"]], ["CH", ""])
        self.admin.patch(self.base + "/tasks/{}".format(a["id"]), {"costs": []})
        js = (JS / "plan_summary.js").read_text("utf-8") + (JS / "plan_costs.js").read_text("utf-8")
        for text in ("0.60.141-by-country", "0.60.141-cost-country", "tiles.flat()", "ex-country-card"):
            self.assertIn(text, js)

    def test_12_purchase_with_lead_time(self):
        """0.60.142 (D-O-155): « Achat — délai fournisseur »: order, supplier lead time (no hours), receipt, on one line."""
        made = self.admin.post(self.base + "/tasks", {"code": "P1", "title": "Commande moteurs", "kind": "Achat",
                                                      "lead_weeks": "8", "predecessors": "A"})
        task_id = made["task"]["id"] if "task" in made else made["id"]
        url = self.base + "/tasks/{}".format(task_id)
        p1 = lambda: {t["code"]: t for t in self.plan()["tasks"]}["P1"]  # noqa: E731
        t = p1()
        self.assertEqual((t["kind"], t["burst_weeks"], t["lead_weeks"], t["receipt_weeks"], t["duration_weeks"]),
                         ("buy", 1.0, 8.0, 0.4, 9.4))
        self.assertEqual(t["effort"], 56.0)  # (1 + 0.4) x 40 h: the lead time costs no hours
        with self.assertRaises(ApiFailure) as bad:
            self.admin.post(self.base + "/tasks", {"code": "P9", "title": "Sans délai", "kind": "buy"})
        self.assertEqual(bad.exception.status, 400)
        self.admin.patch(url, {"duration_weeks": 12})  # a duration typed in the grid moves the lead time
        self.assertEqual((p1()["lead_weeks"], p1()["duration_weeks"]), (10.6, 12.0))
        with self.assertRaises(ApiFailure):
            self.admin.patch(url, {"duration_weeks": 1})
        self.admin.patch(url, {"kind": ""})  # back to a normal task: same duration, all of it is work
        t = p1()
        self.assertEqual((t["kind"], t["duration_weeks"], t["effort"]), ("", 12.0, 480.0))
        self.admin.patch(url, {"kind": "buy", "burst_weeks": "2", "lead_weeks": "6", "receipt_weeks": "0,5"})
        t = p1()
        self.assertEqual((t["duration_weeks"], t["effort"]), (8.5, 100.0))
        with self.admin.opener.open(self.url + self.base + "/export.xlsx") as resp:
            data = resp.read()
        sheet = xlsx.read(data)["Plan"]
        head = sheet[0]
        row = next(r for r in sheet if r and r[0] == "P1")
        self.assertEqual([row[head.index(h)] for h in ("Type", "Order (wk)", "Lead Time (wk)", "Receipt (wk)")],
                         ["Achat", "2", "6", "0.5"])
        done = self.admin.upload(self.base + "/import?dry_run=0", data, filename="plan.xlsx")
        self.assertEqual(next(r for r in done["report"] if r["code"] == "P1")["action"], "inchangée")
        # A file with Type « Achat » and empty part cells: the duration gives the supplier lead time.
        csv_text = self.admin.opener.open(self.url + self.base + "/export.csv").read().decode("utf-8-sig")
        lines = csv_text.splitlines()
        cols = lines[0].split(",")
        extra = [""] * len(cols)
        for name, value in (("ID", "P2"), ("Task", "Bancs d'essai"), ("Duration (wk)", "10"), ("Type", "Achat")):
            extra[cols.index(name)] = value
        self.admin.upload(self.base + "/import?dry_run=0", (csv_text + ",".join(extra) + "\r\n").encode("utf-8"),
                          filename="plan.csv")
        p2 = {t["code"]: t for t in self.plan()["tasks"]}["P2"]
        self.assertEqual((p2["kind"], p2["burst_weeks"], p2["lead_weeks"], p2["receipt_weeks"]), ("buy", 1.0, 8.6, 0.4))
        for code in ("P1", "P2"):
            tid = {t["code"]: t for t in self.plan()["tasks"]}[code]["id"]
            self.admin.delete(self.base + "/tasks/{}".format(tid))
        js = (JS / "gantt.js").read_text("utf-8") + (JS / "plan_dialog.js").read_text("utf-8")
        for text in ("0.60.142-buy", "buyBar", "ex-buy-lead", "ex-buy-receipt", "workWeeks"):
            self.assertIn(text, js)


if __name__ == "__main__":
    unittest.main()

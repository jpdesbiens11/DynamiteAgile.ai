"""0.60.144 (D-O-157): « Paquet IA » of a Space (core/aipack*.py) and the [[CODE]] links (core/xref.py, core/aipack_links.py).

On the Rover of DEMO: the package of the whole Space re-imported unchanged is « Identique » everywhere (pages in Markdown included);
an answer of an AI creates a test under its own code, a requirement that cites it, a function « +F1 », a DFMEA row on that function
and that test, two tickets (the Story under the new Epic), a page with its image and [[…]] links -- every « +… » code becomes the real
one, in the free text too; a change of an existing item starts unticked and is written only when confirmed; nothing is removed;
what a screen refuses is refused with its reason; a reader cannot import; the xref index finds every code; « Données » exports
without passphrase and opens without one; a mixed answer (Word and HTML pages in sub-folders, Markdown, a loose sketch, a text
answer, the English of the new texts, a file the platform does not take) and a Word document alone go on as pages and sheets.

    python -m unittest tests.test_aipack -v
"""
import io
import json
import struct
import sys
import tempfile
import threading
import unittest
import zipfile
import zlib
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from core import auth, db, modules, router, startup  # noqa: E402
from core.config import load_config  # noqa: E402
from tools.api_client import ApiFailure, Client  # noqa: E402


def png(w=6, h=4):
    raw = b"".join(b"\x00" + b"\x10\x80\xf0" * w for _ in range(h))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw))
            + chunk(b"IEND", b""))


def pack(files):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        for name, data in files.items():
            z.writestr(name, data if isinstance(data, bytes) else json.dumps(data, ensure_ascii=False) if not isinstance(data, str) else data)
    return out.getvalue()


class AiPackTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        data_dir = Path(cls.tmp.name)
        cls.data_dir = data_dir
        cfg = load_config(data_dir)
        cfg["port"], cfg["require_initials"] = 0, False
        db.init_db(data_dir / "a.db", modules.registered_schema(), modules.registered_migrations())
        with db.connect() as conn:
            auth.ensure_initial_admin(conn, data_dir, dev_password="admin")
        startup.run(data_dir, cfg)
        cls.server = router.create_server(cfg, BASE_DIR / "static", data_dir)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = "http://127.0.0.1:{}".format(cls.server.server_address[1])
        cls.admin = Client(cls.url)
        cls.admin.login("admin", "admin")
        cls.pid = next(p["id"] for p in cls.admin.get("/api/me")["projects"] if p["key"] == "DEMO")
        made = cls.admin.post("/api/admin/users", {"username": "lecteur", "display_name": "Lecteur"})
        cls.admin.put("/api/admin/projects/{}/members/{}".format(cls.pid, made["user"]["id"]), {"role": "reader"})
        cls.reader = Client(cls.url)
        cls.reader.login("lecteur", made["temp_password"], new_password="Lecture-2026!")

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def export(self, query=""):
        status, headers, data = self.admin.raw_get("/api/aipack/DEMO/export.zip" + query)
        self.assertEqual(200, status, data[:300])
        return zipfile.ZipFile(io.BytesIO(data)), data

    def send(self, data, query="", who=None):
        return (who or self.admin).upload("/api/aipack/DEMO/import" + query, data, "application/zip", "reponse.zip")

    def rows(self, sql, args=()):
        with db.connect() as conn:
            return [dict(r) for r in conn.execute(sql, args)]

    def test_1_unchanged_package_is_identical(self):
        listing = self.admin.get("/api/aipack/DEMO")
        keys = {s["key"] for g in listing["groups"] for s in g["sections"]}
        self.assertTrue({"pages", "tests", "requirements", "tickets", "functions", "dfmea", "sheets"} <= keys)
        z, data = self.export()
        names = z.namelist()
        for must in ("LISEZ-MOI_IA.md", "manifest.json", "codes.json", "data/tests.json", "data/dfmea.json", "data/sheets.json"):
            self.assertIn(must, names)
        self.assertTrue(any(n.startswith("pages/PG-") and n.endswith(".md") for n in names))
        readme = z.read("LISEZ-MOI_IA.md").decode("utf-8")
        self.assertIn("[[TST-ELE-12]]", readme)
        self.assertIn("Termes techniques", readme)
        self.assertNotIn("SEAL.json", names)
        out = self.send(data)
        self.assertEqual("preview", out["mode"])
        self.assertEqual({"new": 0, "update": 0, "refused": 0}, {k: out["counts"][k] for k in ("new", "update", "refused")},
                         [e for e in out["entries"] if e["kind"] != "same"][:3])
        self.assertGreater(out["counts"]["same"], 300)
        with self.assertRaises(ApiFailure) as caught:  # nothing new: nothing written, not even a backup
            self.send(data, "?mode=apply")
        self.assertEqual(400, caught.exception.status)
        self.assertIn("Rien à appliquer", caught.exception.message)

    def test_2_answer_of_an_ai_adds_links_and_keeps_existing(self):
        z, _data = self.export("?sections=requirements,tests")
        req = next(r for r in json.loads(z.read("data/requirements.json")) if r["kind"] == "requirement")
        before = len(self.rows("SELECT id FROM dynamite_pages WHERE project_id = ?", (self.pid,)))
        answer = pack({
            "data/tests.json": [{"code": "TST-THR-90", "title": "Thermal soak du motor driver", "subject": "therm", "category": "custom",
                                 "status": "Draft", "method": "T", "objective": "Démontrer que [[+F1]] tient ; procédure dans [[+PG1]]."}],
            "data/functions.json": [{"code": "+F1", "text": "Dissiper la chaleur du motor driver", "type": "technique", "parent": "F10"}],
            "data/requirements.json": [
                {"title": "Température du motor driver", "statement": "Le système doit garder le motor driver sous 85 °C.",
                 "rationale": "Voir [[TST-THR-90]].", "kind": "requirement", "test_ref": "TST-THR-90", "priority": "high"},
                dict(req, statement=req["statement"] + " (révisé par l'IA)")],
            "data/tickets.json": [{"code": "+T1", "type": "Epic", "title": "Campagne thermique", "description": "Couvre [[TST-THR-90]]."},
                                  {"type": "Story", "title": "Monter le banc", "parent": "+T1", "description": "Suivre [[+PG1]].",
                                   "labels": ["thermique"]}],
            "data/dfmea.json": [{"function": "+F1", "failure_mode": "Surchauffe du motor driver", "effect": "Arrêt", "severity": 6,
                                 "cause": "Radiateur trop petit", "occurrence": 4, "detection": 3, "test": "TST-THR-90"}],
            "data/risks.json": [{"title": "Bad", "probability": 99}],
            "pages/+PG1 Procédure du thermal soak.md": "---\ncode: +PG1\ntitle: Procédure du thermal soak\nparent: PG-34\n---\n"
                                                       "# Procédure\n\nCet essai ([[TST-THR-90]]) vérifie [[+F1]].\n\n"
                                                       "![Banc](files/+PG1/banc.png)\n",
            "files/+PG1/banc.png": png(),
        })
        out = self.send(answer)
        kinds = {(e["section"], e["kind"]) for e in out["entries"]}
        self.assertIn(("tests", "new"), kinds)
        self.assertIn(("pages", "new"), kinds)
        update = next(e for e in out["entries"] if e["kind"] == "update")
        self.assertFalse(update["default"], "a change of an existing item starts unticked")
        refused = [e for e in out["entries"] if e["kind"] == "refused"]
        self.assertEqual(["risks"], [e["section"] for e in refused])
        self.assertFalse([e for e in out["entries"] if e["kind"] == "remove"], "nothing is ever removed by a package")
        done = self.send(answer, "?mode=apply")
        self.assertEqual(7, done["applied"]["new"])
        self.assertEqual(0, done["applied"]["update"])
        self.assertTrue(done["backup"])
        fn = self.rows("SELECT number FROM diamond_functions WHERE project_id = ? AND text LIKE 'Dissiper la chaleur%'", (self.pid,))[0]
        page = self.rows("SELECT id, parent_id, current_version FROM dynamite_pages WHERE project_id = ? AND title LIKE 'Procédure du thermal%'",
                         (self.pid,))[0]
        self.assertEqual(before + 1, len(self.rows("SELECT id FROM dynamite_pages WHERE project_id = ?", (self.pid,))))
        self.assertEqual(34, page["parent_id"])
        self.assertEqual(1, page["current_version"], "links resolved at the first write: no second version")
        test = self.rows("SELECT id, objective FROM testing_tests WHERE project_id = ? AND test_id = 'TST-THR-90'", (self.pid,))[0]
        self.assertEqual("Démontrer que [[F{}]] tient ; procédure dans [[PG-{}]].".format(fn["number"], page["id"]), test["objective"])
        body = self.rows("SELECT body FROM dynamite_versions WHERE page_id = ?", (page["id"],))[0]["body"]
        self.assertIn('"href":"#/xref/DEMO/F{}"'.format(fn["number"]), body)
        self.assertIn('"type":"image"', body)
        row = self.rows("SELECT test_id FROM diamond_dfmea WHERE project_id = ? AND failure_mode = 'Surchauffe du motor driver'", (self.pid,))[0]
        self.assertEqual(test["id"], row["test_id"])
        story = self.rows("SELECT i.parent_id, i.description, p.title AS parent FROM agile_issues i JOIN agile_issues p ON p.id = i.parent_id "
                          "WHERE i.project_id = ? AND i.title = 'Monter le banc'", (self.pid,))[0]
        self.assertEqual("Campagne thermique", story["parent"])
        self.assertEqual("Suivre [[PG-{}]].".format(page["id"]), story["description"])
        self.assertNotIn("(révisé par l'IA)", self.rows("SELECT r.statement FROM agile_requirements r JOIN agile_issues i ON i.id = r.issue_id "
                                                         "WHERE i.project_id = ? AND i.number = ?", (self.pid, int(req["code"].split("-")[1])))[0]["statement"])
        again = self.send(answer)  # the same answer once more: the new items are found again (duplicates unticked), never doubled
        self.assertFalse([e for e in again["entries"] if e["kind"] == "new" and e["default"] and e["section"] in ("tests",)])
        confirm = self.send(answer, "?mode=apply&confirm=" + update["id"] + "&skip=" + ",".join(
            e["id"] for e in again["entries"] if e["kind"] == "new"))
        self.assertEqual(1, confirm["applied"]["update"])
        changes = self.admin.get("/api/changes?space=DEMO&since=all&source=ai")
        self.assertTrue(changes["lines"])

    def test_3_reader_cannot_import_and_xref_finds_codes(self):
        z, data = self.export("?sections=tests")
        with self.assertRaises(ApiFailure) as caught:
            self.send(data, who=self.reader)
        self.assertEqual(403, caught.exception.status)
        codes = self.reader.get("/api/xref?space=DEMO")["codes"]
        self.assertEqual("Test", codes["TST-CUS-01"][0])
        self.assertTrue(codes["PG-34"][2].startswith("#/dynamite/DEMO/page/34"))
        self.assertTrue(any(c.startswith("F") and v[2].startswith("#/diamond/DEMO/ftree") for c, v in codes.items()))
        one = self.reader.get("/api/xref?space=DEMO&code=TST-CUS-01")
        self.assertEqual("#/testing/DEMO/test/TST-CUS-01", one["href"])
        with self.assertRaises(ApiFailure) as caught:
            self.reader.get("/api/xref?space=DEMO&code=NOPE-1")
        self.assertEqual(404, caught.exception.status)

    def test_4_json_answer_pasted(self):
        text = ("Voici :\n```json\n" + json.dumps({"tests": [{"code": "TST-USA-77", "title": "Prise en main", "subject": "usab"}],
                                                  "pages": [{"code": "+PG9", "title": "Notes d'usage", "body": "Voir [[TST-USA-77]]."}]})
                + "\n```\n")
        out = self.admin.upload("/api/aipack/DEMO/import", text.encode("utf-8"), "text/plain", "reponse.txt")
        self.assertEqual({"tests", "pages"}, {e["section"] for e in out["entries"] if e["kind"] == "new"})

    def test_5_data_package_without_passphrase(self):
        out = self.admin.post("/api/data/export", {"spaces": ["DEMO"]})
        status, _h, data = self.admin.raw_get("/api/data/export/" + out["token"])
        self.assertEqual(200, status)
        names = zipfile.ZipFile(io.BytesIO(data)).namelist()
        self.assertNotIn("SEAL.json", names)
        token = self.admin.upload("/api/data/upload", data, "application/zip", "donnees.zip")["token"]
        opened = self.admin.post("/api/data/open", {"token": token})
        self.assertFalse(opened["sealed"])
        with self.assertRaises(ApiFailure) as caught:
            self.admin.post("/api/data/export", {"passphrase": "court"})
        self.assertIn("12 au minimum", caught.exception.message)


    def test_6_rich_package_word_html_sheets_english(self):
        """What may come back from a round outside: data, Word and HTML pages with sub-pages, a loose sketch, a text answer, the
        English of the new texts, and a file the platform does not take."""
        from tests import docx_sample as W
        word = W.docx(W.para("Rapport thermique", "Title")
                      + W.para("", runs=W.run("Le banc ") + W.run("doit", b=True) + W.run(" tenir ; voir ") + W.run("[[TST-CUS-01]]") + W.run("."))
                      + W.para("Mesures", "Titre1") + W.para("Point A", num=("1", 0)) + W.para("Sous-point", num=("1", 1))
                      + W.para("Étape 1", num=("2", 0)) + W.table([["Capteur", "Max"], ["T1", "85 °C"]]) + W.image(), png())
        html = ("<html><head><title>Annexe A</title></head><body><h2>Annexe A</h2><p>Voir <strong>[[+PG5]]</strong>.</p>"
                "<ul><li>un<ul><li>deux</li></ul></li></ul><img src=\"data:image/png;base64,{}\" alt=\"fig\">"
                "<script>alert(1)</script></body></html>").format(__import__("base64").b64encode(png()).decode())
        answer = pack({
            "pages/+PG5 Rapport thermique.docx": word,
            "pages/+PG5 Rapport thermique/Annexe.html": html,
            "pages/PG-34 Procédures/Note de banc.md": "# Note de banc\n\nUne note.\n",
            "CB-4.1_croquis.png": png(),
            "reponse.txt": "Voici :\n```json\n" + json.dumps({"tests": [{"code": "TST-USA-88", "title": "Lecture de l'écran", "subject": "usab"}]})
                           + "\n```\n",
            "data/traductions_EN.json": {"Le banc doit tenir ; voir [[TST-CUS-01]].": "The bench must hold; see [[TST-CUS-01]].",
                                         "Une note.": "A note."},
            "mesures.xlsx": b"PK\x03\x04 not a page",
        })
        out = self.send(answer)
        pages = {e["label"]: e for e in out["entries"] if e["section"] == "pages"}
        self.assertEqual({"new"}, {e["kind"] for e in pages.values()}, pages)
        self.assertTrue(any("Rapport thermique" in k for k in pages) and any("Annexe A" in k for k in pages), pages)
        self.assertIn(("tests", "new"), {(e["section"], e["kind"]) for e in out["entries"]})
        self.assertEqual(["new"], [s["kind"] for s in out["sheets"]])
        self.assertEqual(["new"], [t["kind"] for t in out["translations"]])
        # 0.60.145 (D-O-158): the package's English comes with the preview, so an English screen shows it in English
        self.assertEqual("The bench must hold; see [[TST-CUS-01]].", out["english"]["Le banc doit tenir ; voir [[TST-CUS-01]]."])
        self.assertTrue(any("mesures.xlsx" in w for w in out["warnings"]))
        done = self.send(answer, "?mode=apply")
        self.assertEqual(2, done["translations"])
        self.assertEqual(1, done["sheets"]["created"] + done["sheets"]["attached"])
        report = self.rows("SELECT p.id, v.body FROM dynamite_pages p JOIN dynamite_versions v ON v.page_id = p.id "
                           "AND v.version = p.current_version WHERE p.project_id = ? AND p.title = 'Rapport thermique'", (self.pid,))[0]
        body = json.loads(report["body"])
        kinds = [b["type"] for b in body["content"]]
        for kind in ("heading", "paragraph", "bullet_list", "ordered_list", "table", "image"):
            self.assertIn(kind, kinds)
        self.assertIn('"href":"#/xref/DEMO/TST-CUS-01"', report["body"])
        annex = self.rows("SELECT parent_id, id FROM dynamite_pages WHERE project_id = ? AND title = 'Annexe A'", (self.pid,))[0]
        self.assertEqual(report["id"], annex["parent_id"], "a sub-folder holds the sub-pages")
        annex_body = self.rows("SELECT body FROM dynamite_versions WHERE page_id = ?", (annex["id"],))[0]["body"]
        self.assertIn('"href":"#/xref/DEMO/PG-{}"'.format(report["id"]), annex_body)
        self.assertNotIn("alert", annex_body)
        self.assertIn('"type":"image"', annex_body)
        note = self.rows("SELECT parent_id FROM dynamite_pages WHERE project_id = ? AND title = 'Note de banc'", (self.pid,))[0]
        self.assertEqual(34, note["parent_id"])
        en = dict((r["fr"], r["en"]) for r in self.rows("SELECT fr, en FROM space_i18n WHERE project_id = ?", (self.pid,)))
        self.assertEqual("A note.", en["Une note."])
        status, _h, data = self.admin.raw_get("/api/aipack/DEMO/export.zip?sections=tests&en=all")
        z = zipfile.ZipFile(io.BytesIO(data))
        self.assertEqual("A note.", json.loads(z.read("data/traductions_EN.json"))["Une note."])
        self.assertIsInstance(json.loads(z.read("data/a_traduire_EN.json")), list)
        self.assertIn("traductions_EN.json", z.read("LISEZ-MOI_IA.md").decode("utf-8"))

    def test_7_one_word_document_alone(self):
        from tests import docx_sample as W
        word = W.docx(W.para("Compte rendu de revue", "Titre1") + W.para("Décisions prises."), title="Compte rendu CDR")
        out = self.admin.upload("/api/aipack/DEMO/import", word, "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                                "CR.docx")
        self.assertEqual([("pages", "new", "Compte rendu CDR")], [(e["section"], e["kind"], e["label"]) for e in out["entries"]
                                                                  if e["kind"] != "same"])

    def test_8_tree_built_from_an_empty_diamond(self):
        """0.60.145 (D-O-158): the first function without a parent becomes the primary, so the structure takes its functions."""
        self.admin.post("/api/starter/apply", {"file": {"format": "dynamite-project-starter", "format_version": 1,
                                                        "project": {"key": "VIDE", "name": "Space vide"}}})
        answer = pack({"data/functions.json": [{"code": "+F1", "text": "Rouler seul"},
                                               {"code": "+F2", "text": "Être prêt à rouler", "parent": "+F1"},
                                               {"code": "+F3", "text": "Recevoir l'énergie", "parent": "+F2"},
                                               {"code": "+F4", "text": "Une idée hors arbre"}],
                       "data/ports.json": [{"code": "+IO1", "label": "Charge", "side": "in", "kind": "energy"}],
                       "data/parts.json": [{"code": "+P1", "name": "Battery 2S", "kind": "bought", "functions": ["+F3"]}]})
        url = "/api/aipack/VIDE/import"
        view = self.admin.upload(url, answer, "application/zip", "r.zip")
        self.assertEqual(0, view["counts"]["refused"], [e for e in view["entries"] if e["kind"] == "refused"])
        self.admin.upload(url + "?mode=apply", answer, "application/zip", "r.zip")
        pid = next(p["id"] for p in self.admin.get("/api/me")["projects"] if p["key"] == "VIDE")
        port = self.rows("SELECT id FROM diamond_ports WHERE project_id = ? AND label = 'Charge'", (pid,))[0]["id"]
        second = self.rows("SELECT number FROM diamond_functions WHERE project_id = ? AND text = 'Être prêt à rouler'", (pid,))[0]["number"]
        flows = pack({"data/flows.json": [{"code": "+FX1", "view": "general", "kind": "energy", "label": "7,4 V",
                                           "src": "IO-{}".format(port), "dst": "F{}".format(second)}]})
        view = self.admin.upload(url, flows, "application/zip", "f.zip")
        self.assertEqual({"new": 1, "refused": 0}, {k: view["counts"][k] for k in ("new", "refused")}, view["entries"])
        primary = self.rows("SELECT text FROM diamond_functions WHERE project_id = ? AND is_primary = 1", (pid,))
        self.assertEqual(["Rouler seul"], [r["text"] for r in primary])
        self.assertEqual(1, len(self.rows("SELECT id FROM diamond_parts WHERE project_id = ?", (pid,))))


class MarkdownTest(unittest.TestCase):
    def test_round_trip_is_stable(self):
        from core import aipack_md, aipack_mdout
        md = ("# Titre\n\nTexte **gras**, *italique*, ++souligné++, ~~barré~~, `code`, [[TST-ELE-12]], [[F3|la fonction]], "
              "[lien](https://example.com), {{status:OK|green}}.\n\n> [!WARNING]\n> Attention.\n\n| a | b |\n|---|---|\n"
              "| [[PG-4]] | {{status:EN COURS|blue}} |\n\n- un\n- deux\n  - sous\n\n1. premier\n2. second\n\n```\nx = 1\n```\n\n"
              "{{toc}}\n\nLe texte \\[[CLE-12]] reste du texte, comme 1\\. ceci et snake\\_case.\n")
        body, codes = aipack_md.parse(md, "EQP")
        self.assertEqual(["TST-ELE-12", "F3", "PG-4"], codes)
        once = aipack_mdout.render(body, "EQP")
        twice = aipack_mdout.render(aipack_md.parse(once, "EQP")[0], "EQP")
        self.assertEqual(once, twice)
        from modules.dynamite import content
        content.validate(body)


if __name__ == "__main__":
    unittest.main()

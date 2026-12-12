"""The Rover, built pass after pass with an AI agent: the data of the Co-Intelligence guide (video, PDF, presentation).

Pass 0 is the Project Starter of « Commencer » (the team, the needs, the Storyline, the PDP time codes); passes 1 to 5 are the
answers an AI agent gives to the « Paquet IA » of the Space, each one a .zip the importer reads as it is:

    1  requirements and Test Base           (Goldmine, Testing; [[TST-…]] links in the acceptance criteria)
    2  functional tree, inputs / outputs, parts   (Diamond)
    3  functional structure, project risks, DFMEA (each failure mode on its key test)
    4  Dynamite pages and the Agile backlog  (sub-pages, [[CODE]] links, one page in Word)
    5  stabilisation: the AI reviews the whole Space -- one new test, three changes, everything else identical

Every pass also carries the English of its texts (data/traductions_EN.json, from the Rover dictionary of the platform), so the
FR | EN switch shows the Space in English. The content comes from deploy/spaces_exemples/rover.json, read back by the platform
itself (`source_zip`): the codes of the source are turned into « +… » codes, or into the real codes of the target Space once an
earlier pass created the item.

    python3 tools/guide_ia/passes.py --port 8092 --key ROVER   # writes the starter and applies every pass through the API
"""
import argparse
import io
import json
import re
import sys
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(BASE))

from tools.guide_ia import passes_text as PT  # noqa: E402

SECTIONS_ALL = "pages,tests,requirements,tickets,story,functions,ports,parts,flows,risks,dfmea"
PASSES = {
    1: ["requirements", "tests"],
    2: ["functions", "ports", "parts"],
    3: ["flows", "risks", "dfmea"],
    4: ["pages", "tickets"],
}
TEMP = {"requirements": "Q", "tickets": "T", "functions": "F", "ports": "IO", "parts": "P", "flows": "FX", "risks": "RK",
        "dfmea": "D", "pages": "PG", "story": "S"}
NATURAL = {"requirements": "statement", "tests": "title", "functions": "text", "ports": "label", "parts": "name",
           "risks": "title", "tickets": "title", "pages": "title", "story": "title"}
CODE = re.compile(r"\b(?:[A-Z][A-Z0-9]{1,9}-\d+|TST-[A-Z]{3}-\d+|F\d+|IO-\d+|P-\d+|FX-\d+|R-\d+|D-\d+|S-\d+|PG-\d+)\b")
SKIP_TEXT = {"code", "status", "priority", "kind", "source", "category", "subject", "level", "view", "side", "response", "phase",
             "type", "method", "importance", "kano", "stakeholder", "derived_from", "test_ref", "functions", "parent", "src", "dst",
             "function", "test", "risk", "assignee", "owner", "action_owner", "due_date", "action_due", "revision", "verification_method"}


def english():
    out = {}
    for path in sorted((BASE / "static" / "i18n").glob("demo_en_*.json")):
        out.update(json.loads(path.read_text(encoding="utf-8")))
    return out


def starter():
    """Pass 0: what the 26-question interview gives -- the project, the team, the needs and the Storyline, nothing more."""
    rover = json.loads((BASE / "deploy" / "spaces_exemples" / "rover.json").read_text(encoding="utf-8"))
    home = next(p for p in rover["pages"] if p["parent"] is None)
    return {
        "format": rover["format"], "format_version": rover["format_version"], "language": "fr",
        "generated_by": "Agent IA (entrevue de départ)", "generated_at": "2026-12-12",
        "project": dict(rover["project"]),
        "team": rover["team"],
        "requirements": [r for r in rover["requirements"] if r["kind"] == "need"],
        "pages": [dict(home, parent=None)],
        "diamond": {"story": rover["diamond"]["story"]},
    }


def read_pack(data):
    """{section: [items]} and {page title: (front matter, body)} of an exported package."""
    z = zipfile.ZipFile(io.BytesIO(data))
    out = {}
    for name in z.namelist():
        if name.startswith("data/") and name.endswith(".json") and name.count("/") == 1:
            value = json.loads(z.read(name))
            if isinstance(value, list):
                out[name[5:-5]] = value
    pages = {}
    for name in z.namelist():
        if name.startswith("pages/") and name.endswith(".md"):
            text = z.read(name).decode("utf-8")
            head, body = text[4:].split("\n---\n", 1)
            meta = dict(line.split(": ", 1) if ": " in line else (line.rstrip(":"), "") for line in head.splitlines())
            pages[meta["title"]] = (meta, body)
    return out, pages


class Mapper:
    """Source code -> code in the target Space: the real code of an item an earlier pass created, the « +… » code of an item
    of this pass, nothing for an item still to come (the link waits for a later pass)."""

    def __init__(self, source, target):
        self.src, self.tgt = source, target
        self.real, self.temp = {}, {}
        self.taken = {it["code"] for it in target.get("tests", [])}  # the catalogue Test Base a new Space starts with
        for sec, field in NATURAL.items():
            have = {str(it.get(field)): it["code"] for it in target.get(sec, [])}
            for it in source.get(sec, []):
                if str(it.get(field)) in have:
                    self.real[it["code"]] = have[str(it.get(field))]

    def new(self, sec, item):
        code = item["code"]
        if sec == "tests":  # the team names its tests (TST-ELE-01): an unknown code creates the test under that code, the next
            family, n = code.rsplit("-", 1)  # free number of its family when the catalogue already uses it
            while code in self.taken:
                n = "{:02d}".format(int(n) + 1)
                code = "{}-{}".format(family, n)
            self.taken.add(code)
            self.temp[item["code"]] = code
            return code
        tail = code.split("-")[-1] if "-" in code else code[1:]
        self.temp[code] = "+" + TEMP[sec] + tail
        return self.temp[code]

    def one(self, code):
        code = code.strip()
        return self.real.get(code) or self.temp.get(code) or ("" if CODE.fullmatch(code) and not code.startswith("TST-") else code)

    def many(self, text):
        return ", ".join(c for c in (self.one(x) for x in str(text).split(",") if x.strip()) if c)

    def links(self, text):
        return re.sub(r"\[\[([^\]]+)\]\]", lambda m: "[[{}]]".format(self.one(m.group(1)) or m.group(1)), text)


def _plain(item):
    return [v for k, v in item.items() if isinstance(v, str) and len(v) > 2 and k not in SKIP_TEXT]


def build(n, source_data, target_data, en):
    """The answer of pass n as {zip name: content}: the items of its sections the target does not have yet."""
    source, pages = read_pack(source_data)
    target, tpages = read_pack(target_data)
    m = Mapper(source, target)
    files, texts, extra = {}, [], {}
    if n == 1:  # the English of what « Commencer » created comes back with the first answer
        texts += [t for sec in ("requirements", "story") for it in target.get(sec, []) for t in _plain(it)]
        texts += [t for title, (_meta, body) in tpages.items() for t in [title] + PT.md_texts(body)]
        texts += [i.get("t") for it in target.get("story", []) for i in it.get("items", []) if i.get("t")]
    todos = {}
    for sec in PASSES[n]:  # every new item of the pass gets its code first: the items of the pass point at each other
        if sec != "pages":
            todos[sec] = [it for it in source.get(sec, []) if it["code"] not in m.real
                          and not (sec == "requirements" and it["kind"] == "need")]
            for it in todos[sec]:
                m.new(sec, it)
    for sec, todo in todos.items():
        out = []
        for it in todo:
            row = {k: v for k, v in it.items() if k not in ("status", "score", "level", "ticket", "rpn", "ap", "class", "risk")}
            row["code"] = m.temp[it["code"]]
            for key in ("parent", "function", "src", "dst"):
                if key in row and row[key]:
                    row[key] = m.one(row[key])
            for key in ("derived_from", "test_ref", "test"):
                if row.get(key):
                    row[key] = m.many(row[key])
            if sec == "requirements":
                row["functions"] = ""
                if row.get("test_ref"):
                    old = row.get("acceptance_criteria", "")
                    row["acceptance_criteria"], english_text = PT.verified(old, en.get(old, old), it["test_ref"])  # source codes:
                    english_text = m.links(english_text)  # the links below are mapped once
                    extra[m.links(row["acceptance_criteria"])] = english_text
            if sec == "parts":
                row["functions"] = [m.one(f) for f in it.get("functions", []) if m.one(f)]
            if sec == "flows" and not (row.get("src") and row.get("dst")):
                continue
            for key, value in list(row.items()):
                if isinstance(value, str) and "[[" in value:
                    row[key] = m.links(value)
            texts += _plain(it)
            out.append(row)
        files["data/{}.json".format(sec)] = out
    if "pages" in PASSES[n]:
        texts += _pages(files, pages, tpages, m, source, extra)
    pairs = PT.pairs(texts, en, extra)
    if pairs:
        files["data/traductions_EN.json"] = pairs
    return files


def _pages(files, pages, tpages, m, source, extra):
    """The pages of the wiki under their « +… » codes, sub-pages by their parent; one comes back as a Word document."""
    from tools.guide_ia import passes_docx
    todo = {t: v for t, v in pages.items() if t not in tpages}
    for title, (meta, _body) in todo.items():
        m.temp[meta["code"]] = "+PG" + meta["code"].split("-")[-1]
    for title, (meta, _body) in tpages.items():
        src = next((v[0]["code"] for t, v in pages.items() if t == title), None)
        if src:
            m.real[src] = meta["code"]
    texts, word = [], []
    for title, (meta, body) in todo.items():
        links = PT.page_links(title, source)
        if links:
            body = body.rstrip() + "\n\n" + links[0]
            extra[links[0].split("**")[1]] = links[1].split("**")[1]  # the bold label; the links are codes
        body = m.links(body) + "\n"
        code, parent = m.temp[meta["code"]], m.one(meta.get("parent") or "")
        name = "pages/{} {}.md".format(code, re.sub(r"[^\w\- ]", "", title)[:40].strip())
        if title == PT.WORD_PAGE:
            files[name[:-3] + ".docx"] = passes_docx.page(title, body, code, parent)
            word.append({"code": code, "title": title, "parent": parent})
        else:
            files[name] = "---\ncode: {}\ntitle: {}\nparent: {}\n---\n".format(code, title, parent) + body
        texts += [title] + PT.md_texts(body)
    if word:
        files["data/pages.json"] = word
    return texts


def stabilise(target_data, en):
    """Pass 5: the AI gives the whole Space back after its review. One new test, three changes, everything else identical."""
    target, _pages = read_pack(target_data)
    files = {"data/{}.json".format(sec): items for sec, items in target.items() if sec in ("tests", "requirements", "dfmea", "functions")}
    extra = PT.review(files, en)
    files["data/traductions_EN.json"] = PT.pairs([], en, extra)
    return files


def to_zip(files):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, value in files.items():
            if isinstance(value, bytes):
                z.writestr(name, value)
            else:
                z.writestr(name, value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=1))
    return out.getvalue()


def main():
    from tools.guide_ia import source
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--key", default="ROVER")
    ap.add_argument("--password", default=source.PASSWORD)
    ap.add_argument("--out", type=Path, default=Path("/tmp/guide_ia"))
    ap.add_argument("--pass", dest="only", type=int, help="write only this pass (0 = the starter), do not apply it")
    ap.add_argument("--start", type=int, default=0, help="first pass to write and apply (the earlier ones are in the Space)")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    c = source.client(args.port, args.password)
    src = source.source_zip(args.out)
    en = english()
    steps = [args.only] if args.only is not None else list(range(args.start, 6))
    for n in steps:
        if n == 0:
            data = starter()
            data["project"]["key"] = args.key
            (args.out / "pass0_starter.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
            if args.only is None:
                c.post("/api/starter/apply", {"file": data})
            print("pass 0: starter written")
            continue
        _st, _h, current = c.raw_get("/api/aipack/{}/export.zip?sections={}&pages=all&files=0&en=none".format(args.key, SECTIONS_ALL))
        files = build(n, src, current, en) if n < 5 else stabilise(current, en)
        data = to_zip(files)
        path = args.out / "pass{}_reponse_IA.zip".format(n)
        path.write_bytes(data)
        print("pass {}: {} ({} Ko)".format(n, path.name, len(data) // 1024))
        if args.only is None:
            source.apply(c, args.key, data, path.name)


if __name__ == "__main__":
    main()

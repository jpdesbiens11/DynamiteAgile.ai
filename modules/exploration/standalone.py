"""Exploration (0.60.144, D-O-157): the Gantt as one HTML file, to share with people who have no account -- a director,
a partner team abroad. The file is the plan screen itself, read only: zoom, scale, filters, folded phases, meeting
view, h · $, « Synthèse », full screen, task details, FR | EN. It opens in any browser from a disk, an e-mail or a
shared folder, with no server and no network: styles, scripts, the plan (JSON), the flags and icons (data: addresses)
and the part of the English dictionary the plan needs are inside (static/js/exploration/standalone.js stands in for
the server). Nothing of the platform is reachable from it: no address, no account name, no write.

GET /api/exploration/p/<pid>/export.html[?lang=fr|en] -- any member of the Space (a guest too, like the other exports).
"""

import base64
import datetime as dt
import json
import re
from pathlib import Path

from core import space_i18n
from core.files import RawFile

from . import plan

STATIC = Path(__file__).resolve().parent.parent.parent / "static"
STYLES = ["css/app.css", "css/themes.css", "css/sketch.css", "css/agile.css", "css/exploration.css"]
BEFORE = ["js/api.js", "js/tools/i18n.js", "js/tools/i18n_dom.js", "js/tools/choices.js", "js/exploration/standalone.js"]
SKIP = {"/js/exploration/exploration_io.js"}  # the Import / Export screen (the export buttons are hidden by CSS)

WORDS = {
    "fr": {"asof": "État au", "by": "exporté par", "badge": "Lecture seule",
           "readonlyTip": "Copie du plan exportée de DynamiteAgile : on regarde, on filtre, on zoome ; rien n'est enregistré.",
           "readonly": "Lecture seule : ce fichier est une copie du plan. Les changements se font dans DynamiteAgile."},
    "en": {"asof": "As of", "by": "exported by", "badge": "Read only",
           "readonlyTip": "Copy of the plan exported from DynamiteAgile: look, filter, zoom; nothing is saved.",
           "readonly": "Read only: this file is a copy of the plan. Changes are made in DynamiteAgile."},
}

CSS = """
/* stand-alone Gantt (0.60.144): no top bar of the platform, no Space menu, no export / import / window buttons */
.ag-sidebar, .ex-not-full, .ex-toolbar > label.check { display: none !important; }
.ag-layout { display: block; min-height: 0; }
.exs-bar { display: flex; flex-wrap: wrap; align-items: center; gap: .4rem 1rem; padding: .5rem 1.2rem;
  background: #1f2a44; color: #fff; font-size: .9rem; }
.exs-bar * { color: inherit; }
.exs-logo { font-weight: 800; font-size: 1.15rem; letter-spacing: -.01em; }
.exs-bar .exs-logo-a { color: #ff8a3d; } .exs-bar .exs-logo-b { color: #8fc1ff; }
.exs-title { font-weight: 600; } .exs-meta { opacity: .8; }
.exs-ro { border: 1px solid rgba(255,255,255,.5); border-radius: 999px; padding: .05rem .6rem; font-size: .8rem; }
.exs-langs { margin-left: auto; display: inline-flex; gap: 2px; }
.exs-lang { background: transparent; color: #fff; border: 1px solid rgba(255,255,255,.45); padding: .15rem .55rem;
  cursor: pointer; font: inherit; font-size: .8rem; }
.exs-bar .exs-lang.on { background: #fff; color: #1f2a44; font-weight: 700; }
"""


def _read(rel):
    return (STATIC / rel).read_text(encoding="utf-8")


def _data_uri(rel, mime="image/svg+xml"):
    path = STATIC / rel
    if not path.is_file():
        return None
    return "data:{};base64,{}".format(mime, base64.b64encode(path.read_bytes()).decode("ascii"))


def _scripts():
    from core.modules import MODULE_MANIFEST  # core.modules imports this module
    entry = next(m for m in MODULE_MANIFEST if m["key"] == "exploration")
    return BEFORE + [s.lstrip("/") for s in entry["scripts"] if s not in SKIP]


def _script_tag(text):
    if re.search(r"</script", text, re.I):  # never in our sources; refuse rather than build a broken page
        raise ValueError("script contains </script")
    return "<script>\n" + text + "\n</script>"


def _json_tag(value):
    text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    # inside <script type="application/json">: no « </ » nor « <!-- », and the two separators JS refuses in old engines
    text = text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    text = text.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    return '<script type="application/json" id="da-standalone">' + text + "</script>"


def _norm(text):
    return re.sub(r"\s+", " ", str(text)).strip()


def dictionary(conn, project_id, corpus):
    """The French -> English pairs of the tool's dictionary (and of the Space) that occur in the plan screen or the
    plan: a few kB instead of the 1 MB of the whole tool."""
    pairs = {}
    for path in sorted((STATIC / "i18n").glob("*en_*.json")):
        try:
            pairs.update(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    pairs.update(space_i18n.pairs_for(conn, [project_id]))
    hay = _norm(corpus)
    out = {}
    for fr, en in pairs.items():
        key = _norm(fr)
        if not key or not en:
            continue
        if "#" in key:
            pieces = [p.strip() for p in key.split("#") if p.strip()]
            if pieces and all(p in hay for p in pieces):
                out[fr] = en
        elif key in hay:
            out[fr] = en
    return out


def plan_data(ctx):
    """The plan as the screen receives it, for a reader: no account names, no ids of the platform's people."""
    data = plan.api_plan(ctx)
    data.update(role="reader", can_admin=False, me=None)
    data["members"] = [{"id": m["id"], "display_name": m["display_name"], "username": ""} for m in data.get("members", [])]
    return data


def build(ctx, project, project_id, lang):
    data = plan_data(ctx)
    today = dt.date.today().isoformat()
    assets = {}
    for path in sorted((STATIC / "img" / "flags").glob("*.svg")):
        assets["/img/flags/" + path.name] = _data_uri("img/flags/" + path.name)
    mark = _data_uri("img/marks/exploration.svg")
    if mark:
        assets["/img/marks/exploration.svg"] = mark
    assets["/img/competencies.svg"] = ""  # the sprite is in the page: <use href="#k-…">
    scripts = [(rel, _read(rel)) for rel in _scripts()]
    corpus = "\n".join(text for rel, text in scripts if "/exploration/" in rel) + "\n" + json.dumps(data, ensure_ascii=False)
    bundle = {"project": {"id": project_id, "key": project["key"], "name": project["name"]}, "plan": data,
              "lang": lang, "exported_on": today, "exported_by": ctx.user["display_name"] or "",
              "words": WORDS, "assets": assets, "dictionary": dictionary(ctx.conn, project_id, corpus)}
    styles = "\n".join(_read(rel) for rel in STYLES)
    styles = re.sub(r"@font-face\s*\{[^}]*\}", "", styles).replace("</", "<\\/") + CSS
    sprite = _read("img/competencies.svg")
    title = "{} · {} — Gantt ({})".format(project["key"], project["name"], today)
    parts = [
        "<!DOCTYPE html>",
        '<html lang="{}" data-theme="atlassian" data-sketch="carnet">'.format("en" if lang == "en" else "fr"),
        "<head>", '<meta charset="utf-8">', '<meta name="viewport" content="width=device-width, initial-scale=1">',
        '<meta name="generator" content="DynamiteAgile — Exploration (Gantt autonome)">',
        "<title>" + _escape(title) + "</title>",
        "<style>\n" + styles + "\n</style>", "</head>",
        "<body>", '<div id="exs-top"></div>', '<main id="main" class="content"></main>',
        '<div hidden aria-hidden="true">' + sprite + "</div>",
        _json_tag(bundle),
    ]
    parts += [_script_tag(text) for _rel, text in scripts]
    parts += ["<script>DA.standaloneBoot();</script>", "</body>", "</html>"]
    return "\n".join(parts).encode("utf-8")


def _escape(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def api_export_html(ctx):
    project_id, _role = plan.access(ctx)
    project = ctx.conn.execute("SELECT key, name FROM projects WHERE id = ?", (project_id,)).fetchone()
    lang = "en" if (ctx.query or {}).get("lang") == "en" else "fr"
    data = build(ctx, project, project_id, lang)
    name = "{}_gantt_{}.html".format(project["key"], dt.date.today().isoformat())
    return RawFile(data, name, "text/html; charset=utf-8")

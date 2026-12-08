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

from . import countries, critical, fields, nonhr, plan, transfer, xlsx

STATIC = Path(__file__).resolve().parent.parent.parent / "static"
STYLES = ["css/app.css", "css/themes.css", "css/sketch.css", "css/agile.css", "css/exploration.css"]
BEFORE = ["js/api.js", "js/tools/i18n.js", "js/tools/i18n_dom.js", "js/tools/choices.js", "js/exploration/standalone.js",
          "js/exploration/standalone_xlsx.js", "js/exploration/standalone_plan.js", "js/exploration/standalone_build.js",
          "js/exploration/standalone_write.js", "js/exploration/standalone_sheets.js", "js/exploration/standalone_edit.js",
          "js/exploration/standalone_save.js"]
SKIP = {"/js/exploration/exploration_io.js"}  # the Import / Export screen (the export buttons are hidden by CSS)

WORDS = {
    "fr": {"asof": "État au", "by": "exporté par", "badge": "Lecture seule",
           "readonlyTip": "Copie du plan : on regarde, on filtre, on zoome ; les changements se font dans le fichier Excel "
                          "du plan ou dans DynamiteAgile.",
           "readonly": "Lecture seule : changez le plan dans son fichier Excel (puis « Ouvrir un Excel… ») ou dans DynamiteAgile.",
           # 0.60.145 (D-O-158): the file as a viewer of the plan's Excel workbook
           "source": "Source :", "read": "lu le", "open": "Ouvrir un Excel…",
           "openTip": "Afficher un classeur Excel du plan (le format de « Exporter : Excel » de DynamiteAgile). "
                      "On peut aussi déposer le fichier sur la page.",
           "reload": "↻ Recharger", "reloadTip": "Relire le même fichier Excel après l'avoir changé et enregistré",
           "excelTip": "Télécharger le classeur Excel du plan affiché",
           "saveHtml": "Enregistrer ce HTML", "saveTip": "Un nouveau fichier .html qui contient le plan affiché et son classeur "
                                                      "Excel : un seul fichier à partager",
           "loaded": "Plan lu : # task(s).", "problems": "Lignes laissées de côté ou problèmes du fichier :",
           "line": "Ligne", "close": "Fermer",
           # 0.60.148: the blank file -- no plan inside, a generic title until a workbook is opened
           "blankName": "Plan de projet (Gantt)",
           "blankHint": "Aucun plan dans ce fichier : « Ouvrir un Excel… » ou déposez le classeur sur la page.",
           # 0.60.149: the changes, saved into the Excel workbook
           "dropChanges": "Des changements ne sont pas encore enregistrés dans l'Excel. Les abandonner et ouvrir ce classeur ?",
           "saveExcel": "Enregistrer l'Excel…",
           "saveExcelTip": "Choisir le fichier Excel où enregistrer le plan (une fois) : ensuite, chaque changement s'y enregistre tout seul",
           "copied": "Copie de début de session enregistrée : #",
           "copyAsk": "Première modification de la session : gardez d'abord une copie du classeur tel qu'il était à l'ouverture (session #).",
           "copyBtn": "Enregistrer la copie…", "copyTip": "Une copie datée du classeur avant vos changements, à côté du fichier d'origine",
           "copySkip": "Continuer sans copie", "copySkipTip": "Enregistrer directement dans le fichier d'origine",
           "saved": "✓ Enregistré dans # à @", "saving": "Enregistrement…",
           "linked": "Relié à # : chaque changement s'y enregistre",
           "linkedTip": "Les changements faits ici remplacent le classeur Excel, dans la même structure, quelques instants après",
           "downloaded": "✓ Excel téléchargé à @ (le navigateur ne peut pas écrire dans le fichier d'origine)",
           "locked": "Le classeur est ouvert dans Excel (ou en lecture seule) : fermez-le, l'enregistrement reprend tout seul.",
           "retry": "Réessayer", "permission": "Le navigateur demande la permission d'écrire dans le classeur.",
           "allow": "Autoriser l'enregistrement",
           "conflict": "Le classeur a changé ailleurs (Excel, un collègue) depuis sa lecture ici.",
           "reloadTheirs": "↻ Prendre le fichier", "reloadTheirsTip": "Relire le classeur tel qu'il est maintenant (les changements faits ici sont perdus)",
           "overwrite": "Écraser avec mes changements", "overwriteTip": "Remplacer le classeur par le plan affiché ici",
           "failed": "Enregistrement impossible :",
           "dirty": "● Changements non enregistrés : « Enregistrer l'Excel… »"},
    "en": {"asof": "As of", "by": "exported by", "badge": "Read only",
           "readonlyTip": "Copy of the plan: look, filter, zoom; changes are made in the plan's Excel workbook or in "
                          "DynamiteAgile.",
           "readonly": "Read only: change the plan in its Excel workbook (then « Open an Excel… ») or in DynamiteAgile.",
           "source": "Source:", "read": "read on", "open": "Open an Excel…",
           "openTip": "Show an Excel workbook of the plan (the format of DynamiteAgile's « Export: Excel »). "
                      "You can also drop the file on the page.",
           "reload": "↻ Reload", "reloadTip": "Read the same Excel file again after changing and saving it",
           "excelTip": "Download the Excel workbook of the plan shown",
           "saveHtml": "Save this HTML", "saveTip": "A new .html file holding the plan shown and its Excel workbook: "
                                                  "one file to share",
           "loaded": "Plan read: # task(s).", "problems": "Rows left out or problems in the file:",
           "line": "Row", "close": "Close",
           "blankName": "Project plan (Gantt)",
           "blankHint": "No plan in this file: « Open an Excel… » or drop the workbook on the page.",
           "dropChanges": "Some changes are not saved into the Excel yet. Drop them and open this workbook?",
           "saveExcel": "Save the Excel…",
           "saveExcelTip": "Choose the Excel file to save the plan into (once): then each change is saved there by itself",
           "copied": "Session start copy saved: #",
           "copyAsk": "First change of the session: first keep a copy of the workbook as it was when opened (session #).",
           "copyBtn": "Save the copy…", "copyTip": "A dated copy of the workbook before your changes, next to the original file",
           "copySkip": "Go on without a copy", "copySkipTip": "Save straight into the original file",
           "saved": "✓ Saved into # at @", "saving": "Saving…",
           "linked": "Linked to #: each change is saved there",
           "linkedTip": "Changes made here replace the Excel workbook, in the same structure, a few moments later",
           "downloaded": "✓ Excel downloaded at @ (the browser cannot write into the original file)",
           "locked": "The workbook is open in Excel (or read only): close it, saving goes on by itself.",
           "retry": "Try again", "permission": "The browser asks for permission to write into the workbook.",
           "allow": "Allow saving",
           "conflict": "The workbook changed elsewhere (Excel, a colleague) since it was read here.",
           "reloadTheirs": "↻ Take the file", "reloadTheirsTip": "Read the workbook as it is now (changes made here are lost)",
           "overwrite": "Overwrite with my changes", "overwriteTip": "Replace the workbook by the plan shown here",
           "failed": "Cannot save:",
           "dirty": "● Unsaved changes: « Save the Excel… »"},
}

CSS = """
/* stand-alone Gantt (0.60.144): no top bar of the platform, no Space menu, no export / import / window buttons */
.ag-sidebar, .ex-not-full, .ex-toolbar > label.check { display: none !important; }
.ag-layout { display: block; min-height: 0; }
/* 0.60.146: the bar is the platform's own top bar in the Carnet theme (white, pencil line, Baloo 2 logo) */
.topbar.exs-bar { height: auto; min-height: 60px; flex-wrap: wrap; gap: .45rem 1.1rem; padding: .45rem 1.25rem; font-size: .9rem; }
.exs-title { font-weight: 650; } .exs-meta { color: var(--text-muted, #5e6c84); }
.exs-save { font-size: .8rem; padding: .1rem .55rem; border-radius: var(--r-hand, 999px); border: 1.5px solid currentColor;
  white-space: nowrap; max-width: 34rem; overflow: hidden; text-overflow: ellipsis; }
.exs-save.is-ok { color: var(--ok, #2d7a52); } .exs-save.is-busy { color: var(--muted, #5a6a79); }
.exs-save.is-warn { color: var(--warn, #9a6512); white-space: normal; } .exs-save.is-bad { color: var(--danger, #b83a2e); white-space: normal; }
.exs-save-group { display: inline-flex; align-items: center; gap: .4rem; flex-wrap: wrap; }
.exs-ro { border: 1.5px solid currentColor; border-radius: var(--r-hand, 999px); padding: .05rem .6rem; font-size: .78rem;
  color: var(--text-muted, #5e6c84); }
.exs-langs { display: inline-flex; gap: 2px; }
.exs-actions { margin-left: auto; display: inline-flex; flex-wrap: wrap; gap: .35rem; }
.exs-notice { position: relative; margin: .6rem 1.2rem 0; padding: .6rem 2.2rem .6rem .9rem; border: 1px solid #e2a03f;
  background: #fff6e5; border-radius: 6px; font-size: .88rem; }
.exs-notice ul { margin: .3rem 0 0 1.1rem; padding: 0; }
.exs-close { position: absolute; top: .3rem; right: .5rem; border: 0; background: none; font-size: 1.2rem; cursor: pointer; }
body.exs-drop::after { content: ""; position: fixed; inset: 8px; border: 3px dashed #2f6fde; border-radius: 12px;
  background: rgba(47, 111, 222, .08); pointer-events: none; z-index: 9999; }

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


def rules():
    """The word lists of transfer.read_file / plan.clean / fields / countries / nonhr, for standalone_plan.js: one source."""
    return {"aliases": transfer.ALIASES, "statuses": plan.STATUSES, "status_aliases": plan.STATUS_ALIASES,
            "countries": {c: [fr, en, list(more)] for c, (fr, en, more) in countries.COUNTRIES.items()},
            "tags": countries.TAGS, "categories": {c: list(v) for c, v in nonhr.CATEGORIES.items()},
            "category_lookup": dict(nonhr._LOOKUP), "skill_words": fields.SKILL_WORDS, "cost_sheets": list(nonhr.SHEET_NAMES),
            # 0.60.149: what standalone_write.js needs to write the workbook exactly as « Exporter : Excel »
            "xlsx": {"styles": xlsx.STYLES, "columns": [h for h, _k in transfer.COLUMNS],
                     "readme_rules": [list(r) for r in transfer.readme_rules()], "status_labels": transfer.STATUS_LABELS,
                     "cost_headers": list(nonhr.HEADERS), "max_weeks": transfer.MAX_WEEK_COLUMNS,
                     "settings_ranges": {k: [lo, hi] for k, (_d, lo, hi) in critical.SETTINGS.items()},
                "settings_digits": critical.DIGITS,
                     "currencies": list(critical.CURRENCIES)}}


def plan_data(ctx):
    """The plan as the screen receives it, for a reader: no account names, no ids of the platform's people."""
    data = plan.api_plan(ctx)
    data.update(role="reader", can_admin=False, me=None)
    data["members"] = [{"id": m["id"], "display_name": m["display_name"], "username": ""} for m in data.get("members", [])]
    return data


def blank_data(ctx):
    """0.60.148: the plan of the blank file -- no task, no person, no Space's settings: only the platform's defaults,
    so that nothing of the Space it was made from travels in it. The workbook opened later brings everything."""
    data = plan_data(ctx)
    start = dt.date.today() - dt.timedelta(days=dt.date.today().weekday())
    settings = critical.read_settings(ctx.conn, None)
    data.update(start_date=start.isoformat(), tasks=[], members=[], assignees=[], settings=settings,
                summary=critical.summary([], start, settings))
    return data


def build(ctx, project, project_id, lang, blank=False):
    data = blank_data(ctx) if blank else plan_data(ctx)
    today = dt.date.today().isoformat()
    assets = {}
    for path in sorted((STATIC / "img" / "flags").glob("*.svg")):
        assets["/img/flags/" + path.name] = _data_uri("img/flags/" + path.name)
    mark = _data_uri("img/marks/exploration.svg")
    if mark:
        assets["/img/marks/exploration.svg"] = mark
    logo = _data_uri("favicon.svg")
    if logo:
        assets["/favicon.svg"] = logo
    assets["/img/competencies.svg"] = ""  # the sprite is in the page: <use href="#k-…">
    scripts = [(rel, _read(rel)) for rel in _scripts()]
    corpus = "\n".join(text for rel, text in scripts if "/exploration/" in rel) + "\n" + json.dumps(data, ensure_ascii=False)
    shown = {"id": project_id, "key": project["key"], "name": project["name"]}
    if blank:  # nothing of the Space: a neutral key (the route of the screen, never shown) and a generic title
        shown = {"id": 0, "key": "GANTT", "name": WORDS[lang]["blankName"], "label": ""}
    bundle = {"project": shown, "plan": data, "blank": blank,
              "lang": lang, "exported_on": today, "exported_by": "" if blank else ctx.user["display_name"] or "",
              "words": WORDS, "assets": assets, "dictionary": dictionary(ctx.conn, project_id, corpus),
              "rules": rules(),  # 0.60.145 (D-O-158): the word lists of the import, for the Excel viewer
              "excel": None if blank else base64.b64encode(transfer.export_xlsx(ctx.conn, project)).decode("ascii"),
              "excel_name": None if blank else "{}_exploration_{}.xlsx".format(project["key"], today), "source": None}
    styles = "\n".join(_read(rel) for rel in STYLES)
    font = _data_uri("fonts/baloo2-logo.woff2", "font/woff2")  # the logo's font (D-O-040), inside the file
    styles = styles.replace('url("/fonts/baloo2-logo.woff2")', 'url("{}")'.format(font) if font else "local(x)")
    # 0.60.148: every picture the styles name (e.g. the Carnet's empty plan) travels in the file too
    styles = re.sub(r'url\("(/img/[^"]+\.svg)"\)', lambda m: 'url("{}")'.format(_data_uri(m.group(1)[1:]) or "data:,"), styles)
    styles = re.sub(r"@font-face\s*\{[^}]*url\(\"/[^}]*\}", "", styles).replace("</", "<\\/") + CSS
    sprite = _read("img/competencies.svg")
    title = (WORDS[lang]["blankName"] if blank else "{} · {} — Gantt ({})".format(project["key"], project["name"], today))
    parts = [
        "<!DOCTYPE html>",
        '<html lang="{}" data-theme="atlassian" data-sketch="carnet" data-module="exploration">'.format("en" if lang == "en" else "fr"),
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
    project = ctx.conn.execute("SELECT id, key, name FROM projects WHERE id = ?", (project_id,)).fetchone()
    lang = "en" if (ctx.query or {}).get("lang") == "en" else "fr"
    blank = (ctx.query or {}).get("blank") == "1"  # 0.60.148: the blank viewer, nothing of this Space inside
    data = build(ctx, project, project_id, lang, blank)
    name = ("Gantt_{}.html" if blank else project["key"] + "_gantt_{}.html").format(dt.date.today().isoformat())
    return RawFile(data, name, "text/html; charset=utf-8")

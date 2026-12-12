"""« Paquet IA » of a Space (0.60.144, D-O-157): the whole Space, or the part the team ticks, as one .zip an AI assistant reads,
completes and hands back -- no passphrase, no seal: a file made to be edited.

  GET  /api/aipack/<KEY>               what can travel: the sections (Pages, Test Base, requirements, tickets, each page of
                                       Diamond), their counts, the page tree; the reader's role
  GET  /api/aipack/<KEY>/export.zip    ?sections=tests,dfmea,…&pages=all|12,14&files=1&mode=complete|review&goal=…
                                       the package (core/aipack_zip.py writes it, LISEZ-MOI_IA.md first)
  POST /api/aipack/<KEY>/import        the package handed back (.zip, or a JSON block pasted): preview, then apply
                                       (core/aipack_import.py) -- editors of the Space

What comes back only ADDS by default: a new item is created, an item the AI changed is shown with its changes but unticked (the team
ticks what the AI may overwrite), an item missing from the answer stays -- the package held a part of the Space. Every write goes
through the route of its own screen (Testing, Goldmine, Agile, Diamond, Dynamite), after a backup of the Space; the « Changements »
of the Space show these lines as written by the AI.
"""
from . import permissions
from .errors import ApiError

KEY = r"/api/aipack/(?P<key>[A-Za-z][A-Za-z0-9_]{0,15})"
GROUPS = [  # (group label, section keys)
    ("Dynamite", ["pages"]),
    ("Testing", ["tests"]),
    ("Goldmine", ["requirements"]),
    ("Agile", ["tickets"]),
]
SHEETS = "sheets"  # the concept sheets travel with their sketches and PDF (modules/diamond/concept_cards.py writes them)


def space(ctx, minimum):
    key = str(ctx.params.get("key") or "").strip().upper()
    for p in permissions.visible_projects(ctx.conn, ctx.user):
        if p["key"] == key:
            permissions.require_project_role(ctx.conn, ctx.user, p["id"], minimum)
            return p
    raise ApiError(404, "Space « {} » introuvable ou non accessible. Correctif : choisissez un Space de la liste.".format(key or "—"))


def sections():
    """Every section of a Space's package, in the order of their links: the tests before the requirements and the DFMEA that cite
    them, Diamond in its own order, the pages last (they cite everything)."""
    from modules.diamond import rt
    from . import aipack_pages, aipack_sections
    out = list(rt.registry().values()) + aipack_sections.SECTIONS + aipack_pages.SECTIONS
    return {s.key: s for s in sorted(out, key=lambda s: s.order)}


def trip(ctx, pid):
    from modules.diamond.rt import RoundTrip
    return RoundTrip(ctx, pid, sections())


def available(rt):
    """{section key: count} of the sections this Space can carry (a module turned off is left out)."""
    import sqlite3
    out = {}
    for key, sec in rt.sections.items():
        if not sec.listed:
            continue
        try:
            out[key] = len(rt.records(key))
        except (ApiError, sqlite3.Error, KeyError):
            continue
    return out


def groups(rt, counts):
    """The choices of the export screen, grouped by tab."""
    out = []
    for label, keys in GROUPS:
        items = [{"key": k, "label": rt.sections[k].label, "count": counts[k]} for k in keys if k in counts]
        if items:
            out.append({"label": label, "sections": items})
    diamond = [{"key": k, "label": s.label, "count": counts[k], "files": k == SHEETS} for k, s in rt.sections.items()
               if k in counts and s.pages and all(k not in keys for _l, keys in GROUPS)]
    if diamond:
        out.append({"label": "Diamond", "sections": diamond})
    return out


def api_sections(ctx):
    project = space(ctx, "reader")
    rt = trip(ctx, project["id"])
    counts = available(rt)
    tree = [{"code": "PG-{}".format(r["id"]), "id": r["id"], "title": r["title"], "parent": r["parent_id"]}
            for r in rt.records("pages")] if "pages" in counts else []
    role = permissions.project_role(ctx.conn, ctx.user, project["id"])
    return {"space": project["key"], "name": project["name"], "groups": groups(rt, counts), "pages": tree,
            "can_import": _can(ctx, project["id"], "editor"), "role": role}


def _can(ctx, pid, minimum):
    try:
        permissions.require_project_role(ctx.conn, ctx.user, pid, minimum)
        return True
    except ApiError:
        return False


def api_export(ctx):
    from . import aipack_zip
    project = space(ctx, "reader")
    return aipack_zip.export(ctx, project, trip(ctx, project["id"]))


def api_import(ctx):
    from . import aipack_import
    project = space(ctx, "editor")
    return aipack_import.run(ctx, project)


def _with_limit(handler):
    from . import uploads
    return uploads.large_body("max_evidence_mb")(handler)


ROUTES = [
    ("GET", KEY, api_sections, "user"),
    ("GET", KEY + r"/export\.zip", api_export, "user"),
    ("POST", KEY + r"/import", _with_limit(api_import), "user"),
]

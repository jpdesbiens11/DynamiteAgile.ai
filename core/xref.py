"""[[CODE]] links from artefact to artefact (0.60.144, D-O-157).

Every artefact of a Space has a code that stays: a page PG-7, a test TST-ELE-12, a requirement or a ticket EQP-14, a function F12,
a brick CB-4, a concept sheet CB-4.2, a risk R-3, a DFMEA row D-118, a characteristic C-14… Any free text may cite one between
double brackets, [[TST-ELE-12]] or [[F12|la fonction « Rouler »]]: the screens turn it into a link (static/js/tools/xref.js), the
pages of Dynamite store it as a link to #/xref/<KEY>/<CODE>. This file finds what a code names:
  GET /api/xref?space=KEY            {codes: {CODE: [kind, label, href, focus]}} -- the index of the Space (the reader's rights)
  GET /api/xref?space=KEY&code=F12   the one artefact (404 when the code names nothing)
href is the address of the screen; focus, when set, is the text the pointer frames once the screen is drawn (DA.pointTo).
"""
from . import permissions
from .errors import ApiError

KINDS = {"pages": "Page", "tests": "Test", "requirements": "Requirement", "tickets": "Ticket"}


def _space(ctx, key):
    key = str(key or "").strip().upper()
    for p in permissions.visible_projects(ctx.conn, ctx.user):
        if p["key"] == key:
            return p
    raise ApiError(404, "Space « {} » introuvable ou non accessible. Correctif : choisissez un Space de la liste.".format(key or "—"))


def _safe(fn):
    try:
        return fn()
    except Exception:  # a module turned off or absent: its codes are simply not in the index
        return []


def index(ctx, pid, key):
    """{CODE: [kind, label, href, focus]} of everything the reader may see in the Space."""
    conn, out = ctx.conn, {}
    for r in _safe(lambda: conn.execute("SELECT id, title FROM dynamite_pages WHERE project_id = ?", (pid,)).fetchall()):
        out["PG-{}".format(r["id"])] = ["Page", r["title"], "#/dynamite/{}/page/{}".format(key, r["id"]), ""]
    for r in _safe(lambda: conn.execute("SELECT test_id, title FROM testing_tests WHERE project_id = ?", (pid,)).fetchall()):
        out[r["test_id"]] = ["Test", r["title"], "#/testing/{}/test/{}".format(key, r["test_id"]), ""]
    for r in _safe(lambda: conn.execute("SELECT i.number, i.title, t.is_requirement FROM agile_issues i JOIN agile_issue_types t "
                                        "ON t.id = i.type_id WHERE i.project_id = ?", (pid,)).fetchall()):
        tab = "goldmine" if r["is_requirement"] else "agile"
        out["{}-{}".format(key, r["number"])] = ["Requirement" if r["is_requirement"] else "Ticket", r["title"],
                                                  "#/{}/{}/issue/{}".format(tab, key, r["number"]), ""]
    out.update(_diamond(ctx, pid, key, out))
    return out


def _diamond(ctx, pid, key, taken):
    from modules.diamond import rt
    trip = rt.RoundTrip(ctx, pid)
    out = {}
    for sec in trip.sections.values():
        if not sec.listed or not sec.pages:
            continue
        for rec in _safe(lambda: trip.records(sec.key)):
            code = sec.code(rec)
            if not code or code in taken or code in out:
                continue
            page = sec.pages[0]
            href = "#/diamond/{}/{}".format(key, page) + ("/" + code if page == "chars" else "")
            out[code] = [sec.label, rt._label(sec, None, rec), href, "" if page == "chars" else code]
    return out


def api_index(ctx):
    project = _space(ctx, ctx.query.get("space"))
    codes = index(ctx, project["id"], project["key"])
    code = str(ctx.query.get("code") or "").strip()
    if code:
        hit = codes.get(code) or next((v for c, v in codes.items() if c.upper() == code.upper()), None)
        if not hit:
            raise ApiError(404, "« {} » ne nomme aucun artéfact du Space {}. Correctif : vérifiez le code (une page PG-…, un test "
                                "TST-…, un ticket {}-…, une fonction F…).".format(code[:40], project["key"], project["key"]))
        return {"space": project["key"], "code": code, "kind": hit[0], "label": hit[1], "href": hit[2], "focus": hit[3]}
    return {"space": project["key"], "codes": codes}


ROUTES = [
    ("GET", r"/api/xref", api_index, "user"),
]

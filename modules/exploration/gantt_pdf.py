"""Exploration (0.60.143, D-O-156): « PDF » of the plan, to share with a customer -- Tabloid landscape, the look of the
screen: the « Synthèse » (optional: it shows the hourly rates and the internal costs), then the Gantt with its columns,
its phases, its bars, the critical path and the legend, the column titles repeated on every page. The header and the
footer are those of the platform's documents (modules/diamond/pdf_doc.assemble).

GET (a guest may export, as with Excel); the query mirrors the screen: country, owner, skill, view (the filters), mine,
folded (JSON list of the folded phases), compact (meeting view), money (columns h · $), synth, lang (fr | en).
Vector only (flags drawn from their SVG), standard library only.
"""
import datetime as dt
import json

from core.errors import ApiError
from core.files import RawFile
from modules.diamond import pdf_doc

from . import countries, critical, fields, gantt_pdf_draw as GD, pdf_shapes as S, pdf_synthesis as SY, plan

NEAR_DAYS = 5
VIEWS = {"fr": {"critical": "Chemin critique", "near": "Quasi critique (marge <= 5 j)", "blocking": "Bloquantes",
                "blocked": "Bloquées", "late": "En retard", "buy": "Achats (délai fournisseur)"},
         "en": {"critical": "Critical path", "near": "Near critical (slack <= 5 d)", "blocking": "Blocking",
                "blocked": "Blocked", "late": "Late", "buy": "Purchases (supplier lead time)"}}
WORDS = {
    "fr": {"title": "Plan du projet — {}", "subject": "Exploration · Synthèse et Gantt", "subject_gantt": "Exploration · Gantt",
           "doctype": "Plan (Gantt)", "none": "Aucune task à exporter avec ces filtres.", "filters": "Filtres : ",
           "country": "Pays", "person": "Personne", "skill": "Skill", "view": "Afficher", "mine": "Mes tasks",
           "folded": "{} phase(s) repliée(s)", "no_country": "Sans pays", "nobody": "Non attribuée", "no_skill": "Sans skill",
           "tasks": "{} task(s)", "shown": "{} / {} task(s)", "done": "{} terminée(s)", "doing": "{} en cours", "late": "{} en retard",
           "finish": "Fin prévue : {}", "total": "Total : ", "no_phase": "Sans phase", "hr": "RH", "non_hr": "non-RH",
           "cost": "Coût RH", "nonhr_col": "Non-RH"},
    "en": {"title": "Project plan — {}", "subject": "Exploration · Summary and Gantt", "subject_gantt": "Exploration · Gantt",
           "doctype": "Plan (Gantt)", "none": "No task to export with these filters.", "filters": "Filters: ",
           "country": "Country", "person": "Person", "skill": "Skill", "view": "Show", "mine": "My tasks",
           "folded": "{} folded phase(s)", "no_country": "No country", "nobody": "Unassigned", "no_skill": "No skill",
           "tasks": "{} task(s)", "shown": "{} / {} task(s)", "done": "{} done", "doing": "{} in progress", "late": "{} late",
           "finish": "Planned finish: {}", "total": "Total: ", "no_phase": "No phase", "hr": "HR", "non_hr": "non-HR",
           "cost": "HR Cost", "nonhr_col": "Non-HR"},
}


def _list(value):
    return [s.strip() for s in str(value or "").split(",") if s.strip()]


def person_key(t):
    return "a{}".format(t["assignee_id"]) if t.get("assignee_id") else "u{}".format(t["owner_id"]) if t.get("owner_id") else ""


def matches(t, f):
    """The filters of the screen (static/js/exploration/plan_tools.js `matches`)."""
    if f["country"] and (bool(t.get("country")) if f["country"] == "-" else f["country"] not in countries.codes(t.get("country"))):
        return False
    if f["owner"] and (bool(person_key(t)) if f["owner"] == "-" else person_key(t) != f["owner"]):
        return False
    if f["skill"] and (bool(t.get("skill")) if f["skill"] == "-" else f["skill"] not in _list(t.get("skill"))):
        return False
    view = f["view"]
    if view == "critical":
        return bool(t.get("critical"))
    if view == "near":
        return t["status"] != "done" and t["slack_days"] <= NEAR_DAYS
    if view == "blocked":
        return t["status"] == "blocked"
    if view == "buy":
        return t.get("kind") == "buy"
    if view == "late":
        return bool(t.get("late"))
    if view == "blocking":
        return t["status"] != "done" and bool(t.get("critical") or t["status"] == "blocked" or t.get("late"))
    return True


def options(query):
    q = query or {}
    get = lambda k: str(q.get(k) or "").strip()[:80]  # noqa: E731
    try:
        folded = json.loads(q.get("folded") or "[]")
    except ValueError:
        folded = []
    folded = {str(p)[:200] for p in folded[:500]} if isinstance(folded, list) else set()
    view = get("view")
    return {"filters": {"country": get("country"), "owner": get("owner"), "skill": get("skill"),
                        "view": view if view in VIEWS["fr"] else "all"},
            "mine": get("mine") in ("1", "true"), "folded": folded, "compact": get("compact") in ("1", "true"),
            "money": get("money") not in ("0", "false"), "synth": get("synth") not in ("0", "false"),
            "lang": "en" if get("lang") == "en" else "fr"}


def columns(compact, money, lang):
    W = WORDS[lang]
    cols = [("flag", "", 26, "l"), ("code", "ID", 36, "l"), ("title", "Task", 300 if compact else 172, "l")]
    if compact:
        return cols
    cols += [("owner", "Owner", 72, "l"), ("skill", "Skill", 50, "l"), ("duration", "Duration", 40, "r")]
    if money:
        cols += [("effort", "Effort", 40, "r"), ("cost", W["cost"], 54, "r"), ("nonhr", W["nonhr_col"], 52, "r")]
    return cols + [("start", "Start", 38, "l"), ("finish", "Finish", 38, "l"), ("status", "Status", 54, "l"), ("progress", "%", 26, "r")]


def plan_range(tasks, start, today, sm):
    """The window of the screen (gantt.js `range`): from the Monday of the plan start to two weeks after the last end,
    the schedule contingency included."""
    first = start - dt.timedelta(days=start.weekday())
    last = first + dt.timedelta(weeks=12)
    for t in tasks:
        last = max(last, GD.d(t["end"]))
    if today > last and (today - last).days < 90:
        last = today
    finish = GD.d(sm["finish"]) if sm.get("finish") else None
    buffer = GD.d(sm["finish_with_contingency"]) if sm.get("finish_with_contingency") else None
    if buffer and buffer > last:
        last = buffer
    last += dt.timedelta(days=14)
    return {"first": first, "last": last, "today": today, "finish": finish, "buffer": buffer, "total": (last - first).days}


def totals(items, settings, country, lang):
    """« 336 h · RH 43 360 $ · non-RH 22 000 $ » (plan_grid.js `total`): with a country filter, that country's share."""
    one = country if country and country != "-" else None
    rate = critical.rate_of(one, settings) if one else 0
    hours = cost = other = 0.0
    for t in items:
        if not one:
            hours, cost, other = hours + (t.get("effort") or 0), cost + (t.get("cost") or 0), other + (t.get("non_hr") or 0)
            continue
        n = max(1, len(countries.codes(t.get("country"))))
        hours += (t.get("effort") or 0) / n
        cost += (t.get("effort") or 0) / n * rate
        other += (t.get("non_hr") or 0) / n
    W, cur = WORDS[lang], settings.get("currency") or "CAD"
    return SY.num(hours, 0, lang) + " h" + (" · {} {}".format(W["hr"], SY.money(cost, cur, lang)) if cost else "") + \
        (" · {} {}".format(W["non_hr"], SY.money(other, cur, lang)) if other else "")


def values(t, settings, lang):
    """The text of each cell of a task: (text, font, colour)."""
    cur = settings.get("currency") or "CAD"
    milestone = float(t.get("duration_weeks") or 0) == 0
    return {
        "countries": countries.codes(t.get("country")), "milestone": milestone,
        "code": (t["code"], "B" if t.get("critical") else "R", S.DANGER if t.get("critical") else S.MUTED),
        "title": (t["title"], "R", S.INK),
        "owner": (t.get("owner_name") or "—", "R", S.INK if t.get("owner_name") else S.MUTED),
        "skill": (", ".join(_list(t.get("skill"))) or "—", "R", S.INK if t.get("skill") else S.MUTED),
        "duration": ("{} {}".format(SY.num(t.get("duration_weeks"), 1, lang), GD.WEEK[lang]), "R", S.INK),
        "effort": (SY.num(t.get("effort"), 0, lang) + " h", "R", S.MUTED if t.get("effort_auto") else S.INK),
        "cost": (SY.money(t["cost"], cur, lang) if t.get("cost") else "—", "R", S.INK if t.get("cost") else S.MUTED),
        "nonhr": (SY.money(t["non_hr"], cur, lang) if t.get("non_hr") else "—", "R", S.INK if t.get("non_hr") else S.MUTED),
        "start": (SY.date(t["start"], lang, False), "R", S.INK),
        "finish": (SY.date(t["end"], lang, False), "B" if t.get("late") else "R", S.DANGER if t.get("late") else S.INK),
        "status": (t.get("status_label") or t["status"], "R", GD.STATUS_COLOR.get(t["status"], S.INK)),
        "progress": ("{} %".format(t.get("progress") or 0), "R", S.INK),
    }


def rows_of(all_tasks, tasks, o, settings):
    """[("phase", info) | ("task", task)] in display order; folded phases keep only their line. Also {code: row index}."""
    out, where, phase = [], {}, object()
    lang = o["lang"]
    for i, t in enumerate(tasks):
        if i == 0 or t["phase"] != phase:
            phase = t["phase"]
            members = [x for x in all_tasks if x["phase"] == phase]
            shown = [x for x in tasks if x["phase"] == phase]
            folded = phase in o["folded"]
            out.append(("phase", {"name": phase or WORDS[lang]["no_phase"], "folded": folded, "members": members,
                                  "count": str(len(members)) if len(shown) == len(members) else "{} / {}".format(len(shown), len(members)),
                                  "flags": list(dict.fromkeys(c for x in members for c in countries.codes(x.get("country")))),
                                  "critical": any(x.get("critical") for x in members),
                                  "total": totals(shown, settings, o["filters"]["country"], lang) if o["money"] and not o["compact"] else ""}))
        if phase in o["folded"]:
            where[t["code"]] = len(out) - 1
            continue
        where[t["code"]] = len(out)
        out.append(("task", t))
    return out, where


def describe(conn, project_id, o, all_tasks, tasks, settings):
    """The line above the Gantt: counters, the active filters, the total of what is shown."""
    W, f, lang = WORDS[o["lang"]], o["filters"], o["lang"]
    parts = []
    if f["country"]:
        name = W["no_country"] if f["country"] == "-" else SY.country_label({"code": f["country"], "label": f["country"]}, lang)
        parts.append("{} : {}".format(W["country"], name) if lang == "fr" else "{}: {}".format(W["country"], name))
    if f["owner"]:
        name = W["nobody"] if f["owner"] == "-" else f["owner"]
        for a in fields.assignees(conn, project_id):
            if "a{}".format(a["id"]) == f["owner"]:
                name = a["name"]
        for m in plan.members(conn, project_id):
            if "u{}".format(m["id"]) == f["owner"]:
                name = m["display_name"]
        parts.append(("{} : {}" if lang == "fr" else "{}: {}").format(W["person"], name))
    if f["skill"]:
        parts.append(("{} : {}" if lang == "fr" else "{}: {}").format(W["skill"], W["no_skill"] if f["skill"] == "-" else f["skill"]))
    if f["view"] != "all":
        parts.append(("{} : {}" if lang == "fr" else "{}: {}").format(W["view"], VIEWS[lang][f["view"]]))
    if o["mine"]:
        parts.append(W["mine"])
    folded = len({t["phase"] for t in tasks} & o["folded"])
    if folded:
        parts.append(W["folded"].format(folded))
    return (W["filters"] + " · ".join(parts)) if parts else ""


def api_export_pdf(ctx):
    project_id, _role = plan.access(ctx)
    project = ctx.conn.execute("SELECT key, name FROM projects WHERE id = ?", (project_id,)).fetchone()
    o = options(ctx.query)
    start, all_tasks = plan.load(ctx.conn, project_id)
    settings = critical.read_settings(ctx.conn, project_id)
    sm = critical.summary(all_tasks, start, settings)
    tasks = [t for t in all_tasks if matches(t, o["filters"])]
    if o["mine"]:
        tasks = [t for t in tasks if t.get("owner_id") == ctx.user["id"]]
    if not tasks:
        raise ApiError(400, WORDS[o["lang"]]["none"])
    data = render(ctx, project, project_id, o, start, all_tasks, tasks, settings, sm)
    name = "{}_plan_{}.pdf".format(project["key"], dt.date.today().isoformat())
    return RawFile(data, name, "application/pdf")


def render(ctx, project, project_id, o, start, all_tasks, tasks, settings, sm):
    lang = o["lang"]
    W = WORDS[lang]
    wr = pdf_doc.Writer(pdf_doc.TABLOID)
    if o["synth"]:
        SY.draw(wr, sm, settings, lang)
    rows, where = rows_of(all_tasks, tasks, o, settings)
    L = GD.Layout(wr, columns(o["compact"], o["money"], lang), plan_range(all_tasks, start, dt.date.today(), sm))
    # a Gantt that a fresh page holds with slightly tighter rows stays on one page; it goes on a page of its own when it
    # fits there but not under the synthesis, or when fewer than 10 rows would be left under it
    avail = lambda top: top - 20 - GD.HEAD_H - GD.LEGEND_H - wr.bottom  # noqa: E731
    if GD.ROW_MIN * len(rows) <= avail(wr.top) < GD.ROW * len(rows):
        L.row = avail(wr.top) / len(rows)
    if wr.y < wr.top - 1 and (avail(wr.y) < 10 * L.row or avail(wr.y) < L.row * len(rows) <= avail(wr.top) + 0.01):
        wr.new_page()
    _info(wr, ctx, project_id, o, all_tasks, tasks, settings, sm)
    pages = _paginate(wr, rows, L.row)
    pos = [(p, top - GD.HEAD_H - (i + 0.5) * L.row) for p, (top, chunk) in enumerate(pages) for i in range(len(chunk))]
    # a critical task of a folded phase sits on the line of its phase
    placed = {t["code"]: pos[where[t["code"]]] + (t,) for t in tasks if t.get("critical") and t["code"] in where}
    last_page = len(pages) - 1
    for p, (top, chunk) in enumerate(pages):
        if p:
            wr.new_page()
        _page(wr, L, top, chunk, placed, p, last_page, sm, settings, lang)
    wr.pages.append(wr.ops)
    meta = {"title": W["title"].format(project["name"]), "subject": W["subject"] if o["synth"] else W["subject_gantt"],
            "doctype": W["doctype"], "docno": "{}-EXP-PLAN".format(project["key"]), "rev": "A",
            "date": dt.date.today().strftime("%d.%m.%Y")}
    if lang == "en":
        meta["footer"] = "Document generated by Dynamite | Agile. The electronic version prevails; a printed copy is for reference."
    return pdf_doc.assemble(wr.pages, pdf_doc.TABLOID, meta)


def _info(wr, ctx, project_id, o, all_tasks, tasks, settings, sm):
    W, lang = WORDS[o["lang"]], o["lang"]
    count = lambda fn: sum(1 for t in all_tasks if fn(t))  # noqa: E731
    shown = len(tasks) != len(all_tasks)
    x = wr.left
    for text, color in ((W["shown"].format(len(tasks), len(all_tasks)) if shown else W["tasks"].format(len(all_tasks)), S.INK),
                        (W["done"].format(count(lambda t: t["status"] == "done")), S.OK),
                        (W["doing"].format(count(lambda t: t["status"] == "doing")), S.EXPLO),
                        (W["late"].format(count(lambda t: t.get("late"))), S.DANGER),
                        (W["finish"].format(SY.date(max(t["end"] for t in all_tasks), lang)), S.INK)):
        x += SY.chip(wr, x, wr.y, text, color) + 5
    if o["money"]:
        x += SY.chip(wr, x + 6, wr.y, W["total"] + totals(tasks, settings, o["filters"]["country"], lang), S.INK) + 11
    line = describe(ctx.conn, project_id, o, all_tasks, tasks, settings)
    if line:
        wr.text(x + 6, wr.y - 8.6, SY.fit(line, "I", 7.5, wr.right - x - 6), "I", 7.5, S.MUTED)
    wr.y -= 20


def _paginate(wr, rows, row):
    """[(top of the grid, rows of the page)]: as many rows as fit above the legend; a phase line never ends a page."""
    pages, i, top = [], 0, wr.y
    while i < len(rows):
        room = int((top - GD.HEAD_H - (wr.bottom + GD.LEGEND_H)) / row + 1e-6)
        room = max(room, 1)
        n = min(room, len(rows) - i)
        if i + n < len(rows) and n > 1 and rows[i + n - 1][0] == "phase":
            n -= 1
        pages.append((top, rows[i:i + n]))
        i += n
        top = wr.top
    return pages


def _page(wr, L, top, chunk, placed, page, last_page, sm, settings, lang):
    grid_top = top - GD.HEAD_H
    grid_bottom = grid_top - len(chunk) * L.row
    for i, (kind, item) in enumerate(chunk):  # backgrounds first: phase lines, then the timeline marks over them
        y = grid_top - (i + 1) * L.row
        if kind == "phase":
            wr.ops.append(S.rect(L.left, y, L.tl_x + L.tl_w - L.left, L.row, fill=S.SURFACE2))
    GD.background(wr, L, grid_top, grid_bottom)
    for i, (kind, item) in enumerate(chunk):
        y = grid_top - (i + 1) * L.row
        cy = y + L.row / 2
        wr.ops.append(S.line(L.left, y, L.tl_x + L.tl_w, y, S.LINE, 0.4))
        if kind == "phase":
            GD.phase_cells(wr, L, cy, item, lang)
            GD.phase_bar(wr, L, cy, item["members"])
            continue
        if item.get("critical"):
            wr.ops.append(S.rect(L.left, y + 0.2, 2.2, L.row - 0.4, fill=S.DANGER))
        GD.task_cells(wr, L, item, cy, values(item, settings, lang))
        GD.bar(wr, L, item, cy, lang)
    GD.header(wr, L, top, lang)
    wr.ops.append(S.line(L.tl_x, grid_top, L.tl_x, grid_bottom, S.LINE, 0.6))
    GD.critical_path(wr, L, placed, page, grid_top, grid_bottom, sm.get("finish"), last_page)
    GD.legend(wr, grid_bottom - GD.LEGEND_H + 2, lang)


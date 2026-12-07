"""Exploration (0.60.143, D-O-156): drawing of the Gantt in the plan PDF -- the header (column titles, months, week
numbers), the rows (phases with their summary bar, tasks with their cells and their bar), the critical path as the red
staircase of the screen (static/js/exploration/plan_grid.js, gantt.js) and the legend. Points, y up.
"""
import datetime as dt

from modules.dynamite.export_pdf import clean, width

from . import pdf_shapes as S, pdf_synthesis as SY

ROW, ROW_MIN, HEAD_H, LEGEND_H = 14.0, 11.5, 26.0, 16.0
BAR_H = 8.0
STATUS_COLOR = {"done": S.OK, "doing": S.EXPLO, "blocked": S.WARN, "todo": S.MUTED}
LEGEND = {
    "fr": ["Planifiée", "Terminée", "En retard", "Bloquée", "Milestone", "Aujourd'hui", "Chemin critique", "Fin prévue",
           "Contingence calendrier", "Délai fournisseur"],
    "en": ["Planned", "Done", "Late", "Blocked", "Milestone", "Today", "Critical path", "Planned finish", "Schedule contingency",
           "Supplier lead time"],
}
WEEK = {"fr": "sem.", "en": "wk"}
LEAD = {"fr": "délai {} sem.", "en": "lead time {} wk"}


def d(iso):
    return dt.date.fromisoformat(iso[:10])


class Layout:
    """Where everything goes: the columns on the left, the timeline on the right (the whole plan fits its width)."""

    def __init__(self, wr, cols, rng):
        self.cols = cols  # [(key, label, width, align)]
        self.left = wr.left
        self.left_w = sum(c[2] for c in cols) + 6
        self.tl_x = wr.left + self.left_w
        self.tl_w = wr.right - self.tl_x
        self.r = rng
        self.k = self.tl_w / max(1, rng["total"])
        self.row = ROW  # tighter when that keeps the Gantt on one page (gantt_pdf.render)

    def x(self, date):
        return self.tl_x + (date - self.r["first"]).days * self.k


def state_of(t):
    if t["status"] == "done":
        return "done"
    if t.get("late"):
        return "late"
    if t["status"] == "blocked":
        return "blocked"
    return "planned"


def colors(state):
    """(bar, progress) colours of a state, as the screen at its opacities."""
    base = {"done": S.OK, "late": S.DANGER, "blocked": S.WARN, "planned": S.EXPLO}[state]
    return S.mix(base, {"done": 0.85, "planned": 0.8}.get(state, 0.45)), base


def _months(r):
    m = dt.date(r["first"].year, r["first"].month, 1)
    while m < r["last"]:
        nxt = dt.date(m.year + (m.month == 12), m.month % 12 + 1, 1)
        yield m, nxt
        m = nxt


def background(wr, L, top, bottom):
    """Month lines, the contingency band, today and the finish line over the rows of one page."""
    r = L.r
    if r["finish"] and r["buffer"] and r["buffer"] > r["finish"]:
        f, b = L.x(r["finish"]), L.x(r["buffer"])
        wr.ops.append(S.rect(f, bottom, b - f, top - bottom, fill=S.mix(S.WARN, 0.13)))
        wr.ops.append(S.line(b, top, b, bottom, S.WARN, 1, (3, 2.2)))
    for m, _nxt in _months(r):
        xx = L.x(m)
        if xx > L.tl_x:
            wr.ops.append(S.line(xx, top, xx, bottom, S.LINE, 0.5))
    if r["first"] <= r["today"] <= r["last"]:
        t = L.x(r["today"])
        wr.ops.append(S.line(t, top, t, bottom, S.DANGER, 0.9, (2.2, 1.5)))
    if r["finish"]:
        f = L.x(r["finish"])
        wr.ops.append(S.line(f, top, f, bottom, S.mix(S.INK, 0.75), 1))


def header(wr, L, top, lang):
    """Column titles, then the months (top band) and the week numbers (bottom band) over the timeline."""
    wr.ops.append(S.rect(L.left, top - HEAD_H, L.tl_x + L.tl_w - L.left, HEAD_H, fill=S.WHITE))
    x = L.left
    for key, label, w, align in L.cols:
        if label:
            tx = x + w - 3 - width(clean(label), "B", 7) if align == "r" else x + (9 if key == "start" else 3)
            wr.text(tx, top - HEAD_H + 7, label, "B", 7, S.INK)
        x += w
    r, mid = L.r, top - HEAD_H / 2
    wr.ops.append(S.line(L.tl_x, top, L.tl_x, top - HEAD_H, S.LINE, 0.6))
    for m, nxt in _months(r):
        x0, x1 = max(L.tl_x, L.x(m)), min(L.tl_x + L.tl_w, L.x(nxt))
        wr.ops.append(S.line(x0, top, x0, top - HEAD_H, S.LINE, 0.6))
        if x1 - x0 > 18:
            label = SY.MONTHS[lang][m.month - 1]
            if (m.month == 1 or x0 == L.tl_x) and x1 - x0 > 40:
                label += " " + str(m.year)
            wr.text(x0 + 2.5, top - 9.5, label, "B", 7, S.INK)
    per_week = 7 * L.k
    if per_week >= 9:
        day = r["first"]
        while day < r["last"]:
            xx = L.x(day)
            wr.ops.append(S.line(xx, mid - 1, xx, top - HEAD_H, S.LINE, 0.35))
            wr.text(xx + 1.6, top - HEAD_H + 3.5, str(day.day), "R", 5.5 if per_week < 13 else 6, S.MUTED)
            day += dt.timedelta(days=7)
    if r["first"] <= r["today"] <= r["last"]:
        t = L.x(r["today"])
        wr.ops.append(S.line(t, mid + 2, t, top - HEAD_H, S.DANGER, 0.9, (2.2, 1.5)))
    if r["finish"]:
        f = L.x(r["finish"])
        if r["buffer"] and r["buffer"] > r["finish"]:
            b = L.x(r["buffer"])
            wr.ops.append(S.rect(f, top - HEAD_H, b - f, HEAD_H, fill=S.mix(S.WARN, 0.13)))
            wr.ops.append(S.line(b, top, b, top - HEAD_H, S.WARN, 1, (3, 2.2)))
        wr.ops.append(S.line(f, top, f, top - HEAD_H, S.mix(S.INK, 0.75), 1))
    wr.ops.append(S.line(L.left, top - HEAD_H, L.tl_x + L.tl_w, top - HEAD_H, S.mix(S.INK, 0.35), 0.8))


def flags(wr, codes, x, cy, room):
    if not codes:
        return
    w, h = (13.5, 9) if len(codes) == 1 else (10.5, 7)
    step = w + 1.5 if len(codes) == 1 else min(w + 1, (room - w) / (len(codes) - 1))
    for i, code in enumerate(codes):
        wr.ops.append(S.flag(code, x + i * step, cy - h / 2, w, h))


def cell(wr, x, w, cy, text, font="R", size=7, color=S.INK, align="l", pad=3):
    text = SY.fit(text, font, size, w - 3 - pad)
    tx = x + w - 3 - width(text, font, size) if align == "r" else x + pad
    wr.text(tx, cy - 2.5, text, font, size, color)


def task_cells(wr, L, t, cy, values):
    x = L.left
    for key, _label, w, align in L.cols:
        if key == "flag":
            flags(wr, values["countries"], x + 5, cy, w - 7)
        elif key == "duration" and values.get("milestone"):
            wr.ops.append(S.diamond(x + w - 8, cy, 3, fill=S.INK))
        else:
            text, font, color = values.get(key, ("", "R", S.INK))
            cell(wr, x, w, cy, text, font, 7, color, align, 9 if key == "start" else 3)
        x += w


def phase_cells(wr, L, cy, p, lang):
    """▾ / ▸, the phase name, its count, its flags, « critique », and its totals on the right (money columns)."""
    x = L.left + 4
    if p["folded"]:
        wr.ops.append(S.polygon([(x, cy + 3), (x + 4.5, cy), (x, cy - 3)], fill=S.INK))
    else:
        wr.ops.append(S.polygon([(x - 0.5, cy + 2.2), (x + 5, cy + 2.2), (x + 2.25, cy - 2.4)], fill=S.INK))
    x += 9
    room = L.left_w - 20 - (width(clean(p["total"]), "R", 6.5) + 8 if p["total"] else 0)
    name = SY.fit(p["name"], "B", 7.5, min(room * 0.6, room - 90))
    wr.text(x, cy - 2.6, name, "B", 7.5, S.INK)
    x += width(name, "B", 7.5)
    count = " · " + p["count"]
    wr.text(x, cy - 2.6, count, "R", 7, S.MUTED)
    x += width(clean(count), "R", 7) + 6
    for code in p["flags"][:6]:
        wr.ops.append(S.flag(code, x, cy - 3.5, 10.5, 7))
        x += 12.5
    if p["critical"]:
        label = "critical" if lang == "en" else "critique"
        w = width(label, "R", 6) + 8
        wr.ops.append(S.round_rect(x + 3, cy - 4.5, w, 9, 4.5, stroke=S.mix(S.DANGER, 0.5), lw=0.6))
        wr.text(x + 7, cy - 2.1, label, "R", 6, S.DANGER)
    if p["total"]:
        wr.text(L.tl_x - 6 - width(clean(p["total"]), "R", 6.5), cy - 2.4, p["total"], "R", 6.5, S.MUTED)


def phase_bar(wr, L, cy, members):
    if not members:
        return
    s, e = min(d(t["start"]) for t in members), max(d(t["end"]) for t in members)
    x0 = L.x(s)
    x1 = max(x0 + 2, L.x(e))
    wr.ops.append(S.polygon([(x0, cy + 3), (x1, cy + 3), (x1, cy - 3), (x1 - 3, cy), (x0 + 3, cy), (x0, cy - 3)],
                            fill=S.mix(S.INK, 0.7)))


def bar(wr, L, t, cy, lang):
    state = state_of(t)
    crit = bool(t.get("critical"))
    x0, x1 = L.x(d(t["start"])), L.x(d(t["end"]))
    if float(t.get("duration_weeks") or 0) == 0:
        fill = {"done": S.OK, "late": S.DANGER}.get(state, S.DYNAMITE)
        wr.ops.append(S.diamond(x0, cy, 4.2, fill=fill, stroke=S.DANGER if crit else S.WHITE, lw=0.9 if crit else 0.7))
        return
    if t.get("kind") == "buy":
        return buy_bar(wr, L, t, cy, x0, x1, state, crit, lang)
    bg, full = colors(state)
    bw = max(2.0, x1 - x0)
    wr.ops.append(S.round_rect(x0, cy - BAR_H / 2, bw, BAR_H, 2, fill=bg, stroke=S.DANGER if crit else None, lw=0.9))
    if t.get("progress") and t["status"] != "done":
        wr.ops.append(S.round_rect(x0, cy - BAR_H / 2, max(1.5, bw * t["progress"] / 100), BAR_H, 2, fill=full))
    if bw > 40 and t.get("owner_name"):
        first = t["owner_name"].split(" ")[0]
        wr.text(x0 + 3, cy - 2.1, SY.fit(first, "R", 5.8, bw - 5), "R", 5.8, S.WHITE)


def buy_bar(wr, L, t, cy, x0, x1, state, crit, lang):
    """Order (full), supplier lead time (outlined, dashed: no hours), receipt / inspection (full) ending on a small milestone."""
    s, e = d(t["start"]), d(t["end"])
    xb = min(x1, L.x(s + dt.timedelta(days=round(float(t.get("burst_weeks") or 0) * 7))))
    xr = max(xb, L.x(e - dt.timedelta(days=round(float(t.get("receipt_weeks") or 0) * 7))))
    bg, full = colors(state)
    edge = S.DANGER if crit or state == "late" else {"done": S.OK, "blocked": S.WARN}.get(state, S.EXPLO)
    wr.ops.append(S.round_rect(xb, cy - 2.2, max(0, xr - xb), 4.4, 1, fill=S.mix(S.EXPLO, 0.1), stroke=edge, lw=0.7, dash=(2.4, 1.8)))
    for a, b in ((x0, xb), (xr, x1)):
        wr.ops.append(S.round_rect(a, cy - BAR_H / 2, max(1.5, b - a), BAR_H, 1.5, fill=bg, stroke=S.DANGER if crit else None, lw=0.9))
    if t.get("progress") and t["status"] != "done":
        wr.ops.append(S.rect(x0, cy - 0.8, max(1.5, (x1 - x0) * t["progress"] / 100), 1.6, fill=full))
    wr.ops.append(S.diamond(x1, cy, 3, fill=S.OK if state == "done" else S.DYNAMITE, stroke=S.WHITE, lw=0.6))
    if xr - xb > 44:
        label = LEAD[lang].format(SY.num(t.get("lead_weeks"), 1, lang))
        wr.text((xb + xr) / 2 - width(clean(label), "R", 5.5) / 2, cy + 3.2, label, "R", 5.5, S.MUTED)


def critical_path(wr, L, placed, page, grid_top, grid_bottom, finish, last_page):
    """The red staircase on one page. placed: {code: (page, cy, task)} of the critical tasks (a task of a folded phase sits
    on its phase's line). A step that crosses a page break is drawn to the edge of the grid on each page."""
    segs, starts = [], []

    def vertical(xx, a, b):  # a, b: (page, y), a above b
        (pa, ya), (pb, yb) = sorted([a, b], key=lambda p: (p[0], -p[1]))
        if pa <= page <= pb:
            segs.append(((xx, ya if pa == page else grid_top), (xx, yb if pb == page else grid_bottom)))

    crit = {c: v for c, v in placed.items()}
    for code, (pg, cy, t) in crit.items():
        x0 = L.x(d(t["start"]))
        x1 = max(L.x(d(t["end"])), x0 + 1.5)
        drivers = [crit[p] for p in t["predecessors"] if p in crit and crit[p][2]["end"] == t["start"]]
        for dpg, dcy, dt_ in drivers:
            vertical(L.x(d(dt_["end"])), (dpg, dcy), (pg, cy))
        if pg == page:
            if not drivers:
                starts.append((x0, cy))
            segs.append(((x0, cy), (x1, cy)))
        if t["end"] == finish:
            vertical(x1, (pg, cy), (last_page, grid_bottom if last_page == page else -1))
    wr.ops.append(S.polyline(segs, S.mix(S.DANGER, 0.9), 1.3))
    for xx, yy in starts:
        wr.ops.append(S.circle(xx, yy, 2.2, fill=S.WHITE, stroke=S.DANGER, lw=1.1))
    if page == last_page and finish:
        wr.ops.append(S.circle(L.x(d(finish)), grid_bottom + 2.6, 2.6, fill=S.DANGER))


def legend(wr, y, lang):
    """The legend of the screen, along the bottom of a Gantt page."""
    x = wr.left
    labels = LEGEND[lang]
    cy = y + 4
    for i, label in enumerate(labels):
        if i in (0, 1, 2, 3):
            bg = colors(["planned", "done", "late", "blocked"][i])[0]
            wr.ops.append(S.round_rect(x, cy - 3, 14, 6, 2, fill=bg))
            w = 14
        elif i == 4:
            wr.ops.append(S.diamond(x + 4, cy, 3.6, fill=S.DYNAMITE))
            w = 8
        elif i == 5:
            wr.ops.append(S.line(x + 1, cy - 5, x + 1, cy + 5, S.DANGER, 0.9, (2.2, 1.5)))
            w = 2
        elif i == 6:
            wr.ops.append(S.line(x, cy, x + 14, cy, S.DANGER, 1.4))
            w = 14
        elif i == 7:
            wr.ops.append(S.line(x + 1, cy - 5, x + 1, cy + 5, S.mix(S.INK, 0.75), 1))
            w = 2
        elif i == 8:
            wr.ops.append(S.rect(x, cy - 3, 12, 6, fill=S.mix(S.WARN, 0.25)))
            wr.ops.append(S.line(x + 12, cy - 4, x + 12, cy + 4, S.WARN, 1, (2, 1.5)))
            w = 13
        else:
            wr.ops.append(S.round_rect(x, cy - 2.5, 14, 5, 1, fill=S.mix(S.EXPLO, 0.1), stroke=S.EXPLO, lw=0.7, dash=(2.4, 1.8)))
            w = 14
        wr.text(x + w + 3, cy - 2.4, label, "R", 7, S.MUTED)
        x += w + 3 + width(clean(label), "R", 7) + 14

"""Exploration (0.60.143, D-O-156): the « Synthèse » of the plan PDF -- the same groups of tiles as the screen
(static/js/exploration/plan_summary.js): human resources with the HR cost of each country, material and services by tag,
HR and non-HR per country (cards), the program with its reserve, the schedule. French or English; numbers and money
written as the screen writes them (fr-CA: « 168 720 $ », en: « $168,720 »).
"""
import datetime as dt

from modules.dynamite.export_pdf import clean, width

from . import nonhr, pdf_shapes as S

MONTHS = {"fr": ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."],
          "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]}
SYMBOL = {"fr": {"CAD": " $", "USD": " $ US", "EUR": " €", "GBP": " £"}, "en": {"CAD": "$", "USD": "US$", "EUR": "€", "GBP": "£"}}

TEXT = {
    "fr": {"title": "Synthèse — effort, coût RH et calendrier", "hr": "Ressources humaines", "effort": "Effort total",
           "pw": "{} semaines-personne", "hr_cost": "Coût RH", "no_rate": "Saisissez les taux horaires (par pays)",
           "others": "autres ", "non_hr": "Matériel et services (non-RH)", "no_tag": "Aucun coût non-RH", "lines": "{} ligne(s) · {} task(s)",
           "total_non_hr": "Total non-RH", "tags": "{} tag(s)", "by_country": "Par pays — RH et non-RH", "moved": "dont transféré d'autres pays",
           "share": "{} % du programme", "program": "Programme", "program_cost": "Coût du programme", "program_hint": "RH {} + non-RH {}",
           "reserve": "Réserve (contingence coût)", "reserve_hint": "{} % du programme", "cost_total": "Coût total avec contingence",
           "schedule": "Calendrier", "start": "Début", "finish": "Fin prévue", "weeks": "{} semaines", "buffer": "Contingence calendrier",
           "buffer_value": "+ {} sem.", "buffer_hint": "{} % de la durée", "finish_c": "Fin avec contingence",
           "weeks_total": "{} semaines au total", "critical": "{} task(s) critique(s)", "no_rate_chip": "taux horaire à définir",
           "tasks": "{} task(s)", "rate": "{} h x {} /h",
           "itb": "ITB — subvention et bilan par partenaire", "itb_source": "ITB (source)", "itb_rate": "1 US$ = {} {}",
           "itb_cad": "ITB converti", "itb_alloc": "réparti : {} %", "itb_balance": "Balance du programme",
           "itb_neg": "à payer ou subventionner hors ITB", "itb_pos": "couvert par l'ITB",
           "itb_partner": "ITB {} % : {} US$ = {} ; coût avec réserve {}", "itb_free": "ITB non réparti"},
    "en": {"title": "Summary — effort, HR cost and schedule", "hr": "Human resources", "effort": "Total effort",
           "pw": "{} person-weeks", "hr_cost": "HR Cost", "no_rate": "Enter the hourly rates (per country)",
           "others": "others ", "non_hr": "Material and services (non-HR)", "no_tag": "No non-HR cost", "lines": "{} line(s) · {} task(s)",
           "total_non_hr": "Total non-HR", "tags": "{} tag(s)", "by_country": "Per country — HR and non-HR", "moved": "of which moved from other countries",
           "share": "{} % of the program", "program": "Program", "program_cost": "Program cost", "program_hint": "HR {} + non-HR {}",
           "reserve": "Reserve (cost contingency)", "reserve_hint": "{} % of the program", "cost_total": "Total cost with contingency",
           "schedule": "Schedule", "start": "Start", "finish": "Planned finish", "weeks": "{} weeks", "buffer": "Schedule contingency",
           "buffer_value": "+ {} wk", "buffer_hint": "{} % of the duration", "finish_c": "Finish with contingency",
           "weeks_total": "{} weeks in all", "critical": "{} critical task(s)", "no_rate_chip": "hourly rate to set",
           "tasks": "{} task(s)", "rate": "{} h x {} /h",
           "itb": "ITB — subsidy and balance per partner", "itb_source": "ITB (source)", "itb_rate": "1 US$ = {} {}",
           "itb_cad": "ITB converted", "itb_alloc": "allocated: {} %", "itb_balance": "Program balance",
           "itb_neg": "to pay or subsidise outside the ITB", "itb_pos": "covered by the ITB",
           "itb_partner": "ITB {} %: US${} = {}; cost with reserve {}", "itb_free": "ITB not allocated"},
}
COUNTRY_EN = {"Sans pays": "No country"}
TW, GAP, GROUP_GAP = 150.0, 8.0, 18.0
CARD_W = 268.0


def num(value, digits=1, lang="fr"):
    """1312.0 -> « 1 312 » (fr) / « 1,312 » (en); 32.8 -> « 32,8 » / « 32.8 »; trailing zeros dropped (toLocaleString)."""
    text = "{:,.{}f}".format(float(value or 0), digits)
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    if text in ("-0", ""):
        text = "0"
    return text.replace(",", " ").replace(".", ",") if lang == "fr" else text


def money(value, currency="CAD", lang="fr"):
    amount = num(round(float(value or 0)), 0, lang)
    sign = SYMBOL[lang].get(currency)
    if lang == "fr":
        return amount + (sign or " " + currency)
    if sign:
        return ("-" + sign + amount[1:]) if amount.startswith("-") else sign + amount
    return currency + " " + amount


def date(iso, lang="fr", year=True):
    """'2026-08-24' -> « 24 août 26 » (fr) / « 24 Aug 26 » (en); without the year: « 24 août »."""
    if not iso:
        return "—"
    d = dt.date.fromisoformat(iso[:10])
    return "{:02d} {}".format(d.day, MONTHS[lang][d.month - 1]) + (" {:02d}".format(d.year % 100) if year else "")


def fit(text, font, size, room):
    """The text shortened with « … » to fit the room (points)."""
    text = clean(text)
    if width(text, font, size) <= room:
        return text
    while text and width(text + "…", font, size) > room:
        text = text[:-1]
    return text.rstrip() + "…"


def wrap_lines(text, font, size, room, most=2):
    words, lines, cur = clean(text).split(), [], ""
    for w in words:
        nxt = (cur + " " + w).strip()
        if cur and width(nxt, font, size) > room:
            lines.append(cur)
            cur = w
        else:
            cur = nxt
    if cur:
        lines.append(cur)
    if len(lines) > most:
        lines = lines[:most - 1] + [fit(" ".join(lines[most - 1:]), font, size, room)]
    return lines


def rate_line(settings, cur, lang):
    own = ["{} {}".format(c, num(v, 2, lang)) for c, v in sorted((settings.get("country_rates") or {}).items())]
    return " · ".join(own + [(TEXT[lang]["others"] if own else "") + num(settings.get("hourly_rate"), 2, lang)]) + " " + cur + "/h"


def country_label(g, lang):
    from . import countries
    entry = countries.COUNTRIES.get(g["code"] or "")
    if entry:
        return entry[1] if lang == "en" else entry[0]
    return COUNTRY_EN.get(g["label"], g["label"]) if lang == "en" else g["label"]


def tag_label(code, label, lang):
    return nonhr.CATEGORIES[code][1] if lang == "en" and code in nonhr.CATEGORIES else label


# --------------------------------------------------------------------------
# Drawing
# --------------------------------------------------------------------------
def chip(wr, x, y, text, color=S.INK, size=7.5):
    """A rounded label (« 1 312 h ») with its top-left corner at (x, y); returns its width."""
    w = width(clean(text), "R", size) + 10
    wr.ops.append(S.round_rect(x, y - 12, w, 12, 6, fill=S.SURFACE2, stroke=S.LINE, lw=0.5))
    wr.text(x + 5, y - 8.6, text, "R", size, color)
    return w


def _tile_height(tile):
    _label, _value, hint, _cls, _code = tile
    return 34 + 8 * len(wrap_lines(hint or "", "R", 6.5, TW - 14)) if hint else 34


def _tile(wr, x, top, h, tile):
    label, value, hint, cls, code = tile
    border = {"main": S.EXPLO, "sub": S.DYNAMITE, "country": S.mix(S.EXPLO, 0.55), "neg": S.DANGER}.get(cls, S.LINE)
    wr.ops.append(S.round_rect(x, top - h, TW, h, 3, fill=S.SURFACE2, stroke=border, lw=0.7))
    accent = {"main": S.EXPLO, "country": S.EXPLO, "tag": S.mix(S.DYNAMITE, 0.7), "neg": S.DANGER}.get(cls)
    if accent:
        wr.ops.append(S.rect(x + 0.35, top - h + 0.35, 2.4, h - 0.7, fill=accent))
    lx = x + 7
    if code is not None:
        wr.ops.append(S.flag(code, lx, top - 13, 12, 8) if code else b"")
        wr.text(lx + (15 if code else 0), top - 11.5, fit(label, "B", 7, TW - 30), "B", 7, S.INK)
    else:
        wr.text(lx, top - 11.5, fit(label, "R", 7, TW - 14), "R", 7, S.MUTED)
    wr.text(lx, top - 26, fit(value, "B", 12, TW - 14), "B", 12, S.DANGER if cls == "neg" else S.INK)
    for i, ln in enumerate(wrap_lines(hint or "", "R", 6.5, TW - 14)):
        wr.text(lx, top - 36 - 8 * i, ln, "R", 6.5, S.MUTED)


def _group_width(group):
    n = min(len(group["tiles"]), 7) if group.get("tiles") is not None else min(len(group["cards"]), 4)
    unit = TW if group.get("tiles") is not None else CARD_W
    return n * unit + (n - 1) * (GAP if unit == TW else 10)


def _card_lines(g, sm, cur, lang):
    T = TEXT[lang]
    lines = [("hr", T["hr_cost"], money(g["cost"], cur, lang)), ("hint", T["rate"].format(num(g["hours"], 0, lang), num(g["rate"], 2, lang)), ""),
             ("nonhr", "Non-HR" if lang == "en" else "Non-RH", money(g["non_hr"], cur, lang) if g["non_hr"] else "—")]
    lines += [("tag", tag_label(t["code"], t["label"], lang), money(t["amount"], cur, lang)) for t in g.get("tags") or []]
    if g.get("moved"):
        lines.append(("moved", T["moved"], money(g["moved"], cur, lang)))
    if sm.get("program"):
        lines.append(("share", T["share"].format(num(100 * g["total"] / sm["program"], 1, lang)), ""))
    return lines


def _card_height(lines):
    return 26 + sum({"hint": 9, "share": 10, "nonhr": 15}.get(k, 11) for k, _a, _b in lines) + 6


def _card(wr, x, top, h, g, lines, cur, lang):
    wr.ops.append(S.round_rect(x, top - h, CARD_W, h, 5, fill=S.SURFACE2, stroke=S.LINE, lw=0.7))
    if g["code"]:
        wr.ops.append(S.flag(g["code"], x + 9, top - 17, 15, 10))
    wr.text(x + (29 if g["code"] else 9), top - 15.5, fit(country_label(g, lang), "B", 10, CARD_W - 120), "B", 10, S.INK)
    total = money(g["total"], cur, lang)
    wr.text(x + CARD_W - 9 - width(clean(total), "B", 10.5), top - 15.5, total, "B", 10.5, S.INK)
    y = top - 26
    for kind, label, value in lines:
        if kind == "hint":
            wr.text(x + 9, y - 7, label, "R", 6.5, S.MUTED)
            y -= 9
            continue
        if kind == "share":
            wr.text(x + CARD_W - 9 - width(clean(label), "R", 6.5), y - 8, label, "R", 6.5, S.MUTED)
            y -= 10
            continue
        if kind == "nonhr":
            wr.ops.append(S.line(x + 9, y - 2, x + CARD_W - 9, y - 2, S.LINE, 0.6, (2, 2)))
            y -= 4
        size = {"tag": 7, "moved": 7}.get(kind, 8.5)
        color = S.WARN if kind == "moved" else (S.MUTED if kind == "tag" else S.INK)
        indent = 8 if kind in ("tag", "moved") else 0
        wr.text(x + 9 + indent, y - 8.5, fit(label, "R", size, CARD_W - 110), "R", size, color)
        font = "R" if kind == "tag" else "B"
        wr.text(x + CARD_W - 9 - width(clean(value), font, size), y - 8.5, value, font, size, S.WARN if kind == "moved" else S.INK)
        y -= 11


def groups(sm, settings, lang):
    """The groups of the screen, in its order: [{title, tiles: [(label, value, hint, cls, flag code or None)]} | {title, cards}]."""
    T, cur = TEXT[lang], settings.get("currency") or "CAD"
    m = lambda v: money(v, cur, lang)  # noqa: E731
    priced = sm.get("priced")
    lands = [g for g in sm.get("by_country") or [] if g["hours"] or g["non_hr"]]
    tags = sm.get("non_hr_by_tag") or []
    out = [{"title": T["hr"], "tiles": [
        (T["effort"], num(sm.get("hours"), 0, lang) + " h", T["pw"].format(num(sm.get("person_weeks"), 1, lang)), "", None),
        (T["hr_cost"], m(sm.get("cost")) if priced else "—", rate_line(settings, cur, lang) if priced else T["no_rate"], "", None)]
        + [(country_label(g, lang), m(g["cost"]), "{} h x {} /h · {}".format(num(g["hours"], 0, lang), num(g["rate"], 2, lang),
                                                                             T["tasks"].format(g["tasks"])), "country", g["code"])
           for g in lands if g["hours"]]}]
    out.append({"title": T["non_hr"], "tiles": [
        (tag_label(g["code"], g["label"], lang), m(g["amount"]), T["lines"].format(g["lines"], g["tasks"]), "tag", None) for g in tags]
        or [(T["no_tag"], "—", "", "", None)]})
    out[-1]["tiles"].append((T["total_non_hr"], m(sm.get("non_hr")), T["tags"].format(len(tags)) if tags else "", "sub", None))
    if lands:
        out.append({"title": T["by_country"], "cards": lands})
    out.append({"title": T["program"], "tiles": [
        (T["program_cost"], m(sm.get("program")) if priced else "—", T["program_hint"].format(m(sm.get("cost")), m(sm.get("non_hr"))), "", None),
        (T["reserve"], m(sm.get("cost_contingency")) if priced else "—", T["reserve_hint"].format(num(settings.get("cost_contingency_pct"), 0, lang)), "", None),
        (T["cost_total"], m(sm.get("cost_total")) if priced else "—", "", "main", None)]})
    out.extend(itb_group(sm, cur, lang))
    out.append({"title": T["schedule"], "tiles": [
        (T["start"], date(sm.get("start"), lang), "", "", None),
        (T["finish"], date(sm.get("finish"), lang), T["weeks"].format(num(sm.get("weeks"), 1, lang)), "", None),
        (T["buffer"], T["buffer_value"].format(num(sm.get("buffer_weeks"), 1, lang)), T["buffer_hint"].format(num(settings.get("contingency_pct"), 0, lang)), "", None),
        (T["finish_c"], date(sm.get("finish_with_contingency"), lang), T["weeks_total"].format(num(sm.get("weeks_with_contingency"), 1, lang)), "main", None)]})
    return out


def itb_group(sm, cur, lang):
    """0.60.150 (D-O-159): the ITB in US$ and converted, the program's balance, then the balance of each partner --
    ITB amounts in US$ (source) and in the plan's currency (CAN$), all the rest in CAN$."""
    T, b = TEXT[lang], sm.get("itb") or {}
    if not b.get("set"):
        return []
    lab = "CAN$" if cur == "CAD" else cur
    loc = lambda v: num(v, 0, lang) + " " + lab  # noqa: E731
    tiles = [(T["itb_source"], num(b["usd"], 0, lang) + " US$", T["itb_rate"].format(num(b["rate"], 4, lang), lab), "", None),
             (T["itb_cad"], loc(b["cad"]), T["itb_alloc"].format(num(b["allocated_pct"], 2, lang)), "", None),
             (T["itb_balance"], loc(b["balance"]), T["itb_neg"] if b["balance"] < 0 else T["itb_pos"], "neg" if b["balance"] < 0 else "main", None)]
    for p in b["partners"]:
        tiles.append((country_label({"code": p["code"], "label": p["label"] or "Sans pays"}, lang), loc(p["balance"]),
                      T["itb_partner"].format(num(p["pct"], 2, lang), num(p["usd"], 0, lang), loc(p["cad"]), loc(p["with_reserve"])),
                      "neg" if p["balance"] < 0 else "country", p["code"]))
    if b.get("unallocated_pct"):
        tiles.append((T["itb_free"], loc(b["unallocated_cad"]), "{} % : {} US$".format(num(b["unallocated_pct"], 2, lang),
                                                                                         num(b["unallocated_usd"], 0, lang)), "", None))
    return [{"title": T["itb"], "tiles": tiles}]


def draw(wr, sm, settings, lang="fr"):
    """The synthesis at wr.y, groups side by side while they fit the width (Programme and Calendrier share a line)."""
    T, cur = TEXT[lang], settings.get("currency") or "CAD"
    wr.need(40)
    wr.text(wr.left, wr.y - 12, T["title"], "B", 12, S.INK)
    x = wr.left + width(clean(T["title"]), "B", 12) + 12
    for text, color in ((num(sm.get("hours"), 0, lang) + " h", S.INK),
                        (money(sm.get("cost_total"), cur, lang) if sm.get("priced") else T["no_rate_chip"], S.INK),
                        (date(sm.get("start"), lang) + " – " + date(sm.get("finish_with_contingency"), lang), S.INK),
                        (T["critical"].format(sm["critical_count"]) if sm.get("critical_count") else "", S.DANGER)):
        if text:
            x += chip(wr, x, wr.y - 2, text, color) + 5
    wr.y -= 24
    rows, row, used = [], [], 0.0
    for g in groups(sm, settings, lang):
        w = _group_width(g)
        if row and used + GROUP_GAP + w > wr.width:
            rows.append(row)
            row, used = [], 0.0
        used += (GROUP_GAP if row else 0) + w
        row.append(g)
    rows.append(row)
    for row in rows:
        _draw_row(wr, row, sm, cur, lang)
    wr.y -= 4


def _draw_row(wr, row, sm, cur, lang):
    """Groups side by side; a group of more than 7 tiles (or 4 cards) goes on several lines of its own."""
    blocks = []
    for g in row:
        if g.get("tiles") is not None:
            lines = [g["tiles"][i:i + 7] for i in range(0, len(g["tiles"]), 7)]
            hs = [max(_tile_height(t) for t in ln) for ln in lines]
        else:
            lines = [g["cards"][i:i + 4] for i in range(0, len(g["cards"]), 4)]
            hs = [max(_card_height(_card_lines(c, sm, cur, lang)) for c in ln) for ln in lines]
        blocks.append((g, lines, hs))
    height = max(14 + sum(hs) + GAP * (len(hs) - 1) for _g, _l, hs in blocks)
    wr.need(min(height + 8, wr.top - wr.bottom - 10))
    x, top = wr.left, wr.y
    for g, lines, hs in blocks:
        wr.text(x, top - 8, clean(g["title"]).upper(), "B", 7, S.MUTED)
        y = top - 14
        for ln, h in zip(lines, hs):
            for i, item in enumerate(ln):
                if g.get("tiles") is not None:
                    _tile(wr, x + i * (TW + GAP), y, h, item)
                else:
                    _card(wr, x + i * (CARD_W + 10), y, h, item, _card_lines(item, sm, cur, lang), cur, lang)
            y -= h + GAP
        x += _group_width(g) + GROUP_GAP
    wr.y = top - height - 10

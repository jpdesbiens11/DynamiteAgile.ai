"""Exploration (0.60.137, D-O-150): critical path, effort, HR cost and schedule contingency of a plan.

Critical path: a backward pass over the finish-to-start links. A task's late finish is the earliest late start of
its successors (the plan finish for a task nobody waits for); its slack is late start - early start, in days. Slack 0
= on the critical path: one day late on it moves the plan finish by one day.

Effort of a task: its own `effort_hours`, otherwise duration (weeks) x the plan's hours per week (one person full
time). Milestones weigh nothing. HR cost = effort x the plan's average hourly rate; both contingencies are
percentages of the plan settings (schedule: of the plan duration, added after the finish; cost: of the HR cost).
0.60.139 (D-O-152): an hourly rate per country (JP: Switzerland 160 $/h, Canada 110 $/h -- one rate skewed the plan);
the plan's rate is the default (a task without a country, a country without its own rate). Each task carries its
cost: its effort shared equally between its countries, each share at its country's rate; every total adds them up.
0.60.140 (D-O-153): non-HR costs of the tasks (nonhr.py) by tag; program = HR + non-HR; the cost contingency (reserve)
is a percentage of the program.
"""
import datetime as dt
import json

from core.errors import ApiError

from . import countries, itb, nonhr

SETTINGS = {  # column: (default, minimum, maximum)
    "hourly_rate": (0.0, 0.0, 100000.0),
    "hours_per_week": (40.0, 1.0, 168.0),
    "contingency_pct": (15.0, 0.0, 300.0),
    "cost_contingency_pct": (15.0, 0.0, 300.0),
    "itb_usd": (0.0, 0.0, 1e10),  # 0.60.150 (D-O-159): ITB subsidy in US$, converted at usd_rate (1 US$ = x currency)
    "usd_rate": (1.38, 0.0001, 1000.0),
}
DIGITS = {"usd_rate": 4}  # decimals kept by clean_settings (2 otherwise)
CURRENCIES = ("CAD", "CHF", "USD", "EUR", "GBP", "MXN", "JPY", "CNY", "INR", "SEK")


def mark_critical(tasks):
    """tasks: dicts with code, start, end (ISO) and predecessors (list of codes). Sets `slack_days` and `critical`."""
    if not tasks:
        return None
    by_code = {t["code"]: t for t in tasks}
    successors = {t["code"]: [] for t in tasks}
    for t in tasks:
        for p in t["predecessors"]:
            if p in successors:
                successors[p].append(t["code"])
    finish = max(dt.date.fromisoformat(t["end"]) for t in tasks)
    late_start = {}

    def ls(code):  # iterative-safe enough: plans hold 500 tasks at most and have no loop (checked on write)
        if code not in late_start:
            t = by_code[code]
            length = dt.date.fromisoformat(t["end"]) - dt.date.fromisoformat(t["start"])
            late_finish = min([ls(s) for s in successors[code]] or [finish])
            late_start[code] = late_finish - length
        return late_start[code]

    for t in sorted(tasks, key=lambda x: x["end"], reverse=True):
        ls(t["code"])
    for t in tasks:
        t["slack_days"] = max(0, (late_start[t["code"]] - dt.date.fromisoformat(t["start"])).days)
        t["critical"] = t["slack_days"] == 0
    return finish


def read_settings(conn, project_id):
    row = conn.execute("SELECT * FROM exploration_plans WHERE project_id = ?", (project_id,)).fetchone()
    keys = row.keys() if row else []
    out = {k: (float(row[k]) if row and k in keys and row[k] is not None else d) for k, (d, _lo, _hi) in SETTINGS.items()}
    out["currency"] = row["currency"] if row and "currency" in keys and row["currency"] else "CAD"
    try:
        rates = json.loads(row["country_rates"]) if row and "country_rates" in keys and row["country_rates"] else {}
    except ValueError:
        rates = {}
    out["country_rates"] = {c: float(v) for c, v in rates.items() if c in countries.COUNTRIES and v is not None}
    out["itb_split"] = itb.read_split(row)
    return out


def clean_settings(body):
    out = {}
    for key, (_d, lo, hi) in SETTINGS.items():
        if key in body:
            try:
                value = round(float(str(body.get(key)).replace(",", ".").replace("%", "").replace(" ", "").strip() or 0), DIGITS.get(key, 2))
            except ValueError:
                raise ApiError(400, "{} : un nombre est attendu.".format(key))
            if not lo <= value <= hi:
                raise ApiError(400, "{} : entre {:g} et {:g}.".format(key, lo, hi))
            out[key] = value
    if "currency" in body:
        currency = str(body.get("currency") or "").strip().upper()
        if currency not in CURRENCIES:
            raise ApiError(400, "Devise inconnue. Correctif : " + ", ".join(CURRENCIES) + ".")
        out["currency"] = currency
    if "country_rates" in body:  # {code or name: rate, or "" / None to use the plan's rate}
        given = body.get("country_rates")
        if not isinstance(given, dict):
            raise ApiError(400, "Taux par pays : un objet {pays: taux} est attendu.")
        rates = {}
        for name, raw in given.items():
            code = countries.country_key(name)
            if not code:
                raise ApiError(400, "Taux par pays : pays inconnu « {} ».".format(name))
            if raw in (None, ""):
                continue
            try:
                value = round(float(str(raw).replace(",", ".").strip()), 2)
            except ValueError:
                raise ApiError(400, "Taux de {} : un nombre est attendu.".format(code))
            if not 0 <= value <= SETTINGS["hourly_rate"][2]:
                raise ApiError(400, "Taux de {} : entre 0 et {:g}.".format(code, SETTINGS["hourly_rate"][2]))
            rates[code] = value
        out["country_rates"] = json.dumps(dict(sorted(rates.items())))
    if "itb_split" in body:
        out["itb_split"] = itb.clean_split(body.get("itb_split"))
    return out


def rate_of(code, settings):
    """Hourly rate of a country: its own, otherwise the plan's (default) rate."""
    return settings.get("country_rates", {}).get(code or "", settings["hourly_rate"])


def effort(task, settings):
    """Hours of a task: its own estimate, otherwise duration x hours per week (a milestone weighs 0)."""
    if task.get("effort_hours") not in (None, ""):
        return float(task["effort_hours"])
    if task.get("kind") == "buy":  # 0.60.142 (D-O-155): the supplier lead time costs no hours
        return float((task.get("burst_weeks") or 0) + (task.get("receipt_weeks") or 0)) * settings["hours_per_week"]
    return float(task.get("duration_weeks") or 0) * settings["hours_per_week"]


def _group(groups, code):
    return groups.setdefault(code, {"code": code, "tasks": 0, "hours": 0.0, "cost": 0.0, "non_hr": 0.0, "moved": 0.0, "tags": {}})


def summary(tasks, start, settings):
    """Totals for the folding « Synthèse » panel at the top of the Gantt."""
    groups = {}
    for t in tasks:
        t["effort"] = round(effort(t, settings), 1)
        t["effort_auto"] = t.get("effort_hours") in (None, "")
        # 0.60.138-139 (D-O-151/152): a task of several countries shares its effort equally, each share at its rate
        codes = countries.codes(t.get("country")) or [""]
        cost = 0.0
        for code in codes:
            share = t["effort"] / len(codes)
            g = _group(groups, code)
            g["tasks"] += 1
            g["hours"] += share
            g["cost"] += share * rate_of(code, settings)
            cost += share * rate_of(code, settings)
        for x in t.get("costs") or []:  # 0.60.141 (D-O-154): non-HR per country, line by line
            targets = [x["country"]] if x.get("country") else codes
            for code in targets:
                g = _group(groups, code)
                part = x["amount"] / len(targets)
                g["non_hr"] += part
                g["tags"][x["category"]] = g["tags"].get(x["category"], 0.0) + part
                if x.get("country") and x["country"] not in codes:
                    g["moved"] += part  # borne by this country for a task of another country
        t["cost"] = round(cost, 2)
        t["rate"] = round(cost / t["effort"], 2) if t["effort"] else rate_of(codes[0], settings)
    hours = sum(t["effort"] for t in tasks)
    first = min([dt.date.fromisoformat(t["start"]) for t in tasks] + [start])
    finish = max([dt.date.fromisoformat(t["end"]) for t in tasks] + [start])
    span = (finish - first).days
    buffer = round(span * settings["contingency_pct"] / 100)
    cost = sum(t["cost"] for t in tasks)
    non_hr = round(sum(t.get("non_hr") or 0 for t in tasks), 2)
    program = cost + non_hr
    by_country = sorted(groups.values(), key=lambda g: (g["code"] == "", -(g["cost"] + g["non_hr"])))
    for g in by_country:
        g["label"] = countries.label(g["code"]) or "Sans pays"
        g["hours"] = round(g["hours"], 1)
        g["cost"] = round(g["cost"], 2)
        g["non_hr"] = round(g["non_hr"], 2)
        g["moved"] = round(g["moved"], 2)
        g["total"] = round(g["cost"] + g["non_hr"], 2)
        g["tags"] = [{"code": c, "label": nonhr.CATEGORIES[c][0], "amount": round(g["tags"][c], 2)}
                     for c in nonhr.CATEGORIES if g["tags"].get(c)]
        g["rate"] = rate_of(g["code"], settings)
    critical = [t for t in tasks if t.get("critical")]
    cost_total = round(program * (1 + settings["cost_contingency_pct"] / 100), 2)
    return {"itb": itb.bilan(by_country, settings, cost_total),  # 0.60.150 (D-O-159)
            "hours": round(hours, 1), "person_weeks": round(hours / settings["hours_per_week"], 1),
            "cost": round(cost, 2), "non_hr": non_hr, "non_hr_by_tag": nonhr.compile_(tasks), "program": round(program, 2),
            "cost_contingency": round(program * settings["cost_contingency_pct"] / 100, 2),
            "cost_total": cost_total,
            "start": first.isoformat(), "finish": finish.isoformat(), "weeks": round(span / 7, 1),
            "buffer_days": buffer, "buffer_weeks": round(buffer / 7, 1),
            "finish_with_contingency": (finish + dt.timedelta(days=buffer)).isoformat(),
            "weeks_with_contingency": round((span + buffer) / 7, 1),
            "critical_count": len(critical), "by_country": by_country,
            "priced": bool(settings["hourly_rate"] or any(settings.get("country_rates", {}).values()) or non_hr)}

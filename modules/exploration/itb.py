"""Exploration (0.60.150, D-O-159): ITB subsidy of the plan and the balance of each partner.

The ITB is given in US$ (its source currency); its share per partner country is a percentage (« CA 60 %, CH 40 % »,
100 % at most). Each share is converted at the plan's rate (1 US$ = x in the plan's currency, CAD by default); all the
rest is in the plan's currency. Balance of a partner = its ITB converted - its cost with the reserve (HR + non-HR +
cost contingency): a negative balance is what that partner must pay, or have subsidised, outside the ITB. A share
left unallocated is shown as such, so that the partners' balances add up to the program's balance.
JP (2026-12-08): « ajouter une partie ITB de subvention dont le pourcentage est séparé entre le CA et le SA, puis le
bilan de chaque partenaire ; montants d'ITB en US$ (source) / CAN$ (converti), le reste en CAN$, balance comprise ».
"""
import json

from core.errors import ApiError

from . import countries


def read_split(row):
    """{code: pct} stored in exploration_plans.itb_split (codes of countries.COUNTRIES only)."""
    keys = row.keys() if row else []
    try:
        split = json.loads(row["itb_split"]) if row and "itb_split" in keys and row["itb_split"] else {}
    except ValueError:
        split = {}
    return {c: float(v) for c, v in split.items() if c in countries.COUNTRIES and v is not None}


def clean_split(given):
    """{code or name: pct, or "" / None for none} -> JSON text; 0 to 100 each, 100 in all at most."""
    if not isinstance(given, dict):
        raise ApiError(400, "Répartition de l'ITB : un objet {pays: %} est attendu.")
    split = {}
    for name, raw in given.items():
        code = countries.country_key(name)
        if not code:
            raise ApiError(400, "Répartition de l'ITB : pays inconnu « {} ».".format(name))
        if raw in (None, ""):
            continue
        try:
            value = round(float(str(raw).replace(",", ".").replace("%", "").strip()), 2)
        except ValueError:
            raise ApiError(400, "ITB de {} : un pourcentage est attendu.".format(code))
        if not 0 <= value <= 100:
            raise ApiError(400, "ITB de {} : entre 0 et 100 %.".format(code))
        if value:
            split[code] = value
    if round(sum(split.values()), 2) > 100:
        raise ApiError(400, "Répartition de l'ITB : {:g} % en tout. Correctif : 100 % au plus.".format(round(sum(split.values()), 2)))
    return json.dumps(dict(sorted(split.items())))


def bilan(by_country, settings, cost_total):
    """The ITB in US$ and converted, then one line per partner (countries with a cost or a share of the ITB)."""
    usd, rate = settings.get("itb_usd") or 0.0, settings.get("usd_rate") or 0.0
    split = settings.get("itb_split") or {}
    pct_cost = settings["cost_contingency_pct"] / 100
    rows = {g["code"]: g for g in by_country if g["hours"] or g["non_hr"]}
    codes = list(rows) + [c for c in sorted(split) if c not in rows]
    partners = []
    for code in codes:
        g = rows.get(code) or {"code": code, "label": countries.label(code), "cost": 0.0, "non_hr": 0.0, "total": 0.0}
        share = split.get(code, 0.0)
        part_usd = round(usd * share / 100, 2)
        part_cad = round(usd * share / 100 * rate, 2)
        reserve = round(g["total"] * pct_cost, 2)
        with_reserve = round(g["total"] * (1 + pct_cost), 2)
        partners.append({"code": code, "label": g["label"], "pct": share, "usd": part_usd, "cad": part_cad,
                         "cost": g["cost"], "non_hr": g["non_hr"], "total": g["total"], "reserve": reserve,
                         "with_reserve": with_reserve, "balance": round(part_cad - with_reserve, 2)})
    allocated = round(sum(split.values()), 2)
    free = round(100 - allocated, 2) if usd else 0.0
    total_cad = round(usd * rate, 2)
    return {"set": bool(usd or split), "usd": round(usd, 2), "rate": rate, "cad": total_cad, "allocated_pct": allocated,
            "unallocated_pct": free, "unallocated_usd": round(usd * free / 100, 2), "unallocated_cad": round(usd * free / 100 * rate, 2),
            "partners": partners, "cost": round(cost_total, 2), "balance": round(total_cad - cost_total, 2)}

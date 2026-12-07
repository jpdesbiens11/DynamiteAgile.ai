"""Exploration (0.60.140, D-O-153): non-HR costs of a task -- material, services, subcontracting, equipment… -- so that
the « Synthèse » gives the whole program: HR (hours x the rate of each country, D-O-152) + non-HR, then the reserve.

A task carries cost lines: a tag (one of CATEGORIES, so that the synthesis compiles them), a short description and an
amount in the plan's currency. 0.60.141 (D-O-154): a line may name the country that bears it (a purchase made by the
Swiss team for a Canadian task, a cost transferred to Switzerland…); empty = the task's country (shared equally between
the task's countries). The synthesis adds the non-HR costs up per country, line by line, and per tag. The lines of a task are written all at once with the task (« costs » in its PATCH /
POST, administrators of the Space), from its dialog. Excel: a « Costs » sheet (Task ID, Tag, Description, Amount);
a file without it leaves the costs as they are.
"""
from core import db
from core.errors import ApiError

from . import countries

# code: (French label, English label)
CATEGORIES = {
    "MAT": ("Matériel", "Material"),
    "SRV": ("Services", "Services"),
    "SUB": ("Sous-traitance", "Subcontracting"),
    "EQP": ("Équipement et outillage", "Equipment & tooling"),
    "PRO": ("Prototypes", "Prototypes"),
    "TST": ("Essais externes", "External testing"),
    "CRT": ("Certification", "Certification"),
    "LIC": ("Licences et logiciels", "Licenses & software"),
    "TRV": ("Déplacements", "Travel"),
    "OTH": ("Autre", "Other"),
}
MAX_LINES = 40
MAX_AMOUNT = 1e9


def _norm(text):
    return countries._norm(text)


_LOOKUP = {}
for _code, (_fr, _en) in CATEGORIES.items():
    for _alias in (_code, _fr, _en):
        _LOOKUP[_norm(_alias)] = _code
_LOOKUP.update({_norm(k): v for k, v in (("materiel", "MAT"), ("materiaux", "MAT"), ("material", "MAT"), ("materials", "MAT"),
                                          ("service", "SRV"), ("sous traitance", "SUB"), ("equipement", "EQP"),
                                          ("outillage", "EQP"), ("tooling", "EQP"), ("prototype", "PRO"), ("essais", "TST"),
                                          ("tests", "TST"), ("licence", "LIC"), ("logiciel", "LIC"), ("software", "LIC"),
                                          ("voyage", "TRV"), ("voyages", "TRV"), ("deplacement", "TRV"), ("autre", "OTH"))})


def category_key(value):
    return _LOOKUP.get(_norm(value))


def listing():
    return [{"code": c, "fr": fr, "en": en} for c, (fr, en) in CATEGORIES.items()]


def clean(lines):
    """[{category, label, amount}] -> validated list; one bad line refuses the whole list (nothing half saved)."""
    if not isinstance(lines, list):
        raise ApiError(400, "Coûts non-RH : une liste de lignes {category, label, amount} est attendue.")
    if len(lines) > MAX_LINES:
        raise ApiError(400, "{} lignes de coûts au maximum par task.".format(MAX_LINES))
    out = []
    for i, line in enumerate(lines, start=1):
        if not isinstance(line, dict):
            raise ApiError(400, "Coût non-RH n° {} : ligne invalide.".format(i))
        label = " ".join(str(line.get("label") or "").split())
        raw = str(line.get("amount") if line.get("amount") is not None else "").replace(" ", "").replace(",", ".").replace("$", "")
        if not label and not raw:
            continue  # an empty line of the dialog
        code = category_key(line.get("category") or "")
        if code is None:
            raise ApiError(400, "Coût non-RH n° {} : tag inconnu « {} ». Correctif : {}.".format(
                i, line.get("category"), ", ".join(fr for fr, _en in CATEGORIES.values())))
        try:
            amount = round(float(raw), 2)
        except ValueError:
            raise ApiError(400, "Coût non-RH n° {} : montant invalide « {} ».".format(i, line.get("amount")))
        if not 0 <= amount <= MAX_AMOUNT:
            raise ApiError(400, "Coût non-RH n° {} : montant hors limites.".format(i))
        if len(label) > 120:
            raise ApiError(400, "Coût non-RH n° {} : description de 120 caractères au maximum.".format(i))
        country = countries.country_key(line.get("country") or "")
        if country is None:
            raise ApiError(400, "Coût non-RH n° {} : pays inconnu « {} ».".format(i, line.get("country")))
        out.append({"category": code, "label": label, "amount": amount, "country": country})
    return out


def replace(conn, project_id, task_id, lines):
    conn.execute("DELETE FROM exploration_costs WHERE task_id = ?", (task_id,))
    now = db.utc_now()
    conn.executemany("INSERT INTO exploration_costs (project_id, task_id, category, label, amount, country, position, "
                     "updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", [(project_id, task_id, x["category"], x["label"], x["amount"],
                                                                       x.get("country") or "", i, now) for i, x in enumerate(lines)])


def attach(conn, project_id, tasks):
    """Each task gets `costs` (its lines) and `non_hr` (their sum)."""
    by_task = {}
    for r in conn.execute("SELECT task_id, category, label, amount, country FROM exploration_costs WHERE project_id = ? "
                          "ORDER BY task_id, position, id", (project_id,)):
        by_task.setdefault(r["task_id"], []).append({"category": r["category"], "label": r["label"], "amount": r["amount"],
                                                     "country": r["country"] or ""})
    for t in tasks:
        t["costs"] = by_task.get(t["id"], [])
        t["non_hr"] = round(sum(x["amount"] for x in t["costs"]), 2)


def compile_(tasks):
    """By tag, in the order of CATEGORIES: [{code, label, amount, lines, tasks}] (only the tags that are used)."""
    groups = {}
    for t in tasks:
        for x in t.get("costs") or []:
            g = groups.setdefault(x["category"], {"code": x["category"], "amount": 0.0, "lines": 0, "tasks": set()})
            g["amount"] += x["amount"]
            g["lines"] += 1
            g["tasks"].add(t["code"])
    out = []
    for code in CATEGORIES:
        if code in groups:
            g = groups[code]
            out.append({"code": code, "label": CATEGORIES[code][0], "amount": round(g["amount"], 2), "lines": g["lines"],
                        "tasks": len(g["tasks"])})
    return out


# --------------------------------------------------------------------------
# Excel: the « Costs » sheet (export, and import of a file that has it)
# --------------------------------------------------------------------------
HEADERS = ("Task ID", "Tag", "Description", "Amount", "Country")  # Country: 0.60.141, empty = the task's
SHEET_NAMES = ("costs", "couts", "couts non-rh", "couts non rh", "non-hr costs")


def sheet(xlsx, tasks, currency):
    out = xlsx.Sheet("Costs")
    out.widths = {0: 10, 1: 22, 2: 50, 3: 14, 4: 10}
    out.add(*[(h, xlsx.HEADER) for h in HEADERS])
    for t in tasks:
        for x in t.get("costs") or []:
            out.add(t["code"], CATEGORIES[x["category"]][0], x["label"], x["amount"], x.get("country") or "")
    out.validations = [("B2:B{}".format(max(len(out.rows) + 100, 200)), [fr for fr, _en in CATEGORIES.values()])]
    out.freeze = "A2"
    return out


def read_sheet(table, codes):
    """Rows of a « Costs » sheet -> ({task code: [lines]}, problems). Every task of the file not named here has no cost."""
    lines, problems = {}, []
    if not table:
        return lines, problems
    head = [_norm(h) for h in table[0]]
    col = {}
    for key, names in (("code", ("task id", "id", "task", "tache")), ("category", ("tag", "categorie", "category", "type")),
                       ("label", ("description", "libelle", "label")), ("amount", ("amount", "montant", "cout", "cost")),
                       ("country", ("country", "pays", "pays du cout"))):
        col[key] = next((i for i, h in enumerate(head) if h in names), None)
    if col["code"] is None or col["amount"] is None:
        return lines, ["Feuille « Costs » : colonnes « Task ID » et « Amount » introuvables. Correctif : partez d'un export."]
    for n, row in enumerate(table[1:], start=2):
        cell = lambda k: str(row[col[k]] if col[k] is not None and col[k] < len(row) and row[col[k]] is not None else "").strip()
        if not any(str(c or "").strip() for c in row):
            continue
        code = cell("code").upper()
        if code not in codes:
            problems.append("Feuille « Costs », ligne {} : task « {} » absente de la feuille Plan.".format(n, code))
            continue
        try:
            lines.setdefault(code, []).extend(clean([{"category": cell("category") or "OTH", "label": cell("label"),
                                                      "amount": cell("amount"), "country": cell("country")}]))
        except ApiError as exc:
            problems.append("Feuille « Costs », ligne {} : {}".format(n, exc.message.split(" : ", 1)[-1]))
    return lines, problems

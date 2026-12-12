"""Paquet IA d'un Space (0.60.144, D-O-157): the sections outside Diamond -- the Test Base, the requirements, the tickets.

They plug into the round-trip engine of Diamond (modules/diamond/rt.py, Section / Field) and write only through the routes of
their own module (Testing, Goldmine, Agile): the checks, numbering, history and journal of each screen apply to what an AI gives
back, exactly as when a person types it.

Codes, stable for ever:
  a test         its identifier in the Test Base (TST-ELE-12). The team chooses it: a new code creates the test under that code
                 (Section.named), so that a requirement, a DFMEA row or a page of the same package can point to it already;
  a requirement  the key of its ticket (EQP-14);
  a ticket       the key of its ticket (EQP-31).
Free text may hold [[CODE]] links to any artefact of the Space; the screens make them clickable (static/js/tools/xref.js).
"""
from modules.diamond.rt import Field, Section
from modules.testing import data_tests

TEST_TEXT = ("title", "standard", "section", "level", "method", "objective", "acceptance", "means", "notes", "location",
             "equipment", "functions")
REQ_FIELDS = ("statement", "rationale", "kind", "stakeholder", "derived_from", "source", "source_doc", "category", "lifecycle",
              "criticality", "verification_method", "acceptance_criteria", "allocation", "verification_ref", "test_ref",
              "functions", "revision")
PRIORITIES = ("blocker", "high", "medium", "low", "trivial")


def space_key(rt):
    if "_key" not in rt.temp:
        rt.temp["_key"] = rt.ctx.conn.execute("SELECT key FROM projects WHERE id = ?", (rt.pid,)).fetchone()[0]
    return rt.temp["_key"]


def _rows(rt, sql, params=()):
    return [dict(r) for r in rt.ctx.conn.execute(sql, (rt.pid,) + tuple(params))]


# ---------------------------------------------------------------- Test Base (Testing)

def _test_items(rt):
    cols = ", ".join(("id", "test_id", "subject", "category", "status") + TEST_TEXT)
    return _rows(rt, "SELECT {} FROM testing_tests WHERE project_id = ? ORDER BY test_id".format(cols))


def _test_create(rt, body):
    key = space_key(rt)
    got = rt.call("POST", "/api/testing/tests?space=" + key, dict(body, space=key))
    return rt.ctx.conn.execute("SELECT id FROM testing_tests WHERE project_id = ? AND test_id = ?",
                               (rt.pid, got["test_id"])).fetchone()[0]


def _test_update(rt, item_id, body):
    key = space_key(rt)
    tid = rt.ctx.conn.execute("SELECT test_id FROM testing_tests WHERE id = ?", (item_id,)).fetchone()[0]
    rt.call("PATCH", "/api/testing/tests/{}?space={}".format(tid, key), dict(body, space=key))


def _upper_check(rt, value, temps):
    return str(value or "").strip().upper(), ""


TESTS = Section(
    "tests", "Test Base (Testing)", ["testing"], order=1, table="testing_tests", named="test_id", prefix="TST-",
    items=_test_items, code=lambda r: r["test_id"], create=_test_create, update=_test_update,
    guide="Un essai de la Test Base. Son code est son identifiant (TST-ELE-12) : pour un nouvel essai, donnez un code nouveau "
          "(lettres, chiffres et tirets, ex. TST-THR-07) que les requirements, le DFMEA et les pages peuvent déjà citer ; sans code, "
          "la plateforme en choisit un.",
    fields=[
        Field("title", note="titre court de l'essai (obligatoire)"),
        Field("subject", kind="enum", values=list(data_tests.SUBJECTS),
              note="famille : " + ", ".join("{} ({})".format(k, v) for k, v in data_tests.SUBJECTS.items())),
        Field("category", kind="enum", values=list(data_tests.CATEGORIES), note="standard | industry | custom"),
        Field("status", kind="enum", values=list(data_tests.STATUSES), note="Draft pour un essai proposé"),
        Field("standard", note="norme citée (IEC 60068-2-6…), ou vide"), Field("section", note="article de la norme"),
        Field("level", note="niveau / sévérité"), Field("method", check=_upper_check, note="lettres I, A, D, T (ex. T ou AT)"),
        Field("objective", note="ce que l'essai démontre ; peut citer [[CODE]]"),
        Field("acceptance", note="critères d'acceptation chiffrés"), Field("means", note="montage, instruments, échantillons"),
        Field("notes", note="remarques ; peut citer [[CODE]]"),
        Field("location", note="lieu d'essai de la liste du Space, ou vide"),
        Field("equipment", note="équipements de la liste centrale (séparés par des virgules), ou vide"),
        Field("functions", note="fonctions du produit de la liste centrale, ou vide"),
    ])


# ---------------------------------------------------------------- requirements (Goldmine)

def _req_items(rt):
    key = space_key(rt)
    rows = _rows(rt, "SELECT i.id, i.number, i.title, i.priority, s.name AS status, {} FROM agile_issues i "
                     "JOIN agile_issue_types t ON t.id = i.type_id AND t.is_requirement = 1 "
                     "JOIN agile_statuses s ON s.id = i.status_id "
                     "LEFT JOIN agile_requirements r ON r.issue_id = i.id WHERE i.project_id = ? ORDER BY i.number"
                     .format(", ".join("r." + f for f in REQ_FIELDS)))
    for r in rows:
        r["code"] = "{}-{}".format(key, r["number"])
        for f in REQ_FIELDS:
            r[f] = "" if r[f] is None else r[f]
    return rows


def _number(rt, item_id):
    return rt.ctx.conn.execute("SELECT number FROM agile_issues WHERE id = ?", (item_id,)).fetchone()[0]


def _agile(rt, path=""):
    return "/api/agile/p/{}{}".format(rt.pid, path)


def _req_create(rt, body):
    got = rt.call("POST", _agile(rt, "/goldmine/requirements"), body)
    return rt.ctx.conn.execute("SELECT id FROM agile_issues WHERE project_id = ? AND number = ?", (rt.pid, got["number"])).fetchone()[0]


def _req_update(rt, item_id, body):
    num = _number(rt, item_id)
    issue = {k: body[k] for k in ("title", "priority") if k in body}
    fields = {k: v for k, v in body.items() if k in REQ_FIELDS}
    if issue:
        rt.call("PATCH", _agile(rt, "/issues/{}".format(num)), issue)
    if fields:
        rt.call("PUT", _agile(rt, "/issues/{}/requirement".format(num)), fields)


REQUIREMENTS = Section(
    "requirements", "Requirements (Goldmine)", ["goldmine"], order=2, table="agile_issues",
    items=_req_items, code=lambda r: r["code"], create=_req_create, update=_req_update,
    guide="Un requirement (ou un need) de Goldmine. Son code est la clé du ticket (EQP-14) ; un nouveau n'a pas de code (ou « +R1 »). "
          "Il nomme au moins un essai de la Test Base dans test_ref (un essai créé par ce même paquet compte).",
    fields=[
        Field("title", note="titre court"),
        Field("statement", note="« Le système doit… » (obligatoire) ; peut citer [[CODE]]"),
        Field("rationale", note="pourquoi ; peut citer [[CODE]]"),
        Field("kind", kind="enum", values=["requirement", "need"]),
        Field("stakeholder", note="client, user, authority, integrator, production, repair, logistics, recycling, marketing…"),
        Field("derived_from", note="clés des requirements parents (EQP-3, EQP-4), ou vide"),
        Field("source", kind="enum", values=["client", "standard", "internal", "derived"]),
        Field("source_doc", note="document source"),
        Field("category", kind="enum", values=["functional", "performance", "interface", "environmental", "safety",
                                               "personnel_safety", "regulatory"]),
        Field("lifecycle", note="design, cost, manufacturing, assembly, test, transport, installation, operation, maintenance…"),
        Field("criticality", kind="enum", values=["", "A", "B", "C", "D", "E"]),
        Field("verification_method", note="I, A, D ou T"),
        Field("acceptance_criteria", note="critères chiffrés"), Field("allocation", note="sous-système ou pièce"),
        Field("verification_ref", note="référence de la vérification, ou vide"),
        Field("test_ref", note="codes des essais de la Test Base, séparés par des virgules (au moins un)"),
        Field("functions", note="fonctions du produit de la liste centrale, ou vide"),
        Field("revision", note="A, B, C…"),
        Field("priority", kind="enum", values=list(PRIORITIES)),
        Field("status", ro=True, note="lu seulement (le workflow de Goldmine le change)"),
    ])


# ---------------------------------------------------------------- tickets (Agile)

def _ticket_items(rt):
    key = space_key(rt)
    rows = _rows(rt, "SELECT i.id, i.number, i.title, i.description, i.priority, i.story_points, i.due_date, i.parent_id, "
                     "t.name AS type, s.name AS status, u.display_name AS assignee, "
                     "(SELECT GROUP_CONCAT(l.name, ',') FROM agile_issue_labels il JOIN agile_labels l ON l.id = il.label_id "
                     " WHERE il.issue_id = i.id) AS labels "
                     "FROM agile_issues i JOIN agile_issue_types t ON t.id = i.type_id AND t.is_requirement = 0 "
                     "JOIN agile_statuses s ON s.id = i.status_id LEFT JOIN users u ON u.id = i.assignee_id "
                     "WHERE i.project_id = ? ORDER BY i.number")
    for r in rows:
        r["code"] = "{}-{}".format(key, r["number"])
        r["labels"] = sorted(r["labels"].split(","), key=str.lower) if r["labels"] else []
    return rows


def _types(rt):
    if "_types" not in rt.temp:
        rt.temp["_types"] = {r["name"]: r["id"] for r in rt.ctx.conn.execute(
            "SELECT id, name FROM agile_issue_types WHERE project_id = ? AND is_requirement = 0", (rt.pid,))}
    return rt.temp["_types"]


def _type_check(rt, value, temps):
    names = {n.lower(): n for n in _types(rt)}
    value = str(value or "").strip()
    if value.lower() not in names:
        return None, "type : « {} » n'est pas un type de ticket du Space ({}).".format(value, ", ".join(sorted(_types(rt))))
    return names[value.lower()], ""


def _issue_check(rt, value, temps):
    value = str(value or "").strip()
    if not value:
        return "", ""
    known = set(rt.codes("tickets")) | set(rt.codes("requirements")) | temps.get("tickets", set())
    if value not in known:
        return None, "parent : « {} » n'est pas un ticket du Space.".format(value)
    return value, ""


def _issue_number(rt, value):
    if not value:
        return None
    for key in ("tickets", "requirements"):
        if value in rt.codes(key):
            return _number(rt, rt.codes(key)[value])
    raise KeyError(value)


def _parent_out(rt, rec):
    pid = rec.get("parent_id")
    return (rt.code_of("tickets", pid) or rt.code_of("requirements", pid) or "") if pid else ""


def _member_check(rt, value, temps):
    value = " ".join(str(value or "").split())
    if not value:
        return "", ""
    members = {m["display_name"].lower(): m for m in _members(rt)}
    members.update({str(r["assignee"]).lower(): {"display_name": r["assignee"]} for r in rt.records("tickets") if r.get("assignee")})
    if value.lower() not in members:  # a former member already on a ticket stays accepted
        return None, "assignee : « {} » n'est pas un membre du Space ({}).".format(
            value, ", ".join(m["display_name"] for m in _members(rt)[:12]))
    return members[value.lower()]["display_name"], ""


def _members(rt):
    if "_members" not in rt.temp:
        from modules.diamond import actions
        rt.temp["_members"] = actions.members(rt.ctx.conn, rt.pid)
    return rt.temp["_members"]


def _member_id(rt, value):
    """The member's id; a former member already on the ticket: the id it holds (an unchanged line writes nothing)."""
    if not value:
        return None
    found = next((m["id"] for m in _members(rt) if m["display_name"].lower() == str(value).lower()), None)
    if found is None:
        row = rt.ctx.conn.execute("SELECT id FROM users WHERE lower(display_name) = lower(?)", (value,)).fetchone()
        found = row[0] if row else None
    return found


def _labels_check(rt, value, temps):
    vals = value if isinstance(value, list) else [v for v in str(value or "").split(",")]
    return [str(v).strip() for v in vals if str(v).strip()], ""


def _set_labels(rt, item_id, value):
    rt.call("PUT", _agile(rt, "/issues/{}/labels".format(_number(rt, item_id))), {"labels": value or []})


def _ticket_create(rt, body):
    got = rt.call("POST", _agile(rt, "/issues"), body)
    return rt.ctx.conn.execute("SELECT id FROM agile_issues WHERE project_id = ? AND number = ?", (rt.pid, got["number"])).fetchone()[0]


def _ticket_update(rt, item_id, body):
    rt.call("PATCH", _agile(rt, "/issues/{}".format(_number(rt, item_id))), body)


TICKETS = Section(
    "tickets", "Tickets (Agile)", ["agile"], order=3, table="agile_issues",
    items=_ticket_items, code=lambda r: r["code"], create=_ticket_create, update=_ticket_update,
    guide="Un ticket du backlog (Epic, Story, Task, Bug…). Son code est sa clé (EQP-31) ; un nouveau n'a pas de code, ou « +T1 » si un "
          "autre ticket nouveau le prend pour parent.",
    fields=[
        Field("type", api="type_id", check=_type_check, to_api=lambda rt, v: _types(rt)[v], note="un type de ticket du Space"),
        Field("title", note="titre court (obligatoire)"),
        Field("description", note="texte libre ; peut citer [[CODE]] (un essai, un requirement, une fonction F12, une page PG-4…)"),
        Field("priority", kind="enum", values=list(PRIORITIES)),
        Field("parent", api="parent_number", out=_parent_out, check=_issue_check, to_api=_issue_number,
              note="clé du ticket parent (une Epic), ou vide"),
        Field("story_points", kind="num"), Field("due_date", note="AAAA-MM-JJ, ou vide"),
        Field("assignee", api="assignee_id", check=_member_check, to_api=_member_id, note="nom affiché d'un membre, ou vide"),
        Field("labels", kind="json", out=lambda rt, rec: rec.get("labels") or [], check=_labels_check, to_api=lambda rt, v: v, setter=_set_labels, note="liste de mots"),
        Field("status", ro=True, note="lu seulement (le workflow le change)"),
    ])

SECTIONS = [TESTS, REQUIREMENTS, TICKETS]

"""Exploration (0.60.138, D-O-151): the plan's assignee list -- the people who carry tasks, with or without an account
on the platform (a partner team in Switzerland, a supplier, a student who has not joined yet).

A person has a name, a country (the flag of the tasks given to them when the task has none) and, optionally, the
account of a member of the Space: that member then follows the task up (status, progress, note) like an owner.
Renaming a person renames every task that carries them; removing a person leaves their tasks unassigned.
Readers see the list; administrators of the Space shape it. Every write is journalled.
"""
from core import db, validate
from core.errors import ApiError

from . import countries, plan

MAX_PEOPLE = 200


def listing(conn, project_id):
    return db.rows(conn.execute(
        "SELECT p.id, p.name, p.country, p.user_id, p.note, u.display_name AS user_name, "
        "(SELECT COUNT(*) FROM exploration_tasks t WHERE t.assignee_id = p.id) AS tasks "
        "FROM exploration_people p LEFT JOIN users u ON u.id = p.user_id WHERE p.project_id = ? "
        "ORDER BY p.position, lower(p.name)", (project_id,)).fetchall())


def find(people, name):
    wanted = plan.norm(name)
    return next((p for p in people if plan.norm(p["name"]) == wanted), None) if wanted else None


def _clean(conn, project_id, body, current=None):
    out = {}
    if "name" in body or current is None:
        name = " ".join(str(body.get("name") or "").split())
        if not name:
            raise ApiError(400, "Le nom de l'assignee est obligatoire.")
        if len(name) > 80:
            raise ApiError(400, "Nom : 80 caractères au maximum.")
        out["name"] = name
    if "country" in body:
        code = countries.country_key(body.get("country"))
        if code is None:
            raise ApiError(400, "Pays inconnu. Correctif : " + ", ".join(countries.COUNTRIES) + ".")
        out["country"] = code
    if "user_id" in body:
        user = body.get("user_id")
        if user in (None, ""):
            out["user_id"] = None
        elif not any(m["id"] == user for m in plan.members(conn, project_id)):
            raise ApiError(400, "Le compte lié doit être un membre du Space.")
        else:
            out["user_id"] = user
    if "note" in body:
        out["note"] = str(body.get("note") or "").strip()[:200]
    if "name" in out:  # accents and case ignored (SQLite's lower() leaves É as it is)
        others = [p for p in listing(conn, project_id) if not current or p["id"] != current["id"]]
        if find(others, out["name"]):
            raise ApiError(409, "« {} » est déjà dans la liste des assignees.".format(out["name"]))
    return out


def create(conn, project_id, values):
    count = conn.execute("SELECT COUNT(*) FROM exploration_people WHERE project_id = ?", (project_id,)).fetchone()[0]
    if count >= MAX_PEOPLE:
        raise ApiError(409, "{} assignees au maximum par plan.".format(MAX_PEOPLE))
    return conn.execute(
        "INSERT INTO exploration_people (project_id, name, country, user_id, note, position, updated_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)", (project_id, values["name"], values.get("country") or "", values.get("user_id"),
                                         values.get("note") or "", count, db.utc_now())).lastrowid


def api_list(ctx):
    project_id, role = plan.access(ctx)
    return {"people": listing(ctx.conn, project_id), "members": plan.members(ctx.conn, project_id),
            "countries": countries.listing(), "can_admin": role == "admin"}


def api_create(ctx):
    project_id, _ = plan.access(ctx, "admin")
    values = _clean(ctx.conn, project_id, ctx.body)
    person_id = create(ctx.conn, project_id, values)
    plan.log(ctx, "exploration_person_create", person_id, {"name": values["name"]})
    return {"id": person_id}


def _person(ctx, project_id):
    pid_ = validate.int_param(ctx.params, "aid")
    row = ctx.conn.execute("SELECT * FROM exploration_people WHERE id = ? AND project_id = ?", (pid_, project_id)).fetchone()
    if row is None:
        raise ApiError(404, "Assignee introuvable.")
    return row


def api_update(ctx):
    project_id, _ = plan.access(ctx, "admin")
    row = _person(ctx, project_id)
    changes = {k: v for k, v in _clean(ctx.conn, project_id, ctx.body, row).items() if row[k] != v}
    if changes:
        ctx.conn.execute("UPDATE exploration_people SET {}, updated_at = ? WHERE id = ?".format(
            ", ".join("{} = ?".format(k) for k in changes)), tuple(changes.values()) + (db.utc_now(), row["id"]))
        if "user_id" in changes:  # the linked account follows the person's tasks up
            ctx.conn.execute("UPDATE exploration_tasks SET owner_id = ? WHERE assignee_id = ?", (changes["user_id"], row["id"]))
        plan.log(ctx, "exploration_person_update", row["id"], {"name": row["name"], "fields": sorted(changes)})
    return {"ok": True, "changed": sorted(changes)}


def api_delete(ctx):
    project_id, _ = plan.access(ctx, "admin")
    row = _person(ctx, project_id)
    freed = ctx.conn.execute("UPDATE exploration_tasks SET assignee_id = NULL, owner_id = CASE WHEN owner_id = ? THEN NULL "
                             "ELSE owner_id END WHERE assignee_id = ?", (row["user_id"], row["id"])).rowcount
    ctx.conn.execute("DELETE FROM exploration_people WHERE id = ?", (row["id"],))
    plan.log(ctx, "exploration_person_delete", row["id"], {"name": row["name"], "tasks_unassigned": freed})
    return {"ok": True, "tasks_unassigned": freed}

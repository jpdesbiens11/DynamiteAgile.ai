"""Exploration: multi-month planning of the ore extraction (D-B-019).

A simple, abstract Gantt per project -- phases, tasks, predecessors,
durations in weeks, status, owner among the project's members -- prepared
and reviewed in Excel (often with an AI agent), loaded here, then followed
up by the owners. Deliberately not linked to Agile tickets.
"""
from .dashboard import dashboard  # noqa: F401  (core lot v0.10 hook)
from .search import search, change_link  # noqa: F401  (core lot v0.7 hook)
from . import countries, gantt_pdf, people, plan, standalone, transfer

SCHEMA = ""  # tables come from MIGRATIONS

MIGRATIONS = [
    (1, """
        CREATE TABLE exploration_plans (
            project_id INTEGER PRIMARY KEY REFERENCES projects(id) ON DELETE CASCADE,
            start_date TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE exploration_tasks (
            id             INTEGER PRIMARY KEY,
            project_id     INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
            code           TEXT NOT NULL,
            position       INTEGER NOT NULL DEFAULT 0,
            phase          TEXT NOT NULL DEFAULT '',
            title          TEXT NOT NULL,
            description    TEXT NOT NULL DEFAULT '',
            owner_id       INTEGER REFERENCES users(id) ON DELETE SET NULL,
            duration_weeks REAL NOT NULL DEFAULT 1,
            start_date     TEXT,
            predecessors   TEXT NOT NULL DEFAULT '',
            status         TEXT NOT NULL DEFAULT 'todo',
            progress       INTEGER NOT NULL DEFAULT 0,
            note           TEXT NOT NULL DEFAULT '',
            updated_by     INTEGER REFERENCES users(id) ON DELETE SET NULL,
            updated_at     TEXT NOT NULL,
            UNIQUE (project_id, code)
        );
        CREATE INDEX idx_exploration_tasks_project ON exploration_tasks(project_id, position);
    """),
    (2, """
        -- D-B-061: automatic task codes (T1, T2...) are never given twice, even after a deletion.
        CREATE TABLE exploration_counters (
            project_id INTEGER PRIMARY KEY REFERENCES projects(id) ON DELETE CASCADE,
            next_task  INTEGER NOT NULL DEFAULT 1
        );
    """),
    (3, """
        -- 0.60.137 (D-O-150): country responsible (flag), skill, own effort estimate of a task; plan settings of the
        -- « Synthèse » panel (average hourly rate, hours per week, schedule and cost contingencies, currency).
        ALTER TABLE exploration_tasks ADD COLUMN country TEXT NOT NULL DEFAULT '';
        ALTER TABLE exploration_tasks ADD COLUMN skill TEXT NOT NULL DEFAULT '';
        ALTER TABLE exploration_tasks ADD COLUMN effort_hours REAL;
        ALTER TABLE exploration_plans ADD COLUMN hourly_rate REAL NOT NULL DEFAULT 0;
        ALTER TABLE exploration_plans ADD COLUMN hours_per_week REAL NOT NULL DEFAULT 40;
        ALTER TABLE exploration_plans ADD COLUMN contingency_pct REAL NOT NULL DEFAULT 15;
        ALTER TABLE exploration_plans ADD COLUMN cost_contingency_pct REAL NOT NULL DEFAULT 15;
        ALTER TABLE exploration_plans ADD COLUMN currency TEXT NOT NULL DEFAULT 'CAD';
    """),
    # 0.60.138 (D-O-151): [Ca] / [Sa] / [Ca+Sa] at the start of a title -> its flag(s), the tag leaves the title.
    (4, countries.MIGRATION_SQL),
    (5, """
        -- 0.60.138 (D-O-151): the plan's assignee list -- people with or without an account; a task carries one of them.
        CREATE TABLE exploration_people (
            id         INTEGER PRIMARY KEY,
            project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
            name       TEXT NOT NULL,
            country    TEXT NOT NULL DEFAULT '',
            user_id    INTEGER REFERENCES users(id) ON DELETE SET NULL,
            note       TEXT NOT NULL DEFAULT '',
            position   INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL
        );
        CREATE INDEX idx_exploration_people_project ON exploration_people(project_id, position);
        ALTER TABLE exploration_tasks ADD COLUMN assignee_id INTEGER REFERENCES exploration_people(id) ON DELETE SET NULL;
    """),
    (6, """
        -- 0.60.139 (D-O-152): an hourly rate per country, {"CA": 110, "CH": 160}; the plan's rate stays the default.
        ALTER TABLE exploration_plans ADD COLUMN country_rates TEXT NOT NULL DEFAULT '{}';
    """),
    (7, """
        -- 0.60.140 (D-O-153): non-HR costs of a task (material, services…), each with its tag, for the program total.
        CREATE TABLE exploration_costs (
            id         INTEGER PRIMARY KEY,
            project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
            task_id    INTEGER NOT NULL REFERENCES exploration_tasks(id) ON DELETE CASCADE,
            category   TEXT NOT NULL DEFAULT 'OTH',
            label      TEXT NOT NULL DEFAULT '',
            amount     REAL NOT NULL DEFAULT 0,
            position   INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL
        );
        CREATE INDEX idx_exploration_costs_task ON exploration_costs(project_id, task_id, position);
    """),
    (8, """
        -- 0.60.141 (D-O-154): the country that bears a non-HR cost line ('' = the task's country).
        ALTER TABLE exploration_costs ADD COLUMN country TEXT NOT NULL DEFAULT '';
    """),
    (9, """
        -- 0.60.142 (D-O-155): « Achat — délai fournisseur »: order burst, supplier lead time (no hours, no $), receipt.
        ALTER TABLE exploration_tasks ADD COLUMN kind TEXT NOT NULL DEFAULT '';
        ALTER TABLE exploration_tasks ADD COLUMN burst_weeks REAL;
        ALTER TABLE exploration_tasks ADD COLUMN lead_weeks REAL;
        ALTER TABLE exploration_tasks ADD COLUMN receipt_weeks REAL;
    """),
    (10, """
        -- 0.60.150 (D-O-159): ITB subsidy in US$, the rate of 1 US$ in the plan's currency, the share of each partner
        -- country {"CA": 60, "CH": 40} (percent).
        ALTER TABLE exploration_plans ADD COLUMN itb_usd REAL NOT NULL DEFAULT 0;
        ALTER TABLE exploration_plans ADD COLUMN usd_rate REAL NOT NULL DEFAULT 1.38;
        ALTER TABLE exploration_plans ADD COLUMN itb_split TEXT NOT NULL DEFAULT '{}';
    """),
]


def on_project_created(ctx, project_id):
    """Core hook (lot v0.5, D-B-012): the plan starts next Monday with a
    kick-off milestone named after the project."""
    name = ctx.conn.execute("SELECT name FROM projects WHERE id = ?", (project_id,)).fetchone()["name"]
    plan.set_start(ctx.conn, project_id, plan.next_monday())
    plan.insert(ctx, project_id, {"code": "J0", "phase": "Lancement", "title": "Lancement — " + name,
                                  "description": "Milestone de départ du plan d'exploration : remplacez ce plan en "
                                                 "important un fichier Excel (voir « Importer »).",
                                  "owner_id": None, "duration_weeks": 0, "start_date": None, "predecessors": "",
                                  "status": "todo", "progress": 0, "note": "", "country": "", "skill": "",
                                  "effort_hours": None}, 0)


def ensure_space(ctx, project_id):
    """Core hook (lot v0.34, D-B-134): a Space without a plan gets its start date and kick-off milestone."""
    if not ctx.conn.execute("SELECT 1 FROM exploration_plans WHERE project_id = ?", (project_id,)).fetchone() and \
            not ctx.conn.execute("SELECT 1 FROM exploration_tasks WHERE project_id = ?", (project_id,)).fetchone():
        on_project_created(ctx, project_id)


P = r"/api/exploration/p/(?P<pid>\d+)"

ROUTES = [
    ("GET", P + r"/plan", plan.api_plan, "user"),
    ("PUT", P + r"/plan", plan.api_set_start, "user"),
    ("PUT", P + r"/plan/order", plan.api_reorder, "user"),
    ("PUT", P + r"/plan/settings", plan.api_settings, "user"),  # 0.60.137: « Synthèse » panel  # D-A-041: edit mode
    ("POST", P + r"/tasks", plan.api_create, "user"),
    ("PATCH", P + r"/tasks/(?P<tid>\d+)", plan.api_update, "user"),
    ("DELETE", P + r"/tasks/(?P<tid>\d+)", plan.api_delete, "user"),
    ("GET", P + r"/people", people.api_list, "user"),  # 0.60.138 (D-O-151): assignee list
    ("POST", P + r"/people", people.api_create, "user"),
    ("PATCH", P + r"/people/(?P<aid>\d+)", people.api_update, "user"),
    ("DELETE", P + r"/people/(?P<aid>\d+)", people.api_delete, "user"),
    ("GET", P + r"/export\.xlsx", transfer.api_export_xlsx, "user"),
    ("GET", P + r"/export\.csv", transfer.api_export_csv, "user"),
    ("GET", P + r"/export\.pdf", gantt_pdf.api_export_pdf, "user"),  # 0.60.143 (D-O-156): the plan as a PDF (Tabloid)
    ("GET", P + r"/export\.html", standalone.api_export_html, "user"),  # 0.60.144 (D-O-157): the Gantt in one HTML file
    ("POST", P + r"/import", transfer.api_import, "user"),
]

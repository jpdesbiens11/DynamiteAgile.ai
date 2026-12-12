"""« Paquet IA » of a Space (0.60.144, D-O-157): the .zip written for the AI assistant.

  LISEZ-MOI_IA.md          the instructions (core/aipack_prompt.py): what the package holds, what to do, how to hand it back
  manifest.json            format, Space, date, author, the sections and pages chosen, the files
  codes.json               every code of the Space with its kind and its name: what a [[CODE]] link may cite, even outside the package
  data/<section>.json      one list per section ({"code": …, fields…}); data/_contexte.json: what they point to, read only
  data/sheets.json         the concept sheets ({"sheets": [...]}), their sketches and PDF in files/feuilles/
  pages/<code> <titre>.md  one page per file: a header (code, title, parent) then the page in Markdown
  files/PG-<n>/img-<id>.png  the images of the pages
  data/traductions_EN.json the English of the Space's texts (?en=new|all|none; core/aipack_i18n.py), data/a_traduire_EN.json
Nothing is sealed: the assistant edits these files and hands them back in a .zip of the same shape.
"""
import io
import json
import re
import zipfile

from . import APP_VERSION, audit, db, uploads, xref
from .errors import ApiError
from .files import RawFile

FMT = "dynamiteagile-aipack"
MAX_FILES_MB = 200  # the files of one package (sketches, PDF, images): beyond, the package goes without the rest


def slug(text, size=40):
    plain = re.sub(r"[^\w\- ]+", "", str(text or ""), flags=re.U).strip()
    return re.sub(r"\s+", " ", plain)[:size].strip() or "page"


def front(code, title, parent):
    lines = ["---", "code: " + code, "title: " + str(title or "").replace("\n", " "), "parent: " + (parent or ""), "---", ""]
    return "\n".join(lines)


def _query_keys(rt, counts, raw):
    keys = [k for k in str(raw or "").split(",") if k in counts]
    return keys or list(counts)


def _pages(rt, raw):
    """The pages chosen: all, or the listed ids with all their sub-pages."""
    recs = rt.records("pages")
    raw = str(raw or "all").strip()
    if raw == "all":
        return recs
    wanted = {int(x) for x in raw.split(",") if x.strip().isdigit()}
    children = {}
    for r in recs:
        children.setdefault(r["parent_id"], []).append(r["id"])
    todo, keep = list(wanted), set()
    while todo:
        pid = todo.pop()
        if pid not in keep:
            keep.add(pid)
            todo += children.get(pid, [])
    return [r for r in recs if r["id"] in keep]


def _sheets(ctx, pid, z, files, budget):
    """data/sheets.json and the sketches / PDF of every sheet; returns (number of sheets, bytes of files written)."""
    from modules.diamond import concept_round as R
    from modules.diamond import concept_sheets as S
    out, used = [], 0
    for s in S.rows(ctx.conn, pid):
        pic, pdf = R._files(ctx.conn, pid, s)
        item = dict({k: s.get(k) or "" for k in ("code", "title", "principle", "description", "pros", "cons", "questions", "badge",
                                                 "kind", "status")}, concept="CB-{}".format(s["concept_number"]), image="", pdf="")
        name = "{}_{}".format(s["code"], R._slug(s["title"]))
        for row, field, ext in ((pic, "image", None), (pdf, "pdf", "pdf")):
            if not row or not files:
                continue
            size = row.get("size") or 0
            if used + size > budget:
                continue
            path = "files/feuilles/{}.{}".format(name, ext or uploads.IMAGE_TYPES.get(row["mime"], ("bin",))[0])
            data = uploads.read(ctx.data_dir, row)
            z.writestr(path, data)
            used += len(data)
            item[field] = path
        out.append(item)
    z.writestr("data/sheets.json", json.dumps({"sheets": out}, ensure_ascii=False, indent=1))
    return len(out), used


def export(ctx, project, rt):
    from . import aipack, aipack_i18n, aipack_prompt
    from modules.diamond.rt import context, dump
    counts = aipack.available(rt)
    keys = _query_keys(rt, counts, ctx.query.get("sections"))
    files = str(ctx.query.get("files") or "1") != "0"
    mode = ctx.query.get("mode") if ctx.query.get("mode") in aipack_prompt.MODES else "complete"
    goal = str(ctx.query.get("goal") or "").strip()[:2000]
    if not keys:
        raise ApiError(400, "Rien à exporter : aucune section choisie. Correctif : cochez au moins une section.")
    data_keys = [k for k in keys if k not in ("pages", aipack.SHEETS)]
    doc = dump(rt, data_keys)
    buf = io.BytesIO()
    budget, used, page_list, sheets = MAX_FILES_MB * 1048576, 0, [], 0
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for key in data_keys:
            z.writestr("data/{}.json".format(key), json.dumps(doc[key], ensure_ascii=False, indent=1))
        ctx_doc = context(rt, data_keys)
        if ctx_doc:
            z.writestr("data/_contexte.json", json.dumps(ctx_doc, ensure_ascii=False, indent=1))
        if "pages" in keys:
            sec = rt.sections["pages"]
            by_key = {f.key: f for f in sec.fields}
            for rec in _pages(rt, ctx.query.get("pages")):
                code = sec.code(rec)
                parent = rt.code_of("pages", rec["parent_id"]) if rec["parent_id"] else ""
                body = by_key["body"].out(rt, rec)
                name = "pages/{} {}.md".format(code, slug(rec["title"]))
                z.writestr(name, front(code, rec["title"], parent) + body)
                page_list.append({"code": code, "title": rec["title"], "parent": parent, "file": name})
            for path, att_id in sorted((rt.temp.get("_page_files") or {}).items()) if files else []:
                row = ctx.conn.execute("SELECT * FROM attachments WHERE id = ? AND project_id = ?", (att_id, project["id"])).fetchone()
                if row and used + (row["size"] or 0) <= budget:
                    data = uploads.read(ctx.data_dir, dict(row))
                    z.writestr(path, data)
                    used += len(data)
        if aipack.SHEETS in keys:
            sheets, got = _sheets(ctx, project["id"], z, files, budget - used)
            used += got
        english = dict(aipack_i18n.export(ctx, project["id"], z, aipack_i18n.mode_of(ctx)), mode=aipack_i18n.mode_of(ctx))
        codes = {c: {"kind": v[0], "name": v[1]} for c, v in xref.index(ctx, project["id"], project["key"]).items()}
        z.writestr("codes.json", json.dumps(codes, ensure_ascii=False, indent=1))
        manifest = {"format": FMT, "version": 1, "app_version": APP_VERSION, "space": {"key": project["key"], "name": project["name"]},
                    "exported_at": db.utc_now(), "exported_by": ctx.user["display_name"], "mode": mode, "goal": goal,
                    "sections": {k: (len(page_list) if k == "pages" else sheets if k == aipack.SHEETS else len(doc[k])) for k in keys},
                    "pages": page_list, "files_bytes": used, "english": english}
        z.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=1))
        z.writestr("LISEZ-MOI_IA.md", aipack_prompt.build(rt, project, keys, manifest, mode, goal))
    audit.log_action(ctx.conn, ctx.user["id"], "aipack_export", "project", project["id"],
                     {"sections": keys, "pages": len(page_list), "files": used}, ctx.ip)
    stamp = db.utc_now()[:10]
    return RawFile(buf.getvalue(), "{}_paquet-IA_{}.zip".format(project["key"], stamp), "application/zip")

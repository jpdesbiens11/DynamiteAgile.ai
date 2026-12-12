"""Paquet IA d'un Space (0.60.144, D-O-157): the Dynamite pages, in Markdown.

A page travels as pages/<code> <titre>.md: a short header (code, titre, parent) then its body in Markdown (core/aipack_mdout.py
writes it, core/aipack_md.py reads it back; the pair is stable, so an untouched page comes back « Identique »). Its code is PG-<id>
(its id, kept for ever); a new page has no code or a « +PG1 » that other pages may take as parent or cite. Its images travel in
files/PG-<id>/img-<attachment>.<ext>: an image of the Space keeps its attachment, a new file of the package is stored with the page.
The page is written by Dynamite's own routes: a new version (the history keeps every earlier one), never an overwrite in place.
"""
import json
import re

from core import aipack_md, aipack_mdout, uploads
from core.aipack_sections import space_key
from core.errors import ApiError
from modules.diamond.rt import Field, Section

MODULE = "dynamite"
MAX_IMAGE_MB = 10
IMG = re.compile(r"(?:^|/)img-(\d+)\.[a-z]{3,4}$", re.I)
PLUS = "ZZPLUSZZ"  # a « +… » code while the Markdown is checked (no item exists yet): kept as a link


def _items(rt):
    rows = rt.ctx.conn.execute(
        "SELECT p.id, p.parent_id, p.title, p.position, p.current_version, v.body FROM dynamite_pages p "
        "JOIN dynamite_versions v ON v.page_id = p.id AND v.version = p.current_version "
        "WHERE p.project_id = ? ORDER BY p.parent_id IS NOT NULL, p.parent_id, p.position, p.id", (rt.pid,)).fetchall()
    return [dict(r) for r in rows]


def _images(rt):
    """{attachment id: mime} of the Space's page images."""
    if "_page_mimes" not in rt.temp:
        rt.temp["_page_mimes"] = {r["id"]: r["mime"] for r in rt.ctx.conn.execute(
            "SELECT id, mime FROM attachments WHERE project_id = ? AND module = ?", (rt.pid, MODULE))}
    return rt.temp["_page_mimes"]


def image_path(rt, code, att_id):
    mime = _images(rt).get(att_id)
    if not mime:
        return ""
    path = "files/{}/img-{}.{}".format(code, att_id, uploads.IMAGE_TYPES.get(mime, ("bin",))[0])
    rt.temp.setdefault("_page_files", {})[path] = att_id  # the package writes these files
    return path


def _out(rt, rec):
    code = "PG-{}".format(rec["id"])
    body = json.loads(rec["body"] or "{}")
    return aipack_mdout.render(body, space_key(rt), image=lambda node: image_path(rt, code, node.get("id")))


def _check(rt, value, temps):
    """The Markdown as the platform writes it back (an equivalent spelling compares « Identique »)."""
    text = str(value or "")
    if len(text) > 400000:
        return None, "body : page trop longue ({} caractères ; 400 000 au plus). Correctif : découpez-la en sous-pages.".format(len(text))
    key = space_key(rt)
    body, _codes = aipack_md.parse(text, key, resolve=lambda c: c.replace("+", PLUS, 1) if c.startswith("+") else c,
                                   image=lambda src, alt: {"type": "image", "id": 0, "alt": alt, "src": src})
    md = aipack_mdout.render(body, key, image=lambda node: node.get("src") or "")
    return md.replace(PLUS, "+"), ""


def _store(rt, src):
    """The attachment id of an image of the Markdown: one of the Space (img-<id>), or a file of the package, stored now."""
    m = IMG.search(src)
    if m and int(m.group(1)) in _images(rt):
        return int(m.group(1))
    got = (rt.temp.get("_files") or {}).get(src.lstrip("./"))
    if not got or rt.temp.get("_dry"):
        return None if not got else -1
    data, mime = got
    rt.ctx.upload = uploads.Upload(data, mime, src.rsplit("/", 1)[-1])
    row = uploads.store_image(rt.ctx, rt.pid, MODULE, MAX_IMAGE_MB * 1048576)
    _images(rt)[row["id"]] = row["mime"]
    return row["id"]


def to_body(rt, md):
    from core import aipack_links

    def image(src, alt):
        att = _store(rt, src)
        if att and att > 0:
            return {"type": "image", "id": att, "alt": (alt or "")[:200]}
        what = "Image en attente d'import : " if att == -1 else "Image absente du paquet : "
        return {"type": "paragraph", "content": [{"type": "text", "text": what + (alt or src), "marks": ["italic"]}]}
    body, _codes = aipack_md.parse(md, space_key(rt), resolve=lambda c: aipack_links.real_code(rt, c), image=image)
    return body


def _parent_check(rt, value, temps):
    value = str(value or "").strip()
    if value and value not in rt.codes("pages") and value not in temps.get("pages", set()):
        return None, "parent : « {} » n'est pas une page du Space ni du paquet.".format(value)
    return value, ""


def _create(rt, body):
    return rt.call("POST", "/api/dynamite/p/{}/pages".format(rt.pid),
                   {"title": body.get("title") or "Sans titre", "parent_id": body.get("parent_id"),
                    "body": body.get("body") or {"type": "doc", "content": []}})["id"]


def _update(rt, item_id, body):
    base = "/api/dynamite/p/{}/pages/{}".format(rt.pid, item_id)
    page = rt.ctx.conn.execute("SELECT p.title, p.parent_id, p.current_version, v.body FROM dynamite_pages p JOIN dynamite_versions v "
                               "ON v.page_id = p.id AND v.version = p.current_version WHERE p.id = ?", (item_id,)).fetchone()
    if "parent_id" in body and body["parent_id"] != page["parent_id"]:
        rt.call("PATCH", base + "/move", {"parent_id": body["parent_id"]})
    if "title" in body or "body" in body:
        rt.call("PUT", base, {"title": body.get("title") or page["title"], "base_version": page["current_version"],
                              "body": body["body"] if "body" in body else json.loads(page["body"]),
                              "note": "Paquet IA"})


def _remove(rt, item_id):
    raise ApiError(409, "Une page ne quitte pas le Space par un paquet IA.")


PAGES = Section(
    "pages", "Pages (Dynamite)", ["dynamite"], order=900, table="dynamite_pages",
    items=_items, code=lambda r: "PG-{}".format(r["id"]), create=_create, update=_update,
    guide="Une page du wiki, en Markdown. Son code est PG-<n> ; une nouvelle page n'a pas de code, ou « +PG1 » si une autre page la "
          "prend pour parent ou la cite.",
    fields=[
        Field("title", note="titre de la page"),
        Field("parent", src="parent_id", api="parent_id", kind="ref", ref="pages", check=_parent_check, note="code de la page parente, ou vide"),
        Field("body", out=_out, check=_check, to_api=to_body, note="le texte de la page en Markdown ; [[CODE]] pour un lien"),
    ])

SECTIONS = [PAGES]

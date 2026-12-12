"""Paquet IA (0.60.144, D-O-157): what the AI hands back, read into one pack -- before any preview or write.

read(ctx, key) -> {"doc": {section: [items]}, "sheets": [(name, json bytes)], "cards": [concept cards of .md files],
                   "files": {path: (bytes, mime)}, "i18n": {French: English}, "warnings": [...]}

The answer may be a .zip with any mix of
  - data/<section>.json (lists), or one JSON object {"tests": [...], "pages": [...], "sheets": [...], "traductions": {...}};
  - wiki pages: pages/*.md (Markdown with its header), *.docx (Word: headings, lists, tables, pictures) or *.html, at any depth:
    a sub-folder holds the sub-pages of the page whose code (or name) it bears; data/pages.json may give their parent / title;
  - concept sheets: data/sheets.json, cards in .md (« ## CB-3.2 — … »), and pictures / PDF named by their code (CB-3.2_croquis.png);
  - the pictures and PDF (PNG, JPEG, GIF, WebP, PDF) the pages and sheets use;
  - the English of the texts (traductions_EN.json: {"texte français": "English text"}) for the FR | EN switch;
  - a .txt / .md holding the JSON block of the answer.
Any other file is left aside with its name in the warnings. Or the answer is that JSON object alone (pasted, or a .json).
"""
import io
import json
import posixpath
import re
import zipfile
import zlib

from . import uploads
from .errors import ApiError

MAX_ENTRIES, MAX_TOTAL_MB, MAX_FILE_MB = 3000, 400, 60
MAX_TEXT = 8 * 1048576
FRONT = re.compile(r"\A---\s*\n(.*?)\n---\s*\n?", re.S)
CODE_HEAD = re.compile(r"^(\+?[A-Z]{1,4}-\d+|\+[\w.\-]+)(?:\s+(.*))?$")
CARD = re.compile(r"^##\s*CB-\d+\.\d+\b", re.M)
SHEET_FILE = re.compile(r"^CB-\d+(\.\d+)?", re.I)
IMG_MD = re.compile(r"!\[([^\]\n]*)\]\(([^)\s]+)\)")
PDF = "application/pdf"
META = {"manifest.json", "codes.json", "_contexte.json", "a_traduire_en.json"}
I18N_KEYS = ("traductions", "translations", "i18n", "traduction", "translation", "en")
I18N_NAME = re.compile(r"(tradu|transl|i18n)", re.I)
PAGE_TEXT = (".md", ".markdown", ".txt")
PAGE_RICH = (".docx", ".html", ".htm")


def _json(name, body, warnings):
    try:
        return json.loads(body.decode("utf-8-sig", "replace") if isinstance(body, bytes) else body)
    except ValueError as err:
        warnings.append("« {} » illisible ({}) : laissé de côté.".format(name, str(err)[:80]))
        return None


def _stem(path):
    return path.rsplit("/", 1)[-1].rsplit(".", 1)[0].strip()


def _head(stem):
    """(code, title) of a file or folder name: « PG-12 Titre » → (PG-12, Titre); « +PG1 Titre » → (+PG1, Titre); else ("", stem)."""
    m = CODE_HEAD.match(stem)
    if m and (m.group(1).upper().startswith("PG-") or m.group(1).startswith("+")):
        return m.group(1), (m.group(2) or "").strip()
    return "", stem


def page_file(name, text):
    """{code, title, parent, body} of a Markdown page: its header, else its file name (« PG-12 Titre.md », « Titre.md »)."""
    meta, body = {}, text
    m = FRONT.match(text)
    if m:
        for line in m.group(1).split("\n"):
            k, _, v = line.partition(":")
            if k.strip() in ("code", "title", "parent"):
                meta[k.strip()] = v.strip().strip('"')
        body = text[m.end():]
    code, title = _head(_stem(name))
    meta.setdefault("code", code)
    first = re.match(r"\s*#\s+(.+)", body)
    if not meta.get("title"):  # no header: the first heading of the page (shown once, as its title), else its file name
        meta["title"] = (first.group(1) if first and not m else title or _stem(name)).strip()[:200] or "Sans titre"
        body = _no_title(body, meta["title"]) if not m else body
    item = {"code": meta["code"], "title": meta["title"], "body": body, "_path": name}
    if "parent" in meta:
        item["parent"] = meta["parent"]
    return item


def _i18n(data):
    """{French: English} of a translations object (only text pairs), else None."""
    if isinstance(data, dict) and data and all(isinstance(k, str) and isinstance(v, str) for k, v in data.items()):
        return data
    if isinstance(data, list) and data and all(isinstance(x, dict) and isinstance(x.get("fr"), str) for x in data):
        return {x["fr"]: str(x.get("en") or "") for x in data}
    return None


def _merge(pack, data, where):
    if not isinstance(data, dict):
        pack["warnings"].append("« {} » : un objet {{\"section\": [...]}} est attendu ; laissé de côté.".format(where))
        return
    for key, items in data.items():
        pairs = _i18n(items) if key.lower() in I18N_KEYS else None
        if pairs is not None:
            pack["i18n"].update(pairs)
        elif key == "sheets" and isinstance(items, list):
            pack["sheets"].append((where, json.dumps({"sheets": items}).encode("utf-8")))
        elif isinstance(items, list):
            pack["doc"].setdefault(key, []).extend(items)


def _empty():
    return {"doc": {}, "sheets": [], "cards": [], "files": {}, "i18n": {}, "warnings": []}


# ---------------------------------------------------------------- the .zip

def _entries(data):
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise ApiError(415, "Ce fichier n'est pas un .zip lisible. Correctif : rendez le paquet de l'assistant tel quel, ou collez son bloc JSON.")
    infos = [i for i in z.infolist() if not i.is_dir() and not i.filename.startswith("__MACOSX")]
    if len(infos) > MAX_ENTRIES:
        raise ApiError(413, "{} fichiers dans le .zip ; {} au plus.".format(len(infos), MAX_ENTRIES))
    if sum(i.file_size for i in infos) > MAX_TOTAL_MB * 1048576:
        raise ApiError(413, "Le .zip décompressé dépasse {} Mo. Correctif : rendez les fichiers en deux paquets.".format(MAX_TOTAL_MB))
    root = _root(infos)
    out, warnings = [], []
    for info in infos:
        path = info.filename.replace("\\", "/")[len(root):].lstrip("/")
        base = path.rsplit("/", 1)[-1]
        if not base or base.startswith((".", "~$")) or ".." in path.split("/"):
            continue
        if info.file_size > MAX_FILE_MB * 1048576:
            warnings.append("« {} » dépasse {} Mo : laissé de côté.".format(path, MAX_FILE_MB))
            continue
        try:
            out.append((path, z.read(info)))
        except (zipfile.BadZipFile, zlib.error, EOFError, RuntimeError, NotImplementedError):
            warnings.append("« {} » illisible dans le .zip (chiffré ou abîmé) : laissé de côté.".format(path))
    return out, warnings


def _root(infos):
    """A package zipped with its folder (« EQP_paquet-IA/data/… »): that folder is left out of the paths."""
    names = [i.filename.replace("\\", "/") for i in infos]
    first = {n.split("/", 1)[0] for n in names if "/" in n}
    if len(first) == 1 and all("/" in n for n in names) and not first & {"data", "pages", "files"}:
        return next(iter(first)) + "/"
    return ""


def read_zip(data, key):
    from modules.diamond.concept_cards import parse_cards
    from . import aipack_docx, aipack_html
    entries, warnings = _entries(data)
    pack = _empty()
    pack["warnings"] += warnings
    pages, left = [], []
    for path, body in entries:  # the pictures and PDF first: the pages point to them
        mime = uploads.sniff_image(body) or (PDF if body[:5] == b"%PDF-" else None)
        if mime:
            pack["files"][path] = (body, mime)
    for path, body in entries:
        low = path.rsplit("/", 1)[-1].lower()
        ext = "." + low.rsplit(".", 1)[-1] if "." in low else ""
        if path in pack["files"] or low in META:
            continue
        if low.startswith(("lisez-moi", "readme", "read-me", "lisezmoi")):
            continue
        if ext == ".json":
            got = _json(path, body, pack["warnings"])
            pairs = _i18n(got)
            if got is None:
                continue
            if pairs is not None and (isinstance(got, dict) or I18N_NAME.search(low)):  # text pairs only: the English
                pack["i18n"].update(pairs)
            elif isinstance(got, list) and low == "sheets.json":
                pack["sheets"].append((path, json.dumps({"sheets": got}).encode("utf-8")))
            elif isinstance(got, list) and path.startswith("data/"):
                pack["doc"].setdefault(low[:-5], []).extend(got)
            else:
                _merge(pack, got, path)
        elif ext in PAGE_TEXT:
            text = body.decode("utf-8-sig", "replace")
            if CARD.search(text):  # concept cards (« ## CB-3.2 — … »), not a page
                pack["cards"] += parse_cards(text)
            elif "/" not in path and _answer_in(text, pack):
                continue
            elif path.startswith(("data/", "files/")):
                left.append(path)
            else:
                pages.append(page_file(path, text))
        elif ext in PAGE_RICH:
            pages.append(_rich(path, body, ext, key, pack, aipack_docx, aipack_html))
        else:
            left.append(path)
    pages = [p for p in pages if p]
    _tree(pages, pack)
    pack["doc"]["pages"] = _meta(pack["doc"].get("pages") or [], pages)
    if not pack["doc"]["pages"]:
        pack["doc"].pop("pages")
    if left:
        pack["warnings"].append("Laissé de côté (ni page, ni donnée, ni image, ni PDF) : {}{}. Correctif : une page en .md, .docx ou "
                                ".html ; une image en PNG, JPEG, GIF ou WebP ; un document en PDF.".format(
                                    ", ".join(left[:8]), " …" if len(left) > 8 else ""))
    return pack


def _answer_in(text, pack):
    """A .txt / .md at the root that holds the JSON answer: read as such."""
    if "```json" not in text and not text.lstrip().startswith("{"):
        return False
    try:
        got = read_text(text)
    except ApiError:
        return False
    for k in ("doc", "sheets", "i18n"):
        if k == "doc":
            for sec, items in got["doc"].items():
                pack["doc"].setdefault(sec, []).extend(items)
        elif k == "sheets":
            pack["sheets"] += got["sheets"]
        else:
            pack["i18n"].update(got["i18n"])
    return True


def _rich(path, body, ext, key, pack, docx, html):
    code, title = _head(_stem(path))
    folder = "files/pages/" + re.sub(r"[^\w.\-+]+", "_", _stem(path))[:60]
    try:
        if ext == ".docx":
            got_title, md, images = docx.read(body, key, folder)
        else:
            got_title, md, images = html.read(body.decode("utf-8-sig", "replace"), key, folder, pack["files"],
                                              posixpath.dirname(path))
    except ApiError as err:
        pack["warnings"].append("« {} » : {}".format(path, err.message))
        return None
    pack["files"].update(images)
    return {"code": code, "title": (title if code else got_title or title or "Sans titre")[:200], "body": _no_title(md, got_title),
            "_path": path}


def _no_title(md, title):
    """The page shows its title: a first heading that repeats it is left out of the body."""
    m = re.match(r"\s*#{1,3}\s+(.+?)\s*(\n|$)", md)
    if m and title and m.group(1).strip() == str(title).strip():
        return md[m.end():].lstrip("\n")
    return md


def _tree(pages, pack):
    """Sub-folders are sub-pages; the pictures of a Markdown page are found next to it."""
    by_stem = {}
    for p in pages:
        stem = p["_path"].rsplit(".", 1)[0]
        by_stem[stem] = p
    n = 0
    for p in pages:
        folder = posixpath.dirname(p["_path"])
        if folder and "parent" not in p:
            owner = by_stem.get(folder)
            code, _title = _head(folder.rsplit("/", 1)[-1])
            if owner is not None and owner is not p:
                if not owner["code"]:
                    n += 1
                    owner["code"] = "+DOSSIER{}".format(n)
                p["parent"] = owner["code"]
            elif code:
                p["parent"] = code
        p["body"] = IMG_MD.sub(lambda m: _near(m, folder, pack["files"]), p["body"])


def _near(m, folder, files):
    src = m.group(2)
    if src in files or src.startswith(("http://", "https://")):
        return m.group(0)
    path = posixpath.normpath(posixpath.join(folder, src)).lstrip("./")
    return "![{}]({})".format(m.group(1), path) if path in files else m.group(0)


def _meta(listed, pages):
    """data/pages.json items that only give a parent / title to a page file (same code) go onto it."""
    files = {p["code"]: p for p in pages if p["code"]}
    out = []
    for item in listed:
        code = str(item.get("code") or "") if isinstance(item, dict) else ""
        if code in files and not item.get("body"):
            files[code].update({k: item[k] for k in ("parent", "title") if item.get(k)})
            continue
        out.append(item)
    return out + [{k: v for k, v in p.items() if not k.startswith("_")} for p in pages]


# ---------------------------------------------------------------- pasted text

def read_text(text):
    """The answer pasted (or a .json): its last JSON object."""
    text = str(text or "").lstrip("﻿")
    if not text.strip():
        raise ApiError(400, "Réponse vide. Correctif : déposez le .zip rendu par l'assistant, ou collez son bloc JSON.")
    if len(text) > MAX_TEXT:
        raise ApiError(413, "Texte trop long ({} caractères au plus).".format(MAX_TEXT))
    blocks = re.findall(r"```(?:json)?[ \t]*\n(.*?)```", text, re.S)
    for body in reversed(blocks) if blocks else [text]:
        start, end = body.find("{"), body.rfind("}")
        if 0 <= start < end:
            try:
                data = json.loads(body[start:end + 1])
            except ValueError:
                continue
            if isinstance(data, dict):
                pack = _empty()
                _merge(pack, data, "reponse.json")
                return pack
    raise ApiError(400, "Aucun objet JSON lu. Correctif : la réponse doit contenir un bloc ```json { \"tests\": [...], ... } ```, ou "
                        "déposez le .zip.")


def _is_docx(data):
    try:
        names = set(zipfile.ZipFile(io.BytesIO(data)).namelist())
    except zipfile.BadZipFile:
        return False
    return "word/document.xml" in names and "[Content_Types].xml" in names


def read(ctx, key):
    data = getattr(getattr(ctx, "upload", None), "data", b"") or b""
    if not data:
        raise ApiError(400, "Aucun fichier reçu. Correctif : déposez le .zip rendu par l'assistant IA, ou collez sa réponse.")
    if data[:2] == b"PK":
        if _is_docx(data):
            from . import aipack_docx  # one Word page alone
            title, md, images = aipack_docx.read(data, key, "files/pages/page")
            name = getattr(ctx.upload, "filename", "") or "page.docx"
            code, stem_title = _head(_stem(name))
            pack = _empty()
            pack["files"].update(images)
            pack["doc"]["pages"] = [{"code": code, "title": (stem_title if code else title or stem_title)[:200] or "Sans titre", "body": md}]
            return pack
        return read_zip(data, key)
    return read_text(data.decode("utf-8-sig", "replace"))

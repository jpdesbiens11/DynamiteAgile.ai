"""Paquet IA d'un Space (0.60.144, D-O-157): the [[CODE]] links that an AI scatters from artefact to artefact.

In any free text of the package (a test's objective, a requirement's rationale, a DFMEA cell, a ticket's description, a page) an
artefact of the Space is cited by its code between double brackets: [[TST-ELE-12]], [[F12]], [[EQP-14]], [[PG-7|la procédure]].
The screens make them clickable (static/js/tools/xref.js → #/xref/<KEY>/<CODE>, core/xref.py). A « +… » temporary code of an
item created by the same package becomes its real code once the item exists: the lines that still cite one are written again at
the end of the import (rewrite()), when every item of the package has its code.
"""
import re

LINK = re.compile(r"(?<!\\)\[\[(?:([a-z_]+):)?([+\w.\-]{1,40})(\|[^\]\n]*)?\]\]")


def real_code(rt, code):
    """The code of the item created under a « +… » temporary code; the code itself otherwise (or while it is not created)."""
    if not str(code).startswith("+"):
        return code
    for key, codes in list(rt._codes.items()):
        if code in codes:
            sec = rt.sections[key]
            for rec in sec.items(rt):
                if rec["id"] == codes[code]:
                    return sec.code(rec)
    return code


def resolve_text(rt, text):
    if not isinstance(text, str) or "[[+" not in text:
        return text
    return LINK.sub(lambda m: "[[{}{}{}]]".format(m.group(1) + ":" if m.group(1) else "", real_code(rt, m.group(2)),
                                                 m.group(3) or ""), text)


def codes_in(value):
    """The codes cited by [[…]] in a value (text, or a list of texts)."""
    if isinstance(value, list):
        return [c for v in value for c in codes_in(v)]
    return [m.group(2) for m in LINK.finditer(value)] if isinstance(value, str) and "[[" in value else []


def unknown(rt, doc, known):
    """{code: [where]} of the [[CODE]] links of a document that name nothing: neither the Space (known) nor the package."""
    fresh = set()
    for key, items in doc.items():
        if key in rt.sections and isinstance(items, list):
            fresh |= {str(it.get("code") or "").strip() for it in items if isinstance(it, dict)}
    out = {}
    for key, items in doc.items():
        if key not in rt.sections or not isinstance(items, list):
            continue
        for it in items:
            if not isinstance(it, dict):
                continue
            for value in it.values():
                for code in codes_in(value):
                    if code not in known and code not in fresh:
                        out.setdefault(code, []).append("{} {}".format(rt.sections[key].label, it.get("code") or "(nouveau)"))
    return out


def pending(entries, skip):
    """The written lines that cite a « +… » code: they are written once more at the end."""
    return [e for e in entries if e["kind"] in ("new", "update") and e["id"] not in skip
            and any("[[+" in str(v) for v in e["_values"].values())]


def rewrite(rt, lines):
    """Writes again the fields that cite a « +… » code, now that every item of the package exists."""
    from modules.diamond import rt as engine
    for e in lines:
        sec = rt.sections[e["section"]]
        item_id = e["_item"] or rt.codes(sec.key).get(e["code"] or "+{}:{}".format(sec.key, e["n"]))
        if item_id is None:
            continue
        values = {k: v for k, v in e["_values"].items() if "[[+" in str(v)}
        rec = next((r for r in sec.items(rt) if r["id"] == item_id), None)  # fresh: the cache keeps the « +… » codes
        # a field still holding « [[+… » was written before that item existed; the others were resolved at their first write
        fields = [f for f in sec.fields if f.key in values and not f.setter
                  and (rec is None or "[[+" in str(engine._out_value(rt, f, rec)))]
        plain = {f.api: engine._api_value(rt, f, values[f.key]) for f in fields}
        if not plain:
            continue
        if callable(sec.update):
            sec.update(rt, item_id, plain)
        elif sec.update:
            rt.call("PATCH", engine._path(sec.update, item_id), plain)

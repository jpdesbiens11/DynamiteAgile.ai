"""Paquet IA (0.60.144, D-O-157): the English of a Space's content travels with the package, for the FR | EN switch.

Export (?en=new|all|none, default new):
  data/traductions_EN.json   the Space's dictionary {texte français: English text} (core/space_i18n.py, D-O-120)
  data/a_traduire_EN.json    with en=all: the French texts of the Space that nothing translates yet (2 500 at most)
The instructions ask the assistant to give, in data/traductions_EN.json, the English of every French text it writes (and, with
en=all, of the texts to translate): when the team switches to EN, what the AI created reads in English too.
Import: the pairs of the answer (traductions_EN.json, or "traductions" in the JSON block) → two lines of the preview: the new
translations (ticked) and the changed ones (unticked, as every change); written by the Space's own route (PUT …/i18n, the
administrators and the project Admin of the Space), after the items, in the same transaction.
"""
import copy
import json

from . import permissions, space_i18n
from .errors import ApiError

FILE = "data/traductions_EN.json"
TODO = "data/a_traduire_EN.json"
MODES = ("new", "all", "none")
LABEL = "Anglais du contenu (bascule FR | EN)"
REASON = ("Réservé aux administrateurs et à l'Admin du projet de ce Space (comme la traduction dans la fiche du Space). "
          "Correctif : demandez-leur d'importer ce paquet, ou importez les traductions plus tard.")


def mode_of(ctx):
    raw = str(ctx.query.get("en") or "new")
    return raw if raw in MODES else "new"


def export(ctx, pid, z, mode):
    """Writes the dictionary (and the texts to translate); returns {pairs, todo} for the manifest."""
    if mode == "none":
        return {"pairs": 0, "todo": 0}
    pairs = space_i18n.pairs_for(ctx.conn, [pid])
    z.writestr(FILE, json.dumps(pairs, ensure_ascii=False, indent=1, sort_keys=True))
    todo = []
    if mode == "all":
        have = set(pairs) | space_i18n._static_known()
        todo = sorted(t for t in space_i18n.space_texts(ctx.conn, pid) if t not in have)[:space_i18n.MAX_EXPORT]
        z.writestr(TODO, json.dumps(todo, ensure_ascii=False, indent=1))
    return {"pairs": len(pairs), "todo": len(todo)}


def plan(ctx, pid, wanted):
    """(preview lines, added, changed) of the English handed back."""
    if not wanted:
        return [], {}, {}
    try:
        clean = space_i18n._clean(wanted)
    except ApiError as err:
        return [_line("i18n:new", "refused", "Traductions illisibles", reason=err.message)], {}, {}
    have = space_i18n.pairs_for(ctx.conn, [pid])
    added = {fr: en for fr, en in clean.items() if en and fr not in have}
    changed = {fr: en for fr, en in clean.items() if en and fr in have and have[fr] != en}
    same = sum(1 for fr, en in clean.items() if en and have.get(fr) == en)
    manager = permissions.is_project_manager(ctx.conn, ctx.user, pid)
    lines = []
    if added:
        lines.append(_line("i18n:new", "new" if manager else "refused", "{} texte(s) traduit(s) en anglais".format(len(added)),
                           [[fr[:120], "", en[:300]] for fr, en in list(added.items())[:12]], "" if manager else REASON))
    if changed:
        lines.append(_line("i18n:changed", "update" if manager else "refused",
                           "{} traduction(s) anglaise(s) corrigée(s)".format(len(changed)),
                           [[fr[:120], have[fr][:300], en[:300]] for fr, en in list(changed.items())[:12]], "" if manager else REASON))
    if same:
        lines.append(_line("i18n:same", "same", "{} traduction(s) déjà dans le Space".format(same)))
    return lines, added, changed


def _line(lid, kind, label, changes=None, reason=""):
    names = {"new": "Nouveau", "update": "Modifié", "same": "Identique", "refused": "Refusé"}
    return {"id": lid, "code": "FR → EN", "label": label, "kind": kind, "kind_label": names[kind], "reason": reason,
            "changes": changes or [], "default": kind == "new"}


def apply(ctx, pid, added, changed, skip, forced):
    """Writes the ticked lines by the Space's own route; returns the number of pairs written."""
    pairs = dict(added) if added and "i18n:new" not in skip else {}
    if changed and "i18n:changed" in forced:
        pairs.update(changed)
    if not pairs:
        return 0
    child = copy.copy(ctx)
    child.params, child.body = {"project_id": str(pid)}, {"pairs": pairs, "mode": "merge"}
    out = space_i18n.api_put(child)
    return out["added"] + out["changed"]

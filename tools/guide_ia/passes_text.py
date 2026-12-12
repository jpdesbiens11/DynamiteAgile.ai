"""Texts the AI agent adds to the Rover in the guide's passes (tools/guide_ia/passes.py), in French and English.

The source texts already have their English in the Rover dictionary of the platform (static/i18n/demo_en_*.json); what the agent
writes on top -- the « Vérifié par [[TST-…]] » of a requirement, the links of a page, the review of pass 5 -- carries its own.
"""
import re

WORD_PAGE = "Validation Report et décision"  # pass 4 gives this page back as a Word document


def verified(fr, en, refs):
    """A requirement's acceptance criteria with the links to the tests that verify it."""
    links = ", ".join("[[{}]]".format(r.strip()) for r in refs.split(",") if r.strip())
    return ((fr + " " if fr else "") + "Vérifié par {}.".format(links), (en + " " if en else "") + "Verified by {}.".format(links))


def page_links(title, source):
    """The line of [[CODE]] links the agent adds to some pages (source codes: the mapper turns them into the Space's codes)."""
    tests = [t["code"] for t in source.get("tests", [])]
    second = [f["code"] for f in source.get("functions", []) if f.get("level") == 2]
    if title == "Test Plan de validation":
        return ("**Essais du plan :** " + " · ".join("[[{}]]".format(c) for c in tests),
                "**Tests of the plan:** " + " · ".join("[[{}]]".format(c) for c in tests))
    if title == "Architecture et structure fonctionnelle":
        return ("**Fonctions secondaires de l'arbre :** " + " · ".join("[[{}]]".format(c) for c in second),
                "**Secondary functions of the tree:** " + " · ".join("[[{}]]".format(c) for c in second))
    if title == "Power budget et autonomie":
        elec = [c for c in tests if c.startswith("TST-ELE")]
        return ("**Essais qui le prouvent :** " + " · ".join("[[{}]]".format(c) for c in elec),
                "**Tests that prove it:** " + " · ".join("[[{}]]".format(c) for c in elec))
    return None


def md_texts(body):
    """The pieces of a Markdown body the page shows as separate texts (cells, bold runs, list items, link-free parts)."""
    out = []
    for line in body.splitlines():
        line = re.sub(r"^\s*(?:[>#]+|[-*]|\d+\.)\s*", "", line.strip()).replace("[!NOTE]", "").replace("[!IMPORTANT]", "")
        for cell in line.strip("|").split("|"):
            for piece in re.split(r"\*\*|\[\[[^\]]*\]\]|`", cell):
                piece = piece.strip(" ·:—")
                if len(piece) > 1:
                    out.append(piece.strip())
            out.append(cell.strip())
    return out


def pairs(texts, en, extra):
    out = {t: en[t] for t in texts if isinstance(t, str) and t in en and en[t] != t}
    out.update(extra or {})
    return out


NEW_TEST = {
    "code": "TST-FUN-90", "title": "Arrêt d'urgence depuis l'application — 50 essais", "subject": "func", "category": "custom",
    "status": "Draft", "level": "Product", "method": "T",
    "objective": "Vérifier que le bouton Stop de l'application immobilise le Rover, à toutes les vitesses et à 10 m du Wi-Fi.",
    "acceptance": "Arrêt complet en moins de 0,5 s dans 50 essais sur 50 ; aucune reprise sans nouvel ordre. Voir [[TST-FUN-01]].",
    "means": "Parcours A, téléphone à 2 m et à 10 m, caméra à 120 i/s, chronomètre.",
}
NEW_TEST_EN = {
    "Arrêt d'urgence depuis l'application — 50 essais": "Emergency stop from the app — 50 runs",
    NEW_TEST["objective"]: "Check that the app's Stop button brings the Rover to a halt, at every speed and 10 m from the Wi-Fi.",
    NEW_TEST["acceptance"]: "Full stop in under 0.5 s in 50 runs out of 50; no restart without a new command. See [[TST-FUN-01]].",
    NEW_TEST["means"]: "Course A, phone at 2 m and at 10 m, 120 fps camera, stopwatch.",
}
REVIEW = [  # (section, which item, field, French added, English added)
    ("tests", lambda it: it["code"] == "TST-FUN-01", "acceptance", " Journal des sensors archivé avec chaque essai.",
     " Sensor log archived with each run."),
    ("requirements", lambda it: it.get("kind") == "requirement", "rationale", " Confirmé par l'essai de MVP 2.",
     " Confirmed by the MVP 2 test."),
    ("dfmea", lambda it: True, "action", " Rejouer [[TST-FUN-90]] après chaque modification du firmware.",
     " Replay [[TST-FUN-90]] after every firmware change."),
]


def review(files, en):
    """Pass 5: the agent's review of the whole Space -- one new test and three precise changes; returns their English."""
    extra = {}
    for sec, pick, field, fr_add, en_add in REVIEW:
        item = next(it for it in files["data/{}.json".format(sec)] if pick(it))
        old = item.get(field) or ""
        item[field] = old + fr_add
        extra[item[field]] = (en.get(old, old) if old else "") + en_add
    files["data/tests.json"].append(dict(NEW_TEST))
    extra.update(NEW_TEST_EN)
    return extra

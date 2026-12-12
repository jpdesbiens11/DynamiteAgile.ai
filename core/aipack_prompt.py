"""« Paquet IA » of a Space (0.60.144, D-O-157): LISEZ-MOI_IA.md, the instructions the assistant reads first.

The same document whatever the assistant (Claude, ChatGPT, Gemini, a local model): what the package holds, the task, the codes and
the [[CODE]] links, and the one shape of the answer -- a .zip of the same structure, or one JSON block for an assistant that cannot
hand back a file.
"""
from .terms import RULE_FR

MODES = {
    "complete": "COMPLÉTER : servez-vous de ce qui est là comme inspiration et ajoutez ce qui manque (nouveaux éléments). Ne "
                "modifiez un élément existant que s'il contient une erreur manifeste ; dites-le dans votre liste de changements.",
    "review": "RÉVISER ET COMPLÉTER : corrigez ce qui ne tient pas (méthode, cohérence entre sections, formulation, chiffres) et "
              "ajoutez ce qui manque. Chaque modification d'un élément existant arrive décochée : l'équipe la coche si elle l'accepte.",
}

LINKS = """**Liens d'artéfact à artéfact (important)**
Dans tout texte libre (objectif d'un essai, rationale d'un requirement, cellule du DFMEA, description d'un ticket, page), citez un
artéfact du Space par son code entre doubles crochets : `[[TST-ELE-12]]`, `[[F12]]`, `[[{key}-14]]`, `[[PG-7]]`, `[[CB-4.2]]`,
`[[R-3]]`, `[[D-118]]`, `[[C-14]]`. Pour un autre texte affiché : `[[TST-ELE-12|l'essai de vibration]]`. La plateforme en fait un lien
cliquable vers la fiche. Un élément nouveau de votre réponse se cite par son code temporaire : `[[+F1]]`, `[[+PG2]]` (le lien prend
son vrai code à l'import). `codes.json` liste tous les codes du Space, même ceux qui ne sont pas dans le paquet.
Semez ces liens généreusement : chaque essai cité par une page, chaque failure mode relié à l'essai qui le détecte (colonne `test` du
DFMEA, et `[[TST-…]]` dans le texte), chaque requirement vers ses essais (`test_ref`) et la fonction qu'il sert."""

MARKDOWN = """**Pages (Markdown)**
Une page = un fichier `pages/<code> <titre>.md` : un en-tête entre deux lignes `---` (`code`, `title`, `parent` = code de la page
parente ou vide), puis le texte en Markdown : titres `#`, listes, tableaux `| a | b |`, **gras**, *italique*, `code`, blocs ```,
citations `>`. Encadrés : `> [!NOTE]`, `> [!TIP]`, `> [!IMPORTANT]`, `> [!WARNING]` en première ligne d'une citation. Marqueurs
propres à la plateforme : `{{{{toc}}}}` (table des matières), `{{{{children}}}}` (liste des sous-pages), `{{{{ticket:{key}-4}}}}` (carte d'un
ticket), `{{{{status:EN COURS|green}}}}` (pastille ; couleurs grey, blue, green, yellow, red, purple), `++souligné++`, `~~barré~~`.
Une image : `![texte](files/PG-12/img-55.png)` ; une image nouvelle va dans `files/<code de la page>/` (PNG ou JPEG).
Une page nouvelle : un nouveau fichier `pages/+PG1 Mon titre.md` avec `code: +PG1` (ou sans code). Ne renommez pas les fichiers
existants : le `code` de l'en-tête fait foi.
Une page nouvelle peut aussi être un document Word (`pages/+PG2 Rapport d'essai.docx`) ou HTML (`.html`) au contenu mixte :
titres (styles Titre 1 à 3), paragraphes, gras / italique / souligné, listes à puces et numérotées, tableaux, images insérées,
liens ; `[[CODE]]` tapé dans le texte devient un lien. Le Markdown reste le meilleur choix pour modifier une page existante (il
revient à l'identique). Un sous-dossier porte les sous-pages : `pages/+PG2 Campagne/+PG3 Procédure.docx` est une sous-page de
`+PG2`, `pages/PG-34 Procédures/…` de la page PG-34. `data/pages.json` peut aussi donner `parent` et `title` d'un fichier par son code."""

ANSWER = """**Ce que vous rendez**
Un fichier `.zip` de la même forme que celui-ci, avec SEULEMENT ce qui est nouveau ou modifié :
- `data/<section>.json` : la liste des éléments nouveaux (sans code, ou un code temporaire « + ») et des éléments modifiés (avec leur
  code exact, et seulement les champs changés si vous voulez) ;
- `pages/*.md` : les pages nouvelles ou modifiées ;
- `data/sheets.json` et `files/feuilles/<code>_<mot>.png` : les feuilles de concept nouvelles ou modifiées, avec leur croquis ;
- `files/...` : les images nouvelles des pages (PNG, JPEG, GIF, WebP) et les PDF ; une image ou un PDF nommé par le code d'une
  feuille de concept (`CB-4.2_croquis.png`) va sur cette feuille ;
- `data/traductions_EN.json` : l'anglais des textes que vous avez écrits (voir « Anglais »).
Inutile de renvoyer `LISEZ-MOI_IA.md`, `manifest.json` ni `codes.json`. Un élément que vous ne renvoyez pas reste tel quel : rien
n'est jamais retiré du Space par ce paquet.
Si vous ne pouvez pas créer de fichier, rendez UN seul bloc ```json``` : {{"tests": [...], "requirements": [...], "dfmea": [...],
"pages": [{{"code": "+PG1", "title": "…", "parent": "PG-3", "body": "… Markdown …"}}], "sheets": [...],
"traductions": {{"texte français": "English text"}}}}.
Puis, après le fichier ou le bloc, une courte liste de ce que vous avez ajouté ou changé, et pourquoi."""

RULES = """**Règles des codes**
1. Gardez le `code` de chaque élément existant tel quel. Un nouvel élément n'a pas de code, ou un code temporaire qui commence par
   « + » (`+F1`, `+R2`, `+PG1`) quand d'autres éléments le pointent ou le citent.
2. Exception : un essai nouveau de la Test Base prend tout de suite un vrai code nouveau (`TST-THR-07` : lettres, chiffres, tirets,
   absent de `codes.json`), que les requirements, le DFMEA et les pages citent.
3. Les liens entre éléments s'écrivent avec les codes (`"parent": "F2"`, `"functions": ["F3", "+F1"]`, `"test": "TST-ELE-12"`).
   Un lien vers un code qui n'existe ni dans le Space ni dans votre réponse est refusé.
4. Un champ omis garde sa valeur ; les champs [lecture seule] sont ignorés ; les valeurs à choix : exactement une des valeurs données.
5. Ne recréez jamais un élément existant sans son code : la plateforme le reconnaît et le signale comme doublon.
6. Feuilles de concept : seulement sur des briques existantes (`concept` = un CB-n du Space) ; une brique nouvelle reçoit ses
   feuilles au paquet suivant."""


ENGLISH = """**Anglais (bascule FR | EN de la plateforme)**
L'équipe lit la plateforme en français ou en anglais. Pour chaque texte français que vous écrivez ou modifiez (titre, énoncé,
description, cellule, paragraphe ou titre d'une page, ligne d'un tableau), donnez sa traduction anglaise dans
`data/traductions_EN.json` : un seul objet {{"texte français exactement comme vous l'avez écrit": "English text"}}, un texte par
paragraphe ou par champ. Gardez codes, nombres, unités, normes et liens `[[…]]` tels quels ; les termes techniques déjà en anglais
restent en anglais. `data/traductions_EN.json` du paquet contient déjà les {pairs} traductions du Space.{todo}"""
TODO = (" Traduisez aussi les {n} textes de `data/a_traduire_EN.json` (textes du Space qui n'ont pas encore d'anglais) dans le même "
        "fichier.")


def english(manifest):
    en = manifest.get("english") or {}
    if en.get("mode", "none") == "none":
        return ""
    todo = TODO.format(n=en.get("todo", 0)) if en.get("todo") else ""
    return ENGLISH.format(pairs=en.get("pairs", 0), todo=todo)


def _fields(sec):
    from modules.diamond import rt_prompt
    return rt_prompt._fields(sec)


def build(rt, project, keys, manifest, mode, goal):
    key = project["key"]
    parts = [
        "# Paquet IA du Space {} — {}".format(key, project["name"]),
        "Vous êtes ingénieur(e) produit dans l'équipe de ce projet. Ce paquet vient de DynamiteAgile : il contient la partie du Space "
        "que l'équipe a choisie. Lisez tout le paquet avant de répondre ; posez d'abord les questions qui vous manquent, puis rendez "
        "le paquet de réponse.",
        "**Votre tâche** — " + MODES[mode],
        "**Objectif de l'équipe** — " + goal if goal else "",
        RULE_FR,
        "**Contenu du paquet**",
        "\n".join("- `{}` — {} ({} élément(s))".format(
            "pages/" if k == "pages" else "data/{}.json".format(k), rt.sections[k].label, manifest["sections"].get(k, 0)) for k in keys)
        + "\n- `codes.json` — tous les codes du Space (pour les liens)\n- `data/_contexte.json` — ce que ces sections pointent (lecture seule)",
        LINKS.format(key=key),
        RULES,
    ]
    if "pages" in keys:
        parts.append(MARKDOWN.format(key=key))
    parts.append(english(manifest))
    parts.append("**Les sections et leurs champs**")
    for k in keys:
        sec = rt.sections[k]
        if k == "sheets":
            parts.append("### sheets — Feuilles de concept (`data/sheets.json`)\n{\"sheets\": [{\"code\": \"CB-4.3\", \"concept\": \"CB-4\", "
                         "\"title\", \"principle\", \"description\", \"pros\", \"cons\", \"questions\", \"badge\", \"kind\": \"ai\", "
                         "\"status\": \"open\", \"image\": \"files/feuilles/CB-4.3_mot.png\"}]} — une feuille nouvelle prend le "
                         "prochain numéro libre de sa brique ; son croquis : PNG ou JPEG, fond blanc, trait foncé, environ 1600 × 1000 px, "
                         "sans titre ni cadre.")
            continue
        parts.append("### {} — {}\n{}\n{}".format(k, sec.label, sec.guide, _fields(sec)))
    parts.append(ANSWER.format())
    parts.append("L'équipe importe votre réponse dans DynamiteAgile (Space {} → « Paquet IA » → Importer) : elle voit chaque ajout et "
                 "chaque modification, décoche ce qu'elle refuse, puis applique ; une sauvegarde du Space est prise avant.".format(key))
    return "\n\n".join(p for p in parts if p) + "\n"

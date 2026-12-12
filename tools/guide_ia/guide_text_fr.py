"""Texte français du guide procédural « Du Space initial au Space complet avec un agent IA » (tools/guide_ia/guide_pdf.py).

Inline marks: **gras**, `code`, [[CODE]] (shown as a platform link). Each pass: what it is for, the objective to paste in the
« Paquet IA », the steps, the stills of the video (shots/<key>.jpg) and what the team checks before the next pass.
"""

TEXT = {
    "lang": "fr",
    "doc": "Guide procédural",
    "brand": "Co-Intelligence WorkFlow™",
    "page": "Page",
    "cover": {
        "kicker": "DynamiteAgile · Co-Intelligence WorkFlow™",
        "h1": "Du Space initial au Space complet",
        "hl": "avec un agent IA",
        "sub": "La structure d'un projet collaboratif, passe après passe : l'agent propose, l'équipe décide.",
        "note": "Exemple fictif : le Rover, un véhicule autonome d'apprentissage",
        "meta": "Guide procédural · DynamiteAgile 0.60.145 · décembre 2026",
        "loop": ["Entrevue", "Commencer", "Paquet IA", "Agent IA", "Aperçu", "Revue humaine"],
    },
    "glance": {
        "title": "En un coup d'œil",
        "lead": "Un Space vide ne devient pas un projet en un seul prompt. Il le devient en **passes courtes** : à chaque passe, "
                "l'agent IA lit tout le Space, complète **une famille d'artéfacts**, et l'équipe relit ce qui arrive avant la "
                "passe suivante. Le sujet et les normes visées changent d'un projet à l'autre ; la méthode, non.",
        "rules_title": "Les six règles de la boucle",
        "rules": [
            "**Une passe, une famille d'artéfacts** : requirements et essais, puis l'arbre fonctionnel, puis la structure et le DFMEA…",
            "**L'agent lit tout, rend peu** : le .zip qu'il reçoit contient tout le Space ; sa réponse ne contient que le nouveau ou le modifié.",
            "**Les codes font foi** : chaque élément garde son code ; les liens s'écrivent `[[TST-FUN-04]]` ; un élément nouveau prend un "
            "code temporaire `+F1` jusqu'à l'import.",
            "**Rien n'est écrasé** : un élément nouveau arrive coché, une modification arrive décochée, rien n'est jamais retiré.",
            "**Une sauvegarde avant chaque import**, prise par la plateforme (⚙ Admin → Spaces → Sauvegardes).",
            "**L'équipe tranche** : tout arrive « À vérifier » ou « Brouillon IA » ; « Accepted » et « Approved » restent des décisions humaines.",
        ],
        "need_title": "Ce qu'il vous faut",
        "need": [
            "DynamiteAgile installé (serveur en ligne ou PC Windows de l'équipe) et un compte administrateur.",
            "Un agent IA qui lit un .zip et en rend un : Claude, ChatGPT, Gemini, Copilot… Sans fichier, il peut rendre un bloc JSON.",
            "45 minutes pour l'entrevue de la passe 0, puis 15 à 30 minutes de revue par passe.",
        ],
        "rover_title": "Le Rover, passe par passe",
        "rover_head": ["Passe", "Ce que l'agent a complété", "Nouveaux", "Refusés"],
        "rover": [
            ["0", "Space, équipe de 4, besoins, Storyline, codes de temps", "—", "—"],
            ["1", "Requirements et Test Base, liens vers les essais", "44", "0"],
            ["2", "Arbre fonctionnel, entrées / sorties, pièces", "71", "0"],
            ["3", "Structure fonctionnelle, risques projet, DFMEA", "113", "0"],
            ["4", "Wiki Dynamite (une page en Word) et backlog Agile", "65", "0"],
            ["5", "Stabilisation : 164 identiques, 3 précisions confirmées", "1", "0"],
        ],
        "rover_note": "Chaque passe a aussi rendu l'anglais de ses textes : la bascule FR | EN couvre tout le Space.",
    },
    "passes": [
        {
            "n": 0, "title": "Entrevue et Commencer",
            "goal": "Le Space naît d'une entrevue : l'équipe répond, l'agent écrit le fichier Project Starter, DynamiteAgile le "
                    "vérifie puis crée le Space en une transaction.",
            "steps": [
                "Sur une installation neuve, le Dashboard propose **« Commencer ici »** ; sinon : ⚙ Admin → Spaces → **Commencer**.",
                "Cliquez **Copier le prompt** et collez-le dans une nouvelle conversation avec votre agent IA.",
                "Répondez aux questions, une à la fois (environ 27) : le produit en une phrase, l'équipe, les profils d'études, "
                "le nombre de semaines, l'industrie, les normes visées. « Je ne sais pas » est toujours un choix.",
                "Enregistrez le fichier .json rendu par l'agent et déposez-le à l'étape 2 : **rien n'est créé** avant votre confirmation.",
                "Lisez l'aperçu (ce qui sera créé, l'équipe, les codes de temps, ce qui bloque) puis cliquez **Créer le Space**.",
                "Transmettez les **mots de passe temporaires**, affichés une seule fois ; chacun choisit le sien à sa première connexion.",
            ],
            "shots": [("p0_prompt", "Commencer : le prompt de l'entrevue part vers l'agent IA."),
                      ("p0_check", "Le fichier revient : l'aperçu montre ce qui sera créé avant toute écriture.")],
            "box_title": "Utilisateurs et Timesheet dès la passe 0",
            "box": [
                "Chaque membre de l'équipe nommé à l'entrevue reçoit un compte et un **rôle dans le Space** (admin du Space, éditeur, lecteur) ; "
                "aucun n'est administrateur de la plateforme.",
                "Le Space reçoit ses **codes de temps** (ceux du PDP, A-01 … D-21, par défaut) et devient le **Space par défaut** de "
                "l'équipe : Dashboard, recherche et feuille de temps s'ouvrent sur lui.",
                "Plus tard, une personne de plus s'ajoute dans ⚙ Admin → Utilisateurs ; le Paquet IA ne crée jamais de compte.",
            ],
            "check": ["Le Space, l'équipe et les besoins sont là.", "Les normes nommées sont « À vérifier »."],
        },
        {
            "n": 1, "title": "Requirements et essais",
            "goal": "Des besoins aux requirements vérifiables, et de chaque requirement à l'essai qui le prouve.",
            "objective": "À partir des besoins (needs) et de la Storyline, écris les requirements vérifiables du produit, puis la Test "
                         "Base : au moins un essai par requirement, relié par son code (test_ref) et cité dans le critère "
                         "d'acceptation avec [[TST-…]]. Nomme les normes visées : elles resteront « À vérifier ».",
            "steps": [
                "Dans la marge gauche du Space, ouvrez **Paquet IA**. Laissez tout coché : l'agent lit tout le Space.",
                "Choisissez la tâche **Compléter**, l'anglais **« L'IA donne l'anglais de chaque texte qu'elle écrit »**, et collez "
                "l'objectif de la passe dans **Objectif**.",
                "Cliquez **Télécharger le paquet (.zip)** et donnez-le à l'agent avec le message ci-dessous. Le .zip contient "
                "`LISEZ-MOI_IA.md`, sa consigne exacte, et `codes.json`, tous les codes du Space.",
                "Déposez le .zip rendu par l'agent dans **2. Importer la réponse**. Chaque ligne est répétée par les contrôles de son "
                "écran : l'aperçu dit ce qui est **nouveau**, **modifié**, **identique** ou **refusé**, avec la raison.",
                "Cliquez **Appliquer la sélection** : une sauvegarde du Space est prise, puis tout s'écrit en une fois.",
            ],
            "message": "Voici le Paquet IA du Space ROVER. Lis d'abord LISEZ-MOI_IA.md, puis fais l'objectif écrit en tête. "
                       "Rends un .zip de la même forme, avec data/traductions_EN.json, puis une courte liste de ce que tu as "
                       "ajouté et pourquoi.",
            "shots": [("p1_pack", "Paquet IA : ce que l'agent lit, la tâche, l'anglais et l'objectif."),
                      ("p1_preview", "Aperçu : nouveau coché, modifié décoché, refusé expliqué. Rien n'est retiré."),
                      ("p1_requirement", "Les liens [[CODE]] relient le requirement aux essais qui le prouvent…"),
                      ("p1_test", "… et l'essai montre les requirements qui le citent.")],
            "check": ["0 refusé, sinon corriger le paquet et l'importer de nouveau.",
                      "Chaque requirement a au moins un essai (Testing → Vérification des requirements)."],
        },
        {
            "n": 2, "title": "Arbre fonctionnel",
            "goal": "Diamond : ce que le produit doit faire, de la fonction primaire aux fonctions techniques, et les pièces qui les portent.",
            "objective": "À partir de la Storyline et des requirements, propose l'arbre fonctionnel de Diamond (fonction primaire, "
                         "secondaires, tertiaires, techniques ; comment · pourquoi · quand), les entrées et sorties du système et "
                         "les pièces avec les fonctions qu'elles portent. Codes temporaires +F1, +IO1, +P1 pour relier le nouveau.",
            "steps": [
                "Exportez un nouveau paquet : il contient maintenant les requirements et les essais de la passe 1.",
                "Collez l'objectif de la passe 2, donnez le .zip à l'agent, importez sa réponse.",
                "Dans un Diamond vide, la première fonction sans parent devient la **fonction primaire**.",
                "Relisez l'arbre : une fonction par verbe + complément, une seule branche par fonction, les fonctions hors arbre à rattacher.",
            ],
            "shots": [("p2_tree", "L'arbre fonctionnel : primaire, secondaires, tertiaires, techniques.")],
            "check": ["Chaque fonction tertiaire répond à un « comment ? » de sa secondaire.",
                      "Les pièces sont posées sur des fonctions existantes."],
        },
        {
            "n": 3, "title": "Structure, risques, DFMEA",
            "goal": "Comment les fonctions échangent, ce qui peut mal tourner, et l'essai qui détecte chaque défaillance.",
            "objective": "Propose la structure fonctionnelle (flux d'énergie, de matière et d'information entre les entrées / sorties et "
                         "les fonctions), les risques projet (probabilité × impact, stratégie, responsable) et le DFMEA AIAG-VDA : "
                         "chaque failure mode relié à son essai clé (colonne test) et cité avec [[TST-…]].",
            "steps": [
                "Exportez, collez l'objectif, donnez le .zip à l'agent, importez sa réponse.",
                "Structure fonctionnelle : les conseils de la méthode signalent une fonction qui n'échange aucun flux.",
                "DFMEA : chaque ligne pointe vers son essai clé de la Test Base ; S, O, D donnent le RPN et l'Action Priority.",
            ],
            "shots": [("p3_structure", "Structure fonctionnelle : flux d'énergie, de matière et d'information."),
                      ("p3_dfmea", "DFMEA : chaque failure mode pointe vers son essai clé.")],
            "check": ["Les classes CC / SC proposées sont confirmées ou refusées par une personne.",
                      "Aucune ligne « Rien à signaler » sans justification."],
        },
        {
            "n": 4, "title": "Wiki et backlog",
            "goal": "La documentation vivante dans Dynamite et le travail à faire dans Agile, reliés au reste par leurs codes.",
            "objective": "Écris les pages du wiki Dynamite (conception, Test Plan, comptes rendus ; un document Word est accepté) "
                         "avec des liens [[CODE]] vers les essais, les requirements et les fonctions, et le backlog Agile par MVP "
                         "(Epics et Stories).",
            "steps": [
                "Exportez, collez l'objectif, donnez le .zip à l'agent, importez sa réponse.",
                "Les pages arrivent avec leur arborescence (un sous-dossier = des sous-pages) et la mention « Brouillon IA ».",
                "Un document Word ou HTML rendu par l'agent devient une page, avec ses titres, listes, tableaux et images.",
            ],
            "shots": [("p4_page", "Le Test Plan : chaque essai cité est un lien."),
                      ("p4_backlog", "Agile : le backlog par MVP.")],
            "check": ["Chaque page « Brouillon IA » a un relecteur.", "Les Stories sont estimées par l'équipe, pas par l'agent."],
        },
        {
            "n": 5, "title": "Stabilisation",
            "goal": "L'agent relit tout le Space ; on mesure ce qui bouge encore.",
            "objective": "Relis tout le Space : corrige les incohérences, complète les liens manquants entre requirements, essais, "
                         "fonctions, DFMEA et pages. Ne renvoie que ce qui change.",
            "steps": [
                "Exportez avec la tâche **Réviser et compléter** : chaque modification arrivera décochée.",
                "Importez : l'aperçu compte les éléments **identiques**.",
                "Cliquez **Cocher aussi les modifications** seulement après les avoir lues, puis **Appliquer la sélection**.",
                "Ouvrez **Changements** : chaque modification garde son auteur et sa source, IA ou humaine.",
            ],
            "shots": [("p5_preview", "Presque tout est « Identique » : la structure tient."),
                      ("p5_changes", "Changements : où, qui, quoi, et la source IA.")],
            "stable_title": "Quand la structure est-elle stable ?",
            "stable": [
                "Aucun refusé.",
                "Les nouveaux se comptent sur les doigts d'une main ; les modifiés sont des précisions, pas des virages.",
                "L'aperçu montre surtout « Identique » (Rover : 164 identiques, 1 nouveau, 3 précisions).",
                "Sinon : une passe de plus sur la famille qui bouge encore.",
            ],
            "check": [],
        },
    ],
    "review": {
        "title": "La revue reste humaine",
        "items": [
            ["« À vérifier »", "Une norme nommée par l'agent : une personne confirme l'édition en vigueur et la clause."],
            ["« Brouillon IA »", "Une page écrite par l'agent : un relecteur la corrige et retire la mention."],
            ["Accepted · Approved", "Refusés tant que la norme n'est pas confirmée ; toujours une décision de l'équipe."],
            ["Modifications", "Elles arrivent décochées : l'agent n'écrase rien sans qu'une personne coche."],
            ["Retour arrière", "Une sauvegarde par import : ⚙ Admin → Spaces → Sauvegardes."],
            ["Traçabilité", "Changements : chaque écriture, son auteur (les 3 lettres) et sa source IA ou humaine."],
        ],
        "en_title": "FR | EN",
        "en": "À chaque passe, l'agent rend l'anglais de ce qu'il écrit (`data/traductions_EN.json`). La bascule FR | EN de la "
              "barre du haut traduit alors l'interface **et** le contenu du Space ; les termes techniques restent en anglais.",
        "en_shot": ("p5_english", "Le même Space en anglais : l'agent a rendu l'anglais à chaque passe."),
        "reuse_title": "Réutiliser pour le projet suivant",
        "reuse": [
            "Commencer → **Modèle : Partir de ROVER** : le Space stabilisé sert d'exemple à l'agent pour le nouveau produit "
            "(même niveau de détail, même style).",
            "Une équipe qui vise d'autres normes garde la boucle et change l'objectif de chaque passe.",
        ],
        "trouble_title": "Si quelque chose bloque",
        "trouble": [
            ["Une ligne refusée", "L'aperçu dit pourquoi (code inconnu, valeur hors liste…) : corrigez le paquet ou demandez-le à l'agent, puis importez de nouveau."],
            ["Un doublon signalé", "L'agent a recréé un élément sans son code : il arrive décoché ; rappelez-lui la règle des codes."],
            ["Un agent sans fichier", "Il rend un seul bloc ```json``` : collez-le dans « … ou collez ici la réponse »."],
            ["Une réponse tronquée", "Rien n'est retiré par un import : relancez l'agent sur ce qui manque."],
        ],
    },
    "end": {"h1": "Co-Intelligence™", "sub": "L'IA propose. L'équipe décide.", "foot": "dynamiteagile.ca · logiciel libre · sur votre serveur"},
    "labels": {"objective": "Objectif à coller dans le Paquet IA", "message": "Message à l'agent, avec le .zip", "check": "Avant la passe suivante",
               "steps": "Pas à pas", "pass": "Passe"},
}

# Journal de mise à jour — 0.60.150

- **Version :** 0.60.149 → 0.60.150 (2026-12-08)
- **Changements :**
  1. **Exploration : ITB de subvention et bilan de chaque partenaire dans la Synthèse** (D-O-159).
- **Base de données :** migration exploration 10 (`exploration_plans.itb_usd`, `usd_rate`, `itb_split`), additive.
- **Champs [new] :** `0.60.150-itb`, `0.60.150-itb-bilan`.
- **Tests :** `tests/test_exploration_itb.py`, `tests/test_exploration_html.py` (ITB : fichier HTML = serveur), suite complète.

## Précédent

### Journal de mise à jour — 0.60.149

- **Version :** 0.60.148 → 0.60.149 (2026-12-08)
- **Changements :**
  1. **Exploration : le Gantt HTML se modifie et s'enregistre dans son Excel** (D-O-158, suite).
- **Base de données :** aucune migration.
- **Champs [new] :** `0.60.149-excel-save`.
- **Tests :** `tests/test_exploration_html.py` (classeur écrit par le fichier = export du serveur), suite complète.

### Journal de mise à jour — 0.60.148

- **Version :** 0.60.147 → 0.60.148 (2026-12-08)
- **Changements :**
  1. **Exploration : « HTML vierge », le lecteur de Gantt sans rien du Space** (D-O-158, suite).
- **Base de données :** aucune migration.
- **Champs [new] :** `0.60.148-gantt-blank`.
- **Tests :** `tests/test_exploration_html.py`, suite complète.

### Journal de mise à jour — 0.60.147

- **Version :** 0.60.146 → 0.60.147 (2026-12-08)
- **Changements :**
  1. **Exploration : le Gantt HTML prend le titre du classeur ouvert** (D-O-158, suite).
- **Base de données :** aucune migration.
- **Tests :** `tests/test_exploration_html.py`, suite complète.

### Journal de mise à jour — 0.60.146

- **Version :** 0.60.145 → 0.60.146 (2026-12-08)
- **Changements :**
  1. **Exploration : le Gantt HTML au thème Carnet de la plateforme** (D-O-157, suite).
- **Base de données :** aucune migration.
- **Tests :** `tests/test_exploration_html.py`, suite complète.

### Journal de mise à jour — 0.60.145

- **Version :** 0.60.144 → 0.60.145 (2026-12-08)
- **Changements :**
  1. **Exploration : le Gantt HTML devient le lecteur du classeur Excel du plan** (D-O-158).
- **Base de données :** aucune migration.
- **Champs [new] :** `0.60.145-excel-viewer`.
- **Tests :** `tests/test_exploration_html.py` (parité Node / serveur), suite complète.

### Journal de mise à jour — 0.60.144

- **Version :** 0.60.143 → 0.60.144 (2026-12-08)
- **Changements :**
  1. **Exploration : le Gantt en un seul fichier HTML à partager, en lecture seule** (D-O-157).
- **Base de données :** aucune migration.
- **Champs [new] :** `0.60.144-gantt-html`.
- **Tests :** `tests/test_exploration_html.py`, suite complète.

### Journal de mise à jour — 0.60.143

- **Version :** 0.60.142 → 0.60.143 (2026-12-07)
- **Changements :**
  1. **Exploration : le plan en PDF Tabloïd pour un client, barre d'outils rangée** (D-O-156).
- **Base de données :** aucune migration.
- **Champs [new] :** `0.60.143-pdf`.
- **Tests :** `tests/test_exploration_pdf.py`, suite complète.

### Journal de mise à jour — 0.60.142

- **Version :** 0.60.141 → 0.60.142 (2026-12-07)
- **Changements :**
  1. **Exploration : la task « Achat — délai fournisseur »** (D-O-155).
- **Base de données :** migration exploration 9 (additive : `exploration_tasks.kind`, `burst_weeks`, `lead_weeks`, `receipt_weeks`).
- **Champs [new] :** `0.60.142-buy`, `0.60.142-buy-legend`.
- **Tests :** `tests/test_exploration_gantt.py`, suite complète.

### Journal de mise à jour — 0.60.141

- **Version :** 0.60.140 → 0.60.141 (2026-12-07)
- **Changements :**
  1. **Exploration : la Synthèse lisible, les coûts RH et non-RH par pays** (D-O-154).
- **Base de données :** migration exploration 8 (additive : `exploration_costs.country`).
- **Champs [new] :** `0.60.141-by-country`, `0.60.141-cost-country`.
- **Tests :** `tests/test_exploration_gantt.py`, suite complète.

### Journal de mise à jour — 0.60.140

- **Version :** 0.60.139 → 0.60.140 (2026-12-04)
- **Changements :**
  1. **Exploration : les coûts non-RH (matériel, services…) dans le détail des tasks et dans la vue d'ensemble du programme** (D-O-153).
- **Base de données :** migration exploration 7 (additive : table `exploration_costs`).
- **Champs [new] :** `0.60.140-task-costs`, `0.60.140-non-hr`.
- **Tests :** `tests/test_exploration_gantt.py`, suite complète.

### Journal de mise à jour — 0.60.139

- **Version :** 0.60.138 → 0.60.139 (2026-12-01)
- **Changements :**
  1. **Exploration : un taux horaire par pays, et les heures et le coût de chaque task** (D-O-152).
- **Base de données :** migration exploration 6 (additive : `exploration_plans.country_rates`).
- **Champs [new] :** `0.60.139-country-rate`, `0.60.139-money-columns`.
- **Tests :** `tests/test_exploration_gantt.py`, suite complète.

### Journal de mise à jour — 0.60.138

- **Version :** 0.60.137 → 0.60.138 (2026-12-01)
- **Changements :**
  1. **Exploration : le Gantt utilisable au quotidien — drapeaux d'après le titre, assignees, édition sur la ligne, défilement d'une seule molette, chemin critique lien par lien** (D-O-151).
- **Base de données :** migration exploration 4 (données : étiquettes [Ca] / [Sa] / [Ca+Sa] au début des titres → pays, étiquette retirée du titre) et 5 (additive : table `exploration_people`, colonne `exploration_tasks.assignee_id`).
- **Champs [new] :** `0.60.138-pan-zoom`, `0.60.138-fullscreen`, `0.60.138-inline-edit`, `0.60.138-critical-links`, `0.60.138-assignee`, `0.60.138-skills`, `0.60.138-people`, `0.60.138-gantt-window`.
- **Tests :** `tests/test_exploration_gantt.py`, `tests/test_exploration.py`, suite complète.

### Journal de mise à jour — 0.60.137

- **Version :** 0.60.136 → 0.60.137 (2026-12-01)
- **Changements :**
  1. **Exploration : un Gantt lisible en réunion — pays, filtres, replis, en-tête figé, panoramique, chemin critique, synthèse coût et délais** (D-O-150).
- **Base de données :** migration exploration 3 (additive : `country`, `skill`, `effort_hours` des tasks ; `hourly_rate`, `hours_per_week`, `contingency_pct`, `cost_contingency_pct`, `currency` du plan).
- **Champs [new] :** `0.60.137-country-flag`, `0.60.137-country`, `0.60.137-skill`, `0.60.137-effort`, `0.60.137-fold`, `0.60.137-fold-all`, `0.60.137-meeting-view`, `0.60.137-filters`, `0.60.137-frozen-head`, `0.60.137-pan`, `0.60.137-title-width`, `0.60.137-critical-path`, `0.60.137-synthesis`, `0.60.137-synth-settings`.
- **Tests :** `tests/test_exploration_gantt.py` (nouveau), `tests/test_exploration.py`, suite complète.

### Journal de mise à jour — 0.60.136

- **Version :** 0.60.135 → 0.60.136 (2026-11-27)
- **Changements :**
  1. **Diamond : la carte d'une feuille de concept, compacte — titre, vignette, principe et tous les boutons ; le détail au double-clic** (D-O-149).
- **Base de données :** aucune migration.
- **Champs [new] :** `0.60.136-sheet-compact`, `0.60.136-sheet-details`.
- **Tests :** `tests/test_diamond_concept_review.py`, suite complète.

### Journal de mise à jour — 0.60.135

- **Version :** 0.60.134 → 0.60.135 (2026-11-27)
- **Changements :**
  1. **Diamond : imports et exports IA sans doublon — « ↔ IA : feuilles de concept » sur toutes les branches, une branche, une brique ou une feuille à raffiner, texte et croquis** (D-O-148).
- **Base de données :** aucune migration.
- **Retirés :** `modules/diamond/concept_ai.py`, `static/js/diamond/concept_ai.js` et les routes `/concepts/prompt`, `/concepts/<id>/prompt`, `/concepts/branch-prompt`, `POST /concepts/ai`.
- **Champs [new] :** `0.60.135-round-brick`, `0.60.135-round-sheet`, `0.60.135-round-refine`, `0.60.135-round-button`, `0.60.135-brick-review`, `0.60.135-review-refine`, `0.60.135-morpho-review`, `0.60.135-rt-dup`, `0.60.135-rt-read-only`.
- **Tests :** `tests/test_diamond_concept_round.py`, `tests/test_diamond_sheets_json_import.py`, `tests/test_diamond_rt.py`, `tests/test_diamond_rt_b.py`, `tests/test_diamond_concepts.py`, suite complète.

### Journal de mise à jour — 0.60.134

- **Version :** 0.60.133 → 0.60.134 (2026-11-27)
- **Changements :**
  1. **Diamond : « ▶ Revue » — revenir à une feuille déjà gardée ou écartée, la remettre en course, sauter à n'importe quelle feuille, Ctrl+Z** (D-O-147).
- **Base de données :** aucune migration.
- **Champs [new] :** `0.60.134-review-strip`, `0.60.134-review-back`.
- **Tests :** `tests/test_diamond_concept_review.py`, suite complète.

### Journal de mise à jour — 0.60.133

- **Version :** 0.60.132 → 0.60.133 (2026-11-27)
- **Changements :**
  1. **Diamond : « ▶ Revue » des feuilles de concept — une à la fois au clavier, d'une branche à l'autre ; garder, écarter, supprimer (avec Annuler)** (D-O-146).
  2. **Diamond : un seul bouton IA sur « Feuilles de concept »** (D-O-146).
- **Base de données :** migration diamond 23 (additive : `reviewed_at`, `reviewed_by` des feuilles de concept).
- **Champs [new] :** `0.60.133-review`, `0.60.133-review-branch`.
- **Tests :** `tests/test_diamond_concept_review.py` (nouveau), suite complète.

### Journal de mise à jour — 0.60.132

- **Version :** 0.60.131 → 0.60.132 (2026-11-27)
- **Changements :**
  1. **Diamond : « ↔ IA : feuilles de concept », un seul aller-retour avec l'IA — une branche ou toutes, prompt et contexte .zip, le .zip de l'IA importé d'un coup** (D-O-145).
- **Base de données :** aucune migration.
- **Champs [new] :** `0.60.132-round`, `0.60.132-round-scope`, `0.60.132-round-context`, `0.60.132-round-report`.
- **Tests :** `tests/test_diamond_concept_round.py` (nouveau), suite complète.

### Journal de mise à jour — 0.60.131

- **Version :** 0.60.130 → 0.60.131 (2026-11-27)
- **Changements :**
  1. **Diamond : « Importer un lot (.zip) » lit le reponse.json de l'IA — un code nouveau crée la feuille IA sur le gabarit, un code existant la met à jour, rapport par feuille** (D-O-144).
- **Base de données :** aucune migration.
- **Champs [new] :** `0.60.131-sheets-json`, `0.60.131-sheets-import-report`.
- **Tests :** `tests/test_diamond_sheets_json_import.py` (nouveau), `tests/test_diamond_concept_cards.py`, suite complète.

### Journal de mise à jour — 0.60.130

- **Version :** 0.60.129 → 0.60.130 (2026-11-26)
- **Changements :**
  1. **Diamond : le « Profil » des compétences devient un filtre — « Grille du Space », « Tous », un métier ou groupe technique ; aucune note effacée** (D-O-143).
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.129

- **Version :** 0.60.128 → 0.60.129 (2026-11-23)
- **Changements :**
  1. **Diamond : « Importer un lot (.zip) » pose un croquis sur une feuille de concept existante** (D-O-142).
  2. **Diamond : une feuille avec son image l'exporte en PNG et en PDF** (D-O-142).
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.128

- **Version :** 0.60.127 → 0.60.128 (2026-11-23)
- **Changements :**
  1. **Diamond : « Feuilles de concept » par branche puis par brique, repliables, avec « IA : cette branche »** (D-O-141).
  2. **Diamond : « Supprimer » une feuille de concept, à côté d'« Archiver »** (D-O-141).
- **Base de données :** migration diamond 22 (additive : `sheet_floor` des briques).

### Journal de mise à jour — 0.60.127

- **Version :** 0.60.126 → 0.60.127 (2026-11-23)
- **Changements :**
  1. **Admin : un seul endroit pour sauvegarder ou transférer un Space — « Sauvegarder ou transférer… » ouvre Update et sauvegardes → Données avec ce Space coché** (D-O-140).
  2. **L'aller-retour d'un Space (sauvegarde, suppression, restauration) est vérifié table par table par un test** (D-O-140).
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.126

- **Version :** 0.60.125 → 0.60.126 (2026-11-23)
- **Changements :**
  1. **Diamond : l'export de l'Arbre fonctionnel (Excel, draw.io, PowerPoint) porte les briques technologiques et les compétences** (D-O-139).
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.125

- **Version :** 0.60.124 → 0.60.125 (2026-11-23)
- **Changements :**
  1. **Diamond : feuilles de concept au gabarit de la plateforme (PNG, PDF), avec badge, questions ouvertes et croquis** (D-O-138).
  2. **Feuilles de concept importées par lot : un .zip de cartes .md avec l'image et le PDF de chaque feuille** (D-O-138).
  3. **IA : les feuilles d'une branche de l'arbre à la fois ; vignettes dans le tableau morphologique** (D-O-138).
  4. **Brique figée : la page le dit et propose « Défiger » là où étaient les boutons de création** (D-O-138).
- **Base de données :** migration diamond 21 (additive : badge, questions, figure_id, pdf_id des feuilles de concept).

### Journal de mise à jour — 0.60.124

- **Version :** 0.60.123 → 0.60.124 (2026-11-18)
- **Changements :**
  1. **Golden Nuggets : le guide de chaque partie (contexte, problématique, portée, mode d'emploi, contenu des cartes)** (D-O-137).
  2. **Golden Nuggets : exporter une partie ou les quatre, en PDF ou en Word au gabarit du rapport Diamond** (D-O-137).
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.123

- **Version :** 0.60.122 → 0.60.123 (2026-11-18)
- **Changements :**
  1. **Diamond : export PDF de chaque page, à côté de « ↔ IA », au format des documents Word** (D-O-136).
  2. **Golden Nuggets en PDF : les quatre parties en cartes colorées, le livre et ses études de cas** (D-O-136).
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.122

- **Version :** 0.60.121 → 0.60.122 (2026-11-18)
- **Changements :**
  1. **Admin : les mises à jour (Framework) en premier, et un gros bouton orange « ⬆ Mises à jour » sur chaque page d'Admin** (D-O-135).
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.121

- **Version :** 0.60.120 → 0.60.121 (2026-11-18)
- **Changements :**
  1. **Golden Nuggets : 4e partie « Disruptive Innovation » (Clayton Christensen), le livre et ses études de cas** (D-O-134).
  2. **Golden Nuggets : une même grille de cartes colorées pour les quatre parties** (D-O-134).
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.120

- **Version :** 0.60.119 → 0.60.120 (2026-11-18)
- **Changements :**
  1. **« Changements » d'un Space : tout ce qui a changé, où, et qui** (D-O-133, lot noyau v0.39).
- **Base de données :** migration core 21 (additive : trois colonnes de `audit_log`, deux tables).

### Journal de mise à jour — 0.60.119

- **Version :** 0.60.118 → 0.60.119 (2026-11-18)
- **Changements :**
  1. **Diamond : profils de grille des compétences** (D-O-132).
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.118

- **Version :** 0.60.117 → 0.60.118 (2026-11-18)
- **Changements :**
  1. **Diamond : la grille des compétences d'un nouveau Space commence avec la base de la mécatronique** (D-O-131).
  2. **Diamond : le Rover de DEMO réduit à ces cinq colonnes** (D-O-131).
- **Base de données :** migration diamond 20 (additive : une colonne de `diamond_competencies`).

### Journal de mise à jour — 0.60.117

- **Version :** 0.60.116 → 0.60.117 (2026-11-18)
- **Changements :**
  1. **Diamond : chaque Space choisit les colonnes de sa grille de compétences** (D-O-130).
  2. **Diamond : les titres des colonnes de l'arbre restent visibles en descendant** (D-O-130).
- **Base de données :** migration diamond 19 (additive : une table).

### Journal de mise à jour — 0.60.116

- **Version :** 0.60.115 → 0.60.116 (2026-11-17)
- **Changements :**
  1. **Diamond : grille des compétences dans l'arbre fonctionnel, page « Compétences et équipe »** (D-O-129).
  2. **Diamond : catalogue des compétences de la plateforme et une page BDC par compétence** (D-O-129).
  3. **Diamond : figer une brique technologique quand son concept est choisi** (D-O-129).
  4. **Diamond : aide de l'arbre dans une bulle, au-dessus de l'arbre** (D-O-129).
  5. **Diamond : export Excel et Word de la synthèse des compétences** (D-O-129).
- **Base de données :** migration diamond 18 (additive : trois tables, quatre colonnes de `diamond_concepts`).

### Journal de mise à jour — 0.60.115

- **Version :** 0.60.114 → 0.60.115 (2026-11-17)
- **Changements :**
  1. **Storyline : pictogramme « Voilure fixe » (engin télépiloté à ailes) dans « Militaire et terrain »** (D-O-128).
  2. **Storyline : un pictogramme que la bibliothèque n'a pas s'affiche en « ? » avec son mot, jamais en blanc** (D-O-128).
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.114

- **Version :** 0.60.113 → 0.60.114 (2026-11-17)
- **Changements :**
  1. **Storyline : « Export .docx » en haut à droite, avec les autres boutons de la page, avant « ↔ IA »** (D-O-127).
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.113

- **Version :** 0.60.112 → 0.60.113 (2026-11-17)
- **Changements :**
  1. **Storyline : les scènes écrites par l'IA arrivent dessinées — catalogue des pictogrammes dans les prompts, noms reconnus, positions posées** (D-O-126).
  2. **17 pictogrammes de référence militaires et de terrain dans la bibliothèque de base** (D-O-126).
  3. **Storyline : « Export .docx » en haut à gauche — une scène par page, comme une bande dessinée ; feuille Storyline dans l'Excel de Diamond** (D-O-126).
  4. **Boutons IA en double retirés : « ↔ IA » fait l'aller-retour** (D-O-126).
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.112

- **Version :** 0.60.111 → 0.60.112 (2026-11-17)
- **Changements :**
  1. **Atelier « ↔ IA » : tableau global de post-it en couleurs dans l'assistant IA, groupes proposés, Diamond touché seulement à « GÉNÈRE »** (D-O-125).
  2. **Idéation : « IA : proposer des groupes » sur le tableau de la séance** (D-O-125).
  3. **Le tableau d'Idéation part vers Diamond par « ↔ IA »** (D-O-125).
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.111

- **Version :** 0.60.110 → 0.60.111 (2026-11-17)
- **Changements :**
  1. **« ↔ IA » en haut à droite de chaque page de Diamond : vers l'IA (Révision, Entrevue guidée, Atelier)** (D-O-124).
  2. **Importer la réponse : nouveau, modifié, retiré, refusé — essai à blanc par la page, sauvegarde, une seule transaction** (D-O-124).
  3. **Les 18 sections de Diamond** (D-O-124).
- **Base de données :** aucune migration. Chaque import écrit une sauvegarde du Space (⚙ Admin → Spaces → Sauvegardes).


### Journal de mise à jour — 0.60.110

- **Version :** 0.60.109 → 0.60.110 (2026-11-17)
- **Changements :**
  1. **DFMEA : lignes compactes, chevron par ligne, Tout déplier / Tout replier** (D-O-123).
  2. **DFMEA : barre de défilement collée au bas de la fenêtre, colonnes gardées à gauche, Shift + molette ; aussi au PFMEA et aux plans de contrôle** (D-O-123).
  3. **DFMEA : Plein écran, Loupe, Essentiel** (D-O-123).
- **Base de données :** aucune migration. L'état d'affichage reste dans le navigateur.


### Journal de mise à jour — 0.60.109

- **Version :** 0.60.108 → 0.60.109 (2026-11-16)
- **Changements :**
  1. **Bonnes pratiques (industrie) du DFMEA : termes techniques en anglais** (D-O-122).
  2. **Help, Training, Testing et contenu d'exemple : termes techniques en anglais** (D-O-122).
  3. **Affichage EN : clés ajoutées pour chaque texte changé** (D-O-122).
- **Base de données :** aucune migration. Les lignes déjà enregistrées gardent leur texte.

### Journal de mise à jour — 0.60.108

- **Version :** 0.60.107 → 0.60.108 (2026-11-16)
- **Changements :**
  1. **FR | EN du contenu d'un Space : un dictionnaire par Space, dans la base** (D-O-120).
  2. **Termes techniques en anglais partout, dans tout contenu** (D-O-121).
- **Base de données :** ['Migration core 20 (additive) : table space_i18n.']

### Journal de mise à jour — 0.60.107

- **Version :** 0.60.106 → 0.60.107 (2026-11-16)
- **Changements :**
  1. **Timesheet : Budget Lines repliables par Funding Space et par sous-projet** (D-O-119).
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.106

- **Version :** 0.60.105 → 0.60.106 (2026-11-16)
- **Changements :**
  1. **Diamond : le responsable de chaque brique technologique** (D-O-118).
- **Base de données :** ['Migration diamond 17 (additive) : colonne owner_id de diamond_concepts.']

### Journal de mise à jour — 0.60.105

- **Version :** 0.60.104 → 0.60.105 (2026-11-16)
- **Changements :**
  1. **Diamond : colonne Concept initial / Brique technologique, feuilles de concept et matrices de Pugh des briques** (D-O-117).
- **Base de données :** ['Migration diamond 16 (additive) : tables diamond_concepts, diamond_concept_functions, diamond_concept_sheets, diamond_pugh_scope, diamond_pugh_option_sheets, diamond_pugh_fcriteria, diamond_pugh_fscores.']

### Journal de mise à jour — 0.60.104

- **Version :** 0.60.103 → 0.60.104 (2026-11-13)
- **Changements :**
  1. **Diamond : DFMEA, PFMEA et plans de contrôle aller-retour avec un tableur ou un assistant IA (Claude, Gemini)** (D-O-116).
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.103

- **Version :** 0.60.102 → 0.60.103 (2026-11-13)
- **Changements :**
  1. **Modules et fonctions : activer ou désactiver Timesheet, les évaluations, Procédés, PFMEA et plans de contrôle** (D-O-111, lot noyau v0.37).
  2. **Diamond : # de pièce de l'entreprise, rapprochés par une IA** (D-O-112).
  3. **Diamond : Procédés (configurations de la ligne d'assemblage) et PFMEA généré, S héritée du DFMEA** (D-O-113, D-O-114).
  4. **Diamond : plans de contrôle (plusieurs par configuration de ligne), Cpk / Ppk, Prioriser en vagues, impact d'un ECN** (D-O-115).
  5. **Aide et traductions anglaises des nouveautés.**
- **Base de données :** ['Migrations diamond 12 à 15 (additives) : tables diamond_company_parts, diamond_part_pns, diamond_lines, diamond_operations, diamond_control_points, diamond_process_access, diamond_pfmea, diamond_control_plans, diamond_cp_items, diamond_measurements, diamond_waves, diamond_review_flags ; colonnes erp_todo de diamond_parts, wave_id de diamond_dfmea et de diamond_pfmea.']

### Journal de mise à jour — 0.60.102

- **Version :** 0.60.101 → 0.60.102 (2026-11-13)
- **Changements :**
  1. **Caractéristiques C-n et sommaire des caractéristiques spéciales dans Diamond** (D-O-110).
- **Base de données :** ['Migration diamond 11 (additive) : table diamond_characteristics ; colonnes cc_cpk, sc_cpk de diamond_class_customers.']

### Journal de mise à jour — 0.60.101

- **Version :** 0.60.100 → 0.60.101 (2026-11-13)
- **Changements :**
  1. **Classes CC / SC dans le DFMEA de Diamond : la plateforme propose, une personne décide** (D-O-108, D-O-109).
- **Base de données :** ['Migration diamond 10 (additive) : colonnes class_code, class_state, class_by, class_at, class_reason, class_severity, class_occurrence de diamond_dfmea ; tables diamond_class_settings, diamond_class_customers, diamond_class_decisions.']

### Journal de mise à jour — 0.60.100

- **Version :** 0.60.99 → 0.60.100 (2026-11-13)
- **Changements :**
  1. **Un onglet ne charge que ses scripts, et le navigateur les garde** (D-O-107).
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.99

- **Version :** 0.60.98 → 0.60.99 (2026-11-13)
- **Changements :**
  1. **La démo Rover dit ce que ses preuves montrent** (D-O-106).
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.98

- **Version :** 0.60.97 → 0.60.98 (2026-11-11)
- **Changements :**
  1. **Le rapport Word de Diamond montre ses diagrammes et la Storyline en figures** (D-O-105).
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.97

- **Version :** 0.60.96 → 0.60.97 (2026-11-11)
- **Changements :**
  1. **Un essai passé en ligne ne garde plus admin / admin** (D-O-104).
  2. **Les données du serveur et les mots de passe enregistrés sont privés** (D-O-103).
  3. **Mise à jour en ligne et installation : HTTPS seulement, code toujours récupéré** (D-O-103).
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.96

- **Version :** 0.60.95 → 0.60.96 (2026-11-09)
- **Changements :**
  1. **Bouton œil dans les champs mot de passe : afficher ou masquer ce que l'on tape** (D-O-102).
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.95

- **Version :** 0.60.94 → 0.60.95 (2026-11-08)
- **Changements :**
  1. **Connexion derrière une adresse partagée : une faute de frappe ne bloque plus toute l'équipe** (D-O-101).
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.94

- **Version :** 0.60.93 → 0.60.94 (2026-11-08)
- **Changements :**
  1. **Preuves des plans de test : dépôt réparé, tout type de fichier, versions et liens réseau** (D-O-100).
- **Base de données :** ['Migration testing 7 (additive) : colonnes kind, link, link_size, version, history, updated_by, updated_at ajoutées à testing_evidence. Lignes existantes gardées.']

### Journal de mise à jour — 0.60.93

- **Version :** 0.60.92 → 0.60.93 (2026-11-08)
- **Changements :**
  1. **La journée du site et de la vitrine jouée par un curseur** (D-O-099).
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.92

- **Version :** 0.60.91 → 0.60.92 (2026-11-08)
- **Changements :**
  1. **Résumé Word des résultats d'un plan de test** (D-O-098).
- **Base de données :** ['Aucun changement de schéma.']


### Journal de mise à jour — 0.60.91

- **Version :** 0.60.90 → 0.60.91 (2026-11-08)
- **Changements :**
  1. **Vérification des requirements par les résultats d'essai** (D-O-097).
- **Base de données :** ['Aucun changement de schéma.']


### Journal de mise à jour — 0.60.90

- **Version :** 0.60.89 → 0.60.90 (2026-11-08)
- **Changements :**
  1. **Plans de test : un bundle par prototype testé, un résultat par test** (D-O-096).
  2. **Preuves en vrac : Word, Excel, PowerPoint, PDF, images, texte, zip** (D-O-096).
- **Base de données :** ['Testing : migration 6 (testing_bundles, testing_results, testing_evidence), additive.']


### Journal de mise à jour — 0.60.89

- **Version :** 0.60.88 → 0.60.89 (2026-11-07)
- **Changements :**
  1. **Classeurs Excel mal formés : un message, plus une erreur 500** (D-O-095).
  2. **Courriel test : seuls les liens de la plateforme sont cliquables** (D-O-095).
- **Base de données :** ['Aucun changement de schéma.']


### Journal de mise à jour — 0.60.88

- **Version :** 0.60.87 → 0.60.88 (2026-11-07)
- **Changements :**
  1. **Sceau des paquets : nombre d'itérations fixe** (D-O-094).
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.87

- **Version :** 0.60.86 → 0.60.87 (2026-11-07)
- **Changements :**
  1. **Courriel : Gmail 534 et lien vers Google** (D-O-093).
  2. **Classeurs Excel piégés refusés** (D-O-093).
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.86

- **Version :** 0.60.85 → 0.60.86 (2026-11-07)
- **Changements :**
  1. **Téléchargements : noms avec œ, —, €** (D-O-092).
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.85

- **Version :** 0.60.84 → 0.60.85 (2026-11-07)
- **Changements :**
  1. **Courriel : la vraie réponse du serveur** (D-O-091).
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.84

- **Version :** 0.60.83 → 0.60.84 (2026-11-07)
- **Changements :**
  1. **Connexion : plafond d'échecs par adresse IP** (D-O-090).
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.83

- **Version :** 0.60.82 → 0.60.83 (2026-11-07)
- **Changements :**
  1. **Exports Office toujours valides** (D-O-089).
  2. **Mise à jour en ligne : empreinte obligatoire** (D-O-089).
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.82

- **Version :** 0.60.81 → 0.60.82 (2026-11-07)
- **Changements :**
  1. **Invité : jamais la liste des comptes** (D-O-088).
  2. **Export PDF : images PNG bornées** (D-O-088).
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.81

- **Version :** 0.60.80 → 0.60.81 (2026-11-07)
- **Changements :**
  1. **Tour guidé : les flèches restent au champ** (D-O-087).
  2. **Mot de passe SMTP absent dit en clair** (D-O-087).
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.80

- **Version :** 0.60.79 → 0.60.80 (2026-11-07)
- **Changements :**
  1. **Admin → Courriel plus sûr à régler** (D-O-086) : étape SMTP nommée dans l'erreur, port qui suit le chiffrement, test refusé sur des changements non enregistrés, « Charger un réglage… ».
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.79

- **Version :** 0.60.78 → 0.60.79 (2026-11-07)
- **Changements :**
  1. **Supprimer une sauvegarde** (D-O-085) : « Supprimer… » sur chaque copie du code et chaque point de restauration, double confirmation, journal d'audit.
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.78

- **Version :** 0.60.77 → 0.60.78 (2026-11-07)
- **Changements :**
  1. **Adresses en plus derrière Traefik vérifiées** (D-O-084) : chaque adresse passée après la principale à `--traefik` doit répondre dans le DNS.
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.77

- **Version :** 0.60.76 → 0.60.77 (2026-11-07)
- **Changements :**
  1. **Tour guidé sur téléphone : la barre suit l'écran** (D-O-083) : « Plus » et « ▾ » recalculés quand le téléphone tourne ou quand la carte réduite se rouvre.
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.76

- **Version :** 0.60.75 → 0.60.76 (2026-11-07)
- **Changements :**
  1. **Mot de passe oublié consolidé** (D-O-082) : jeton jamais dans une adresse ni au journal, mot de passe SMTP oublié quand l'hôte ou le compte change, compteurs par IP purgés.
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.75

- **Version :** 0.60.74 → 0.60.75 (2026-11-07)
- **Changements :**
  1. **Formulaire de contact consolidé** (D-O-081) : plafond quotidien compté aux envois réussis, saut de ligne refusé, erreur SMTP au journal, OPTIONS derrière les mêmes barrières, message clair dans tous les navigateurs.
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.74

- **Version :** 0.60.73 → 0.60.74 (2026-11-07)
- **Changements :**
  1. **Formulaire de contact du site** (D-O-080) : passe par la démo, transmis par courriel au destinataire réglé dans Admin → Courriel.
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.73

- **Version :** 0.60.72 → 0.60.73 (2026-11-07)
- **Changements :**
  1. **Mot de passe oublié par courriel** (D-O-079) : lien à usage unique de 30 minutes, courriel par compte, Admin → Courriel (SMTP, coupé par défaut).
- **Base de données :** ['Migration core 19 : users.email (unique si rempli), table password_resets (additive).']

### Journal de mise à jour — 0.60.72

- **Version :** 0.60.71 → 0.60.72 (2026-11-07)
- **Changements :**
  1. **Tour guidé du site sur téléphone** (D-O-078) : barre compacte, « Plus », pastille repliée, bouton de la démo au lieu du QR.
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.71

- **Version :** 0.60.70 → 0.60.71 (2026-11-07)
- **Changements :**
  1. **Le projet sur son propre domaine** (D-O-077) : site https://dynamiteagile.ca, démo https://demo.dynamiteagile.ca ; `install.sh --traefik nouvelle ancienne` garde l'ancienne adresse.
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.70

- **Version :** 0.60.69 → 0.60.70 (2026-11-07)
- **Changements :**
  1. **Page d'installation : tour guidé** (D-O-076) : 6 étapes sur la page partagée, puis la démo en ligne et son code QR.
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.69

- **Version :** 0.60.68 → 0.60.69 (2026-11-07)
- **Changements :**
  1. **Tour guidé : le pointeur en anglais** : il cherche le texte traduit de l'artefact.
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.68

- **Version :** 0.60.67 → 0.60.68 (2026-11-06)
- **Changements :**
  1. **Le reste de l'interface en anglais** (D-O-073) : balayage de 280 écrans, ~700 traductions, gabarits pour les nombres.
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.67

- **Version :** 0.60.66 → 0.60.67 (2026-11-06)
- **Changements :**
  1. **Le Rover en anglais** (D-O-073) : le contenu de la démo se traduit à l'affichage (dictionnaire `static/i18n/demo_en_*.json`).
  2. **Tour guidé** : la carte suit le bouton FR | EN de la barre du haut.
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.66

- **Version :** 0.60.65 → 0.60.66 (2026-11-06)
- **Changements :**
  1. **FR | EN partout** (D-O-073) : dictionnaire d'affichage pour les écrans des modules ; la langue de l'invité reste dans son navigateur.
  2. **Tour guidé de l'invité** (D-O-074) : 16 étapes sur le Rover ; feuilles de temps de l'équipe en lecture.
  3. **Coûts et budget : importer et prompt IA** (D-O-075).
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.65

- **Version :** 0.60.64 → 0.60.65 (2026-11-06)
- **Changements :**
  1. **Diamond dans la vitrine** : accroche, « Voir les 11 outils » et une étape Diamond (09:00) dans la journée de l'équipe.
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.64

- **Version :** 0.60.63 → 0.60.64 (2026-11-06)
- **Changements :**
  1. **Correctif de l'accès invité** (D-O-072) : le paquet 0.60.63 était refusé par la mise à jour en ligne (« DELETE FROM memberships ») ; les Spaces de l'invité viennent maintenant du réglage, sans toucher aux membres.
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.63

- **Version :** 0.60.62 → 0.60.63 (2026-11-06)
- **Changements :**
  1. **Accès invité en lecture seule** (D-O-072) : « Entrer en invité » sans mot de passe, Spaces choisis par l'administrateur, aucune modification possible ; désactivé par défaut.
- **Base de données :** ['Aucun changement de schéma (réglage « guest » dans app_settings, compte « invite » créé à la première ouverture).']


### Journal de mise à jour — 0.60.62

- **Version :** 0.60.61 → 0.60.62 (2026-11-06)
- **Changements :**
  1. **Schémas Mermaid dans les exports PDF et Word** (D-O-071) : le schéma à la place du code, le code dessous en petit pour l'audit.
  2. **Correctif PDF** : les lignes d'un bloc de code ne se chevauchent plus.
- **Base de données :** ['Aucun changement de schéma.']


### Journal de mise à jour — 0.60.61

- **Version :** 0.60.60 → 0.60.61 (2026-11-06)
- **Changements :**
  1. **Coûts et budget dans Diamond** (D-O-070) : NRE, coût des pièces en prototype et en production, budget global du projet, version investisseurs.
- **Base de données :** ['Migration Diamond 9 (additive) : diamond_cost_settings, diamond_cost_nre, diamond_cost_parts.']


### Journal de mise à jour — 0.60.60

- **Version :** 0.60.59 → 0.60.60 (2026-11-06)
- **Changements :**
  1. **Diagrammes Mermaid dans Dynamite** (D-O-069) : flowchart, séquence et états dessinés par le moteur de la plateforme ; « Voir le code » pour auditer.
- **Base de données :** ['Aucun changement de schéma.']


### Journal de mise à jour — 0.60.59

- **Version :** 0.60.58 → 0.60.59 (2026-11-06)
- **Changements :**
  1. **Certificat : le dossier Documents** (D-O-068) : où copier le fichier, comment ouvrir le terminal, une commande qui marche de partout.
- **Base de données :** ['Aucun changement de schéma.']


### Journal de mise à jour — 0.60.58

- **Version :** 0.60.57 → 0.60.58 (2026-11-06)
- **Changements :**
  1. **Installation Windows : winget sans le Microsoft Store** (D-O-067) : Python et Git depuis la source winget.
- **Base de données :** ['Aucun changement de schéma.']


### Journal de mise à jour — 0.60.57

- **Version :** 0.60.56 → 0.60.57 (2026-11-06)
- **Changements :**
  1. **Installation Windows réparée** (D-O-066) : install.ps1 ne s'arrête plus sur « Parenthèse fermante manquante ».
- **Base de données :** ['Aucun changement de schéma.']


### Journal de mise à jour — 0.60.56

- **Version :** 0.60.55 → 0.60.56 (2026-11-06)
- **Changements :**
  1. **Page d'installation sans serveur Linux local** (D-O-065) : serveur en ligne ou PC Windows de l'équipe.
- **Base de données :** ['Aucun changement de schéma.']


### Journal de mise à jour — 0.60.55

- **Version :** 0.60.54 → 0.60.55 (2026-11-06)
- **Changements :**
  1. **La démo, c'est le Rover** (D-O-064) : le Space DEMO s'appelle « ROVER — la démo… », accueil centré sur le Rover, plan du Rover en premier.
- **Base de données :** ['Aucun changement de schéma.']


### Journal de mise à jour — 0.60.54

- **Version :** 0.60.53 → 0.60.54 (2026-11-06)
- **Changements :**
  1. **Le Rover, projet vivant** (D-O-063) : équipe en comptes inactifs, sprints, tickets, Change Management, Q&R, Test Plans, plan, heures, responsables.
- **Base de données :** ['Aucun changement de schéma ; données d'exemple ajoutées une fois dans DEMO (journal demo_life_loaded).']


### Journal de mise à jour — 0.60.53

- **Version :** 0.60.52 → 0.60.53 (2026-11-06)
- **Changements :**
  1. **Importer la réponse de l'IA : Compléter ou Tout remplacer** (D-O-062) : une partie manquante à la fois, ou une sauvegarde puis tout en une fois.
- **Base de données :** ['Aucun changement de schéma.']


### Journal de mise à jour — 0.60.52

- **Version :** 0.60.51 → 0.60.52 (2026-11-06)
- **Changements :**
  1. **Storyline → IA** (D-O-061) : « Copier pour l'IA » et « Importer la réponse de l'IA » ; Storyline du Rover ; Storytelling retiré de Tools.
- **Base de données :** ['Aucun changement de schéma.']



### Journal de mise à jour — 0.60.51

- **Version :** 0.60.50 → 0.60.51 (2026-11-06)
- **Changements :**
  1. **Storyline** (D-O-060) : Diamond → Storyline, l'usage du produit scène par scène avec 39 pictogrammes, avant l'arbre.
- **Base de données :** ['Migration diamond 8 : table `diamond_story_scenes` (additive).']

### Journal de mise à jour — 0.60.50

- **Version :** 0.60.49 → 0.60.50 (2026-11-05)
- **Changements :**
  1. **Exporter l'arbre et la structure** (D-O-059) : bouton « Exporter ▾ » sur chaque écran (draw.io, PowerPoint, Excel) ; PowerPoint à formes natives.
- **Base de données :** ['Aucun changement de schéma.']

### Journal de mise à jour — 0.60.49

- **Version :** 0.60.48 → 0.60.49 (2026-11-04)
- **Changements :**
  1. **Un seul Space, DEMO** (D-O-058) : HeadLamp + Rover, sans compte d'exemple ; « Cacher pour tous » ; HEADLAMP renommé DEMO.
- **Base de données :** ['app_settings « demo » {hidden} ; projects.key HEADLAMP → DEMO au démarrage (pas de migration de schéma).']

### Journal de mise à jour — 0.60.48

- **Version :** 0.60.47 → 0.60.48 (2026-11-04)
- **Changements :**
  1. **FR | EN dans la barre du haut** (D-O-057) ; thèmes seulement dans Paramètres.
- **Base de données :** []

### Journal de mise à jour — 0.60.47

- **Version :** 0.60.46 → 0.60.47 (2026-11-04)
- **Changements :**
  1. **Partager** en haut du site (D-O-056) : la page en cours, par la feuille du téléphone ou un menu (lien, courriel, texto, WhatsApp, LinkedIn, Facebook, X).
- **Base de données :** []

### Journal de mise à jour — 0.60.46

- **Version :** 0.60.45 → 0.60.46 (2026-11-04)
- **Changements :**
  1. **Exemple académique Rover** (D-O-055) : tous les modules remplis et documentés, à charger depuis la page d'installation ; idéation, Pugh et Kepner-Tregoe dans le Project Starter.
- **Base de données :** []

### Journal de mise à jour — 0.60.45

- **Version :** 0.60.44 → 0.60.45 (2026-11-04)
- **Changements :**
  1. **Documentation des modules** (D-O-054) : pourquoi, besoin, pas à pas, MVP 0 à MVP x et références, dans HeadLamp et sur le site.
- **Base de données :** []

### Journal de mise à jour — 0.60.44

- **Version :** 0.60.43 → 0.60.44 (2026-11-04)
- **Changements :**
  1. **Installation selon l'endroit et l'ordinateur** (D-O-053) : VPS, serveur local sans Internet ou PC Windows ; commandes Windows, macOS ou Linux ; install.sh --local.
- **Base de données :** []

### Journal de mise à jour — 0.60.43

- **Version :** 0.60.42 → 0.60.43 (2026-11-04)
- **Changements :**
  1. **Project Starter complet** (D-O-052) : backlog Agile par MVP et livrables du Generator ; un Space éprouvé sert de modèle à l'IA.
- **Base de données :** []

### Journal de mise à jour — 0.60.42

- **Version :** 0.60.41 → 0.60.42 (2026-11-04)
- **Changements :**
  1. **Le Space par défaut, tout l'environnement** (D-O-051) : Dashboard, recherche et feuille de temps sur le produit ; « Commencer » le règle.
- **Base de données :** []

### Journal de mise à jour — 0.60.41

- **Version :** 0.60.40 → 0.60.41 (2026-11-04)
- **Changements :**
  1. **Un Space, un produit** (D-O-050) : installation neuve vide sauf HeadLamp (bac à sable et bibliothèque de référence) ; chaque Space en vase clos.
- **Base de données :** []

### Journal de mise à jour — 0.60.40

- **Version :** 0.60.39 → 0.60.40 (2026-11-04)
- **Changements :**
  1. **Accueil en storyline** (D-O-049) : le besoin, puis la descente dans la mine jusqu'aux diamants ; HeadLamp ne se traduit pas.
- **Base de données :** []

### Journal de mise à jour — 0.60.39

- **Version :** 0.60.38 → 0.60.39 (2026-11-04)
- **Changements :**
  1. **Installation en 5 étapes** (D-O-048) : Linux ou Windows, un VPS vide (Hostinger, Oracle Cloud gratuit, DigitalOcean), l'adresse, la connexion, une commande.
- **Base de données :** []

### Journal de mise à jour — 0.60.38

- **Version :** 0.60.37 → 0.60.38 (2026-11-04)
- **Changements :**
  1. **Responsables des actions** (D-O-047) : DFMEA avec responsable, échéance, status ; « Suivre dans Agile » ; Mes actions Diamond ; Bob sait qui fait quoi.
- **Base de données :** ['diamond 7 : diamond_dfmea.action_owner_id, action_due, action_status, issue_id ; diamond_risks.issue_id']

### Journal de mise à jour — 0.60.37

- **Version :** 0.60.36 → 0.60.37 (2026-11-04)
- **Changements :**
  1. **Bob le mineur, plus sûr et plus rapide** (D-O-044) : une commande `dynamite`, fiche directive, recherche qui comprend une phrase et donne le meilleur lien.
- **Base de données :** []

### Journal de mise à jour — 0.60.36

- **Version :** 0.60.35 → 0.60.36 (2026-11-04)
- **Changements :**
  1. **Mise à jour en ligne** (D-O-045) : vérifier, lire, approuver, suivre la progression en direct ; dernière version et date sur la page d'installation.
- **Base de données :** []

### Journal de mise à jour — 0.60.35

- **Version :** 0.60.34 → 0.60.35 (2026-11-04)
- **Changements :**
  1. **Le pointeur et Bob le mineur** (D-O-043, D-O-044) : liens qui montrent le point d'intérêt ; clé en lecture seule par Space pour l'agent IA de l'équipe.
- **Base de données :** ["core 18 : table bot_tokens (clés d'agent hachées, Spaces, usages, révocation)"]

### Journal de mise à jour — 0.60.34

- **Version :** 0.60.33 → 0.60.34 (2026-11-04)
- **Changements :**
  1. **Installation selon le serveur** (D-O-042) : question Traefik sur la page, l'assistant IA confirme, install.sh détecte ; site web avec Diamond et les nouveautés.
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.33

- **Version :** 0.60.32 → 0.60.33 (2026-11-04)
- **Changements :**
  1. **Exporter Diamond** (D-O-041) : tableaux dans Excel, diagrammes dans draw.io, rapport dans Word, marque « DynamiteAgile · Co-Intelligence WorkFlow™ ».
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.32

- **Version :** 0.60.31 → 0.60.32 (2026-11-04)
- **Changements :**
  1. **Logo « DynamiteAgile »** (D-O-040) : un mot, deux couleurs, Baloo 2 servie par le serveur (2 Ko).
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.31

- **Version :** 0.60.30 → 0.60.31 (2026-11-04)
- **Changements :**
  1. **Plus léger sur le réseau** (D-O-039) : ETag et 304, gzip ; rechargement ~120 Ko au lieu de 1,5 Mo, première visite ~520 Ko.
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.30

- **Version :** 0.60.29 → 0.60.30 (2026-11-04)
- **Changements :**
  1. **Partager, 2e passe** (D-O-038) : lien copié à chaque choix, versions web (Gmail, Outlook, Messenger, WhatsApp, Telegram, Teams), code QR vers le téléphone.
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.29

- **Version :** 0.60.28 → 0.60.29 (2026-11-04)
- **Changements :**
  1. **Partager** (D-O-038) : feuille de partage du téléphone, ou lien, courriel, texto, Messenger, WhatsApp et Teams, depuis la barre du haut.
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.28

- **Version :** 0.60.27 → 0.60.28 (2026-11-04)
- **Changements :**
  1. **DFMEA complet** (D-O-037) : une ligne par fonction, l'essai clé relié, les bonnes pratiques de l'industrie en prévention, RAS justifié ; le Space étoilé ouvre chaque onglet ; About enrichi.
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.27

- **Version :** 0.60.26 → 0.60.27 (2026-11-04)
- **Changements :**
  1. **Téléphone, l'essentiel** (D-O-036) : Goldmine, Testing et feuille de temps en cartes ; Dynamite avec « + Page », « ✨ Avec l'IA », « Partager » ; Diamond, Gantt et Tools pour l'ordinateur.
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.26

- **Version :** 0.60.25 → 0.60.26 (2026-11-04)
- **Changements :**
  1. **Choix multiples** (D-O-035) : cocher plusieurs cases, puis « Appliquer » ou cliquer à côté ; la fenêtre ne se referme plus entre deux choix (pièces d'une fonction, colonnes du DFMEA).
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.25

- **Version :** 0.60.24 → 0.60.25 (2026-11-04)
- **Changements :**
  1. **Téléphones** (D-O-034) : barre compacte avec menu ☰ qui glisse de la gauche, une seule colonne, tableaux défilants, texte un peu plus petit, cibles tactiles de 44 px.
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.24

- **Version :** 0.60.23 → 0.60.24 (2026-11-04)
- **Changements :**
  1. **DFMEA → essai clé** (D-O-033) : dans Detection Controls, un essai de la Test Base par ligne, à choisir, changer ou retirer.
  2. **Commencer** : le fichier peut nommer l'essai clé de chaque ligne du DFMEA.
- **Base de données :** migration diamond 6 (colonne `diamond_dfmea.test_id`, additive).

### Journal de mise à jour — 0.60.23

- **Version :** 0.60.22 → 0.60.23 (2026-11-04)
- **Changements :**
  1. **La page reste où l'on regarde** : une sélection ou un changement ne fait plus sauter l'écran (Diamond, et toute nouvelle adresse dans le même onglet et le même Space).
  2. **Structure fonctionnelle** : le panneau d'un sous-système liste les pièces de ses fonctions tertiaires.
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.22

- **Version :** 0.60.21 → 0.60.22 (2026-11-04)
- **Changements :**
  1. **Commencer → Diamond préliminaire** (D-O-032) : arbre fonctionnel, structure, pièces, risques et DFMEA créés depuis le fichier, en « Brouillon IA ».
  2. **Commencer → plan de référence** : le Gantt du PDP dans Exploration, selon la durée et la taille de l'équipe.
  3. **Prompt de départ** : 26 questions surtout à cliquer (texte libre : le produit et les noms seulement), avec le calendrier et l'analyse fonctionnelle.
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.21

- **Version :** 0.60.20 → 0.60.21 (2026-11-04)
- **Changements :**
  1. **Un seul Space pour tous les onglets** : le Space choisi dans n'importe quel module suit dans les autres ; ☆ / ★ à côté de chaque liste de Spaces pour le Space par défaut.
  2. **Copier / Dupliquer un Space** : tout Diamond suit (arbre, structure, pièces, risques, DFMEA).
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.20

- **Version :** 0.60.19 → 0.60.20 (2026-11-04)
- **Changements :**
  1. **Diamond → Structure fonctionnelle : les pièces** (D-O-031) : chaque pièce étiquetée sur les fonctions qu'elle réalise ; vue « Pièces × fonctions » et conseils pour réduire la complexité et le coût.
  2. **Timesheet** : après un changement de Funding Space, un ancien code est montré « hors du Funding Space » et la semaine n'est soumise qu'une fois corrigée.
- **Base de données :** migration diamond 5 (tables `diamond_parts` et `diamond_part_functions`, additive).

### Journal de mise à jour — 0.60.19

- **Version :** 0.60.18 → 0.60.19 (2026-11-04)
- **Changements :**
  1. **Initiales automatiques** (D-O-030) : JDE d'après le nom, ADM pour admin, uniques, modifiables ; données aux comptes existants au démarrage.
  2. **Space par défaut** : corrigé, il ne revient plus en arrière (sauvegardes des réglages fusionnées) ; le wiki TOOLS n'est plus proposé.
- **Base de données :** aucune migration ; au démarrage, les comptes sans initiales en reçoivent (réglages personnels, rien d'autre ne change).

### Journal de mise à jour — 0.60.18

- **Version :** 0.60.17 → 0.60.18 (2026-11-04)
- **Changements :**
  1. **Prompt de départ** `starter.md` (D-O-019) : l'entrevue d'un assistant IA, 20 questions une à la fois, qui produit le fichier Project Starter ; valeurs permises et exemple tirés de l'outil.
  2. **Commencer** : étape « 1. Préparer le fichier avec un assistant IA », Copier le prompt / Télécharger, hors ligne aussi.
  3. **Site** : `starter.md` (FR / EN) et une section du guide.
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.17

- **Version :** 0.60.16 → 0.60.17 (2026-11-04)
- **Changements :**
  1. **Installation derrière Traefik** (D-O-029) : `install.sh --traefik <adresse>` pour un serveur où Traefik tient déjà les
     ports 80 et 443 (VPS Hostinger avec applications Docker) : Dynamite | Agile dans son conteneur, Traefik donne le HTTPS,
     rien d'autre ne bouge.
  2. **Noyau** : `trusted_proxies` ; derrière le proxy, l'adresse du visiteur et le HTTPS sont reconnus ; accès direct refusé.
  3. **Site** : dépannage « ports 80 ou 443 déjà pris » quand c'est Traefik.
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.16

- **Version :** 0.60.15 → 0.60.16 (2026-11-04)
- **Changements :**
  1. **Diamond → Golden Nuggets** (D-O-028) : vingt principes pour concevoir à partir des premiers principes (esprit TRIZ),
     l'algorithme en cinq étapes et les règles de conception de SpaceX et Tesla, chacun avec un exemple de l'industrie et
     son usage sur le projet ; recherche et thèmes.
  2. **Training** : topic DM-05 et son test.
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.15

- **Version :** 0.60.14 → 0.60.15 (2026-11-04)
- **Changements :**
  1. **Diamond → DFMEA** (D-O-027) : le Design FMEA AIAG-VDA sur les fonctions de l'arbre : trois niveaux aux en-têtes blanc,
     bleu et orange, chaîne effet / mode / cause, S / O / D, RPN et Action Priority côte à côte ; édition en place, lignes à
     ajouter, dupliquer, déplacer (Alt + flèches) et effacer ; colonnes masquables ; Depuis l'arbre, Depuis les risques ;
     conseils ; export CSV ; exemple de la lampe.
  2. **Légende AP** : page de formation (pourquoi l'AP, tableau complet, échelles S / O / D).
  3. **Training** : topic DM-04 et son test.
- **Base de données :** migration diamond 4 (table `diamond_dfmea`), additive.

### Journal de mise à jour — 0.60.14

- **Version :** 0.60.13 → 0.60.14 (2026-11-04)
- **Changements :**
  1. **Diamond → Risques projet** (D-O-026) : le registre des risques du projet, avant le DFMEA : « Si / alors / ce qui »,
     probabilité × impact (1 à 5), niveaux Faible / Moyen / Élevé / Critique, carte 5 × 5 maintenant et résiduelle, stratégie,
     action, responsable, échéance, lien vers une fonction et « À détailler dans le DFMEA », conseils, export CSV.
  2. **Training** : topic DM-03 et son test.
- **Base de données :** migration diamond 3 (table `diamond_risks`), additive.

### Journal de mise à jour — 0.60.13

- **Version :** 0.60.12 → 0.60.13 (2026-11-04)
- **Changements :**
  1. **Diamond → Structure fonctionnelle** (D-O-025) : le boundary diagram du produit, tiré de l'arbre fonctionnel :
     entrées à gauche, sorties à droite, vue générale par sous-systèmes, vue détaillée par fonctions tertiaires ; flux
     d'énergie, de matière et d'information (légende du cours), avec libellés ; glisser les blocs, relier en cliquant la
     cible ; conseils de la méthode ; exemple de la lampe de bureau.
  2. **Training** : topic DM-02 et son test.
- **Base de données :** migration diamond 2 (tables `diamond_ports`, `diamond_flows`, `diamond_positions`), additive.

### Journal de mise à jour — 0.60.12

- **Version :** 0.60.11 → 0.60.12 (2026-11-04)
- **Changements :**
  1. **Versions officielles** (D-O-024) : Admin → Update → Framework, bloc « Versions officielles » : lien vers la page des
     versions du site, avec votre version ; le paquet téléchargé se dépose ici ; une étape de revue par version, plusieurs
     versions d'un coup, « Plus tard » ; empreinte SHA-256 et fichiers modifiés à la main affichés. Données jamais touchées.
  2. **Site** : nouvelle page « Versions » (FR / EN) ; paquet construit à chaque publication.
  3. **Installation** : relancer la commande d'installation met à jour même après un paquet appliqué (copie `.patch`).
- **Base de données :** aucune migration.

### Journal de mise à jour — 0.60.11

- **Version :** 0.60.10 → 0.60.11 (2026-11-04)
- **Changements :**
  1. **Diamond 💎** (D-O-023) : nouvel onglet, à 1 000 m dans la mine, pour l'analyse fonctionnelle du produit.
  2. **Arbre fonctionnel** : fonction primaire à gauche, « comment » à droite, « quand » de haut en bas ; secondaires,
     tertiaires et fonctions techniques ; chemin critique, rétroaction, fonctions hors arbre ; glisser-déposer, Alt + flèches ;
     panneau de lecture (pourquoi ? comment ? quand ?) ; vue liste ; exemple « lampe de bureau connectée ».
- **Base de données :** migration diamond 1 (table `diamond_functions`), additive.

### Journal de mise à jour — 0.60.10

- **Version :** 0.60.09 → 0.60.10 (2026-11-04)
- **Changements :**
  1. **Serveur d'équipe sur un PC Windows** (D-O-022) : nouvelle destination « Sur un PC Windows de l'équipe » de la page
     d'installation (FR / EN). Dans PowerShell en administrateur, une commande installe Python et Git, récupère le code,
     crée le certificat HTTPS de l'équipe, règle la production, ouvre le pare-feu pour les réseaux privés seulement et
     crée la tâche qui démarre l'outil avec Windows. La relancer met à jour sans toucher aux données.
  2. **HTTPS sans domaine** : `tools/make_team_ca.py` crée l'autorité de certification de l'équipe et le certificat du PC ;
     chaque poste importe une fois `ca-dynamite.crt`.
  3. **Configuration** : `tools/write_config.py` règle `data/config.json` en ligne de commande ; `config.json` modifié dans
     le Bloc-notes (avec BOM) est accepté.
- **Base de données :** aucune migration.

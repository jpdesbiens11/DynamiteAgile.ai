"""0.60.145 (D-O-158): the English video of the guide shows an English interface -- the labels its screens used to leave in
French have their English, number templates included (« Ligne(s) 1, 8, 14 : … » with one # for the list, i18n_dom.js)."""
import json
import unittest
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent


def dictionary(prefix):
    out = {}
    for path in sorted((BASE / "static" / "i18n").glob(prefix + "_*.json")):
        out.update(json.loads(path.read_text(encoding="utf-8")))
    return out


class I18nTemplatesTest(unittest.TestCase):
    def test_labels_of_the_guide_screens_have_their_english(self):
        en = dictionary("en")
        for fr in ("Copiez le prompt (bouton ci-dessous).", "Requirements et besoins (#)", "Nouveautés dans mes Spaces (#)",
                   "Toutes les pages (#)", "✓ Appliqué : # nouveau(x), # modifié(s), textes traduits en anglais : #.",
                   "Ligne(s) # : action en retard sur son échéance.", "Colonnes (# masquée(s))", "# lignes · # nouveautés",
                   "Création ×#", "modifiée par", "des # derniers jours", "Comment lire et modifier l'arbre"):
            self.assertIn(fr, en)
            if not fr.startswith("Création"):  # « Creation ×# »: the same word in both languages
                self.assertNotEqual(fr, en[fr])
            self.assertEqual(fr.count("#"), en[fr].count("#"), fr)

    def test_the_rover_name_has_its_english(self):
        self.assertEqual("Rover — autonomous learning robot", dictionary("demo_en")["Rover — véhicule autonome d'apprentissage"])

    def test_list_template_and_reload_are_in_the_scripts(self):
        dom = (BASE / "static" / "js" / "tools" / "i18n_dom.js").read_text(encoding="utf-8")
        self.assertIn("LIST", dom)
        self.assertIn("DA.i18nAdd", dom)
        imp = (BASE / "static" / "js" / "tools" / "aipack_import.js").read_text(encoding="utf-8")
        self.assertIn("DA.i18nReload()", imp)
        self.assertIn("DA.i18nAdd(data.english)", imp)
        self.assertIn('"dash.sub_space"', (BASE / "static" / "js" / "tools" / "i18n.js").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()

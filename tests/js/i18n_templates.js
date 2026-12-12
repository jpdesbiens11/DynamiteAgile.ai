/* 0.60.145 (D-O-158): the number templates of the English display (static/js/tools/i18n_dom.js) -- one # per number, or one #
   for a list of numbers (« Ligne(s) 1, 8, 14 : … »).
     node tests/js/i18n_templates.js   (prints "i18n_templates OK" or the failures) */
const fs = require("fs"), path = require("path");
const src = fs.readFileSync(path.join(__dirname, "..", "..", "static", "js", "tools", "i18n_dom.js"), "utf8");
const body = src.match(/const NUM = [\s\S]*?\n  }\n/)[0];
const norm = (s) => s.replace(/\s+/g, " ").trim();
const dict = new Map([
  ["Ligne(s) # : action en retard sur son échéance.", "Row(s) #: action past its due date."],
  ["# pièces", "# parts"], ["Exécutions (#)", "Runs (#)"], ["# lignes · # nouveautés", "# lines · # new"],
  ["Pression de # bar à # °C", "Pressure of # bar at # °C"]]);
const template = new Function("dict", "norm", body + "\nreturn template;")(dict, norm);
const cases = [
  ["Ligne(s) 1, 8, 14, 20 : action en retard sur son échéance.", "Row(s) 1, 8, 14, 20: action past its due date."],
  ["Ligne(s) 3 : action en retard sur son échéance.", "Row(s) 3: action past its due date."],
  ["23 pièces", "23 parts"], ["Exécutions (0)", "Runs (0)"], ["311 lignes · 12 nouveautés", "311 lines · 12 new"],
  ["Pression de 2,5 bar à 40 °C", "Pressure of 2,5 bar at 40 °C"],  // a decimal comma is one number, not a list
  ["Rien de connu ici", null], ["Ligne(s) 4 : autre chose.", null]];
const bad = cases.filter(([fr, en]) => template(fr) !== en).map(([fr, en]) => fr + " → " + template(fr) + " (expected " + en + ")");
if (bad.length) { console.log("i18n_templates FAILED\n" + bad.join("\n")); process.exit(1); }
console.log("i18n_templates OK");

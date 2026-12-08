/* Writes the workbook of the stand-alone Gantt file in Node (standalone_write.js, standalone_sheets.js):
   stdin {data, project, rules, today} -> stdout the .xlsx in base64, or {error}. Called by tests/test_exploration_html.py,
   which reads it back and compares it with « Exporter : Excel » of the server, cell by cell. */
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

global.DA = { exploration: {} };
const root = path.join(__dirname, "..", "..", "static", "js", "exploration");
["standalone_write.js", "standalone_sheets.js"].forEach((name) => {
  vm.runInThisContext(fs.readFileSync(path.join(root, name), "utf8"), { filename: name });
});
const input = JSON.parse(fs.readFileSync(0, "utf8"));
try {
  const bytes = global.DA.exploration.planWorkbook(input.data, input.project, input.rules, input.today);
  process.stdout.write(Buffer.from(bytes).toString("base64"));
} catch (err) {
  process.stdout.write(JSON.stringify({ error: err.stack }));
}

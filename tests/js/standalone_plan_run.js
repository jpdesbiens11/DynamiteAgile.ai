/* Runs the Excel viewer's plan computation of the stand-alone Gantt (standalone_plan.js, standalone_build.js) in Node:
   stdin {sheets, base, rules, today} -> stdout {data, report, problems}, or {error}. Called by
   tests/test_exploration_html.py, which compares the result with the server's plan. */
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

global.DA = { exploration: {} };
const root = path.join(__dirname, "..", "..", "static", "js", "exploration");
["standalone_plan.js", "standalone_build.js"].forEach((name) => {
  vm.runInThisContext(fs.readFileSync(path.join(root, name), "utf8"), { filename: name });
});
const input = JSON.parse(fs.readFileSync(0, "utf8"));
let out;
try {
  out = global.DA.exploration.standaloneBuild(input.sheets, input.base, input.rules, input.today);
} catch (err) {
  out = { error: err.message };
}
process.stdout.write(JSON.stringify(out));

/* Guide Co-Intelligence (tools/guide_ia): the video, played on the real platform. A fresh development server (make.py) receives the
   Rover pass by pass: « Commencer » with the starter file, then the « Paquet IA » screen with each answer of the AI agent, built
   at that moment by passes.py from what the Space holds. Every scene is captured (rec_lib.js); stills for the PDF and the slides.

   node tools/guide_ia/record.js --port 8095 --lang fr --out /tmp/guide_ia/fr --zips /tmp/guide_ia/zips [--voice beats.json]
   --voice: the length of each beat of the voice-over (narrate.py synth); each beat then stays on screen until its voice has finished. */
"use strict";

const path = require("path");
const fs = require("fs");
const { execFileSync } = require("child_process");
const { chromium } = require("playwright");
const { Recorder } = require("./rec_lib");
const C = require("./rec_cards");
const TXT = require("./video_text.json");

const ARGS = Object.fromEntries(process.argv.slice(2).reduce((acc, a, i, all) => (a.startsWith("--") ? acc.concat([[a.slice(2), all[i + 1]]]) : acc), []));
const PORT = ARGS.port, L = ARGS.lang || "fr", OUT = ARGS.out, ZIPS = ARGS.zips;
const BASE = "http://127.0.0.1:" + PORT;
const ROOT = path.resolve(__dirname, "..", "..");
const SHOTS = path.join(OUT, "shots");
const KEY = "ROVER";
const t = (o) => o[L];
const badge = (n) => (L === "fr" ? "Passe " : "Pass ") + n;
const problems = [];

let page, rec;

/* ---------- helpers ---------- */
async function go(hash, ms = 1500, caption) {  // the caption changes as the new screen appears
  await rec.until();  // the voice-over finishes what it says about this screen first
  await page.evaluate((h) => { location.hash = h; }, hash);
  await page.waitForTimeout(caption ? 650 : ms);
  if (caption) { await say(caption); await page.waitForTimeout(Math.max(0, ms - 1100)); }
  await nullCheck(hash);
}

async function nullCheck(where) {  // the platform never shows « null » or « undefined »
  const bad = await page.evaluate(() => {
    const ov = document.getElementById("gi-ov");
    const text = Array.from(document.body.children).filter((n) => n !== ov).map((n) => n.innerText || "").join("\n");
    return (text.match(/(^|\n)\s*(null|undefined)\s*(\n|$)/g) || []).length;
  });
  if (bad) problems.push(where + ": « null » or « undefined » shown " + bad + " time(s)");
  await frenchCheck(where);
}

const french = {};  // English video: the French still shown, by screen (french.json), to complete the dictionaries
async function frenchCheck(where) {
  if (L !== "en") return;
  const left = await page.evaluate(() => {
    const FR = /\b(le|la|les|des|du|un|une|est|pour|avec|dans|sur|qui|que|et|au|aux|ou|ce|cette|vos|votre|mes|mon|ma|moi|chaque|pas|sont|aucun|aucune|tous|toutes|ne|par|sans|ici|voir|fichier|choisir|ouverts|essais|nouveau|nouvelle)\b/i;
    const ACC = /[àâçéèêëîïôûùœ]/;
    return (window.DA && DA.i18nScan ? DA.i18nScan() : []).map(([, shown]) => shown)
      .filter((shown) => (ACC.test(shown) || FR.test(shown)) && /[a-zà-ü]{3}/i.test(shown));
  });
  left.forEach((s) => { if (!(s in french)) french[s] = where; });
}

async function say(key, ms) {
  const c = TXT.captions[key];
  await rec.mark(key);
  await rec.say(badge(c.pass), c[L]);
  if (ms) await rec.wait(ms);
}

const read = (key) => Math.max(3200, TXT.captions[key][L].length * 62);  // time to read a caption

async function shot(name) {
  await frenchCheck("still " + name);
  fs.mkdirSync(SHOTS, { recursive: true });
  await rec.shot(path.join(SHOTS, name + ".jpg"));
}

function buildPass(n) {  // the AI agent's answer, from what the Space holds now
  execFileSync("python3", [path.join(ROOT, "tools", "guide_ia", "passes.py"), "--port", String(PORT), "--key", KEY, "--pass", String(n),
    "--out", ZIPS], { cwd: ROOT, stdio: ["ignore", "ignore", "inherit"] });
  return path.join(ZIPS, n === 0 ? "pass0_starter.json" : "pass" + n + "_reponse_IA.zip");
}

async function choose(locator, file) {  // a click that opens the file chooser, as a person does
  const [chooser] = await Promise.all([page.waitForEvent("filechooser"), rec.click(locator, 200)]);
  await chooser.setFiles(file);
}

async function passCard(n, ms = 2600) {
  await rec.say(null, null);
  await rec.mark("card" + n);
  await rec.card(C.pass(t(TXT.passes)[n], ""), ms);
}

async function chat(lines, ms) {
  const a = t(TXT.ai);
  await rec.mark("chat_" + lines[0][1].split("_")[0]);  // chat_p0, chat_p1, chat_pn
  await rec.card(C.chat(a, lines.map(([who, key]) => [who, a[key]])), ms);
}

/* ---------- the import of one answer on the « Paquet IA » screen ---------- */
async function importPass(n, opts = {}) {
  const zip = buildPass(n);
  await go("#/aipack/" + KEY, 1600);
  const drop = page.locator(".aip-drop");
  await drop.scrollIntoViewIfNeeded();
  if (opts.caption) await say(opts.caption);
  await choose(drop, zip);
  const counts = page.locator(".aip-counts");
  await counts.waitFor({ timeout: 60000 });
  await page.waitForTimeout(500);
  await nullCheck("preview of pass " + n);
  if (opts.preview) { await say(opts.preview); await rec.highlight(counts, read(opts.preview)); }
  else await rec.highlight(counts, 1500);
  if (opts.still) await shot(opts.still);
  if (opts.updates) {
    await rec.click(page.locator(".aip-bulk .btn").first(), 900);
  }
  await rec.click(page.locator('[data-new="0.60.144-aipack-apply"]'), 300);
  await page.locator(".aip-done").waitFor({ timeout: 120000 });
  await page.waitForTimeout(400);
  await nullCheck("pass " + n + " applied");
  if (opts.apply) await say(opts.apply);
  await rec.highlight(page.locator(".aip-done"), opts.apply ? read(opts.apply) : 1600);
  if (opts.doneStill) await shot(opts.doneStill);
}

/* ---------- scenes ---------- */
async function intro() {
  await rec.cardOn(C.title(t(TXT.title)));
  await rec.wait(700);
  await rec.mark("title");
  await rec.wait(4900);
  await rec.mark("loop");
  await rec.card(C.loop(t(TXT.loop)), 8200);
}

async function pass0() {
  await passCard(0);
  await say("start");
  const card = page.locator('[data-new="0.60.07-starter-dashboard"]');
  if (await card.count()) {  // a new installation: the Dashboard's « Commencer ici » card
    await rec.highlight(card, 1800);
    await rec.click(card.locator("a, button").first(), 1800);
  } else await go("#/admin/start", 1800);
  const copy = page.locator(".starter-prompt .btn-primary");
  await rec.highlight(page.locator(".starter-prompt"), 1800);
  await rec.click(copy, 900);
  await shot("p0_prompt");
  await rec.wait(read("start") - 3000);
  await rec.say(null, null);
  await chat([["you", "p0_in"], ["ai", "p0_out"]], 6800);
  const file = buildPass(0);
  const input = page.locator('input[type=file][accept=".json,application/json"]');
  await input.scrollIntoViewIfNeeded();
  await say("check");
  await choose(input, file);
  const create = page.locator(".form-actions .btn-primary").last();
  await create.waitFor({ timeout: 30000 });
  await page.waitForTimeout(600);
  await rec.scroll("+380", 1600);
  await rec.wait(1200);
  await shot("p0_check");
  await rec.scroll("+520", 1800);
  await rec.wait(read("check") - 4200);
  await say("create");
  await rec.click(create, 300);
  const done = page.locator('[data-new="0.60.07-starter-done"]');
  await done.waitFor({ timeout: 60000 });
  await page.waitForTimeout(700);
  await done.scrollIntoViewIfNeeded();
  await rec.wait(read("create"));
  await say("accounts");
  await rec.highlight(page.locator(".temp-password").first().locator("xpath=ancestor::table"), read("accounts"));
  await shot("p0_accounts");
}

async function tour() {
  await go("#/dashboard", 2000, "dash");
  await rec.wait(read("dash"));
  await shot("p0_dashboard");
  await go("#/timesheet/projets", 1800, "time");
  await rec.highlight(page.locator("table").first(), 1800);
  const codes = page.locator("table").nth(1);
  await rec.scroll("+520", 1600);
  await rec.wait(Math.max(800, read("time") - 3600));
  await shot("p0_timesheet");
  void codes;
  await go("#/diamond/" + KEY + "/story", 2000, "story");
  await rec.wait(read("story"));
  await shot("p0_story");
}

async function pass1() {
  await passCard(1);
  await go("#/aipack/" + KEY, 1800, "pack");
  const packCard = page.locator('[data-new="0.60.144-aipack"]');
  await rec.highlight(packCard.locator("fieldset").first(), 1700);
  await shot("p1_pack");
  await rec.wait(Math.max(600, read("pack") - 1700));
  const download = page.locator('[data-new="0.60.144-aipack-export"]');
  await say("pack_dl");
  const [dl] = await Promise.all([page.waitForEvent("download"), rec.click(download, 300)]);
  await dl.path();
  await rec.wait(read("pack_dl") - 1000);
  await rec.say(null, null);
  await chat([["you", "p1_in"], ["ai", "p1_out"]], 6800);
  await importPass(1, { caption: "import", preview: "preview", apply: "apply", still: "p1_preview", doneStill: "p1_done" });
  // the links: a requirement, then the test that proves it
  const req = await page.evaluate(async (key) => {
    const p = (await DA.api.get("/api/projects")).projects.find((x) => x.key === key);
    const list = await DA.api.get("/api/agile/p/" + p.id + "/issues?bucket=goldmine");
    return (list.issues || list.items || []).find((i) => (i.title || "").indexOf("obstacle de 10 cm") >= 0);
  }, KEY).catch(() => null);
  if (!req) problems.push("requirement « obstacle de 10 cm » not found");
  await go(req ? "#/goldmine/" + KEY + "/issue/" + req.number : "#/goldmine/" + KEY, 2000);
  const link = page.locator(".gm-block a.xref").first();
  await link.scrollIntoViewIfNeeded();
  await rec.scroll("+120", 700);
  await say("links");
  await rec.highlight(link.locator("xpath=ancestor::div[contains(@class,'gm-row')]"), 2600);
  await shot("p1_requirement");
  await rec.click(link, 2200);
  await nullCheck("test page");
  await rec.wait(Math.max(1200, read("links") - 4800));
  await shot("p1_test");
}

async function pass2() {
  await passCard(2);
  await chat([["ai", "pn_out"]], 4200);
  await importPass(2, { caption: "pass2" });
  await go("#/diamond/" + KEY + "/ftree", 2400, "tree");
  await rec.scroll("+420", 2600);
  await rec.wait(1000);
  await shot("p2_tree");
  await rec.scroll("+420", 2600);
  await rec.wait(Math.max(600, read("tree") - 6000));
}

async function pass3() {
  await passCard(3);
  await importPass(3, { caption: "pass3" });
  await go("#/diamond/" + KEY + "/fstructure", 2600, "struct");
  await rec.scroll("+560", 2400);
  await rec.wait(Math.max(1200, read("struct") - 2400));
  await shot("p3_structure");
  await go("#/diamond/" + KEY + "/dfmea", 2600, "dfmea");
  const essential = page.locator("button:visible", { hasText: /^(Essentiel|Essential)/ }).first();
  if (await essential.count()) await rec.click(essential, 1200);
  const test = page.locator("a.dm-fm-test-link").first();
  await test.scrollIntoViewIfNeeded();
  await rec.wait(600);
  await rec.highlight(test.locator("xpath=ancestor::td[1]"), 2400);
  await shot("p3_dfmea");
  await rec.wait(Math.max(600, read("dfmea") - 3600));
}

async function pass4() {
  await passCard(4);
  await importPass(4, { caption: "pass4" });
  const id = await page.evaluate(async (key) => {
    const p = (await DA.api.get("/api/projects")).projects.find((x) => x.key === key);
    const tree = await DA.api.get("/api/dynamite/p/" + p.id + "/pages");
    const hit = tree.pages.find((x) => x.title === "Test Plan de validation");
    return hit ? hit.id : null;
  }, KEY);
  await go("#/dynamite/" + KEY + (id ? "/page/" + id : ""), 2200, "pages");
  await rec.scroll("+380", 2000);
  const link = page.locator("main a.xref").first();
  if (await link.count()) await rec.highlight(link.locator("xpath=ancestor::*[self::li or self::p or self::tr][1]"), 2200);
  await shot("p4_page");
  await rec.wait(Math.max(600, read("pages") - 4200));
  await go("#/agile/" + KEY + "/backlog", 2200, "backlog");
  await rec.scroll("+300", 1800);
  await shot("p4_backlog");
  await rec.wait(Math.max(600, read("backlog") - 1800));
}

async function pass5() {
  await passCard(5);
  await importPass(5, { caption: "pass5", preview: "stable", updates: true, still: "p5_preview" });
  await go("#/changes/" + KEY, 2200, "changes");
  await rec.highlight(page.locator("table").first(), read("changes"));
  await shot("p5_changes");
  await go("#/diamond/" + KEY + "/ftree", 2400, "english");
  const lang = page.locator(".tb-lang");
  await rec.click(lang, 2600);
  await rec.scroll("+300", 1400);
  await shot(L === "fr" ? "p5_english" : "p5_french");
  await rec.wait(1400);
  await rec.click(page.locator(".tb-lang"), 2200);
  await rec.wait(Math.max(400, read("english") - 7600));
}

async function outro() {
  await rec.say(null, null);
  await rec.mark("review");
  await rec.card(C.review(t(TXT.review)), 7800);
  await rec.mark("end");
  await rec.cardOn(C.end(t(TXT.end)));
  await rec.wait(5200);
  await rec.until();
  await rec.wait(1200);
}

/* ---------- run ---------- */
(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1440, height: 810 }, deviceScaleFactor: 2, bypassCSP: true, acceptDownloads: true,
    locale: L === "fr" ? "fr-CA" : "en-CA" });
  await context.grantPermissions(["clipboard-read", "clipboard-write"], { origin: BASE });
  page = await context.newPage();
  page.on("dialog", (d) => d.accept());
  page.on("pageerror", (e) => problems.push("page error: " + e.message));
  page.on("response", (r) => { if (r.status() >= 500) problems.push("HTTP " + r.status() + " " + r.url()); });
  const login = await page.request.post(BASE + "/api/login", { data: { username: "admin", password: "admin" } });
  if (!login.ok()) throw new Error("login " + login.status());
  await page.goto(BASE + "/#/dashboard");
  await page.waitForFunction(() => window.DA && DA.api && DA.session, null, { timeout: 20000 });
  await page.evaluate(async (lang) => {
    await DA.api.put("/api/admin/demo", { hidden: true });
    await DA.api.put("/api/me/prefs", { language: lang, debuter_done: true });
  }, L);
  await page.reload();  // the same address: only a reload applies the language just saved
  await page.waitForFunction((lang) => window.DA && DA.lang && DA.lang() === lang, L, { timeout: 20000 });
  await page.waitForTimeout(1800);
  rec = new Recorder(page, OUT);
  if (ARGS.voice) rec.setVoice(JSON.parse(fs.readFileSync(ARGS.voice, "utf8")).beats);
  await rec.overlay();
  await rec.start();
  const scenes = (ARGS.scenes || "intro,pass0,tour,pass1,pass2,pass3,pass4,pass5,outro").split(",");
  const all = { intro, pass0, tour, pass1, pass2, pass3, pass4, pass5, outro };
  try {
    for (const s of scenes) {
      const t0 = Date.now();
      await all[s]();
      console.log("scene", s, ((Date.now() - t0) / 1000).toFixed(1) + " s");
    }
  } catch (err) {
    problems.push("FAILED: " + err.message);
    await page.screenshot({ path: path.join(OUT, "failure.png") }).catch(() => {});
  }
  const frames = await rec.stop();
  console.log("frames", frames);
  problems.forEach((p) => console.log("PROBLEM", p));
  fs.writeFileSync(path.join(OUT, "problems.txt"), problems.join("\n") + "\n");
  if (L === "en") fs.writeFileSync(path.join(OUT, "french.json"), JSON.stringify(french, null, 1));
  await browser.close();
  process.exit(problems.some((p) => p.startsWith("FAILED")) ? 1 : 0);
})();

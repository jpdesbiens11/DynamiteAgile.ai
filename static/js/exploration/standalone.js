/* Exploration (0.60.144, D-O-157): the Gantt in one HTML file, to send to people who have no account (a director, a
   partner team). modules/exploration/standalone.py writes the file: the styles and scripts of the plan screen, the
   plan itself (JSON in #da-standalone), the flags and icons as data: addresses, and the part of the English dictionary
   the plan needs. This script stands in for the server: DA.api.get of the plan answers from the file, every write is
   refused (read only), the dictionary of i18n_dom.js is served from the file. Nothing is fetched from the network.
   On the platform this script is never loaded.
   0.60.145 (D-O-158): the file is also a viewer of the plan's Excel workbook (the format of « Exporter : Excel ») --
   « Ouvrir un Excel… » (or drop it on the page) draws that workbook (standalone_xlsx.js, standalone_build.js),
   « Recharger » reads it again after a change in Excel, « Excel » gives the workbook of the plan shown, « Enregistrer
   ce HTML » writes a new single file that holds the plan shown and its workbook. */
(function () {
  "use strict";

  const node = document.getElementById("da-standalone");
  if (!node) return;
  const B = JSON.parse(node.textContent);
  const { el, clear } = DA;
  const EX = DA.exploration = DA.exploration || {};
  const assets = B.assets || {};
  const words = () => B.words[DA.lang ? DA.lang() : "fr"] || B.words.fr;
  let pristine = "", handle = null, report = null;

  DA.standalone = B;
  DA.assetUrl = (path) => (Object.prototype.hasOwnProperty.call(assets, path) ? assets[path] : path);
  DA.mark = (key) => DA.assetUrl("/img/marks/" + key + ".svg");
  DA.myItems = () => false;
  DA.session = { user: { id: 0, display_name: "", is_guest: true },
    projects: [{ id: B.project.id, key: B.project.key, name: B.project.name, description: "", role: "reader" }] };
  DA.spaces = { withStar: (n) => n, allLink: () => null, sidebar: () => null, enter: () => false, workKey: () => B.project.key };
  DA.roleBadge = DA.roleBadge || (() => null);

  const refuse = () => Promise.reject(new DA.ApiError(403, words().readonly));
  const copy = (value) => JSON.parse(JSON.stringify(value));
  DA.api = { get: (url) => (/\/plan$/.test(url) ? Promise.resolve(copy(B.plan)) : refuse()),
    post: refuse, put: refuse, patch: refuse, del: refuse, upload: refuse, download: refuse };

  /* i18n_dom.js asks for /i18n/en_n.json and /api/i18n/spaces: the file holds what this plan needs */
  const json = (value) => Promise.resolve(new Response(JSON.stringify(value), { headers: { "Content-Type": "application/json" } }));
  window.fetch = (url) => {
    const u = String(url);
    if (u === "/i18n/en_1.json") return json(B.dictionary || {});
    if (u.indexOf("/i18n/") === 0) return json({});
    if (u.indexOf("/api/i18n/spaces") === 0) return json({ pairs: {} });
    return Promise.reject(new TypeError(words().readonly));
  };

  /* ---------- files ---------- */
  const today = () => { const d = new Date(); return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10); };
  function toBase64(bytes) {
    let s = "";
    for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
    return btoa(s);
  }
  const fromBase64 = (text) => Uint8Array.from(atob(text), (c) => c.charCodeAt(0));
  function save(blob, name) {
    const a = el("a", { href: URL.createObjectURL(blob), download: name });
    document.body.append(a);
    a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
  }

  async function load(file) {
    const w = words();
    try {
      const bytes = new Uint8Array(await file.arrayBuffer());
      const sheets = await EX.readXlsx(bytes);
      const out = EX.standaloneBuild(sheets, B.plan, B.rules, today());
      B.plan = out.data;
      B.excel = toBase64(bytes);
      B.excel_name = file.name;
      B.source = { name: file.name, read_on: today() };
      title(out.project, file.name);
      report = { rows: out.report, problems: out.problems };
      DA.toast(w.loaded.replace("#", out.data.tasks.length), "success");
    } catch (err) {
      report = { rows: [], problems: [file.name + " : " + err.message] };
    }
    paint();
    DA.views.exploration(document.getElementById("main"), [B.project.key, "plan"]);
  }

  /* 0.60.147: the title follows the workbook opened -- its « Lisez-moi » title, else the file name -- never the plan
     the HTML file was first written with. The key stays the route of the screen (DA.views.exploration). */
  function title(found, fileName) {
    const name = (found && found.name) || String(fileName || "").replace(/\.xlsx$/i, "").replace(/\s*\(\d+\)$/, "")
      .replace(/[_]+/g, " ").trim() || B.project.name;
    B.project.name = name;
    B.project.label = found ? found.key : "";
    DA.session.projects[0].name = name;
    document.title = name + " — Gantt";
  }

  async function pick() {
    if (window.showOpenFilePicker) {
      try {
        [handle] = await window.showOpenFilePicker({ types: [{ description: "Excel",
          accept: { "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": [".xlsx"] } }] });
        return load(await handle.getFile());
      } catch (err) {
        if (err && err.name === "AbortError") return null;
        handle = null;  // file:// refused in this browser: the classic way below
      }
    }
    const input = el("input", { type: "file", accept: ".xlsx", hidden: "" });
    input.addEventListener("change", () => { if (input.files[0]) load(input.files[0]); input.remove(); });
    document.body.append(input);
    input.click();
    return null;
  }

  function saveHtml() {
    const bundle = Object.assign({}, B, { exported_on: B.source ? B.source.read_on : B.exported_on });
    const text = JSON.stringify(bundle).replace(/</g, "\\u003c").replace(/>/g, "\\u003e").replace(/&/g, "\\u0026")
      .replace(/\u2028/g, "\\u2028").replace(/\u2029/g, "\\u2029");
    const open = '<script type="application/json" id="' + node.id + '">';  // never written whole here: the JSON block is the first
    const at = pristine.indexOf(open);
    const end = pristine.indexOf("<" + "/script>", at);
    const esc = (v) => String(v).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    const head = pristine.slice(0, at).replace(/<title>[\s\S]*?<\/title>/, "<title>" + esc(document.title) + "<" + "/title>");
    const html = "<!DOCTYPE html>\n" + head + open + text + pristine.slice(end);
    save(new Blob([html], { type: "text/html" }), B.project.key + "_gantt_" + today() + ".html");
  }

  function downloadExcel() {
    if (!B.excel) return;
    save(new Blob([fromBase64(B.excel)], { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" }),
      B.excel_name || B.project.key + "_exploration.xlsx");
  }

  /* ---------- bar ---------- */
  function bar() {
    const w = words();
    const lang = DA.lang();
    const pickLang = (value, label) => el("button", { type: "button", class: "btn btn-small" + (lang === value ? " btn-primary" : ""),
      "aria-pressed": String(lang === value), onclick: () => { try { localStorage.setItem("da.standalone.lang", value); }
        catch (e) { /* private window */ } DA.setLanguage(value); } }, label);
    const btn = (label, title, onclick, extra) => el("button", Object.assign({ type: "button", class: "btn btn-small exs-btn", title, onclick }, extra || {}), label);
    const source = B.source ? w.source + " " + B.source.name + " · " + w.read + " " + B.source.read_on
      : B.blank ? w.blankHint : w.asof + " " + B.exported_on + " · " + w.by + " " + B.exported_by;
    // 0.60.146: the platform's top bar and logo (app.js), in the Carnet theme of the file
    return el("header", { class: "topbar exs-bar", "data-no-i18n": "" },
      el("span", { class: "da-logo" }, el("img", { class: "brand-mark", src: DA.assetUrl("/favicon.svg"), alt: "" }),
        el("span", { class: "brand", role: "img", "aria-label": "Dynamite Agile" },
          el("span", { class: "brand-dynamite" }, "Dynamite"), el("span", { class: "brand-agile" }, "Agile"))),
      el("span", { class: "exs-title" }, (B.project.label === undefined ? B.project.key : B.project.label)
        ? (B.project.label === undefined ? B.project.key : B.project.label) + " · " + B.project.name : B.project.name),
      el("span", { class: "exs-meta" }, source),
      el("span", { class: "exs-ro", title: w.readonlyTip }, w.badge),
      el("span", { class: "exs-actions", "data-new": "0.60.145-excel-viewer" },
        btn(w.open, w.openTip, pick),
        handle ? btn(w.reload, w.reloadTip, async () => load(await handle.getFile())) : null,
        B.excel ? btn("Excel", w.excelTip, downloadExcel) : null,
        btn(w.saveHtml, w.saveTip, saveHtml)),
      el("span", { class: "exs-langs", role: "group", "aria-label": "FR | EN" }, pickLang("fr", "FR"), pickLang("en", "EN")));
  }

  function notice() {
    if (!report || (!report.rows.length && !report.problems.length)) return null;
    const w = words();
    return el("div", { class: "exs-notice", role: "alert", "data-no-i18n": "" },
      el("button", { type: "button", class: "exs-close", "aria-label": w.close, onclick: () => { report = null; paint(); } }, "×"),
      el("b", null, w.problems),
      el("ul", null, report.problems.map((p) => el("li", null, p)),
        report.rows.map((r) => el("li", null, w.line + " " + r.line + (r.code ? " (" + r.code + ")" : "") + " : " + r.detail))));
  }

  /* 0.60.148: the blank file (« HTML vierge ») has a generic title, in the language shown, until a workbook is opened */
  const blankTitle = () => {
    if (!B.blank || B.source) return false;
    B.project.name = DA.session.projects[0].name = words().blankName;
    document.title = B.project.name;
    return true;
  };

  function paint() {
    blankTitle();
    const top = document.getElementById("exs-top");
    clear(top);
    top.append(bar(), notice() || "");
  }

  DA.standaloneBoot = function () {
    pristine = document.documentElement.outerHTML;  // before anything is drawn: the file as it was written
    const main = document.getElementById("main");
    let lang = B.lang;
    try { lang = localStorage.getItem("da.standalone.lang") || lang; } catch (e) { /* private window */ }
    window.addEventListener("da:language", () => {
      paint();
      if (B.blank && !B.source) DA.views.exploration(main, [B.project.key, "plan"]);  // the heading in the new language
    });
    DA.setLanguage(lang === "en" ? "en" : "fr");
    paint();
    document.addEventListener("dragover", (ev) => { ev.preventDefault(); document.body.classList.add("exs-drop"); });
    document.addEventListener("dragleave", (ev) => { if (!ev.relatedTarget) document.body.classList.remove("exs-drop"); });
    document.addEventListener("drop", (ev) => {
      ev.preventDefault();
      document.body.classList.remove("exs-drop");
      const file = ev.dataTransfer && ev.dataTransfer.files[0];
      if (file) { handle = null; load(file); }
    });
    DA.views.exploration(main, [B.project.key, "plan"]);
  };
})();

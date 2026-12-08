/* Exploration (0.60.144, D-O-157): the Gantt in one HTML file, to send to people who have no account (a director, a
   partner team). modules/exploration/standalone.py writes the file: the styles and scripts of the plan screen, the
   plan itself (JSON in #da-standalone), the flags and icons as data: addresses, and the part of the English dictionary
   the plan needs. This script stands in for the server: DA.api.get of the plan answers from the file, every write is
   refused (read only), the dictionary of i18n_dom.js is served from the file. Nothing is fetched from the network.
   On the platform this script is never loaded. */
(function () {
  "use strict";

  const node = document.getElementById("da-standalone");
  if (!node) return;
  const B = JSON.parse(node.textContent);
  const { el, clear } = DA;
  const assets = B.assets || {};
  const words = () => B.words[DA.lang ? DA.lang() : "fr"] || B.words.fr;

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

  function bar() {
    const w = words();
    const lang = DA.lang();
    const pick = (value, label) => el("button", { type: "button", class: "exs-lang" + (lang === value ? " on" : ""),
      "aria-pressed": String(lang === value), onclick: () => { try { localStorage.setItem("da.standalone.lang", value); }
        catch (e) { /* private window */ } DA.setLanguage(value); } }, label);
    return el("header", { class: "exs-bar", "data-no-i18n": "" },
      el("span", { class: "exs-logo" }, el("span", { class: "exs-logo-a" }, "Dynamite"), el("span", { class: "exs-logo-b" }, "Agile")),
      el("span", { class: "exs-title" }, B.project.key + " · " + B.project.name),
      el("span", { class: "exs-meta" }, w.asof + " " + B.exported_on + " · " + w.by + " " + B.exported_by),
      el("span", { class: "exs-ro", title: w.readonlyTip }, w.badge),
      el("span", { class: "exs-langs", role: "group", "aria-label": "FR | EN" }, pick("fr", "FR"), pick("en", "EN")));
  }

  DA.standaloneBoot = function () {
    const top = document.getElementById("exs-top");
    const main = document.getElementById("main");
    let lang = B.lang;
    try { lang = localStorage.getItem("da.standalone.lang") || lang; } catch (e) { /* private window */ }
    const paint = () => { clear(top); top.append(bar()); };
    window.addEventListener("da:language", paint);
    DA.setLanguage(lang === "en" ? "en" : "fr");
    paint();
    DA.views.exploration(main, [B.project.key, "plan"]);
  };
})();

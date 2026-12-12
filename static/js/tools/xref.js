/* [[CODE]] links from artefact to artefact (0.60.144, D-O-157).
   Any text of any tab may cite an artefact of the Space between double brackets -- [[TST-ELE-12]], [[F12]], [[EQP-14]], [[PG-7|la
   procédure]], [[CB-4.2]], [[D-118]]: once the screen is drawn, each one becomes a link to #/xref/<KEY>/<CODE> (the text stays the
   code, or the text after « | »). #/xref/<KEY>/<CODE> asks the server what the code names (core/xref.py) and opens its screen,
   the pointer framing it (DA.pointTo). Fields being edited (input, textarea, contenteditable) and code blocks are left alone.
   No module has to know about it. el() and text nodes only. */
(function () {
  "use strict";

  const { api, el } = DA;
  const LINK = /\[\[(?:([a-z_]+):)?([+\w.\-]{1,40})(?:\|([^\]\n]*))?\]\]/g;
  const SKIP = "input, textarea, select, script, style, code, pre, a, [contenteditable], .xref-skip";
  const KEY = /^[A-Z][A-Z0-9_]{1,15}$/;
  const cache = {};
  const TTL = 60000;

  function spaceKey() {
    if (!DA.session || !DA.session.user) return "";
    const parts = location.hash.replace(/^#\/?/, "").split("/");
    if (parts[1] && KEY.test(parts[1])) return parts[1];
    return (DA.spaces && DA.spaces.workKey && DA.spaces.workKey()) || "";
  }

  function index(key) {
    const hit = cache[key];
    if (hit && Date.now() - hit.at < TTL) return hit.value;
    const value = api.get("/api/xref?space=" + encodeURIComponent(key)).then((r) => r.codes || {}).catch(() => ({}));
    cache[key] = { at: Date.now(), value };
    return value;
  }

  function href(key, code, kind) {
    return "#/xref/" + encodeURIComponent(key) + "/" + encodeURIComponent(code) + (kind ? "/" + kind : "");
  }

  /* one text node: its [[…]] become links; returns the links made */
  function linkify(node, key) {
    /* FR | EN at any time: the links are built from the text as the reader's language shows it, and keep the French to start
       again from it when the language changes (relink) */
    const fr = DA.originalText ? DA.originalText(node) : node.nodeValue;
    const text = node.nodeValue !== fr ? node.nodeValue : (DA.translateText ? DA.translateText(fr) : fr);
    LINK.lastIndex = 0;
    if (!LINK.test(text)) return [];
    LINK.lastIndex = 0;
    const out = document.createDocumentFragment();
    const made = [];
    let last = 0;
    let m;
    while ((m = LINK.exec(text))) {
      if (m.index > 0 && text[m.index - 1] === "\\") continue;
      out.append(document.createTextNode(text.slice(last, m.index)));
      const code = m[2];
      const a = el("a", { class: "xref", href: href(key, code, m[1]), "data-code": code }, (m[3] || "").trim() || code);
      made.push(a);
      out.append(a);
      last = m.index + m[0].length;
    }
    if (!made.length) return [];
    out.append(document.createTextNode(text.slice(last)));
    const wrap = el("span", { class: "xref-text", "data-fr": fr });
    wrap.append(out);
    node.replaceWith(wrap);
    return made;
  }

  /* the language changed (or its dictionary arrived): the French text again, then the links again */
  function relink() {
    const main = document.getElementById("main");
    if (!main) return;
    main.querySelectorAll("span.xref-text").forEach((s) => s.replaceWith(document.createTextNode(s.dataset.fr || s.textContent)));
    setTimeout(() => scan(main), 60);
  }

  function scan(root) {
    const key = spaceKey();
    if (!key || !root) return;
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode: (n) => (n.nodeValue.indexOf("[[") === -1 || (n.parentElement && n.parentElement.closest(SKIP))
        ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT),
    });
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    const links = nodes.flatMap((n) => linkify(n, key));
    if (!links.length) return;
    index(key).then((codes) => links.forEach((a) => {
      const hit = codes[a.dataset.code] || codes[Object.keys(codes).find((c) => c.toUpperCase() === a.dataset.code.toUpperCase())];
      a.dataset.tip = hit ? hit[0] + " · " + a.dataset.code + " — " + hit[1] : a.dataset.code + " : introuvable dans " + key;
      if (!hit) a.classList.add("xref-missing");
    }));
  }

  /* #/xref/<KEY>/<CODE>[/kind] */
  async function render(main, parts) {
    const key = String(parts[0] || "").toUpperCase();
    const code = decodeURIComponent(parts[1] || "");
    const page = DA.moduleLayout(main, { label: "Lien", picker: null, nav: [["#/aipack/" + key, "Paquet IA", false]] });
    const note = el("p", { class: "muted" }, "Ouverture de " + code + "…");
    page.append(el("div", { class: "page-head" }, el("h1", null, code || "Lien"), note));
    try {
      const hit = await api.get("/api/xref?space=" + encodeURIComponent(key) + "&code=" + encodeURIComponent(code));
      location.replace(hit.href);
      if (hit.focus && DA.pointTo) setTimeout(() => DA.pointTo(hit.focus), 300);
    } catch (err) {
      note.replaceWith(el("div", { class: "info-box" }, err.message, " ",
        el("a", { href: "#/changes/" + key }, "Voir les changements de " + key)));
    }
  }

  let timer = null;
  function start() {
    const main = document.getElementById("main") || document.body;
    const run = () => { timer = null; scan(main); };
    new MutationObserver(() => { if (!timer) timer = setTimeout(run, 150); }).observe(main, { childList: true, subtree: true, characterData: true });
    run();
  }

  DA.coreViews = DA.coreViews || {};
  DA.coreViews.xref = render;
  DA.xref = { index, href, scan, forget(key) { delete cache[key]; } };
  window.addEventListener("da:language", relink);
  window.addEventListener("da:i18n-ready", relink);
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();

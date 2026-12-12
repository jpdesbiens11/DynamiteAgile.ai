/* « Paquet IA » of a Space, #/aipack/<KEY> (0.60.144, D-O-157).
   1. Exporter: the sections ticked (Pages, Test Base, Requirements, tickets, each page of Diamond), the pages chosen in the tree,
      the images and PDF, the task (compléter / réviser) and the goal → one .zip with LISEZ-MOI_IA.md for the assistant.
   2. Importer la réponse (static/js/tools/aipack_import.js): the .zip handed back, or its JSON block pasted.
   No seal, no passphrase: a file made to be edited. el() only. */
(function () {
  "use strict";

  const { api, el, clear, toast } = DA;

  function box(name, checked, label, extra) {
    const input = el("input", { type: "checkbox", value: name, checked: !!checked });
    return { input, node: el("label", { class: "aip-check" }, input, el("span", null, label, extra ? el("span", { class: "muted" }, " " + extra) : null)) };
  }

  /* the page tree: a page ticked takes its sub-pages */
  function pageTree(pages) {
    const kids = {};
    pages.forEach((p) => { (kids[p.parent || 0] = kids[p.parent || 0] || []).push(p); });
    const boxes = [];
    const branch = (parent, depth) => el("ul", { class: "aip-tree" }, (kids[parent] || []).map((p) => {
      const b = box(String(p.id), false, p.code + " · " + p.title);
      boxes.push(b.input);
      return el("li", null, b.node, kids[p.id] ? branch(p.id, depth + 1) : null);
    }));
    const all = el("input", { type: "radio", name: "aip-pages", checked: true });
    const some = el("input", { type: "radio", name: "aip-pages" });
    const tree = branch(0, 0);
    tree.hidden = true;
    some.addEventListener("change", () => { tree.hidden = !some.checked; });
    all.addEventListener("change", () => { tree.hidden = all.checked; });
    const node = el("div", { class: "aip-pages", "data-new": "0.60.144-aipack-pages" },
      el("label", { class: "aip-check" }, all, " Toutes les pages (" + pages.length + ")"),
      el("label", { class: "aip-check" }, some, " Seulement les pages cochées (avec leurs sous-pages)"), tree);
    return { node, value: () => (all.checked ? "all" : boxes.filter((b) => b.checked).map((b) => b.value).join(",") || "none") };
  }

  function exportPanel(key, data) {
    const checks = [];
    const groups = data.groups.map((g) => {
      const items = g.sections.map((s) => {
        const b = box(s.key, true, s.label, "(" + s.count + ")");
        checks.push(b.input);
        return b.node;
      });
      const toggle = el("button", { type: "button", class: "btn btn-small", onclick: () => {
        const inputs = items.map((n) => n.querySelector("input"));
        const on = !inputs.every((i) => i.checked);
        inputs.forEach((i) => { i.checked = on; });
      } }, "Tout / rien");
      return el("fieldset", { class: "aip-group" + (items.length > 4 ? " aip-group-wide" : "") }, el("legend", null, g.label, " ", toggle),
        el("div", { class: "aip-group-items" }, items));
    });
    const tree = data.pages.length ? pageTree(data.pages) : null;
    const files = box("files", true, "Joindre les images et les PDF", "(croquis et PDF des feuilles de concept, images des pages)");
    const mode = el("select", { "aria-label": "Tâche de l'IA" },
      el("option", { value: "complete" }, "Compléter : ajouter ce qui manque, en s'inspirant de ce qui est là"),
      el("option", { value: "review" }, "Réviser et compléter : corriger aussi l'existant (chaque modification arrive décochée)"));
    const english = el("select", { "aria-label": "Anglais du contenu", "data-new": "0.60.144-aipack-english" },
      el("option", { value: "new" }, "L'IA donne l'anglais de chaque texte qu'elle écrit"),
      el("option", { value: "all" }, "… et de tous les textes du Space qui n'en ont pas encore"),
      el("option", { value: "none" }, "Pas d'anglais pour ce tour"));
    const goal = el("textarea", { rows: 3, maxlength: 2000, "aria-label": "Objectif pour l'IA",
      placeholder: "Ex. « Compléter la Test Base pour le MVP 2 et relier chaque failure mode du DFMEA à son essai. »" });
    const go = el("button", { type: "button", class: "btn btn-primary", "data-new": "0.60.144-aipack-export", onclick: () => {
      const chosen = checks.filter((c) => c.checked).map((c) => c.value);
      if (!chosen.length) { toast("Cochez au moins une section.", "error"); return; }
      const q = new URLSearchParams({ sections: chosen.join(","), files: files.input.checked ? "1" : "0", mode: mode.value,
        goal: goal.value.trim(), en: english.value });
      if (tree && chosen.includes("pages")) q.set("pages", tree.value());
      const a = el("a", { href: "/api/aipack/" + encodeURIComponent(key) + "/export.zip?" + q.toString(), download: "", hidden: true });
      document.body.append(a);
      a.click();
      a.remove();
      toast("Paquet en préparation : le téléchargement démarre.", "success");
    } }, "Télécharger le paquet (.zip)");
    return el("section", { class: "card aip-card", "data-new": "0.60.144-aipack" },
      el("h2", null, "1. Exporter pour l'IA"),
      el("p", { class: "muted" }, "Cochez ce qui servira d'inspiration à l'assistant. Il reçoit un .zip : LISEZ-MOI_IA.md (sa consigne), "
        + "une liste par section (data/*.json), les pages en Markdown (pages/*.md), les croquis et PDF, l'anglais déjà traduit, et tous les codes du Space "
        + "pour semer des liens ", el("code", null, "[[CODE]]"), " d'un artéfact à l'autre (un essai, une fonction, une page…)."),
      el("div", { class: "aip-groups" }, groups),
      tree ? el("details", { class: "aip-details" }, el("summary", null, "Choisir les pages"), tree.node) : null,
      files.node,
      DA.field("Tâche de l'assistant", mode),
      DA.field("Anglais (bascule FR | EN)", english, "Le texte anglais s'affiche quand on bascule la plateforme en EN ; il va au "
        + "dictionnaire du Space (Admin du projet)."),
      DA.field("Objectif (facultatif)", goal, "Ce que l'équipe attend de ce tour : il est écrit en tête de la consigne."),
      el("div", { class: "form-actions" }, go),
      el("p", { class: "muted aip-how" }, "Ensuite : donnez le .zip à l'assistant (Claude, ChatGPT, Gemini…) et demandez-lui de suivre "
        + "LISEZ-MOI_IA.md. Il rend un .zip de la même forme (ou un bloc JSON) : importez-le en 2."));
  }

  async function draw(page, key) {
    let data;
    try { data = await api.get("/api/aipack/" + encodeURIComponent(key)); }
    catch (err) { page.append(el("p", { class: "form-error" }, err.message)); return; }
    page.append(el("div", { class: "page-head" }, el("h1", null, "Paquet IA — " + data.space),
      el("p", { class: "muted" }, data.name + ". ", "Le Space en un .zip pour un assistant IA, puis sa réponse réimportée : l'import ajoute ce "
        + "qui est nouveau ; une modification d'un élément existant arrive décochée, rien n'est retiré, une sauvegarde du Space est prise avant.")));
    const grid = el("div", { class: "aip-grid" }, exportPanel(key, data));
    if (data.can_import && DA.aipackImport) grid.append(DA.aipackImport.card(key));
    else grid.append(el("section", { class: "card aip-card" }, el("h2", null, "2. Importer la réponse"),
      el("p", { class: "muted" }, "Réservé aux membres qui modifient ce Space (rôle editor ou admin).")));
    page.append(grid);
  }

  function render(main, parts) {
    const key = String(parts[0] || "").toUpperCase() || (DA.spaces && DA.spaces.workKey()) || "";
    if (!parts[0] && key) { location.replace("#/aipack/" + key); return; }
    const projects = (DA.session && DA.session.projects) || [];
    const page = DA.moduleLayout(main, { label: "Paquet IA", picker: key ? DA.spaces.picker(key, (k) => "#/aipack/" + k) : null,
      nav: [[key ? "#/aipack/" + key : "#/aipack", "Paquet IA", true], [key ? "#/changes/" + key : "#/changes", "Changements", false]] });
    if (!key) {
      page.append(el("div", { class: "page-head" }, el("h1", null, "Paquet IA"),
        el("p", { class: "muted" }, "Choisissez un Space.")),
      el("ul", { class: "chg-spaces" }, projects.map((p) => el("li", null, el("a", { href: "#/aipack/" + p.key }, p.key + " · " + p.name)))));
      return;
    }
    clear(page);
    draw(page, key);
  }

  DA.coreViews = DA.coreViews || {};
  DA.coreViews.aipack = render;
})();

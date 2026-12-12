/* « Paquet IA » → 2. Importer la réponse (0.60.144, D-O-157).
   The .zip handed back by the assistant (or its JSON block pasted) → a preview, one line per item, grouped by section:
   Nouveau (ticked), Modifié (unticked: the team ticks what the AI may overwrite), Identique, Refusé (with the reason given by the
   screen's own route) -- then « Appliquer la sélection »: a backup of the Space, then the ticked lines. el() only. */
(function () {
  "use strict";

  const { api, el, clear, toast } = DA;
  const BADGE = { new: "ok", update: "warn", same: "neutral", refused: "danger" };

  function changeList(changes, french) {  // french: the lines « FR → EN », whose first column stays in French
    if (!changes.length) return null;
    const raw = () => (french ? { "data-no-i18n": "" } : null);
    return el("details", { class: "aip-changes" }, el("summary", raw(), changes.map((c) => c[0]).join(", ")),
      el("dl", null, changes.flatMap(([field, before, after]) => [
        el("dt", raw(), field),
        el("dd", null, before ? el("div", { class: "aip-before" }, before.slice(0, 600)) : null,
          el("div", { class: "aip-after" }, (after || "(vide)").slice(0, 1200)))])));
  }

  function line(e, picks) {
    const actionable = e.kind === "new" || e.kind === "update";
    const box = actionable ? el("input", { type: "checkbox", checked: !!e.default, "aria-label": "Appliquer " + (e.code || e.label) }) : null;
    if (box) picks.push({ e, box });
    return el("tr", { class: "aip-" + e.kind },
      el("td", null, box),
      el("td", { class: "aip-code" }, e.code || "—"),
      el("td", null, DA.badge(e.kind_label, BADGE[e.kind] || "neutral")),
      el("td", null, el("div", { class: "aip-label" }, e.label || ""), e.note ? el("div", { class: "muted" }, e.note) : null,
        e.reason ? el("div", { class: e.kind === "refused" ? "form-error" : "muted" }, e.reason) : null,
        changeList(e.changes || [], e.code === "FR → EN"), (e.files || []).length ? el("div", { class: "muted" }, "Fichiers : " + e.files.join(", ")) : null));
  }

  function preview(area, key, send, data) {
    clear(area);
    if (DA.i18nAdd) DA.i18nAdd(data.english);  // FR | EN: the package's own English, on the lines below
    const card = area.closest(".aip-card");
    if (card) card.classList.add("aip-wide");  // the preview takes the full width
    const picks = [];
    const c = data.counts;
    const sheets = (data.sheets || []).map((s) => Object.assign({ section: "sheets" }, s))
      .concat((data.translations || []).map((t) => Object.assign({ section: "translations" }, t)));  // FR | EN of the content
    const bySection = {};
    data.entries.concat(sheets).forEach((e) => {
      (bySection[e.section] = bySection[e.section] || []).push(e);
    });
    const sections = Object.keys(bySection).map((sec) => {
      const rows = bySection[sec];
      const shown = rows.filter((e) => e.kind !== "same");
      const same = rows.length - shown.length;
      return el("details", { class: "aip-section", open: shown.length > 0 },
        el("summary", null, data.labels[sec] || sec, " — ", el("span", null, shown.length + " à revoir"),  // separate texts: FR | EN
          same ? ", " : null, same ? el("span", null, same + " identique(s)") : null),
        shown.length ? DA.table(["", "Code", "État", "Élément"], shown.map((e) => line(e, picks))) : el("p", { class: "muted" }, "Rien de nouveau."));
    });
    const mark = (kind, on) => picks.filter((p) => p.e.kind === kind).forEach((p) => { p.box.checked = on; });
    const result = el("div", { "aria-live": "polite" });
    const apply = el("button", { type: "button", class: "btn btn-primary", "data-new": "0.60.144-aipack-apply", onclick: async () => {
      const skip = picks.filter((p) => p.e.default && !p.box.checked).map((p) => p.e.id);
      const confirm = picks.filter((p) => !p.e.default && p.box.checked).map((p) => p.e.id);
      const count = picks.filter((p) => p.box.checked).length;
      if (!count) { toast("Aucune ligne cochée.", "error"); return; }
      if (!window.confirm("Appliquer " + count + " ligne(s) au Space " + key + " ? Une sauvegarde du Space est prise avant.")) return;
      apply.disabled = true;
      try {
        const done = await send("apply", skip, confirm);
        const sh = (done.sheets ? ", feuilles : " + (done.sheets.created + done.sheets.updated + done.sheets.attached) : "")
          + (done.translations ? ", textes traduits en anglais : " + done.translations : "");
        clear(area);
        /* 0.60.145 (D-O-158): the English just imported shows at once, on this screen and the next ones (FR | EN) */
        if (done.translations && DA.i18nReload) DA.i18nReload();
        area.append(el("div", { class: "info-box aip-done" },
          el("strong", null, "✓ Appliqué : " + done.applied.new + " nouveau(x), " + done.applied.update + " modifié(s)" + sh + "."),
          el("p", null, "Sauvegarde du Space prise avant :", " " + done.backup + " ", "(⚙ Admin → Spaces → Sauvegardes)."),
          el("p", null, el("a", { href: "#/changes/" + key }, "Voir ces changements"), " · ",
            el("a", { href: "#/aipack/" + key, onclick: () => setTimeout(() => location.reload(), 50) }, "Exporter un nouveau paquet"))));
        if (DA.xref) DA.xref.forget(key);
        if (DA.changesCount) DA.changesCount.forget(key);
        toast("Paquet appliqué.", "success");
      } catch (err) { result.append(el("p", { class: "form-error" }, err.message)); apply.disabled = false; }
    } }, "Appliquer la sélection");
    area.append(
      el("p", { class: "aip-counts" }, DA.badge(c.new + sheets.filter((s) => s.kind === "new").length + " nouveau(x)", "ok"), " ",
        DA.badge(c.update + sheets.filter((s) => s.kind === "update").length + " modifié(s)", "warn"), " ",
        DA.badge(c.same + sheets.filter((s) => s.kind === "same").length + " identique(s)", "neutral"), " ",
        DA.badge(c.refused + sheets.filter((s) => s.kind === "refused").length + " refusé(s)", "danger")),
      (data.warnings || []).length ? el("ul", { class: "aip-warnings xref-skip" }, data.warnings.map((w) => el("li", null, w))) : "",  // native append: never « null »
      el("p", { class: "muted" }, "Nouveau : coché. Modifié : décoché — cochez ce que l'IA peut écraser. Refusé : la page de l'élément "
        + "le refuserait ; corrigez le paquet et importez de nouveau."),
      el("div", { class: "aip-bulk" },
        el("button", { type: "button", class: "btn btn-small", onclick: () => mark("update", true) }, "Cocher aussi les modifications"),
        el("button", { type: "button", class: "btn btn-small", onclick: () => mark("update", false) }, "Décocher les modifications"),
        el("button", { type: "button", class: "btn btn-small", onclick: () => mark("new", false) }, "Décocher les nouveaux")),
      ...sections, el("div", { class: "form-actions" }, apply), result);
  }

  function card(key) {
    const area = el("div", { class: "aip-preview", "aria-live": "polite" });
    let payload = null;
    const url = (mode, skip, confirm) => {
      const q = new URLSearchParams({ mode });
      if (skip && skip.length) q.set("skip", skip.join(","));
      if (confirm && confirm.length) q.set("confirm", confirm.join(","));
      return "/api/aipack/" + encodeURIComponent(key) + "/import?" + q.toString();
    };
    const send = (mode, skip, confirm) => api.upload(url(mode, skip, confirm), payload);
    const look = async (blob, name) => {
      payload = blob;
      clear(area);
      area.append(el("p", { class: "muted" }, "Lecture de « " + name + " » et répétition de chaque ligne…"));
      try { preview(area, key, send, await send("preview")); }
      catch (err) { clear(area); area.append(el("p", { class: "form-error" }, err.message)); }
    };
    const file = el("input", { type: "file", accept: ".zip,.json,.txt,.md,.docx,application/zip,application/json", hidden: true });
    file.addEventListener("change", () => {
      const chosen = file.files[0];
      file.value = "";
      if (chosen) look(chosen, chosen.name);
    });
    const drop = el("div", { class: "aip-drop", tabindex: 0, role: "button", "aria-label": "Déposer le .zip de l'assistant",
      onclick: () => file.click(), onkeydown: (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); file.click(); } } },
    el("strong", null, "Déposez ici le .zip rendu par l'assistant, ou cliquez pour le choisir"),
    el("span", { class: "muted aip-drop-what", "data-new": "0.60.144-aipack-rich" }, "Tout peut s'y mêler : données (.json), pages du wiki en "
      + "Markdown, Word (.docx) ou HTML avec titres, listes, tableaux et images, sous-dossiers = sous-pages, feuilles de concept "
      + "(.json, cartes .md, croquis PNG / JPEG, PDF), anglais des textes, texte (.txt). Un seul document Word est lu comme une page."));
    drop.addEventListener("dragover", (ev) => { ev.preventDefault(); drop.classList.add("aip-over"); });
    drop.addEventListener("dragleave", () => drop.classList.remove("aip-over"));
    drop.addEventListener("drop", (ev) => {
      ev.preventDefault();
      drop.classList.remove("aip-over");
      const chosen = ev.dataTransfer.files[0];
      if (chosen) look(chosen, chosen.name);
    });
    const text = el("textarea", { rows: 5, "aria-label": "Réponse de l'assistant (bloc JSON)",
      placeholder: "… ou collez ici la réponse de l'assistant (son bloc ```json```)." });
    const read = el("button", { type: "button", class: "btn", onclick: () => {
      if (!text.value.trim()) { toast("Collez d'abord la réponse.", "error"); return; }
      look(new Blob([text.value], { type: "text/plain" }), "réponse collée");
    } }, "Lire la réponse collée");
    return el("section", { class: "card aip-card", "data-new": "0.60.144-aipack-import" },
      el("h2", null, "2. Importer la réponse"),
      el("p", { class: "muted" }, "Rien n'est écrit avant « Appliquer la sélection ». Chaque ligne passe d'abord par les contrôles de son "
        + "onglet (numérotation, listes, liens) : ce qui y serait refusé l'est ici, avec la raison."),
      drop, file, text, el("div", { class: "form-actions" }, read), area);
  }

  DA.aipackImport = { card };
})();

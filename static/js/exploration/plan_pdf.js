/* Exploration (0.60.143, D-O-156): « PDF », right of « Excel » (« Exporter » of the toolbar) -- the plan as a PDF to share with a
   customer: Tabloid landscape, the look of the screen (Synthèse, then the Gantt with its columns, phases, bars, critical
   path and legend), the header and the footer of the platform's documents. The server draws it (GET …/export.pdf,
   modules/exploration/gantt_pdf.py) from the filters, the folded phases and the views of the screen; a dialog chooses
   what goes in (the Synthèse shows the hourly rates and the internal costs). GET: a guest exports too, as with Excel. */
(function () {
  "use strict";

  const { el, toast, modal } = DA;
  const EX = DA.exploration;

  /* The address of the PDF: what the screen shows (filters, folded phases, « Mes tasks ») and the choices of the dialog. */
  function address(ctx, st, opts) {
    const q = new URLSearchParams();
    if (!opts.edit) {  // edit mode shows every task, every phase unfolded
      const f = st.filters;
      ["country", "owner", "skill"].forEach((k) => { if (f[k]) q.set(k, f[k]); });
      if (f.view && f.view !== "all") q.set("view", f.view);
      if (opts.mine) q.set("mine", "1");
      if (st.folded.size) q.set("folded", JSON.stringify([...st.folded]));
    }
    q.set("synth", opts.synth ? "1" : "0");
    q.set("money", opts.money ? "1" : "0");
    q.set("compact", opts.compact ? "1" : "0");
    q.set("lang", opts.lang);
    return EX.base(ctx) + "/export.pdf?" + q.toString();
  }

  async function save(url) {
    let response;
    try { response = await fetch(url, { credentials: "same-origin" }); } catch (err) {
      throw new Error("Serveur injoignable. Vérifiez votre connexion VPN.");
    }
    if (!response.ok) {
      let message = "Erreur " + response.status + ".";
      try { message = (await response.json()).error || message; } catch (err) { /* not JSON */ }
      throw new Error(message);
    }
    const match = /filename="([^"]+)"/.exec(response.headers.get("Content-Disposition") || "");
    const link = URL.createObjectURL(await response.blob());
    const a = el("a", { href: link, download: match ? match[1] : "plan.pdf" });
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(link), 30000);
    return match ? match[1] : "plan.pdf";
  }

  function what(st, opts) {
    if (opts.edit) return "Toutes les tasks, toutes les phases dépliées (mode édition).";
    const parts = [];
    if (st.active()) parts.push("les filtres (Pays, Personne, Skill, Afficher)");
    if (opts.mine) parts.push("« Mes tasks »");
    if (st.folded.size) parts.push(st.folded.size + " phase(s) repliée(s)");
    return parts.length ? "Comme à l'écran : " + parts.join(", ") + "." : "Toutes les tasks, comme à l'écran.";
  }

  function dialog(ctx, st, screen) {
    const box = (checked) => el("input", { type: "checkbox", checked: !!checked });
    const synth = box(true), money = box(st.money), compact = box(st.compact);
    const lang = (DA.lang && DA.lang()) === "en" ? "en" : "fr";
    const radio = (value, label) => el("label", { class: "check" }, el("input", { type: "radio", name: "ex-pdf-lang", value,
      checked: value === lang }), label);
    const langs = [radio("fr", "Français"), radio("en", "English")];
    const go = el("button", { type: "button", class: "btn btn-primary" }, "Télécharger le PDF");
    const close = modal("Exporter le plan en PDF", el("div", { class: "ex-pdf-dialog" },
      el("p", { class: "muted" }, "Tabloïd paysage (11 × 17 po), au gabarit des documents de la plateforme : la Synthèse, puis le Gantt "
        + "tel qu'à l'écran — colonnes, phases, barres, chemin critique et légende."),
      el("label", { class: "check" }, synth, "Synthèse (effort, coûts RH et non-RH, calendrier)"),
      el("p", { class: "field-hint ex-pdf-hint" }, "Elle montre les taux horaires et les coûts internes : décochez-la pour un client qui ne doit pas les voir."),
      el("label", { class: "check" }, money, "Colonnes h · $ (Effort, Coût RH, Non-RH et totaux des phases)"),
      el("label", { class: "check" }, compact, "Vue réunion (drapeau, ID et nom de la task seulement)"),
      el("div", { class: "ex-pdf-langs", role: "group", "aria-label": "Langue du PDF" }, el("span", { class: "muted" }, "Langue du PDF"), langs),
      el("p", { class: "field-hint" }, what(st, screen)),
      el("div", { class: "form-actions" }, el("button", { type: "button", class: "btn", onclick: () => close() }, "Annuler"), go)));
    go.addEventListener("click", async () => {
      go.disabled = true;
      go.textContent = "PDF…";
      try {
        const chosen = langs.map((l) => l.querySelector("input")).find((r) => r.checked);
        const name = await save(address(ctx, st, { edit: screen.edit, mine: screen.mine, synth: synth.checked, money: money.checked,
          compact: compact.checked, lang: chosen ? chosen.value : lang }));
        close();
        toast("PDF du plan téléchargé (" + name + ").", "success");
      } catch (err) {
        toast(err.message, "error");
        go.disabled = false;
        go.textContent = "Télécharger le PDF";
      }
    });
  }

  /** The button, right of « Exporter Excel ». screen() -> {edit, mine}: the state of the plan screen when it is clicked. */
  EX.pdfButton = function (ctx, st, screen) {
    return el("button", { type: "button", class: "btn btn-small", "data-new": "0.60.143-pdf",
      title: "Le plan en PDF Tabloïd paysage, à partager avec un client : la Synthèse et le Gantt, comme à l'écran",
      onclick: () => dialog(ctx, st, screen()) }, "PDF");
  };
})();

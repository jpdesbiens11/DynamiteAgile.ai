/* Exploration (0.60.137, D-O-150): folding « Synthèse » panel at the top of the Gantt -- effort, HR cost from an
   average hourly rate, start and finish of the plan, schedule contingency (drawn in the Gantt as a band after the
   finish line) and cost contingency, by country. The rate and the contingencies are set here (administrators). */
(function () {
  "use strict";

  const { api, el, toast } = DA;
  const EX = DA.exploration;

  const num = (v, digits) => Number(v || 0).toLocaleString("fr-CA", { maximumFractionDigits: digits === undefined ? 1 : digits });
  function money(v, currency) {
    try {
      return Number(v || 0).toLocaleString("fr-CA", { style: "currency", currency: currency || "CAD", maximumFractionDigits: 0 });
    } catch (e) { return num(v, 0) + " " + (currency || ""); }
  }

  function tile(label, value, hint, cls) {
    return el("div", { class: "ex-kpi" + (cls ? " " + cls : "") },
      el("span", { class: "ex-kpi-label" }, label), el("strong", { class: "ex-kpi-value" }, value),
      hint ? el("span", { class: "ex-kpi-hint muted" }, hint) : null);
  }

  function settingsForm(ctx, reload) {
    const data = ctx.data, s = data.settings;
    const admin = data.can_admin;
    const input = (name, value, attrs) => el("input", Object.assign({ name, type: "number", value, disabled: !admin,
      class: "ex-set-input" }, attrs));
    const rate = input("hourly_rate", s.hourly_rate, { min: 0, step: "0.5", "aria-label": "Taux horaire moyen" });
    const hours = input("hours_per_week", s.hours_per_week, { min: 1, max: 168, step: "0.5", "aria-label": "Heures par semaine" });
    const cont = input("contingency_pct", s.contingency_pct, { min: 0, max: 300, step: "1", "aria-label": "Contingence calendrier (%)" });
    const costCont = input("cost_contingency_pct", s.cost_contingency_pct, { min: 0, max: 300, step: "1", "aria-label": "Contingence coût (%)" });
    const currency = el("select", { name: "currency", disabled: !admin, "aria-label": "Devise" },
      (data.currencies || ["CAD"]).map((c) => el("option", { value: c, selected: c === s.currency }, c)));
    const save = async (ev) => {
      ev.preventDefault();
      try {
        await api.put(EX.base(ctx) + "/plan/settings", { hourly_rate: rate.value, hours_per_week: hours.value,
          contingency_pct: cont.value, cost_contingency_pct: costCont.value, currency: currency.value });
        toast("Synthèse mise à jour.", "success");
        reload();
      } catch (err) { toast(err.message, "error"); }
    };
    const lab = (text, node, hint) => { const f = DA.field(text, node); f.classList.add("ex-set"); if (hint) f.title = hint; return f; };
    return el("form", { class: "ex-settings", onsubmit: save, "data-new": "0.60.137-synth-settings" },
      lab("Taux horaire moyen", rate, "Coût moyen d'une heure de travail de l'équipe"),
      lab("Devise", currency),
      lab("Heures / semaine", hours, "Effort d'une task sans estimation : durée × ces heures (une personne à temps plein)"),
      lab("Contingence calendrier (%)", cont, "Pourcentage de la durée du plan ajouté après la fin prévue"),
      lab("Contingence coût (%)", costCont, "Pourcentage du coût RH ajouté en réserve"),
      admin ? el("button", { type: "submit", class: "btn btn-primary btn-small" }, "Appliquer") :
        el("span", { class: "muted ex-set-note" }, "Réglé par un administrateur du Space."));
  }

  function panel(ctx, st, reload) {
    const data = ctx.data, sm = data.summary || {}, s = data.settings || {};
    const cur = s.currency;
    const fmt = EX.grid.fmt;
    const details = el("details", { class: "ex-synth", open: st.synthOpen, "data-new": "0.60.137-synthesis" },
      el("summary", null, el("strong", null, "Synthèse — effort, coût RH et calendrier"),
        el("span", { class: "ex-synth-line" },
          el("span", { class: "ex-chip" }, num(sm.hours, 0) + " h"),
          el("span", { class: "ex-chip" }, s.hourly_rate ? money(sm.cost_total, cur) : "taux horaire à définir"),
          el("span", { class: "ex-chip" }, fmt(sm.start) + " → " + fmt(sm.finish_with_contingency)),
          sm.critical_count ? el("span", { class: "ex-chip ex-chip-late" }, sm.critical_count + " task(s) critique(s)") : null)));
    details.addEventListener("toggle", () => { st.synthOpen = details.open; });
    const kpis = el("div", { class: "ex-kpis" },
      tile("Effort total", num(sm.hours, 0) + " h", num(sm.person_weeks) + " semaines-personne"),
      tile("Coût RH", s.hourly_rate ? money(sm.cost, cur) : "—", s.hourly_rate ? num(s.hourly_rate, 2) + " " + cur + " / h × " + num(sm.hours, 0) + " h"
        : "Saisissez un taux horaire moyen"),
      tile("Réserve (contingence coût)", s.hourly_rate ? money(sm.cost_contingency, cur) : "—", num(s.cost_contingency_pct, 0) + " % du coût RH"),
      tile("Coût total avec contingence", s.hourly_rate ? money(sm.cost_total, cur) : "—", null, "ex-kpi-main"),
      tile("Début", fmt(sm.start)),
      tile("Fin prévue", fmt(sm.finish), num(sm.weeks) + " semaines"),
      tile("Contingence calendrier", "+ " + num(sm.buffer_weeks) + " sem.", num(s.contingency_pct, 0) + " % de la durée"),
      tile("Fin avec contingence", fmt(sm.finish_with_contingency), num(sm.weeks_with_contingency) + " semaines au total", "ex-kpi-main"));
    const rows = (sm.by_country || []).map((g) => el("tr", null,
      el("td", null, EX.flag(g.code, g.label), " ", g.label), el("td", { class: "ex-num" }, String(g.tasks)),
      el("td", { class: "ex-num" }, num(g.hours, 0) + " h"),
      el("td", { class: "ex-num" }, s.hourly_rate ? money(g.cost, cur) : "—")));
    details.append(el("div", { class: "ex-synth-body" }, settingsForm(ctx, reload), kpis,
      rows.length ? el("table", { class: "data ex-synth-table" },
        el("thead", null, el("tr", null, el("th", null, "Pays"), el("th", null, "Tasks"), el("th", null, "Effort"), el("th", null, "Coût RH"))),
        el("tbody", null, rows)) : null));
    return details;
  }

  EX.synthesis = panel;
})();

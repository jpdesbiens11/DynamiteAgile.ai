/* Exploration - task dialog (D-B-019): full (administrator), follow-up (owner) or read-only. Moved out of
   exploration.js in 0.60.138 (500 lines per file).
   0.60.137 (D-O-150): country, skill, own effort estimate. 0.60.138 (D-O-151): several countries and skills (picked in a
   small box of ticks, applied together), owner from the plan's assignee list or the members' accounts. Three fields per
   row: the dialog grows wider, not taller (D-B-118). */
(function () {
  "use strict";

  const { api, el, clear, toast, modal, field } = DA;
  const EX = DA.exploration;

  const fmt = (isoDate) => (isoDate ? new Date(isoDate + "T00:00:00").toLocaleDateString("fr-CA",
    { day: "2-digit", month: "short", year: "2-digit" }) : "—");

  function canFollow(data, task) {
    return data.can_admin || (data.role === "editor" && task.owner_id === data.me);
  }

  /* A field that shows the chosen flags / skills and opens the box of ticks; value() gives « CA, CH ». */
  function picked(title, options, value, show, disabled, marker) {
    let current = value || "";
    const view = el("span", { class: "ex-picked-view" });
    const paint = () => { clear(view); view.append(show(current)); };
    const button = el("button", { type: "button", class: "ex-picked", disabled: !!disabled, "data-new": marker,
      "aria-label": title, onclick: () => EX.popover(button, title, options(current), current,
        async (v) => { current = v.join(", "); paint(); }) },
    view, el("span", { class: "ex-pick-caret", "aria-hidden": "true" }, "▾"));
    paint();
    return { node: button, value: () => current };
  }

  function taskDialog(ctx, task, reload, preset) {
    const data = ctx.data;
    const admin = data.can_admin;
    const follow = task ? canFollow(data, task) : admin;
    const t = task || Object.assign({ code: "", phase: "", title: "", description: "", owner_id: null, assignee_id: null,
      duration_weeks: 1, start_date: "", predecessors: [], status: "todo", progress: 0, note: "", country: "", skill: "",
      effort_hours: null, kind: "", burst_weeks: null, lead_weeks: null, receipt_weeks: null }, preset || {});
    const input = (name, value, attrs) => el("input", Object.assign({ name, type: "text", value: value ?? "", disabled: !admin }, attrs || {}));
    const code = input("code", t.code, { maxlength: 20, placeholder: "auto (T1, T2…)" });
    const phase = input("phase", t.phase, { maxlength: 80, list: "ex-phases" });
    const title = input("title", t.title, { maxlength: 200, required: true, placeholder: "[Ca] ou [Sa] au début : le drapeau se pose tout seul" });
    const description = el("textarea", { rows: 2, maxlength: 4000, disabled: !admin }, t.description);
    const owner = EX.ownerSelect(data, task, { disabled: !admin, "data-new": "0.60.138-assignee" });
    const weeks = input("duration_weeks", t.duration_weeks, { type: "number", min: 0, max: 520, step: "0.5" });
    const buy = buyFields(t, weeks, admin);  // 0.60.142 (D-O-155): order, supplier lead time, receipt
    const imposed = input("start_date", t.start_date || "", { type: "date" });
    const country = picked("Pays responsable(s)", () => EX.countryOptions(data), t.country, (v) => EX.flags(data, v), !admin, "0.60.137-country");
    const skill = picked("Skills (une le plus souvent)", (v) => EX.skillOptions(data, v), t.skill, (v) => EX.skills(data, v), !admin,
      "0.60.138-skills");
    const hpw = (data.settings || {}).hours_per_week || 40;
    const effort = input("effort_hours", t.effort_hours ?? "", { type: "number", min: 0, step: "1", "data-new": "0.60.137-effort",
      placeholder: "auto : " + Math.round(Number(t.duration_weeks || 0) * hpw) + " h" });
    const autoEffort = () => { effort.placeholder = "auto : " + Math.round(buy.workWeeks() * hpw) + " h"; };
    weeks.addEventListener("input", autoEffort);
    buy.onChange(autoEffort);
    autoEffort();
    const preds = input("predecessors", (t.predecessors || []).join(", "), { placeholder: "ex. T1, T3" });
    const status = el("select", { disabled: !follow }, data.statuses.map((s) => el("option", { value: s.key, selected: s.key === t.status }, s.label)));
    const progress = el("input", { type: "number", min: 0, max: 100, step: 5, value: t.progress, disabled: !follow });
    const note = el("textarea", { rows: 2, maxlength: 500, disabled: !follow }, t.note);
    const error = el("p", { class: "form-error", role: "alert" });
    const costs = EX.costsPanel(data, task, admin);  // 0.60.140 (D-O-153): non-HR costs, to the right of the fields
    const phases = el("datalist", { id: "ex-phases" }, [...new Set(data.tasks.map((x) => x.phase).filter(Boolean))].map((p) => el("option", { value: p })));

    let close = null;
    async function submit(ev) {
      ev.preventDefault();
      error.textContent = "";
      const body = follow && !admin ? {} : Object.assign({ code: code.value, phase: phase.value, title: title.value,
        description: description.value, duration_weeks: weeks.value, start_date: imposed.value || null, predecessors: preds.value,
        country: country.value(), skill: skill.value(), effort_hours: effort.value === "" ? null : effort.value,
        costs: costs.value() }, buy.body(),
      EX.ownerBody(owner.value));
      if (follow) Object.assign(body, { status: status.value, progress: progress.value, note: note.value });
      try {
        if (task) await api.patch(EX.base(ctx) + "/tasks/" + task.id, body);
        else await api.post(EX.base(ctx) + "/tasks", body);
        close();
        toast(task ? "Task mise à jour." : "Task ajoutée.", "success");
        reload();
      } catch (err) { error.textContent = err.message; }
    }
    async function remove() {
      if (!window.confirm("Retirer " + task.code + " du plan ?")) return;
      try { await api.del(EX.base(ctx) + "/tasks/" + task.id); close(); reload(); } catch (err) { error.textContent = err.message; }
    }
    const form = el("form", { class: "ex-form", onsubmit: submit },
      !admin ? el("p", { class: "muted" }, follow ? "Vous suivez cette task : status, avancement et note. La structure du plan "
        + "est gérée par un administrateur." : "Lecture seule : seul le responsable ou un administrateur modifie cette task.") : null,
      el("div", { class: "ex-form-cols" }, el("div", { class: "ex-form-main" },
      el("div", { class: "form-row ex-row3" }, field("ID", code), field("Phase", phase), field("Pays responsable", country.node)),
      field("Task", title), field("Description", description), phases,
      el("div", { class: "form-row ex-row3" },
        field("Owner", owner, admin ? el("a", { href: "#/exploration/" + ctx.key + "/people" }, "Gérer la liste des assignees") : null),
        field("Skill", skill.node), field("Effort (h)", effort, "Vide = durée × " + hpw + " h / semaine")),
      el("div", { class: "form-row ex-row4" }, field("Type de task", buy.kind), field("Duration (weeks, 0 = milestone)", weeks),
        field("Predecessors", preds, "Finish → Start, séparés par des virgules"),
        field("Start No Earlier Than", imposed, "Optionnel : pas avant cette date")),
      buy.row,
      task ? el("p", { class: "muted" }, "Planifiée du " + fmt(task.start) + " au " + fmt(task.end)
        + (task.late ? " — en retard" : "") + (task.critical ? " — sur le chemin critique" : " — marge " + task.slack_days + " j") + ".",
      // 0.60.139 (D-O-152): the cost of this line at the rate of its country
      " Effort " + EX.num(task.effort, 1) + " h × " + EX.num(task.rate, 2) + " /h = " + EX.money(task.cost, (data.settings || {}).currency) + ".") : null,
      el("div", { class: "form-row ex-row3" }, field("Status", status), field("Progress (%)", progress), field("Note de suivi", note))),
      costs.node),
      error,
      el("div", { class: "form-actions" },
        task && admin ? el("button", { type: "button", class: "btn btn-danger", onclick: remove }, "Retirer") : null,
        el("button", { type: "button", class: "btn", onclick: () => close() }, admin || follow ? "Annuler" : "Fermer"),
        admin || follow ? el("button", { type: "submit", class: "btn btn-primary" }, task ? "Enregistrer" : "Ajouter") : null));
    const closeModal = modal(task ? task.code + " — " + task.title : "Nouvelle task", form);
    close = () => { EX.closePopover(); closeModal(); };
  }

  /* 0.60.142 (D-O-155): « Achat — délai fournisseur ». A burst of work (quote, purchase order), the supplier's lead time
     (waiting: no hours, no HR cost) and a short receipt / inspection ending on a milestone, on one line of the plan. The
     duration is their sum; the effort counts the order and the receipt only. */
  function buyFields(t, weeks, admin) {
    const num = (name, value, attrs) => el("input", Object.assign({ name, type: "number", min: 0, max: 520, step: "0.1",
      value: value ?? "", disabled: !admin }, attrs || {}));
    const kind = el("select", { name: "kind", disabled: !admin, "data-new": "0.60.142-buy" },
      el("option", { value: "", selected: t.kind !== "buy" }, "Normale"),
      el("option", { value: "buy", selected: t.kind === "buy" }, "Achat — délai fournisseur"));
    const burst = num("burst_weeks", t.burst_weeks ?? 1);
    const lead = num("lead_weeks", t.lead_weeks ?? "", { step: "0.5", required: false });
    const receipt = num("receipt_weeks", t.receipt_weeks ?? 0.4);
    const row = el("div", { class: "form-row ex-row3 ex-buy-row" },
      field("Commande (sem.)", burst, "Soumission, bon de commande : du travail"),
      field("Délai fournisseur (sem.)", lead, "Attente : aucune heure, aucun coût RH"),
      field("Réception / inspection (sem.)", receipt, "Finit sur un jalon de réception"));
    const listeners = [];
    const value = (input) => Number(String(input.value || "0").replace(",", ".")) || 0;
    const isBuy = () => kind.value === "buy";
    function sync(fromKind) {
      row.hidden = !isBuy();
      weeks.readOnly = isBuy();
      weeks.classList.toggle("ex-computed", isBuy());
      if (isBuy()) {
        if (fromKind && lead.value === "") lead.value = String(Math.max(1, Math.round((value(weeks) - value(burst) - value(receipt)) * 2) / 2));
        weeks.value = String(Math.round((value(burst) + value(lead) + value(receipt)) * 100) / 100);
      }
      listeners.forEach((fn) => fn());
    }
    kind.addEventListener("change", () => sync(true));
    [burst, lead, receipt].forEach((input) => input.addEventListener("input", () => sync(false)));
    sync(false);
    return { kind, row, onChange: (fn) => listeners.push(fn),
      workWeeks: () => (isBuy() ? value(burst) + value(receipt) : value(weeks)),
      body: () => (isBuy() ? { kind: "buy", burst_weeks: burst.value, lead_weeks: lead.value, receipt_weeks: receipt.value }
        : { kind: "" }) };
  }

  Object.assign(EX, { taskDialog, canFollow });
})();

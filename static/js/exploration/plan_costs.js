/* Exploration (0.60.140, D-O-153): « Coûts non-RH » of a task, in its dialog -- material, services, subcontracting…
   One line per cost: a tag (so that the synthesis compiles it), a short description, an amount in the plan's currency.
   The lines are sent with the task (« costs ») when the dialog is saved; administrators change them, others read them.
   The panel also gives the whole cost of the task: HR (effort x the rate of its country) + non-HR. */
(function () {
  "use strict";

  const { el, clear } = DA;
  const EX = DA.exploration;

  /* Returns {node, value()} -- value() is the list of lines to send ([{category, label, amount}]). */
  function costsPanel(data, task, admin) {
    const cur = (data.settings || {}).currency;
    const tags = data.cost_tags || [];
    const list = el("div", { class: "ex-costs" });
    const totals = el("div", { class: "ex-costs-total" });
    const lines = [];

    function paintTotal() {
      const other = lines.reduce((n, l) => n + (Number(String(l.amount.value).replace(",", ".")) || 0), 0);
      const hr = task ? task.cost || 0 : 0;
      clear(totals);
      totals.append(
        el("div", null, el("span", null, "Coût RH"), el("strong", null, task ? EX.money(hr, cur) : "—")),
        el("div", null, el("span", null, "Non-RH"), el("strong", null, EX.money(other, cur))),
        el("div", { class: "ex-costs-grand" }, el("span", null, "Total de la task"), el("strong", null, EX.money(hr + other, cur))));
    }
    function addLine(x) {
      const tag = el("select", { "aria-label": "Tag", disabled: !admin },
        tags.map((c) => el("option", { value: c.code, selected: c.code === (x ? x.category : "MAT") }, c.fr)));
      const label = el("input", { type: "text", maxlength: 120, value: x ? x.label : "", placeholder: "ex. Cellules 21700, banc d'essai",
        disabled: !admin, "aria-label": "Description" });
      const amount = el("input", { type: "number", min: 0, step: "1", value: x ? x.amount : "", placeholder: "0", disabled: !admin,
        "aria-label": "Montant (" + cur + ")" });
      // 0.60.141 (D-O-154): the country that bears the line -- empty = the task's country (a cost transferred to CH…)
      const land = el("select", { "aria-label": "Pays du coût", disabled: !admin,
        title: "Pays qui porte ce coût ; « Task » = le pays de la task" },
      el("option", { value: "" }, "Task"),
      (data.countries || []).map((c) => el("option", { value: c.code, selected: x && x.country === c.code }, c.code)));
      const line = { tag, label, amount, land };
      const row = el("div", { class: "ex-cost-line" }, tag, label, amount, land,
        admin ? el("button", { type: "button", class: "icon-btn", title: "Retirer cette ligne", "aria-label": "Retirer cette ligne",
          onclick: () => { lines.splice(lines.indexOf(line), 1); row.remove(); paintTotal(); } }, "×") : null);
      amount.addEventListener("input", paintTotal);
      lines.push(line);
      list.append(row);
      return line;
    }
    ((task && task.costs) || []).forEach(addLine);
    paintTotal();
    const node = el("aside", { class: "ex-costs-panel", "data-new": "0.60.140-task-costs" },
      el("h3", null, "Coûts non-RH"),
      el("p", { class: "muted ex-costs-hint" }, "Matériel, services, sous-traitance… avec leur tag : ils s'additionnent dans la Synthèse."),
      lines.length || admin ? list : el("p", { class: "muted" }, "Aucun coût non-RH."),
      admin ? el("button", { type: "button", class: "btn btn-small", "data-new": "0.60.141-cost-country",
        onclick: () => { addLine(null).label.focus(); paintTotal(); } }, "+ Coût non-RH") : null,
      totals);
    return {
      node,
      value: () => lines.map((l) => ({ category: l.tag.value, label: l.label.value, amount: l.amount.value, country: l.land.value }))
        .filter((l) => l.label.trim() || String(l.amount).trim()),
    };
  }

  EX.costsPanel = costsPanel;
})();

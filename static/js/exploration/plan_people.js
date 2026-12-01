/* Exploration (0.60.138, D-O-151): « Assignees » -- the people who carry the tasks of the plan, with or without an
   account (a partner team, a supplier, a student who has not joined yet). A name, a country (the flag a task takes
   when it has none) and, optionally, the account of a member who then follows the task up. Renaming renames every
   task; removing leaves the tasks unassigned. Administrators of the Space change the list; everybody sees it. */
(function () {
  "use strict";

  const { api, el, toast } = DA;
  const EX = DA.exploration;

  async function peopleView(page, ctx, reload) {
    const data = await api.get(EX.base(ctx) + "/people");
    const admin = data.can_admin;
    const countrySelect = (value) => el("select", { "aria-label": "Pays", disabled: !admin }, el("option", { value: "" }, "— aucun —"),
      data.countries.map((c) => el("option", { value: c.code, selected: c.code === value }, c.fr)));
    const accountSelect = (value) => el("select", { "aria-label": "Compte lié", disabled: !admin },
      el("option", { value: "" }, "— aucun compte —"),
      data.members.map((m) => el("option", { value: m.id, selected: m.id === value }, m.display_name)));
    const flagOf = (select) => {
      const box = el("span", { class: "ex-flag-preview" }, EX.flag(select.value));
      select.addEventListener("change", () => { box.replaceChildren(EX.flag(select.value)); });
      return box;
    };
    async function send(method, url, body, message) {
      try { await api[method](EX.base(ctx) + url, body); if (message) toast(message, "success"); reload(); }
      catch (err) { toast(err.message, "error"); }
    }

    function row(p) {
      const name = el("input", { type: "text", value: p.name, maxlength: 80, disabled: !admin, "aria-label": "Nom" });
      const country = countrySelect(p.country);
      const account = accountSelect(p.user_id);
      const save = () => send("patch", "/people/" + p.id, { name: name.value, country: country.value,
        user_id: account.value ? Number(account.value) : null }, "« " + name.value + " » enregistré.");
      [name, country, account].forEach((n) => n.addEventListener("change", save));
      return el("tr", null,
        el("td", null, name),
        el("td", null, el("span", { class: "ex-country-pick" }, flagOf(country), country)),
        el("td", null, account),
        el("td", { class: "ex-num" }, String(p.tasks)),
        el("td", null, admin ? el("button", { type: "button", class: "btn btn-small btn-danger", onclick: () => {
          if (window.confirm("Retirer « " + p.name + " » de la liste ? Ses " + p.tasks + " task(s) deviennent non attribuées."))
            send("del", "/people/" + p.id, null, "« " + p.name + " » retiré.");
        } }, "Retirer") : null));
    }

    const addName = el("input", { type: "text", maxlength: 80, placeholder: "ex. Équipe Lausanne, A. Doffey", "aria-label": "Nouvel assignee",
      "data-new": "0.60.138-people" });
    const addCountry = countrySelect("");
    const addAccount = accountSelect(null);
    const add = admin ? el("form", { class: "form-row ex-people-add", onsubmit: (ev) => {
      ev.preventDefault();
      send("post", "/people", { name: addName.value, country: addCountry.value, user_id: addAccount.value ? Number(addAccount.value) : null },
        "« " + addName.value + " » ajouté.");
    } }, DA.field("Nom", addName), DA.field("Pays", el("span", { class: "ex-country-pick" }, flagOf(addCountry), addCountry)),
    DA.field("Compte lié (facultatif)", addAccount), el("button", { type: "submit", class: "btn btn-primary" }, "+ Ajouter")) : null;

    page.append(el("div", { class: "page-head" }, el("h1", null, "Assignees — " + ctx.project.name),
      el("p", { class: "muted" }, "Les personnes qui portent les tasks du plan, avec ou sans compte sur la plateforme. Le pays donne le "
        + "drapeau d'une task qui n'en a pas ; le compte lié suit la task (status, avancement, note). Un nom de la colonne Owner d'un "
        + "import Excel qui n'est pas un compte s'ajoute ici tout seul.")),
    add,
    data.people.length ? el("div", { class: "table-wrap" }, el("table", { class: "data ex-people" },
      el("thead", null, el("tr", null, ["Nom", "Pays", "Compte lié", "Tasks", ""].map((h) => el("th", null, h)))),
      el("tbody", null, data.people.map(row)))) : el("div", { class: "empty" }, el("p", null, "Aucun assignee pour l'instant.")),
    el("p", { class: "muted" }, "Les comptes du Space (" + data.members.length + ") restent aussi proposés comme Owner d'une task."));
  }

  EX.peopleView = peopleView;
})();

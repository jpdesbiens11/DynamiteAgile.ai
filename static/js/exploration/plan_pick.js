/* Exploration (0.60.138, D-O-151): choosing in the grid, in edit mode -- the countries of a task (flags), its skills
   (icons of the competency grid, several when needed, most tasks have one) and its assignee (the plan's list or a
   member's account). Several ticks apply together (D-O-035, DA.choiceBatch): « Appliquer », or a click beside the box;
   Escape closes. The same boxes of ticks serve the task dialog. */
(function () {
  "use strict";

  const { el } = DA;
  const EX = DA.exploration;

  /* Options of the countries and of the skills: [{value, label, icon node, hint}] */
  function countryOptions(data) {
    return (data.countries || []).map((c) => ({ value: c.code, label: c.fr, icon: () => EX.flag(c.code, c.fr) }));
  }
  function skillOptions(data, current) {
    const opts = (data.skills || []).map((s) => ({ value: s.code, label: s.code + " — " + s.name, icon: () => EX.skillIcon(s.icon),
      group: s.grid ? "Grille des compétences du Space" : "Catalogue" }));
    EX.list(current).filter((v) => !opts.some((o) => o.value === v)).forEach((v) => opts.push({ value: v, label: v, group: "Texte libre" }));
    return opts;
  }

  /* A box of ticks (checkboxes), grouped when the options say so. */
  function ticks(options, selected, name) {
    const chosen = new Set(EX.list(selected));
    const groups = [];
    options.forEach((o) => {
      let g = groups.find((x) => x.name === (o.group || ""));
      if (!g) groups.push(g = { name: o.group || "", items: [] });
      g.items.push(o);
    });
    return el("div", { class: "ex-ticks", role: "group", "aria-label": name },
      groups.flatMap((g) => [g.name && groups.length > 1 ? el("div", { class: "ex-ticks-group muted" }, g.name) : null].concat(
        g.items.map((o) => el("label", { class: "ex-tick" },
          el("input", { type: "checkbox", value: o.value, checked: chosen.has(o.value) }),
          o.icon ? o.icon() : null, el("span", null, o.label))))));
  }
  const ticked = (box) => [...box.querySelectorAll("input[type=checkbox]")].filter((i) => i.checked).map((i) => i.value);

  /* A floating box near the cell; `save(values)` returns a promise. */
  let open = null;
  function close() {
    if (!open) return;
    document.removeEventListener("pointerdown", open.outside, true);
    document.removeEventListener("keydown", open.key, true);
    open.box.remove();
    open = null;
  }
  function popover(anchor, title, options, selected, save, extra) {
    close();
    const list = ticks(options, selected, title);
    const box = el("div", { class: "ex-pop", role: "dialog", "aria-label": title },
      el("div", { class: "ex-pop-head" }, el("strong", null, title),
        el("button", { type: "button", class: "icon-btn", "aria-label": "Fermer", onclick: close }, "×")),
      list, extra || null);
    document.body.append(box);
    const r = anchor.getBoundingClientRect();
    const w = box.offsetWidth, h = box.offsetHeight;
    box.style.left = Math.max(8, Math.min(window.innerWidth - w - 8, r.left)) + "px";
    box.style.top = (r.bottom + h + 8 < window.innerHeight ? r.bottom + 4 : Math.max(8, r.top - h - 4)) + "px";
    DA.choiceBatch(list, async () => {
      try { await save(ticked(list)); close(); } catch (err) { DA.toast(err.message, "error"); }
    });
    const outside = (ev) => {  // nothing ticked differently: a click beside closes (otherwise choiceBatch applies)
      if (!box.contains(ev.target) && list.querySelector(".choice-bar").hidden) close();
    };
    const key = (ev) => { if (ev.key === "Escape") { ev.stopPropagation(); close(); } };
    open = { box, outside, key };
    setTimeout(() => {
      document.addEventListener("pointerdown", outside, true);
      document.addEventListener("keydown", key, true);
      const first = list.querySelector("input");
      if (first) first.focus();
    }, 0);
  }

  /* Owner select: the plan's assignees first, then the members' accounts. Value « a12 » / « u3 » / « ». */
  function ownerSelect(data, task, attrs) {
    const now = task ? EX.personKey(task) : "";
    const people = data.assignees || [];
    // an owner whose account is no longer active stays shown (changing the select would otherwise lose it)
    const gone = task && task.owner_id && !task.assignee_id && !data.members.some((m) => m.id === task.owner_id)
      ? el("option", { value: "u" + task.owner_id, selected: true }, (task.owner_name || "?") + " (compte inactif)") : null;
    return el("select", Object.assign({ class: "ex-owner-select", "aria-label": "Owner" + (task ? " de " + task.code : "") }, attrs || {}),
      el("option", { value: "" }, "— non attribuée —"), gone,
      people.length ? el("optgroup", { label: "Assignees du plan" },
        people.map((a) => el("option", { value: "a" + a.id, selected: now === "a" + a.id }, a.name + (a.country ? " · " + a.country : "")))) : null,
      el("optgroup", { label: "Comptes du Space" },
        data.members.map((m) => el("option", { value: "u" + m.id, selected: now === "u" + m.id }, m.display_name))));
  }
  function ownerBody(value) {
    if (!value) return { owner_id: null, assignee_id: null };
    return value[0] === "a" ? { assignee_id: Number(value.slice(1)) } : { owner_id: Number(value.slice(1)), assignee_id: null };
  }

  /* Cells of edit mode (administrators): flag(s), skills and owner change on the line itself. */
  function editCells(ctx, t, reload) {
    const data = ctx.data;
    const patch = async (body) => { await DA.api.patch(EX.base(ctx) + "/tasks/" + t.id, body); reload(); };
    const flagBtn = el("button", { type: "button", class: "ex-pick-btn", title: "Pays de " + t.code + " (plusieurs possibles)",
      "aria-label": "Pays de " + t.code, onclick: () => popover(flagBtn, "Pays — " + t.code, countryOptions(data), t.country,
        (v) => patch({ country: v.join(", ") })) }, EX.flags(data, t.country), el("span", { class: "ex-pick-caret", "aria-hidden": "true" }, "▾"));
    const skillBtn = el("button", { type: "button", class: "ex-pick-btn", title: "Skills de " + t.code + " (une le plus souvent)",
      "aria-label": "Skills de " + t.code, onclick: () => popover(skillBtn, "Skills — " + t.code, skillOptions(data, t.skill), t.skill,
        (v) => patch({ skill: v.join(", ") })) }, EX.skills(data, t.skill, true), el("span", { class: "ex-pick-caret", "aria-hidden": "true" }, "▾"));
    const owner = ownerSelect(data, t);
    owner.addEventListener("change", async () => {
      try { await patch(ownerBody(owner.value)); } catch (err) { DA.toast(err.message, "error"); reload(); }
    });
    return { flag: flagBtn, skill: skillBtn, owner };
  }

  Object.assign(EX, { ticks, ticked, popover, closePopover: close, countryOptions, skillOptions, ownerSelect, ownerBody, editCells });
})();

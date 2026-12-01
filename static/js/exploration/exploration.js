/* Exploration - top tab (D-B-019): per project, a multi-month plan of the
   ore extraction as a simple Gantt (phases, tasks, predecessors, weeks,
   owners, status). Administrators shape the plan (or import it from Excel);
   owners follow their tasks up. Not linked to Agile tickets. */
(function () {
  "use strict";

  const { api, el, clear, toast, modal, field } = DA;
  const EX = DA.exploration;
  const G = EX.gantt;
  const SCALE_KEY = "exploration.scale";
  let editMode = false;  // D-A-041: kept across reloads of the plan while the page is open

  const mark = () => el("img", { src: DA.mark("exploration"), alt: "", class: "ex-mark-img" });
  const base = (ctx) => "/api/exploration/p/" + ctx.pid;
  const fmt = (isoDate) => (isoDate ? new Date(isoDate + "T00:00:00").toLocaleDateString("fr-CA",
    { day: "2-digit", month: "short", year: "2-digit" }) : "—");
  const short = (isoDate) => (isoDate ? new Date(isoDate + "T00:00:00").toLocaleDateString("fr-CA",
    { day: "2-digit", month: "short" }) : "—");  // 0.60.137: grid cells; the year is in the tooltip
  function savedScale() {
    try { const v = localStorage.getItem(SCALE_KEY); return G.SCALES[v] ? v : "fit"; } catch (e) { return "fit"; }
  }
  function saveScale(v) { try { localStorage.setItem(SCALE_KEY, v); } catch (e) { /* private window */ } }

  /* ---------- Shell ---------- */
  function layout(main, ctx, active) {
    const page = el("section", { class: "ag-page ex-page" });
    const nav = [["plan", "Plan"], ["transfer", "Import / Export"]];
    main.append(el("div", { class: "ag-layout" },
      el("aside", { class: "ag-sidebar ag-shell-exploration" },
        el("div", { class: "ag-sidebar-mark" }, mark()),
        ctx ? DA.spaces.withStar(el("select", { class: "ag-project-picker", "aria-label": "Space",
          onchange: (ev) => { location.hash = "#/exploration/" + ev.target.value + "/" + active; } },
        DA.session.projects.map((p) => el("option", { value: p.key, selected: p.key === ctx.key }, p.key + " · " + p.name))), ctx.key) : null,
        ctx ? el("nav", { class: "ag-nav", "aria-label": "Exploration" }, nav.map(([v, label]) =>
          el("a", { class: "ag-nav-item" + (active === v ? " active" : ""), href: "#/exploration/" + ctx.key + "/" + v,
            "aria-current": active === v ? "page" : null }, label))) : null,
        ctx ? DA.spaces.allLink("exploration") : DA.spaces.sidebar("exploration", (k) => "#/exploration/" + k + "/plan")),  // D-B-098
      page));
    return page;
  }

  function picker(main) {
    const page = layout(main, null);
    page.append(el("div", { class: "page-head" }, el("h1", null, "Exploration"),
      el("p", { class: "muted" }, "Plan du projet sur plusieurs mois (phases, tasks, Gantt). Choisissez un Space.")));
    if (!DA.session.projects.length) { page.append(el("div", { class: "empty" }, el("p", null, "Aucun Space accessible."))); return; }
    page.append(el("div", { class: "project-list" }, DA.session.projects.map((p) =>
      el("a", { class: "project ag-project-card", href: "#/exploration/" + p.key + "/plan" },
        el("div", { class: "project-top" }, el("span", { class: "key" }, p.key), DA.roleBadge(p.role)),
        el("h2", null, p.name), el("p", { class: "muted" }, p.description || "Aucune description.")))));
  }

  async function render(main, parts) {
    clear(main);
    main.classList.add("ag-main");
    const key = (parts[0] || "").toUpperCase();
    const project = DA.session.projects.find((p) => p.key === key);
    if (!project) {
      if (DA.spaces.enter("exploration", parts, (k) => "#/exploration/" + k + "/plan")) return;
      picker(main);
      return;
    }
    const ctx = { key, pid: project.id, project, view: parts[1] || "plan" };
    const page = layout(main, ctx, ctx.view === "transfer" ? "transfer" : "plan");
    try {
      ctx.data = await api.get(base(ctx) + "/plan");
      if (ctx.view === "transfer") EX.transferView(page, ctx, () => render(main, parts));
      else planView(page, ctx, () => render(main, parts));
    } catch (err) {
      page.append(el("div", { class: "empty" }, el("p", null, err.message)));
    }
  }

  /* ---------- Plan view ---------- */
  function canFollow(ctx, task) {
    return ctx.data.can_admin || (ctx.data.role === "editor" && task.owner_id === ctx.data.me);
  }

  function summary(tasks) {
    const count = (fn) => tasks.filter(fn).length;
    const end = tasks.reduce((m, t) => (t.end > m ? t.end : m), "");
    return el("div", { class: "ex-summary" },
      el("span", { class: "ex-chip" }, tasks.length + " task(s)"),
      el("span", { class: "ex-chip ex-chip-done" }, count((t) => t.status === "done") + " terminée(s)"),
      el("span", { class: "ex-chip ex-chip-doing" }, count((t) => t.status === "doing") + " en cours"),
      el("span", { class: "ex-chip ex-chip-late" }, count((t) => t.late) + " en retard"),
      el("span", { class: "ex-chip" }, "Fin prévue : " + fmt(end)));
  }

  function statusControl(ctx, task, reload) {
    if (!canFollow(ctx, task)) {
      return el("span", { class: "badge ex-status ex-status-" + task.status }, task.status_label);
    }
    const select = el("select", { class: "ex-status-select ex-status-" + task.status, "aria-label": "Status de " + task.code },
      ctx.data.statuses.map((s) => el("option", { value: s.key, selected: s.key === task.status }, s.label)));
    select.addEventListener("change", async () => {
      try { await api.patch(base(ctx) + "/tasks/" + task.id, { status: select.value }); reload(); }
      catch (err) { toast(err.message, "error"); reload(); }
    });
    return select;
  }

  function planView(page, ctx, reload) {
    const data = ctx.data;
    const st = EX.state(ctx.key);  // 0.60.137 (D-O-150): folds, filters, meeting view
    let scale = savedScale();
    let mine = !!(DA.myItems && DA.myItems());  // « Mes éléments » (D-B-033) checks « Mes tasks »
    const head = el("div", { class: "page-head ex-head" },
      el("div", null, el("h1", null, "Exploration — " + ctx.project.name),
        el("p", { class: "muted" }, "Plan du projet sur plusieurs mois : niveau abstrait, indépendant des tickets Agile.")));
    const start = el("input", { type: "date", value: data.start_date, disabled: !data.can_admin, "aria-label": "Plan Start" });
    start.addEventListener("change", async () => {
      try { await api.put(base(ctx) + "/plan", { start_date: start.value }); reload(); } catch (err) { toast(err.message, "error"); }
    });
    const scaleSel = el("select", { "aria-label": "Échelle du Gantt" },
      Object.entries(G.SCALES).map(([k, v]) => el("option", { value: k, selected: k === scale }, v.label)));
    scaleSel.addEventListener("change", () => { scale = scaleSel.value; saveScale(scale); draw(); });
    const mineBox = el("input", { type: "checkbox", checked: mine, disabled: editMode });
    mineBox.addEventListener("change", () => { mine = mineBox.checked; draw(); });
    /* D-A-041: edit mode (administrators) -- move tasks line by line (⠿ drag, ↑ ↓), into another phase, whole phases. */
    const editBtn = data.can_admin ? el("button", { type: "button", class: "btn" + (editMode ? " btn-primary" : ""),
      "aria-pressed": String(editMode), title: "Déplacer les tasks ligne par ligne et les redistribuer entre les phases",
      onclick: () => { editMode = !editMode; reload(); } }, editMode ? "✎ Mode édition : ON" : "✎ Mode édition : OFF") : null;
    const ED = EX.editing(ctx, data, reload);
    const phases = () => [...new Set(data.tasks.map((t) => t.phase))];
    const meetingBtn = el("button", { type: "button", class: "btn" + (st.compact ? " btn-primary" : ""), "aria-pressed": String(st.compact),
      title: "Cache les colonnes de détail : drapeau, ID et nom de la task seulement, pour les réunions",
      "data-new": "0.60.137-meeting-view", onclick: () => { st.compact = !st.compact; meetingBtn.classList.toggle("btn-primary", st.compact);
        meetingBtn.setAttribute("aria-pressed", String(st.compact)); draw(); } }, "▤ Vue réunion");
    const foldBtns = el("span", { class: "ex-fold-all" },
      el("button", { type: "button", class: "btn btn-small", disabled: editMode, "data-new": "0.60.137-fold-all",
        onclick: () => { st.foldAll(phases()); draw(); } }, "Replier les phases"),
      el("button", { type: "button", class: "btn btn-small", disabled: editMode, onclick: () => { st.unfoldAll(); draw(); } }, "Tout déplier"));
    const toolbar = el("div", { class: "ex-toolbar" },
      el("label", { class: "ex-inline" }, "Plan Start", start),
      el("label", { class: "ex-inline" }, "Échelle", scaleSel),
      el("label", { class: "check" }, mineBox, "Mes tasks"),
      meetingBtn, foldBtns,
      el("span", { class: "ex-spacer" }), editBtn,
      el("a", { class: "btn", href: base(ctx) + "/export.xlsx", download: "" }, "Exporter Excel"),
      data.can_admin ? el("a", { class: "btn", href: "#/exploration/" + ctx.key + "/transfer" }, "Importer…") : null,
      data.can_admin ? el("button", { type: "button", class: "btn btn-primary", onclick: () => taskDialog(ctx, null, reload) },
        "+ Task") : null);
    const filters = el("div");
    const holder = el("div");
    page.append(head, EX.synthesis(ctx, st, reload), toolbar, filters, editMode ? el("p", { class: "ex-edit-help" }, "Mode édition : glissez une ligne par sa poignée ⠿ "
      + "(sur une task pour la placer avant elle, sur l'en-tête d'une phase pour la mettre en tête de cette phase), ou utilisez ↑ ↓. "
      + "Au bord de sa phase, ↑ / ↓ la fait passer dans la phase voisine. Les ↑ ↓ d'une phase déplacent toute la phase. "
      + "L'ordre est celui de l'affichage ; les dates suivent toujours durées et prédécesseurs.") : "",  // "" -- a null would print « null »
      summary(data.tasks), holder, legend());

    function cells(t, index) {
      return {
        move: editMode ? [el("span", { class: "ex-grip", title: "Glisser pour déplacer", "aria-hidden": "true" }, "⠿"),
          el("button", { type: "button", class: "link-btn", "aria-label": "Monter " + t.code, disabled: index === 0,
            onclick: () => ED.moveTask(index, -1) }, "↑"),
          el("button", { type: "button", class: "link-btn", "aria-label": "Descendre " + t.code, disabled: index === data.tasks.length - 1,
            onclick: () => ED.moveTask(index, 1) }, "↓")] : null,
        flag: EX.flag(t.country, EX.countryName(data, t.country)),
        code: t.code,
        // 0.60.137: the predecessors move to the tooltip (and the dialog), the name gets the whole column
        title: el("button", { type: "button", class: "link-btn", onclick: () => taskDialog(ctx, t, reload),
          title: t.title + (t.predecessors.length ? "\nAprès " + t.predecessors.join(", ") : "") + (t.description ? "\n" + t.description : "") }, t.title),
        owner: t.owner_name || el("span", { class: "muted" }, "—"),
        skill: t.skill || el("span", { class: "muted" }, "—"),
        duration: Number(t.duration_weeks) === 0 ? el("span", { title: "Milestone" }, "◆") : t.duration_weeks + " sem.",
        start: el("span", { title: fmt(t.start) }, short(t.start)),
        finish: el("span", { class: t.late ? "ex-late-text" : null, title: fmt(t.end) }, short(t.end)),
        status: statusControl(ctx, t, reload),
        progress: t.progress + " %",
      };
    }
    function phaseTools(phase, first) {
      if (!data.can_admin) return null;
      const startAt = data.tasks.indexOf(first);
      return el("span", { class: "ex-phase-tools" },
        editMode ? [el("button", { type: "button", class: "link-btn", title: "Monter la phase", "aria-label": "Monter la phase "
          + (phase || "Sans phase"), onclick: () => ED.movePhase(startAt, -1) }, "↑"),
        el("button", { type: "button", class: "link-btn", title: "Descendre la phase", "aria-label": "Descendre la phase "
          + (phase || "Sans phase"), onclick: () => ED.movePhase(startAt, 1) }, "↓")] : null,
        el("button", { type: "button", class: "link-btn", title: "Ajouter une task à la fin de cette phase",
          onclick: () => taskDialog(ctx, null, reload, { phase }) }, "+ Task"));
    }
    let keepLeft = 0;
    function draw() {
      const old = holder.querySelector(".ex-scroll");
      if (old) keepLeft = old.scrollLeft;
      clear(filters);
      filters.append(EX.filterBar(data, st, draw, editMode));
      let tasks = editMode ? data.tasks : data.tasks.filter((t) => EX.matches(t, st.filters));
      if (mine && !editMode) tasks = tasks.filter((t) => t.owner_id === data.me);
      if (!tasks.length) {
        clear(holder);
        holder.append(el("div", { class: "empty" }, el("p", null, mine ? "Aucune task ne vous est attribuée."
          : st.active() ? "Aucune task ne correspond aux filtres." : "Plan vide. Importez un fichier Excel ou ajoutez une task.")));
        return;
      }
      const out = EX.grid.draw(holder, { data, tasks, scale, st, edit: editMode, cells, phaseTools, onFold: draw,
        wrapRow: (row, t, phase) => (editMode ? ED.wire(row, t, phase) : row) });
      out.scroll.scrollLeft = keepLeft;
      out.pan.sync();
      if (scale === "fit" && !fitted) {  // second pass: spread the plan over the free width
        const free = Math.max(out.scroll.clientWidth - out.leftW - 4, 240);
        const px = Math.max(0.8, Math.min(8, free / out.r.total));
        if (Math.abs(px - G.SCALES.fit.px) > 0.05) { G.SCALES.fit.px = px; fitted = true; draw(); fitted = false; }
      }
    }
    let fitted = false;
    draw();
    const onResize = () => { if (document.body.contains(holder)) draw(); };
    window.addEventListener("resize", onResize);
    window.addEventListener("hashchange", () => window.removeEventListener("resize", onResize), { once: true });
  }

  function legend() {
    const item = (cls, label) => el("span", { class: "ex-legend-item" }, el("span", { class: "ex-swatch " + cls }), label);
    return el("p", { class: "ex-legend muted" }, item("ex-planned", "Planifiée"), item("ex-done", "Terminée"),
      item("ex-late", "En retard"), item("ex-blocked", "Bloquée"), item("ex-milestone-sw", "Milestone"),
      item("ex-today-sw", "Aujourd'hui"), item("ex-crit-sw", "Chemin critique"), item("ex-finish-sw", "Fin prévue"),
      item("ex-buffer-sw", "Contingence calendrier"));
  }

  /* ---------- Task dialog: full (admin), follow-up (owner) or read-only ---------- */
  function taskDialog(ctx, task, reload, preset) {
    const data = ctx.data;
    const admin = data.can_admin;
    const follow = task ? canFollow(ctx, task) : admin;
    const t = task || Object.assign({ code: "", phase: "", title: "", description: "", owner_id: null, duration_weeks: 1,
      start_date: "", predecessors: [], status: "todo", progress: 0, note: "", country: "", skill: "", effort_hours: null }, preset || {});
    const input = (name, value, attrs) => el("input", Object.assign({ name, type: "text", value: value ?? "", disabled: !admin }, attrs || {}));
    const code = input("code", t.code, { maxlength: 20, placeholder: "auto (T1, T2…)" });
    const phase = input("phase", t.phase, { maxlength: 80, list: "ex-phases" });
    const title = input("title", t.title, { maxlength: 200, required: true });
    const description = el("textarea", { rows: 2, maxlength: 4000, disabled: !admin }, t.description);
    const owner = el("select", { disabled: !admin }, el("option", { value: "" }, "— non attribuée —"),
      data.members.map((m) => el("option", { value: m.id, selected: m.id === t.owner_id }, m.display_name)));
    const weeks = input("duration_weeks", t.duration_weeks, { type: "number", min: 0, max: 520, step: "0.5" });
    const imposed = input("start_date", t.start_date || "", { type: "date" });
    /* 0.60.137 (D-O-150): country responsible (flag), skill, own effort estimate. */
    const country = el("select", { disabled: !admin, "data-new": "0.60.137-country" }, el("option", { value: "" }, "— aucun —"),
      (data.countries || []).map((c) => el("option", { value: c.code, selected: c.code === t.country }, c.fr)));
    const countryFlag = el("span", { class: "ex-flag-preview" }, EX.flag(t.country, EX.countryName(data, t.country)));
    country.addEventListener("change", () => { clear(countryFlag); countryFlag.append(EX.flag(country.value, EX.countryName(data, country.value))); });
    const skill = input("skill", t.skill, { maxlength: 60, list: "ex-skills", placeholder: "ex. Mécanique, Firmware", "data-new": "0.60.137-skill" });
    const skills = el("datalist", { id: "ex-skills" }, [...new Set(data.tasks.map((x) => x.skill).filter(Boolean))].map((v) => el("option", { value: v })));
    const hpw = (data.settings || {}).hours_per_week || 40;
    const effort = input("effort_hours", t.effort_hours ?? "", { type: "number", min: 0, step: "1", "data-new": "0.60.137-effort",
      placeholder: "auto : " + Math.round(Number(t.duration_weeks || 0) * hpw) + " h" });
    weeks.addEventListener("input", () => { effort.placeholder = "auto : " + Math.round(Number(weeks.value || 0) * hpw) + " h"; });
    const preds = input("predecessors", (t.predecessors || []).join(", "), { placeholder: "ex. T1, T3" });
    const status = el("select", { disabled: !follow }, data.statuses.map((s) => el("option", { value: s.key, selected: s.key === t.status }, s.label)));
    const progress = el("input", { type: "number", min: 0, max: 100, step: 5, value: t.progress, disabled: !follow });
    const note = el("textarea", { rows: 2, maxlength: 500, disabled: !follow }, t.note);
    const error = el("p", { class: "form-error", role: "alert" });
    const phases = el("datalist", { id: "ex-phases" }, [...new Set(data.tasks.map((x) => x.phase).filter(Boolean))].map((p) => el("option", { value: p })));

    let close = null;
    async function submit(ev) {
      ev.preventDefault();
      error.textContent = "";
      const body = follow && !admin ? {} : { code: code.value, phase: phase.value, title: title.value, description: description.value,
        owner_id: owner.value ? Number(owner.value) : null, duration_weeks: weeks.value, start_date: imposed.value || null,
        predecessors: preds.value, country: country.value, skill: skill.value, effort_hours: effort.value === "" ? null : effort.value };
      if (follow) Object.assign(body, { status: status.value, progress: progress.value, note: note.value });
      try {
        if (task) await api.patch(base(ctx) + "/tasks/" + task.id, body);
        else await api.post(base(ctx) + "/tasks", body);
        close();
        toast(task ? "Task mise à jour." : "Task ajoutée.", "success");
        reload();
      } catch (err) { error.textContent = err.message; }
    }
    async function remove() {
      if (!window.confirm("Retirer " + task.code + " du plan ?")) return;
      try { await api.del(base(ctx) + "/tasks/" + task.id); close(); reload(); } catch (err) { error.textContent = err.message; }
    }
    const form = el("form", { class: "ex-form", onsubmit: submit },
      !admin ? el("p", { class: "muted" }, follow ? "Vous suivez cette task : status, avancement et note. La structure du plan "
        + "est gérée par un administrateur." : "Lecture seule : seul le responsable ou un administrateur modifie cette task.") : null,
      /* 0.60.137: three fields per row -- the dialog grows wider, not taller (D-B-118). */
      el("div", { class: "form-row ex-row3" }, field("ID", code), field("Phase", phase),
        field("Pays responsable", el("span", { class: "ex-country-pick" }, countryFlag, country))),
      field("Task", title), field("Description", description), phases, skills,
      el("div", { class: "form-row ex-row3" }, field("Owner", owner), field("Skill", skill),
        field("Effort (h)", effort, "Vide = durée × " + hpw + " h / semaine")),
      el("div", { class: "form-row ex-row3" }, field("Duration (weeks, 0 = milestone)", weeks),
        field("Predecessors", preds, "Finish → Start, séparés par des virgules"),
        field("Start No Earlier Than", imposed, "Optionnel : pas avant cette date")),
      task ? el("p", { class: "muted" }, "Planifiée du " + fmt(task.start) + " au " + fmt(task.end)
        + (task.late ? " — en retard" : "") + (task.critical ? " — sur le chemin critique" : " — marge " + task.slack_days + " j") + ".") : null,
      el("div", { class: "form-row ex-row3" }, field("Status", status), field("Progress (%)", progress), field("Note de suivi", note)),
      error,
      el("div", { class: "form-actions" },
        task && admin ? el("button", { type: "button", class: "btn btn-danger", onclick: remove }, "Retirer") : null,
        el("button", { type: "button", class: "btn", onclick: () => close() }, admin || follow ? "Annuler" : "Fermer"),
        admin || follow ? el("button", { type: "submit", class: "btn btn-primary" }, task ? "Enregistrer" : "Ajouter") : null));
    close = modal(task ? task.code + " — " + task.title : "Nouvelle task", form);
  }

  EX.base = base;
  DA.registerModule("exploration", render);
})();

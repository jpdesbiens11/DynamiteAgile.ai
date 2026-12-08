/* Exploration - top tab (D-B-019): per project, a multi-month plan of the
   ore extraction as a simple Gantt (phases, tasks, predecessors, weeks,
   owners, status). Administrators shape the plan (or import it from Excel);
   owners follow their tasks up. Not linked to Agile tickets. */
(function () {
  "use strict";

  const { api, el, clear, toast } = DA;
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
  const taskDialog = (...args) => EX.taskDialog(...args);  // plan_dialog.js (0.60.138)

  /* ---------- Shell ---------- */
  function layout(main, ctx, active) {
    const page = el("section", { class: "ag-page ex-page" });
    const nav = [["plan", "Plan"], ["people", "Assignees"], ["transfer", "Import / Export"]];  // 0.60.138: Assignees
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
    const page = layout(main, ctx, ["transfer", "people"].includes(ctx.view) ? ctx.view : "plan");
    try {
      if (ctx.view === "people") { await EX.peopleView(page, ctx, () => render(main, parts)); return; }
      ctx.data = await api.get(base(ctx) + "/plan");
      if (ctx.view === "transfer") EX.transferView(page, ctx, () => render(main, parts));
      else planView(page, ctx, () => render(main, parts), ctx.view === "full");  // « full »: the Gantt window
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

  function planView(page, ctx, reload, alone) {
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
    /* 0.60.138 (D-O-151): − / + of the pan bar and Ctrl + wheel -- the date under the pointer stays under the pointer. */
    function zoom(factor, clientX) {
      const box = holder.querySelector(".ex-scroll");
      const px = G.SCALES[scale].px;
      const next = Math.max(0.5, Math.min(30, px * factor));
      if (!box || Math.abs(next - px) < 0.01) return;
      const at = clientX - box.getBoundingClientRect().left - (last ? last.leftW : 0);  // pointer, inside the time part
      const day = (box.scrollLeft + at) / px;
      G.SCALES.zoom.px = next;
      G.saveZoom(next);
      scale = "zoom";
      saveScale(scale);
      scaleSel.value = "zoom";
      keepLeft = Math.max(0, day * next - at);
      draw(true);
    }
    const mineBox = el("input", { type: "checkbox", checked: mine, disabled: editMode });
    mineBox.addEventListener("change", () => { mine = mineBox.checked; draw(); });
    /* D-A-041: edit mode (administrators) -- move tasks line by line (⠿ drag, ↑ ↓), into another phase, whole phases. */
    const editBtn = data.can_admin ? el("button", { type: "button", class: "btn" + (editMode ? " btn-primary" : ""),
      "aria-pressed": String(editMode), title: "Déplacer les tasks ligne par ligne et les redistribuer entre les phases",
      onclick: () => { editMode = !editMode; reload(); } }, editMode ? "✎ Mode édition : ON" : "✎ Mode édition : OFF") : null;
    const ED = EX.editing(ctx, data, reload);
    const phases = () => [...new Set(data.tasks.map((t) => t.phase))];
    /* 0.60.143 (D-O-156): two rows -- the plan and its actions, then how the Gantt is shown (small buttons in groups). */
    const meetingBtn = el("button", { type: "button", class: "btn btn-small" + (st.compact ? " btn-primary" : ""), "aria-pressed": String(st.compact),
      title: "Cache les colonnes de détail : drapeau, ID et nom de la task seulement, pour les réunions",
      "data-new": "0.60.137-meeting-view", onclick: () => { st.compact = !st.compact; meetingBtn.classList.toggle("btn-primary", st.compact);
        meetingBtn.setAttribute("aria-pressed", String(st.compact)); draw(); } }, "▤ Vue réunion");
    const moneyBtn = el("button", { type: "button", class: "btn btn-small" + (st.money ? " btn-primary" : ""), "aria-pressed": String(st.money),
      title: "Colonnes Effort et Coût de chaque task, totaux par phase", "data-new": "0.60.139-money-columns",
      onclick: () => { st.money = !st.money; moneyBtn.classList.toggle("btn-primary", st.money); moneyBtn.setAttribute("aria-pressed", String(st.money)); draw(); } },
    "h · $");
    const foldBtns = [
      el("button", { type: "button", class: "btn btn-small", disabled: editMode, "data-new": "0.60.137-fold-all",
        onclick: () => { st.foldAll(phases()); draw(); } }, "Replier les phases"),
      el("button", { type: "button", class: "btn btn-small", disabled: editMode, onclick: () => { st.unfoldAll(); draw(); } }, "Tout déplier")];
    const fullBtn = el("button", { type: "button", class: "btn btn-small", "data-new": "0.60.138-fullscreen",
      title: "Seulement le Gantt, sur tout l'écran (Échap pour revenir)" });
    const windowBtn = alone ? null : el("button", { type: "button", class: "btn btn-small ex-not-full", "data-new": "0.60.138-gantt-window",
      title: "Ouvre seulement le Gantt dans sa propre fenêtre (un 2e écran en réunion)", onclick: () => EX.pan.openWindow(ctx.key) }, "↗ Fenêtre Gantt");
    const group = (label, ...nodes) => el("span", { class: "ex-btn-group", role: "group", "aria-label": label }, nodes);
    const toolbar = el("div", { class: "ex-toolbar" },
      el("label", { class: "ex-inline ex-not-full" }, "Plan Start", start),
      el("label", { class: "ex-inline" }, "Échelle", scaleSel),
      el("label", { class: "check" }, mineBox, "Mes tasks"),
      el("span", { class: "ex-actions-right" }, editBtn,  // one block on the right: it wraps whole on a narrow screen
        el("span", { class: "ex-btn-group ex-not-full", role: "group", "aria-label": "Exporter le plan" },
          el("span", { class: "ex-inline" }, "Exporter"),
          el("a", { class: "btn btn-small", href: base(ctx) + "/export.xlsx", download: "", title: "Le plan en classeur Excel (.xlsx)" }, "Excel"),
          EX.pdfButton(ctx, st, () => ({ edit: editMode, mine })),  // 0.60.143 (D-O-156): right of Excel
          el("a", { class: "btn btn-small", href: base(ctx) + "/export.html?lang=" + ((DA.lang && DA.lang()) === "en" ? "en" : "fr"),
            download: "", "data-new": "0.60.144-gantt-html", title: "Le Gantt interactif en un seul fichier .html, en lecture seule : "
              + "à envoyer par courriel ou Teams, il s'ouvre dans un navigateur, sans compte ni serveur" }, "HTML"),  // D-O-157
          el("a", { class: "btn btn-small", href: base(ctx) + "/export.html?blank=1&lang=" + ((DA.lang && DA.lang()) === "en" ? "en" : "fr"),
            download: "", "data-new": "0.60.148-gantt-blank", title: "Le lecteur de Gantt vide, au titre générique, sans rien de ce Space : "
              + "on y ouvre n'importe quel classeur Excel de plan (« Ouvrir un Excel… »)" }, "HTML vierge")),
        data.can_admin ? el("a", { class: "btn ex-not-full", href: "#/exploration/" + ctx.key + "/transfer" }, "Importer…") : null,
        data.can_admin ? el("button", { type: "button", class: "btn btn-primary", onclick: () => taskDialog(ctx, null, reload) },
          "+ Task") : null));
    const viewbar = el("div", { class: "ex-toolbar ex-viewbar", role: "toolbar", "aria-label": "Affichage du Gantt" },
      group("Colonnes", meetingBtn, moneyBtn), group("Phases", ...foldBtns), group("Fenêtre", fullBtn, windowBtn));
    const filters = el("div");
    const holder = el("div");
    page.append(head, EX.synthesis(ctx, st, reload), toolbar, viewbar, filters, editMode ? el("p", { class: "ex-edit-help", "data-new": "0.60.138-inline-edit" },
      "Mode édition : changez le pays (drapeau ▾), l'Owner et les skills directement sur la ligne. Glissez une ligne par sa poignée ⠿ "
      + "(sur une task pour la placer avant elle, sur l'en-tête d'une phase pour la mettre en tête de cette phase), ou utilisez ↑ ↓. "
      + "Au bord de sa phase, ↑ / ↓ la fait passer dans la phase voisine. Les ↑ ↓ d'une phase déplacent toute la phase. "
      + "L'ordre est celui de l'affichage ; les dates suivent toujours durées et prédécesseurs.") : "",  // "" -- a null would print « null »
      // 0.60.138: counters and legend above the box -- the page ends where the box fills the window, so one wheel goes
      // down the page, then down the list (plan_pan.js)
      el("div", { class: "ex-infoline" }, summary(data.tasks), legend()), holder);

    function cells(t, index) {
      return Object.assign({
        move: editMode ? [el("span", { class: "ex-grip", title: "Glisser pour déplacer", "aria-hidden": "true" }, "⠿"),
          el("button", { type: "button", class: "link-btn", "aria-label": "Monter " + t.code, disabled: index === 0,
            onclick: () => ED.moveTask(index, -1) }, "↑"),
          el("button", { type: "button", class: "link-btn", "aria-label": "Descendre " + t.code, disabled: index === data.tasks.length - 1,
            onclick: () => ED.moveTask(index, 1) }, "↓")] : null,
        flag: EX.flags(data, t.country),
        code: t.code,
        // 0.60.137: the predecessors move to the tooltip (and the dialog), the name gets the whole column
        title: el("button", { type: "button", class: "link-btn", onclick: () => taskDialog(ctx, t, reload),
          title: t.title + (t.predecessors.length ? "\nAprès " + t.predecessors.join(", ") : "") + (t.description ? "\n" + t.description : "") }, t.title),
        owner: t.owner_name || el("span", { class: "muted" }, "—"),
        skill: EX.skills(data, t.skill, true),
        duration: Number(t.duration_weeks) === 0 ? el("span", { title: "Milestone" }, "◆")
          : t.kind === "buy" ? el("span", { class: "ex-buy-dur", title: EX.gantt.buyText(t) }, t.duration_weeks + " sem.")  // 0.60.142
            : t.duration_weeks + " sem.",
        effort: el("span", { class: t.effort_auto ? "ex-auto" : null, title: t.effort_auto ? "Calculé : durée × heures par semaine"
          : "Saisi sur la task" }, EX.num(t.effort, 0) + " h"),
        cost: el("span", { title: EX.num(t.effort, 1) + " h × " + EX.num(t.rate, 2) + " /h" }, t.cost ? EX.money(t.cost, (data.settings || {}).currency) : "—"),
        // 0.60.140 (D-O-153): the non-HR lines of the task, one per line in the tooltip
        nonhr: el("span", { class: t.non_hr ? null : "ex-auto", title: (t.costs || []).map((x) => EX.costTag(data, x.category) + " · "
          + (x.label || "—") + " : " + EX.money(x.amount, (data.settings || {}).currency) + (x.country ? " (" + x.country + ")" : "")).join("\n")
          || "Aucun coût non-RH" },
        t.non_hr ? EX.money(t.non_hr, (data.settings || {}).currency) : "—"),
        start: el("span", { title: fmt(t.start) }, short(t.start)),
        finish: el("span", { class: t.late ? "ex-late-text" : null, title: fmt(t.end) }, short(t.end)),
        status: statusControl(ctx, t, reload),
        progress: t.progress + " %",
      }, editMode ? EX.editCells(ctx, t, reload) : {});  // 0.60.138 (D-O-151): country, owner, skills on the line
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
    let keepLeft = 0, keepTop = 0, last = null;
    function draw(zoomed) {
      const old = holder.querySelector(".ex-scroll");
      if (old) { if (zoomed !== true) keepLeft = old.scrollLeft; keepTop = old.scrollTop; }
      EX.closePopover();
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
      const out = last = EX.grid.draw(holder, { data, tasks, scale, st, edit: editMode, cells, phaseTools, onFold: draw, onZoom: zoom,
        open: (t) => taskDialog(ctx, t, reload), wrapRow: (row, t, phase) => (editMode ? ED.wire(row, t, phase) : row) });
      out.scroll.scrollLeft = keepLeft;
      out.scroll.scrollTop = keepTop;
      out.pan.sync();
      if (scale === "fit" && !fitted) {  // second pass: spread the plan over the free width
        const free = Math.max(out.scroll.clientWidth - out.leftW - 4, 240);
        const px = Math.max(0.8, Math.min(8, free / out.r.total));
        if (Math.abs(px - G.SCALES.fit.px) > 0.05) { G.SCALES.fit.px = px; fitted = true; draw(); fitted = false; }
      }
    }
    let fitted = false;
    EX.pan.fullscreen(page, fullBtn, () => draw(), alone);
    draw();
    const onResize = () => { if (document.body.contains(holder)) draw(); };
    window.addEventListener("resize", onResize);
    window.addEventListener("hashchange", () => window.removeEventListener("resize", onResize), { once: true });
  }

  function legend() {
    const item = (cls, label) => el("span", { class: "ex-legend-item" }, el("span", { class: "ex-swatch " + cls }), label);
    return el("p", { class: "ex-legend muted" }, item("ex-planned", "Planifiée"), item("ex-done", "Terminée"),
      item("ex-late", "En retard"), item("ex-blocked", "Bloquée"), item("ex-milestone-sw", "Milestone"),
      item("ex-today-sw", "Aujourd'hui"), el("span", { class: "ex-legend-item", "data-new": "0.60.138-critical-links",
        title: "Chaque task critique part de la fin de la task critique qui la fait commencer" },
      el("span", { class: "ex-swatch ex-crit-sw" }), "Chemin critique"), item("ex-finish-sw", "Fin prévue"),
      item("ex-buffer-sw", "Contingence calendrier"),
      el("span", { class: "ex-legend-item", "data-new": "0.60.142-buy-legend",  // 0.60.142 (D-O-155)
        title: "Achat : commande, puis délai fournisseur sans heure ni coût RH, puis réception / inspection" },
      el("span", { class: "ex-swatch ex-buy-sw" }), "Délai fournisseur"));
  }

  EX.base = base;
  DA.registerModule("exploration", render);
})();

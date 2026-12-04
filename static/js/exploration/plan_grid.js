/* Exploration (0.60.137, D-O-150): the Gantt grid. One scroll box holds the table: its header (column titles, pan bar,
   months) stays at the top when the list goes down, the task columns stay on the left when the timeline pans
   (plan_pan.js). Phases (WP) fold; the critical path is a red staircase down to the finish line, then the
   contingency band. 0.60.138 (D-O-151): the staircase follows the links (each critical task from the end of the
   critical task that drives it), a click on a bar opens its task. */
(function () {
  "use strict";

  const { el, clear } = DA;
  const EX = DA.exploration;
  const G = EX.gantt;

  const fmt = (isoDate) => (isoDate ? new Date(isoDate + "T00:00:00").toLocaleDateString("fr-CA",
    { day: "2-digit", month: "short", year: "2-digit" }) : "—");

  /* opts: data, tasks (filtered, display order), scale, st (EX.state), edit, cells(t, index) -> {key: node},
     phaseTools(phase, firstTask) -> nodes, wrapRow(row, task|null, phase), onFold(), open(task), onZoom(f, x). */
  function draw(holder, opts) {
    holder.style.minHeight = holder.offsetHeight + "px";  // the page keeps its place while the grid is redrawn
    clear(holder);
    const { data, tasks, scale, st, edit } = opts;
    const cols = EX.columns(edit, st.compact, st.money);
    const cur = (data.settings || {}).currency;
    const template = cols.map((c) => c.w + "px").join(" ");
    const leftW = cols.reduce((n, c) => n + c.w, 0) + 12;
    const r = G.range(data.tasks, data.start_date, data.today, data.summary);
    const grid = (cells, cls) => {
      const box = el("div", { class: "ex-cells" + (cls ? " " + cls : "") }, cells);
      box.style.gridTemplateColumns = template;  // CSSOM: allowed by the CSP
      return box;
    };
    const leftCell = (tag, content, cls) => {
      const cell = el(tag, { class: "ex-left" + (cls ? " " + cls : "") }, content);
      cell.style.width = cell.style.minWidth = cell.style.maxWidth = leftW + "px";
      return cell;
    };

    const rows = [];
    const rowOf = new Map();  // task code -> its row, or the row of its folded phase (critical path)
    let phase = null, phaseRow = null;
    tasks.forEach((t, i) => {
      if (i === 0 || t.phase !== phase) {
        phase = t.phase;
        const members = data.tasks.filter((x) => x.phase === phase);
        const shown = tasks.filter((x) => x.phase === phase);
        const folded = !edit && st.isFolded(phase);
        const flags = [...new Set(members.flatMap((x) => EX.list(x.country)))];
        const crit = members.some((x) => x.critical);
        const p = phase;
        phaseRow = el("tr", { class: "ex-phase-row" + (folded ? " ex-folded" : "") },
          leftCell("td", el("div", { class: "ex-phase-head" },
            edit ? null : el("button", { type: "button", class: "ex-fold", "aria-expanded": String(!folded),
              title: folded ? "Déplier cette phase" : "Replier cette phase",
              "aria-label": (folded ? "Déplier " : "Replier ") + (phase || "Sans phase"),
              onclick: () => { st.toggle(p); opts.onFold(); } }, folded ? "▸" : "▾"),
            el("strong", { class: "ex-phase-name" }, phase || "Sans phase"),
            el("span", { class: "muted" }, " · " + (shown.length === members.length ? members.length : shown.length + " / " + members.length)),
            flags.length ? el("span", { class: "ex-phase-flags" }, flags.map((c) => EX.flag(c, EX.countryName(data, c)))) : null,
            crit ? el("span", { class: "ex-crit-tag", title: "Cette phase porte des tasks du chemin critique" }, "critique") : null,
            st.money ? total(shown, data, "ex-phase-total", st.filters.country) : null,  // 0.60.139: what the phase shows
            opts.phaseTools(phase, t))),
          el("td", { class: "ex-gantt-cell" }, G.phaseBar(members, r, scale)));
        rows.push(opts.wrapRow(phaseRow, null, phase));
      }
      if (!edit && st.isFolded(phase)) { rowOf.set(t.code, phaseRow); return; }
      const cells = opts.cells(t, data.tasks.indexOf(t));
      const time = el("td", { class: "ex-gantt-cell" }, G.bar(t, r, scale));
      time.addEventListener("click", (ev) => {  // a click on the bar (not a drag) opens the task
        if (!EX.pan.dragged() && ev.target.closest(".ex-bar, .ex-milestone")) opts.open(t);
      });
      const row = el("tr", { class: "ex-task-row" + (t.owner_id === data.me ? " ex-mine" : "") + (t.critical ? " ex-critical-row" : ""),
        draggable: edit ? "true" : null },
        leftCell("td", grid(cols.map((c) => el("div", { class: "ex-c ex-c-" + c.key }, cells[c.key] || ""))), null), time);
      rowOf.set(t.code, row);
      rows.push(opts.wrapRow(row, t, phase));
    });

    const scroll = el("div", { class: "ex-scroll" + (st.compact ? " ex-meeting" : ""), tabindex: "0",
      "aria-label": "Gantt : molette pour descendre, Maj + molette ou glisser le temps pour aller de gauche à droite" });
    const pan = EX.pan.panBar(scroll, { r, scale, leftW, onZoom: opts.onZoom });
    const head = el("tr", null,
      leftCell("th", grid(cols.map((c) => el("div", { class: "ex-c ex-c-" + c.key, title: c.title || null,
        "data-new": c.resize ? "0.60.137-title-width" : null }, c.label,
      c.resize ? resizer(st, opts.onFold) : null)), "ex-head-cells")),
      el("th", { class: "ex-gantt-cell" }, pan.node, G.header(r, scale)));
    const table = el("table", { class: "data ex-grid" }, el("thead", null, head), el("tbody", null, rows));
    const canvas = el("div", { class: "ex-canvas" }, table);
    scroll.append(canvas);
    holder.append(scroll);
    EX.pan.fitHeight(scroll);
    criticalPath(canvas, table, tasks, rowOf, r, scale, data.summary);
    pan.sync();
    holder.style.minHeight = "";
    return { scroll, r, leftW, pan };
  }

  /* « Σ 120 h · 15 400 $ » of a group of tasks (a phase, what the filters show). With a country filter, only that
     country's share of a task of several countries, at that country's rate (the synthesis gives the same numbers). */
  function total(list, data, cls, country) {
    const s = data.settings || {};
    const one = country && country !== "-" ? country : null;
    const rate = one ? ((s.country_rates || {})[one] ?? s.hourly_rate ?? 0) : 0;
    let hours = 0, cost = 0, other = 0;
    list.forEach((t) => {
      if (!one) { hours += t.effort || 0; cost += t.cost || 0; other += t.non_hr || 0; return; }
      const n = Math.max(1, EX.list(t.country).length);
      hours += (t.effort || 0) / n; cost += (t.effort || 0) / n * rate; other += (t.non_hr || 0) / n;
    });
    // 0.60.140 (D-O-153): « Σ 120 h · RH 15 400 $ · non-RH 3 000 $ »
    return el("span", { class: cls, title: one ? "Part de " + EX.countryName(data, one) + " (taux de ce pays ; non-RH partagé entre les pays de la task)"
      : "Effort, coût RH (taux de chaque pays) et coûts non-RH" },
    "Σ " + EX.num(hours, 0) + " h" + (cost ? " · RH " + EX.money(cost, s.currency) : "") + (other ? " · non-RH " + EX.money(other, s.currency) : ""));
  }

  /* Handle on the right edge of the « Task » title: drag to widen or narrow the task name column (per browser). */
  function resizer(st, redraw) {
    const handle = el("span", { class: "ex-resize", role: "separator", "aria-orientation": "vertical", tabindex: "0",
      title: "Glisser pour élargir ou rétrécir la colonne Task", "aria-label": "Largeur de la colonne Task" });
    let from = null;
    handle.addEventListener("pointerdown", (ev) => {
      from = { x: ev.clientX, w: EX.titleWidth(st.compact), cell: handle.closest("th") };
      handle.setPointerCapture(ev.pointerId); ev.preventDefault(); ev.stopPropagation();
    });
    handle.addEventListener("pointermove", (ev) => {
      if (!from) return;
      const w = Math.max(EX.TITLE_MIN, Math.min(EX.TITLE_MAX, from.w + ev.clientX - from.x));
      from.next = w;
      handle.classList.add("ex-resizing");
      handle.style.transform = "translateX(" + (w - from.w) + "px)";  // live hint; the grid is redrawn on release
    });
    handle.addEventListener("pointerup", () => {
      if (from && from.next) { EX.setTitleWidth(st.compact, from.next); redraw(); }
      from = null;
    });
    handle.addEventListener("keydown", (ev) => {
      if (ev.key !== "ArrowLeft" && ev.key !== "ArrowRight") return;
      ev.preventDefault();
      EX.setTitleWidth(st.compact, EX.titleWidth(st.compact) + (ev.key === "ArrowLeft" ? -20 : 20));
      redraw();
      const again = document.querySelector(".ex-resize");
      if (again) again.focus();
    });
    return handle;
  }

  /* Red staircase of the critical path, link by link: each critical task from the end of the critical task that drives
     it (its predecessor that ends the day it starts) down to its own line, then along its bar; the last ones go down
     to the finish line. A task of a folded phase is drawn on the line of its phase. */
  function criticalPath(canvas, table, tasks, rowOf, r, scale, summary) {
    const crit = tasks.filter((t) => t.critical && rowOf.has(t.code));
    const cell = table.querySelector("thead th.ex-gantt-cell");
    const body = table.tBodies[0];
    if (!crit.length || !cell || !body) return;
    const top = body.getBoundingClientRect().top;
    const height = Math.round(body.getBoundingClientRect().height);
    const w = G.width(r, scale);
    const yOf = (t) => { const b = rowOf.get(t.code).getBoundingClientRect(); return Math.round(b.top - top + b.height / 2); };
    const xOf = (iso) => Math.round(G.x(r, scale, G.parse(iso)));
    const byCode = new Map(crit.map((t) => [t.code, t]));
    const finish = (summary && summary.finish) || crit.reduce((m, t) => (t.end > m ? t.end : m), "");
    const parts = [], dots = [];
    crit.forEach((t) => {
      const y = yOf(t), x0 = xOf(t.start), x1 = Math.max(xOf(t.end), x0 + 2);
      const drivers = t.predecessors.map((c) => byCode.get(c)).filter((p) => p && p.end === t.start);
      drivers.forEach((p) => parts.push("M" + xOf(p.end) + " " + yOf(p) + " V" + y));  // the step down (or up)
      if (!drivers.length) dots.push([x0, y]);  // a start of the path: the plan start or an imposed date
      parts.push("M" + x0 + " " + y + " H" + x1);  // along the bar
      if (t.end === finish) parts.push("M" + x1 + " " + y + " V" + height);  // down to the finish line
    });
    const fx = xOf(finish);
    const overlay = G.svg("svg", { class: "ex-critical-overlay", width: w, height, viewBox: "0 0 " + w + " " + height, "aria-hidden": "true" },
      G.svg("path", { class: "ex-critical-line", d: parts.join(" ") }),
      dots.map(([x, y]) => G.svg("circle", { class: "ex-critical-start", cx: x, cy: y, r: 3.5 })),
      G.svg("circle", { class: "ex-critical-end", cx: fx, cy: height - 4, r: 4 }));
    overlay.style.left = cell.offsetLeft + "px";
    overlay.style.top = body.offsetTop + "px";
    canvas.append(overlay);
  }

  EX.grid = { draw, fmt, total };
})();

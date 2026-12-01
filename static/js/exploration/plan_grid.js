/* Exploration (0.60.137, D-O-150): the Gantt grid. One scroll box holds the table: its header (column titles, months)
   stays at the top when the list goes down, the task columns stay on the left when the timeline pans. A pan bar
   above the timeline (thumb to drag, ◀ ▶, « Aujourd'hui ») and a drag on the timeline move the time part only.
   Phases (WP) fold; the critical path is a red staircase down to the finish line, then the contingency band. */
(function () {
  "use strict";

  const { el, clear } = DA;
  const EX = DA.exploration;
  const G = EX.gantt;

  const fmt = (isoDate) => (isoDate ? new Date(isoDate + "T00:00:00").toLocaleDateString("fr-CA",
    { day: "2-digit", month: "short", year: "2-digit" }) : "—");

  /* opts: data, tasks (filtered, display order), scale, st (EX.state), edit, cells(t, index) -> {key: node},
     phaseTools(phase, firstTask) -> nodes, wrapRow(row, task|null, phase), onFold(). Returns the scroll box. */
  function draw(holder, opts) {
    clear(holder);
    const { data, tasks, scale, st, edit } = opts;
    const cols = EX.columns(edit, st.compact);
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
        const flags = [...new Set(members.map((x) => x.country).filter(Boolean))];
        const crit = members.some((x) => x.critical);
        const p = phase;
        phaseRow = el("tr", { class: "ex-phase-row" + (folded ? " ex-folded" : "") },
          leftCell("td", el("div", { class: "ex-phase-head" },
            edit ? null : el("button", { type: "button", class: "ex-fold", "aria-expanded": String(!folded),
              title: folded ? "Déplier cette phase" : "Replier cette phase", "data-new": "0.60.137-fold",
              "aria-label": (folded ? "Déplier " : "Replier ") + (phase || "Sans phase"),
              onclick: () => { st.toggle(p); opts.onFold(); } }, folded ? "▸" : "▾"),
            el("strong", { class: "ex-phase-name" }, phase || "Sans phase"),
            el("span", { class: "muted" }, " · " + (shown.length === members.length ? members.length : shown.length + " / " + members.length)),
            flags.length ? el("span", { class: "ex-phase-flags" }, flags.map((c) => EX.flag(c, EX.countryName(data, c)))) : null,
            crit ? el("span", { class: "ex-crit-tag", title: "Cette phase porte des tasks du chemin critique" }, "critique") : null,
            opts.phaseTools(phase, t))),
          el("td", { class: "ex-gantt-cell" }, G.phaseBar(members, r, scale)));
        rows.push(opts.wrapRow(phaseRow, null, phase));
      }
      if (!edit && st.isFolded(phase)) { rowOf.set(t.code, phaseRow); return; }
      const cells = opts.cells(t, data.tasks.indexOf(t));
      const row = el("tr", { class: "ex-task-row" + (t.owner_id === data.me ? " ex-mine" : "") + (t.critical ? " ex-critical-row" : ""),
        draggable: edit ? "true" : null },
        leftCell("td", grid(cols.map((c) => el("div", { class: "ex-c ex-c-" + c.key }, cells[c.key] || ""))), null),
        el("td", { class: "ex-gantt-cell" }, G.bar(t, r, scale)));
      rowOf.set(t.code, row);
      rows.push(opts.wrapRow(row, t, phase));
    });

    const head = el("tr", null,
      leftCell("th", grid(cols.map((c) => el("div", { class: "ex-c ex-c-" + c.key, title: c.title || null }, c.label,
        c.resize ? resizer(st, opts.onFold) : null)), "ex-head-cells")),
      el("th", { class: "ex-gantt-cell" }, G.header(r, scale)));
    const table = el("table", { class: "data ex-grid" }, el("thead", null, head), el("tbody", null, rows));
    const canvas = el("div", { class: "ex-canvas" }, table);
    const scroll = el("div", { class: "ex-scroll" + (st.compact ? " ex-meeting" : ""), "data-new": "0.60.137-frozen-head" }, canvas);
    const pan = panBar(scroll, r, scale, leftW);
    holder.append(pan.node, scroll);
    criticalPath(canvas, table, tasks, rowOf, r, scale);
    pan.sync();
    return { scroll, r, leftW, pan };
  }

  /* Handle on the right edge of the « Task » title: drag to widen or narrow the task name column (per browser). */
  function resizer(st, redraw) {
    const handle = el("span", { class: "ex-resize", role: "separator", "aria-orientation": "vertical", tabindex: "0",
      title: "Glisser pour élargir ou rétrécir la colonne Task", "aria-label": "Largeur de la colonne Task",
      "data-new": "0.60.137-title-width" });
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

  /* Red staircase through the critical tasks (start order), then down to the finish line. */
  function criticalPath(canvas, table, tasks, rowOf, r, scale) {
    const crit = tasks.filter((t) => t.critical && rowOf.has(t.code))
      .sort((a, b) => (a.start < b.start ? -1 : a.start > b.start ? 1 : a.end < b.end ? -1 : a.end > b.end ? 1 : 0));
    const cell = table.querySelector("thead th.ex-gantt-cell");
    const body = table.tBodies[0];
    if (!crit.length || !cell || !body) return;
    const top = body.getBoundingClientRect().top;
    const height = Math.round(body.getBoundingClientRect().height);
    const w = G.width(r, scale);
    const yOf = (t) => { const b = rowOf.get(t.code).getBoundingClientRect(); return Math.round(b.top - top + b.height / 2); };
    const xOf = (iso) => G.x(r, scale, G.parse(iso));
    let d = "", px = null;
    crit.forEach((t) => {
      const y = yOf(t), x0 = xOf(t.start), x1 = Math.max(xOf(t.end), x0 + 1);
      if (px === null) d += "M" + x0 + " " + y;
      else if (x0 >= px) d += " H" + x0 + " V" + y;  // step: along the previous row to the start, then down
      else d += " V" + y + " H" + x0;  // parallel critical branch: down, then back to its start
      d += " H" + x1;
      px = x1;
    });
    const last = crit[crit.length - 1];
    const fx = r.finish ? G.x(r, scale, r.finish) : xOf(last.end);
    d += " H" + fx + " V" + height;
    const overlay = G.svg("svg", { class: "ex-critical-overlay", width: w, height, viewBox: "0 0 " + w + " " + height,
      "aria-hidden": "true", "data-new": "0.60.137-critical-path" },
    G.svg("path", { class: "ex-critical-line", d }),
    G.svg("circle", { class: "ex-critical-end", cx: fx, cy: height - 4, r: 4 }));
    overlay.style.left = cell.offsetLeft + "px";
    overlay.style.top = body.offsetTop + "px";
    canvas.append(overlay);
  }

  /* Pan bar of the timeline: a wide thumb to drag, a click on the track to jump, ◀ ▶ and « Aujourd'hui ». */
  function panBar(scroll, r, scale, leftW) {
    const thumb = el("div", { class: "ex-pan-thumb", role: "slider", tabindex: "0", "aria-label": "Faire défiler le temps",
      "aria-valuemin": "0", "aria-valuemax": "100", "aria-valuenow": "0" });
    const today = el("div", { class: "ex-pan-today", title: "Aujourd'hui" });
    const finish = el("div", { class: "ex-pan-finish", title: "Fin prévue" });
    const track = el("div", { class: "ex-pan-track", title: "Glisser pour parcourir le temps ; les tasks restent en place" },
      today, finish, thumb);
    const step = (k) => scroll.scrollBy({ left: k * Math.max(80, (scroll.clientWidth - leftW) * 0.7), behavior: "smooth" });
    const toToday = () => { scroll.scrollTo({ left: Math.max(0, G.x(r, scale, r.today) - (scroll.clientWidth - leftW) / 3), behavior: "smooth" }); };
    const node = el("div", { class: "ex-pan", "data-new": "0.60.137-pan" },
      el("button", { type: "button", class: "btn btn-small", title: "Plus tôt", "aria-label": "Plus tôt", onclick: () => step(-1) }, "◀"),
      track,
      el("button", { type: "button", class: "btn btn-small", title: "Plus tard", "aria-label": "Plus tard", onclick: () => step(1) }, "▶"),
      el("button", { type: "button", class: "btn btn-small", onclick: toToday }, "Aujourd'hui"));
    const total = () => G.width(r, scale);
    const visible = () => Math.max(1, scroll.clientWidth - leftW);
    function sync() {
      node.style.paddingLeft = Math.max(0, Math.min(leftW, scroll.clientWidth - 260)) + "px";
      const tw = track.clientWidth, all = total(), vis = Math.min(all, visible());
      const max = Math.max(0, scroll.scrollWidth - scroll.clientWidth);
      node.classList.toggle("ex-pan-idle", max < 2);
      thumb.style.width = Math.max(28, tw * vis / all) + "px";
      thumb.style.left = (max ? (tw - thumb.offsetWidth) * scroll.scrollLeft / max : 0) + "px";
      thumb.setAttribute("aria-valuenow", String(max ? Math.round(100 * scroll.scrollLeft / max) : 0));
      const at = (date) => (date ? Math.min(tw - 2, tw * G.x(r, scale, date) / all) + "px" : "-9px");
      today.style.left = at(r.today >= r.first && r.today <= r.last ? r.today : null);
      finish.style.left = at(r.finish);
    }
    let drag = null;
    thumb.addEventListener("pointerdown", (ev) => {
      drag = { x: ev.clientX, left: scroll.scrollLeft }; thumb.setPointerCapture(ev.pointerId); ev.preventDefault();
    });
    thumb.addEventListener("pointermove", (ev) => {
      if (!drag) return;
      const tw = track.clientWidth - thumb.offsetWidth, max = scroll.scrollWidth - scroll.clientWidth;
      if (tw > 0) scroll.scrollLeft = drag.left + (ev.clientX - drag.x) * max / tw;
    });
    thumb.addEventListener("pointerup", () => { drag = null; });
    thumb.addEventListener("keydown", (ev) => {
      if (ev.key === "ArrowLeft" || ev.key === "ArrowRight") { ev.preventDefault(); step(ev.key === "ArrowLeft" ? -0.5 : 0.5); }
      if (ev.key === "Home") scroll.scrollLeft = 0;
      if (ev.key === "End") scroll.scrollLeft = scroll.scrollWidth;
    });
    track.addEventListener("pointerdown", (ev) => {
      if (ev.target !== track) return;
      const b = track.getBoundingClientRect();
      const max = scroll.scrollWidth - scroll.clientWidth;
      scroll.scrollTo({ left: max * (ev.clientX - b.left - thumb.offsetWidth / 2) / Math.max(1, b.width - thumb.offsetWidth), behavior: "smooth" });
    });
    scroll.addEventListener("scroll", sync, { passive: true });
    grabToPan(scroll);
    return { node, sync };
  }

  /* Drag the timeline with the mouse to pan (the task columns stay where they are). Window listeners: once. */
  let grab = null;
  window.addEventListener("pointermove", (ev) => {
    if (!grab) return;
    if (Math.abs(ev.clientX - grab.x) > 3) { grab.moved = true; grab.scroll.classList.add("ex-grabbing"); }
    if (grab.moved) grab.scroll.scrollLeft = grab.left - (ev.clientX - grab.x);
  });
  window.addEventListener("pointerup", () => { if (grab) grab.scroll.classList.remove("ex-grabbing"); grab = null; });
  function grabToPan(scroll) {
    scroll.addEventListener("pointerdown", (ev) => {
      if (ev.pointerType !== "mouse" || ev.button !== 0 || !ev.target.closest("td.ex-gantt-cell")) return;
      grab = { scroll, x: ev.clientX, left: scroll.scrollLeft, moved: false };
    });
  }

  EX.grid = { draw, fmt };
})();

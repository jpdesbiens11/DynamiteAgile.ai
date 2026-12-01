/* Exploration - edit mode of the plan (D-A-041, administrators): move a task line by line (⠿ drag, ↑ ↓), into
   another phase, or a whole phase. The order is the display order of the plan and of the Gantt; dates still come
   from durations and predecessors. Moved out of exploration.js in 0.60.137 (500 lines per file). */
(function () {
  "use strict";

  const { api, toast } = DA;
  const EX = DA.exploration = DA.exploration || {};

  function editing(ctx, data, reload) {
    const order = data.tasks.map((t) => ({ id: t.id, phase: t.phase }));
    async function send(next, message) {
      try { await api.put(EX.base(ctx) + "/plan/order", { order: next }); if (message) toast(message, "success"); reload(); }
      catch (err) { toast(err.message, "error"); }
    }
    function moveTask(i, dir) {
      const next = order.map((x) => Object.assign({}, x));
      const j = i + dir;
      if (j < 0 || j >= next.length) return;
      if (next[j].phase !== next[i].phase) {  // at the edge of its phase: it joins the neighbouring phase
        next[i].phase = next[j].phase;
        send(next, "Déplacée dans la phase « " + (next[i].phase || "Sans phase") + " ».");
        return;
      }
      [next[i], next[j]] = [next[j], next[i]];
      send(next);
    }
    function segments() {
      const out = [];
      order.forEach((x, i) => { if (!out.length || out[out.length - 1].phase !== x.phase) out.push({ phase: x.phase, start: i, end: i });
        else out[out.length - 1].end = i; });
      return out;
    }
    function movePhase(start, dir) {
      const segs = segments();
      const k = segs.findIndex((s) => s.start === start);
      const other = segs[k + dir];
      if (!other) return;
      const [a, b] = dir < 0 ? [other, segs[k]] : [segs[k], other];
      send(order.slice(0, a.start).concat(order.slice(b.start, b.end + 1), order.slice(a.start, a.end + 1), order.slice(b.end + 1)));
    }
    let dragged = null;
    function dropAt(target, phase) {
      if (dragged === null) return;
      const next = order.map((x) => Object.assign({}, x));
      const from = next.findIndex((x) => x.id === dragged);
      const [item] = next.splice(from, 1);
      item.phase = phase;
      const at = target === null ? next.length : next.findIndex((x) => x.id === target);
      next.splice(at < 0 ? next.length : at, 0, item);
      dragged = null;
      send(next);
    }
    function dropZone(row, target, phase) {
      row.addEventListener("dragover", (ev) => { if (dragged !== null) { ev.preventDefault(); row.classList.add("ex-drop"); } });
      row.addEventListener("dragleave", () => row.classList.remove("ex-drop"));
      row.addEventListener("drop", (ev) => { ev.preventDefault(); row.classList.remove("ex-drop"); dropAt(target, phase); });
      return row;
    }
    /* A phase header (task = null: drop at the head of the phase, before its first task) or a task row. */
    function wire(row, task, phase) {
      if (!task) {
        const first = data.tasks.find((t) => t.phase === phase);
        return dropZone(row, first ? first.id : null, phase);
      }
      row.addEventListener("dragstart", (ev) => { dragged = task.id; ev.dataTransfer.effectAllowed = "move";
        ev.dataTransfer.setData("text/plain", task.code); row.classList.add("ex-dragging"); });
      row.addEventListener("dragend", () => row.classList.remove("ex-dragging"));
      return dropZone(row, task.id, task.phase);
    }
    return { moveTask, movePhase, wire };
  }

  EX.editing = editing;
})();

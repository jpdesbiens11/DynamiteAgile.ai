/* Exploration (0.60.149): saving the stand-alone Gantt file's changes into the Excel workbook itself.
   - The workbook is replaced as a whole by the structure of « Exporter : Excel » (standalone_sheets.js), changes included.
   - Session copy: before the first change of a session, the workbook as it was opened is kept as
     « <name>_session_<date>_<hh>h<mm>.xlsx » (date and time the session started) -- the users are protected and the
     copies trace the plan over time; the file's own name stays the current plan, for the whole team.
   - Autosave: a few moments after each change, into the original file (File System Access API: Chrome, Edge). A file
     opened in Excel on Windows is locked: the save waits and says so, then goes on by itself. A file changed elsewhere
     since it was read (Excel, a colleague) is never overwritten without asking.
   - Without access to the file (Firefox, Safari, a dropped file, the workbook inside the HTML): « Enregistrer l'Excel… »
     picks the file once (or downloads it), then autosave goes on. Leaving the page with unsaved changes asks first. */
(function () {
  "use strict";

  const EX = DA.exploration = DA.exploration || {};
  const XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet";
  const TYPES = [{ description: "Excel", accept: { [XLSX]: [".xlsx"] } }];
  const pad = (n) => String(n).padStart(2, "0");
  const stamp = (d) => d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()) + "_" + pad(d.getHours()) + "h" + pad(d.getMinutes());
  const clock = (d) => pad(d.getHours()) + ":" + pad(d.getMinutes());
  const LOCKED = ["NoModificationAllowedError", "InvalidStateError", "NotReadableError", "InvalidModificationError"];

  /* words(): the texts of the language shown; download(blob, name); onState(): repaint the bar */
  function make(words, download, onState) {
    const st = { handle: null, name: "", known: null, original: null, started: new Date(), copied: false, pending: null,
      dirty: false, state: "idle", detail: "", at: null, timer: null, retry: null, busy: false };

    function set(state, detail) { st.state = state; st.detail = detail || ""; onState(); }

    /* a workbook is read: a new session for it (file handle when the browser gives one) */
    function session(handle, file, bytes) {
      st.handle = handle || null;
      st.name = file ? file.name : st.name;
      st.known = handle && file ? file.lastModified : null;
      st.original = bytes || null;
      st.started = new Date();
      st.copied = !bytes;  // nothing to protect yet (blank file)
      st.pending = null; st.dirty = false;
      clearTimeout(st.retry);
      set(handle ? "linked" : "idle");
    }

    function changed(bytes, name) {
      st.pending = bytes;
      st.dirty = true;
      if (name && !st.name) st.name = name;
      if (!st.copied) { set("copy"); return; }  // the session copy first: asked once, by a click
      schedule(600);
    }

    function schedule(delay) {
      clearTimeout(st.timer);
      if (!st.handle) { set("dirty"); return; }
      set("pending");
      st.timer = setTimeout(flush, delay);
    }

    const base = () => (st.name || "plan.xlsx").replace(/\.xlsx$/i, "").replace(/_session_\d{4}-\d{2}-\d{2}_\d{2}h\d{2}$/, "");

    /* the session copy: the workbook as it was opened, named after the date and time the session started */
    async function copySession() {
      const name = base() + "_session_" + stamp(st.started) + ".xlsx";
      const blob = new Blob([st.original], { type: XLSX });
      try {
        if (window.showSaveFilePicker) {
          const h = await window.showSaveFilePicker({ suggestedName: name, types: TYPES, startIn: st.handle || "documents" });
          const w = await h.createWritable();
          await w.write(blob);
          await w.close();
        } else download(blob, name);
      } catch (err) {
        if (err && err.name === "AbortError") { set("copy"); return; }
        set("error", err.message); return;
      }
      st.copied = true;
      DA.toast(words().copied.replace("#", name), "success");
      if (st.dirty) schedule(0); else set(st.handle ? "linked" : "idle");
    }
    function skipCopy() { st.copied = true; if (st.dirty) schedule(0); }

    async function writable() {
      if (!st.handle.queryPermission) return true;
      if (await st.handle.queryPermission({ mode: "readwrite" }) === "granted") return true;
      try { return await st.handle.requestPermission({ mode: "readwrite" }) === "granted"; } catch (e) { return false; }
    }

    async function flush(force) {
      if (!st.dirty || !st.handle || st.busy) return;
      st.busy = true;
      try {
        if (!(await writable())) { set("permission"); return; }
        const now = await st.handle.getFile();
        if (st.known !== null && now.lastModified !== st.known && !force) { set("conflict"); return; }
        set("saving");
        const bytes = st.pending;
        const w = await st.handle.createWritable();
        await w.write(new Blob([bytes], { type: XLSX }));
        await w.close();
        st.known = (await st.handle.getFile()).lastModified;
        if (st.pending === bytes) st.dirty = false;
        st.at = new Date();
        clearTimeout(st.retry);
        set(st.dirty ? "pending" : "saved");
        if (st.dirty) schedule(300);
      } catch (err) {
        if (err && LOCKED.includes(err.name)) {  // open in Excel (Windows locks it) or read only: try again by itself
          set("locked");
          clearTimeout(st.retry);
          st.retry = setTimeout(() => flush(), 5000);
        } else set("error", err && err.message);
      } finally { st.busy = false; }
    }

    /* « Enregistrer l'Excel… »: choose the file once (then autosave), or download it */
    async function saveAs(bytes, suggested) {
      const data = bytes || st.pending;
      if (!data) return;
      if (!window.showSaveFilePicker) {
        download(new Blob([data], { type: XLSX }), st.name || suggested);
        st.dirty = false; st.at = new Date(); set("downloaded"); return;
      }
      try {
        st.handle = await window.showSaveFilePicker({ suggestedName: st.name || suggested, types: TYPES });
      } catch (err) { if (!err || err.name !== "AbortError") set("error", err && err.message); return; }
      st.name = st.handle.name;
      st.known = null;
      st.pending = data; st.dirty = true;
      flush(true);
    }

    window.addEventListener("beforeunload", (ev) => { if (st.dirty) { ev.preventDefault(); ev.returnValue = ""; } });

    /* the status in the bar, with the action it needs */
    function node(reload) {
      const w = words();
      const { el } = DA;
      const btn = (label, title, onclick, primary) => el("button", { type: "button", class: "btn btn-small exs-btn" + (primary ? " btn-primary" : ""), title, onclick }, label);
      const chip = (cls, text, title) => el("span", { class: "exs-save " + cls, title: title || text, role: "status" }, text);
      const s = st.state;
      if (s === "copy") {
        return el("span", { class: "exs-save-group" }, chip("is-warn", w.copyAsk.replace("#", stamp(st.started))),
          btn(w.copyBtn, w.copyTip, copySession, true), btn(w.copySkip, w.copySkipTip, skipCopy));
      }
      if (s === "saved") return chip("is-ok", w.saved.replace("#", st.name).replace("@", clock(st.at)));
      if (s === "saving" || s === "pending") return chip("is-busy", w.saving);
      if (s === "linked") return chip("is-ok", w.linked.replace("#", st.name), w.linkedTip);
      if (s === "downloaded") return chip("is-ok", w.downloaded.replace("@", clock(st.at)));
      if (s === "locked") return el("span", { class: "exs-save-group" }, chip("is-warn", w.locked), btn(w.retry, w.retry, () => flush()));
      if (s === "permission") return el("span", { class: "exs-save-group" }, chip("is-warn", w.permission), btn(w.allow, w.allow, () => flush(), true));
      if (s === "conflict") {
        return el("span", { class: "exs-save-group" }, chip("is-bad", w.conflict),
          btn(w.reloadTheirs, w.reloadTheirsTip, reload), btn(w.overwrite, w.overwriteTip, () => flush(true)));
      }
      if (s === "error") return el("span", { class: "exs-save-group" }, chip("is-bad", w.failed + " " + st.detail), btn(w.retry, w.retry, () => flush()));
      if (s === "dirty") return chip("is-warn", w.dirty);
      return null;
    }

    return { session, changed, saveAs, flush, node, state: st };
  }

  EX.standaloneSave = make;
})();

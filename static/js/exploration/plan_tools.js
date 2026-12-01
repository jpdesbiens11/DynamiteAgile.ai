/* Exploration (0.60.137, D-O-150): what the plan screen remembers and filters -- country flags, folded phases (WP),
   meeting (compact) view, filters by country, person, skill, critical path / blocking tasks. Per browser: a fold or
   a compact view is a way of looking, nothing is written on the server. */
(function () {
  "use strict";

  const { el } = DA;
  const EX = DA.exploration = DA.exploration || {};

  function load(key, fallback) {
    try { const v = localStorage.getItem(key); return v === null ? fallback : JSON.parse(v); } catch (e) { return fallback; }
  }
  function save(key, value) { try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) { /* private window */ } }

  /* Flag of a country (local SVG: Windows draws emoji flags as two letters). */
  function flag(code, name) {
    if (!code) return el("span", { class: "ex-flag ex-flag-none", "aria-hidden": "true" });
    return el("img", { class: "ex-flag", src: "/img/flags/" + code + ".svg", alt: code, title: name || code,
      width: 21, height: 14, "data-new": "0.60.137-country-flag" });
  }
  const countryName = (data, code) => ((data.countries || []).find((c) => c.code === code) || {}).fr || code;

  /* Columns of the left part. `meeting: true` = kept in the meeting view. Widths in px (CSS grid). */
  const TITLE_MIN = 120, TITLE_MAX = 560;
  function titleWidth(compact) {
    const saved = Number(load("exploration.title_w" + (compact ? ".meeting" : ""), 0));
    return saved ? Math.max(TITLE_MIN, Math.min(TITLE_MAX, saved)) : (compact ? 340 : 210);
  }
  function setTitleWidth(compact, w) { save("exploration.title_w" + (compact ? ".meeting" : ""), Math.round(w)); }
  function columns(edit, compact) {
    const all = [
      edit ? { key: "move", label: "Ordre", w: 66, meeting: true } : null,
      { key: "flag", label: "", w: 28, meeting: true, title: "Pays responsable" },
      { key: "code", label: "ID", w: 58, meeting: true },
      { key: "title", label: "Task", w: titleWidth(compact), meeting: true, resize: true },
      { key: "owner", label: "Owner", w: 104 },
      { key: "skill", label: "Skill", w: 92 },
      { key: "duration", label: "Duration", w: 66 },
      { key: "start", label: "Start", w: 72 },
      { key: "finish", label: "Finish", w: 72 },
      { key: "status", label: "Status", w: 106 },
      { key: "progress", label: "%", w: 50 },
    ].filter(Boolean);
    return compact ? all.filter((c) => c.meeting) : all;
  }

  /* Per Space: folded phases, filters (kept while the page is open), meeting view and the synthesis panel. */
  const filtersBySpace = {};
  function state(key) {
    const foldKey = "exploration.fold." + key;
    const folded = new Set(load(foldKey, []));
    const filters = filtersBySpace[key] = filtersBySpace[key] || { country: "", owner: "", skill: "", view: "all" };
    return {
      folded,
      filters,
      isFolded: (phase) => folded.has(phase || ""),
      toggle(phase) { const p = phase || ""; if (folded.has(p)) folded.delete(p); else folded.add(p); save(foldKey, [...folded]); },
      foldAll(phases) { folded.clear(); phases.forEach((p) => folded.add(p || "")); save(foldKey, [...folded]); },
      unfoldAll() { folded.clear(); save(foldKey, []); },
      get compact() { return !!load("exploration.compact", false); },
      set compact(v) { save("exploration.compact", !!v); },
      get synthOpen() { return load("exploration.synth", false); },
      set synthOpen(v) { save("exploration.synth", !!v); },
      active() { return !!(filters.country || filters.owner || filters.skill || filters.view !== "all"); },
      clear() { Object.assign(filters, { country: "", owner: "", skill: "", view: "all" }); },
    };
  }

  const VIEWS = [["all", "Toutes les tasks"], ["critical", "Chemin critique"],
    ["blocking", "Bloquantes (critique, bloquée ou en retard)"], ["blocked", "Bloquées"], ["late", "En retard"]];

  function matches(t, f) {
    if (f.country && (f.country === "-" ? t.country : t.country !== f.country)) return false;
    if (f.owner && (f.owner === "-" ? t.owner_id : String(t.owner_id) !== f.owner)) return false;
    if (f.skill && (f.skill === "-" ? t.skill : t.skill !== f.skill)) return false;
    if (f.view === "critical") return !!t.critical;
    if (f.view === "blocked") return t.status === "blocked";
    if (f.view === "late") return !!t.late;
    if (f.view === "blocking") return t.status !== "done" && (t.critical || t.status === "blocked" || t.late);
    return true;
  }

  /* The filter bar: Country, Person, Skill, Show; `onChange` redraws the grid. */
  function filterBar(data, st, onChange, disabled) {
    const f = st.filters;
    const tasks = data.tasks;
    const sel = (label, name, options) => {
      const s = el("select", { "aria-label": label, disabled: !!disabled, class: f[name] ? "ex-filter-on" : null },
        options.map(([v, text]) => el("option", { value: v, selected: f[name] === v }, text)));
      s.addEventListener("change", () => { f[name] = s.value; onChange(); });
      return el("label", { class: "ex-inline" }, label, s);
    };
    const used = [...new Set(tasks.map((t) => t.country).filter(Boolean))];
    const people = data.members.filter((m) => tasks.some((t) => t.owner_id === m.id));
    const skills = [...new Set(tasks.map((t) => t.skill).filter(Boolean))].sort((a, b) => a.localeCompare(b));
    const shown = tasks.filter((t) => matches(t, f)).length;
    return el("div", { class: "ex-filters", role: "group", "aria-label": "Filtres du Gantt", "data-new": "0.60.137-filters" },
      sel("Pays", "country", [["", "Tous"]].concat(used.map((c) => [c, countryName(data, c)]), [["-", "Sans pays"]])),
      sel("Personne", "owner", [["", "Toutes"]].concat(people.map((m) => [String(m.id), m.display_name]), [["-", "Non attribuée"]])),
      sel("Skill", "skill", [["", "Toutes"]].concat(skills.map((s) => [s, s]), [["-", "Sans skill"]])),
      sel("Afficher", "view", VIEWS),
      st.active() ? el("span", { class: "ex-chip" }, shown + " / " + tasks.length + " task(s)") : null,
      st.active() ? el("button", { type: "button", class: "link-btn", disabled: !!disabled,
        onclick: () => { st.clear(); onChange(); } }, "Effacer les filtres") : null);
  }

  Object.assign(EX, { flag, countryName, columns, titleWidth, setTitleWidth, TITLE_MIN, TITLE_MAX, state, matches, filterBar, VIEWS });
})();

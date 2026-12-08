/* Exploration (0.60.137, D-O-150): what the plan screen remembers and filters -- country flags, folded phases (WP),
   meeting (compact) view, filters by country, person, skill, critical path / blocking tasks. Per browser: a fold or
   a compact view is a way of looking, nothing is written on the server.
   0.60.138 (D-O-151): several countries and several skills per task (« CA, CH », « PCB, FW »), skills shown with the
   icons of the competency grid of Diamond, people of the plan's assignee list, « Quasi critique » view. */
(function () {
  "use strict";

  const { el } = DA;
  const EX = DA.exploration = DA.exploration || {};
  const NS = "http://www.w3.org/2000/svg";

  function load(key, fallback) {
    try { const v = localStorage.getItem(key); return v === null ? fallback : JSON.parse(v); } catch (e) { return fallback; }
  }
  function save(key, value) { try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) { /* private window */ } }
  const list = (value) => String(value || "").split(/\s*,\s*/).filter(Boolean);

  /* 0.60.144 (D-O-157): the stand-alone Gantt file (standalone.js) carries its pictures in itself */
  const asset = (path) => (DA.assetUrl ? DA.assetUrl(path) : path);
  /* Flag of a country (local SVG: Windows draws emoji flags as two letters). */
  function flag(code, name) {
    if (!code) return el("span", { class: "ex-flag ex-flag-none", "aria-hidden": "true" });
    return el("img", { class: "ex-flag", src: asset("/img/flags/" + code + ".svg"), alt: code, title: name || code, width: 21, height: 14 });
  }
  const countryName = (data, code) => ((data.countries || []).find((c) => c.code === code) || {}).fr || code;
  function flags(data, value) {
    const codes = list(value);
    return el("span", { class: "ex-flags" + (codes.length > 1 ? " ex-flags-many" : "") },
      codes.length ? codes.map((c) => flag(c, countryName(data, c))) : flag(""));
  }

  /* Skills: a competency of the Diamond catalogue shows its icon (sprite of the grid), another word shows as typed. */
  const sprite = () => asset(document.documentElement.hasAttribute("data-term") ? "/img/competencies-term.svg" : "/img/competencies.svg");
  function skillIcon(icon) {
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("class", "ex-skill-icon");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("aria-hidden", "true");
    const use = document.createElementNS(NS, "use");
    use.setAttribute("href", sprite() + "#k-" + (icon || "person"));
    svg.append(use);
    return svg;
  }
  const skillOf = (data, code) => (data.skills || []).find((s) => s.code === code);
  function skills(data, value, short) {
    const codes = list(value);
    if (!codes.length) return el("span", { class: "muted" }, "—");
    return el("span", { class: "ex-skills" }, codes.map((code) => {
      const s = skillOf(data, code);
      return el("span", { class: "ex-skill" + (s ? "" : " ex-skill-text"), title: s ? code + " — " + s.name : code },
        s ? skillIcon(s.icon) : null, short && s && codes.length > 1 ? null : code);
    }));
  }

  /* Person of a task: an assignee of the plan's list (« a12 ») or a member's account (« u3 »). */
  const personKey = (t) => (t.assignee_id ? "a" + t.assignee_id : t.owner_id ? "u" + t.owner_id : "");

  /* Columns of the left part. `meeting: true` = kept in the meeting view. Widths in px (CSS grid). */
  const TITLE_MIN = 120, TITLE_MAX = 560;
  function titleWidth(compact) {
    const saved = Number(load("exploration.title_w" + (compact ? ".meeting" : ""), 0));
    return saved ? Math.max(TITLE_MIN, Math.min(TITLE_MAX, saved)) : (compact ? 340 : 210);
  }
  function setTitleWidth(compact, w) { save("exploration.title_w" + (compact ? ".meeting" : ""), Math.round(w)); }
  function columns(edit, compact, money) {
    const all = [
      edit ? { key: "move", label: "Ordre", w: 66, meeting: true } : null,
      { key: "flag", label: "", w: edit ? 56 : 40, meeting: true, title: "Pays responsable" },
      { key: "code", label: "ID", w: 58, meeting: true },
      { key: "title", label: "Task", w: titleWidth(compact), meeting: true, resize: true },
      { key: "owner", label: "Owner", w: edit ? 150 : 110 },
      { key: "skill", label: "Skill", w: edit ? 110 : 92 },
      { key: "duration", label: "Duration", w: 66 },
      money ? { key: "effort", label: "Effort", w: 62, title: "Heures de la task (saisies, ou durée × heures par semaine)" } : null,
      money ? { key: "cost", label: "Coût RH", w: 86, title: "Effort × taux horaire de son pays (Synthèse)" } : null,
      money ? { key: "nonhr", label: "Non-RH", w: 82, title: "Matériel, services… de la task (détail de la task)" } : null,  // 0.60.140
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
      get money() { return load("exploration.money", true); },  // 0.60.139: Effort and Coût columns
      set money(v) { save("exploration.money", !!v); },
      set synthOpen(v) { save("exploration.synth", !!v); },
      active() { return !!(filters.country || filters.owner || filters.skill || filters.view !== "all"); },
      clear() { Object.assign(filters, { country: "", owner: "", skill: "", view: "all" }); },
    };
  }

  const NEAR_DAYS = 5;
  const VIEWS = [["all", "Toutes les tasks"], ["critical", "Chemin critique"], ["near", "Quasi critique (marge ≤ 5 j)"],
    ["blocking", "Bloquantes (critique, bloquée ou en retard)"], ["blocked", "Bloquées"], ["late", "En retard"],
    ["buy", "Achats (délai fournisseur)"]];  // 0.60.142 (D-O-155)

  function matches(t, f) {
    if (f.country && (f.country === "-" ? t.country : !list(t.country).includes(f.country))) return false;
    if (f.owner && (f.owner === "-" ? personKey(t) : personKey(t) !== f.owner)) return false;
    if (f.skill && (f.skill === "-" ? t.skill : !list(t.skill).includes(f.skill))) return false;
    if (f.view === "critical") return !!t.critical;
    if (f.view === "near") return t.status !== "done" && t.slack_days <= NEAR_DAYS;
    if (f.view === "blocked") return t.status === "blocked";
    if (f.view === "buy") return t.kind === "buy";
    if (f.view === "late") return !!t.late;
    if (f.view === "blocking") return t.status !== "done" && (t.critical || t.status === "blocked" || t.late);
    return true;
  }

  /* People a filter or a select offers: the assignee list, then the members' accounts. */
  function people(data) {
    return (data.assignees || []).map((a) => ["a" + a.id, a.name]).concat(
      data.members.map((m) => ["u" + m.id, m.display_name]));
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
    const used = [...new Set(tasks.flatMap((t) => list(t.country)))];
    const keys = new Set(tasks.map(personKey));
    const usedSkills = [...new Set(tasks.flatMap((t) => list(t.skill)))].sort((a, b) => a.localeCompare(b));
    const shown = tasks.filter((t) => matches(t, f)).length;
    return el("div", { class: "ex-filters", role: "group", "aria-label": "Filtres du Gantt", "data-new": "0.60.137-filters" },
      sel("Pays", "country", [["", "Tous"]].concat(used.map((c) => [c, countryName(data, c)]), [["-", "Sans pays"]])),
      sel("Personne", "owner", [["", "Toutes"]].concat(people(data).filter(([k]) => keys.has(k)), [["-", "Non attribuée"]])),
      sel("Skill", "skill", [["", "Toutes"]].concat(usedSkills.map((s) => [s, s + (skillOf(data, s) ? " — " + skillOf(data, s).name : "")]),
        [["-", "Sans skill"]])),
      sel("Afficher", "view", VIEWS),
      st.active() ? el("span", { class: "ex-chip" }, shown + " / " + tasks.length + " task(s)") : null,
      EX.grid ? EX.grid.total(tasks.filter((t) => matches(t, f)), data, "ex-chip ex-chip-total", f.country) : null,  // 0.60.139
      st.active() ? el("button", { type: "button", class: "link-btn", disabled: !!disabled,
        onclick: () => { st.clear(); onChange(); } }, "Effacer les filtres") : null);
  }

  Object.assign(EX, { flag, flags, countryName, skills, skillIcon, skillOf, personKey, people, list, columns, titleWidth,
    setTitleWidth, TITLE_MIN, TITLE_MAX, state, matches, filterBar, VIEWS, load, save });
})();

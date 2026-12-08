/* Exploration (0.60.145, D-O-158): sheets of an Excel workbook of the plan -> the plan as the server sends it to the
   screen (plan.api_plan): rows read by header name (transfer.read_file), checked row by row (transfer.validate_rows),
   dates, late tasks, critical path, non-HR costs, Synthèse. A refused row is reported and left out; a loop of
   predecessors refuses the file. Pure computation (no DOM): tests/test_exploration_html.py runs it in Node. */
(function () {
  "use strict";

  const EX = DA.exploration = DA.exploration || {};
  const P = () => EX.standalonePlan;

  function headerMap(row, L, norm) {
    return row.map((h) => L.headers[norm(h)] || null);
  }

  /* The « Lisez-moi » sheet: Plan Start and the settings of the Synthèse (rates, hours, contingencies, currency). */
  function readme(table, settings, P_) {
    const out = { start: null, settings: JSON.parse(JSON.stringify(settings)) };
    const s = out.settings;
    const num = (text) => { const m = /-?\d+(?:[.,]\d+)?/.exec(String(text || "").replace(/\s/g, "")); return m ? Number(m[0].replace(",", ".")) : null; };
    const cur = (text) => { const m = /\b([A-Z]{3})\b/.exec(String(text || "")); return m ? m[1] : null; };
    let rates = null, split = null;
    // 0.60.147: the title of the export (« Plan d'exploration — <name> (<KEY>) », transfer._readme) names the project
    const head = /^plan d['’]exploration\s*[—–-]\s*(.+?)\s*(?:\(([^()]{1,20})\))?\s*$/i.exec(String(((table || [])[0] || [])[0] || "").trim());
    if (head) out.project = { name: head[1].slice(0, 200), key: (head[2] || "").trim().slice(0, 20) };
    (table || []).forEach((row) => {
      if (row.length < 2) return;
      const key = P_.norm(row[0]);
      const value = row[1];
      if (key === "debut du plan" || key === "plan start") out.start = P_.parseDate(value);
      else if (key === "default hourly rate") {
        if (num(value) !== null) s.hourly_rate = num(value);
        if (cur(value)) s.currency = cur(value);
        rates = rates || {};
      } else if (/^hourly rate [a-z]{2}$/.test(key)) {
        rates = rates || {};
        if (num(value) !== null) rates[key.slice(-2).toUpperCase()] = num(value);
      } else if (key === "hours per week" && num(value)) s.hours_per_week = num(value);
      else if (key === "schedule contingency (%)" && num(value) !== null) s.contingency_pct = num(value);
      else if (key === "cost contingency (%)" && num(value) !== null) s.cost_contingency_pct = num(value);
      else if (key === "currency" && cur(value)) s.currency = cur(value);
      // 0.60.150 (D-O-159): the ITB subsidy, its rate, the share of each partner
      else if (key === "itb (usd)" && num(value) !== null) { s.itb_usd = num(value); split = split || {}; }
      else if (key === "usd rate (1 usd =)" && num(value) !== null) s.usd_rate = num(value);
      else if (/^itb split [a-z]{2} \(%\)$/.test(key)) {
        split = split || {};
        if (num(value)) split[key.slice(10, 12).toUpperCase()] = num(value);
      }
    });
    if (rates) s.country_rates = rates;  // a file that gives the rates gives all of them
    if (split) s.itb_split = split;
    // 0.60.149: the plan's assignees listed under « Possible Owners » (a person with no task yet stays in the plan)
    out.assignees = (table || []).filter((row) => /^assignee du plan/i.test(String(row[1] || "")))
      .map((row) => ({ name: String(row[0] || "").split(/\s+/).filter(Boolean).join(" ").slice(0, 80),
        country: (/·\s*([A-Z]{2})\s*$/.exec(String(row[1])) || [])[1] || "" })).filter((a) => a.name);
    return out;
  }

  function costLines(table, codesInPlan, R, K, P_) {
    const lines = {}, problems = [];
    if (!table || !table.length) return { lines, problems };
    const head = table[0].map((h) => P_.cnorm(h));
    const col = {};
    [["code", ["task id", "id", "task", "tache"]], ["category", ["tag", "categorie", "category", "type"]],
      ["label", ["description", "libelle", "label"]], ["amount", ["amount", "montant", "cout", "cost"]],
      ["country", ["country", "pays", "pays du cout"]]].forEach(([k, names]) => {
      const i = head.findIndex((h) => names.includes(h));
      col[k] = i < 0 ? null : i;
    });
    if (col.code === null || col.amount === null) {
      return { lines, problems: ["Feuille « Costs » : colonnes « Task ID » et « Amount » introuvables."] };
    }
    table.slice(1).forEach((row, i) => {
      const n = i + 2;
      const cell = (k) => String(col[k] !== null && col[k] < row.length && row[col[k]] != null ? row[col[k]] : "").trim();
      if (!row.some((c) => String(c ?? "").trim())) return;
      const code = cell("code").toUpperCase();
      if (!codesInPlan.has(code)) { problems.push("Feuille « Costs », ligne " + n + " : task « " + code + " » absente de la feuille Plan."); return; }
      const label = cell("label").split(/\s+/).filter(Boolean).join(" ");
      const raw = cell("amount").replace(/ /g, "").replace(/,/g, ".").replace(/\$/g, "");
      if (!label && !raw) return;
      const category = K.L.category[P_.cnorm(cell("category") || "OTH")];
      let amount = NaN;
      try { amount = P_.round(P_.float(raw), 2); } catch (e) { /* below */ }
      const country = K.countryKey(cell("country"));
      const bad = !category ? "tag inconnu « " + cell("category") + " »" : !(amount >= 0 && amount <= 1e9) ? "montant invalide « " + cell("amount") + " »"
        : label.length > 120 ? "description de 120 caractères au maximum" : country === null ? "pays inconnu « " + cell("country") + " »" : "";
      if (bad) { problems.push("Feuille « Costs », ligne " + n + " : " + bad + "."); return; }
      (lines[code] = lines[code] || []).push({ category, label, amount, country });
    });
    return { lines, problems };
  }

  function schedule(tasks, start) {
    const p = P();
    const by = new Map(tasks.map((t) => [t.code, t]));
    tasks.forEach((t) => {
      const unknown = t.predecessors.filter((c) => !by.has(c));
      if (unknown.length) throw new Error(t.code + " : prédécesseur(s) inconnu(s) " + unknown.join(", ") + ".");
    });
    const result = new Map(), state = new Map();
    function visit(code, trail) {
      if (state.get(code) === "done") return result.get(code);
      if (state.get(code) === "open") throw new Error("Boucle de prédécesseurs : " + trail.slice(trail.indexOf(code)).concat(code).join(" → ") + ".");
      state.set(code, "open");
      const t = by.get(code);
      let s = p.ms(t.start_date || start);
      t.predecessors.forEach((pred) => { s = Math.max(s, visit(pred, trail.concat(code))[1]); });
      const e = s + p.round(Number(t.duration_weeks) * 7) * p.DAY;
      result.set(code, [s, e]);
      state.set(code, "done");
      return result.get(code);
    }
    tasks.forEach((t) => visit(t.code, []));
    return result;
  }

  function markCritical(tasks) {
    const p = P();
    if (!tasks.length) return;
    const by = new Map(tasks.map((t) => [t.code, t]));
    const succ = new Map(tasks.map((t) => [t.code, []]));
    tasks.forEach((t) => t.predecessors.forEach((c) => { if (succ.has(c)) succ.get(c).push(t.code); }));
    const finish = Math.max(...tasks.map((t) => p.ms(t.end)));
    const ls = new Map();
    const late = (code) => {
      if (!ls.has(code)) {
        const t = by.get(code);
        const length = p.ms(t.end) - p.ms(t.start);
        const s = succ.get(code).map(late);
        ls.set(code, (s.length ? Math.min(...s) : finish) - length);
      }
      return ls.get(code);
    };
    tasks.slice().sort((a, b) => (a.end < b.end ? 1 : a.end > b.end ? -1 : 0)).forEach((t) => late(t.code));
    tasks.forEach((t) => {
      t.slack_days = Math.max(0, Math.round((ls.get(t.code) - p.ms(t.start)) / p.DAY));
      t.critical = t.slack_days === 0;
    });
  }

  function summary(tasks, start, s, R, K) {
    const p = P();
    const groups = new Map();
    const group = (code) => {
      if (!groups.has(code)) groups.set(code, { code, tasks: 0, hours: 0, cost: 0, non_hr: 0, moved: 0, tags: {} });
      return groups.get(code);
    };
    tasks.forEach((t) => {
      const effort = t.effort_hours !== null && t.effort_hours !== undefined && t.effort_hours !== "" ? Number(t.effort_hours)
        : t.kind === "buy" ? ((t.burst_weeks || 0) + (t.receipt_weeks || 0)) * s.hours_per_week : Number(t.duration_weeks || 0) * s.hours_per_week;
      t.effort = p.round(effort, 1);
      t.effort_auto = t.effort_hours === null || t.effort_hours === undefined || t.effort_hours === "";
      const codes = K.codes(t.country).length ? K.codes(t.country) : [""];
      let cost = 0;
      codes.forEach((c) => {
        const share = t.effort / codes.length;
        const g = group(c);
        g.tasks += 1; g.hours += share; g.cost += share * K.rateOf(c, s); cost += share * K.rateOf(c, s);
      });
      (t.costs || []).forEach((x) => {
        const targets = x.country ? [x.country] : codes;
        targets.forEach((c) => {
          const g = group(c);
          const part = x.amount / targets.length;
          g.non_hr += part;
          g.tags[x.category] = (g.tags[x.category] || 0) + part;
          if (x.country && !codes.includes(x.country)) g.moved += part;
        });
      });
      t.cost = p.round(cost, 2);
      t.rate = t.effort ? p.round(cost / t.effort, 2) : K.rateOf(codes[0], s);
    });
    const sum = (list) => list.reduce((a, b) => a + b, 0);
    const hours = sum(tasks.map((t) => t.effort));
    const first = Math.min(...tasks.map((t) => p.ms(t.start)), p.ms(start));
    const finish = Math.max(...tasks.map((t) => p.ms(t.end)), p.ms(start));
    const span = Math.round((finish - first) / p.DAY);
    const buffer = p.round(span * s.contingency_pct / 100);
    const cost = sum(tasks.map((t) => t.cost));
    const nonHr = p.round(sum(tasks.map((t) => t.non_hr || 0)), 2);
    const program = cost + nonHr;
    const label = (code) => (R.countries[code] ? R.countries[code][0] : "");
    const byCountry = Array.from(groups.values()).sort((a, b) => ((a.code === "") - (b.code === "")) || (b.cost + b.non_hr) - (a.cost + a.non_hr));
    byCountry.forEach((g) => {
      g.label = label(g.code) || "Sans pays";
      g.hours = p.round(g.hours, 1); g.cost = p.round(g.cost, 2); g.non_hr = p.round(g.non_hr, 2); g.moved = p.round(g.moved, 2);
      g.total = p.round(g.cost + g.non_hr, 2);
      g.tags = Object.keys(R.categories).filter((c) => g.tags[c]).map((c) => ({ code: c, label: R.categories[c][0], amount: p.round(g.tags[c], 2) }));
      g.rate = K.rateOf(g.code, s);
    });
    const byTag = {};
    tasks.forEach((t) => (t.costs || []).forEach((x) => {
      const g = byTag[x.category] = byTag[x.category] || { amount: 0, lines: 0, tasks: new Set() };
      g.amount += x.amount; g.lines += 1; g.tasks.add(t.code);
    }));
    const pct = s.cost_contingency_pct / 100;
    const costTotal = p.round(program * (1 + pct), 2);
    return { itb: itb(byCountry, s, costTotal, R),  // 0.60.150 (D-O-159)
 hours: p.round(hours, 1), person_weeks: p.round(hours / s.hours_per_week, 1), cost: p.round(cost, 2), non_hr: nonHr,
      non_hr_by_tag: Object.keys(R.categories).filter((c) => byTag[c]).map((c) => ({ code: c, label: R.categories[c][0],
        amount: p.round(byTag[c].amount, 2), lines: byTag[c].lines, tasks: byTag[c].tasks.size })),
      program: p.round(program, 2), cost_contingency: p.round(program * pct, 2), cost_total: costTotal,
      start: p.iso(first), finish: p.iso(finish), weeks: p.round(span / 7, 1), buffer_days: buffer, buffer_weeks: p.round(buffer / 7, 1),
      finish_with_contingency: p.iso(finish + buffer * p.DAY), weeks_with_contingency: p.round((span + buffer) / 7, 1),
      critical_count: tasks.filter((t) => t.critical).length, by_country: byCountry,
      priced: !!(s.hourly_rate || Object.values(s.country_rates || {}).some(Boolean) || nonHr) };
  }

  /* 0.60.150 (D-O-159): itb.bilan of the server -- the ITB in US$ and converted, the balance of each partner */
  function itb(byCountry, s, costTotal, R) {
    const p = P();
    const usd = s.itb_usd || 0, rate = s.usd_rate || 0, split = s.itb_split || {}, pctCost = s.cost_contingency_pct / 100;
    const rows = new Map(byCountry.filter((g) => g.hours || g.non_hr).map((g) => [g.code, g]));
    const codes = Array.from(rows.keys()).concat(Object.keys(split).sort().filter((c) => !rows.has(c)));
    const partners = codes.map((code) => {
      const g = rows.get(code) || { code, label: R.countries[code] ? R.countries[code][0] : "", cost: 0, non_hr: 0, total: 0 };
      const share = split[code] || 0;
      const cad = p.round(usd * share / 100 * rate, 2), withReserve = p.round(g.total * (1 + pctCost), 2);
      return { code, label: g.label, pct: share, usd: p.round(usd * share / 100, 2), cad, cost: g.cost, non_hr: g.non_hr, total: g.total,
        reserve: p.round(g.total * pctCost, 2), with_reserve: withReserve, balance: p.round(cad - withReserve, 2) };
    });
    const allocated = p.round(Object.values(split).reduce((a, b) => a + b, 0), 2);
    const free = usd ? p.round(100 - allocated, 2) : 0;
    const totalCad = p.round(usd * rate, 2);
    return { set: !!(usd || Object.keys(split).length), usd: p.round(usd, 2), rate, cad: totalCad, allocated_pct: allocated,
      unallocated_pct: free, unallocated_usd: p.round(usd * free / 100, 2), unallocated_cad: p.round(usd * free / 100 * rate, 2),
      partners, cost: p.round(costTotal, 2), balance: p.round(totalCad - costTotal, 2) };
  }

  /** {sheet: rows} + the plan of the file (base) + rules -> {data, report, problems}; throws Error when nothing can be drawn */
  function build(sheets, base, R, today) {
    const p = P();
    const K = p.make(R, base);
    const names = Object.keys(sheets);
    const find = (list) => names.find((n) => list.includes(p.norm(n)));
    const table = sheets[find(["plan"]) || names[0]] || [];
    const info = readme(sheets[find(["lisez-moi", "readme", "parametres"])], base.settings, p);
    const costsName = names.find((n) => R.cost_sheets.includes(p.norm(n)));
    const headerAt = table.slice(0, 10).findIndex((row) => { const m = headerMap(row, K.L, p.norm); return m.includes("code") && m.includes("title"); });
    if (headerAt < 0) throw new Error("En-têtes « ID » et « Task » introuvables dans les 10 premières lignes. Correctif : partez d'un export Excel de DynamiteAgile.");
    const mapping = headerMap(table[headerAt], K.L, p.norm);
    const rows = [];
    table.slice(headerAt + 1).forEach((row, i) => {
      const values = {};
      row.slice(0, mapping.length).forEach((cell, c) => { const k = mapping[c]; if (k && !(k in values)) values[k] = String(cell ?? "").trim(); });
      if (Object.values(values).some(Boolean)) rows.push([i + headerAt + 2, values]);
    });
    if (rows.length > 500) throw new Error("500 tasks au maximum (" + rows.length + " lues).");
    const report = [], tasks = [], seen = new Set(), owners = new Map();
    (info.assignees || []).forEach((a) => {
      if (!owners.has(p.norm(a.name))) owners.set(p.norm(a.name), { id: owners.size + 1, name: a.name, country: a.country, user_id: null });
    });
    rows.forEach(([line, values]) => {
      const body = Object.assign({}, values);
      delete body.owner;
      if (!body.code) { body.code = "T" + (tasks.length + 1); while (seen.has(body.code)) body.code += "b"; }
      if (!body.duration_weeks) body.duration_weeks = "1";
      if ("progress" in body) body.progress = p.progressOf(body.progress);
      let t;
      try { t = p.cleanRow(body, R, K); } catch (err) {
        if (!(err instanceof p.RowError)) throw err;
        report.push({ line, code: values.code || "", detail: err.message }); return;
      }
      if (!t.title) { report.push({ line, code: t.code, detail: "Nom de task (colonne « Task ») manquant." }); return; }
      if (seen.has(t.code)) { report.push({ line, code: t.code, detail: "ID " + t.code + " en double dans le fichier." }); return; }
      seen.add(t.code);
      const owner = String(values.owner || "").split(/\s+/).filter(Boolean).join(" ").slice(0, 80);
      if (owner && !owners.has(p.norm(owner))) owners.set(p.norm(owner), { id: owners.size + 1, name: owner, country: "", user_id: null });
      tasks.push(Object.assign({ phase: "", description: "", start_date: null, predecessors: "", status: "todo", progress: 0, note: "",
        country: "", skill: "", effort_hours: null, kind: "", burst_weeks: null, lead_weeks: null, receipt_weeks: null }, t,
      { owner: owner ? owners.get(p.norm(owner)) : null }));
    });
    const cost = costsName ? costLines(sheets[costsName], seen, R, K, p) : { lines: {}, problems: [] };
    const start = info.start || base.start_date;
    tasks.forEach((t, i) => {
      t.id = i + 1; t.position = i; t.predecessors = p.splitCodes(t.predecessors);
      t.owner_id = null; t.assignee_id = t.owner ? t.owner.id : null;
      t.owner_name = t.assignee_name = t.owner ? t.owner.name : null; t.owner_username = null;
      delete t.owner;
    });
    const dates = schedule(tasks, start);  // a loop or an unknown predecessor: the whole file is refused
    tasks.forEach((t) => {
      const [s, e] = dates.get(t.code);
      t.start = p.iso(s); t.end = p.iso(e);
      t.status_label = R.statuses[t.status] || t.status;
      t.late = t.status !== "done" && t.end < today;
      t.costs = cost.lines[t.code] || [];
      t.non_hr = p.round(t.costs.reduce((a, x) => a + x.amount, 0), 2);
    });
    markCritical(tasks);
    const data = Object.assign({}, base, { start_date: start, tasks, settings: info.settings, members: [],
      assignees: Array.from(owners.values()), today, role: "reader", can_admin: false, me: null });
    data.summary = summary(tasks, start, info.settings, R, K);
    return { data, report, problems: cost.problems, project: info.project || null };
  }

  EX.standaloneBuild = build;
})();

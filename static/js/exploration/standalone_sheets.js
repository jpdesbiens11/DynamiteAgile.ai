/* Exploration (0.60.149): the workbook of the plan shown, laid out exactly as « Exporter : Excel » of the platform
   (transfer.export_xlsx, transfer._readme, nonhr.sheet) -- sheet « Plan » with its formulas and its Gantt by week,
   « Costs », « Lisez-moi » -- so that saving from the stand-alone Gantt file replaces the Excel file by the same
   structure, changes included. The fixed texts (rules of « Lisez-moi », headers, status labels, stylesheet) come from
   the server in `rules.xlsx`: one source. tests/test_exploration_html.py compares the result with the server's export. */
(function () {
  "use strict";

  const EX = DA.exploration = DA.exploration || {};
  const DAY = 86400000;
  const ms = (iso) => Date.parse(iso + "T00:00:00Z");
  const iso = (t) => new Date(t).toISOString().slice(0, 10);

  function g(x) {  // Python "{:g}": 6 significant digits, no trailing zeros
    const n = Number(x);
    if (!Number.isFinite(n)) return String(x);
    if (n !== 0 && (Math.abs(n) >= 1e6 || Math.abs(n) < 1e-4)) {
      const [m, e] = n.toExponential(5).split("e");
      const exp = Number(e);
      return m.replace(/\.?0+$/, "") + "e" + (exp < 0 ? "-" : "+") + String(Math.abs(exp)).padStart(2, "0");
    }
    return String(Number(n.toPrecision(6)));
  }

  const amount = (v) => Number(v).toFixed(2).replace(/\.?0+$/, "") || "0";  // transfer.amount

  function planSheet(data, R, W, X) {
    const tasks = data.tasks;
    const cols = X.columns;
    const keys = ["code", "phase", "title", "description", "owner", "country", "skill", "effort_hours", "predecessors",
      "duration_weeks", "start_date", "Start", "Finish", "status", "progress", "note", "HR Cost", "Non-HR Cost", "kind",
      "burst_weeks", "lead_weeks", "receipt_weeks"];
    const col = {};
    keys.forEach((k, i) => { col[k] = W.colName(i); });
    const first = cols.length;
    const start = ms(data.start_date);
    const week0 = start - ((new Date(start).getUTCDay() + 6) % 7) * DAY;
    const last = Math.max(...tasks.map((t) => ms(t.end)), start + 84 * DAY);
    const weeks = Math.min(X.max_weeks, Math.floor((last - week0) / DAY / 7) + 2);
    const sheet = { name: "Plan", rows: [], widths: {}, freeze: "D2", landscape_fit: true, validations: [], conditional: [] };
    sheet.rows.push(cols.map((h) => ({ v: h, s: W.ST.HEADER })).concat(
      Array.from({ length: weeks }, (_x, w) => ({ d: iso(week0 + w * 7 * DAY), s: W.ST.WEEK }))));
    const rowOf = {};
    tasks.forEach((t, i) => { rowOf[t.code] = i + 2; });
    const blank = (v) => (v === null || v === undefined ? "" : v);
    tasks.forEach((t, i) => {
      const r = i + 2;
      const refs = ["'Lisez-moi'!$B$4", col.start_date + r].concat(t.predecessors.filter((p) => p in rowOf).map((p) => col.Finish + rowOf[p]));
      const buy = t.kind === "buy" ? ["Achat", blank(t.burst_weeks), blank(t.lead_weeks), blank(t.receipt_weeks)] : ["", "", "", ""];
      sheet.rows.push([t.code, t.phase, t.title, { v: t.description, s: W.ST.WRAP }, t.owner_name || "", t.country, t.skill,
        blank(t.effort_hours), t.predecessors.join(", "), t.duration_weeks, t.start_date ? { d: t.start_date, s: W.ST.DATE } : "",
        { f: "MAX(" + refs.join(",") + ")", v: W.serial(t.start), s: W.ST.DATE },
        { f: col.Start + r + "+ROUND(" + col.duration_weeks + r + "*7,0)", v: W.serial(t.end), s: W.ST.DATE },
        t.status_label, t.progress, { v: t.note, s: W.ST.WRAP }, t.cost, t.non_hr].concat(buy));
    });
    const n = tasks.length + 1;
    [7, 18, 38, 48, 20, 9, 16, 10, 14, 10, 12, 11, 11, 11, 12, 30, 12, 12, 9, 10, 13, 11].forEach((w, i) => { sheet.widths[i] = w; });
    for (let w = 0; w < weeks; w += 1) sheet.widths[first + w] = 3.2;
    sheet.autofilter = "A1:" + W.colName(first - 1) + Math.max(n, 2);
    if (tasks.length) {
      const c0 = W.colName(first);
      const lastCol = W.colName(first + weeks - 1);
      const within = c0 + "$1<$" + col.Finish + "2," + c0 + "$1+7>$" + col.Start + "2";
      sheet.conditional.push([c0 + "2:" + lastCol + n, [
        ["AND($" + col.duration_weeks + "2=0," + c0 + "$1<=$" + col.Start + "2,$" + col.Start + "2<" + c0 + "$1+7)", W.DXF.MILESTONE],
        ["AND(" + within + ",$" + col.status + '2="Done")', W.DXF.DONE],
        ["AND(" + within + ",$" + col.Finish + "2<TODAY(),$" + col.status + '2<>"Done")', W.DXF.LATE],
        ["AND(" + within + ",$" + col.kind + '2="Achat",' + c0 + "$1>=$" + col.Start + "2+ROUND($" + col.burst_weeks + "2*7,0),"
          + c0 + "$1+7<=$" + col.Finish + "2-ROUND($" + col.receipt_weeks + "2*7,0))", W.DXF.LEAD],
        ["AND(" + within + ")", W.DXF.BAR]]]);
    }
    const rows = Math.max(n + 50, 100);
    sheet.validations.push([col.status + "2:" + col.status + rows, X.status_labels]);
    const names = (data.members || []).map((m) => m.display_name);
    if (names.length && names.join(",").length < 250) sheet.validations.push([col.owner + "2:" + col.owner + rows, names]);
    return sheet;
  }

  function costsSheet(data, R, W, X) {
    const sheet = { name: "Costs", rows: [X.cost_headers.map((h) => ({ v: h, s: W.ST.HEADER }))],
      widths: { 0: 10, 1: 22, 2: 50, 3: 14, 4: 10 }, freeze: "A2" };
    data.tasks.forEach((t) => (t.costs || []).forEach((x) => {
      sheet.rows.push([t.code, R.categories[x.category] ? R.categories[x.category][0] : x.category, x.label, x.amount, x.country || ""]);
    }));
    sheet.validations = [["B2:B" + Math.max(sheet.rows.length + 100, 200), Object.values(R.categories).map((c) => c[0])]];
    return sheet;
  }

  function readmeSheet(data, project, today, R, W, X) {
    const s = data.settings;
    const H = (text) => ({ v: text, s: W.ST.HEADER });
    const sheet = { name: "Lisez-moi", rows: [], widths: { 0: 26, 1: 90 } };
    const add = (...cells) => sheet.rows.push(cells);
    add({ v: "Plan d'exploration — " + project.name + " (" + project.key + ")", s: W.ST.TITLE });
    add("Exporté le", { d: today, s: W.ST.DATE });
    add();
    add(H("Plan Start"), { d: data.start_date, s: W.ST.DATE });
    add(H("Default Hourly Rate"), g(s.hourly_rate) + " " + s.currency + "/h");
    Object.keys(s.country_rates || {}).sort().forEach((code) => {
      add(H("Hourly Rate " + code), g(s.country_rates[code]) + " " + s.currency + "/h (" + (R.countries[code] ? R.countries[code][0] : "") + ")");
    });
    add(H("Hours per Week"), g(s.hours_per_week));
    add(H("Schedule Contingency (%)"), g(s.contingency_pct));
    add(H("Cost Contingency (%)"), g(s.cost_contingency_pct));
    add(H("Currency"), s.currency);
    add(H("ITB (USD)"), amount(s.itb_usd || 0) + " USD");  // 0.60.150 (D-O-159)
    add(H("USD Rate (1 USD =)"), g(s.usd_rate || 0) + " " + s.currency);
    Object.keys(s.itb_split || {}).sort().forEach((code) => add(H("ITB Split " + code + " (%)"), g(s.itb_split[code])));
    add();
    add(H("Colonne / règle"), H("Explication"));
    X.readme_rules.forEach(([name, text]) => add(name, { v: text, s: W.ST.WRAP }));
    add();
    add(H("Possible Owners"), H("Nom (identifiant)"));
    (data.members || []).forEach((m) => add(m.display_name, m.username || ""));
    (data.assignees || []).forEach((a) => add(a.name, "assignee du plan" + (a.country ? " · " + a.country : "")));
    return sheet;
  }

  /** the plan shown (data of the screen) + {name, key} -> the bytes of the workbook, as « Exporter : Excel » */
  function workbook(data, project, R, today) {
    const W = EX.xlsxWriter;
    const X = R.xlsx;
    return W.write([planSheet(data, R, W, X), costsSheet(data, R, W, X), readmeSheet(data, project, today, R, W, X)], X.styles);
  }

  EX.planWorkbook = workbook;
  EX.formatG = g;
})();

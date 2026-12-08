/* Exploration (0.60.145, D-O-158): in the stand-alone Gantt file, an Excel workbook of the plan (the format of
   « Exporter : Excel ») becomes the plan the screen draws -- the same computation as the server, in the browser:
   reading of the « Plan », « Costs » and « Lisez-moi » sheets (transfer.read_file), checks of each row
   (transfer.validate_rows, plan.clean, fields.clean_extra), dates (plan.schedule), late tasks, critical path
   (critical.mark_critical), non-HR costs (nonhr.read_sheet) and the Synthèse (critical.summary). The word lists
   (headers, statuses, countries, tags, skills) come from the server in the file (`rules`, standalone.py): one source.
   tests/test_exploration_html.py runs this file in Node and compares its plan with the server's, figure by figure. */
(function () {
  "use strict";

  const EX = DA.exploration = DA.exploration || {};
  const DAY = 86400000;
  const CODE_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,19}$/;
  const SPLIT_RE = /\s*[,;+/&]\s*/;
  const SKILL_SPLIT = /\s*[,;+/]\s*/;
  const TAG_RE = /^\s*\[\s*([^\][]{1,60}?)\s*\]\s*/;

  class RowError extends Error {}
  const refuse = (text) => { throw new RowError(text); };

  /* ---------- Python-like helpers ---------- */
  const ascii = (s) => String(s ?? "").normalize("NFKD").replace(/[^\x00-\x7f]/g, "");
  const norm = (s) => ascii(s).replace(/\s+/g, " ").trim().toLowerCase();               // plan.norm
  const cnorm = (s) => ascii(s).replace(/[\s_-]+/g, " ").trim().toLowerCase();           // countries._norm
  function round(x, nd) {  // Python round(): an exact half goes to the even neighbour
    const m = Math.pow(10, nd || 0);
    const y = x * m;
    const f = Math.floor(y);
    return (y - f === 0.5 ? (f % 2 === 0 ? f : f + 1) : Math.round(y)) / m;
  }
  function float(raw) {
    const s = String(raw ?? "").trim();
    if (!s || !/^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$/.test(s)) throw new RangeError("float");
    return Number(s);
  }
  const iso = (ms) => new Date(ms).toISOString().slice(0, 10);
  const ms = (isoDate) => Date.parse(isoDate + "T00:00:00Z");
  function parseDate(value) {
    const v = String(value ?? "").trim().slice(0, 10);
    if (!v) return null;
    let m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(v);
    let y, mo, d;
    if (m) { y = +m[1]; mo = +m[2]; d = +m[3]; } else {
      m = /^(\d{1,2})[/.](\d{1,2})[/.](\d{4})$/.exec(v);
      if (!m) return null;
      y = +m[3]; mo = +m[2]; d = +m[1];
    }
    const t = Date.UTC(y, mo - 1, d);
    const back = new Date(t);
    return back.getUTCFullYear() === y && back.getUTCMonth() === mo - 1 && back.getUTCDate() === d ? iso(t) : null;
  }
  const splitCodes = (v) => String(v ?? "").split(/[\s,;]+/).filter(Boolean).map((c) => c.toUpperCase());
  const uniq = (list) => Array.from(new Set(list));

  /* ---------- countries, skills, costs (rules from the server) ---------- */
  function lookups(R) {
    const country = {};
    Object.entries(R.countries).forEach(([code, [fr, en, more]]) => [code, fr, en].concat(more).forEach((a) => { country[cnorm(a)] = code; }));
    const tags = {};
    Object.entries(R.tags).forEach(([k, v]) => { tags[cnorm(k)] = v; });
    const category = {};
    Object.entries(R.category_lookup).forEach(([k, v]) => { category[cnorm(k)] = v; });
    const headers = {};
    Object.entries(R.aliases).forEach(([key, names]) => names.forEach((a) => { headers[norm(a)] = key; }));
    return { country, tags, category, headers };
  }

  function make(R, base) {
    const L = lookups(R);
    const countryKey = (v) => { const w = cnorm(v); return w ? (L.country[w] || null) : ""; };
    const tagKey = (t) => L.tags[cnorm(t)] || countryKey(t) || null;
    function countriesKey(value) {
      const out = [];
      for (const part of String(value ?? "").trim().split(SPLIT_RE)) {
        if (!part.trim()) continue;
        const code = countryKey(part) || L.tags[cnorm(part)];
        if (!code) return null;
        if (!out.includes(code)) out.push(code);
      }
      return out.join(", ");
    }
    const codes = (v) => String(v ?? "").split(SPLIT_RE).filter(Boolean);
    function splitTitle(title) {
      const m = TAG_RE.exec(String(title ?? ""));
      if (!m) return [[], title];
      const found = m[1].split(SPLIT_RE).filter((p) => p.trim()).map(tagKey);
      const rest = String(title).slice(m[0].length).trim();
      if (!found.length || found.includes(null) || !rest) return [[], title];
      return [uniq(found), rest];
    }
    function skillsKey(value) {
      const catalog = base.skills || [];
      const known = new Set(catalog.map((c) => c.code));
      const by = {};
      Object.entries(R.skill_words).forEach(([w, code]) => { if (known.has(code)) by[w] = code; });
      catalog.forEach((c) => { by[c.code.toLowerCase()] = c.code; by[cnorm(c.name)] = c.code; });
      const out = [];
      for (let part of String(value ?? "").trim().split(SKILL_SPLIT)) {
        part = part.split(/\s+/).filter(Boolean).join(" ");
        if (!part) continue;
        if (part.length > 40) refuse("Skill « " + part.slice(0, 20) + "… » : 40 caractères au maximum.");
        const code = by[part.toLowerCase()] || by[cnorm(part)] || part;
        if (!out.includes(code)) out.push(code);
      }
      if (out.length > 8) refuse("8 skills au maximum par task.");
      return out.join(", ");
    }
    const rateOf = (code, s) => (Object.prototype.hasOwnProperty.call(s.country_rates || {}, code || "") ? s.country_rates[code] : s.hourly_rate);
    return { countryKey, countriesKey, codes, splitTitle, skillsKey, rateOf, L };
  }

  /* ---------- one row (plan.clean + fields.clean_extra) ---------- */
  function cleanBuy(body, out) {
    const given = {};
    R_BUY.forEach((k) => {
      if (k in body) {
        const raw = String(body[k] ?? "").replace(/,/g, ".").trim();
        if (raw) {
          let v;
          try { v = round(float(raw), 2); } catch (e) { refuse("Achat : nombre de semaines invalide."); }
          if (!(v >= 0 && v <= 520)) refuse("Achat : semaines hors limites.");
          given[k] = v;
        } else given[k] = null;
      }
    });
    const typed = "duration_weeks" in out && R_BUY.every((k) => given[k] === undefined || given[k] === null);
    if (!("kind" in body) && !Object.keys(given).length) return out;
    const kind = { achat: "buy", buy: "buy", purchase: "buy", procurement: "buy", normale: "", normal: "", "": "" }[String(body.kind ?? "").trim().toLowerCase()];
    if (kind === undefined) refuse("Type de task inconnu. Correctif : « normale » ou « achat ».");
    out.kind = kind;
    if (kind !== "buy") { Object.assign(out, given); return out; }
    const parts = {};
    R_BUY.forEach((k) => { parts[k] = given[k] !== undefined && given[k] !== null ? given[k] : null; });
    if (parts.burst_weeks === null) parts.burst_weeks = 1.0;
    if (parts.receipt_weeks === null) parts.receipt_weeks = 0.4;
    if (typed) {
      parts.lead_weeks = round(out.duration_weeks - parts.burst_weeks - parts.receipt_weeks, 2);
      if (parts.lead_weeks <= 0) refuse("Achat : la durée doit dépasser commande + réception.");
    }
    if (!parts.lead_weeks) refuse("Achat : le délai fournisseur (semaines) est obligatoire. Correctif : ex. 8.");
    Object.assign(out, parts);
    out.duration_weeks = round(parts.burst_weeks + parts.lead_weeks + parts.receipt_weeks, 2);
    return out;
  }
  const R_BUY = ["burst_weeks", "lead_weeks", "receipt_weeks"];

  function cleanRow(body, R, K) {
    const out = {};
    const code = String(body.code ?? "").trim().toUpperCase();
    if (!CODE_RE.test(code)) refuse("ID invalide « " + code + " ». Correctif : lettres, chiffres, point ou tiret, 20 car. au maximum.");
    out.code = code;
    for (const [name, limit] of [["phase", 80], ["title", 200], ["description", 4000], ["note", 500]]) {
      if (name in body) {
        const v = String(body[name] ?? "").trim();
        if (v.length > limit) refuse(name + " : " + limit + " caractères au maximum.");
        out[name] = v;
      }
    }
    if ("title" in out && !out.title) refuse("Le nom de la task est obligatoire.");
    let weeks;
    try { weeks = round(float(String(body.duration_weeks).replace(/,/g, ".")), 2); } catch (e) { refuse("Durée invalide. Correctif : un nombre de semaines (0 = milestone)."); }
    if (!(weeks >= 0 && weeks <= 520)) refuse("Durée hors limites (0 à 520 semaines).");
    out.duration_weeks = weeks;
    if ("start_date" in body) {
      const start = parseDate(body.start_date);
      if (body.start_date && !start) refuse("Début imposé invalide. Correctif : AAAA-MM-JJ ou vide.");
      out.start_date = start;
    }
    if ("predecessors" in body) out.predecessors = uniq(splitCodes(body.predecessors).map((c) => c.trim().toUpperCase()).filter(Boolean)).join(", ");
    if ("status" in body) {
      const key = R.status_aliases[norm(body.status)] || (R.statuses[body.status] ? body.status : null);
      if (!key) refuse("Status invalide. Correctif : " + Object.values(R.statuses).join(", ") + ".");
      out.status = key;
    }
    if ("progress" in body) {
      let p;
      try { p = round(float(String(body.progress || 0).replace(/%/g, "").replace(/,/g, "."))); } catch (e) { refuse("Avancement invalide (0 à 100)."); }
      out.progress = Math.max(0, Math.min(100, p));
    }
    if (out.status === "done" && !("progress" in out)) out.progress = 100;
    cleanBuy(body, out);
    if ("skill" in body) out.skill = K.skillsKey(body.skill);
    if ("country" in body) {
      const c = K.countriesKey(body.country);
      if (c === null) refuse("Pays inconnu « " + body.country + " ».");
      out.country = c;
    }
    if (out.title) {
      const [tagged, rest] = K.splitTitle(out.title);
      if (tagged.length) { out.title = rest; out.country = uniq(K.codes(out.country || "").concat(tagged)).join(", "); }
    }
    if ("effort_hours" in body) {
      const raw = String(body.effort_hours ?? "").replace(/,/g, ".").trim();
      let h = null;
      if (raw) { try { h = round(float(raw), 1); } catch (e) { refuse("Effort invalide."); } }
      if (h !== null && !(h >= 0 && h <= 100000)) refuse("Effort hors limites (0 à 100 000 h).");
      out.effort_hours = h;
    }
    return out;
  }

  function progressOf(text) {  // transfer._progress
    const raw = String(text ?? "").replace(/%/g, "").replace(/,/g, ".").trim();
    let v;
    try { v = raw ? float(raw) : 0; } catch (e) { return text; }
    return v > 0 && v < 1 && raw.includes(".") ? v * 100 : v;
  }

  EX.standalonePlan = { make, cleanRow, progressOf, norm, cnorm, round, float, parseDate, splitCodes, iso, ms, DAY, RowError };
})();

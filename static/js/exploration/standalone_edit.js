/* Exploration (0.60.149): the stand-alone Gantt file can change the plan, like the screen of the platform -- edit mode,
   the dialog of a task, « + Task », order, Plan Start, Synthèse settings, Assignees -- with no server. This file answers
   the screen's calls (DA.api) in the browser: each change is applied to the plan shown, the plan is written as the
   workbook of « Exporter : Excel » (standalone_sheets.js), read back and computed again (standalone_xlsx.js,
   standalone_build.js) -- the very checks of an import: a refused value is refused here with the same message, and
   what is shown is always what the saved workbook gives. standalone_save.js then writes that workbook to the file. */
(function () {
  "use strict";

  const EX = DA.exploration = DA.exploration || {};
  const fail = (status, text) => { throw new DA.ApiError(status, text); };
  const copy = (v) => JSON.parse(JSON.stringify(v));
  const trim = (v) => String(v ?? "").trim();
  const numOr = (v) => { const t = trim(v).replace(/,/g, "."); return /^[+-]?(\d+\.?\d*|\.\d+)$/.test(t) ? Number(t) : t; };

  /* B: the bundle of the file (plan, rules, project); today(): ISO date; changed(bytes): called after each change */
  function make(B, today, changed) {
    const R = B.rules;
    const project = () => ({ name: B.project.name, key: B.project.label === undefined ? B.project.key : (B.project.label || "GANTT") });
    const workbook = (data) => EX.planWorkbook(data, project(), R, today());

    async function settle(next) {  // the plan as the saved workbook gives it, or the refusal of the import
      const bytes = workbook(next);
      const out = EX.standaloneBuild(await EX.readXlsx(bytes), next, R, today());
      const refused = out.report.concat(out.problems.map((p) => ({ detail: p })));
      if (refused.length) fail(400, refused.map((r) => (r.code ? r.code + " : " : "") + r.detail).join(" "));
      const data = Object.assign(out.data, { role: "admin", can_admin: true, me: null });
      B.plan = data;
      changed(workbook(data));
      return data;
    }

    const task = (data, id) => data.tasks.find((t) => t.id === Number(id)) || fail(404, "Task introuvable.");
    const person = (data, id) => (data.assignees || []).find((a) => a.id === Number(id));

    function apply(data, t, body) {
      ["code", "phase", "title", "description", "note", "country", "skill"].forEach((k) => { if (k in body) t[k] = trim(body[k]); });
      if ("code" in body) t.code = t.code.toUpperCase();
      if ("duration_weeks" in body) t.duration_weeks = numOr(body.duration_weeks);
      if ("start_date" in body) t.start_date = trim(body.start_date) || null;
      if ("predecessors" in body) t.predecessors = EX.standalonePlan.splitCodes(body.predecessors);
      if ("effort_hours" in body) t.effort_hours = trim(body.effort_hours) === "" ? null : numOr(body.effort_hours);
      if ("status" in body) { t.status = body.status; t.status_label = R.statuses[body.status] || body.status; }
      if ("progress" in body) t.progress = trim(body.progress) === "" ? 0 : numOr(body.progress);
      if ("kind" in body) t.kind = body.kind === "buy" ? "buy" : "";
      ["burst_weeks", "lead_weeks", "receipt_weeks"].forEach((k) => { if (k in body) t[k] = trim(body[k]) === "" ? null : numOr(body[k]); });
      if (t.kind !== "buy") { t.burst_weeks = t.lead_weeks = t.receipt_weeks = null; }
      if ("assignee_id" in body || "owner_id" in body) {
        const a = body.assignee_id ? person(data, body.assignee_id) : null;
        t.owner_name = a ? a.name : null;
      }
      if ("costs" in body) {
        if (!Array.isArray(body.costs)) fail(400, "Coûts non-RH : une liste est attendue.");
        t.costs = body.costs.filter((x) => trim(x.label) || trim(x.amount)).map((x) => {
          const amount = Number(trim(x.amount).replace(/\s/g, "").replace(/,/g, "."));
          if (!R.categories[x.category]) fail(400, "Coûts non-RH : tag inconnu « " + x.category + " ».");
          if (!(amount >= 0 && amount <= 1e9)) fail(400, "Coûts non-RH : montant invalide « " + trim(x.amount) + " ».");
          return { category: x.category, label: trim(x.label).split(/\s+/).join(" "), amount, country: x.country || "" };
        });
      }
    }

    async function patchTask(id, body) {
      const data = copy(B.plan);
      const t = task(data, id);
      const before = t.code;
      apply(data, t, body);
      if (t.code !== before) {  // a renamed ID follows in the predecessors that name it
        if (data.tasks.some((x) => x !== t && x.code === t.code)) fail(409, "ID " + t.code + " déjà utilisé.");
        data.tasks.forEach((x) => { x.predecessors = x.predecessors.map((p) => (p === before ? t.code : p)); });
      }
      await settle(data);
      return { ok: true };
    }

    async function createTask(body) {
      const data = copy(B.plan);
      const code = trim(body.code).toUpperCase();
      if (code && data.tasks.some((x) => x.code === code)) fail(409, "ID " + code + " déjà utilisé.");
      const t = { id: 0, code: code || nextCode(data), phase: "", title: "", description: "", duration_weeks: 1, start_date: null,
        predecessors: [], status: "todo", status_label: R.statuses.todo, progress: 0, note: "", country: "", skill: "",
        effort_hours: null, kind: "", burst_weeks: null, lead_weeks: null, receipt_weeks: null, owner_name: null, costs: [],
        start: data.start_date, end: data.start_date, cost: 0, non_hr: 0 };
      apply(data, t, Object.assign({}, body, { code: t.code }));
      data.tasks.push(t);
      await settle(data);
      return { id: B.plan.tasks.length };
    }
    function nextCode(data) {
      let n = data.tasks.length + 1;
      while (data.tasks.some((x) => x.code === "T" + n)) n += 1;
      return "T" + n;
    }

    async function deleteTask(id) {
      const data = copy(B.plan);
      const t = task(data, id);
      const users = data.tasks.filter((x) => x.predecessors.includes(t.code)).map((x) => x.code);
      if (users.length) fail(409, t.code + " est le prédécesseur de " + users.join(", ") + ". Correctif : retirez-le d'abord de leurs prédécesseurs.");
      data.tasks = data.tasks.filter((x) => x !== t);
      await settle(data);
      return { ok: true };
    }

    async function reorder(body) {
      const data = copy(B.plan);
      const order = Array.isArray(body.order) ? body.order : fail(400, "Ordre attendu : une liste {id, phase}.");
      if (order.length !== data.tasks.length) fail(409, "Le plan a changé pendant l'édition. Correctif : refaites le déplacement.");
      data.tasks = order.map((x) => Object.assign(task(data, x.id), "phase" in x ? { phase: trim(x.phase) } : {}));
      await settle(data);
      return { ok: true };
    }

    async function setStart(body) {
      const data = copy(B.plan);
      const start = EX.standalonePlan.parseDate(body.start_date);
      if (!start) fail(400, "Date invalide. Correctif : AAAA-MM-JJ.");
      data.start_date = start;
      await settle(data);
      return { ok: true };
    }

    async function setSettings(body) {
      const data = copy(B.plan);
      const s = data.settings;
      Object.entries(R.xlsx.settings_ranges).forEach(([k, [lo, hi]]) => {
        if (!(k in body)) return;
        const v = EX.standalonePlan.round(Number(trim(body[k]).replace(/,/g, ".").replace(/[%\s]/g, "") || 0), (R.xlsx.settings_digits || {})[k] || 2);
        if (!(v >= lo && v <= hi)) fail(400, k + " : entre " + lo + " et " + hi + ".");
        s[k] = v;
      });
      if ("currency" in body) {
        if (!R.xlsx.currencies.includes(trim(body.currency).toUpperCase())) fail(400, "Devise inconnue.");
        s.currency = trim(body.currency).toUpperCase();
      }
      if (body.country_rates && typeof body.country_rates === "object") {
        s.country_rates = {};
        Object.entries(body.country_rates).forEach(([code, raw]) => {
          if (trim(raw) === "") return;
          const v = EX.standalonePlan.round(Number(trim(raw).replace(/,/g, ".")), 2);
          if (!(v >= 0 && v <= 100000)) fail(400, "Taux de " + code + " : un nombre est attendu.");
          s.country_rates[code] = v;
        });
      }
      if (body.itb_split && typeof body.itb_split === "object") {  // 0.60.150 (D-O-159): itb.clean_split
        const split = {};
        Object.entries(body.itb_split).forEach(([code, raw]) => {
          if (trim(raw) === "") return;
          const v = EX.standalonePlan.round(Number(trim(raw).replace(/,/g, ".").replace(/%/g, "")), 2);
          if (!(v >= 0 && v <= 100)) fail(400, "ITB de " + code + " : entre 0 et 100 %.");
          if (v) split[code] = v;
        });
        const all = EX.standalonePlan.round(Object.values(split).reduce((a, b) => a + b, 0), 2);
        if (all > 100) fail(400, "Répartition de l'ITB : " + all + " % en tout. Correctif : 100 % au plus.");
        s.itb_split = split;
      }
      const out = await settle(data);
      return { ok: true, settings: out.settings };
    }

    /* Assignees: kept in « Lisez-moi » (Possible Owners), so a person with no task yet stays in the workbook */
    function people() {
      const data = B.plan;
      return { people: (data.assignees || []).map((a) => Object.assign({ user_id: null, user_name: null, note: "" }, a,
        { tasks: data.tasks.filter((t) => t.owner_name === a.name).length })), members: [],
      countries: data.countries || [], can_admin: true };
    }
    function cleanPerson(data, body, current) {
      const name = trim(body.name).split(/\s+/).join(" ");
      if (!name) fail(400, "Le nom de l'assignee est obligatoire.");
      if (name.length > 80) fail(400, "Nom : 80 caractères au maximum.");
      const P = EX.standalonePlan;
      if ((data.assignees || []).some((a) => a !== current && P.norm(a.name) === P.norm(name))) fail(409, "« " + name + " » est déjà dans la liste des assignees.");
      const country = "country" in body ? P.make(R, data).countryKey(body.country) : current ? current.country : "";
      if (country === null) fail(400, "Pays inconnu.");
      return { name, country };
    }
    async function addPerson(body) {
      const data = copy(B.plan);
      data.assignees = (data.assignees || []).concat([Object.assign({ id: 0, user_id: null }, cleanPerson(data, body, null))]);
      await settle(data);
      return { id: B.plan.assignees.length };
    }
    async function editPerson(id, body) {
      const data = copy(B.plan);
      const a = person(data, id) || fail(404, "Assignee introuvable.");
      const next = cleanPerson(data, Object.assign({ name: a.name }, body), a);
      data.tasks.forEach((t) => { if (t.owner_name === a.name) t.owner_name = next.name; });
      Object.assign(a, next);
      await settle(data);
      return { ok: true };
    }
    async function removePerson(id) {
      const data = copy(B.plan);
      const a = person(data, id) || fail(404, "Assignee introuvable.");
      let freed = 0;
      data.tasks.forEach((t) => { if (t.owner_name === a.name) { t.owner_name = null; freed += 1; } });
      data.assignees = data.assignees.filter((x) => x !== a);
      await settle(data);
      return { ok: true, tasks_unassigned: freed };
    }

    /* the routes of modules/exploration/__init__.py that the plan screen calls */
    function call(method, url, body) {
      const path = String(url).replace(/^.*\/api\/exploration\/p\/[^/]+/, "").replace(/\?.*$/, "");
      let m;
      if (method === "get" && path === "/plan") return Promise.resolve(copy(B.plan));
      if (method === "get" && path === "/people") return Promise.resolve(people());
      if (method === "patch" && (m = /^\/tasks\/(\d+)$/.exec(path))) return patchTask(m[1], body || {});
      if (method === "post" && path === "/tasks") return createTask(body || {});
      if (method === "del" && (m = /^\/tasks\/(\d+)$/.exec(path))) return deleteTask(m[1]);
      if (method === "put" && path === "/plan/order") return reorder(body || {});
      if (method === "put" && path === "/plan") return setStart(body || {});
      if (method === "put" && path === "/plan/settings") return setSettings(body || {});
      if (method === "post" && path === "/people") return addPerson(body || {});
      if (method === "patch" && (m = /^\/people\/(\d+)$/.exec(path))) return editPerson(m[1], body || {});
      if (method === "del" && (m = /^\/people\/(\d+)$/.exec(path))) return removePerson(m[1]);
      return Promise.reject(new DA.ApiError(404, "Pas disponible dans le fichier HTML."));
    }

    return { call, settle, workbook };
  }

  EX.standaloneEdit = make;
})();

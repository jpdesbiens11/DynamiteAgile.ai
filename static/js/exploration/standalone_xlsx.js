/* Exploration (0.60.145, D-O-158): read an Excel workbook (.xlsx) in the stand-alone Gantt file, with no server and
   no library: the zip is read here, its parts are inflated by the browser (DecompressionStream « deflate-raw »), the
   XML by DOMParser. Same result and same limits as modules/exploration/xlsx.py `read`: {sheet name: [[cell text]]},
   dates as YYYY-MM-DD when the cell has a date format, whole numbers without « .0 ». */
(function () {
  "use strict";

  const EX = DA.exploration = DA.exploration || {};
  const MAX_BYTES = 10 * 1024 * 1024;
  const MAX_UNZIPPED = 60 * 1024 * 1024;
  const MAX_COLS = 16384, MAX_ROW = 1048576, MAX_CELLS = 2000000;
  const EPOCH = Date.UTC(1899, 11, 30);
  const DAY = 86400000;
  const fail = (text) => { throw new Error(text); };

  /* ---------- zip ---------- */
  function entries(bytes) {
    const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    let end = -1;
    for (let i = bytes.length - 22; i >= Math.max(0, bytes.length - 22 - 65535); i -= 1) {
      if (view.getUint32(i, true) === 0x06054b50) { end = i; break; }
    }
    if (end < 0) fail("Ce fichier n'est pas un classeur Excel .xlsx valide.");
    const count = view.getUint16(end + 10, true);
    let at = view.getUint32(end + 16, true);
    const out = {};
    const decoder = new TextDecoder();
    for (let n = 0; n < count; n += 1) {
      if (at + 46 > bytes.length || view.getUint32(at, true) !== 0x02014b50) fail("Classeur illisible (zip abîmé).");
      const method = view.getUint16(at + 10, true);
      const size = view.getUint32(at + 20, true);
      const unzipped = view.getUint32(at + 24, true);
      const nameLen = view.getUint16(at + 28, true);
      const extraLen = view.getUint16(at + 30, true);
      const commentLen = view.getUint16(at + 32, true);
      const local = view.getUint32(at + 42, true);
      const name = decoder.decode(bytes.subarray(at + 46, at + 46 + nameLen));
      out[name] = { method, size, unzipped, local };
      at += 46 + nameLen + extraLen + commentLen;
    }
    return out;
  }

  async function inflate(bytes, entry) {
    const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    const at = entry.local;
    if (at + 30 > bytes.length || view.getUint32(at, true) !== 0x04034b50) fail("Classeur illisible (zip abîmé).");
    const start = at + 30 + view.getUint16(at + 26, true) + view.getUint16(at + 28, true);
    const data = bytes.subarray(start, start + entry.size);
    if (entry.method === 0) return data;
    if (entry.method !== 8) fail("Classeur illisible (compression inconnue).");
    if (typeof DecompressionStream === "undefined") fail("Ce navigateur ne sait pas ouvrir un .xlsx. Correctif : Chrome, Edge, Firefox ou Safari récent.");
    const stream = new Blob([data]).stream().pipeThrough(new DecompressionStream("deflate-raw"));
    return new Uint8Array(await new Response(stream).arrayBuffer());
  }

  /* ---------- XML ---------- */
  const xml = (bytes) => {
    const doc = new DOMParser().parseFromString(new TextDecoder().decode(bytes), "application/xml");
    if (doc.getElementsByTagName("parsererror").length) fail("Classeur illisible (XML mal formé).");
    return doc;
  };
  const all = (node, tag) => Array.from(node.getElementsByTagNameNS("*", tag));
  const kids = (node, tag) => Array.from(node.childNodes).filter((c) => c.localName === tag);
  const text = (node) => all(node, "t").map((t) => t.textContent || "").join("");

  function dateStyles(doc) {
    if (!doc) return new Set();
    const custom = {};
    all(doc, "numFmt").forEach((n) => { custom[Number(n.getAttribute("numFmtId"))] = n.getAttribute("formatCode") || ""; });
    const builtin = new Set([14, 15, 16, 17, 18, 19, 20, 21, 22, 45, 46, 47]);
    const out = new Set();
    const xfs = all(doc, "cellXfs")[0];
    (xfs ? kids(xfs, "xf") : []).forEach((xf, i) => {
      const fmt = Number(xf.getAttribute("numFmtId") || 0);
      const code = (custom[fmt] || "").toLowerCase().replace(/"/g, "");
      if (builtin.has(fmt) || (fmt in custom && /[dy]/.test(code.replace(/\[[^\]]*\]/g, "")))) out.add(i);
    });
    return out;
  }

  function colIndex(name) {
    let n = 0;
    for (const ch of name) n = n * 26 + ch.charCodeAt(0) - 64;
    return n - 1;
  }

  function number(raw) {
    const n = Number(raw);
    if (!Number.isFinite(n)) return raw;
    if (Number.isInteger(n)) return String(n);
    return String(Math.round(n * 1e6) / 1e6);
  }

  function cellText(c, shared, dates) {
    const kind = c.getAttribute("t") || "n";
    const style = Number(c.getAttribute("s") || 0);
    const v = kids(c, "v")[0];
    const raw = v ? v.textContent : null;
    if (kind === "s" && raw !== null) { const i = Number(raw); return i >= 0 && i < shared.length ? shared[i] : ""; }
    if (kind === "inlineStr") { const node = kids(c, "is")[0]; return node ? text(node) : ""; }
    if (kind === "b") return raw === "1" ? "VRAI" : "FAUX";
    if (raw === null) return "";
    if (kind === "str" || kind === "e") return raw;
    const n = Number(raw);
    if (raw.trim() === "" || !Number.isFinite(n)) return raw;
    if (dates.has(style) && n >= 1 && n < 200000) return new Date(EPOCH + Math.trunc(n) * DAY).toISOString().slice(0, 10);
    return number(raw);
  }

  function rows(doc, shared, dates, budget) {
    const out = [];
    all(doc, "row").forEach((row) => {
      const values = new Map();
      all(row, "c").forEach((c) => {
        const ref = /^([A-Z]+)/.exec(c.getAttribute("r") || "");
        const col = ref ? colIndex(ref[1]) : values.size;
        if (col >= MAX_COLS) fail("Cellule hors des colonnes d'Excel.");
        values.set(col, cellText(c, shared, dates).trim());
      });
      let index = Number(row.getAttribute("r") || out.length + 1) - 1;
      if (!Number.isInteger(index)) index = out.length;
      if (index < 0 || index >= MAX_ROW) fail("Ligne hors des lignes d'Excel.");
      const width = values.size ? Math.max(...values.keys()) + 1 : 0;
      budget.left -= Math.max(0, index - out.length) + width;
      if (budget.left < 0) fail("Classeur trop grand : plus de " + MAX_CELLS + " cellules.");
      while (out.length < index) out.push([]);
      out.push(Array.from({ length: width }, (_x, i) => values.get(i) || ""));
    });
    return out;
  }

  /** bytes (ArrayBuffer or Uint8Array) of an .xlsx -> {sheet name: [[cell text, ...], ...]} */
  async function readXlsx(input) {
    const bytes = input instanceof Uint8Array ? input : new Uint8Array(input);
    if (bytes.length > MAX_BYTES) fail("Fichier de plus de 10 Mo.");
    if (bytes[0] !== 0x50 || bytes[1] !== 0x4b) fail("Ce fichier n'est pas un classeur Excel .xlsx valide.");
    const zip = entries(bytes);
    if (Object.values(zip).reduce((s, e) => s + e.unzipped, 0) > MAX_UNZIPPED) fail("Classeur trop volumineux une fois décompressé.");
    const part = async (name) => (zip[name] ? xml(await inflate(bytes, zip[name])) : null);
    const workbook = await part("xl/workbook.xml");
    const rels = await part("xl/_rels/workbook.xml.rels");
    if (!workbook || !rels) fail("Classeur illisible (workbook.xml manquant).");
    const targets = {};
    all(rels, "Relationship").forEach((r) => { targets[r.getAttribute("Id")] = r.getAttribute("Target") || ""; });
    const sst = await part("xl/sharedStrings.xml");
    const shared = sst ? all(sst, "si").map(text) : [];
    const dates = dateStyles(await part("xl/styles.xml"));
    const result = {};
    const budget = { left: MAX_CELLS };
    for (const sheet of all(workbook, "sheet")) {
      const id = Array.from(sheet.attributes).find((a) => a.localName === "id" && a.prefix);
      const target = targets[id ? id.value : ""] || "";
      const path = target.startsWith("/") ? target.slice(1) : "xl/" + target;
      const doc = await part(path).catch(() => null);
      if (doc) result[sheet.getAttribute("name")] = rows(doc, shared, dates, budget);
    }
    return result;
  }

  EX.readXlsx = readXlsx;
})();

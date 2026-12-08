/* Exploration (0.60.149): write an Excel workbook (.xlsx) in the stand-alone Gantt file, with no server and no
   library -- the port of modules/exploration/xlsx.py `write`: inline strings, numbers, real Excel dates, formulas with
   their cached value, the stylesheet of the platform (sent by the server in `rules.xlsx.styles`), column widths,
   frozen header, autofilter, drop-down lists and the conditional fills of the Gantt. The zip is written « stored »
   (no compression): Excel, LibreOffice and the readers of the platform open it, and nothing here waits on a stream.
   A sheet is {name, rows, widths, freeze, autofilter, validations, conditional, landscape_fit} as in xlsx.Sheet; a cell
   is null, a value (text or number), {v, s} (value and style), {d: "YYYY-MM-DD", s} (a date) or {f, v, s} (a formula). */
(function () {
  "use strict";

  const EX = DA.exploration = DA.exploration || {};
  const NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main";
  const REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships";
  const PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships";
  const ST = { TEXT: 0, HEADER: 1, DATE: 2, WRAP: 3, WEEK: 4, PERCENT: 5, TITLE: 6 };
  const DXF = { BAR: 0, DONE: 1, MILESTONE: 2, LATE: 3, LEAD: 4 };
  const EPOCH = Date.UTC(1899, 11, 30);

  const FORBIDDEN = /[\x00-\x08\x0b\x0c\x0e-\x1f￾￿]|[\ud800-\udbff](?![\udc00-\udfff])|(^|[^\ud800-\udbff])[\udc00-\udfff]/g;
  function escape(text, quote) {  // core.xmltext.escape: forbidden characters dropped, then & < > (and " in an attribute)
    let s = String(text).replace(FORBIDDEN, (m, before) => before || "");
    s = s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    return quote ? s.replace(/"/g, "&quot;") : s;
  }
  function colName(index) {  // 0 -> A, 26 -> AA
    let name = "";
    let n = index + 1;
    while (n) { const rest = (n - 1) % 26; name = String.fromCharCode(65 + rest) + name; n = Math.floor((n - 1) / 26); }
    return name;
  }
  const colIndex = (name) => { let n = 0; for (const ch of name) n = n * 26 + ch.charCodeAt(0) - 64; return n - 1; };
  const serial = (iso) => Math.round((Date.parse(iso + "T00:00:00Z") - EPOCH) / 86400000);
  const num = (n) => String(n);

  function cellXml(ref, cell) {
    if (cell === null || cell === undefined) return "";
    if (typeof cell === "object" && "f" in cell) {
      const v = cell.v === null || cell.v === undefined ? "" : "<v>" + num(cell.v) + "</v>";
      return '<c r="' + ref + '" s="' + (cell.s || 0) + '"><f>' + escape(cell.f) + "</f>" + v + "</c>";
    }
    if (typeof cell === "object" && "d" in cell) return '<c r="' + ref + '" s="' + (cell.s || ST.DATE) + '"><v>' + serial(cell.d) + "</v></c>";
    const [value, style] = typeof cell === "object" ? [cell.v, cell.s || 0] : [cell, 0];
    if (value === null || value === undefined || value === "") return style ? '<c r="' + ref + '" s="' + style + '"/>' : "";
    if (typeof value === "number") return '<c r="' + ref + '" s="' + style + '"><v>' + num(value) + "</v></c>";
    const text = escape(value);
    const space = text !== text.trim() || text.includes("\n") ? ' xml:space="preserve"' : "";
    return '<c r="' + ref + '" s="' + style + '" t="inlineStr"><is><t' + space + ">" + text + "</t></is></c>";
  }

  function sheetXml(sheet) {
    const out = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>', '<worksheet xmlns="' + NS + '" xmlns:r="' + REL_NS + '">'];
    if (sheet.landscape_fit) out.push('<sheetPr><pageSetUpPr fitToPage="1"/></sheetPr>');
    if (sheet.freeze) {
      const [, col, row] = /([A-Z]+)(\d+)/.exec(sheet.freeze);
      out.push('<sheetViews><sheetView workbookViewId="0"><pane' + (Number(row) > 1 ? ' ySplit="' + (Number(row) - 1) + '"' : "")
        + (col !== "A" ? ' xSplit="' + colIndex(col) + '"' : "") + ' topLeftCell="' + sheet.freeze
        + '" activePane="bottomRight" state="frozen"/></sheetView></sheetViews>');
    }
    const widths = Object.entries(sheet.widths || {}).map(([i, w]) => [Number(i), w]).sort((a, b) => a[0] - b[0]);
    if (widths.length) out.push("<cols>" + widths.map(([i, w]) => '<col min="' + (i + 1) + '" max="' + (i + 1) + '" width="' + num(w) + '" customWidth="1"/>').join("") + "</cols>");
    out.push("<sheetData>");
    sheet.rows.forEach((cells, r) => {
      out.push('<row r="' + (r + 1) + '">' + cells.map((cell, c) => cellXml(colName(c) + (r + 1), cell)).join("") + "</row>");
    });
    out.push("</sheetData>");
    if (sheet.autofilter) out.push('<autoFilter ref="' + sheet.autofilter + '"/>');
    let priority = 1;
    (sheet.conditional || []).forEach(([sqref, rules]) => {
      out.push('<conditionalFormatting sqref="' + sqref + '">');
      rules.forEach(([formula, dxf]) => {
        out.push('<cfRule type="expression" dxfId="' + dxf + '" priority="' + priority + '" stopIfTrue="1"><formula>' + escape(formula) + "</formula></cfRule>");
        priority += 1;
      });
      out.push("</conditionalFormatting>");
    });
    if ((sheet.validations || []).length) {
      out.push('<dataValidations count="' + sheet.validations.length + '">');
      sheet.validations.forEach(([sqref, choices]) => {
        const list = choices.map((c) => String(c).replace(/,/g, " ").replace(/"/g, "'")).join(",").slice(0, 250);
        out.push('<dataValidation type="list" allowBlank="1" showErrorMessage="0" sqref="' + sqref + '"><formula1>"'
          + escape(list) + '"</formula1></dataValidation>');
      });
      out.push("</dataValidations>");
    }
    if (sheet.landscape_fit) {
      out.push('<pageMargins left="0.3" right="0.3" top="0.4" bottom="0.4" header="0.2" footer="0.2"/>'
        + '<pageSetup orientation="landscape" fitToWidth="1" fitToHeight="0"/>');
    }
    out.push("</worksheet>");
    return out.join("");
  }

  /* ---------- zip (stored) ---------- */
  const CRC = (() => {
    const table = new Uint32Array(256);
    for (let n = 0; n < 256; n += 1) { let c = n; for (let k = 0; k < 8; k += 1) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; table[n] = c >>> 0; }
    return table;
  })();
  function crc32(bytes) {
    let c = 0xffffffff;
    for (let i = 0; i < bytes.length; i += 1) c = CRC[(c ^ bytes[i]) & 0xff] ^ (c >>> 8);
    return (c ^ 0xffffffff) >>> 0;
  }
  function zip(files, when) {
    const enc = new TextEncoder();
    const d = when || new Date();
    const time = (d.getHours() << 11) | (d.getMinutes() << 5) | (d.getSeconds() >> 1);
    const date = ((d.getFullYear() - 1980) << 9) | ((d.getMonth() + 1) << 5) | d.getDate();
    const parts = [], central = [];
    let offset = 0;
    files.forEach(([name, text]) => {
      const nameBytes = enc.encode(name);
      const data = typeof text === "string" ? enc.encode(text) : text;
      const crc = crc32(data);
      const local = new DataView(new ArrayBuffer(30));
      [[0, 0x04034b50, 4], [4, 20, 2], [6, 0x0800, 2], [8, 0, 2], [10, time, 2], [12, date, 2], [14, crc, 4],
        [18, data.length, 4], [22, data.length, 4], [26, nameBytes.length, 2], [28, 0, 2]].forEach(([at, v, n]) => (n === 4 ? local.setUint32(at, v, true) : local.setUint16(at, v, true)));
      const head = new DataView(new ArrayBuffer(46));
      [[0, 0x02014b50, 4], [4, 20, 2], [6, 20, 2], [8, 0x0800, 2], [10, 0, 2], [12, time, 2], [14, date, 2], [16, crc, 4],
        [20, data.length, 4], [24, data.length, 4], [28, nameBytes.length, 2], [30, 0, 2], [32, 0, 2], [34, 0, 2], [36, 0, 2],
        [38, 0, 4], [42, offset, 4]].forEach(([at, v, n]) => (n === 4 ? head.setUint32(at, v, true) : head.setUint16(at, v, true)));
      parts.push(new Uint8Array(local.buffer), nameBytes, data);
      central.push(new Uint8Array(head.buffer), nameBytes);
      offset += 30 + nameBytes.length + data.length;
    });
    const size = central.reduce((s, p) => s + p.length, 0);
    const end = new DataView(new ArrayBuffer(22));
    [[0, 0x06054b50, 4], [4, 0, 2], [6, 0, 2], [8, files.length, 2], [10, files.length, 2], [12, size, 4], [16, offset, 4], [20, 0, 2]]
      .forEach(([at, v, n]) => (n === 4 ? end.setUint32(at, v, true) : end.setUint16(at, v, true)));
    const all = parts.concat(central, [new Uint8Array(end.buffer)]);
    const out = new Uint8Array(all.reduce((s, p) => s + p.length, 0));
    let at = 0;
    all.forEach((p) => { out.set(p, at); at += p.length; });
    return out;
  }

  /** [sheet, ...] + the platform's stylesheet -> the bytes of the .xlsx (xlsx.write) */
  function write(sheets, styles) {
    const n = sheets.length;
    const range = (f) => Array.from({ length: n }, (_x, i) => f(i + 1)).join("");
    const head = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>';
    const ct = "application/vnd.openxmlformats-officedocument.spreadsheetml.";
    return zip([
      ["[Content_Types].xml", head + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        + '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        + '<Default Extension="xml" ContentType="application/xml"/>'
        + '<Override PartName="/xl/workbook.xml" ContentType="' + ct + 'sheet.main+xml"/>'
        + '<Override PartName="/xl/styles.xml" ContentType="' + ct + 'styles+xml"/>'
        + range((i) => '<Override PartName="/xl/worksheets/sheet' + i + '.xml" ContentType="' + ct + 'worksheet+xml"/>') + "</Types>"],
      ["_rels/.rels", head + '<Relationships xmlns="' + PKG_REL_NS + '"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/'
        + 'officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>'],
      ["xl/workbook.xml", head + '<workbook xmlns="' + NS + '" xmlns:r="' + REL_NS + '"><sheets>'
        + sheets.map((s, i) => '<sheet name="' + escape(s.name.slice(0, 31), true) + '" sheetId="' + (i + 1) + '" r:id="rId' + (i + 1) + '"/>').join("")
        + '</sheets><calcPr calcId="191029" fullCalcOnLoad="1"/></workbook>'],
      ["xl/_rels/workbook.xml.rels", head + '<Relationships xmlns="' + PKG_REL_NS + '">'
        + range((i) => '<Relationship Id="rId' + i + '" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet' + i + '.xml"/>')
        + '<Relationship Id="rId' + (n + 1) + '" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>'],
      ["xl/styles.xml", styles],
    ].concat(sheets.map((s, i) => ["xl/worksheets/sheet" + (i + 1) + ".xml", sheetXml(s)])));
  }

  EX.xlsxWriter = { write, sheetXml, colName, serial, escape, zip, crc32, ST, DXF };
})();

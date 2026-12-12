/* Guide Co-Intelligence (tools/guide_ia): the presentation, built with pptxgenjs (npm install -g pptxgenjs; development tool only).
   node tools/guide_ia/slides.js --lang fr --assets <folder from deck.py> --out deck.pptx
   Two layouts (light content on the grid paper of the website, dark for the opening and the close), a section per part, speaker
   notes on every slide, the stills of the video and a native chart of the Rover's passes. Texts: slides_text.json. */
"use strict";

const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const ALL = require("./slides_text.json");

const ARGS = Object.fromEntries(process.argv.slice(2).reduce((acc, a, i, all) => (a.startsWith("--") ? acc.concat([[a.slice(2), all[i + 1]]]) : acc), []));
const L = ARGS.lang || "fr";
const T = ALL[L];
const A = (f) => path.join(ARGS.assets, f);
const INK = "26323F", NAVY = "10202F", ORANGE = "E0602F", TEAL = "0E8A8A", YELLOW = "FFD23F", MUTED = "5B6B80", WHITE = "FFFFFF";
const STEP = ["FFD23F", "FF8A3D", "3EC6E0", "5FD08A", "9B7BFF", "FF6F91"];
const FONT = "Calibri";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";  // 13.333 × 7.5 in
pres.title = T.title.h1 + " " + T.title.hl;
pres.author = "DynamiteAgile";
pres.theme = { headFontFace: FONT, bodyFontFace: FONT };

// Word mark as a picture (Baloo 2 of the platform): a layout text cannot hold two colored runs.
const ratio = (file) => { const b = fs.readFileSync(A(file)); return b.readUInt32BE(16) / b.readUInt32BE(20); };
const logo = (dark, x, y, h) => {
  const file = dark ? "logo-dark.png" : "logo.png";
  return { image: { x, y, h, w: h * ratio(file), path: A(file), altText: "DynamiteAgile" } };
};

pres.defineSlideMaster({
  title: "DA_CONTENT",
  background: { path: A("grid.png") },
  objects: [
    { image: { x: 0.6, y: 0.36, w: 0.34, h: 0.34, path: A("mark.png") } },
    logo(false, 1.04, 0.37, 0.32),
    { text: { text: T.footer, options: { x: 0.6, y: 6.98, w: 7, h: 0.3, fontSize: 10, color: MUTED, fontFace: FONT, margin: 0 } } },
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.86, w: 12.1, h: 0.86, fontSize: 34, bold: true, color: INK, fontFace: FONT,
      margin: 0, valign: "top" }, text: "" } },
  ],
  slideNumber: { x: 12.2, y: 6.98, w: 0.5, h: 0.3, fontSize: 10, color: MUTED, fontFace: FONT, align: "right" },
});
pres.defineSlideMaster({ title: "DA_DARK", background: { color: NAVY }, objects: [
  { image: { x: 0.6, y: 0.5, w: 0.42, h: 0.42, path: A("mark.png") } },
  logo(true, 1.16, 0.5, 0.4),
] });

function slide(section, master, notes) {
  const s = pres.addSlide({ masterName: master, sectionTitle: section });
  if (notes) s.addNotes(notes);
  return s;
}

function text(s, value, opts) { s.addText(value, Object.assign({ isTextBox: true, fontFace: FONT, color: INK, margin: 0, valign: "top" }, opts)); }

function shot(s, key, x, y, w, rotate) {  // a still in a frame: white card, ink border, offset shadow
  const h = w * 0.5625;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x - 0.06, y: y - 0.06, w: w + 0.12, h: h + 0.12, rectRadius: 0.08, rotate: rotate || 0,
    fill: { color: WHITE }, line: { color: INK, width: 1.5 }, shadow: { type: "outer", color: INK, opacity: 0.18, blur: 0, offset: 5, angle: 45 } });
  s.addImage({ path: A(key + ".jpg"), x, y, w, h, rotate: rotate || 0, altText: key });
  return y + h;
}

function caption(s, value, x, y, w) { text(s, value, { x, y, w, h: 0.34, fontSize: 13, color: MUTED, bold: true, align: "center" }); }

function circle(s, x, y, d, fill, label, size) {
  s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { color: INK, width: 1.5 } });
  text(s, label, { x, y, w: d, h: d, fontSize: size || 14, bold: true, align: "center", valign: "middle" });
}

function card(s, x, y, w, h, fill) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: fill || WHITE }, line: { color: INK, width: 1.5 },
    shadow: { type: "outer", color: INK, opacity: 0.16, blur: 0, offset: 4, angle: 45 } });
}

/* 1. opening */
pres.addSection({ title: L === "fr" ? "Ouverture" : "Opening" });
let s = slide(L === "fr" ? "Ouverture" : "Opening", "DA_DARK", T.title.notes);
text(s, T.title.kicker, { x: 0.6, y: 1.75, w: 6.4, h: 0.4, fontSize: 15, bold: true, color: "9FB3C8" });
text(s, [{ text: T.title.h1, options: { color: WHITE, breakLine: true } }, { text: T.title.hl, options: { color: YELLOW } }],
  { x: 0.6, y: 2.2, w: 6.5, h: 2.2, fontSize: 40, bold: true });
text(s, T.title.sub, { x: 0.6, y: 4.55, w: 6.2, h: 0.9, fontSize: 20, color: "DCE6EF" });
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 5.75, w: 6.1, h: 0.5, rectRadius: 0.1, fill: { color: "1D3346" }, line: { color: "9FB3C8", width: 1 } });
text(s, T.title.note, { x: 0.75, y: 5.75, w: 5.9, h: 0.5, fontSize: 13, color: WHITE, valign: "middle" });
shot(s, "p2_tree", 7.45, 1.9, 5.3, 2.5);

/* 2. problem */
pres.addSection({ title: L === "fr" ? "Le défi" : "The challenge" });
s = slide(L === "fr" ? "Le défi" : "The challenge", "DA_CONTENT", T.problem.notes);
s.addText(T.problem.title, { placeholder: "title" });
T.problem.rows.forEach(([head, body], i) => {
  const y = 2.05 + i * 1.5;
  circle(s, 0.6, y, 0.56, STEP[i], String(i + 1), 16);
  text(s, head, { x: 1.4, y: y - 0.02, w: 4.9, h: 0.42, fontSize: 20, bold: true });
  text(s, body, { x: 1.4, y: y + 0.42, w: 4.9, h: 0.9, fontSize: 15, color: "44546F" });
});
const pb = shot(s, "p0_dashboard", 6.75, 2.05, 5.95);
caption(s, T.problem.caption, 6.75, pb + 0.18, 5.95);

/* 3. the loop */
pres.addSection({ title: L === "fr" ? "La méthode" : "The method" });
s = slide(L === "fr" ? "La méthode" : "The method", "DA_CONTENT", T.loop.notes);
s.addText(T.loop.title, { placeholder: "title" });
T.loop.steps.forEach(([head, sub], i) => {
  const x = 0.6 + i * 2.04;
  card(s, x, 2.55, 1.84, 1.75);
  circle(s, x + 0.65, 2.27, 0.54, STEP[i], String(i), 15);
  text(s, head, { x: x + 0.08, y: 3.0, w: 1.68, h: 0.5, fontSize: 17, bold: true, align: "center" });
  text(s, sub, { x: x + 0.08, y: 3.5, w: 1.68, h: 0.6, fontSize: 13, color: "44546F", align: "center" });
});
const dash = { color: ORANGE, width: 2.5, dashType: "dash" };
s.addShape(pres.shapes.LINE, { x: 11.92, y: 4.42, w: 0, h: 0.6, line: Object.assign({}, dash) });
s.addShape(pres.shapes.LINE, { x: 5.6, y: 5.02, w: 6.32, h: 0, line: Object.assign({}, dash) });
s.addShape(pres.shapes.LINE, { x: 5.6, y: 4.42, w: 0, h: 0.6, flipV: true, line: Object.assign({}, dash, { endArrowType: "triangle" }) });
text(s, T.loop.foot, { x: 0.6, y: 5.5, w: 12.1, h: 0.6, fontSize: 20, bold: true, align: "center" });

/* 4. pass 0 */
pres.addSection({ title: L === "fr" ? "Les passes" : "The passes" });
const P = L === "fr" ? "Les passes" : "The passes";
s = slide(P, "DA_CONTENT", T.pass0.notes);
s.addText(T.pass0.title, { placeholder: "title" });
text(s, T.pass0.points.map((p, i) => ({ text: p, options: { bullet: true, breakLine: i < T.pass0.points.length - 1, paraSpaceAfter: 14 } })),
  { x: 0.6, y: 2.0, w: 5.3, h: 3.0, fontSize: 18 });
T.pass0.chips.forEach((c, i) => {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6 + i * 1.8, y: 5.35, w: 1.62, h: 0.52, rectRadius: 0.12, fill: { color: YELLOW }, line: { color: INK, width: 1.5 } });
  text(s, c, { x: 0.6 + i * 1.8, y: 5.35, w: 1.62, h: 0.52, fontSize: 14, bold: true, align: "center", valign: "middle" });
});
const p0 = shot(s, "p0_check", 6.4, 2.0, 6.3);
caption(s, T.pass0.caption, 6.4, p0 + 0.18, 6.3);

/* 5. pass 1 */
s = slide(P, "DA_CONTENT", T.pass1.notes);
s.addText(T.pass1.title, { placeholder: "title" });
T.pass1.steps.forEach(([head, body], i) => {
  const y = 2.0 + i * 1.13;
  circle(s, 0.6, y, 0.5, STEP[i + 2], String(i + 1), 15);
  text(s, head, { x: 1.3, y: y - 0.04, w: 4.2, h: 0.4, fontSize: 19, bold: true });
  text(s, body, { x: 1.3, y: y + 0.38, w: 4.3, h: 0.5, fontSize: 14, color: "44546F" });
});
const p1 = shot(s, "p1_preview", 5.85, 2.0, 6.85);
caption(s, T.pass1.caption, 5.85, p1 + 0.18, 6.85);

/* 6. links */
s = slide(P, "DA_CONTENT", T.links.notes);
s.addText(T.links.title, { placeholder: "title" });
const lk = shot(s, "p1_requirement", 0.6, 2.15, 5.75);
shot(s, "p1_test", 6.95, 2.15, 5.75);
s.addShape(pres.shapes.RIGHT_ARROW, { x: 6.22, y: 3.55, w: 0.86, h: 0.5, fill: { color: YELLOW }, line: { color: INK, width: 1.5 } });
caption(s, T.links.left, 0.6, lk + 0.2, 5.75);
caption(s, T.links.right, 6.95, lk + 0.2, 5.75);

/* 7. Diamond: a large still and a smaller one over it */
s = slide(P, "DA_CONTENT", T.diamond.notes);
s.addText(T.diamond.title, { placeholder: "title" });
shot(s, "p2_tree", 0.6, 1.95, 7.2);
shot(s, "p3_dfmea", 7.05, 3.15, 5.65);
caption(s, T.diamond.left, 0.6, 6.15, 6.2);
caption(s, T.diamond.right, 7.05, 6.45, 5.65);

/* 8. wiki and backlog */
s = slide(P, "DA_CONTENT", T.wiki.notes);
s.addText(T.wiki.title, { placeholder: "title" });
const wk = shot(s, "p4_page", 0.6, 2.0, 6.85);
shot(s, "p4_backlog", 7.85, 2.75, 4.85);
caption(s, T.wiki.left, 0.6, wk + 0.18, 6.85);
caption(s, T.wiki.right, 7.85, 2.75 + 4.85 * 0.5625 + 0.18, 4.85);

/* 9. pass 5: the numbers first */
s = slide(P, "DA_CONTENT", T.stable.notes);
s.addText(T.stable.title, { placeholder: "title" });
const statColor = [TEAL, ORANGE, "1F7FA3", "2D7A52"];
T.stable.stats.forEach(([n, label], i) => {
  const x = 0.6 + i * 3.08;
  card(s, x, 1.95, 2.84, 1.45);
  text(s, n, { x, y: 2.0, w: 2.84, h: 0.85, fontSize: 48, bold: true, color: statColor[i], align: "center", valign: "middle" });
  text(s, label, { x, y: 2.85, w: 2.84, h: 0.4, fontSize: 16, bold: true, color: "44546F", align: "center" });
});
const st = shot(s, "p5_preview", 3.35, 3.75, 5.6);
caption(s, T.stable.caption, 2.6, st + 0.14, 8.1);

/* 10. the Rover in numbers: a native chart */
pres.addSection({ title: L === "fr" ? "Résultats" : "Results" });
s = slide(L === "fr" ? "Résultats" : "Results", "DA_CONTENT", T.rover.notes);
s.addText(T.rover.title, { placeholder: "title" });
card(s, 0.6, 1.95, 7.6, 4.75);
s.addChart(pres.charts.BAR, [{ name: T.rover.chart, labels: T.rover.labels, values: ALL.counts }], {
  x: 0.8, y: 2.05, w: 7.2, h: 4.55, barDir: "col", chartColors: [ORANGE], showTitle: true, title: T.rover.chart, titleFontSize: 16,
  titleColor: INK, titleFontFace: "+mj-lt", showValue: true, dataLabelPosition: "outEnd", dataLabelColor: INK, dataLabelFontSize: 14,
  dataLabelFontBold: true, dataLabelFontFace: "+mn-lt", catAxisLabelColor: "44546F", catAxisLabelFontSize: 13, catAxisLabelFontFace: "+mn-lt",
  valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false, barGapWidthPct: 60,
});
T.rover.callouts.forEach(([n, label], i) => {
  const y = 1.95 + i * 1.62;
  card(s, 8.6, y, 4.1, 1.4, i === 0 ? "FFF6D6" : WHITE);
  text(s, n, { x: 8.8, y: y + 0.14, w: 3.7, h: 0.66, fontSize: 32, bold: true, color: [ORANGE, "2D7A52", TEAL][i] });
  text(s, label, { x: 8.8, y: y + 0.8, w: 3.7, h: 0.45, fontSize: 15, color: "44546F" });
});

/* 11. human review */
s = slide(L === "fr" ? "Résultats" : "Results", "DA_CONTENT", T.human.notes);
s.addText(T.human.title, { placeholder: "title" });
T.human.cards.forEach(([head, body], i) => {
  const x = 0.6 + (i % 3) * 4.1, y = 2.0 + Math.floor(i / 3) * 2.3;
  card(s, x, y, 3.86, 2.0);
  circle(s, x + 0.25, y + 0.28, 0.5, i % 2 ? "5FD08A" : YELLOW, "✓", 16);
  text(s, head, { x: x + 0.9, y: y + 0.3, w: 2.8, h: 0.5, fontSize: 18, bold: true, valign: "middle" });
  text(s, body, { x: x + 0.25, y: y + 0.98, w: 3.4, h: 0.85, fontSize: 15, color: "44546F" });
});

/* 12. close */
pres.addSection({ title: L === "fr" ? "Conclusion" : "Close" });
s = slide(L === "fr" ? "Conclusion" : "Close", "DA_DARK", T.end.notes);
s.addShape(pres.shapes.RECTANGLE, { x: 3.4, y: 3.05, w: 6.55, h: 0.45, fill: { color: YELLOW, transparency: 15 }, line: { type: "none" } });
text(s, T.end.h1, { x: 0.6, y: 2.0, w: 12.1, h: 1.4, fontSize: 64, bold: true, color: WHITE, align: "center", valign: "bottom" });
text(s, T.end.sub, { x: 0.6, y: 3.7, w: 12.1, h: 0.6, fontSize: 26, color: "DCE6EF", align: "center" });
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 3.7, y: 4.75, w: 5.93, h: 0.6, rectRadius: 0.12, fill: { color: "1D3346" }, line: { color: "9FB3C8", width: 1 } });
text(s, T.end.foot, { x: 3.7, y: 4.75, w: 5.93, h: 0.6, fontSize: 16, bold: true, color: WHITE, align: "center", valign: "middle" });
text(s, T.end.demo, { x: 0.6, y: 5.6, w: 12.1, h: 0.4, fontSize: 15, color: "9FB3C8", align: "center" });

pres.writeFile({ fileName: ARGS.out }).then((f) => console.log("pptx:", f));

/* Guide Co-Intelligence (tools/guide_ia): an HTML file of fixed pages printed to PDF by Chromium.
   node print_pdf.js in.html out.pdf letter|slides [png-folder]
   letter: 8.5 × 11 in (the guide); slides: 13.333 × 7.5 in (the presentation), and with a folder, one PNG per slide (for the PPTX).
   Says which page overflows its frame (a `.body` whose content is taller than the page). */
"use strict";

const path = require("path");
const fs = require("fs");
const { chromium } = require("playwright");

(async () => {
  const [src, out, kind, pngs] = process.argv.slice(2);
  const slides = kind === "slides";
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: slides ? { width: 1280, height: 720 } : { width: 816, height: 1056 }, deviceScaleFactor: 2 });
  await page.goto("file://" + path.resolve(src));
  await page.evaluate(() => document.fonts.ready);
  const over = await page.evaluate(() => Array.from(document.querySelectorAll(".page, .slide")).map((p, i) => {
    const b = p.querySelector(".body") || p;
    return b.scrollHeight > b.clientHeight + 2 ? (i + 1) + " (+" + (b.scrollHeight - b.clientHeight) + " px)" : null;
  }).filter(Boolean));
  if (over.length) console.log("OVERFLOW on page(s): " + over.join(", "));
  await page.pdf(slides ? { path: out, width: "13.333in", height: "7.5in", printBackground: true, margin: { top: 0, right: 0, bottom: 0, left: 0 } }
    : { path: out, width: "8.5in", height: "11in", printBackground: true, margin: { top: 0, right: 0, bottom: 0, left: 0 } });
  if (pngs) {
    fs.mkdirSync(pngs, { recursive: true });
    const all = await page.$$(".slide");
    for (let i = 0; i < all.length; i++) await all[i].screenshot({ path: path.join(pngs, "slide" + String(i + 1).padStart(2, "0") + ".png") });
  }
  await browser.close();
  process.exit(over.length ? 2 : 0);
})();

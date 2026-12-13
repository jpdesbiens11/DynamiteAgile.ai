/* Guide Co-Intelligence (tools/guide_ia): what the recorder draws over the real platform -- the caption bar, a visible cursor,
   the title cards -- and the capture itself (Chrome DevTools screencast, every frame with its time, assembled by ffmpeg).
   Drawn in the page by the recording browser only (bypassCSP): nothing of this is part of the platform. */
"use strict";

const fs = require("fs");
const path = require("path");

const CSS = `
#gi-ov { position: fixed; inset: 0; z-index: 2147483000; pointer-events: none; font-family: "Inter", "Segoe UI", system-ui, sans-serif; }
#gi-cap { position: absolute; left: 50%; bottom: 26px; transform: translate(-50%, 140%); max-width: 1180px; width: max-content;
  display: flex; align-items: center; gap: 16px; padding: 14px 24px 14px 14px; border-radius: 16px; background: rgba(16, 32, 47, .94);
  color: #f4f7fa; box-shadow: 0 12px 34px rgba(0,0,0,.28); transition: transform .45s cubic-bezier(.34,1.56,.64,1), opacity .3s; opacity: 0; }
#gi-cap.on { transform: translate(-50%, 0); opacity: 1; }
#gi-cap b { flex: none; padding: 7px 12px; border-radius: 10px; background: #ffd23f; color: #26323f; font: 800 15px/1 "Inter", "Segoe UI", sans-serif;
  letter-spacing: .01em; white-space: nowrap; }
#gi-cap span { font-size: 21px; line-height: 1.35; font-weight: 500; }
#gi-cur { position: absolute; left: 0; top: 0; width: 30px; height: 30px; transform: translate(-100px, -100px);
  transition: transform .7s cubic-bezier(.45,.05,.25,1); filter: drop-shadow(1px 2px 2px rgba(0,0,0,.35)); }
#gi-ring { position: absolute; width: 46px; height: 46px; margin: -23px 0 0 -23px; border-radius: 50%; border: 3px solid #e0602f; opacity: 0; }
#gi-ring.go { animation: gi-ring .55s ease-out; }
@keyframes gi-ring { from { transform: scale(.3); opacity: .95; } to { transform: scale(1.5); opacity: 0; } }
#gi-hl { position: absolute; border: 3px solid #ffd23f; border-radius: 12px; box-shadow: 0 0 0 9999px rgba(16,32,47,.28);
  opacity: 0; transition: all .45s ease; }
#gi-hl.on { opacity: 1; }
#gi-card { position: absolute; inset: 0; opacity: 0; transition: opacity .6s ease; background: #fcfbf7;
  background-image: linear-gradient(rgba(12,102,228,.06) 1px, transparent 1px), linear-gradient(90deg, rgba(12,102,228,.06) 1px, transparent 1px);
  background-size: 26px 26px; display: grid; place-items: center; color: #26323f; }
#gi-card.on { opacity: 1; }
#gi-card.on ~ #gi-cur, #gi-card.on ~ #gi-cap { opacity: 0 !important; }
.new-tag { display: none !important; }
.temp-password { filter: blur(6px); }
`;

const CURSOR = '<svg viewBox="0 0 24 24" width="30" height="30"><path d="M4 2 L4 20 L9 15.5 L12.5 23 L15.6 21.6 L12.2 14.2 L19 14 Z" '
  + 'fill="#ffffff" stroke="#16222d" stroke-width="1.6" stroke-linejoin="round"/></svg>';

class Recorder {
  constructor(page, outDir) {
    this.page = page;
    this.dir = path.join(outDir, "frames");
    fs.rmSync(this.dir, { recursive: true, force: true });
    fs.mkdirSync(this.dir, { recursive: true });
    this.frames = [];
    this.cursor = { x: 720, y: 420 };
    this.caption = null;
    this.setVoice(null);
  }

  async start() {
    this.cdp = await this.page.context().newCDPSession(this.page);
    this.cdp.on("Page.screencastFrame", async (ev) => {
      const file = path.join(this.dir, String(this.frames.length).padStart(6, "0") + ".jpg");
      fs.writeFileSync(file, Buffer.from(ev.data, "base64"));
      this.frames.push({ file, t: ev.metadata.timestamp, w: Date.now() });
      try { await this.cdp.send("Page.screencastFrameAck", { sessionId: ev.sessionId }); } catch (e) { /* closing */ }
    });
    await this.cdp.send("Page.startScreencast", { format: "jpeg", quality: 90, maxWidth: 1920, maxHeight: 1080, everyNthFrame: 1 });
  }

  async stop() {
    await this.wait(400);
    const end = Date.now();
    await this.cdp.send("Page.stopScreencast");
    // the screencast sends a frame only when the screen changes: a wall-clock time becomes a frame time by the smallest delay seen
    const lag = this.frames.reduce((m, f) => Math.min(m, f.w / 1000 - f.t), Infinity);
    const at = (wall) => wall / 1000 - lag;
    const list = [];
    this.frames.forEach((f, i) => {  // the last frame lasts until the end: a still card at the end is not cut short
      const next = this.frames[i + 1] ? this.frames[i + 1].t : Math.max(f.t + 1.5, at(end));
      list.push("file '" + f.file + "'", "duration " + Math.max(0.001, next - f.t).toFixed(4));
    });
    if (this.frames.length) list.push("file '" + this.frames[this.frames.length - 1].file + "'");
    const folder = path.dirname(this.dir);
    fs.writeFileSync(path.join(folder, "frames.txt"), list.join("\n") + "\n");
    if (this.voice && this.frames.length) {  // where each beat of the voice-over starts, in seconds of the video (narrate.py mix)
      const t0 = this.frames[0].t;
      fs.writeFileSync(path.join(folder, "marks.json"), JSON.stringify(this.marks.map(([key, wall]) => [key, +(at(wall) - t0).toFixed(3)]), null, 1));
    }
    return this.frames.length;
  }

  /* ---------- voice-over (narrate.py): each beat stays on screen until its voice has finished ---------- */
  setVoice(beats) {  // { key: { dur: seconds, ... } } from narrate.py synth; null: no voice-over
    this.voice = beats || null;
    this.marks = [];
    this.busy = 0;
  }

  async mark(key) {  // a beat starts: the previous one is first heard to its end
    if (!this.voice || !this.voice[key]) return;
    await this.until();
    const now = Date.now();
    this.marks.push([key, now]);
    this.busy = now + this.voice[key].dur * 1000 + 450;
  }

  async until() {
    const left = this.voice ? this.busy - Date.now() : 0;
    if (left > 0) await this.wait(left);
  }

  wait(ms) { return new Promise((r) => setTimeout(r, ms)); }

  async overlay() {  // after every full load: the layer, then the caption and the cursor where they were
    await this.page.evaluate(([css, cursor]) => {
      if (document.getElementById("gi-ov")) return;
      const style = document.createElement("style");
      style.textContent = css;
      document.head.appendChild(style);
      const ov = document.createElement("div");
      ov.id = "gi-ov";
      ov.className = "xref-skip";  // the platform neither links nor translates the recorder's layer
      ov.setAttribute("data-no-i18n", "");
      ov.innerHTML = '<div id="gi-hl"></div><div id="gi-card"></div><div id="gi-cap"><b></b><span></span></div><div id="gi-ring"></div>'
        + '<div id="gi-cur">' + cursor + "</div>";
      document.body.appendChild(ov);
    }, [CSS, CURSOR]);
    await this.place(this.cursor.x, this.cursor.y, true);
    if (this.caption) await this.say(this.caption[0], this.caption[1], true);
  }

  async place(x, y, instant) {
    this.cursor = { x, y };
    await this.page.evaluate(([x, y, instant]) => {
      const c = document.getElementById("gi-cur");
      if (!c) return;
      if (instant) c.style.transition = "none";
      c.style.transform = "translate(" + (x - 4) + "px," + (y - 2) + "px)";
      if (instant) { c.getBoundingClientRect(); c.style.transition = ""; }
    }, [x, y, !!instant]);
  }

  async say(badge, text, instant) {  // the caption bar; null hides it (once the voice of its beat has finished)
    if (!text && !instant) await this.until();
    this.caption = text ? [badge, text] : null;
    await this.page.evaluate(([badge, text, instant]) => {
      const cap = document.getElementById("gi-cap");
      if (!cap) return;
      if (!text) { cap.classList.remove("on"); return; }
      const swap = () => { cap.querySelector("b").textContent = badge; cap.querySelector("span").textContent = text; cap.classList.add("on"); };
      if (instant || !cap.classList.contains("on")) { swap(); return; }
      cap.classList.remove("on");
      setTimeout(swap, 320);
    }, [badge, text, !!instant]);
    if (!instant) await this.wait(450);
  }

  async box(locator) {
    await locator.scrollIntoViewIfNeeded();
    const b = await locator.boundingBox();
    if (!b) throw new Error("no box for " + locator);
    return b;
  }

  async point(locator, ms = 750) {
    const b = await this.box(locator);
    await this.place(b.x + Math.min(b.width / 2, 60), b.y + b.height / 2);
    await this.wait(ms);
    return b;
  }

  async click(locator, after = 700) {
    const b = await this.point(locator);
    await this.page.evaluate(([x, y]) => {
      const r = document.getElementById("gi-ring");
      r.style.left = x + "px"; r.style.top = y + "px";
      r.classList.remove("go"); r.getBoundingClientRect(); r.classList.add("go");
    }, [b.x + Math.min(b.width / 2, 60), b.y + b.height / 2]);
    await locator.click();
    await this.page.mouse.move(1439, 470);  // the real pointer leaves: no hover left behind on the screen
    await this.wait(after);
  }

  async highlight(locator, ms = 1800) {
    const b = locator ? await this.box(locator) : null;
    await this.page.evaluate((b) => {
      const h = document.getElementById("gi-hl");
      if (!b) { h.classList.remove("on"); return; }
      Object.assign(h.style, { left: (b.x - 8) + "px", top: (b.y - 8) + "px", width: (b.width + 16) + "px", height: (b.height + 16) + "px" });
      h.classList.add("on");
    }, b);
    if (b) { await this.wait(ms); await this.highlight(null, 0); }
  }

  async card(html, ms) {  // a full-screen title card over the platform, faded in and out
    await this.page.evaluate((html) => {
      const c = document.getElementById("gi-card");
      c.innerHTML = html;
      c.getBoundingClientRect();
      c.classList.add("on");
    }, html);
    await this.wait(ms);
    await this.until();
    await this.page.evaluate(() => document.getElementById("gi-card").classList.remove("on"));
    await this.wait(650);
  }

  async cardOn(html) {
    await this.page.evaluate((html) => { const c = document.getElementById("gi-card"); c.innerHTML = html; c.classList.add("on"); }, html);
  }

  async scroll(y, ms = 1200) {  // an even glide of the page to `y` (or by `y` when it is a string like "+400")
    await this.page.evaluate(([y, ms]) => new Promise((done) => {
      const s = document.scrollingElement;
      const from = s.scrollTop;
      const to = typeof y === "string" ? from + parseFloat(y) : y;
      const t0 = performance.now();
      const step = (now) => {
        const k = Math.min(1, (now - t0) / ms);
        s.scrollTop = from + (to - from) * (k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2);
        if (k < 1) requestAnimationFrame(step); else done();
      };
      requestAnimationFrame(step);
    }), [y, ms]);
    await this.wait(250);
  }

  async shot(file) {  // a still for the PDF and the slides, without the recorder's layer
    await this.page.evaluate(() => { const o = document.getElementById("gi-ov"); if (o) o.style.display = "none"; });  // not visibility: a transition would keep it
    await this.page.screenshot(file.endsWith(".jpg") ? { path: file, quality: 84 } : { path: file });
    await this.page.evaluate(() => { const o = document.getElementById("gi-ov"); if (o) o.style.display = ""; });
  }
}

module.exports = { Recorder };

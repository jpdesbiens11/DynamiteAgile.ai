/* Guide Co-Intelligence (tools/guide_ia): the title cards of the video, in the look of the website (paper, grid, highlighters,
   the DynamiteAgile word mark). Each function returns the HTML of one card; the texts come from video_text.json. */
"use strict";

const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

const STYLE = `<style>
.gc { width: 1240px; text-align: left; }
.gc-logo { display: flex; align-items: center; gap: 14px; font: 800 34px/1 "DA Logo", sans-serif; }
.gc-logo .d { color: #e0602f; } .gc-logo .a { color: #0e8a8a; }
.gc-logo svg { width: 46px; height: 46px; }
.gc-kick { margin-top: 42px; font: 700 21px/1.3 "Inter", "Segoe UI", system-ui, sans-serif; color: #44546f; letter-spacing: .02em; }
.gc h1 { margin: 14px 0 0; font: 800 74px/1.1 "Inter", "Inter", "Segoe UI", system-ui, sans-serif; color: #26323f; letter-spacing: -.01em; }
.gc .hl { background: linear-gradient(transparent 55%, rgba(255,210,63,.8) 55% 92%, transparent 92%); padding: 0 .1em; }
.gc .hlo { background: linear-gradient(transparent 55%, rgba(255,138,61,.55) 55% 92%, transparent 92%); padding: 0 .1em; }
.gc-sub { margin-top: 26px; font: 500 32px/1.35 "Inter", "Segoe UI", system-ui, sans-serif; color: #26323f; }
.gc-note { margin-top: 34px; display: inline-block; padding: 10px 18px; border: 2.5px solid #26323f; border-radius: 255px 15px 225px 15px / 15px 225px 15px 255px;
  font: 600 20px/1.3 "Inter", "Segoe UI", system-ui, sans-serif; background: #fff; box-shadow: 4px 4px 0 rgba(38,50,63,.14); }
.gc h2 { margin: 0 0 34px; font: 800 52px/1.12 "Inter", "Inter", "Segoe UI", system-ui, sans-serif; letter-spacing: -.01em; }
.gl { display: grid; grid-template-columns: repeat(6, 1fr); gap: 14px; position: relative; }
.gl div { position: relative; padding: 22px 14px 18px; border: 2.5px solid #26323f; border-radius: 14px 22px 12px 20px / 20px 12px 22px 14px;
  background: #fff; box-shadow: 4px 4px 0 rgba(38,50,63,.14); text-align: center; opacity: 0; transform: translateY(14px);
  animation: gc-in .5s cubic-bezier(.34,1.56,.64,1) forwards; }
.gl i { display: block; width: 44px; height: 44px; margin: -44px auto 10px; border-radius: 50%; border: 2.5px solid #26323f;
  font: 800 21px/39px "Inter", "Inter", "Segoe UI", system-ui, sans-serif; font-style: normal; }
.gl b { display: block; font: 800 23px/1.15 "Inter", "Segoe UI", system-ui, sans-serif; } .gl small { display: block; margin-top: 8px; font: 500 17px/1.3 "Inter", "Segoe UI", system-ui, sans-serif; color: #44546f; }
.gl-back { margin-top: 26px; height: 46px; border: 3px dashed #e0602f; border-top: none; border-radius: 0 0 26px 26px; margin-left: 33.3%; margin-right: 0; position: relative; }
.gl-back::before { content: "↺"; position: absolute; left: -16px; top: -26px; font: 800 34px/1 sans-serif; color: #e0602f; }
.gc-foot { margin-top: 30px; font: 600 26px/1.35 "Inter", "Segoe UI", system-ui, sans-serif; }
.gchat { display: grid; gap: 18px; }
.gchat p { margin: 0; max-width: 980px; padding: 18px 24px; border-radius: 18px; font: 500 27px/1.4 "Inter", "Segoe UI", system-ui, sans-serif; opacity: 0;
  animation: gc-in .5s ease forwards; }
.gchat .you { justify-self: end; background: #0e8a8a; color: #fff; }
.gchat .ai { background: #fff; border: 2.5px solid #26323f; box-shadow: 4px 4px 0 rgba(38,50,63,.14); }
.gchat .who { display: block; margin-bottom: 4px; font: 800 15px/1 "Inter", "Inter", "Segoe UI", system-ui, sans-serif; opacity: .75; letter-spacing: .06em; text-transform: uppercase; }
.grev { margin: 0; padding: 0; list-style: none; display: grid; gap: 16px; }
.grev li { padding: 16px 22px 16px 64px; position: relative; background: #fff; border: 2.5px solid #26323f; border-radius: 14px 22px 12px 20px / 20px 12px 22px 14px;
  font: 600 29px/1.3 "Inter", "Segoe UI", system-ui, sans-serif; opacity: 0; animation: gc-in .5s ease forwards; }
.grev li::before { content: "✓"; position: absolute; left: 20px; top: 13px; font: 800 32px/1 sans-serif; color: #2d7a52; }
.gc-pass { display: inline-block; padding: 12px 22px; border-radius: 14px; background: #ffd23f; font: 800 28px/1 "Inter", "Inter", "Segoe UI", system-ui, sans-serif; }
.gc-pass + h1 { margin-top: 26px; }
@keyframes gc-in { to { opacity: 1; transform: none; } }
</style>`;

const MARK = '<svg viewBox="0 0 32 32"><rect x="3" y="3" width="26" height="26" rx="4" fill="#ffd23f" stroke="#26323f" stroke-width="2"/>'
  + '<path d="M18 6 L11 17 H16 L14 26 L22 14 H17 Z" fill="#26323f" stroke="#26323f" stroke-width="1.5" stroke-linejoin="round"/></svg>';
const LOGO = '<div class="gc-logo">' + MARK + '<span><span class="d">Dynamite</span><span class="a">Agile</span></span></div>';
const COLORS = ["#ffd23f", "#ff8a3d", "#3ec6e0", "#5fd08a", "#9b7bff", "#ff6f91"];

function title(t) {
  return STYLE + '<div class="gc">' + LOGO + '<div class="gc-kick">' + esc(t.kicker) + "</div><h1>" + esc(t.h1)
    + '<br><span class="hl">' + esc(t.hl) + '</span></h1><div class="gc-sub">' + esc(t.sub) + '</div><div class="gc-note">'
    + esc(t.note) + "</div></div>";
}

function loop(t) {
  const cells = t.steps.map((s, i) => '<div style="animation-delay:' + (0.25 + i * 0.32).toFixed(2) + 's"><i style="background:' + COLORS[i]
    + '">' + i + "</i><b>" + esc(s) + "</b><small>" + esc(t.notes[i]) + "</small></div>").join("");
  return STYLE + '<div class="gc">' + LOGO + '<h2 style="margin-top:46px">' + esc(t.title) + '</h2><div class="gl">' + cells
    + '</div><div class="gl-back"></div><div class="gc-foot">' + esc(t.foot) + "</div></div>";
}

function chat(t, lines) {  // lines: [["you"|"ai", text], ...]
  const bubbles = lines.map(([who, text], i) => '<p class="' + who + '" style="animation-delay:' + (0.3 + i * 0.9).toFixed(1) + 's"><span class="who">'
    + esc(who === "ai" ? t.label : t.you) + "</span>" + esc(text) + "</p>").join("");
  return STYLE + '<div class="gc">' + LOGO + '<div class="gchat" style="margin-top:46px">' + bubbles + "</div></div>";
}

function pass(label, sub) {
  return STYLE + '<div class="gc">' + LOGO + '<div style="margin-top:60px"><span class="gc-pass">' + esc(label.split(" · ")[0])
    + "</span><h1>" + esc(label.split(" · ")[1] || "") + '</h1><div class="gc-sub">' + esc(sub || "") + "</div></div></div>";
}

function review(t) {
  const items = t.items.map((s, i) => '<li style="animation-delay:' + (0.3 + i * 0.45).toFixed(2) + 's">' + esc(s) + "</li>").join("");
  return STYLE + '<div class="gc">' + LOGO + '<h2 style="margin-top:46px"><span class="hlo">' + esc(t.title) + '</span></h2><ul class="grev">'
    + items + "</ul></div>";
}

function end(t) {
  return STYLE + '<div class="gc" style="text-align:center">' + '<div style="display:flex;justify-content:center">' + LOGO + "</div>"
    + '<h1 style="margin-top:40px"><span class="hl">' + esc(t.h1) + '</span></h1><div class="gc-sub">' + esc(t.sub)
    + '</div><div class="gc-note">' + esc(t.foot) + "</div></div>";
}

module.exports = { title, loop, chat, pass, review, end };

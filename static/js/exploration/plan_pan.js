/* Exploration (0.60.138, D-O-151): moving in the Gantt box.
   - The pan bar sits at the top of the time part, in the frozen header: it stays in view when the list goes down.
     A wide thumb to drag, a click on the track to jump, ◀ ▶, « Aujourd'hui », and − / + to zoom (Ctrl + wheel too):
     with « Tout le plan » nothing can move sideways, so ◀ ▶ are greyed and + says how to zoom.
   - The box is as tall as the window under the top bar; the wheel first brings the whole box into view (the page
     scrolls), then goes down the list; at the end of the list the page does not move any more (JP: « lock the 2
     vertical sliders »). Up: the list first, then the page. Shift + wheel, or a drag of the timeline, pans the time.
   - « Plein écran » (Esc): the box takes the whole window. */
(function () {
  "use strict";

  const { el } = DA;
  const EX = DA.exploration;
  const G = EX.gantt;

  /* opts: r, scale, leftW, onZoom(factor, clientX). Returns {node, sync}. */
  function panBar(scroll, opts) {
    const { r, scale, leftW } = opts;
    const thumb = el("div", { class: "ex-pan-thumb", role: "slider", tabindex: "0", "aria-label": "Faire défiler le temps",
      "aria-valuemin": "0", "aria-valuemax": "100", "aria-valuenow": "0" });
    const today = el("div", { class: "ex-pan-today", title: "Aujourd'hui" });
    const finish = el("div", { class: "ex-pan-finish", title: "Fin prévue" });
    const track = el("div", { class: "ex-pan-track", title: "Glisser pour parcourir le temps ; les tasks restent en place" },
      today, finish, thumb);
    const visible = () => Math.max(1, scroll.clientWidth - leftW);
    const step = (k) => scroll.scrollBy({ left: k * Math.max(80, visible() * 0.7), behavior: "smooth" });
    const toToday = () => scroll.scrollTo({ left: Math.max(0, G.x(r, scale, r.today) - visible() / 3), behavior: "smooth" });
    const btn = (label, title, onclick, cls) => el("button", { type: "button", class: "btn btn-small ex-pan-btn" + (cls ? " " + cls : ""),
      title, "aria-label": title, onclick }, label);
    const earlier = btn("◀", "Plus tôt", () => step(-1));
    const later = btn("▶", "Plus tard", () => step(1));
    const center = () => scroll.getBoundingClientRect().left + leftW + visible() / 2;
    const zoomIn = btn("+", "Zoomer (Ctrl + molette)", () => opts.onZoom(1.5, center()), "ex-zoom");
    const zoomOut = btn("−", "Dézoomer (Ctrl + molette)", () => opts.onZoom(1 / 1.5, center()), "ex-zoom");
    const hint = el("span", { class: "ex-pan-hint muted" }, "Tout le plan est visible : + pour zoomer et faire défiler");
    const node = el("div", { class: "ex-pan", "data-new": "0.60.138-pan-zoom" },
      zoomOut, zoomIn, earlier, track, hint, later, btn("Aujourd'hui", "Aller à aujourd'hui", toToday, "ex-pan-today-btn"));
    function sync() {
      node.style.left = leftW + "px";  // sticky: just right of the frozen task columns
      node.style.width = Math.max(240, visible() - 2) + "px";
      const max = Math.max(0, scroll.scrollWidth - scroll.clientWidth);
      const idle = max < 2;
      node.classList.toggle("ex-pan-idle", idle);
      earlier.disabled = later.disabled = idle;
      const tw = track.clientWidth, all = G.width(r, scale);
      thumb.style.width = (idle ? tw : Math.max(28, tw * Math.min(all, visible()) / all)) + "px";
      thumb.style.left = (max ? (tw - thumb.offsetWidth) * scroll.scrollLeft / max : 0) + "px";
      thumb.setAttribute("aria-valuenow", String(max ? Math.round(100 * scroll.scrollLeft / max) : 0));
      const at = (date) => (date ? Math.min(tw - 2, tw * G.x(r, scale, date) / all) + "px" : "-9px");
      today.style.left = at(r.today >= r.first && r.today <= r.last ? r.today : null);
      finish.style.left = at(r.finish);
    }
    let drag = null;
    thumb.addEventListener("pointerdown", (ev) => {
      drag = { x: ev.clientX, left: scroll.scrollLeft }; thumb.setPointerCapture(ev.pointerId); ev.preventDefault();
    });
    thumb.addEventListener("pointermove", (ev) => {
      if (!drag) return;
      const tw = track.clientWidth - thumb.offsetWidth, max = scroll.scrollWidth - scroll.clientWidth;
      if (tw > 0) scroll.scrollLeft = drag.left + (ev.clientX - drag.x) * max / tw;
    });
    thumb.addEventListener("pointerup", () => { drag = null; });
    thumb.addEventListener("keydown", (ev) => {
      if (ev.key === "ArrowLeft" || ev.key === "ArrowRight") { ev.preventDefault(); step(ev.key === "ArrowLeft" ? -0.5 : 0.5); }
      if (ev.key === "Home") scroll.scrollLeft = 0;
      if (ev.key === "End") scroll.scrollLeft = scroll.scrollWidth;
    });
    track.addEventListener("pointerdown", (ev) => {
      if (ev.target !== track) return;
      const b = track.getBoundingClientRect();
      const max = scroll.scrollWidth - scroll.clientWidth;
      scroll.scrollTo({ left: max * (ev.clientX - b.left - thumb.offsetWidth / 2) / Math.max(1, b.width - thumb.offsetWidth), behavior: "smooth" });
    });
    scroll.addEventListener("scroll", sync, { passive: true });
    wire(scroll, opts);
    return { node, sync };
  }

  /* The box under the top bar, as tall as the window (or the rest of the window in « Plein écran »). */
  function fitHeight(scroll) {
    const full = scroll.closest(".ex-full");
    const bar = document.querySelector(".topbar");
    const top = full ? scroll.getBoundingClientRect().top : (bar ? bar.getBoundingClientRect().height : 0) + 12;
    scroll.style.height = Math.max(300, Math.floor(window.innerHeight - top - (full ? 10 : 14))) + "px";
  }

  /* The scrolling parent of the page (the document, or a main area that scrolls). */
  function pageScroller(node) {
    for (let p = node.parentElement; p && p !== document.body; p = p.parentElement) {
      const o = getComputedStyle(p).overflowY;
      if ((o === "auto" || o === "scroll") && p.scrollHeight > p.clientHeight + 1) return p;
    }
    return document.scrollingElement || document.documentElement;
  }

  let grab = null, justDragged = false;
  window.addEventListener("pointermove", (ev) => {
    if (!grab) return;
    if (Math.abs(ev.clientX - grab.x) > 4 || Math.abs(ev.clientY - grab.y) > 4) { grab.moved = true; grab.scroll.classList.add("ex-grabbing"); }
    if (grab.moved) { grab.scroll.scrollLeft = grab.left - (ev.clientX - grab.x); grab.scroll.scrollTop = grab.top - (ev.clientY - grab.y); }
  });
  window.addEventListener("pointerup", () => {
    if (grab) { grab.scroll.classList.remove("ex-grabbing"); justDragged = grab.moved; setTimeout(() => { justDragged = false; }, 0); }
    grab = null;
  });

  function wire(scroll, opts) {
    scroll.addEventListener("pointerdown", (ev) => {  // drag the timeline (both ways) with the mouse
      if (ev.pointerType !== "mouse" || ev.button !== 0 || !ev.target.closest("td.ex-gantt-cell")) return;
      grab = { scroll, x: ev.clientX, y: ev.clientY, left: scroll.scrollLeft, top: scroll.scrollTop, moved: false };
    });
    scroll.addEventListener("wheel", (ev) => {
      if (ev.ctrlKey) {  // zoom around the pointer
        ev.preventDefault();
        opts.onZoom(ev.deltaY < 0 ? 1.25 : 0.8, ev.clientX);
        return;
      }
      if (ev.shiftKey || ev.deltaY <= 0 || scroll.closest(".ex-full")) return;
      const below = scroll.getBoundingClientRect().bottom - window.innerHeight;
      const page = pageScroller(scroll);
      if (below > 1 && page.scrollTop + page.clientHeight < page.scrollHeight - 1) {  // first, the whole box into view
        ev.preventDefault();
        page.scrollBy({ top: Math.min(ev.deltaY * (ev.deltaMode === 1 ? 16 : 1), below + 2) });
      } else if (below <= 1 && scroll.scrollTop >= scroll.scrollHeight - scroll.clientHeight - 1) {
        ev.preventDefault();  // end of the list: the two scroll bars stay locked, the frozen header stays in view
      }
    }, { passive: false });
  }

  /* « Plein écran » of the plan page (D-O-151): only the Gantt -- no top bar, no side menu, no browser bar (the screen's
     full screen, Fullscreen API, on the whole document so that dialogs and pickers still show). Esc or the button leaves.
     `alone`: the Gantt window (#/exploration/KEY/full) -- always full; the button opens the plan in this window. */
  function fullscreen(page, button, redraw, alone) {
    const isOn = () => page.classList.contains("ex-full");
    const label = () => { button.textContent = isOn() ? "✕ Quitter le plein écran" : "⛶ Plein écran"; };
    const key = (ev) => { if (ev.key === "Escape" && !document.querySelector(".modal-backdrop, .ex-pop")) toggle(false); };
    const screenOn = () => !!document.fullscreenElement;
    function toggle(on) {
      if (!on && alone) { location.hash = location.hash.replace(/\/full$/, "/plan"); return; }
      page.classList.toggle("ex-full", on);
      document.documentElement.classList.toggle("ex-full-doc", on);
      if (on) document.addEventListener("keydown", key); else document.removeEventListener("keydown", key);
      try {
        if (on && !screenOn() && document.documentElement.requestFullscreen) document.documentElement.requestFullscreen().catch(() => {});
        if (!on && screenOn() && document.exitFullscreen) document.exitFullscreen().catch(() => {});
      } catch (e) { /* the window-filling view stays */ }
      label();
      redraw();
    }
    const change = () => { if (!screenOn() && isOn() && !alone) toggle(false); };  // Esc handled by the browser
    document.addEventListener("fullscreenchange", change);
    button.addEventListener("click", () => toggle(!isOn()));
    window.addEventListener("hashchange", () => {
      document.removeEventListener("keydown", key);
      document.removeEventListener("fullscreenchange", change);
      document.documentElement.classList.remove("ex-full-doc");
    }, { once: true });
    if (alone) {
      page.classList.add("ex-full");
      document.documentElement.classList.add("ex-full-doc");
    }
    label();
  }

  /* The Gantt alone in its own window (a second screen in a meeting). */
  function openWindow(key) {
    const url = location.pathname + location.search + "#/exploration/" + key + "/full";
    const w = Math.min(screen.availWidth || 1600, 1800), h = Math.min(screen.availHeight || 900, 1000);
    window.open(url, "dynamite-gantt-" + key, "popup=yes,width=" + w + ",height=" + h);
  }

  EX.pan = { panBar, fitHeight, fullscreen, openWindow, dragged: () => justDragged };
})();

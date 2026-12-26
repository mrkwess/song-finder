/* Gestures: recognizes touch and mouse gestures on list rows and hands each one to a named action.
   It knows nothing about songs or shows. A page picks a profile, says which rows take gestures, what kind of row
   each is, and what each intent does. Profiles follow the conventions of phone apps everywhere (notion 34);
   anything else is a tweak the page writes down (o.gestures).

   PROFILES (Dec 14). A profile says what each gesture MEANS (an intent: "remove", "drag", "next"…) and how it feels
   (hold time, swipe distance, flick speed). A page says what each intent DOES on its rows. One engine, many profiles,
   never a copy of the engine (notion 58). The precedent is an editor's keymap profiles: the same keys and engine,
   a different mapping per context. Custom profiles later are just more entries here, or stored ones.
     Gestures.attach({ profile:"construct", gestures:{ swipeRight:"star" } (the page's own tweaks), item, kind, enabled, drag, store,
       actions:{ intent:{ label, tone, run } | intent:{ kind:{ label, tone, run }, … } } })
     o.store (a localStorage key) can hold { gesture: intent } overrides laid on the profile: a settings screen's hook.

   Gestures.attach(o) → { detach(), map, profile }
     o.item        CSS selector for rows that take gestures, e.g. "[data-drag]".
     o.enabled()   false turns everything off for the moment (e.g. while the page is in select mode).
     o.kind(row)   the row's kind, e.g. "song", "empty", "staged", when an intent does different things per kind.
     o.profile     a key into Gestures.PROFILES ("construct" if left out). o.gestures: the page's tweaks, { gesture: intent or null }.
     o.store       a localStorage key holding { gesture: intent } overrides, laid on top: a settings screen's hook. Nothing writes it yet.
     o.actions     { intent: { label(row) → text shown under a swipe, tone:"go"|"bad", run(row) } }, or { intent: { kind: {…} } }.
                   "drag" is the one intent that isn't an action: it uses o.drag.
     o.drag        what "drag" means on this page: { aim(row, x, y) → target or null (and draw where it would land),
                   clear() (remove those marks), drop(row, target) }.
     o.holdMs      hold time before a row lifts (the profile's, 350). o.swipeAt: share of the row's width a swipe must pass (0.4).
     o.flick       a fast flick completes a swipe short of swipeAt, as in Gmail: { speed: px/ms at release (0.3, i.e. 300 px/s;
                   Android's own escape velocity is lower, 120 dp/s), min: share of the row's width it must still cover (0.1) }. Measured over the last 100 ms of the move.
     o.edge        px at each side of the screen left to the phone's own Back gesture (24).
     o.edges()     where the drag's edge-scroll zones are: { top, bottom, stop } in px from the top of the screen
                   (default 70 and innerHeight − 110). Past bottom the page scrolls down, unless the finger is past stop
                   (e.g. over a bottom sheet: dropping there, not scrolling).
     swipeUp / swipeDown  vertical swipes, for items that map them (e.g. a bottom sheet's header): past the touch slop,
                   a mostly vertical move is the swipe, run on release. Those items get touch-action: none (no page scroll
                   from them; with o.pan "x" they keep pan-x, so the strip still scrolls); every other item keeps pan-y.
                   An action for one may also give ok(row) → false where it doesn't apply, min (px the finger must
                   travel, else nothing happens) and follow(row) → elements that move with the finger meanwhile.
     o.pan         "x" for items in a strip that scrolls sideways (a row of tabs): they get touch-action: pan-x, so the strip
                   still scrolls under a finger, and a hold still lifts them. Default "y" (list rows). Dec 15.
     o.scrollIn    true (or a function returning true for the moment, for a page that switches layouts): while dragging, the edge-scroll moves the scroll box under the finger (a column's list) instead of
                   the page: within 44 px of its top or bottom edge, faster nearer the edge. For pages that never scroll
                   themselves (the worktable, notion 65). Dec 15.
     o.holdOn      a selector for buttons inside a row that may still start a hold (e.g. a box header's fold button, which
                   is most of the header): a tap on them still works, a hold lifts the row.

   How a touch is read (the same rules the set builder has used since Dec 13):
     moves more than 10 px, more sideways than up/down, not from the edges      → swipe, if that direction is mapped
     moves more than 10 px, more up/down than sideways                          → the page scrolls; nothing happens here
     (Android's list-swipe rule: past the touch slop, the bigger direction wins. Rows are touch-action: pan-y, so Chrome
     only ever takes vertical moves for scrolling and a sideways move is never claimed by the browser first. Found with
     ?trace on Yes's phone, Dec 13: a swipe lost to Chrome's scroll after the first move.)
     stays still for holdMs, if hold or holdMove is mapped for the row          → the row lifts (a short buzz):
        then moves                                                              → holdMove (usually "drag")
        then lets go without moving                                             → hold, if mapped; otherwise nothing
     a plain tap is left alone: the page's own click handlers do it. After any gesture, the click that follows is eaten.
   Mouse: press-and-hold then move drags, like touch; swipes are touch only. Buttons inside a row (the dots, ✕) can start
   a swipe but not a hold, so tapping them still works.
   Desktop keys (Delete, Esc) aren't handled here yet. */
(function(){
"use strict";
// gesture → intent, plus feel. construct: building something (the set builder): rows swipe away, hold to drag.
const PROFILES = {
  construct:{ gestures:{ swipeLeft:"remove", swipeRight:null, hold:null, holdMove:"drag" },
    feel:{ holdMs:350, swipeAt:0.4, edge:24, flick:{ speed:0.3, min:0.1 } } } };
const lsGet = k => { try { return JSON.parse(localStorage.getItem(k) || "null"); } catch { return null; } };

function attach(o){
  // rows scroll vertically only: the browser never claims a sideways move, so it stays ours to read
  const css = document.createElement("style");
  const prof = PROFILES[o.profile || "construct"], F = prof.feel;
  const holdMs = o.holdMs || F.holdMs || 350, swipeAt = o.swipeAt || F.swipeAt || 0.4, edge = o.edge ?? F.edge ?? 24, flick = { speed:0.3, min:0.1, ...F.flick, ...o.flick };
  const over = o.store ? lsGet(o.store) || {} : {}, map = {};
  // what an intent does on this row: one action for every kind, or one per kind
  const act = (row, a) => { const x = o.actions[a]; return !x ? null : x.run ? x : o.kind ? x[o.kind(row)] || null : null; };
  Object.assign(map, prof.gestures, o.gestures, over);   // profile, then the page's tweaks, then stored overrides ({ gesture: intent })
  // rows scroll vertically only (pan-y), unless they take vertical swipes themselves
  css.textContent = o.item + "{touch-action:" + (o.pan === "x" ? "pan-x" : map.swipeUp || map.swipeDown ? "none" : "pan-y") + "}"; document.head.append(css);
  const want = (row, g) => { const a = map[g]; return !a ? null : a === "drag" ? (o.drag ? a : null) : act(row, a) && (!act(row, a).ok || act(row, a).ok(row)) ? a : null; };
  // a vertical swipe in progress: its elements follow the finger in its direction, and fade once far enough to count
  function vsMove(dy){ const v = S.vs; v.dy = v.up ? Math.min(0, dy) : Math.max(0, dy);
    for (const n of v.els){ n.style.transform = `translateY(${v.dy}px)`; n.style.opacity = Math.abs(v.dy) > (v.act.min || 0) ? ".35" : ""; } }
  function vsDone(){ const v = S.vs; if (!v) return null; S.vs = null; for (const n of v.els){ n.style.transform = ""; n.style.opacity = ""; } return v; }

  const S = { vs:null, row:null, sx:0, sy:0, x:0, y:0, touch:false, onBtn:false, t:0, lifted:false, moved:false, ghost:null, dx:0, dy:0, raf:0, target:null, swipe:null, eat:0, lastTouch:0, follow:null };
  const reset = () => { clearTimeout(S.t); S.row = null; };

  // ---- hold and drag
  function lift(){ const r = S.row; if (!r || !r.isConnected) return; if (S.ghost) unlift();   // never two floating copies
    S.lifted = true; S.moved = false;
    const b = r.getBoundingClientRect(); S.dx = S.sx - b.left; S.dy = S.sy - b.top; S.x = S.sx; S.y = S.sy;
    try { navigator.vibrate && navigator.vibrate(15); } catch {}
    if (want(r, "holdMove") === "drag" && o.drag){ const g = r.cloneNode(true); g.classList.add("ghost"); g.style.width = b.width + "px"; document.body.append(g); S.ghost = g;
      r.classList.add("lifted"); document.body.classList.add("dragging"); follow(); cancelAnimationFrame(S.raf); S.raf = requestAnimationFrame(edgeScroll); } }
  function follow(){ if (S.ghost){ S.ghost.style.transform = `translate(${S.x - S.dx}px, ${S.y - S.dy}px)`; aim(); } }
  function aim(){ relink(); o.drag.clear(); S.target = o.drag.aim(S.row, S.x, S.y); }
  // the page redrew mid-drag: pick up the new copy of the lifted row (same data-* values) and mark it lifted again
  function relink(){ const r = S.row; if (!r || r.isConnected) return; const want = JSON.stringify({ ...r.dataset });
    const n = [...document.querySelectorAll(o.item)].find(x => JSON.stringify({ ...x.dataset }) === want); if (n){ S.row = n; if (S.ghost) n.classList.add("lifted"); } }
  // the nearest box under the finger that scrolls vertically (the ghost floats above with pointer-events off)
  function boxAt(x, y){ for (let n = document.elementFromPoint(x, y); n && n !== document.body; n = n.parentElement){
      const st = getComputedStyle(n).overflowY; if ((st === "auto" || st === "scroll") && n.scrollHeight > n.clientHeight + 1) return n; } return null; }
  function edgeScroll(){ if (!S.ghost) return;
    if (typeof o.scrollIn === "function" ? o.scrollIn() : o.scrollIn){ const b = boxAt(S.x, S.y); if (b){ const r = b.getBoundingClientRect(), z = 44, d = S.y < r.top + z ? -(r.top + z - S.y) : S.y > r.bottom - z ? S.y - (r.bottom - z) : 0;
        if (d){ b.scrollTop += Math.max(-18, Math.min(18, d / 2.5 + Math.sign(d))); aim(); } } S.raf = requestAnimationFrame(edgeScroll); return; }
    const E = o.edges ? o.edges() : {}, top = E.top ?? 70, bot = E.bottom ?? innerHeight - 110, stop = E.stop ?? Infinity; let v = 0;
    if (S.y < top) v = -(top - S.y) / 4; else if (S.y > bot && S.y < stop) v = (S.y - bot) / 4;
    if (v){ scrollBy(0, Math.max(-22, Math.min(22, v))); aim(); } S.raf = requestAnimationFrame(edgeScroll); }
  function unlift(){ cancelAnimationFrame(S.raf); if (S.ghost){ o.drag.clear(); S.ghost.remove(); S.ghost = null; } S.row && S.row.classList.remove("lifted"); document.body.classList.remove("dragging"); S.lifted = false; }
  function release(){ relink(); const r = S.row, t = S.target, moved = S.moved, hadGhost = !!S.ghost; unlift(); S.eat = Date.now();
    if (!moved){ const a = want(r, "hold"); if (a) act(r, a).run(r); return; }   // held, let go without moving
    if (hadGhost && t) o.drag.drop(r, t); }

  // ---- swipe
  function swipeStart(r, dir){ const a = want(r, dir === "left" ? "swipeLeft" : "swipeRight"); if (!a) return false; const ac = act(r, a), zone = r.parentElement;
    const bg = document.createElement("div"); bg.className = "swipebg " + (ac.tone || "go") + (dir === "right" ? " right" : "");
    bg.textContent = ac.label ? ac.label(r) : a; bg.style.top = r.offsetTop + "px"; bg.style.height = r.offsetHeight + "px";
    zone.classList.add("swipezone"); zone.append(bg); r.classList.add("swiping"); S.swipe = { row:r, bg, dir, act:ac, dx:0, trail:[] }; return true; }
  function swipeTo(dx){ const w = S.swipe, now = performance.now(); w.trail.push([now, dx]); while (w.trail.length > 2 && now - w.trail[0][0] > 100) w.trail.shift();
    w.dx = w.dir === "left" ? Math.min(0, dx) : Math.max(0, dx);
    w.row.style.setProperty("--sx", w.dx + "px"); w.bg.classList.toggle("past", Math.abs(w.dx) > w.row.offsetWidth * swipeAt); }
  function swipeDone(){ const w = S.swipe; if (!w) return; w.row.classList.remove("swiping", "springback"); w.row.style.removeProperty("--sx"); w.bg.remove(); S.swipe = null; }
  // speed at release, in the swipe's direction (px/ms), from the last 100 ms of the move
  function speed(w){ const a = w.trail[0], b = w.trail[w.trail.length - 1]; if (!a || b[0] - a[0] < 8) return 0; const v = (b[1] - a[1]) / (b[0] - a[0]); return w.dir === "left" ? -v : v; }
  function swipeEnd(){ const w = S.swipe, far = Math.abs(w.dx), width = w.row.offsetWidth;
    const go = far > width * swipeAt || (speed(w) >= flick.speed && far > width * flick.min); S.eat = Date.now();
    if (!go){ w.row.classList.add("springback"); w.row.style.setProperty("--sx", "0px"); setTimeout(swipeDone, 180); return; }
    const r = w.row; swipeDone(); w.act.run(r); }

  // ---- reading the pointer
  function start(e, x, y, touch){ if (o.enabled && !o.enabled()) return;
    if (!touch && Date.now() - S.lastTouch < 1000) return;   // mouse events a phone adds after (or during) a touch
    const r = e.target.closest && e.target.closest(o.item); if (!r || e.target.closest("input,select,textarea,a")) return;
    const b = e.target.closest("button"), onBtn = !!b && !(o.holdOn && b.matches(o.holdOn)); if (onBtn && !touch) return;
    S.row = r; S.sx = x; S.sy = y; S.touch = touch; S.onBtn = onBtn; clearTimeout(S.t);
    // a row lifts on hold only if holding does something here; otherwise holding then moving just scrolls the page
    if (!onBtn && (want(r, "hold") || (want(r, "holdMove") === "drag" && o.drag))) S.t = setTimeout(lift, holdMs); }
  function move(e, x, y){
    if (S.lifted){ if (e.cancelable) e.preventDefault(); S.x = x; S.y = y; if (Math.hypot(x - S.sx, y - S.sy) > 10) S.moved = true; follow(); return; }
    if (S.swipe){ if (e.cancelable) e.preventDefault(); swipeTo(x - S.sx); return; }
    if (S.vs){ if (e.cancelable) e.preventDefault(); vsMove(y - S.sy); return; }
    if (!S.row) return; const dx = x - S.sx, dy = y - S.sy;
    if (Math.hypot(dx, dy) <= 10) return;   // inside the touch slop: not decided yet
    if (S.touch && Math.abs(dy) > Math.abs(dx)){ const a = want(S.row, dy < 0 ? "swipeUp" : "swipeDown");   // a vertical swipe, if mapped
      if (a){ clearTimeout(S.t); const ac = act(S.row, a); S.vs = { row:S.row, act:ac, up:dy < 0, dy:0, els:ac.follow ? ac.follow(S.row) : [] }; S.row = null; if (e.cancelable) e.preventDefault(); vsMove(dy); return; } }
    if (S.touch && Math.abs(dx) > Math.abs(dy) && S.sx > edge && S.sx < innerWidth - edge){
      clearTimeout(S.t); const r = S.row; S.row = null; if (swipeStart(r, dx < 0 ? "left" : "right")){ if (e.cancelable) e.preventDefault(); swipeTo(dx); } return; }
    reset(); }
  function end(e){ clearTimeout(S.t); if (S.vs){ if (e.cancelable) e.preventDefault(); const v = vsDone(); S.eat = Date.now(); if (Math.abs(v.dy) > (v.act.min || 0)) v.act.run(v.row); S.row = null; return; } if (S.lifted){ if (e.cancelable) e.preventDefault(); release(); } else if (S.swipe){ if (e.cancelable) e.preventDefault(); swipeEnd(); } S.row = null; }
  function cancel(){ clearTimeout(S.t); vsDone(); if (S.lifted) unlift(); swipeDone(); S.row = null; }

  // A touch's moves and end go to the element it started on, even after the page redraws and removes it (a sync
  // landing mid-drag): a removed element's events never reach document. So each touch is followed on its own target.
  // (Found Dec 14: a floating copy stuck on Yes's phone after a sync redrew the show mid-drag.)
  const tMove = e => { S.lastTouch = Date.now(); move(e, e.touches[0].clientX, e.touches[0].clientY); };
  const tEnd = e => { S.lastTouch = Date.now(); unfollow(); end(e); }, tCancel = () => { unfollow(); cancel(); };
  function unfollow(){ const t = S.follow; if (!t) return; S.follow = null; t.removeEventListener("touchmove", tMove); t.removeEventListener("touchend", tEnd); t.removeEventListener("touchcancel", tCancel); }
  function followTouch(t){ unfollow(); S.follow = t; t.addEventListener("touchmove", tMove, { passive:false }); t.addEventListener("touchend", tEnd, { passive:false }); t.addEventListener("touchcancel", tCancel); }
  // The document must ALSO hold a blocking (passive:false) touchmove listener from the start. A phone's Chrome decides at
  // touchstart whether to wait for the page before scrolling: with no blocking touchmove listener under the finger at that
  // moment, it scrolls on its own and every preventDefault() after is ignored (the moves arrive uncancelable). A listener
  // added during touchstart, like followTouch's, is too late for that decision. This one does nothing itself; the work stays
  // on the followed element. (Found Dec 14 pm: after 32cada0 a lifted song stayed put while the page scrolled under it on
  // Yes's phone. Headless Chrome doesn't make that decision, so the test checks the listener itself.)
  const holdScroll = () => {};
  const L = [
    ["touchmove", holdScroll, { passive:false }],
    ["touchstart", e => { S.lastTouch = Date.now(); if (e.touches.length === 1){ followTouch(e.target); start(e, e.touches[0].clientX, e.touches[0].clientY, true); } else { unfollow(); cancel(); } }, { passive:true }],
    ["mousedown", e => { if (e.button === 0) start(e, e.clientX, e.clientY, false); }],
    ["mousemove", e => { if (!S.touch) move(e, e.clientX, e.clientY); }],
    ["mouseup", e => { if (!S.touch) end(e); }],
    ["click", e => { if (S.eat && Date.now() - S.eat < 250){ S.eat = 0; e.stopPropagation(); e.preventDefault(); } }, true],   // the release isn't also a tap
    ["contextmenu", e => { if (S.lifted || S.row) e.preventDefault(); }]];
  for (const [t, f, opt] of L) document.addEventListener(t, f, opt);
  return { map, profile:o.profile || "construct", detach(){ unfollow(); cancel(); css.remove(); for (const [t, f, opt] of L) document.removeEventListener(t, f, opt); } };
}

window.Gestures = { attach, PROFILES };
})();

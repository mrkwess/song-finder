/* Gestures: recognizes touch and mouse gestures on list rows and hands each one to a named action.
   It knows nothing about songs or shows. A page says which rows take gestures, what kind of row each is,
   which action each gesture runs for that kind, and what the actions do. Defaults follow the conventions
   of phone apps everywhere (notion 34); anything else is a choice the page writes into its map.

   PROFILES (Dec 14). A profile says what each gesture MEANS (an intent: "remove", "drag", "next"…) and how it feels
   (hold time, swipe distance, flick speed). A page says what each intent DOES on its rows. One engine, many profiles,
   never a copy of the engine (notion 58). The precedent is an editor's keymap profiles: the same keys and engine,
   a different mapping per context. Custom profiles later are just more entries here, or stored ones.
     Gestures.attach({ profile:"construct", gestures:{ swipeRight:"star" } (the page's own tweaks), item, kind, enabled, drag, store,
       actions:{ intent:{ label, tone, run } | intent:{ kind:{ label, tone, run }, … } } })
     o.store (a localStorage key) can hold { gesture: intent } overrides laid on the profile: a settings screen's hook.
   The older form, o.map (kind → gesture → action name), still works until every page has moved to profiles.

   Gestures.attach(o) → { detach(), map, profile }
     o.item        CSS selector for rows that take gestures, e.g. "[data-drag]".
     o.enabled()   false turns everything off for the moment (e.g. while the page is in select mode).
     o.kind(row)   the row's kind: a key into the map, e.g. "song", "empty", "staged".
     o.map         { kind: { swipeLeft, swipeRight, hold, holdMove } } → action names, or null for nothing.
                   Missing entries come from Gestures.DEFAULTS. o.store (a localStorage key) can hold overrides
                   in the same shape, laid on top: the hook a settings screen would use. Nothing writes it yet.
     o.actions     { name: { label(row) → text shown under a swipe, tone:"go"|"bad", run(row) } }
     o.drag        what "drag" means on this page: { aim(row, x, y) → target or null (and draw where it would land),
                   clear() (remove those marks), drop(row, target) }.
     o.holdMs      hold time before a row lifts (350). o.swipeAt: share of the row's width a swipe must pass (0.4).
     o.flick       a fast flick completes a swipe short of swipeAt, as in Gmail: { speed: px/ms at release (0.3, i.e. 300 px/s;
                   Android's own escape velocity is lower, 120 dp/s), min: share of the row's width it must still cover (0.1) }. Measured over the last 100 ms of the move.
     o.edge        px at each side of the screen left to the phone's own Back gesture (24).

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
const DEFAULTS = { swipeLeft:null, swipeRight:null, hold:null, holdMove:"drag" };
// gesture → intent, plus feel. construct: building something (the set builder): rows swipe away, hold to drag.
const PROFILES = {
  construct:{ gestures:{ swipeLeft:"remove", swipeRight:null, hold:null, holdMove:"drag" },
    feel:{ holdMs:350, swipeAt:0.4, edge:24, flick:{ speed:0.3, min:0.1 } } } };
const lsGet = k => { try { return JSON.parse(localStorage.getItem(k) || "null"); } catch { return null; } };

function attach(o){
  // rows scroll vertically only: the browser never claims a sideways move, so it stays ours to read
  const css = document.createElement("style"); css.textContent = o.item + "{touch-action:pan-y}"; document.head.append(css);
  const prof = o.map ? null : PROFILES[o.profile || "construct"], F = prof ? prof.feel : {};
  const holdMs = o.holdMs || F.holdMs || 350, swipeAt = o.swipeAt || F.swipeAt || 0.4, edge = o.edge ?? F.edge ?? 24, flick = { speed:0.3, min:0.1, ...F.flick, ...o.flick };
  const over = o.store ? lsGet(o.store) || {} : {}, map = {};
  // what an intent does on this row: one action for every kind, or one per kind
  const act = (row, a) => { const x = o.actions[a]; return !x ? null : x.run ? x : o.kind ? x[o.kind(row)] || null : null; };
  let want;
  if (prof){ Object.assign(map, prof.gestures, o.gestures, over);   // profile, then the page's tweaks, then stored overrides ({ gesture: intent })
    want = (row, g) => { const a = map[g]; return !a ? null : a === "drag" ? (o.drag ? a : null) : act(row, a) ? a : null; }; }
  else { // the older form: kind → gesture → action name, over the defaults, then any stored overrides
    const kinds = new Set([...Object.keys(o.map || {}), ...Object.keys(over)]);
    for (const k of kinds) map[k] = { ...DEFAULTS, ...(o.map || {})[k], ...over[k] };
    want = (row, g) => { const m = map[o.kind(row)] || DEFAULTS; const a = m[g]; return a && (a === "drag" || o.actions[a]) ? a : null; }; }

  const S = { row:null, sx:0, sy:0, x:0, y:0, touch:false, onBtn:false, t:0, lifted:false, moved:false, ghost:null, dx:0, dy:0, raf:0, target:null, swipe:null, eat:0 };
  const reset = () => { clearTimeout(S.t); S.row = null; };

  // ---- hold and drag
  function lift(){ const r = S.row; if (!r || !r.isConnected) return; S.lifted = true; S.moved = false;
    const b = r.getBoundingClientRect(); S.dx = S.sx - b.left; S.dy = S.sy - b.top; S.x = S.sx; S.y = S.sy;
    try { navigator.vibrate && navigator.vibrate(15); } catch {}
    if (want(r, "holdMove") === "drag" && o.drag){ const g = r.cloneNode(true); g.classList.add("ghost"); g.style.width = b.width + "px"; document.body.append(g); S.ghost = g;
      r.classList.add("lifted"); document.body.classList.add("dragging"); follow(); cancelAnimationFrame(S.raf); S.raf = requestAnimationFrame(edgeScroll); } }
  function follow(){ if (S.ghost){ S.ghost.style.transform = `translate(${S.x - S.dx}px, ${S.y - S.dy}px)`; aim(); } }
  function aim(){ o.drag.clear(); S.target = o.drag.aim(S.row, S.x, S.y); }
  function edgeScroll(){ if (!S.ghost) return; const top = 70, bot = innerHeight - 110; let v = 0;
    if (S.y < top) v = -(top - S.y) / 4; else if (S.y > bot) v = (S.y - bot) / 4;
    if (v){ scrollBy(0, Math.max(-22, Math.min(22, v))); aim(); } S.raf = requestAnimationFrame(edgeScroll); }
  function unlift(){ cancelAnimationFrame(S.raf); if (S.ghost){ o.drag.clear(); S.ghost.remove(); S.ghost = null; } S.row && S.row.classList.remove("lifted"); document.body.classList.remove("dragging"); S.lifted = false; }
  function release(){ const r = S.row, t = S.target, moved = S.moved, hadGhost = !!S.ghost; unlift(); S.eat = Date.now();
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
  function start(e, x, y, touch){ if (o.enabled && !o.enabled()) return; const r = e.target.closest && e.target.closest(o.item); if (!r || e.target.closest("input,select,textarea,a")) return;
    const onBtn = !!e.target.closest("button"); if (onBtn && !touch) return;
    S.row = r; S.sx = x; S.sy = y; S.touch = touch; S.onBtn = onBtn; clearTimeout(S.t);
    // a row lifts on hold only if holding does something here; otherwise holding then moving just scrolls the page
    if (!onBtn && (want(r, "hold") || (want(r, "holdMove") === "drag" && o.drag))) S.t = setTimeout(lift, holdMs); }
  function move(e, x, y){
    if (S.lifted){ if (e.cancelable) e.preventDefault(); S.x = x; S.y = y; if (Math.hypot(x - S.sx, y - S.sy) > 10) S.moved = true; follow(); return; }
    if (S.swipe){ if (e.cancelable) e.preventDefault(); swipeTo(x - S.sx); return; }
    if (!S.row) return; const dx = x - S.sx, dy = y - S.sy;
    if (Math.hypot(dx, dy) <= 10) return;   // inside the touch slop: not decided yet
    if (S.touch && Math.abs(dx) > Math.abs(dy) && S.sx > edge && S.sx < innerWidth - edge){
      clearTimeout(S.t); const r = S.row; S.row = null; if (swipeStart(r, dx < 0 ? "left" : "right")){ if (e.cancelable) e.preventDefault(); swipeTo(dx); } return; }
    reset(); }
  function end(e){ clearTimeout(S.t); if (S.lifted){ if (e.cancelable) e.preventDefault(); release(); } else if (S.swipe){ if (e.cancelable) e.preventDefault(); swipeEnd(); } S.row = null; }
  function cancel(){ clearTimeout(S.t); if (S.lifted) unlift(); swipeDone(); S.row = null; }

  const L = [
    ["touchstart", e => { if (e.touches.length === 1) start(e, e.touches[0].clientX, e.touches[0].clientY, true); else cancel(); }, { passive:true }],
    ["touchmove", e => move(e, e.touches[0].clientX, e.touches[0].clientY), { passive:false }],
    ["touchend", end, { passive:false }],
    ["touchcancel", cancel],
    ["mousedown", e => { if (e.button === 0) start(e, e.clientX, e.clientY, false); }],
    ["mousemove", e => move(e, e.clientX, e.clientY)],
    ["mouseup", end],
    ["click", e => { if (S.eat && Date.now() - S.eat < 250){ S.eat = 0; e.stopPropagation(); e.preventDefault(); } }, true],   // the release isn't also a tap
    ["contextmenu", e => { if (S.lifted || S.row) e.preventDefault(); }]];
  for (const [t, f, opt] of L) document.addEventListener(t, f, opt);
  return { map, profile:prof ? o.profile || "construct" : null, detach(){ cancel(); css.remove(); for (const [t, f, opt] of L) document.removeEventListener(t, f, opt); } };
}

window.Gestures = { attach, DEFAULTS, PROFILES };
})();

/* Roller: a number field you can roll, like the time-entry fields in phone apps. Knows nothing about songs or shows.

   Roller.make(o) → an element to put on the page.
     o.value, o.min, o.max, o.step (1)   the number and its limits.
     o.onChange(v)                      called once the change settles (after a pause, or when a hold or drag ends), not on
                                        every tick: the page may redraw itself when it saves.
     o.label                            for screen readers, e.g. "Set 1 length in minutes".
     o.format(v) → text, o.parse(text) → number   optional (e.g. m:ss); default plain numbers.
     o.width                            em width of the number (default 2.6).
     o.layout                           "row" (default): − value +.  "column" (Dec 16, Yes): ˄ above, value, ˅ below, the arrows
                                        as wide as the column, so pickers sit side by side (Android's number picker, the iPhone timer).
     o.values                           optional list to pick from instead of a range (e.g. [1, 2, 4, 8, 16, 32, 64] or [1, …, "N/A"]);
                                        steps move through the list; typing must match an item (numbers snap to the nearest).
     column = a wheel (Dec 16, Yes: "roll smoothly like the Price is Right wheel"): the numbers move with the finger, the
                                        neighbours show faded above (smaller) and below (larger); a flick keeps it turning and it
                                        settles on a value; ˄ / ˅ slide it one step. Dragging up, ˄ and the wheel all mean "more".
                                        Reduced motion: no animation. box.set(x) sets it from outside (tap tempo), saving like a roll.
     o.value null + o.start             unset: shows o.blank ("—") and saves nothing until touched; the first arrow tap lands
                                        on o.start, a roll starts from it (a tempo that starts at 90 without writing 90 on every song).

   How it's used (the conventions):
     − / +            tap for one step; hold to repeat, faster the longer you hold.
     drag on number   up = more, down = less, one step per 14 px; the page doesn't scroll while you roll.
     tap on number    type it (keyboard opens: here typing is the point). Enter or leaving the box saves; Esc cancels.
     desktop          mouse wheel over the number, or arrow keys while it has focus. */
(function(){
"use strict";
// Minimal look, added once; a page can restyle .roller, .rb, .rv, .rin. touch-action:none on the number is what lets a drag
// roll it instead of scrolling the page.
let styled = false;
function style(){ if (styled) return; styled = true; const st = document.createElement("style");
  st.textContent = `.roller{display:inline-flex;align-items:center;gap:2px;vertical-align:middle}
.roller .rb{width:34px;height:34px;padding:0;border-radius:8px;font-size:18px;line-height:1;touch-action:manipulation;-webkit-user-select:none;user-select:none}
.roller .rv{display:inline-block;text-align:center;font-weight:600;font-variant-numeric:tabular-nums;padding:6px 4px;border-radius:6px;cursor:ns-resize;touch-action:none;-webkit-user-select:none;user-select:none}
.roller.col{flex-direction:column;align-items:stretch;gap:2px}.roller.col .rb{width:auto;min-width:48px;height:40px;font-size:20px;display:flex;align-items:center;justify-content:center}
.roller.col .rb{border:0;background:color-mix(in srgb,currentColor 12%,transparent)}
.roller.col .rv{position:relative;overflow:hidden;height:58px;padding:0;background:#fff;border:1px solid color-mix(in srgb,currentColor 25%,transparent);border-radius:10px;box-shadow:inset 0 1px 4px rgba(0,0,0,.08)}
.roller.col .rv>i{position:absolute;left:0;right:0;top:50%;height:26px;margin-top:-13px;line-height:26px;font-style:normal;text-align:center;white-space:nowrap;will-change:transform}
.roller.col .rv>i.side{font-weight:400}.roller .rv.unset{opacity:.55;font-weight:400}.roller.col .rv.unset{opacity:1}.roller.col .rv.unset>i{opacity:.55;font-weight:400}
.roller .rv:focus-visible{outline:2px solid currentColor}.roller .rin{font:inherit;font-weight:600;text-align:center;padding:5px 4px}`;
  document.head.prepend(st); }
// Lucide's chevron-up (ISC licence, as in icons.js), drawn here so the roller needs no other module
const CHEV = '<svg xmlns="http://www.w3.org/2000/svg" width="1em" height="1em" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m18 15-6-6-6 6"/></svg>';
function make(o){ style();
  // v is a position: the number itself, or an index into o.values
  const list = Array.isArray(o.values) ? o.values : null, col = o.layout === "column";
  const step = list ? 1 : o.step || 1, min = list ? 0 : o.min ?? -Infinity, max = list ? list.length - 1 : o.max ?? Infinity;
  const show = o.format || (x => String(x)), val = p => list ? list[p] : p, fmt = p => show(val(p));
  const parse = list ? (t => { t = String(t).trim().toLowerCase(); let i = list.findIndex(x => String(show(x)).toLowerCase() === t); const n = parseFloat(t);
      if (i < 0 && isFinite(n)){ let best = Infinity; list.forEach((x, j) => { if (typeof x === "number" && Math.abs(x - n) < best){ best = Math.abs(x - n); i = j; } }); }
      return i < 0 ? null : i; })
    : o.parse || (t => { const n = parseFloat(t); return isFinite(n) ? n : null; });
  const pos = x => list ? Math.max(0, list.findIndex(y => y === x || String(y) === String(x))) : +x || 0;
  let unset = o.value == null && o.start != null;
  const start = clamp(pos(unset ? o.start : o.value ?? (list ? list[0] : 0)));
  let v = start, saved = unset ? null : v, idle = 0;
  function clamp(x){ x = Math.round(x / step) * step; return Math.min(max, Math.max(min, +x.toFixed(6))); }
  const box = document.createElement("span"); box.className = "roller" + (col ? " col" : "");
  const dn = btn(-1, "Less"), up = btn(1, "More"), num = document.createElement("span");
  num.className = "rv"; num.tabIndex = 0; num.setAttribute("role", "spinbutton"); num.setAttribute("aria-label", o.label || "");
  num.style.minWidth = (o.width || 2.6) + "em"; col ? box.append(up, num, dn) : box.append(dn, num, up);
  // the wheel (column only): f = the position shown, in value units; H = one row's height in px
  const H = 26, still = matchMedia("(prefers-reduced-motion: reduce)").matches; let f = v, anim = 0, dragging = false;
  function draw(x){ f = x; if (unset && !dragging){ num.replaceChildren(Object.assign(document.createElement("i"), { textContent:o.blank ?? "—" })); return; }
    const base = Math.round(x / step) * step, kids = [];
    for (let i = -2; i <= 2; i++){ const p = +(base + i * step).toFixed(6); if (p < min || p > max) continue;
      const y = (p - x) / step * H, d = Math.abs(y) / H, e = document.createElement("i"); e.textContent = fmt(p);
      e.style.transform = `translateY(${y.toFixed(1)}px) scale(${(1 - Math.min(d, 1.5) * 0.18).toFixed(3)})`; e.style.opacity = Math.max(0, 1 - d * 0.6).toFixed(2);
      if (i) e.className = "side"; kids.push(e); }
    num.replaceChildren(...kids); }
  function slide(to, ms, done){ cancelAnimationFrame(anim); const from = f, t0 = performance.now(); if (still || !ms || from === to){ draw(to); done && done(); return; }
    const go = t => { const k = Math.min(1, (t - t0) / ms), e = 1 - Math.pow(1 - k, 3); draw(from + (to - from) * e); if (k < 1) anim = requestAnimationFrame(go); else done && done(); };
    anim = requestAnimationFrame(go); }
  const paint = () => { num.classList.toggle("unset", unset); if (col){ if (!dragging) slide(v, 140); } else num.textContent = unset ? (o.blank ?? "—") : fmt(v);
    unset ? num.removeAttribute("aria-valuenow") : num.setAttribute("aria-valuenow", v); num.setAttribute("aria-valuetext", unset ? "not set" : fmt(v));
    dn.disabled = !unset && v <= min; up.disabled = !unset && v >= max; };
  const set = (x, now) => { const n = clamp(x); if (n !== v || unset){ v = n; unset = false; paint(); } clearTimeout(idle); if (now) commit(); else if (!dragging) idle = setTimeout(commit, 700); };
  const commit = () => { clearTimeout(idle); if (!unset && v !== saved){ saved = v; o.onChange && o.onChange(val(v)); } };
  const stepBy = d => set(unset ? start : v + d * step);
  paint();

  // − / +: one step per tap; holding repeats, speeding up
  function btn(dir, label){ const b = document.createElement("button"); b.type = "button"; b.className = "rb"; b.setAttribute("aria-label", label);
    if (col){ b.innerHTML = CHEV; if (dir < 0) b.firstChild.style.transform = "rotate(180deg)"; } else b.textContent = dir > 0 ? "+" : "−";
    let timer = 0, n = 0;
    const tick = () => { stepBy(dir); n++; timer = setTimeout(tick, n < 4 ? 260 : n < 12 ? 110 : 55); };
    const stop = () => { if (!timer) return; clearTimeout(timer); timer = 0; clearTimeout(idle); idle = setTimeout(commit, 600); };   // a few quick taps save once
    b.addEventListener("pointerdown", e => { if (e.button) return; e.preventDefault(); n = 0; stepBy(dir); timer = setTimeout(tick, 420); });
    for (const ev of ["pointerup", "pointerleave", "pointercancel"]) b.addEventListener(ev, stop);
    b.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " "){ e.preventDefault(); stepBy(dir); commit(); } });
    b.addEventListener("contextmenu", e => e.preventDefault());
    return b; }

  // drag on the number rolls it; a tap without moving opens typing
  let y0 = null, v0 = 0, moved = false, trail = [];
  num.addEventListener("pointerdown", e => { if (e.button) return; cancelAnimationFrame(anim); y0 = e.clientY; v0 = unset ? start : col ? f : v; moved = false; trail = [[e.timeStamp, e.clientY]];
    num.setPointerCapture && num.setPointerCapture(e.pointerId); });
  num.addEventListener("pointermove", e => { if (y0 == null) return; const dy = y0 - e.clientY;
    if (!col){ const d = Math.round(dy / 14); if (d) moved = true; if (moved){ e.preventDefault(); set(v0 + d * step); } return; }
    if (!moved && Math.abs(dy) < 4) return; moved = true; dragging = true; e.preventDefault(); trail.push([e.timeStamp, e.clientY]); trail = trail.slice(-5);
    const x = Math.min(max + step * 0.4, Math.max(min - step * 0.4, v0 + dy / H * step)); draw(x); set(x); });
  num.addEventListener("pointerup", e => { if (y0 == null) return; y0 = null;
    if (!col){ if (moved) commit(); else edit(); return; }
    if (!moved){ edit(); return; } dragging = false; trail.push([e.timeStamp, e.clientY]);
    // a flick (faster than 0.35 px/ms over the last moves) carries on: about 250 ms more of the same speed, then it settles
    const [ta, ya] = trail[0], [tb, yb] = trail.at(-1), vel = tb > ta ? (ya - yb) / (tb - ta) : 0;
    const extra = Math.abs(vel) > 0.35 ? vel * 250 / H * step : 0, to = clamp(f + extra), steps = Math.abs(to - f) / step;
    // save only once the wheel has stopped (an iPhone picker reports its value when it settles): a page that redraws on save
    // (Setup) would otherwise replace the wheel mid-spin, and the slowdown would be lost (Dec 16, Yes: "clunky, no smooth slowdown")
    dragging = true; set(to); dragging = false; slide(to, Math.min(700, 160 + steps * 40), commit); });
  num.addEventListener("pointercancel", () => { y0 = null; if (dragging){ dragging = false; slide(v, 120); } commit(); });
  num.addEventListener("wheel", e => { e.preventDefault(); stepBy(e.deltaY < 0 ? 1 : -1); }, { passive:false });
  num.addEventListener("keydown", e => { if (e.key === "ArrowUp"){ e.preventDefault(); stepBy(1); } else if (e.key === "ArrowDown"){ e.preventDefault(); stepBy(-1); } else if (e.key === "Enter"){ e.preventDefault(); edit(); } });
  num.addEventListener("blur", () => commit());

  function edit(){ const t = document.createElement("input"); t.className = "rin"; t.value = unset ? "" : fmt(v); t.inputMode = o.format || list ? "text" : "decimal"; t.setAttribute("aria-label", o.label || "");
    t.style.width = ((o.width || 2.6) + 1) + "em"; window.NoFill && NoFill.guard(t); num.replaceWith(t); t.focus(); t.select();
    let done = false; const finish = keep => { if (done) return; done = true; if (keep){ const n = parse(t.value); if (n != null) set(n, true); } t.replaceWith(num); };
    t.addEventListener("keydown", e => { if (e.key === "Enter"){ e.preventDefault(); finish(true); } else if (e.key === "Escape"){ e.preventDefault(); finish(false); } });
    t.addEventListener("blur", () => finish(true)); }

  box.value = () => unset ? null : val(v);
  box.set = x => set(pos(x));
  return box;
}
window.Roller = { make };
})();

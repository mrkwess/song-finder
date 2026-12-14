/* Roller: a number field you can roll, like the time-entry fields in phone apps. Knows nothing about songs or shows.

   Roller.make(o) → an element to put on the page.
     o.value, o.min, o.max, o.step (1)   the number and its limits.
     o.onChange(v)                      called once the change settles (after a pause, or when a hold or drag ends), not on
                                        every tick: the page may redraw itself when it saves.
     o.label                            for screen readers, e.g. "Set 1 length in minutes".
     o.format(v) → text, o.parse(text) → number   optional (e.g. m:ss); default plain numbers.
     o.width                            em width of the number (default 2.6).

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
.roller .rv:focus-visible{outline:2px solid currentColor}.roller .rin{font:inherit;font-weight:600;text-align:center;padding:5px 4px}`;
  document.head.prepend(st); }
function make(o){ style();
  const step = o.step || 1, min = o.min ?? -Infinity, max = o.max ?? Infinity, fmt = o.format || (v => String(v)), parse = o.parse || (t => { const n = parseFloat(t); return isFinite(n) ? n : null; });
  let v = clamp(+o.value || 0), saved = v, idle = 0;
  function clamp(x){ x = Math.round(x / step) * step; return Math.min(max, Math.max(min, +x.toFixed(6))); }
  const box = document.createElement("span"); box.className = "roller";
  const dn = btn("−", "Less"), up = btn("+", "More"), num = document.createElement("span");
  num.className = "rv"; num.tabIndex = 0; num.setAttribute("role", "spinbutton"); num.setAttribute("aria-label", o.label || "");
  num.style.minWidth = (o.width || 2.6) + "em"; box.append(dn, num, up);
  const paint = () => { num.textContent = fmt(v); num.setAttribute("aria-valuenow", v); dn.disabled = v <= min; up.disabled = v >= max; };
  const set = (x, now) => { const n = clamp(x); if (n !== v){ v = n; paint(); } clearTimeout(idle); if (now) commit(); else idle = setTimeout(commit, 700); };
  const commit = () => { clearTimeout(idle); if (v !== saved){ saved = v; o.onChange && o.onChange(v); } };
  paint();

  // − / +: one step per tap; holding repeats, speeding up
  function btn(t, label){ const b = document.createElement("button"); b.type = "button"; b.className = "rb"; b.textContent = t; b.setAttribute("aria-label", label);
    let timer = 0, n = 0; const dir = t === "+" ? 1 : -1;
    const tick = () => { set(v + dir * step); n++; timer = setTimeout(tick, n < 4 ? 260 : n < 12 ? 110 : 55); };
    const stop = () => { if (!timer) return; clearTimeout(timer); timer = 0; clearTimeout(idle); idle = setTimeout(commit, 600); };   // a few quick taps save once
    b.addEventListener("pointerdown", e => { if (e.button) return; e.preventDefault(); n = 0; set(v + dir * step); timer = setTimeout(tick, 420); });
    for (const ev of ["pointerup", "pointerleave", "pointercancel"]) b.addEventListener(ev, stop);
    b.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " "){ e.preventDefault(); set(v + dir * step, true); } });
    b.addEventListener("contextmenu", e => e.preventDefault());
    return b; }

  // drag on the number rolls it; a tap without moving opens typing
  let y0 = null, v0 = 0, moved = false;
  num.addEventListener("pointerdown", e => { if (e.button) return; y0 = e.clientY; v0 = v; moved = false; num.setPointerCapture && num.setPointerCapture(e.pointerId); });
  num.addEventListener("pointermove", e => { if (y0 == null) return; const d = Math.round((y0 - e.clientY) / 14); if (d) moved = true; if (moved){ e.preventDefault(); set(v0 + d * step); } });
  num.addEventListener("pointerup", () => { if (y0 == null) return; y0 = null; if (moved) commit(); else edit(); });
  num.addEventListener("pointercancel", () => { y0 = null; commit(); });
  num.addEventListener("wheel", e => { e.preventDefault(); set(v + (e.deltaY < 0 ? step : -step)); }, { passive:false });
  num.addEventListener("keydown", e => { if (e.key === "ArrowUp"){ e.preventDefault(); set(v + step); } else if (e.key === "ArrowDown"){ e.preventDefault(); set(v - step); } else if (e.key === "Enter"){ e.preventDefault(); edit(); } });
  num.addEventListener("blur", () => commit());

  function edit(){ const t = document.createElement("input"); t.className = "rin"; t.value = fmt(v); t.inputMode = o.format ? "text" : "decimal"; t.setAttribute("aria-label", o.label || "");
    t.style.width = ((o.width || 2.6) + 1) + "em"; num.replaceWith(t); t.focus(); t.select();
    let done = false; const finish = keep => { if (done) return; done = true; if (keep){ const n = parse(t.value); if (n != null) set(n, true); } t.replaceWith(num); };
    t.addEventListener("keydown", e => { if (e.key === "Enter"){ e.preventDefault(); finish(true); } else if (e.key === "Escape"){ e.preventDefault(); finish(false); } });
    t.addEventListener("blur", () => finish(true)); }

  box.value = () => v;
  return box;
}
window.Roller = { make };
})();

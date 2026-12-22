/* Box: every part of a page is a box that folds. It knows nothing about songs or shows (notion 58: mechanism here,
   meaning in the page). Agreed Dec 14 (notion 59, controls live with what they affect):
     header = ▸ name · short status · ⚠n (its own button) · ⋯ (actions on the whole box)
     body   = everything that acts on the box's contents, and the details; built only while the box is open
   Open/closed is remembered on this device per scope (e.g. one show), with Expand all / Collapse all as the reset.
   Precedent: what the user sees, section folds in Material cards and Notion toggles; how it's built, VS Code's views
   and Figma's layers keep fold state per container and offer collapse all.

   Box.make(o) → <section>
     o.scope    where the open/closed state is kept, e.g. "show:sh-12" (localStorage "box.<scope>")
     o.id       the box's id within the scope, e.g. "details", "set:2", "stage"
     o.name     shown bold in the header; o.status: short text after it (concise or symbolic)
     o.open     open by default when nothing is remembered (false if left out)
     o.warn     { n, label, run }: a ⚠n button in the header (n 0 or missing: none); run() opens what it's about
     o.menu     [{ label, run, tone:"bad", sep:true }] or a function returning them: the ⋯ button (none if empty)
     o.body     () → a node or an array of nodes, called each time the box opens
     o.attrs    extra attributes for the <section> (data-* for the page's own use)
     o.mark     short text in a small circle before the name (e.g. a set's place in the running order; Dec 15)
     o.lead     a node put before the name in the header (e.g. a checkbox while the page selects whole boxes)
     o.onToggle (open) → called after a fold or unfold by the user
     o.profile  "row" (default) or "tile": see PROFILES below
     o.tile     () → a node shown only while a tile is closed (e.g. one dot per slot); ignored by "row"
   An open box's header sticks to the top of the screen while you scroll through its body (a box inside a box sticks
   under its parent's header; a page with its own fixed bar on top sets --box-top). Precedent: iOS list section headers.
   Box.isOpen(scope, id, dflt) · Box.setOpen(scope, id, open): remembered, and applied if the box is on the page
   Box.setAll(scope, open): every box of that scope on the page · Box.closeMenu()
   Box.mark(text): the small circled mark alone · Box.menu(button, items): the same ⋯ menu for a ⋯ that isn't on a box (a page's own header); opens under the button

   PROFILES (Dec 14, the layout engine's second real use; ENGINES.md). A profile says how a box looks and what opens it.
     row   a full-width strip: tap the header to fold (what every box did before profiles; unchanged)
     tile  closed = a compact card for a grid (name, then status on its own line, ⚠ and ⋯ at the top right, o.tile under);
           tap anywhere on a closed tile opens it (not its ⚠, ⋯ or lead); open = the same header line and body as a row,
           tap the header to close. Precedent: home-screen widgets and Trello cards; how it's built, a class on the box.
     Where a tile sits and how wide it is open is the layout engine's job (layout.js), never this one's.
     sheet a box pinned to the bottom of the screen (agreed Dec 14 for Staging on a phone). Three heights: closed = its
           header only; open = half the screen or nearly full (remembered per scope in "boxsnap.<scope>"). Tap the header
           steps closed ↔ open; Box.step(scope, id, ±1) steps closed → half → full and back (the page maps swipes on the
           header to it through gestures.js). Only the sheet's own body scrolls inside it; it is never inside a scrolling
           box, so nothing scrolls inside a scroll (notion 65). The page reserves room with --sheet-space (the sheet's
           height, kept up to date here) and lifts it above its own bottom bar with --sheet-bottom.
           Precedent: the bottom sheets of Google Maps and Apple Music (Material's standard bottom sheet).
     column a box that fills the height its container gives it (Dec 15, the worktable's two columns). Always open: it
           doesn't fold and nothing is remembered; only its body scrolls (the page around it doesn't, notion 65). A tap on
           the header goes to o.onHeader() (the worktable closes the column); its ⚠ and ⋯ work as usual. Name and status
           stack in the header so a narrow column keeps both. Precedent: Trello lists and VS Code's editor groups; how it's
           built, a flex column with an overflow:auto body. Which column shows what is the layout engine's job (split). */
(function(){
"use strict";
const PROFILES = { row:{ tapAnywhere:false }, tile:{ tapAnywhere:true }, sheet:{ tapAnywhere:false, sheet:true }, column:{ tapAnywhere:false, column:true } };
const lsGet = k => { try { return JSON.parse(localStorage.getItem(k) || "null"); } catch { return null; } };
const lsSet = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} };
const KEY = s => "box." + s;
const isOpen = (scope, id, dflt) => { const s = lsGet(KEY(scope)) || {}; return id in s ? !!s[id] : !!dflt; };
const remember = (scope, id, v) => { const s = lsGet(KEY(scope)) || {}; s[id] = !!v; lsSet(KEY(scope), s); };
function el(tag, props, ...kids){ const e = document.createElement(tag);
  for (const k in props || {}){ const v = props[k]; if (v == null || v === false) continue; if (k.startsWith("on")) e.addEventListener(k.slice(2), v); else e.setAttribute(k, v === true ? "" : v); }
  for (const c of kids.flat(9)) if (c != null && c !== false) e.append(c.nodeType ? c : String(c)); return e; }

const css = el("style", null, `
.box{padding:0;overflow:visible}.box>.boxh{display:flex;align-items:center;gap:2px;padding:2px 4px 2px 2px;position:relative}
.boxt{flex:1;min-width:0;min-height:48px;display:flex;align-items:center;gap:8px;border:0;background:none;padding:0 8px;text-align:left;color:inherit;font:inherit;cursor:pointer}
.boxt .chev{flex:none;width:14px;height:14px;transition:transform .15s}.box.open>.boxh .chev{transform:rotate(90deg)}
.boxt b{font-size:17px;white-space:nowrap}.boxmark{display:inline-flex;align-items:center;justify-content:center;min-width:18px;height:18px;padding:0 3px;margin-right:6px;border-radius:9px;border:1.5px solid currentColor;font-size:11px;font-weight:600;vertical-align:2px;opacity:.7}.boxt .boxs{font-size:13px;color:var(--mut,#5d6a64);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
.boxw{border:0;background:none;color:var(--warn,#a86a12);font-weight:700;font-size:14px;min-height:44px;padding:0 8px;flex:none;cursor:pointer}
.boxm{width:44px;height:44px;border:0;border-radius:8px;background:none;color:var(--mut,#5d6a64);font-size:20px;padding:0;flex:none;cursor:pointer}
.box.open>.boxh{position:sticky;top:var(--box-top,0px);z-index:4;background:var(--s,#fff);border-radius:10px 10px 0 0}.box .box.open>.boxh{top:calc(var(--box-top,0px) + 52px);z-index:3}.box>.boxh:has(>.boxpop){z-index:30}
.box>.boxb{border-top:1px solid var(--line,#d9dfdb);padding:6px 12px 12px}.box:not(.open)>.boxb{display:none}
.boxpop{position:fixed;z-index:1000;max-width:calc(100vw - 16px);overflow:auto;min-width:200px;background:var(--s,#fff);border:1px solid var(--line,#d9dfdb);border-radius:10px;box-shadow:0 8px 24px rgba(0,0,0,.16);padding:6px;display:flex;flex-direction:column}
.boxpop button{text-align:left;min-height:44px;padding:0 12px;border:0;border-radius:6px;background:none;color:inherit;font:inherit;font-size:15px;cursor:pointer}
.box.tile:not(.open)>.boxh{align-items:flex-start;position:relative}.box.tile:not(.open)>.boxh>.boxw,.box.tile:not(.open)>.boxh>.boxm{position:absolute;top:2px;right:4px}.box.tile:not(.open)>.boxh>.boxw:has(~.boxm){right:48px}.box.tile:not(.open)>.boxh:has(>.boxm,>.boxw) .boxt b{margin-right:42px}.box.tile:not(.open)>.boxh:has(>.boxw):has(>.boxm) .boxt b{margin-right:84px}.box.tile:not(.open) .boxt{flex-direction:column;align-items:flex-start;justify-content:center;gap:2px;min-height:56px;padding:6px 8px}
.box.tile:not(.open) .boxt .chev{display:none}.box.tile:not(.open) .boxt b{white-space:normal;overflow-wrap:anywhere}.box.tile:not(.open) .boxt .boxs{white-space:normal}
.box.tile:not(.open){cursor:pointer}.box>.boxx{padding:0 10px 10px}.box.open>.boxx{display:none}
.box.sheet{position:fixed;left:0;right:0;bottom:var(--sheet-bottom,0px);z-index:25;margin:0;border-radius:14px 14px 0 0;border-bottom:0;box-shadow:0 -6px 22px rgba(0,0,0,.18)}
.box.sheet>.boxh,.box.sheet.open>.boxh{position:relative;top:auto;padding-top:8px;border-radius:14px 14px 0 0}.box.sheet>.boxh::before{content:"";position:absolute;left:50%;top:5px;width:36px;height:4px;margin-left:-18px;border-radius:2px;background:var(--line,#d9dfdb)}
.box.sheet.open>.boxb{overflow:auto;overscroll-behavior:contain;height:calc(50dvh - 60px - var(--sheet-bottom,0px))}.box.sheet.open[data-snap=full]>.boxb{height:calc(100dvh - var(--sheet-bottom,0px) - 150px)}
.box.column{box-sizing:border-box;display:flex;flex-direction:column;min-height:0;height:100%;margin:0;overflow:hidden}.box.column>.boxh{flex:none;position:relative;top:auto;background:var(--hd,var(--soft,#e3efed));color:var(--hdink,inherit);border-radius:10px 10px 0 0}
.box.column .boxt{flex-direction:column;align-items:flex-start;justify-content:center;gap:0;min-height:48px;padding:4px 6px 4px 8px}.box.column .boxt .chev{display:none}.box.column .boxt b{font-size:16px;max-width:100%;white-space:normal;overflow-wrap:anywhere}.box.column .boxt .boxs{max-width:100%;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:inherit;opacity:.8;font-size:12px}
.box.column>.boxh>.boxw{min-height:40px;padding:0 4px}.boxadd{border:0;border-radius:8px;background:none;color:var(--acc,#1f6f6b);font-size:22px;padding:0;width:30px;height:40px;flex:none;cursor:pointer}.box.column>.boxh>.boxm{width:36px;height:40px}.box.column>.boxb{flex:1;min-height:0;overflow:auto;overscroll-behavior:contain;padding:2px 8px 12px}
.boxpop button:hover{background:var(--soft,#e3efed)}.boxpop button.bad{color:var(--bad,#b24a3b)}.boxpop button.sep{border-top:1px solid var(--line,#d9dfdb);border-radius:0}`);
let styled = false;
const CHEV = '<svg class="chev" viewBox="0 0 14 14" aria-hidden="true"><path d="M5 3l4 4-4 4" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';

// ---- the ⋯ menu: one open at a time; closes on a tap outside, Esc, or picking an item
let pop = null;
function closeMenu(){ if (!pop) return; pop.el.remove(); pop.btn.setAttribute("aria-expanded", "false"); pop.btn.removeAttribute("aria-controls"); pop = null;
  removeEventListener("scroll", onScroll, true); removeEventListener("resize", closeMenu);
  document.removeEventListener("pointerdown", outside, true); document.removeEventListener("keydown", esc, true); }
const outside = e => { if (pop && !pop.el.contains(e.target) && e.target !== pop.btn) closeMenu(); };
const esc = e => { if (e.key === "Escape"){ e.stopPropagation(); closeMenu(); } };
/* The menu floats in front of everything (Dec 15 evening): it lives on the page's body, placed from its ⋯ on screen and kept
   inside the screen, so a box that clips its contents (a worktable column) can't cut it off. Precedent: Android's overflow menu,
   iOS context menus; built as a fixed layer clamped to the viewport, below its button or above it when there's no room.
   When the page or a box scrolls, it follows its ⋯; it closes once the ⋯ has left the screen, or on a resize. */
const onScroll = e => { if (!pop || pop.el.contains(e.target)) return; const r = pop.btn.getBoundingClientRect();
  if (r.bottom < 0 || r.top > innerHeight || !pop.btn.isConnected) closeMenu(); else place(pop.el, pop.btn); };
let popN = 0;
function place(m, btn){ const r = btn.getBoundingClientRect(), W = innerWidth, H = innerHeight, w = m.offsetWidth;
  m.style.left = Math.max(8, Math.min(r.right - w, W - w - 8)) + "px";
  const below = H - r.bottom - 8, above = r.top - 8, h = m.offsetHeight;
  if (h <= below || below >= above){ m.style.top = (r.bottom + 4) + "px"; m.style.maxHeight = (below - 4) + "px"; }
  else { m.style.maxHeight = (above - 4) + "px"; m.style.top = Math.max(8, r.top - 4 - Math.min(h, above - 4)) + "px"; } }
function openMenu(btn, head, items){ const was = pop && pop.btn === btn; closeMenu(); if (was) return;
  const m = el("div", { class:"boxpop", role:"menu" }, items.map(it => el("button", { type:"button", role:"menuitem", class:[it.tone === "bad" ? "bad" : "", it.sep ? "sep" : ""].join(" ").trim() || null,
    onclick:() => { closeMenu(); it.run(); } }, it.label)));
  m.id = "boxpop" + (++popN); document.body.append(m); place(m, btn);
  btn.setAttribute("aria-expanded", "true"); btn.setAttribute("aria-controls", m.id); pop = { el:m, btn };
  addEventListener("scroll", onScroll, true); addEventListener("resize", closeMenu);
  document.addEventListener("pointerdown", outside, true); document.addEventListener("keydown", esc, true); }

const snapGet = (scope, id) => ((lsGet("boxsnap." + scope) || {})[id] === "full" ? "full" : "half");
const snapSet = (scope, id, v) => { const s = lsGet("boxsnap." + scope) || {}; s[id] = v; lsSet("boxsnap." + scope, s); };
let sheetObs = null;
const style = () => { if (!styled){ document.head.append(css); styled = true; } };
function make(o){ style();
  const pk = PROFILES[o.profile] ? o.profile : "row", P = PROFILES[pk];
  const sec = el("section", { class:"box card" + (pk === "row" ? "" : " " + pk), "data-box-profile":pk, "data-box":o.id, "data-box-scope":o.scope, ...(o.attrs || {}) });
  const body = el("div", { class:"boxb" }), t = el("button", { type:"button", class:"boxt", "aria-expanded":"false" });
  t.innerHTML = CHEV; t.append(el("b", null, o.mark != null && o.mark !== "" ? mark(o.mark) : "", o.name), o.status ? el("span", { class:"boxs" }, o.status) : "");
  const head = el("div", { class:"boxh" }, o.lead || "", t);
  if (o.warn && o.warn.n) head.append(el("button", { type:"button", class:"boxw", "aria-label":o.warn.label || o.warn.n + " to check", onclick:o.warn.run }, "⚠" + o.warn.n));
  if (o.add) head.append(el("button", { type:"button", class:"boxadd", "aria-label":o.add.label, title:o.add.label, onclick:o.add.run }, "＋"));
  const items = typeof o.menu === "function" ? null : o.menu || [];
  if (typeof o.menu === "function" || items.length){ const b = el("button", { type:"button", class:"boxm", "aria-label":"Actions on " + o.name, "aria-haspopup":"menu", "aria-expanded":"false" }, "⋯");
    b.addEventListener("click", () => openMenu(b, head, typeof o.menu === "function" ? o.menu() : items)); head.append(b); }
  const extra = pk === "tile" && o.tile ? el("div", { class:"boxx" }) : null;
  sec.append(head, ...(extra ? [extra] : []), body);
  sec._box = { fill(open){ if (extra) extra.replaceChildren(...(open ? [] : [o.tile()].flat(9).filter(Boolean))); sec.classList.toggle("open", open); t.setAttribute("aria-expanded", String(open)); body.replaceChildren(...(open ? [o.body ? o.body() : []].flat(9).filter(Boolean) : [])); }, o };
  const toggle = () => { const v = !sec.classList.contains("open"); remember(o.scope, o.id, v); sec._box.fill(v); o.onToggle && o.onToggle(v); };
  t.addEventListener("click", P.column ? () => { o.onHeader && o.onHeader(); } : toggle);
  // a closed tile opens from a tap anywhere on it, except its own buttons (⚠, ⋯), its lead and an open menu
  if (P.tapAnywhere) sec.addEventListener("click", e => { if (sec.classList.contains("open") || e.target.closest(".boxt,.boxw,.boxm,.boxpop,input,select,textarea,a") || (o.lead && o.lead.contains(e.target))) return; toggle(); });
  sec._box.fill(P.column ? true : isOpen(o.scope, o.id, o.open));
  if (P.sheet){ sec.dataset.snap = snapGet(o.scope, o.id);
    // keep --sheet-space (the room the page leaves at the bottom) equal to the sheet's height
    const room = () => document.documentElement.style.setProperty("--sheet-space", (sec.isConnected ? sec.offsetHeight : 0) + "px");
    if (window.ResizeObserver){ sheetObs && sheetObs.disconnect(); sheetObs = new ResizeObserver(room); sheetObs.observe(sec); }
    requestAnimationFrame(room); }
  return sec; }

// a sheet's height, one step: closed → half → full (dir +1) and back (dir −1)
function step(scope, id, dir){ const sec = [...document.querySelectorAll("[data-box-scope]")].find(s => s.dataset.boxScope === scope && s.dataset.box === id && s._box); if (!sec) return;
  const open = sec.classList.contains("open"), snap = sec.dataset.snap || "half";
  if (dir > 0){ if (!open){ sec.dataset.snap = "half"; snapSet(scope, id, "half"); setOpen(scope, id, true); } else if (snap === "half"){ sec.dataset.snap = "full"; snapSet(scope, id, "full"); } }
  else { if (open && snap === "full"){ sec.dataset.snap = "half"; snapSet(scope, id, "half"); } else if (open) setOpen(scope, id, false); } }

// Expand all / Collapse all for one scope: the reset for remembered state
// Boxes inside boxes: opening one builds the boxes in its body, so pass again until nothing changes (a closed box's
// children aren't on the page, so a single pass missed them: found Dec 14 when the sets moved into a Sets group).
function setAll(scope, open){ for (let pass = 0, changed = true; changed && pass < 10; pass++){ changed = false;
  for (const s of document.querySelectorAll("[data-box-scope]")) if (s.dataset.boxScope === scope && s._box && s.dataset.boxProfile !== "column"){ remember(scope, s.dataset.box, open); if (s.classList.contains("open") !== open){ s._box.fill(open); changed = true; } } } }

// the same menu for a page's own ⋯ (the show page's header): opens under the button, in its parent
function menu(btn, items){ style(); const p = btn.parentElement; if (getComputedStyle(p).position === "static") p.style.position = "relative"; openMenu(btn, p, items); }

function setOpen(scope, id, open){ remember(scope, id, open); for (const s of document.querySelectorAll("[data-box-scope]")) if (s.dataset.boxScope === scope && s.dataset.box === id && s._box && s.dataset.boxProfile !== "column" && s.classList.contains("open") !== open) s._box.fill(open); }

// the same small circled mark, for a page's own places outside a box (Setup's list, the Stage tabs)
function mark(text){ style(); return el("span", { class:"boxmark", "aria-hidden":"true" }, String(text)); }
window.Box = { make, mark, isOpen, setOpen, setAll, closeMenu, menu, step, PROFILES };
})();

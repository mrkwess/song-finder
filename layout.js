/* Layout: places a container's cards. It knows nothing about songs, shows or boxes' insides (ENGINES.md).
   Agreed Dec 14 ("cards on a table"; notions 64, 65):
     - position means order: cards flow left to right, then the next row; gaps are left, never filled
       (no "dense" packing: filling a gap would move a card ahead of its turn)
     - a closed card takes one cell; an open card (class "open", from box.js) takes the whole row
     - groups follow the tree: a group is a box whose body is mounted as another layout; nothing extra here
     - order is CONTENT and belongs to the page (for sets, the sheet). This engine never stores it: the page draws
       the cards in its order, and a move comes back through onMove(from, to) for the page to save and redraw.
   Precedent: what the user sees, home-screen widgets and Trello lists; how it's built, CSS Grid with spans
   (Gridstack rejected: it is for free x/y placement).

   PROFILES
     stack  one column, full width (a plain list of boxes)
     grid   cols.phone columns under 700 px wide, cols.desktop at 700 px and over (2 and 4)

   Layout.mount(container, { profile, cols:{ phone, desktop } }) → { profile, detach() }
     Cards are the container's element children, in DOM order.
   Layout.dragFor(container, { onMove(from, to, card) }) → { aim, clear, drop }: the o.drag of gestures.js.
     aim(row, x, y) works out where the card would land (row may be a card or anything inside one, such as an open
     box's header) and marks it; null when the finger is outside the container. drop calls onMove with the card's
     index now and its index after the move, only if it changes.
   Layout.lift(sel): the gestures.js o.item selector for the cards of the layout at sel: a closed card lifts whole,
     an open one by its header (a card doesn't resize under the finger).
   SPLIT (Dec 15, the worktable; decided in lab/worktable.html). Tabs on top, two columns under them. The left column stays
   put; the right one shows whichever tab was tapped. Hold a tab (or a column's header) and drop it on a column to put it
   there; if it was showing on the other side, the two swap. A tap on a column's header closes it and the next tab in
   order that isn't already showing takes its place; nothing left = the other column takes the whole width. Which tab
   shows on which side is VIEW state, remembered per scope ("split.<scope>"); the panes and their order are the page's.
   Precedent: what the user sees, Excel's sheet tabs and a split-screen editor; how it's built, VS Code's editor groups
   (drag a tab into the other group) on a two-track CSS grid.
   Layout.split(container, { scope, panes() → [{ key, label, lead (a node before the label), small, warn }], render(key, side) → node (the column),
       first:{ left, right } (when nothing is remembered), add:{ label, title, run } (a "+" tab at the end),
       onPinnedTap(key) (a tap on the left one's tab),
          stack (Dec 25, folder tabs; lab/tabhead.html): the left pane's tab sits over the left column, the others over the right
            one as folders (front one named, the rest show pane.short); onPinnedTap(key, tab) then opens the page's picker. A tab
            or header dropped on the right-hand row reorders: move(key, null, { before, after }) names the movable tabs beside the
            spot (the left one can be dragged in); nothing drops on a column in this mode.
          reorder:{ movable(key), move(key, index) } (a movable tab or header dropped on the tab strip; index = its place among the
          movable tabs without it; the page saves the order and redraws) }) → { sides(), show(side, key), close(side), redraw(), dragFor(), lift }
     dragFor() → { aim, clear, drop } for gestures.js, for the items in lift (the tabs and the columns' headers): a drop on
     a column puts that pane there. The column's node from render() gets data-side; a tab gets data-pane="<key>".

   Not yet: the desktop grip that resizes an open card in row-height snaps (parked until the set builder is used on desktop). */
(function(){
"use strict";
const PROFILES = { stack:{ cols:{ phone:1, desktop:1 } }, grid:{ cols:{ phone:2, desktop:4 } } };
const css = document.createElement("style");
css.textContent = `
.lay{display:grid;gap:10px;align-items:start;grid-auto-flow:row;grid-template-columns:repeat(var(--lay-p,1),minmax(0,1fr));position:relative}
@media(min-width:700px){.lay{grid-template-columns:repeat(var(--lay-d,1),minmax(0,1fr))}}
.lay>.open,.lay>.lay-wide{grid-column:1/-1}
.laymark{position:absolute;z-index:5;background:var(--acc,#1f6f6b);border-radius:2px;pointer-events:none}
.lay-split{display:flex;flex-direction:column;min-height:0;min-width:0}
.laytabs{position:relative;flex:none;min-width:0;max-width:100%;box-sizing:border-box;display:flex;gap:4px;align-items:flex-end;height:44px;padding:0 4px;overflow-x:auto;scrollbar-width:none;border-bottom:1px solid var(--line,#d9dfdb)}.laytabs::-webkit-scrollbar{display:none}
.laytab{flex:none;height:34px;padding:0 12px;border:1px solid var(--line,#d9dfdb);border-bottom:0;border-radius:10px 10px 0 0;background:var(--bg,#f4f5f2);color:inherit;font:inherit;font-size:15px;white-space:nowrap;cursor:pointer;-webkit-user-select:none;user-select:none}
.laytab small{color:var(--mut,#5d6a64);font-size:12px;margin-left:6px}.laytab.warn small{color:var(--warn,#a86a12);font-weight:600}
.laytab.on{height:42px;background:var(--hd,var(--soft,#e3efed));color:var(--hdink,inherit);font-weight:600;border-color:var(--hd,var(--soft,#e3efed))}.laytab.on small{color:inherit}
.laytab.pin{background:var(--s,#fff);border-color:var(--acc,#1f6f6b);color:var(--acc,#1f6f6b);font-weight:600}.laytab.pin::before{content:"◧ ";font-weight:400}
.laytabs>.laymark{width:4px;top:6px;height:34px}
.laytab.add{font-size:20px;color:var(--acc,#1f6f6b)}.laytab.aim{box-shadow:inset 0 0 0 2px var(--acc,#1f6f6b);background:var(--soft,#e3efed)}
.laycols{flex:1;min-height:0;display:grid;grid-template-columns:repeat(var(--lay-n,2),minmax(0,1fr));gap:6px;padding-top:6px}
.laycols>*{min-height:0;min-width:0}
.lay-stack .laytabs{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:6px;height:48px;padding:0;overflow:visible}
.lay-stack .layrest{display:flex;align-items:flex-end;min-width:0;overflow-x:auto;scrollbar-width:none}.lay-stack .layrest::-webkit-scrollbar{display:none}
.lay-stack .laytab{height:44px;padding:0 4px;display:flex;flex-direction:column;align-items:center;justify-content:center;line-height:1.15;min-width:0;background:var(--bg,#f4f5f2)}
.lay-stack .laytab small{margin:0;font-size:11.5px}.lay-stack .laynm{max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.lay-stack .laytabs>.laytab.pin{height:46px}.lay-stack .laytab.pin::before{content:none}.lay-stack .laytab.pin .laynm::after{content:" ▾"}
.lay-stack .laytab.pin,.lay-stack .laytab.on{height:46px;color:var(--acc,#1f6f6b);font-weight:600;background:var(--soft,#e3efed);border-color:var(--acc,#1f6f6b);border-top-width:4px}
.lay-stack .layrest .laytab{flex:0 0 44px;height:41px}.lay-stack .layrest .laytab.on{flex:1 0 64px;max-width:110px;height:46px}
.lay-stack .layrest .laytab.add{flex:0 0 28px;border:0;background:none;padding:0;height:44px}
.lay-stack .laytab:not(.on):not(.pin) .laynm,.lay-stack .laytab.on .laysh,.lay-stack .laytab.pin .laysh{display:none}
.lay-stack .laycols{padding-top:0}
.lay-stack .laytabs input.inplace{height:46px;width:100%;min-width:0;box-sizing:border-box}.lay-stack .layrest input.inplace{flex:1 1 90px;width:90px}.lay-stack .layrest:has(input.inplace) .add{display:none}
@keyframes laypop{from{transform:translateY(8px) scale(.97)}to{transform:none}}.lay-stack .laycols>.lay-pop{animation:laypop .14s ease-out}.laycols>.lay-aim{box-shadow:0 0 0 3px var(--acc,#1f6f6b);border-radius:10px}`;
let styled = false;
const lift = sel => `${sel}>:not(.open):not(.laymark),${sel}>.open>.boxh`;

function mount(box, o = {}){ if (!styled){ document.head.append(css); styled = true; }
  const pk = PROFILES[o.profile] ? o.profile : "stack", cols = { ...PROFILES[pk].cols, ...(pk === "grid" ? o.cols : null) };
  box.classList.add("lay", "lay-" + pk); box.style.setProperty("--lay-p", cols.phone); box.style.setProperty("--lay-d", cols.desktop);
  return { profile:pk, detach(){ box.classList.remove("lay", "lay-" + pk); box.style.removeProperty("--lay-p"); box.style.removeProperty("--lay-d"); } }; }

// the container's child that holds a node (the card)
const cardOf = (box, n) => { while (n && n.parentElement !== box) n = n.parentElement; return n; };
const cards = box => [...box.children].filter(c => !c.classList.contains("laymark"));

// Where a point falls in reading order: each card that comes before the point counts one. Cards in the same row share
// that row's band (tallest card), so a point under a short card still belongs to its row.
function indexAt(list, x, y){ const rs = list.map(c => c.getBoundingClientRect()), bands = rs.map(r => {
    let bottom = r.bottom; for (const s of rs) if (Math.abs(s.top - r.top) < 3) bottom = Math.max(bottom, s.bottom); return { top:r.top, bottom }; });
  let n = 0; rs.forEach((r, i) => { const b = bands[i]; if (y > b.bottom + 5 || (y >= b.top - 5 && x > r.left + r.width / 2)) n++; }); return n; }

function dragFor(box, o){ const mark = document.createElement("div"); mark.className = "laymark";
  return {
    aim(row, x, y){ const me = cardOf(box, row), B = box.getBoundingClientRect();
      if (!me || x < B.left - 30 || x > B.right + 30 || y < B.top - 30 || y > B.bottom + 30){ mark.remove(); return null; }
      const list = cards(box).filter(c => c !== me), index = indexAt(list, x, y), at = list[index] || list[list.length - 1];
      if (!at){ mark.remove(); return { index:0 }; }
      const r = at.getBoundingClientRect(), after = !list[index], full = r.width > B.width * 0.75;
      // a bar before the card it would land in front of (after the last card at the end); across for full-width cards
      Object.assign(mark.style, full
        ? { left:"0px", width:B.width + "px", height:"4px", top:(after ? r.bottom + 3 : r.top - 7) - B.top + "px" }
        : { width:"4px", height:r.height + "px", top:r.top - B.top + "px", left:(after ? r.right + 3 : r.left - 7) - B.left + "px" });
      box.append(mark); return { index }; },
    clear(){ mark.remove(); },
    drop(row, t){ const me = cardOf(box, row); mark.remove(); if (!me || !t) return; const from = cards(box).indexOf(me);
      if (from !== t.index) o.onMove(from, t.index, me); } }; }

// ---- split
function split(box, o){ if (!styled){ document.head.append(css); styled = true; }
  const KEY = "split." + o.scope, get = () => { try { return JSON.parse(localStorage.getItem(KEY) || "null"); } catch { return null; } };
  const put = v => { try { localStorage.setItem(KEY, JSON.stringify(v)); } catch {} };
  let V = get() || { ...(o.first || {}) };
  box.classList.add("lay-split"); box.classList.toggle("lay-stack", !!o.stack); box.replaceChildren();
  const tabs = document.createElement("div"); tabs.className = "laytabs"; const cols = document.createElement("div"); cols.className = "laycols"; box.append(tabs, cols);
  const keys = () => o.panes().map(p => p.key);
  // each side shows something that exists; the two never show the same; an empty left takes the right's
  function fix(){ const k = keys();
    if (!k.includes(V.left)) V.left = k.find(x => x !== V.right) ?? null;
    if (V.right != null && (!k.includes(V.right) || V.right === V.left)) V.right = k.find(x => x !== V.left) ?? null;
    if (V.left == null && V.right != null){ V.left = V.right; V.right = null; } }
  function drawTabs(){ const old = tabs.querySelector(".layrest"), sl = (old || tabs).scrollLeft; tabs.replaceChildren();
    const rest = o.stack ? Object.assign(document.createElement("div"), { className:"layrest" }) : tabs, list = o.panes();
    if (o.stack) list.sort((a, b) => (b.key === V.left) - (a.key === V.left));   // the left one first; the rest keep their order
    const span = (cls, text) => Object.assign(document.createElement("span"), { className:cls, textContent:text });
    for (const p of list){ const b = document.createElement("button"); b.type = "button"; b.dataset.pane = p.key;
      b.className = "laytab" + (V.right === p.key ? " on" : V.left === p.key ? " pin" : "") + (p.warn ? " warn" : "");
      if (o.stack){ b.setAttribute("aria-label", p.label); b.append(span("laynm", p.label), span("laysh", p.short ?? p.label)); }
      else { if (p.lead) b.append(p.lead); b.append(p.label); }   // lead: a node from the page (e.g. Box.mark); engines don't call each other
      if (p.small != null && p.small !== ""){ const sm = document.createElement("small"); sm.textContent = p.small; b.append(sm); }
      b.addEventListener("click", () => { if (p.key === V.left){ o.onPinnedTap && o.onPinnedTap(p.key, b); return; } show("right", p.key); });
      (o.stack && p.key === V.left ? tabs : rest).append(b); }
    if (o.add){ const a = document.createElement("button"); a.type = "button"; a.className = "laytab add"; a.textContent = o.add.label || "+"; a.setAttribute("aria-label", o.add.title || "Add"); a.addEventListener("click", o.add.run); rest.append(a); }
    if (o.stack) tabs.append(rest);
    rest.scrollLeft = sl; }
  let shown = null;   // stack: the folder that was in front, so a new one pops
  function drawCols(){ const keep = {}; for (const c of cols.children) if (c.dataset.key){ const s = c.querySelector("[data-scroll], .boxb"); if (s) keep[c.dataset.key] = s.scrollTop; }
    cols.replaceChildren(); let n = 0;
    for (const side of ["left", "right"]){ const k = V[side]; if (k == null) continue; const node = o.render(k, side); node.dataset.side = side; node.dataset.key = k; cols.append(node); n++;
      const s = node.querySelector("[data-scroll], .boxb"); if (s && keep[k]) s.scrollTop = keep[k];
      if (o.stack && side === "right"){ if (shown != null && shown !== k) node.classList.add("lay-pop"); shown = k; } }
    cols.style.setProperty("--lay-n", Math.max(1, n)); }
  function redraw(){ fix(); put(V); drawTabs(); drawCols(); }
  function show(side, key){ const other = side === "left" ? "right" : "left"; if (V[side] === key) return;
    if (V[other] === key) V[other] = V[side]; V[side] = key; redraw(); }
  function close(side){ const other = side === "left" ? "right" : "left", k = keys(), i = k.indexOf(V[side]); let next = null;
    for (let d = 1; d < k.length; d++){ const c = k[(i + d) % k.length]; if (c !== V[other]){ next = c; break; } }
    if (next != null) V[side] = next; else V[side] = null; redraw(); return next; }
  // tabs and headers dropped on a column, or (movable ones) on the tab strip to change their order
  function dragFor(){ let aimed = null, mark = null, spin = 0, fx = 0;
    const keyOf = row => row.dataset.pane || (row.closest("[data-side]") || {}).dataset?.key;
    const stop = () => { clearInterval(spin); spin = 0; };
    const unaim = () => { if (aimed) aimed.classList.remove("lay-aim"); aimed = null; if (mark) mark.remove(); mark = null; };
    const clear = () => { unaim(); stop(); };
    // the tabs that can change places, minus the one being dragged
    const strip_ = () => o.stack && tabs.querySelector(".layrest") || tabs;   // stack: only the right-hand row takes a tab
    const others = key => [...strip_().querySelectorAll(".laytab[data-pane]")].filter(b => o.reorder.movable(b.dataset.pane) && b.dataset.pane !== key);
    function onStrip(key){ const list = others(key); if (!list.length) return null;
      const index = list.filter(b => { const r = b.getBoundingClientRect(); return r.left + r.width / 2 < fx; }).length;
      const at = list[index] || list[list.length - 1];
      if (!mark){ mark = document.createElement("div"); mark.className = "laymark"; tabs.append(mark); }
      mark.style.left = (list[index] ? at.offsetLeft - 4 : at.offsetLeft + at.offsetWidth) - (o.stack ? strip_().scrollLeft : 0) + "px";
      return { index }; }
    return {
      aim(row, x, y){ const key = keyOf(row), strip = strip_(), r = strip.getBoundingClientRect(); fx = x; unaim();
        if (o.reorder && o.reorder.movable(key) && x >= r.left && x <= r.right && y >= r.top - 20 && y <= r.bottom + 4){
          // near either end of a strip that's wider than the screen, it scrolls while the finger waits there
          const d = x < r.left + 36 ? -8 : x > r.right - 36 ? 8 : 0;
          if (!d) stop(); else if (!spin) spin = setInterval(() => { if (!strip.isConnected) return stop(); strip.scrollLeft += fx < r.left + 36 ? -8 : 8; if (mark) onStrip(key); }, 30);
          return onStrip(key); }
        stop();
        const t = document.elementFromPoint(x, y), c = t && t.closest(".laycols > [data-side]");
        if (o.stack || !c || !cols.contains(c) || c.dataset.key === key) return null; aimed = c; c.classList.add("lay-aim"); return { side:c.dataset.side }; },
      clear,
      // the index is read again here: the strip may have scrolled since the last aim
      drop(row, t){ const key = keyOf(row); if (t && t.index != null){ const now = onStrip(key); clear(); if (!now) return;
          const from = [...strip_().querySelectorAll(".laytab[data-pane]")].map(b => b.dataset.pane).filter(o.reorder.movable).indexOf(key);
          if (now.index === from) return;   // it was let go where it already sits
          if (!o.stack) return o.reorder.move(key, now.index);
          const list = others(key).map(b => b.dataset.pane); o.reorder.move(key, null, { before:list[now.index], after:list[now.index - 1] }); return; }
        clear(); if (t) show(t.side, key); } }; }
  const sel = box.id ? "#" + box.id : null;
  redraw();
  return { sides:() => ({ left:V.left, right:V.right }), show, close, redraw, dragFor, tabs, cols,
    lift:sel ? `${sel} .laytab[data-pane], ${sel} .laycols > [data-side] > .boxh` : null }; }

window.Layout = { mount, dragFor, lift, split, PROFILES };
})();

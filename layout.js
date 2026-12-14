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
   Not yet: the desktop grip that resizes an open card in row-height snaps (parked until the set builder is used on desktop). */
(function(){
"use strict";
const PROFILES = { stack:{ cols:{ phone:1, desktop:1 } }, grid:{ cols:{ phone:2, desktop:4 } } };
const css = document.createElement("style");
css.textContent = `
.lay{display:grid;gap:10px;align-items:start;grid-auto-flow:row;grid-template-columns:repeat(var(--lay-p,1),minmax(0,1fr));position:relative}
@media(min-width:700px){.lay{grid-template-columns:repeat(var(--lay-d,1),minmax(0,1fr))}}
.lay>.open,.lay>.lay-wide{grid-column:1/-1}
.laymark{position:absolute;z-index:5;background:var(--acc,#1f6f6b);border-radius:2px;pointer-events:none}`;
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

window.Layout = { mount, dragFor, lift, PROFILES };
})();

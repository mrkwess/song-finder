/* select.js: pick several things, then act on them together. Engine only: no song, set or show in here; the page decides what a key is.
 *
 * Precedent, what the user sees: multi-select in Gmail and Google Photos. A mode you turn on, taps tick things, a count shows in the
 * header, the ticks stay while you move around, one action applies to all of them, Done leaves.
 * Precedent, how it's built: a Set of keys the page owns the meaning of (the old SSEL in setlist/index.html), kept in tick order,
 * with the page repainting from one change callback.
 *
 *   const s = Select.make({ profile:"songs", groupsOf: key => ["stage", "set:1"], onChange: s => repaint() });
 *   s.start(); s.toggle(key); s.add(keys); s.remove(keys); s.prune(validKeys); s.stop();
 *   s.on; s.count; s.has(key); s.keys(); s.counts(); s.blocksDrag;
 *
 * A key is any string the page chooses. For songs it is the song's ID, so the same song ticked in the Shortlist and in its set is
 * one pick (a song is in a show once). keys() is in tick order: the order the user ticked them, which a Move to uses. Un-ticking
 * and ticking again puts a key last. add() skips keys already picked and keeps their place.
 * counts(): { group: n }, how many picks are visible in each group (a tab). The page says where a key shows with groupsOf(key);
 * a key in two groups counts in both, and count is still the number of picks.
 * prune(valid): drops picks that are no longer there (a song moved out by another action). Pass the keys that still exist.
 * toggle / add do nothing while the mode is off. stop() clears every pick. onChange fires once per call that changed something.
 *
 * Profiles (ENGINES.md): `songs` is the only one so far. Picks stay across groups, tick order is kept, and drag is off while
 * selecting (`blocksDrag`, which the page's gestures read in their `enabled`). The slots, sets and home states in the page are
 * still the old SSEL and are ported to this engine later, each its own commit; add a profile for each when it is. Until then both
 * exist side by side behind `?wt`, and the old box-scoped bars are retired one commit at a time after Yes's phone check.
 * Not here: any painting, tap handling or bar. The page does those (step 2).
 */
(function () {
  "use strict";
  const PROFILES = { songs: { blockDrag:true } };
  const make = function (o) {
    o = o || {};
    const prof = PROFILES[o.profile || "songs"]; if (!prof) throw new Error("Select: unknown profile " + o.profile);
    const picked = new Set();   // a Set keeps insertion order: the tick order
    const s = { on:false };
    const changed = () => { if (o.onChange) o.onChange(s); };
    s.start = () => { if (s.on) return; s.on = true; changed(); };
    s.stop = () => { if (!s.on && !picked.size) return; s.on = false; picked.clear(); changed(); };
    s.toggle = key => { if (!s.on) return false; if (picked.has(key)) picked.delete(key); else picked.add(key); changed(); return picked.has(key); };
    s.add = keys => { if (!s.on) return 0; let n = 0; for (const k of keys) if (!picked.has(k)){ picked.add(k); n++; } if (n) changed(); return n; };
    s.remove = keys => { let n = 0; for (const k of keys) if (picked.delete(k)) n++; if (n) changed(); return n; };
    s.prune = valid => { const ok = new Set(valid); let n = 0; for (const k of [...picked]) if (!ok.has(k)){ picked.delete(k); n++; } if (n) changed(); return n; };
    s.has = key => picked.has(key);
    s.keys = () => [...picked];
    s.counts = () => { const c = {}; if (o.groupsOf) for (const k of picked) for (const g of o.groupsOf(k) || []) c[g] = (c[g] || 0) + 1; return c; };
    Object.defineProperty(s, "count", { get:() => picked.size });
    Object.defineProperty(s, "blocksDrag", { get:() => s.on && !!prof.blockDrag });
    return s;
  };
  window.Select = { make };
})();

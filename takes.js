/* takes.js: a rehearsal log in, takes and a song length out. Pure: no clock, no page, no sheet in here.
 *
 * Precedent, what the user sees: take lanes in a recording app. Each pass is a take; keep it or throw it away; the good ones count.
 * Precedent, how it's built: the same append-only event log as the Show runs (Runs tab): one row per event, and an "undo" row
 * takes back the event before it. A take is go → (pause → resume)* → stop, or a "discard" row naming it.
 *
 * Takes.events(rows)        rows of one run, in time order, with the undos applied (each "undo" pops the row before it)
 * Takes.replay(rows)        the takes: { id, entry, show, tempo, t0, paused, pa, done, discarded, played } (played in seconds, set at stop)
 * Takes.live(takes)         the take still running (last one, not stopped, not discarded), or null
 * Takes.played(take, nowMs) seconds played so far, pauses left out
 * Takes.median(values)      the plausibility rule shared with the Show runs: 45 s to 20 min, then within 0.6–1.6 of the median;
 *                           { s, n, m, ok(v) } or null when nothing is plausible
 * Takes.estimate(takes, entry, tempo)
 *                           a song's length from its kept takes, each scaled to `tempo` (a take at 120 lasts 120/124 as long at 124);
 *                           { s, n, mine, kept }: s and n missing or 0 when nothing counts; mine = [{ t, v, scaled, counted }]
 *
 * Event values: go (Take, Tempo), pause, resume, stop, discard (Take), undo. Times are ISO strings in `Time`.
 */
(() => {
  const MIN = 45, MAX = 1200, LO = 0.6, HI = 1.6;

  function events(rows) { const ev = []; for (const r of rows) { if (r.Event === "undo") ev.pop(); else ev.push(r); } return ev; }

  function replay(rows) {
    const takes = []; let open = null;
    for (const r of events(rows)) { const T = Date.parse(r.Time);
      if (r.Event === "go") { open = { id:r.Take, entry:r["Entry ID"], show:r["Show ID"] || "", tempo:r.Tempo === "" || r.Tempo == null ? null : +r.Tempo, t0:T, paused:0, pa:null, done:false, discarded:false }; takes.push(open); }
      else if (r.Event === "pause" && open && !open.done) open.pa = T;
      else if (r.Event === "resume" && open && open.pa != null) { open.paused += T - open.pa; open.pa = null; }
      else if (r.Event === "stop" && open && !open.done) { if (open.pa != null) { open.paused += T - open.pa; open.pa = null; } open.played = (T - open.t0 - open.paused) / 1000; open.done = true; }
      else if (r.Event === "discard") { const t = takes.find(x => x.id === r.Take); if (t) t.discarded = true; } }
    return takes; }

  const live = takes => { const t = takes.at(-1); return t && !t.done && !t.discarded ? t : null; };
  const played = (t, nowMs) => (nowMs - t.t0 - t.paused - (t.pa != null ? nowMs - t.pa : 0)) / 1000;

  function median(values) {
    const a = values.filter(x => x >= MIN && x <= MAX).sort((x, y) => x - y); if (!a.length) return null;
    const m = a[a.length >> 1], ok = v => v >= MIN && v <= MAX && v > m * LO && v < m * HI, b = a.filter(ok);
    return { s:b[b.length >> 1], n:b.length, m, ok }; }

  function estimate(takes, entry, tempo) {
    const mine = takes.filter(t => t.entry === entry && t.done && !t.discarded)
      .map(t => ({ t, v:t.tempo && tempo ? t.played * t.tempo / tempo : t.played, scaled:!!(t.tempo && tempo && t.tempo !== tempo) }));
    const md = median(mine.map(x => x.v));
    if (!md) { mine.forEach(x => x.counted = false); return { n:0, mine, kept:mine.length }; }
    mine.forEach(x => x.counted = md.ok(x.v));
    return { s:md.s, n:md.n, mine, kept:mine.length }; }

  window.Takes = { events, replay, live, played, median, estimate };
})();

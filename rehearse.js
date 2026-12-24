/* rehearse.js: the Rehearse screen (Stage takes step 3, Dec 24): time takes of one song, or walk a set.
 *
 * Precedent, what the user sees: take lanes in a recording app. Precedent, how it's built: the same append-only log as the Show
 * runs, read by takes.js. The page owns the data and the drawing helpers; this module owns the screen.
 *
 * Rehearse.draw(parent, o)
 *   o.list      [{ id, title, meta, tempo, res, chart }] the songs, in order; res and chart are optional nodes
 *   o.at        the entry to show (a running take's song wins)
 *   o.run       the run new takes are logged to
 *   o.runs()    the whole Runs log
 *   o.log(run, row)        append one row { Event, "Entry ID", Take, Tempo }; the page adds Show ID, time and saves
 *   o.pick(id)             show another song
 *   o.length(id)           text: what this song counts for in a set
 *   o.offer(msg, restore)  the page's Undo pill
 *   o.redraw()
 * Rehearse.live(rows, run)  the take still running in that run, or null
 *
 * Takes of a song come from every run, so each keeps its run: a discard, and its Undo, go back to that run. Undo takes back
 * the last row of a run, so it only acts while the discard is still that row.
 */
(() => {
  const el = (t, a, ...k) => { const e = document.createElement(t); for (const x in a || {}) x === "class" ? e.className = a[x] : x.startsWith("on") ? e[x] = a[x] : e.setAttribute(x, a[x]); e.append(...k.filter(v => v != null && v !== false && v !== "")); return e; };
  const mmss = s => { s = Math.max(0, Math.round(s)); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"); };
  const inRun = (rows, run) => rows.filter(r => r["Run ID"] === run).sort((a, b) => a.Time.localeCompare(b.Time));
  const live = (rows, run) => Takes.live(Takes.replay(inRun(rows, run)));
  let O = null, timer = 0, swiping = false;

  function takesOf(rows, id) {
    const runs = [...new Set(rows.filter(r => r.Event === "go" && r["Entry ID"] === id).map(r => r["Run ID"]))];
    return runs.flatMap(run => Takes.replay(inRun(rows, run)).filter(t => t.entry === id && t.done && !t.discarded).map(t => ({ ...t, run }))).sort((a, b) => a.t0 - b.t0); }

  function discard(row) {
    const run = row.dataset.run, id = row.dataset.take, entry = row.dataset.entry, o = O;
    o.log(run, { Event:"discard", "Entry ID":entry, Take:id });
    o.offer("Take discarded", () => { const last = inRun(o.runs(), run).at(-1);
      if (last && last.Event === "discard" && last.Take === id) { o.log(run, { Event:"undo", "Entry ID":entry }); O.redraw(); } });
    O.redraw(); }

  function draw(parent, o) {
    O = o; clearInterval(timer);
    const rows = o.runs(), lt = live(rows, o.run);
    const i = Math.max(0, o.list.findIndex(s => s.id === (lt ? lt.entry : o.at))), s = o.list[i];
    const box = el("div", { class:"card", "data-rehearse":"" });
    if (!s) { box.append(el("div", { class:"stg-now" }, "No songs here yet")); parent.append(box); return; }
    const act = (Event, extra) => { o.log(o.run, { Event, "Entry ID":s.id, ...extra }); o.redraw(); };
    const go = () => act("go", { Take:"t-" + Date.now().toString(36) + Math.random().toString(36).slice(2, 6), Tempo:s.tempo || "" });
    box.append(el("div", { class:"stg-now" }, s.title), el("div", { class:"stg-meta" }, s.meta), s.res ? el("div", { style:"margin:8px 0" }, s.res) : null);
    const clock = el("div", { class:"reh-time" + (!lt ? " idle" : lt.pa != null ? " paused" : "") }, "0:00");
    const paint = () => { clock.textContent = lt ? mmss(Takes.played(lt, Date.now())) : "0:00"; };
    paint(); if (lt && lt.pa == null) timer = setInterval(() => { if (!clock.isConnected) return clearInterval(timer); paint(); }, 200);
    box.append(clock);
    const btn = (text, run, cls) => el("button", { type:"button", class:cls || "", onclick:run }, text);
    const btns = el("div", { class:"stg-btns" });
    if (lt) btns.append(btn("Stop", () => act("stop", { Take:lt.id }), "go stop"),
      lt.pa != null ? btn("Resume", () => act("resume", { Take:lt.id })) : btn("Pause", () => act("pause", { Take:lt.id })),
      btn("Retake", () => { o.log(o.run, { Event:"discard", "Entry ID":s.id, Take:lt.id }); go(); }));
    else { const last = Takes.events(inRun(rows, o.run)).at(-1);
      btns.append(btn(last && last.Event === "stop" && last["Entry ID"] === s.id ? "Again" : "Go", go, "go"));
      if (o.list[i + 1]) btns.append(btn("Next: " + o.list[i + 1].title, () => o.pick(o.list[i + 1].id))); }
    box.append(btns, el("div", { class:"stg-meta", "data-length":"", style:"margin-top:10px" }, o.length(s.id)));
    parent.append(box);
    if (s.chart) parent.append(s.chart);

    const mine = takesOf(rows, s.id), est = Takes.estimate(mine, s.id, s.tempo || null), T = el("div", { class:"card stg-list", id:"takelist" });
    mine.forEach((t, n) => { const x = est.mine[n];
      T.prepend(el("div", { class:"slot", "data-take":t.id, "data-run":t.run, "data-entry":s.id }, el("span", { class:"n" }, String(n + 1)),
        el("div", { class:"t" }, el("b", null, mmss(t.played)), el("small", null, [t.tempo ? t.tempo + " bpm" : "no tempo", x.scaled ? mmss(x.v) + " at " + s.tempo : "", x.counted ? "" : "not counted"].filter(Boolean).join(" · "))))); });
    T.prepend(el("p", { class:"mut", style:"margin:0 0 6px" }, mine.length ? "Takes · swipe left to discard" : "No takes yet"));
    parent.append(T);

    if (o.list.length > 1) { const L = el("div", { class:"card stg-list", "data-rehlist":"" });
      o.list.forEach((x, n) => L.append(el("div", { class:"slot" + (n === i ? " cur" : ""), "data-song":x.id, ...(lt ? {} : { onclick:() => o.pick(x.id) }) }, el("span", { class:"n" }, String(n + 1)),
        el("div", { class:"t" }, el("b", null, x.title), el("small", null, o.length(x.id))))));
      parent.append(L); }

    if (!swiping && window.Gestures) { swiping = true; Gestures.attach({ profile:"construct", item:"#takelist [data-take]", actions:{ remove:{ label:() => "Discard", tone:"bad", run:discard } } }); } }

  window.Rehearse = { draw, live };
})();

/* rehearse.js: the Rehearse screen (Stage takes step 3, Dec 24): time takes of one song, or walk a set.
 *
 * Precedent, what the user sees: take lanes in a recording app. Precedent, how it's built: the same append-only log as the Show
 * runs, read by takes.js. The page owns the data and the drawing helpers; this module owns the screen.
 *
 * Rehearse.draw(parent, o)
 *   o.list      [{ id, title, meta, tempo, key, meter, grouping, pulse, res, chart }] the songs, in order; res and chart are optional nodes
 *   o.at        the entry to show (a running take's song wins)
 *   o.run       the run new takes are logged to
 *   o.runs()    the whole Runs log
 *   o.log(run, row)        append one row { Event, "Entry ID", Take, Tempo }; the page adds Show ID, time and saves
 *   o.pick(id)             show another song
 *   o.length(id)           text: what this song counts for in a set
 *   o.setTempo(id, bpm)    save a song's tempo (wheel, Tap, Listen) and redraw
 *   o.offer(msg, restore)  the page's Undo pill
 *   o.redraw()
 * Step 4 (Dec 24): tempo wheel, Tap, Listen, pitch pipe, count-in and click. The sound is made by metronome.js, clicks.js and
 * rhythm.js; this module only says when they run. They stop when the screen is left or the app is put away. Click settings are
 * kept per phone, not in the sheet.
 *
 * Rehearse.live(rows, run)  the take still running in that run, or null
 * Rehearse.beat(song)       { cycle, voice, volume } for the song's click, from this phone's click settings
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

  // ---- the beat, tap and listen (step 4)
  const stored = (k, d) => { try { return { ...d, ...JSON.parse(localStorage.getItem(k)) }; } catch { return d; } };
  const keep = (k, v) => { try { localStorage.setItem(k, typeof v === "string" ? v : JSON.stringify(v)); } catch { /* this visit only */ } };
  const set = stored("rehearse.opts", { countIn:0, click:"Off", vol:6, flash:true, boost:"Off" }), BOOST = { "Off":"", "Beat 1":"one", "Groups":"groups" };   // boost: as on the metronome screen
  const sound = () => { try { const v = localStorage.getItem("rehearse.click"); return Clicks.names.includes(v) ? v : Clicks.names[0]; } catch { return Clicks.names[0]; } };
  const TAPS = Tempo.estimator(), HEARD = Tempo.estimator(), CYCLES = new Map();
  let met = null, ear = null, cin = null, cur = null, taps = 0, tapOff = 0, hits = 0, note = "", opened = false, watch = 0;
  const onScreen = () => !!document.querySelector("[data-rehearse]");
  const dots = n => "\u2022".repeat(Math.min(n, 4));
  // the song's own grouping and pulse; one that doesn't fit its meter falls back to the meter's plain beats
  const cycleOf = s => { const m = s.meter || "4/4", k = [m, s.grouping, s.pulse].join("|");
    if (!CYCLES.has(k)) CYCLES.set(k, Rhythm.cycle(m, s.grouping, s.pulse) || Rhythm.cycle(m, "", s.pulse) || Rhythm.cycle("4/4", "", "off")); return CYCLES.get(k); };
  function quiet() { if (met) met.stop(); cin = null; }
  function halt() { quiet(); if (ear) ear.stop(); clearInterval(watch); watch = 0; }
  function sync() {
    if (!cur) return; const { s, lt } = cur, playing = !!lt && lt.pa == null;
    const audible = set.click === "Take" || (set.click === "Count" && !!cin), bpm = s.tempo || (cin ? 90 : null);
    if (!(bpm && !document.hidden && (cin || (playing && (set.flash || audible))))) { if (met) met.stop(); return; }
    met = met || Metronome.make();
    const p = { bpm, click:set.click === "Take" ? true : set.click === "Count" ? "count" : false, volume:set.vol / 10, cycle:cycleOf(s), voice:Clicks.voice(sound(), BOOST[set.boost]) };
    if (met.running) met.set(p); else met.start({ ...p, count:cin ? cin.n : 0, onBeat:beat, onCountEnd:counted });
  }
  function beat(i) {
    if (!onScreen()) return halt();
    if (cin && i < cin.n) { cin.i = i + 1; const c = document.querySelector(".reh-time"); if (c) c.textContent = cin.i; }
    const d = set.flash && document.querySelector(".reh-beat");
    if (d) { d.classList.add("on"); setTimeout(() => d.classList.remove("on"), 90); }
  }
  const take = s => O.log(O.run, { Event:"go", "Entry ID":s.id, Take:"t-" + Date.now().toString(36) + Math.random().toString(36).slice(2, 6), Tempo:s.tempo || "" });
  function counted() { if (!cin) return; if (!onScreen()) return halt(); const s = cur.s; cin = null; take(s); O.redraw(); }
  function feed(bpm) { if (bpm != null && bpm >= 20 && bpm <= 300 && cur && !cur.lt && !cin) O.setTempo(cur.s.id, bpm); }
  const paintTap = () => { const b = document.querySelector("[data-tap]"); if (b) b.textContent = taps ? "Tap " + dots(taps) : "Tap"; };
  function tap() { if (ear) ear.stop(); const bpm = TAPS.hit(); taps = TAPS.count; paintTap(); clearTimeout(tapOff); tapOff = setTimeout(() => { taps = 0; paintTap(); }, 3500); feed(bpm); }
  const paintEar = () => { const b = document.querySelector("[data-listen]"); if (!b) return; const on = !!ear && ear.running;
    b.textContent = on ? "Listening " + dots(hits) : "Listen"; b.setAttribute("aria-pressed", String(on)); const n = document.querySelector("[data-note]"); if (n) n.textContent = note; };
  function listen() {
    if (ear && ear.running) return ear.stop();
    ear = ear || Listen.mic({ onHit:ms => { hits++; paintEar(); feed(HEARD.hit(ms)); },
      onEnd:why => { note = why === "denied" ? "The microphone isn't allowed for this page." : why === "unsupported" ? "This browser can't listen."
        : why === "idle" && !hits ? "Heard nothing: clap or tap sticks near the phone, then press Listen again." : ""; paintEar(); } });
    document.querySelector(".tonebtn")?.stop(); HEARD.reset(); hits = 0; note = ""; ear.start(); paintEar();
  }
  document.addEventListener("visibilitychange", () => { if (!onScreen()) return; if (document.hidden) { quiet(); if (ear) ear.stop(); } O.redraw(); });

  function controls(s, locked) {
    const pk = (label, node) => el("span", { style:"display:inline-flex;flex-direction:column;align-items:center;gap:4px" }, el("small", { class:"mut" }, label), node);
    const wheel = (value, o) => Roller.make({ layout:"column", value, ...o });
    const save = k => v => { set[k] = v; keep("rehearse.opts", set); sync(); };
    const tempo = el("div", { class:"reh-row", "data-temporow":"" },
      wheel(s.tempo || null, { start:90, min:20, max:300, width:2.6, label:"Tempo of " + s.title + " in beats per minute", onChange:v => O.setTempo(s.id, v) }),
      el("button", { type:"button", "data-tap":"", "aria-label":"Tap the beat to set the tempo", onpointerdown:tap, onclick:e => { if (e.detail === 0) tap(); } }, "Tap"),
      el("button", { type:"button", "data-listen":"", "aria-label":"Listen for claps or sticks to set the tempo", onclick:listen }, "Listen"));
    tempo.inert = locked; if (locked) tempo.style.opacity = ".45";
    const pipe = Tone.button({ key:() => s.key, onPress:() => { if (ear) ear.stop(); } });
    const flash = el("input", { type:"checkbox", onchange:e => save("flash")(e.target.checked) }); flash.checked = set.flash;
    const more = el("details", { class:"card", "data-clickopts":"" }, el("summary", null, "Click"), el("div", { class:"reh-row", style:"margin-top:10px" },
      pk("Count-in", wheel(set.countIn, { values:[0, 1, 2, 4], width:2.4, label:"Count-in beats", onChange:save("countIn") })),
      pk("Click", wheel(set.click, { values:["Off", "Count", "Take"], width:3.4, label:"Click: off, during the count-in only, or during the take", onChange:save("click") })),
      pk("Boost", wheel(set.boost, { values:Object.keys(BOOST), width:4, label:"Boost the accented clicks", onChange:save("boost") })),
      pk("Volume", wheel(set.vol, { min:1, max:10, step:1, width:2.4, label:"Click volume", onChange:save("vol") })),
      pk("Sound", wheel(sound(), { values:Clicks.names, width:3.4, label:"Click sound", onChange:v => { keep("rehearse.click", v); sync(); } })),
      pk("A (Hz)", wheel(Tone.a4(), { min:415, max:466, step:1, width:2.8, label:"Reference pitch: A above middle C, in hertz", onChange:v => { Tone.a4(v); } })),
      el("label", { style:"display:flex;gap:8px;align-items:center;white-space:nowrap" }, flash, "Flash on the beat")));
    more.open = opened; more.ontoggle = () => { opened = more.open; };
    return [el("div", { class:"reh-row" }, tempo, pipe), el("p", { class:"mut", "data-note":"", style:"margin:4px 0 0;text-align:center" }, note), more];
  }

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
    if (!s) { halt(); cur = null; box.append(el("div", { class:"stg-now" }, "No songs here yet")); parent.append(box); return; }
    const act = (Event, extra) => { o.log(o.run, { Event, "Entry ID":s.id, ...extra }); o.redraw(); };
    if (cur && cur.s.id !== s.id) { quiet(); if (ear) ear.stop(); TAPS.reset(); taps = 0; note = ""; }
    cur = { s, lt };
    if (!watch) watch = setInterval(() => { if (!onScreen()) halt(); }, 300);
    // a new take is a new beat 1 (also after Retake); called inside the tap, so the phone lets the click sound
    const go = () => { quiet(); if (ear) ear.stop(); document.querySelector(".tonebtn")?.stop();
      if (set.countIn > 0) cin = { n:set.countIn, i:0 }; else take(s); o.redraw(); };
    box.append(el("div", { class:"stg-now" }, s.title), el("div", { class:"stg-meta" }, s.meta)); if (s.res) box.append(el("div", { style:"margin:8px 0" }, s.res));   // a bare append(null) prints "null"
    const clock = el("div", { class:"reh-time" + (!lt ? " idle" : lt.pa != null ? " paused" : "") }, "0:00");
    const paint = () => { clock.textContent = cin ? cin.i || "\u00b7" : lt ? mmss(Takes.played(lt, Date.now())) : "0:00"; };
    if (cin) clock.className = "reh-time";
    paint(); if (lt && lt.pa == null) timer = setInterval(() => { if (!clock.isConnected) return clearInterval(timer); paint(); }, 200);
    box.append(el("div", { class:"reh-beat", "aria-hidden":"true" }), clock);
    const btn = (text, run, cls) => el("button", { type:"button", class:cls || "", onclick:run }, text);
    const btns = el("div", { class:"stg-btns" });
    if (cin) btns.append(btn("Cancel count-in", () => { quiet(); o.redraw(); }, "go stop"));
    else if (lt) btns.append(btn("Stop", () => act("stop", { Take:lt.id }), "go stop"),
      lt.pa != null ? btn("Resume", () => act("resume", { Take:lt.id })) : btn("Pause", () => act("pause", { Take:lt.id })),
      btn("Retake", () => { o.log(o.run, { Event:"discard", "Entry ID":s.id, Take:lt.id }); go(); }));
    else { const last = Takes.events(inRun(rows, o.run)).at(-1);
      btns.append(btn(last && last.Event === "stop" && last["Entry ID"] === s.id ? "Again" : "Go", go, "go"));
      if (o.list[i + 1]) btns.append(btn("Next: " + o.list[i + 1].title, () => o.pick(o.list[i + 1].id))); }
    box.append(btns, el("div", { class:"stg-meta", "data-length":"", style:"margin-top:10px" }, o.length(s.id)));
    parent.append(box, ...controls(s, !!(lt || cin)));
    if (s.chart) parent.append(s.chart);

    const mine = takesOf(rows, s.id), est = Takes.estimate(mine, s.id, s.tempo || null), T = el("div", { class:"card stg-list", id:"takelist" });
    mine.forEach((t, n) => { const x = est.mine[n];
      T.prepend(el("div", { class:"slot", "data-take":t.id, "data-run":t.run, "data-entry":s.id }, el("span", { class:"n" }, String(n + 1)),
        el("div", { class:"t" }, el("b", null, mmss(t.played)), el("small", null, [t.tempo ? t.tempo + " bpm" : "no tempo", x.scaled ? mmss(x.v) + " at " + s.tempo : "", x.counted ? "" : "not counted"].filter(Boolean).join(" · "))))); });
    T.prepend(el("p", { class:"mut", style:"margin:0 0 6px" }, mine.length ? "Takes · swipe left to discard" : "No takes yet"));
    parent.append(T);

    if (o.list.length > 1) { const L = el("div", { class:"card stg-list", "data-rehlist":"" });
      o.list.forEach((x, n) => L.append(el("div", { class:"slot" + (n === i ? " cur" : ""), "data-song":x.id, ...(lt || cin ? {} : { onclick:() => o.pick(x.id) }) }, el("span", { class:"n" }, String(n + 1)),
        el("div", { class:"t" }, el("b", null, x.title), el("small", null, o.length(x.id))))));
      parent.append(L); }

    if (!swiping && window.Gestures) { swiping = true; Gestures.attach({ profile:"construct", item:"#takelist [data-take]", actions:{ remove:{ label:() => "Discard", tone:"bad", run:discard } } }); }
    sync(); paintTap(); paintEar(); }

  // how a song's click sounds, for other screens that count it (showclick.js)
  const beatOf = s => ({ cycle:cycleOf(s), voice:Clicks.voice(sound(), BOOST[set.boost]), volume:set.vol / 10 });
  window.Rehearse = { draw, live, beat:beatOf };
})();

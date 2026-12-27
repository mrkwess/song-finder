/* tonescreen.js: the tone generator's screen. tonegen.js makes the sound, pitch.js the notes; this is the controls.
 * Moved out of lab/tone.html (Dec 27) so the app and the lab page share one copy. Needs roller.js, pitch.js, tonegen.js.
 *
 *   ToneScreen.mount(parent)   draws it (opens silent the first time; settings are kept while the page is open)
 *   ToneScreen.stop()          silences it. Leaving the screen doesn't: it sounds until you press Stop (Yes, Dec 27)
 */
(function () {
"use strict";
let G = null, root = null;
const CSS = '.tg #head{position:sticky;top:0;z-index:2;background:var(--bg);padding:10px 0;border-bottom:1px solid var(--line);display:flex;gap:12px;align-items:center}.tg #read{flex:1;min-width:0}.tg #hz{font-size:26px;font-weight:650;font-variant-numeric:tabular-nums;line-height:1.15}.tg #near{color:var(--mut);font-size:14px;font-variant-numeric:tabular-nums}.tg h2{font-size:13px;color:var(--mut);margin:16px 0 6px;font-weight:600;display:flex;justify-content:space-between}.tg h2 span{font-variant-numeric:tabular-nums;font-weight:400}.tg .row{display:grid;gap:6px;grid-auto-flow:column;grid-auto-columns:1fr}.tg .g3{grid-auto-flow:row;grid-template-columns:repeat(3,1fr)}.tg .g8{grid-auto-flow:row;grid-template-columns:repeat(8,1fr)}.tg button,.tg select,.tg input:not([type=range]){font:inherit;min-width:0;padding:11px 4px;border:1px solid var(--line);border-radius:10px;background:var(--s);color:var(--ink);touch-action:manipulation}.tg button.on{background:var(--acc);border-color:var(--acc);color:var(--bg)}.tg button:disabled,.tg select:disabled{opacity:.4}.tg #go{width:112px;padding:15px 4px;font-weight:600}.tg input[type=range]{width:100%;height:32px;margin:0;accent-color:var(--acc)}.tg #typed{width:100%;padding:11px;font-weight:600}.tg .cols{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.tg .cols>div{font-size:12px;color:var(--mut);text-align:center}.tg .cols .roller{display:flex;color:var(--ink);font-size:16px}.tg .roller.col .rv{background:var(--s)}.tg .two{display:grid;grid-template-columns:2fr 1fr;gap:6px}.tg .two label{font-size:12px;color:var(--mut)}.tg .two select{width:100%;padding:11px 8px;margin-top:3px}.tg .note{color:var(--mut);font-size:13px;margin:6px 0 0}';
const HTML = '<div id="head"><div id="read" role="status"><div id="hz"></div><div id="near"></div></div><button id="go" type="button">Start</button></div>\n<h2>Set the pitch by</h2><div class="row" id="by"></div>\n<section id="byNote"><div class="cols" id="cols" style="margin-top:10px"></div>\n<div class="two" style="margin-top:10px"><label>Temperament<select id="temper"></select></label><label>Built on<select id="root"></select></label></div></section>\n<section id="byHz" hidden><div style="margin-top:10px"><input id="typed" inputmode="decimal" autocomplete="off" aria-label="Frequency in hertz"></div>\n<input id="sweep" type="range" min="0" max="1" step="0.0005" aria-label="Sweep the frequency"><div class="row" id="fine"></div></section>\n<h2>Partial <span id="pinfo"></span></h2><div class="row g8" id="partial"></div>\n<h2>Source</h2><div class="row g3" id="source"></div><p class="note" id="nopitch" hidden>Noise has no pitch. Choose the Band filter to aim it with the pitch controls.</p>\n<h2>Filter</h2><div class="row" id="filter"></div>\n<section id="fset"><h2 id="cuth">Cutoff <span id="cutv"></span></h2><input id="cut" type="range" min="0" max="1" step="0.001" aria-label="Filter cutoff"><p class="note" id="follow" hidden>The band is centred on the pitch.</p>\n<h2 id="resh">Resonance</h2><input id="res" type="range" min="0" max="1" step="0.01" aria-label="Resonance"></section>\n<h2>Volume <span id="volv"></span></h2><input id="vol" type="range" min="0" max="10" step="0.5" aria-label="Volume">\n<p class="note">Turn the PA or headphones down before you press Start. No sound? Turn off the phone\'s silent switch.</p>';
let release = null, seen = false, poke = null, lock = null;
// the screen stays awake while it sounds; kept outside mount so Stop still releases it after you've left and come back
async function awake(on) { try { if (on) { if (!lock) { lock = await navigator.wakeLock.request("screen"); lock.addEventListener("release", () => { lock = null; }); } if (!G.playing) awake(false); } else if (lock) { const l = lock; lock = null; await l.release(); } } catch (e) { /* not every browser can */ } }
const S = { by:"note", note:9, octave:4, a4:440, temperament:"equal", root:0, hz:440, partial:1, source:"sine", filter:"off", cutoff:1000, resonance:0, volume:3 };
function mount(parent) {
  G = G || ToneGen.make();
  if (!document.getElementById("tg-css")) { const st = document.createElement("style"); st.id = "tg-css"; st.textContent = CSS; document.head.append(st); }
  root = document.createElement("div"); root.className = "tg"; root.innerHTML = HTML; parent.append(root);
const $ = id => root.querySelector('#' + id), LOW = ToneGen.LOW, HIGH = ToneGen.HIGH;
// the pitch as set (by note or by hertz) is the fundamental; the partial multiplies it
const base = () => S.by === "note" ? Pitch.hz(S) : S.hz, sounding = () => Pitch.partial(base(), S.partial);
const inRange = f => f >= LOW && f <= HIGH, toSlide = f => Math.log(f / LOW) / Math.log(HIGH / LOW), fromSlide = x => LOW * Math.pow(HIGH / LOW, x);
const show = f => f >= 1000 ? f.toFixed(1) : f.toFixed(2);
const noteText = f => { const n = Pitch.nearest(f, S.a4), c = Math.round(n.cents * 10) / 10; return n.name + n.octave + (c ? ` ${c > 0 ? "+" : "−"}${Math.abs(c)} cents` : ""); };
function row(id, list, key) {
  $(id).replaceChildren(...list.map(([val, text]) => { const b = document.createElement("button"); b.type = "button"; b.textContent = text; b.dataset.v = val;
    b.onclick = () => { if (key === "by") return setBy(val); S[key] = val; paint(); }; return b; })); }
function setBy(v) {
  if (v === S.by) return;
  if (v === "hz") S.hz = Math.min(HIGH, Math.max(LOW, base()));
  else { const n = Pitch.nearest(S.hz, S.a4); S.note = n.note; S.octave = Math.max(0, Math.min(9, n.octave)); }
  S.by = v; rollers(); paint(); $("go").textContent = G.playing ? "Stop" : "Start"; $("go").classList.toggle("on", G.playing);
}
function rollers() {
  const col = (name, o) => { const l = document.createElement("div"); l.append(name, Roller.make(Object.assign({ layout:"column", label:name }, o))); return l; };
  $("cols").replaceChildren(
    col("Note", { values:Pitch.names, value:Pitch.names[S.note], onChange:v => { S.note = Pitch.names.indexOf(v); paint(); } }),
    col("Octave", { min:0, max:9, value:S.octave, onChange:v => { S.octave = +v; paint(); } }),
    col("A4 =", { min:415, max:466, value:S.a4, onChange:v => { S.a4 = +v; paint(); } }));
}
function setHz(f) { if (!(f > 0)) return paint(); S.hz = Math.min(HIGH, Math.max(LOW, f)); paint(); }
poke = setHz;
function paint() {
  while (S.partial > 1 && Pitch.partial(base(), S.partial) > HIGH) S.partial--;
  const f = Math.max(LOW, sounding()), noisy = S.source === "white" || S.source === "pink", follows = ToneGen.follows(S);
  G.set({ hz:f, source:S.source, filter:S.filter, cutoff:S.cutoff, resonance:S.resonance, volume:S.volume / 10 });
  $("hz").textContent = noisy && !follows ? (S.source === "white" ? "White noise" : "Pink noise") : show(f) + " Hz";
  $("near").textContent = noisy && !follows ? "all frequencies" : sounding() < LOW ? `lowest is ${LOW} Hz` : noteText(f) + (follows ? " (noise band)" : "");
  for (const [id, key] of [["by", "by"], ["partial", "partial"], ["source", "source"], ["filter", "filter"]])
    for (const b of $(id).children) { const on = b.dataset.v === String(S[key]); b.classList.toggle("on", on); b.setAttribute("aria-pressed", on); }
  for (const b of $("partial").children) b.disabled = !inRange(Pitch.partial(base(), +b.dataset.v)) && +b.dataset.v > 1;
  $("pinfo").textContent = S.partial > 1 ? `${S.partial} × ${show(base())} Hz` : "1 = the pitch itself";
  $("byNote").hidden = S.by !== "note"; $("byHz").hidden = S.by !== "hz";
  $("temper").value = S.temperament; $("root").value = S.root; $("root").disabled = S.temperament === "equal";
  if (document.activeElement !== $("typed")) $("typed").value = String(+S.hz.toFixed(2));
  $("sweep").value = toSlide(S.hz); $("nopitch").hidden = !noisy || follows;
  $("fset").hidden = S.filter === "off"; $("cut").hidden = $("cuth").hidden = follows; $("follow").hidden = !follows;
  $("cut").value = toSlide(S.cutoff); $("cutv").textContent = Math.round(S.cutoff) + " Hz"; $("resh").textContent = S.filter === "bandpass" ? "Narrowness" : "Resonance";
  $("res").value = S.resonance; $("vol").value = S.volume; $("volv").textContent = S.volume;
}
row("by", [["note", "Note"], ["hz", "Hertz"]], "by");
row("source", [["sine", "Sine"], ["triangle", "Triangle"], ["square", "Square"], ["sawtooth", "Saw"], ["white", "White noise"], ["pink", "Pink noise"]], "source");
row("filter", [["off", "Off"], ["lowpass", "Low"], ["bandpass", "Band"], ["highpass", "High"]], "filter");
row("partial", Array.from({ length:16 }, (_, i) => [i + 1, i + 1]), "partial");
for (const b of $("partial").children) b.onclick = () => { S.partial = +b.dataset.v; paint(); };
$("fine").replaceChildren(...[-10, -1, -0.1, 0.1, 1, 10].map(d => { const b = document.createElement("button"); b.type = "button"; b.textContent = (d > 0 ? "+" : "−") + Math.abs(d); b.onclick = () => setHz(+(S.hz + d).toFixed(3)); return b; }));
$("temper").replaceChildren(...Pitch.temperaments.map(t => new Option(t.name, t.id))); $("root").replaceChildren(...Pitch.names.map((n, i) => new Option(n, i)));
$("temper").onchange = e => { S.temperament = e.target.value; paint(); }; $("root").onchange = e => { S.root = +e.target.value; paint(); };
$("sweep").oninput = e => setHz(fromSlide(+e.target.value)); $("cut").oninput = e => { S.cutoff = fromSlide(+e.target.value); paint(); };
$("res").oninput = e => { S.resonance = +e.target.value; paint(); }; $("vol").oninput = e => { S.volume = +e.target.value; paint(); };
$("typed").addEventListener("keydown", e => { if (e.key === "Enter") e.target.blur(); }); $("typed").addEventListener("focus", e => e.target.select());
$("typed").addEventListener("blur", e => { const f = parseFloat(e.target.value.replace(",", ".")); setTimeout(() => setHz(f)); });
// keep the screen awake while it sounds (it plays until stopped); not every browser can
release = on => awake(!!on);
if (!seen) { seen = true; document.addEventListener("visibilitychange", () => { if (!document.hidden && G.playing) release && release(true); }); }
$("go").onclick = () => { if (G.playing) G.stop(); else G.start(); $("go").textContent = G.playing ? "Stop" : "Start"; $("go").classList.toggle("on", G.playing); awake(G.playing); };
rollers(); paint(); $("go").textContent = G.playing ? "Stop" : "Start"; $("go").classList.toggle("on", G.playing);
}

function stop() { if (G && G.playing) G.stop(); if (release) release(); }
window.ToneScreen = { mount, stop, get generator() { return G; }, setHz: f => poke(f) };   // the last two: for tests
})();

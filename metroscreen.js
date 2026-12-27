/* metroscreen.js: the metronome's screen. metronome.js keeps the beat, rhythm.js turns meter, grouping and pulse into clicks,
 * clicks.js sounds them, tempo.js and listen.js hear the tempo; this is the controls. Needs those five and roller.js.
 *
 * Precedent, what the user sees: metronome apps with beat grouping, subdivisions, tap and count-in.
 *
 *   MetroScreen.mount(parent)   draws it. Settings are kept on the device; the sound is shared with Rehearse.
 *   MetroScreen.stop()          silences it. Leaving the screen doesn't: it runs until you press Stop (Yes, Dec 27)
 */
(function () {
"use strict";
const METERS = ["2/4", "3/4", "4/4", "5/4", "5/8", "6/8", "7/8", "12/8"];
const PULSE = { off:"Off", "8":"8ths", "3":"Triplets", "16":"16ths" }, BOOST = { "Off":"", "Beat 1":"one", "Groups":"groups" };
const get = k => { try { return localStorage.getItem(k); } catch { return null; } };
const put = (k, v) => { try { localStorage.setItem(k, v); } catch { /* this visit only */ } };
let S = null, met = null, ear = null, lock = null, ui = null, hits = 0, note = "", cin = 0, count = 0;
const TAPS = Tempo.estimator(), HEARD = Tempo.estimator(), CYCLES = new Map();
const load = () => { let o = {}; try { o = JSON.parse(get("metro.opts")) || {}; } catch { /* defaults */ }
  return { bpm:90, meter:"4/4", grouping:"", pulse:"off", countIn:0, click:"On", boost:"Off", flash:true, vol:6, ...o }; };
const save = () => put("metro.opts", JSON.stringify(S));
const sound = () => Clicks.names.includes(get("rehearse.click")) ? get("rehearse.click") : Clicks.names[0];
const playing = () => !!met && met.running;
const listening = () => !!ear && ear.running;
// one object per rhythm, so metronome.js can tell when it changes
function cycleOf() { const k = [S.meter, S.grouping, S.pulse].join("|");
  if (!CYCLES.has(k)) CYCLES.set(k, Rhythm.cycle(S.meter, S.grouping, S.pulse) || Rhythm.cycle("4/4", "", "off")); return CYCLES.get(k); }
const params = () => ({ bpm:S.bpm, click:S.click === "On" ? true : S.click === "Count-in" ? "count" : false, volume:S.vol / 10,
  cycle:cycleOf(), voice:Clicks.voice(sound(), BOOST[S.boost]) });
function paint() { if (!ui) return;
  ui.go.textContent = playing() ? "Stop" : "Start"; ui.go.classList.toggle("on", playing());
  ui.count.textContent = playing() && count ? count : "";
  ui.listen.textContent = listening() ? "Listening " + "\u2022".repeat(Math.min(hits, 4)) : "Listen";
  ui.listen.setAttribute("aria-pressed", String(listening()));
  ui.listen.disabled = playing();   // the mic would hear the click
  ui.note.textContent = note; }
async function awake(on) { try { if (on && !lock) { lock = await navigator.wakeLock.request("screen"); lock.addEventListener("release", () => { lock = null; }); if (!playing()) awake(false); }
  else if (!on && lock) { const l = lock; lock = null; await l.release(); } } catch { /* not every browser can */ } }
function beat(i, accent) {
  count = i < cin ? i + 1 : 0;
  if (!ui || !ui.go.isConnected) return;
  ui.count.textContent = count || "";
  if (!S.flash) return;
  const d = ui.dot; d.classList.add("on"); d.classList.toggle("one", accent); setTimeout(() => d.classList.remove("on", "one"), 90); }
function stop() { if (met) met.stop(); count = 0; awake(false); paint(); }
function toggle() { if (playing()) return stop(); if (listening()) ear.stop(); met = met || Metronome.make(); cin = S.countIn; count = 0;
  met.start({ ...params(), count:cin, onBeat:beat }); awake(true); paint(); }
function change(k, v) { S[k] = v; save(); if (playing()) met.set(params()); }
let draw = () => {};
function heard(bpm) { if (bpm != null && bpm >= 20 && bpm <= 300) { change("bpm", Math.round(bpm)); draw(); } }
function listen() {
  if (listening()) return ear.stop();
  ear = ear || Listen.mic({ onHit:ms => { hits++; heard(HEARD.hit(ms)); paint(); },
    onEnd:why => { note = why === "denied" ? "The microphone isn't allowed for this page." : why === "unsupported" ? "This browser can't listen."
      : why === "idle" && !hits ? "Heard nothing: clap or tap sticks near the phone, then press Listen again." : ""; paint(); } });
  HEARD.reset(); hits = 0; note = ""; ear.start(); paint(); }
document.addEventListener("visibilitychange", () => { if (document.hidden) { if (listening()) ear.stop(); } else if (playing()) awake(true); });

const CSS = ".ms{display:grid;gap:14px;justify-items:center}.ms .mdot{width:44px;height:44px;border-radius:50%;background:var(--line);display:grid;place-items:center;font-weight:700;font-size:22px}.ms .mdot.on{background:var(--mut)}.ms .mdot.on.one{background:var(--acc)}" +
  ".ms .mrow{display:flex;gap:16px;align-items:flex-end;justify-content:center;flex-wrap:wrap}.ms .mpk{display:inline-flex;flex-direction:column;align-items:center;gap:4px}" +
  ".ms .mgo{width:100%;font-size:24px;font-weight:600;padding:20px}.ms .mgo.on{background:var(--acc);border-color:var(--acc);color:var(--bg)}.ms [data-mtap],.ms [data-mlisten]{font-size:18px;padding:14px 28px;touch-action:manipulation;user-select:none}" +
  ".ms label{display:flex;gap:8px;align-items:center}.ms p{margin:0;text-align:center}";

function mount(parent) {
  S = S || load();
  if (!document.getElementById("ms-css")) { const st = document.createElement("style"); st.id = "ms-css"; st.textContent = CSS; document.head.append(st); }
  const h = (tag, cls, ...kids) => { const e = document.createElement(tag); if (cls) e.className = cls; e.append(...kids); return e; };
  const pk = (label, node) => h("span", "mpk", h("small", "mut", label), node);
  const wheel = (value, o) => Roller.make({ layout:"column", value, ...o });
  const button = (text, attr) => { const b = h("button", "", text); b.type = "button"; if (attr) b.dataset[attr] = ""; return b; };
  const tempoBox = h("span", "mpk"), groupBox = h("span", "mpk"), pulseBox = h("span", "mpk");
  const drawTempo = () => tempoBox.replaceChildren(h("small", "mut", "Tempo"), wheel(S.bpm, { min:20, max:300, width:3.4, label:"Tempo in beats per minute", onChange:v => change("bpm", +v) }));
  // the pulses on offer depend on the grouping, and the groupings on the meter
  const drawPulse = () => { const list = Rhythm.pulses(S.meter, S.grouping); if (!list.includes(S.pulse)) change("pulse", "off");
    pulseBox.replaceChildren(h("small", "mut", "Pulse"), wheel(S.pulse, { values:list, format:v => PULSE[v], width:4.6, label:"Pulse: subdivision clicks", onChange:v => change("pulse", v) })); };
  const drawGroup = () => { const list = Rhythm.options(S.meter); if (S.grouping && !list.includes(S.grouping)) change("grouping", "");
    groupBox.replaceChildren(h("small", "mut", "Grouping"), wheel(S.grouping || list[0], { values:list, width:7.2, label:"Grouping of the beats", onChange:v => { change("grouping", v); drawPulse(); } }));
    drawPulse(); };
  draw = drawTempo; drawTempo(); drawGroup();
  const tap = () => { if (listening()) ear.stop(); heard(TAPS.hit()); };
  const tapB = button("Tap", "mtap"); tapB.onpointerdown = tap; tapB.onclick = e => { if (e.detail === 0) tap(); };
  const listenB = button("Listen", "mlisten"); listenB.onclick = listen;
  const go = button(""); go.className = "mgo"; go.onclick = toggle;
  const dot = h("div", "mdot"); dot.setAttribute("aria-hidden", "true");
  const flash = h("input"); flash.type = "checkbox"; flash.checked = S.flash; flash.onchange = () => change("flash", flash.checked);
  const noteP = h("p", "mut");
  ui = { go, dot, count:dot, listen:listenB, note:noteP };
  parent.append(h("div", "ms", dot,
    h("div", "mrow", tempoBox, tapB, listenB), noteP,
    h("div", "mrow", pk("Meter", wheel(S.meter, { values:METERS, width:3, label:"Meter", onChange:v => { change("meter", v); change("grouping", ""); drawGroup(); } })), groupBox, pulseBox),
    go,
    h("div", "mrow", pk("Count-in", wheel(S.countIn, { values:[0, 1, 2, 4], width:2.4, label:"Count-in beats", onChange:v => change("countIn", +v) })),
      pk("Click", wheel(S.click, { values:["On", "Count-in", "Off"], width:4.6, label:"Click: on, during the count-in only, or off", onChange:v => change("click", v) })),
      pk("Boost", wheel(S.boost, { values:Object.keys(BOOST), width:4, label:"Boost the accented clicks", onChange:v => change("boost", v) }))),
    h("div", "mrow", pk("Volume", wheel(S.vol, { min:1, max:10, step:1, width:2.4, label:"Click volume", onChange:v => change("vol", +v) })),
      pk("Sound", wheel(sound(), { values:Clicks.names, width:3.4, label:"Click sound", onChange:v => { put("rehearse.click", v); if (playing()) met.set(params()); } })),
      h("label", "", flash, "Flash on the beat"))));
  paint();
}
window.MetroScreen = { mount, stop, get playing() { return playing(); }, get state() { return { ...S }; } };
})();

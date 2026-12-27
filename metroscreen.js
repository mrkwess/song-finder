/* metroscreen.js: the metronome's screen. metronome.js keeps the beat, rhythm.js reads the meter, clicks.js sounds it,
 * tempo.js hears the taps; this is the controls. Needs those four and roller.js.
 *
 * Precedent, what the user sees: every metronome app: a big tempo, beats per bar, Tap, Start.
 *
 *   MetroScreen.mount(parent)   draws it, silent. Tempo, meter and volume are kept on the device; the sound is Rehearse's.
 *   MetroScreen.stop()          silences it: the app calls this when you leave the screen
 */
(function () {
"use strict";
const METERS = ["2/4", "3/4", "4/4", "5/4", "6/8", "7/8", "12/8"];
const get = k => { try { return localStorage.getItem(k); } catch { return null; } };
const put = (k, v) => { try { localStorage.setItem(k, v); } catch { /* this visit only */ } };
let S = null, met = null, lock = null, btn = null, dot = null;
const load = () => { let o = {}; try { o = JSON.parse(get("metro.opts")) || {}; } catch { /* defaults */ } return { bpm:90, meter:"4/4", vol:6, ...o }; };
const save = () => put("metro.opts", JSON.stringify(S));
const sound = () => Clicks.names.includes(get("rehearse.click")) ? get("rehearse.click") : Clicks.names[0];
const playing = () => !!met && met.running;
const params = () => ({ bpm:S.bpm, click:true, volume:S.vol / 10, cycle:Rhythm.cycle(S.meter, "", "off"), voice:Clicks.voice(sound()) });
function paint() { if (!btn) return; btn.textContent = playing() ? "Stop" : "Start"; btn.classList.toggle("on", playing()); }
async function awake(on) { try { if (on && !lock) { lock = await navigator.wakeLock.request("screen"); lock.addEventListener("release", () => { lock = null; }); if (!playing()) awake(false); }
  else if (!on && lock) { const l = lock; lock = null; await l.release(); } } catch { /* not every browser can */ } }
function beat(i, accent) { if (!dot || !dot.isConnected) return; dot.classList.add("on"); dot.classList.toggle("one", accent); setTimeout(() => dot.classList.remove("on", "one"), 90); }
function stop() { if (met) met.stop(); awake(false); paint(); }
function toggle() { if (playing()) return stop(); met = met || Metronome.make(); met.start({ ...params(), onBeat:beat }); awake(true); paint(); }
function change(k, v) { S[k] = v; save(); if (playing()) met.set(params()); }
document.addEventListener("visibilitychange", () => { if (!document.hidden && playing()) awake(true); });

const CSS = ".ms{display:grid;gap:14px;justify-items:center}.ms .mdot{width:44px;height:44px;border-radius:50%;background:var(--line)}.ms .mdot.on{background:var(--mut)}.ms .mdot.on.one{background:var(--acc)}" +
  ".ms .mrow{display:flex;gap:16px;align-items:flex-end;justify-content:center;flex-wrap:wrap}.ms .mpk{display:inline-flex;flex-direction:column;align-items:center;gap:4px}" +
  ".ms .mgo{width:100%;font-size:24px;font-weight:600;padding:20px}.ms .mgo.on{background:var(--acc);border-color:var(--acc);color:var(--bg)}.ms [data-mtap]{font-size:18px;padding:14px 28px;touch-action:manipulation;user-select:none}";

function mount(parent) {
  S = S || load();
  if (!document.getElementById("ms-css")) { const st = document.createElement("style"); st.id = "ms-css"; st.textContent = CSS; document.head.append(st); }
  const h = (tag, cls, ...kids) => { const e = document.createElement(tag); if (cls) e.className = cls; e.append(...kids); return e; };
  const pk = (label, node) => h("span", "mpk", h("small", "mut", label), node);
  const wheel = (value, o) => Roller.make({ layout:"column", value, ...o });
  const tempoBox = h("span", "mpk");
  const drawTempo = () => tempoBox.replaceChildren(h("small", "mut", "Tempo"), wheel(S.bpm, { min:20, max:300, width:3.4, label:"Tempo in beats per minute", onChange:v => change("bpm", +v) }));
  drawTempo();
  const taps = Tempo.estimator();
  const tap = () => { const bpm = taps.hit(); if (bpm != null && bpm >= 20 && bpm <= 300) { change("bpm", Math.round(bpm)); drawTempo(); } };
  const tapB = h("button", "", "Tap"); tapB.type = "button"; tapB.dataset.mtap = ""; tapB.onpointerdown = tap; tapB.onclick = e => { if (e.detail === 0) tap(); };
  btn = h("button", "mgo"); btn.type = "button"; btn.onclick = toggle;
  dot = h("div", "mdot"); dot.setAttribute("aria-hidden", "true");
  parent.append(h("div", "ms", dot,
    h("div", "mrow", tempoBox, pk("Meter", wheel(S.meter, { values:METERS, width:3, label:"Meter", onChange:v => change("meter", v) }))),
    tapB, btn,
    h("div", "mrow", pk("Volume", wheel(S.vol, { min:1, max:10, step:1, width:2.4, label:"Click volume", onChange:v => change("vol", +v) })),
      pk("Sound", wheel(sound(), { values:Clicks.names, width:3.4, label:"Click sound", onChange:v => { put("rehearse.click", v); if (playing()) met.set(params()); } })))));
  paint();
}
window.MetroScreen = { mount, stop, get playing() { return playing(); }, get state() { return { ...S }; } };
})();

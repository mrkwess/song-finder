/* tunerscreen.js: the tuner's screen. tuner.js hears the note, pitch.js names it; this is the needle and the controls.
 * The app and lab/tuner.html share this one copy. Needs pitch.js, spectrum.js, mic.js, tuner.js.
 *
 *   TunerScreen.mount(parent, o)   draws it and, unless o.auto is false, starts listening. o: { auto, onRead(read), onEnd(reason),
 *                                  sound:{ playing(), stop() } } : other sound in the app; if it's playing, a Stop sound button shows.
 *   TunerScreen.start();  .stop();  .running;  .size = 4096 (window length);  .label() -> "Guitar A2" (for the lab's measure lines)
 *
 * It listens only while its screen shows: the app calls stop() on leaving, and it stops while the page is hidden.
 * The last instrument is kept on the device; a locked string is not.
 */
(function () {
"use strict";
const KEY = "tuner.inst";
const get = () => { try { return localStorage.getItem(KEY); } catch { return null; } };
const put = v => { try { localStorage.setItem(KEY, v); } catch {} };
const CSS = ".tu{text-align:center}.tu .trow{display:flex;gap:8px;justify-content:center;margin-top:12px;flex-wrap:wrap}" +
  ".tu select{width:auto}.tu button,.tu select{min-height:44px}.tu .tstrings button{padding:8px 0;flex:1;min-width:44px}" +
  ".tu .tstrings button[aria-pressed=true]{background:var(--acc);border-color:var(--acc);color:var(--bg)}.tu .tstrings button.heard{border-color:var(--acc);box-shadow:0 0 0 2px var(--acc)}" +
  ".tu svg{display:block;width:100%;max-width:340px;margin:8px auto 0}.tu path,.tu line{fill:none;stroke:var(--line);stroke-width:2}" +
  ".tu text{fill:var(--mut);font-size:11px;text-anchor:middle}.tu .needle{transform-origin:160px 170px;transition:transform .12s linear}" +
  ".tu .needle line{stroke:var(--acc);stroke-width:4;stroke-linecap:round}.tu svg.intune path{stroke:var(--acc);stroke-width:5}" +
  ".tu .tnote{font-size:72px;font-weight:700;line-height:1.1}.tu .tturn{font-weight:600;min-height:1.4em}" +
  ".tu .tinfo{color:var(--mut);font-variant-numeric:tabular-nums;min-height:1.4em}";
const median = a => { const s = [...a].sort((x, y) => x - y); return s[s.length >> 1]; };
const noteName = m => Pitch.names[m % 12] + (Math.floor(m / 12) - 1);
// the dial: -50..+50 cents drawn as -60..+60 degrees around (160,170)
const at = (c, r) => { const a = c * 1.2 * Math.PI / 180; return [(160 + r * Math.sin(a)).toFixed(1), (170 - r * Math.cos(a)).toFixed(1)]; };
function dial() {
  let s = `<path d="M ${at(-50, 140)} A 140 140 0 0 1 ${at(50, 140)}"/>`;
  for (let c = -50; c <= 50; c += 10) { const a = at(c, c ? 132 : 122), b = at(c, 140); s += `<line x1="${a[0]}" y1="${a[1]}" x2="${b[0]}" y2="${b[1]}"/>`; }
  for (const c of [-50, -25, 0, 25, 50]) s += `<text x="${at(c, 155)[0]}" y="${at(c, 155)[1]}">${c > 0 ? "+" + c : c}</text>`;
  return s + '<g class="needle"><line x1="160" y1="170" x2="160" y2="42"/></g>';
}
let M = null, o = {}, root = null, recent = [], quiet = 0, inst = "chromatic", locked = null, size = 8192, watching = false;
const $ = sel => root.querySelector(sel);
const showing = () => !!root && root.isConnected;

function rest() {
  $(".tnote").textContent = "–"; $(".tturn").textContent = ""; $(".tinfo").textContent = "A = 440";
  $(".needle").style.transform = "rotate(-60deg)"; $(".needle").style.opacity = 0.25; $("svg").classList.remove("intune");
  for (const b of $(".tstrings").children) b.classList.remove("heard");
}
function show(hz) {
  const t = Tuner.target(hz, inst, locked);
  if (!t) return rest();
  const c = Math.round(t.cents), off = Math.abs(c);
  $(".tnote").textContent = noteName(t.note);
  $(".needle").style.opacity = 1; $(".needle").style.transform = `rotate(${Math.max(-50, Math.min(50, t.cents)) * 1.2}deg)`;
  $("svg").classList.toggle("intune", off <= 3);
  $(".tturn").textContent = off <= 3 ? "In tune" : c < 0 ? "Too low: tune up ↑" : "Too high: tune down ↓";
  $(".tinfo").textContent = `${c > 0 ? "+" : ""}${c} cents · ${hz.toFixed(1)} Hz`;
  [...$(".tstrings").children].forEach((b, i) => b.classList.toggle("heard", i === t.string));
}
function read(r) {
  if (!showing()) return M.stop();
  if (r.hz && !Tuner.target(r.hz, inst, locked)) r.hz = null;           // outside this instrument, or too far from the locked string
  if (o.onRead) o.onRead(r);
  if (r.hz) {
    if (recent.length && Math.abs(Math.log2(r.hz / median(recent))) > 1 / 12) recent = [];   // a different note: don't average across the jump
    quiet = 0; recent.push(r.hz); if (recent.length > 5) recent.shift();
  } else if (++quiet > 8) recent = [];
  if (recent.length) show(median(recent)); else rest();
}
// the button under the needle only shows when a tap is needed: not listening, or the phone wants one before it will hear anything
function prompt(why) {
  if (!showing()) return;
  const waiting = M && M.running && M.state === "suspended", b = $("[data-tlisten]");
  b.hidden = o.auto === false || (M && M.running && !waiting);
  b.textContent = why === "denied" ? "Microphone refused. Tap to try again" : why === "unsupported" ? "No microphone support" : "Tap to listen";
}
function start() {
  M = M || Tuner.mic({ size, onRead:read, onEnd:why => { if (o.onEnd) o.onEnd(why); recent = []; if (showing()) { rest(); prompt(why); } } });
  if (M.running) { M.resume(); prompt(); return Promise.resolve(true); }
  recent = [];
  const p = M.start(); prompt();
  return p.then(ok => { if (ok) { prompt(); setTimeout(() => prompt(), 300); } return ok; });
}
function stop() { if (M) M.stop(); }

function pick() {
  const it = Tuner.instruments.find(x => x.id === inst);
  $(".tstrings").replaceChildren(...(it.strings || []).map((n, i) => {
    const b = document.createElement("button"); b.type = "button"; b.textContent = noteName(n); b.setAttribute("aria-pressed", "false");
    b.onclick = () => { locked = locked === i ? null : i; recent = []; [...$(".tstrings").children].forEach((x, j) => x.setAttribute("aria-pressed", String(j === locked))); rest(); };
    return b;
  }));
  locked = null; recent = []; rest();
}
function mount(parent, opts) {
  o = opts || {};
  if (!document.getElementById("tu-css")) { const st = document.createElement("style"); st.id = "tu-css"; st.textContent = CSS; document.head.append(st); }
  root = document.createElement("div"); root.className = "tu";
  root.innerHTML = '<div class="trow"><select id="inst" aria-label="Instrument"></select></div><div class="trow tstrings" id="strings"></div>' +
    '<svg id="dial" viewBox="0 0 320 185" role="img" aria-label="Tuning needle">' + dial() + '</svg><div class="tnote" id="note">–</div><div class="tturn" id="turn" role="status"></div>' +
    '<div class="tinfo" id="info"></div><div class="trow"><button type="button" data-tlisten hidden></button><button type="button" data-tquiet hidden>Stop sound</button></div>';
  parent.append(root);
  const saved = get(); inst = Tuner.instruments.some(x => x.id === saved) ? saved : "chromatic";
  const sel = $("#inst"); sel.replaceChildren(...Tuner.instruments.map(x => new Option(x.name, x.id))); sel.value = inst;
  sel.onchange = () => { inst = sel.value; put(inst); pick(); };
  $("[data-tlisten]").onclick = () => start();
  const q = $("[data-tquiet]"); q.hidden = !(o.sound && o.sound.playing()); q.onclick = () => { o.sound.stop(); q.hidden = true; };
  root.addEventListener("pointerdown", () => { if (M && M.running) { M.resume(); setTimeout(() => prompt(), 200); } });
  if (!watching) { watching = true; let was = false; document.addEventListener("visibilitychange", () => {
    if (document.hidden) { was = !!M && M.running; stop(); } else if (was && showing()) { was = false; start(); } }); }
  pick();
  if (o.auto === false) prompt(); else start();
}
window.TunerScreen = { mount, start, stop, get running() { return !!M && M.running; }, set size(v) { size = v; if (M) M.size = v; },
  label() { return $("#inst").selectedOptions[0].text + (locked == null ? "" : " " + $(".tstrings").children[locked].textContent); } };
})();

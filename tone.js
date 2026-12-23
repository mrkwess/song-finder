/* tone.js: a pitch pipe. Hold the button, hear the key's root note; let go and it stops. No song, take or show in here.
 *
 * Precedent, what the user sees: a pitch pipe, or a tuner app's hold-to-sound note.
 * Precedent, how it's built: one Web Audio oscillator per press (triangle wave) through a gain node with short ramps, so no clicks.
 *
 *   const t = Tone.make({ a4:() => 440 });  t.start("Bb");  t.stop();  t.playing
 *   Tone.note("F#m")          → { name:"F♯", midi:66 } (the root, in the octave from middle C), or null
 *   Tone.freq("A", 440)       → 440
 *   Tone.a4() / Tone.a4(442)  → read / store the reference pitch (415 to 466, kept on this device)
 *   const b = Tone.button({ key:() => input.value, onPress:() => {} });  b.refresh() after the key changes
 *
 * "C / G" sounds the first key. iOS only lets a page make sound after a tap, so the first tap anywhere on the page wakes the audio;
 * the phone's ringer has to be on, as for metronome.js. Not here: chords, other wave shapes, latching. Those wait for a second use.
 */
(function () {
  "use strict";
  const PC = { c:0, d:2, e:4, f:5, g:7, a:9, b:11 }, LEVEL = 0.35, UP = 0.02, DOWN = 0.05, STORE = "tone.a4";
  // a note letter and its accidental, then only what can follow a key: nothing, a separator, m/min/maj, a number, dim/aug/sus
  const KEY = /^\s*([a-g])\s*(#|♯|♭|sharp|flat|b)?(?=$|\s|[\/,;()\-]|m(?:in|aj|inor|ajor)?(?![a-z])|\d|dim|aug|sus)/i;

  function note(key) {
    const m = String(key == null ? "" : key).match(KEY); if (!m) return null;
    const acc = !m[2] ? 0 : /#|♯|sharp/i.test(m[2]) ? 1 : -1;
    return { name:m[1].toUpperCase() + (acc > 0 ? "♯" : acc < 0 ? "♭" : ""), midi:60 + ((PC[m[1].toLowerCase()] + acc + 12) % 12) };
  }
  function a4(v) {
    const ok = x => isFinite(x) && x >= 415 && x <= 466;
    try {
      if (v !== undefined) { if (ok(+v)) localStorage.setItem(STORE, String(+v)); }
      const s = +localStorage.getItem(STORE); return ok(s) ? s : 440;
    } catch (e) { return 440; }
  }
  const freq = (key, ref) => { const n = note(key); return n ? (ref || a4()) * Math.pow(2, (n.midi - 69) / 12) : null; };

  let ctx = null;                               // one for the page
  function audio() {
    if (ctx === null) { try { const AC = window.AudioContext || window.webkitAudioContext; ctx = AC ? new AC() : false; } catch (e) { ctx = false; } }
    if (ctx && ctx.state !== "running") { try { const p = ctx.resume(); p && p.catch && p.catch(() => {}); } catch (e) { /* stays silent */ } }
    return ctx || null;
  }
  for (const k of ["pointerup", "touchend", "click", "keydown"]) document.addEventListener(k, audio, true);

  function make(o) {
    o = o || {}; let cur = null;
    function stop() {
      if (!cur) return; const { osc, gain } = cur; cur = null;
      const t = ctx.currentTime;
      gain.gain.cancelScheduledValues(t); gain.gain.setValueAtTime(gain.gain.value, t); gain.gain.linearRampToValueAtTime(0, t + DOWN);
      osc.stop(t + DOWN + 0.01);
    }
    function start(key) {
      stop(); const f = freq(key, o.a4 && o.a4()); if (f == null) return false;
      const c = audio(); if (!c) return false;
      const osc = c.createOscillator(), gain = c.createGain(), t = c.currentTime;
      osc.type = "triangle"; osc.frequency.value = f;
      gain.gain.setValueAtTime(0, t); gain.gain.linearRampToValueAtTime(LEVEL, t + UP);
      osc.connect(gain); gain.connect(c.destination); osc.start(t); cur = { osc, gain }; return true;
    }
    return { start, stop, get playing() { return !!cur; } };
  }

  let styled = false;
  function style() {
    if (styled) return; styled = true; const s = document.createElement("style");
    s.textContent = ".tonebtn{flex:none;min-width:64px;white-space:nowrap;font-weight:600;touch-action:none;user-select:none;-webkit-user-select:none;-webkit-touch-callout:none;-webkit-tap-highlight-color:transparent}.tonebtn.on{background:#1f7a6d;color:#fff}";
    document.head.append(s);
  }
  function button(o) {
    style(); const tone = make(o), b = document.createElement("button"); let watch = null;
    b.type = "button"; b.className = "tonebtn";
    const off = e => {
      if (e && e.type === "blur" && e.target !== window && e.target !== b) return;   // another field losing focus is not a release
      tone.stop(); b.classList.remove("on"); clearInterval(watch);
      for (const k of ["pointerup", "pointercancel", "blur"]) window.removeEventListener(k, off, true);
      document.removeEventListener("visibilitychange", off);
    };
    const on = () => {
      if (tone.playing) return; o.onPress && o.onPress();
      if (!tone.start(o.key())) return; b.classList.add("on");
      // the release may never reach the button (screen redrawn, app switched away): listen wider than the button while it sounds
      for (const k of ["pointerup", "pointercancel", "blur"]) window.addEventListener(k, off, true);
      document.addEventListener("visibilitychange", off);
      watch = setInterval(() => { if (!b.isConnected) off(); }, 200);
    };
    b.addEventListener("pointerdown", e => { if (e.button > 0) return; try { b.setPointerCapture(e.pointerId); } catch (x) { /* fine */ } on(); });
    b.addEventListener("keydown", e => { if (e.key === " " || e.key === "Enter") { e.preventDefault(); if (!e.repeat) on(); } });
    b.addEventListener("keyup", e => { if (e.key === " " || e.key === "Enter") { e.preventDefault(); off(); } });
    b.addEventListener("blur", off);
    b.addEventListener("contextmenu", e => e.preventDefault());
    b.refresh = () => {
      const n = note(o.key()); b.disabled = !n; b.textContent = n ? "♪ " + n.name : "♪";
      b.setAttribute("aria-label", n ? "Hold to hear " + n.name : "No key to sound"); if (!n) off();
    };
    b.refresh(); return b;
  }
  window.Tone = { make, button, note, freq, a4 };
})();

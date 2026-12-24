/* tone.js: a pitch pipe. Hold the button to hear the key's root note, or tap it to latch the note on and tap again to stop. No song, take or show in here.
 *
 * Precedent, what the user sees: a pitch pipe, or a tuner app's hold-to-sound note; many also latch on a tap.
 * Precedent, how it's built: one Web Audio oscillator per press (triangle wave) through a gain node with short ramps, so no clicks.
 *
 *   const t = Tone.make({ a4:() => 440 });  t.start("Bb");  t.stop();  t.playing
 *   Tone.note("F#m")          → { name:"F♯", midi:66 } (the root, in the octave from middle C), or null
 *   Tone.freq("A", 440)       → 440
 *   Tone.a4() / Tone.a4(442)  → read / store the reference pitch (415 to 466, kept on this device)
 *   const b = Tone.button({ key:() => input.value, onPress:() => {} });  b.refresh() after the key changes
 *
 * "C / G" sounds the first key. iOS only lets a page make sound after a tap, so the first tap anywhere on the page wakes the audio;
 * the phone's ringer has to be on, as for metronome.js. b.stop() silences it. Not here: chords, other wave shapes. Those wait for a second use.
 */
(function () {
  "use strict";
  const PC = { c:0, d:2, e:4, f:5, g:7, a:9, b:11 }, LEVEL = 0.35, UP = 0.02, DOWN = 0.05, STORE = "tone.a4";
  const TAP = 400, LATCH = 30000;               // ms: shorter is a tap; a latched tone ends by itself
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
    // a quick tap latches the tone on (tap again to stop, or it stops by itself); a longer hold sounds only while held
    let held = false, since = 0, limit = null;
    const lit = v => { b.classList.toggle("on", v); b.setAttribute("aria-pressed", String(v)); };
    const unhook = () => { for (const k of ["pointerup", "pointercancel", "blur"]) window.removeEventListener(k, away, true); held = false; };
    const off = () => {
      tone.stop(); lit(false); unhook(); clearInterval(watch); clearTimeout(limit);
      document.removeEventListener("visibilitychange", hidden);
    };
    const release = () => { if (!held) return; if (Date.now() - since >= TAP) return off(); unhook(); limit = setTimeout(off, LATCH); };
    const away = e => {
      if (e.type === "blur" && e.target !== window && e.target !== b) return;   // another field losing focus is not a release
      e.type === "pointerup" ? release() : off();
    };
    const hidden = () => { if (document.hidden) off(); };
    const press = () => {
      if (held) return; if (tone.playing) return off();                        // the second tap of a latched tone
      o.onPress && o.onPress();
      if (!tone.start(o.key())) return; lit(true); held = true; since = Date.now();
      // the release may never reach the button (screen redrawn, app switched away): listen wider than the button while it is held
      for (const k of ["pointerup", "pointercancel", "blur"]) window.addEventListener(k, away, true);
      document.addEventListener("visibilitychange", hidden);
      watch = setInterval(() => { if (!b.isConnected) off(); }, 200);
    };
    b.addEventListener("pointerdown", e => { if (e.button > 0) return; try { b.setPointerCapture(e.pointerId); } catch (x) { /* fine */ } press(); });
    b.addEventListener("keydown", e => { if (e.key === " " || e.key === "Enter") { e.preventDefault(); if (!e.repeat) press(); } });
    b.addEventListener("keyup", e => { if (e.key === " " || e.key === "Enter") { e.preventDefault(); release(); } });
    b.addEventListener("contextmenu", e => e.preventDefault());
    b.stop = off;
    b.refresh = () => {
      const n = note(o.key()); b.disabled = !n; b.textContent = n ? "♪ " + n.name : "♪";
      b.setAttribute("aria-label", n ? "Hear " + n.name + ": tap to latch, or hold" : "No key to sound"); off();
    };
    b.refresh(); return b;
  }
  window.Tone = { make, button, note, freq, a4 };
})();

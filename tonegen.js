/* tonegen.js: a steady test tone. One source, one filter, one volume; it sounds until stopped. Knows hertz only: notes and tunings are pitch.js's job.
 *
 * Precedent, what the user sees: a bench tone generator, or the oscillator and filter panel of a basic synth.
 * Precedent, how it's built: source -> filter -> gain. A change of source or filter type fades a new chain in as the old fades out, so nothing clicks.
 *
 *   const g = ToneGen.make();
 *   g.set({ hz, source, filter, cutoff, resonance, volume })   any of them, playing or not
 *     source     "sine" "triangle" "square" "sawtooth" "white" "pink"
 *     filter     "off" "lowpass" "bandpass" "highpass";  cutoff in Hz;  resonance and volume 0 to 1
 *   g.start(); g.stop(); g.playing; g.state
 *   ToneGen.follows(state)   true when noise goes through a band-pass: hz then moves the band, and cutoff is ignored
 *
 * Levels are evened out by source, and resonance is paid for in volume, so no setting should pass full scale.
 * Apart from tone.js (the app's pitch pipe) on purpose: that is a short, latched root note. Not here: envelopes, LFOs, a second oscillator.
 */
(function () {
  "use strict";
  const LOW = 20, HIGH = 20000, FADE = 0.03, FADE_IN = 0.25;
  const LEVEL = { sine:0.8, triangle:0.8, square:0.32, sawtooth:0.42 }, NOISE_RMS = 0.18;
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const isNoise = s => s === "white" || s === "pink";
  const follows = s => isNoise(s.source) && s.filter === "bandpass";

  const buffers = {};
  function noise(ctx, kind) {                              // ten seconds, looped; the end is blended into the start so the seam can't be heard
    const key = kind + ctx.sampleRate; if (buffers[key]) return buffers[key];
    const n = Math.floor(ctx.sampleRate * 10), x = Math.floor(ctx.sampleRate * 0.05), raw = new Float32Array(n + x);
    let a = 0, b = 0, c = 0, d = 0, e = 0, f = 0, g = 0;
    for (let i = 0; i < raw.length; i++) {
      const w = Math.random() * 2 - 1; if (kind === "white") { raw[i] = w; continue; }
      a = 0.99886 * a + w * 0.0555179; b = 0.99332 * b + w * 0.0750759; c = 0.969 * c + w * 0.153852;   // Paul Kellet's pink filter
      d = 0.8665 * d + w * 0.3104856; e = 0.55 * e + w * 0.5329522; f = -0.7616 * f - w * 0.016898;
      raw[i] = a + b + c + d + e + f + g + w * 0.5362; g = w * 0.115926;
    }
    let sum = 0; for (const v of raw) sum += v * v;
    const k = 1 / Math.sqrt(sum / raw.length), buf = ctx.createBuffer(1, n, ctx.sampleRate), out = buf.getChannelData(0);   // RMS of 1
    for (let i = 0; i < n; i++) out[i] = k * (i < x ? raw[i] * Math.sqrt(i / x) + raw[n + i] * Math.sqrt(1 - i / x) : raw[i]);
    return buffers[key] = buf;
  }

  // Web Audio reads Q as decibels for low- and high-pass, as a plain ratio for band-pass
  const q = s => s.filter === "bandpass" ? 0.7 * Math.pow(30, s.resonance) : 18 * s.resonance;
  function level(s, rate) {
    let v = s.volume * s.volume;                           // squared: even steps to the ear
    if (isNoise(s.source)) {
      v *= NOISE_RMS;
      if (s.filter === "bandpass") {                       // a narrow band holds little of the noise: make it up
        const band = Math.PI / 2 * s.hz / q(s);
        v *= Math.min(40, Math.sqrt(s.source === "white" ? Math.max(1, rate / 2 / band) : Math.max(1, 7 * q(s) / (Math.PI / 2))));
      }
    } else v *= LEVEL[s.source];
    return s.filter === "lowpass" || s.filter === "highpass" ? v * Math.pow(10, -q(s) / 20) : v;
  }

  let shared = null;
  function audio() {
    if (!shared) { const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return null; shared = new AC(); }
    if (shared.state !== "running") { const p = shared.resume(); p && p.catch && p.catch(() => {}); }
    return shared;
  }

  function make(o) {
    o = o || {}; let ctx = o.ctx || null, voice = null;    // o.ctx: for tests
    const s = { hz:440, source:"sine", filter:"off", cutoff:1000, resonance:0, volume:0.3 };
    const top = () => Math.min(HIGH, ctx.sampleRate / 2 - 100);
    function tune(v, glide) {
      const t = ctx.currentTime, put = (p, x) => glide ? p.setTargetAtTime(x, t, 0.012) : p.setValueAtTime(x, t);
      if (v.src.frequency) put(v.src.frequency, Math.min(top(), s.hz));
      if (v.filt) { put(v.filt.frequency, Math.min(top(), follows(s) ? s.hz : s.cutoff)); put(v.filt.Q, q(s)); }
      put(v.level.gain, level(s, ctx.sampleRate));
    }
    function build(fade) {
      const t = ctx.currentTime, v = { level:ctx.createGain(), fade:ctx.createGain(), source:s.source, filter:s.filter };
      if (isNoise(s.source)) { v.src = ctx.createBufferSource(); v.src.buffer = noise(ctx, s.source); v.src.loop = true; }
      else { v.src = ctx.createOscillator(); v.src.type = s.source; }
      if (s.filter !== "off") { v.filt = ctx.createBiquadFilter(); v.filt.type = s.filter; v.src.connect(v.filt); v.filt.connect(v.level); } else v.src.connect(v.level);
      v.level.connect(v.fade); v.fade.connect(ctx.destination); tune(v, false);
      v.fade.gain.setValueAtTime(0, t); v.fade.gain.linearRampToValueAtTime(1, t + fade); v.src.start(t); return v;
    }
    function end(v) {
      const t = ctx.currentTime, g = v.fade.gain, now = g.value;
      g.cancelScheduledValues(t); g.setValueAtTime(now, t); g.linearRampToValueAtTime(0, t + FADE); v.src.stop(t + FADE + 0.01);
    }
    return {
      set(p) {
        for (const k in p) s[k] = k === "hz" || k === "cutoff" ? clamp(p[k], LOW, HIGH) : k === "resonance" || k === "volume" ? clamp(p[k], 0, 1) : p[k];
        if (!voice) return;
        if (voice.source !== s.source || voice.filter !== s.filter) { const old = voice; voice = build(FADE); end(old); } else tune(voice, true);
      },
      start() { if (voice) return true; ctx = ctx || audio(); if (!ctx) return false; if (!o.ctx) audio(); voice = build(FADE_IN); return true; },
      stop() { if (voice) { end(voice); voice = null; } },
      get playing() { return !!voice; }, get state() { return Object.assign({}, s); },
    };
  }
  window.ToneGen = { make, follows, LOW, HIGH };
})();

/* tuner.js: hear a held note and say its frequency. Engine only: no screen, no note names (pitch.js does those).
 *
 * Precedent, what the user sees: any tuner app. Precedent, how it's built: the YIN method (de Cheveigne and Kawahara, 2002):
 * find the delay at which the signal best repeats itself. It finds the fundamental from the overtones, so a low string still
 * reads when a phone's microphone barely picks up the fundamental itself.
 *
 * Above 1900 Hz a cycle is too few samples for that, so a lone high tone is read from spectrum.js instead (load it first). A note with
 * several strong overtones is not lone: the strongest one may be above 1900 Hz while the note is below it.
 *
 *   Tuner.detect(samples, sampleRate)   -> { hz, clarity, level } ; hz is null when there is no clear note.  clarity 0..1
 *     options: min 27, max 20000 (hertz), threshold 0.15 (how good a repeat must be), gate 0.003 (quieter than this is silence)
 *   Tuner.instruments                   -> [{ id, name, strings:[midi] } or { id, name, range:[lowHz, highHz] }]
 *   Tuner.target(hz, id, locked)        -> { string, note, hz, cents } : what hz should be tuned to, and how far off; null to ignore it.
 *     string is the index in strings (null without strings); note is a MIDI number. locked is a string index, or null for the nearest.
 *   const m = Tuner.mic({ size:8192, every:60, onRead:r => {}, onEnd:reason => {} });
 *   m.start();   // inside a tap; resolves true / false.   m.stop();   m.running;   m.size = 4096;   (longer hears lower, answers slower)
 *
 * The microphone plumbing repeats listen.js's mic(). When the tuner goes into the app, move that into one shared opener.
 */
(function () {
  "use strict";
  function detect(x, sr, o) {
    o = o || {};
    const min = o.min ?? 27, max = o.max ?? 20000, HIGH = 1900, TH = o.threshold ?? 0.15, GATE = o.gate ?? 0.003;
    let mean = 0, sq = 0;
    for (let i = 0; i < x.length; i++) mean += x[i];
    mean /= x.length;
    for (let i = 0; i < x.length; i++) sq += (x[i] - mean) ** 2;
    const level = Math.sqrt(sq / x.length), none = { hz:null, clarity:0, level };
    if (level < GATE) return none;
    if (window.Spectrum) {                                 // looked at first: the repeat method would read a high tone an octave or more down
      const p = Spectrum.peak(x, sr);
      if (p.hz > HIGH && p.share > 0.3 && p.rival < 0.1) return p.hz > max ? none : { hz:p.hz, clarity:p.share, level };
    }
    const top = Math.min(Math.ceil(sr / min) + 2, x.length >> 1), low = Math.max(2, Math.floor(sr / Math.min(max, 2000)));
    const W = x.length - top, d = new Float32Array(top);
    let run = 0, best = -1;
    d[0] = 1;
    for (let t = 1; t < top; t++) {                        // d: how unlike the signal is to itself t samples later, against the average so far
      let s = 0;
      for (let i = 0; i < W; i++) { const v = x[i] - x[i + t]; s += v * v; }
      run += s; d[t] = run ? s * t / run : 1;
      if (t > low && d[t - 1] < TH && d[t] >= d[t - 1]) { best = t - 1; break; }   // the first good dip, at its bottom
    }
    if (best < 0) return none;
    const a = d[best - 1], b = d[best], c = d[best + 1], k = a - 2 * b + c;
    const tau = best + (k ? (a - c) / (2 * k) : 0), hz = sr / tau;                 // between samples: the bottom of the curve through three points
    return hz < min || hz > max ? none : { hz, clarity:Math.max(0, Math.min(1, 1 - b)), level };
  }

  // instruments: open strings as MIDI numbers (40 = E2), or a range in hertz
  const instruments = [
    { id:"chromatic", name:"Chromatic", range:[27, 2000] },
    { id:"guitar", name:"Guitar", strings:[40, 45, 50, 55, 59, 64] },
    { id:"bass4", name:"Bass 4", strings:[28, 33, 38, 43] },
    { id:"bass5", name:"Bass 5", strings:[23, 28, 33, 38, 43] },
    { id:"voice", name:"Voice", range:[70, 1100] },
    { id:"full", name:"Full range", range:[27, 20000] },
  ];
  const REACH = 3;                                         // semitones: how far outside its strings, or from a locked one, a sound still counts
  const hzOf = m => 440 * Math.pow(2, (m - 69) / 12);
  function target(hz, id, locked) {
    const it = instruments.find(x => x.id === id) || instruments[0];
    if (!(hz > 0)) return null;
    const m = 69 + 12 * Math.log2(hz / 440), S = it.strings;
    let string = null, note = Math.round(m);
    if (!S) { if (hz < it.range[0] || hz > it.range[1]) return null; }
    else {
      if (locked == null) {
        if (m < S[0] - REACH || m > S[S.length - 1] + REACH) return null;
        string = S.reduce((best, n, i) => Math.abs(n - m) < Math.abs(S[best] - m) ? i : best, 0);
      } else { string = locked; if (Math.abs(m - S[string]) > REACH) return null; }
      note = S[string];
    }
    return { string, note, hz:hzOf(note), cents:(m - note) * 100 };
  }

  function mic(o) {
    o = o || {};
    let run = null, size = o.size || 8192;
    function end(why) {
      const r = run; if (!r) return; run = null;
      clearInterval(r.timer);
      try { if (r.src) r.src.disconnect(); } catch (e) {}
      try { if (r.stream) r.stream.getTracks().forEach(t => t.stop()); } catch (e) {}
      try { if (r.ctx.close) r.ctx.close(); } catch (e) {}
      if (o.onEnd) o.onEnd(why);
    }
    async function start() {
      if (run) return true;
      const AC = window.AudioContext || window.webkitAudioContext, md = navigator.mediaDevices;
      if (!AC || !md || !md.getUserMedia) { if (o.onEnd) o.onEnd("unsupported"); return false; }
      const r = run = { ctx:new AC() };
      if (r.ctx.state === "suspended") r.ctx.resume();
      try { r.stream = await md.getUserMedia({ audio:{ echoCancellation:false, noiseSuppression:false, autoGainControl:false } }); }
      catch (e) { if (run === r) end("denied"); return false; }
      if (run !== r) { r.stream.getTracks().forEach(t => t.stop()); return false; }
      r.src = r.ctx.createMediaStreamSource(r.stream);
      r.an = r.ctx.createAnalyser(); r.an.fftSize = size; r.src.connect(r.an);
      r.timer = setInterval(() => {
        if (r.an.fftSize !== size) r.an.fftSize = size;
        const buf = new Float32Array(size); r.an.getFloatTimeDomainData(buf);
        const t0 = performance.now(), res = detect(buf, r.ctx.sampleRate, o);
        res.ms = performance.now() - t0; res.sampleRate = r.ctx.sampleRate;
        if (o.onRead) o.onRead(res);
      }, o.every || 60);
      return true;
    }
    return { start, stop() { end("stopped"); }, get running() { return run !== null; }, get size() { return size; }, set size(v) { size = v; } };
  }
  window.Tuner = { detect, instruments, target, mic };
})();

/* tuner.js: hear a held note and say its frequency. Engine only: no screen, no note names (pitch.js does those).
 *
 * Precedent, what the user sees: any tuner app. Precedent, how it's built: the YIN method (de Cheveigne and Kawahara, 2002):
 * find the delay at which the signal best repeats itself. It finds the fundamental from the overtones, so a low string still
 * reads when a phone's microphone barely picks up the fundamental itself.
 *
 *   Tuner.detect(samples, sampleRate)   -> { hz, clarity, level } ; hz is null when there is no clear note.  clarity 0..1
 *     options: min 27, max 2000 (hertz), threshold 0.15 (how good a repeat must be), gate 0.003 (quieter than this is silence)
 *   const m = Tuner.mic({ size:8192, every:60, onRead:r => {}, onEnd:reason => {} });
 *   m.start();   // inside a tap; resolves true / false.   m.stop();   m.running;   m.size = 4096;   (longer hears lower, answers slower)
 *
 * The microphone plumbing repeats listen.js's mic(). When the tuner goes into the app, move that into one shared opener.
 */
(function () {
  "use strict";
  function detect(x, sr, o) {
    o = o || {};
    const min = o.min ?? 27, max = o.max ?? 2000, TH = o.threshold ?? 0.15, GATE = o.gate ?? 0.003;
    let mean = 0, sq = 0;
    for (let i = 0; i < x.length; i++) mean += x[i];
    mean /= x.length;
    for (let i = 0; i < x.length; i++) sq += (x[i] - mean) ** 2;
    const level = Math.sqrt(sq / x.length), none = { hz:null, clarity:0, level };
    if (level < GATE) return none;
    const top = Math.min(Math.ceil(sr / min) + 2, x.length >> 1), low = Math.max(2, Math.floor(sr / max));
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
  window.Tuner = { detect, mic };
})();

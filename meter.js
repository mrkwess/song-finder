/* meter.js: how loud a sound is, overall and in each band. No screen. meterscreen.js draws it.
 *
 * Precedent, how it's built: a real-time analyser. spectrum.js gives power per bin; bins are shared out among fractional-octave bands
 * (each bin split where a band edge crosses it); A and C weighting apply to the overall only.
 *
 * It doesn't care where the sound comes from: read() takes samples, tap() takes any Web Audio node, mic() is one source among others.
 * All levels are dB against full scale (0 = the most the source can carry). SPL = level + the source's calibration offset, added by the screen.
 *
 *   Meter.bands(perOctave)        -> [{ hz, label, lo, hi }]       3 = third octave (31 bands, 20 Hz to 20 kHz), 1 = octave (10 bands)
 *   Meter.read(samples, sr, per)  -> { Z, A, C, spike, clipped, bands:[dB or null] }   Z = unweighted; null = above what the source carries
 *   Meter.tracker()               -> { add(read), reset(), reads, avg:{Z,A,C}, spike, clipped, bandAvg:[], bandMax:[] }   averages are of energy
 *   Meter.tap(ctx, node, { onRead, perOctave, every }) -> cleanup
 *   Meter.mic({ onRead, onEnd, onSource, deviceId, ... })          onSource({ label, id, settings }) once the sound is there
 */
(function () {
  "use strict";
  const FLOOR = -140, SIZE = 16384;
  const db = ms => ms > 0 ? Math.max(FLOOR, 10 * Math.log10(ms)) : FLOOR;
  const T3 = ["20", "25", "31.5", "40", "50", "63", "80", "100", "125", "160", "200", "250", "315", "400", "500", "630", "800", "1k", "1.25k", "1.6k", "2k", "2.5k", "3.15k", "4k", "5k", "6.3k", "8k", "10k", "12.5k", "16k", "20k"];
  const T1 = ["31.5", "63", "125", "250", "500", "1k", "2k", "4k", "8k", "16k"];
  const make = (labels, per, first) => labels.map((label, i) => {
    const hz = 1000 * Math.pow(2, (i + first) / per), e = Math.pow(2, 1 / (2 * per));
    return { hz, label, lo:hz / e, hi:hz * e };
  });
  const sets = { 3:make(T3, 3, -17), 1:make(T1, 1, -5) };
  const bands = per => sets[per === 1 ? 1 : 3];

  const cache = {};
  function weights(n, sr) {                                          // power weights per bin, 1 at 1 kHz
    const k = n + "/" + sr; if (cache[k]) return cache[k];
    const A = new Float64Array(n >> 1), C = new Float64Array(n >> 1);
    const c = f2 => 12194 ** 2 * f2 / ((f2 + 20.6 ** 2) * (f2 + 12194 ** 2));
    const a = f2 => c(f2) * f2 / Math.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2));
    for (let i = 1; i < A.length; i++) { const f2 = (i * sr / n) ** 2; A[i] = (a(f2) / a(1e6)) ** 2; C[i] = (c(f2) / c(1e6)) ** 2; }
    return cache[k] = { A, C };
  }
  function read(x, sr, per) {
    const n = x.length, p = Spectrum.power(x), w = weights(n, sr), scale = 16 / (3 * n * n);   // undoes the window and the FFT's size: gives mean square
    let z = 0, a = 0, c = 0, top = 0, clipped = 0;
    for (let i = 2; i < p.length; i++) { z += p[i]; a += p[i] * w.A[i]; c += p[i] * w.C[i]; }  // the first two bins are the source's own offset, not sound
    for (let i = 0; i < n; i++) { const v = Math.abs(x[i]); if (v > top) top = v; if (v >= 0.985) clipped++; }
    const step = sr / n, end = p.length - 0.5;
    const out = bands(per).map(b => {
      if (b.hz > sr / 2) return null;
      const lo = Math.max(1.5, b.lo / step), hi = Math.min(end, b.hi / step);
      let s = 0;
      for (let i = Math.round(lo); i <= Math.round(hi) && i < p.length; i++) s += p[i] * Math.max(0, Math.min(hi, i + 0.5) - Math.max(lo, i - 0.5));
      return db(s * scale);
    });
    return { Z:db(z * scale), A:db(a * scale), C:db(c * scale), spike:db(top * top), clipped, bands:out };
  }

  function tracker() {
    let n, sum, bsum, t;
    const pow = d => Math.pow(10, d / 10);
    function reset() { n = 0; sum = { Z:0, A:0, C:0 }; bsum = []; t.spike = FLOOR; t.clipped = 0; t.bandMax = []; }
    t = { add(r) {
        n++; for (const k in sum) sum[k] += pow(r[k]);
        t.spike = Math.max(t.spike, r.spike); t.clipped += r.clipped ? 1 : 0;
        r.bands.forEach((d, i) => { if (d == null) return; bsum[i] = (bsum[i] || 0) + pow(d); t.bandMax[i] = Math.max(t.bandMax[i] == null ? FLOOR : t.bandMax[i], d); });
      }, reset,
      get reads() { return n; },
      get avg() { return { Z:db(sum.Z / n), A:db(sum.A / n), C:db(sum.C / n) }; },
      get bandAvg() { return bsum.map(s => db(s / n)); } };
    reset(); return t;
  }

  function tap(ctx, node, o) {
    const an = ctx.createAnalyser(); an.fftSize = SIZE; node.connect(an);
    const buf = new Float32Array(SIZE), t0 = ctx.currentTime;
    const timer = setInterval(() => {                                // each read covers the last third of a second, so no spike falls between reads
      if (ctx.state !== "running" || ctx.currentTime - t0 < SIZE / ctx.sampleRate + 0.1) return;   // wait for a full window
      an.getFloatTimeDomainData(buf);
      const s = performance.now(), r = read(buf, ctx.sampleRate, o.perOctave);
      r.ms = performance.now() - s; r.sampleRate = ctx.sampleRate; o.onRead(r);
    }, o.every || 70);
    return () => { clearInterval(timer); try { node.disconnect(an); } catch (e) {} };
  }
  function mic(o) {
    let track = null, m;
    m = Mic.open({ onEnd:o.onEnd,
      getUserMedia:navigator.mediaDevices && navigator.mediaDevices.getUserMedia && (async c => {
        const s = await navigator.mediaDevices.getUserMedia({ audio:Object.assign({}, c.audio, o.deviceId ? { deviceId:{ exact:o.deviceId } } : {}) });
        track = s.getAudioTracks()[0]; track.addEventListener("ended", () => m.stop("ended"));   // unplugged
        return s;
      }),
      connect(ctx, source) {
        const st = track.getSettings ? track.getSettings() : {};
        if (o.onSource) o.onSource({ label:track.label || "Microphone", id:st.deviceId || "", settings:st });
        return tap(ctx, source, o);
      } });
    return { start:() => m.start(), stop:() => m.stop(), resume:() => m.resume(), get running() { return m.running; }, get state() { return m.state; } };
  }
  const sources = async () => (await navigator.mediaDevices.enumerateDevices()).filter(d => d.kind === "audioinput" && d.deviceId).map(d => ({ id:d.deviceId, label:d.label || "Microphone" }));
  window.Meter = { bands, read, tracker, tap, mic, sources, FLOOR };
})();

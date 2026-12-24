/* clicks.js: three metronome clicks with no pitch, synthesized from noise. No files, no song, no button in here.
 *
 * Precedent, what the user sees: the sound choice in any metronome app.
 * Precedent, how it's built: a filtered noise burst with a fast envelope, the usual way to synthesize percussion in Web Audio.
 *
 *   Clicks.names             ["Stick", "Dry", "Thud"], the first is the default
 *   Clicks.voice(name, boost) -> (ctx, at, level, volume) => {}   for metronome.js's `voice`; an unknown name gives the default
 *     boost: "one" (cycle start) or "groups" (cycle and group starts) stand out; anything else leaves the recipe as it was
 *
 * level 3 = cycle start, 2 = group, 1 = pulse. The recipes are the ones Yes picked on his phone (lab/clicks.html, Dec 23).
 */
(function () {
  "use strict";
  const SOFT = { 3:1, 2:0.6, 1:0.28 };                  // Dry and Thud: levels differ by loudness and length, not colour
  const buffers = new WeakMap();                        // one short noise buffer per audio context
  function hiss(ctx) {
    let b = buffers.get(ctx);
    if (!b) {
      b = ctx.createBuffer(1, Math.ceil(ctx.sampleRate * 0.05), ctx.sampleRate);
      const d = b.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
      buffers.set(ctx, b);
    }
    return b;
  }
  // Boost: the accented levels go up to what the sound can take without clipping (measured on real renders), the rest drop to half.
  const BOOSTS = { one:[3], groups:[3, 2] };
  function burst(ctx, at, type, hz, q, peak, decay, lv, m) {
    if (m.up) peak = m.up.includes(lv) ? Math.min(m.ceil, peak * 1.6) : Math.min(1, peak) * 0.5; else peak = Math.min(1, peak);
    const s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
    s.buffer = hiss(ctx); f.type = type; f.frequency.value = hz; f.Q.value = q;
    g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(peak, at + 0.0008); g.gain.exponentialRampToValueAtTime(0.0005, at + decay);
    s.connect(f); f.connect(g); g.connect(ctx.destination); s.start(at); s.stop(at + decay + 0.01);
  }
  const VOICES = {
    Stick: (c, at, lv, v, up) => burst(c, at, "bandpass", { 3:4200, 2:3000, 1:2400 }[lv], 1.4, v * { 3:1, 2:0.75, 1:0.35 }[lv] * 2, 0.012, lv, { up, ceil:1.4 }),
    Dry:   (c, at, lv, v, up) => burst(c, at, "highpass", 2500, 0.5, v * SOFT[lv] * 1.2, { 3:0.009, 2:0.006, 1:0.004 }[lv], lv, { up, ceil:0.75 }),
    Thud:  (c, at, lv, v, up) => burst(c, at, "lowpass", 2200, 0.5, v * SOFT[lv] * 1.6, { 3:0.028, 2:0.02, 1:0.012 }[lv], lv, { up, ceil:1.45 }),
  };
  const names = Object.keys(VOICES);
  window.Clicks = { names, voice: (name, boost) => { const play = VOICES[names.includes(name) ? name : names[0]], up = BOOSTS[boost];
    return (c, at, lv, v) => play(c, at, lv, v, up); } };
})();

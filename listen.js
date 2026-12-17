/* listen.js: hear sharp hits (claps, stick clicks, a count-off) and say when each one happened. Engine only: no tempo, song or page in here.
 *
 * Precedent, what the user sees: tap tempo by sound; any app that starts when you clap. Press Listen, count off with claps or sticks,
 * and the tempo appears; it stops itself when the hits stop.
 * Precedent, how it's built: energy-onset detection (Bello et al., "A Tutorial on Onset Detection in Music Signals", 2005): the loudness of
 * short frames against a slow running average, firing on a sharp rise. Plain Web Audio, no library. The signal is first differenced
 * (x[n] - x[n-1]), which cuts rumble and voices and keeps what a clap or a stick is made of: a sudden jump.
 *
 *   const d = Listen.detector({ sampleRate:44100 });      // options: rise 4 (x the running average), floor 0.02, gap 100 ms, warm 150 ms
 *   d.push(float32Array)   // samples in, in any chunk size; returns the hit times, in ms of audio since the first sample
 *   d.timeMs; d.reset();
 *
 *   const m = Listen.mic({ onHit:ms => {}, onEnd:reason => {} });   // options: idle 3500, wait 8000 (+ the detector's)
 *   m.start();   // call inside a tap (iOS needs it); asks for the microphone; resolves true / false
 *   m.stop();    m.running;      // reasons for onEnd: "idle" (no hit for `idle` ms, or none in the first `wait` ms), "stopped", "denied", "unsupported"
 *
 * Hit times come from counting samples, not from the clock of the page, so a busy page can't smear them; only the gaps between hits
 * matter to a tempo, so the microphone's fixed delay cancels. Echo cancelling, noise suppression and auto-gain are asked off: they
 * blunt a sharp hit. The mic is held only while listening and let go at the end. It is routed through a muted gain so it can't feed back.
 * ScriptProcessor, not AudioWorklet: it needs no second file and works everywhere today; the sample count makes its timing safe.
 * Not here: beat tracking in music (a band playing), starting a take from a count-off.
 */
(function () {
  "use strict";
  const detector = function (o) {
    o = o || {};
    const sr = o.sampleRate || 44100, RISE = o.rise ?? 4, FLOOR = o.floor ?? 0.02, GAP = o.gap ?? 100, WARM = o.warm ?? 150;
    const N = Math.max(32, Math.round(sr * 0.003)), ALPHA = (N / sr) / 0.6;     // 3 ms frames; the average has a time constant of 0.6 s
    let prev = 0, acc = 0, k = 0, frames = 0, seen = 0, base = 0, nw = 0, armed = true, last = -1e9;
    const api = {
      push(x) {
        const out = [];
        for (let i = 0; i < x.length; i++) {
          const d = x[i] - prev; prev = x[i]; acc += d * d; seen++;
          if (++k < N) continue;
          const e = Math.sqrt(acc / N), t = (frames * N / sr) * 1000, thr = Math.max(RISE * base, FLOOR);
          acc = 0; k = 0; frames++;
          if (t < WARM) { if (t >= WARM / 2) { nw++; base += (e - base) / nw; } continue; }   // the first 150 ms: no hits; the second half of it sets the room's level (the mic opening clicks, so not the first half)
          if (armed && e > thr && t - last >= GAP) { armed = false; last = t; out.push(t); }
          else if (!armed && e < thr * 0.5) armed = true;
          base += ALPHA * (Math.min(e, thr) - base);                             // a hit can't drag the average up with it
        }
        return out;
      },
      reset() { prev = acc = k = frames = seen = base = nw = 0; armed = true; last = -1e9; },
      get timeMs() { return seen / sr * 1000; },
    };
    return api;
  };

  const mic = function (o) {
    o = o || {};
    const IDLE = o.idle ?? 3500, WAIT = o.wait ?? 8000;
    let run = null;
    function end(why) {
      const r = run; if (!r) return; run = null;
      try { if (r.proc) { r.proc.onaudioprocess = null; r.proc.disconnect(); } if (r.src) r.src.disconnect(); if (r.mute) r.mute.disconnect(); } catch (e) {}
      try { if (r.stream) r.stream.getTracks().forEach(t => t.stop()); } catch (e) {}
      try { if (r.ctx && r.ctx.close) r.ctx.close(); } catch (e) {}
      if (o.onEnd) o.onEnd(why);
    }
    async function start() {
      if (run) return true;
      const AC = o.AudioContext || window.AudioContext || window.webkitAudioContext;
      const gum = o.getUserMedia || (navigator.mediaDevices && navigator.mediaDevices.getUserMedia ? c => navigator.mediaDevices.getUserMedia(c) : null);
      if (!AC || !gum) { if (o.onEnd) o.onEnd("unsupported"); return false; }
      const r = run = { ctx:new AC() };                                          // made now, inside the tap; claimed before the first wait so a second press does nothing
      if (r.ctx.state === "suspended" && r.ctx.resume) r.ctx.resume();
      try { r.stream = await gum({ audio:{ echoCancellation:false, noiseSuppression:false, autoGainControl:false } }); }
      catch (e) { if (run === r) end("denied"); return false; }
      if (run !== r) { r.stream.getTracks().forEach(t => t.stop()); return false; }   // stopped while waiting for permission
      const det = detector({ sampleRate:r.ctx.sampleRate, rise:o.rise, floor:o.floor, gap:o.gap, warm:o.warm });
      r.src = r.ctx.createMediaStreamSource(r.stream); r.proc = r.ctx.createScriptProcessor(512, 1, 1);
      r.mute = r.ctx.createGain(); r.mute.gain.value = 0;
      r.src.connect(r.proc); r.proc.connect(r.mute); r.mute.connect(r.ctx.destination);
      let lastHit = null;
      r.proc.onaudioprocess = e => {
        if (run !== r) return;
        for (const ms of det.push(e.inputBuffer.getChannelData(0))) { lastHit = ms; if (o.onHit) o.onHit(ms); if (run !== r) return; }
        if (det.timeMs - (lastHit ?? 0) > (lastHit == null ? WAIT : IDLE)) end("idle");
      };
      return true;
    }
    return { start, stop() { end("stopped"); }, get running() { return run !== null; } };
  };
  window.Listen = { detector, mic };
})();

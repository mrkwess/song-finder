/* metronome.js: a steady beat you can hear and see. Engine only: no song, take or show in here.
 *
 * Precedent, what the user sees: every metronome app. A tempo, a higher click on beat 1 of each bar, a count-in before you start.
 * Precedent, how it's built: Web Audio with a lookahead scheduler (Chris Wilson, "A Tale of Two Clocks"). A short timer wakes every
 * 25 ms and schedules every click due in the next 100 ms on the audio clock, so a late timer never makes a late click.
 *
 *   const m = Metronome.make();
 *   m.start({ bpm:120, bar:4, count:2, click:true | false | "count", volume:0.6, onBeat:(i, accent) => {}, onCountEnd:() => {} });
 *   m.set({ bpm, click, volume });   // live; a new bpm applies from the next beat, nothing restarts
 *   m.stop(); m.running;
 *
 * Beat i = 0, 1, 2, ... one every 60/bpm seconds, the first right away. `count` n > 0: beats 0..n-1 are the count-in; beat n is the
 * first after it. It is accented (bar position 0 restarts there), onBeat(n) fires, then onCountEnd(); the beat keeps going. The page
 * stops it if it only wanted the count-in; or passes click:"count", which sounds the count-in beats and nothing after them. onBeat fires when the click sounds, whether or not click is on, so a flash can follow it.
 *
 * Call start() inside a tap: iOS only lets a page make sound after one. The beat grid runs on performance.now(), not on the audio
 * clock, so with no sound (silent switch, no AudioContext, a suspended one) onBeat and onCountEnd still arrive on time.
 * Not here: tap tempo, subdivisions, feel, or choosing a click sound. Those come when a second use needs them (ENGINES.md rule 7).
 */
(function () {
  "use strict";
  const LOOKAHEAD = 100, EVERY = 25;           // ms
  const PITCH = { accent:1600, beat:1000 };    // Hz
  const make = function (o) {
    o = o || {};
    const now = o.now || (() => performance.now());
    let ctx = null, run = null, timer = null;

    function audio() {                          // made once, on the first start(), which is inside a tap
      if (ctx === null) {
        try { const AC = window.AudioContext || window.webkitAudioContext; ctx = AC ? new AC() : false; } catch (e) { ctx = false; }
      }
      if (ctx && ctx.state === "suspended") { try { ctx.resume(); } catch (e) { /* no sound; the beat still runs */ } }
      return ctx || null;
    }
    function sound(r, t, accent, i) {           // t: performance.now() ms at which this click should sound
      if (!r.click || !ctx || ctx.state !== "running") return;
      if (r.click === "count" && !(r.count > 0 && i < r.count)) return;   // count-in beats only
      const at = ctx.currentTime + Math.max(0, (t - now()) / 1000), v = Math.max(0, Math.min(1, r.volume));
      if (v === 0) return;
      const osc = ctx.createOscillator(), g = ctx.createGain();
      osc.frequency.value = accent ? PITCH.accent : PITCH.beat;
      g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(v, at + 0.001); g.gain.exponentialRampToValueAtTime(0.0005, at + 0.05);
      osc.connect(g); g.connect(ctx.destination); osc.start(at); osc.stop(at + 0.06);
    }
    function tick() {
      const r = run; if (!r) return;
      const horizon = now() + LOOKAHEAD;
      while (r.t <= horizon) {
        const i = r.i, t = r.t, after = r.count > 0 && i >= r.count, k = after ? i - r.count : i, accent = k % r.bar === 0;
        sound(r, t, accent, i);
        setTimeout(() => {
          if (run !== r) return;
          r.onBeat && r.onBeat(i, accent);
          if (r.count > 0 && i === r.count && run === r) r.onCountEnd && r.onCountEnd();
        }, Math.max(0, t - now()));
        r.i++; r.t += 60000 / r.bpm;
      }
    }
    return {
      start(p) {
        this.stop(); audio();
        run = { bpm:p.bpm, bar:p.bar > 0 ? p.bar : 4, count:p.count > 0 ? p.count : 0, click:p.click === undefined ? true : p.click,
          volume:p.volume == null ? 0.6 : p.volume, onBeat:p.onBeat, onCountEnd:p.onCountEnd, i:0, t:now() + 20 };
        timer = setInterval(tick, EVERY); tick();
      },
      set(p) { if (!run) return; for (const k of ["bpm", "click", "volume"]) if (p[k] != null) run[k] = p[k]; },
      stop() { clearInterval(timer); timer = null; run = null; },
      get running() { return !!run; },
    };
  };
  window.Metronome = { make };
})();

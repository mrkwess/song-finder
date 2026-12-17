/* tempo.js: beats in, a tempo out. Engine only: no song, wheel or button in here.
 *
 * Precedent, what the user sees: tap tempo in every metronome app and in Song details here. Tap along; from the 2nd tap you get a
 * number; stop for a few seconds and it starts over.
 * Precedent, how it's built: the plain average of the intervals between the last few hits (first to last, divided by the count),
 * which is what Song details did inline since release 42. Moved here so a second use (Stage) and later inputs (a mic hearing
 * claps or sticks) share one estimate instead of each keeping a copy.
 *
 *   const e = Tempo.estimator({ reset:3500, keep:8 });
 *   e.hit()          // a beat just happened, now; returns the bpm so far (a whole number), or null on the 1st hit
 *   e.hit(ms)        // the same, for a beat that happened at ms (a mic reports its own times, in the clock now() reads)
 *   e.reset(); e.count;
 *
 * A hit more than `reset` ms after the one before starts a new run (3.5 s: 20 bpm is 3 s a beat; Dec 16, Yes: slow tempos never
 * registered at 2 s). Only the last `keep` hits count, so a tempo that drifts or changes is followed.
 * Not here: ignoring wild hits, a median, a unit (a dotted quarter is still "one beat" here). Those come when a mic needs them.
 */
(function () {
  "use strict";
  const estimator = function (o) {
    o = o || {};
    const RESET = o.reset ?? 3500, KEEP = o.keep ?? 8, now = o.now || (() => performance.now());
    let hits = [];
    return {
      hit(t) {
        t = t ?? now();
        if (hits.length && t - hits[hits.length - 1] > RESET) hits = [];
        hits.push(t); hits = hits.slice(-KEEP);
        if (hits.length < 2) return null;
        const iv = (hits[hits.length - 1] - hits[0]) / (hits.length - 1);
        return iv > 0 ? Math.round(60000 / iv) : null;   // two hits at the same instant (a mic hearing one clap twice) say nothing
      },
      reset() { hits = []; },
      get count() { return hits.length; },
    };
  };
  window.Tempo = { estimator };
})();

/* keyear.js: you sing a note, it names it once you hold it. Engine only: no screen, song or page in here.
 *
 * Precedent, what the user sees: a tuner that writes down what it heard. How it's built: tuner.js hears the pitch, pitch.js names it;
 * this only decides when a note has been held long enough to count.
 *
 *   const s = KeyEar.steady();  s.push(hz | null, ms)  -> hz of the held note (the middle reading of the last second), or null so far
 *   KeyEar.add(box, name)       -> the box's text with the note added after " / " ; null if that note is already in it
 *   const e = KeyEar.mic({ a4:() => 440, onNote:name => {}, onEnd:why => {} });   // why: "heard" "quiet" "stopped" "denied" "unsupported"
 *   e.start();   // inside a tap.   e.stop();   e.running
 *
 * Needs tuner.js, mic.js, pitch.js and tone.js.
 */
(function () {
  "use strict";
  const HOLD = 1000, GIVEUP = 10000;          // ms
  const mid = a => [...a].sort((x, y) => x - y)[a.length >> 1];
  const cents = (a, b) => 1200 * Math.log2(a / b);

  function steady() {
    let reads = [], since = null;
    return { push(hz, ms) {
      if (since === null) since = ms;
      reads.push({ hz, ms });
      while (reads.length && ms - reads[0].ms > HOLD) reads.shift();
      if (ms - since < HOLD) return null;
      const got = reads.map(r => r.hz).filter(Boolean);
      if (got.length < 8 || got.length < reads.length * 0.8) return null;
      const m = mid(got), third = Math.floor(got.length / 3);
      if (got.filter(f => Math.abs(cents(f, m)) <= 60).length < got.length * 0.8) return null;      // vibrato passes, wandering doesn't
      if (Math.abs(cents(mid(got.slice(-third)), mid(got.slice(0, third)))) > 40) return null;     // still sliding into the note
      return m;
    } };
  }

  function add(box, name) {
    const text = String(box || "").trim().replace(/[\s\/,;]+$/, ""), f = Tone.freq(name, 440);
    if (text.split(/[\/,;]/).some(k => Tone.freq(k, 440) === f)) return null;
    return text ? text + " / " + name : name;
  }

  function mic(o) {
    let s, timer, running = false;
    const m = Tuner.mic({ size:4096, every:60, min:60, max:1500,
      onRead:r => { const hz = s.push(r.clarity > 0.8 ? r.hz : null, performance.now()); if (hz == null) return;
        const name = Pitch.nearest(hz, o.a4 && o.a4()).name; stop("heard"); o.onNote(name); },
      onEnd:why => { clearTimeout(timer); if (!running) return; running = false; o.onEnd && o.onEnd(why); } });
    function stop(why) { clearTimeout(timer); if (!running) return; running = false; m.stop(); o.onEnd && o.onEnd(why || "stopped"); }
    return {
      start() { if (running) return; running = true; s = steady(); timer = setTimeout(() => stop("quiet"), GIVEUP); m.start(); },
      stop:() => stop("stopped"), get running() { return running; } };
  }
  window.KeyEar = { steady, add, mic };
})();

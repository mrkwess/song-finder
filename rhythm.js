/* rhythm.js: meter + grouping + pulse in, one cycle of clicks out. Pure: no sound, song or button in here.
 *
 * Precedent, what the user sees: metronome apps with beat grouping (3+3+2) and subdivisions.
 * Precedent, how it's built: a pure function that turns a description into a list of events; the player (metronome.js) only schedules them.
 *
 *   Rhythm.cycle("4/4", "3+3+2/8", "8")  ->  { meter, grouping, pulse, bar, bars, beats, groups, count, clicks }
 *     clicks   [{ len, level }]   len in beats; level 3 = cycle start, 2 = group, 1 = pulse
 *     groups   group lengths in beats;  count: one bar of plain count-in click lengths;  bar: beats per bar
 *   Rhythm.options("6/8")  ->  grouping texts to offer, the default first
 *   Rhythm.pulses("6/8", grouping)  ->  the pulses that fit:  "off", "8", "3" (triplets), "16"
 *   A grouping that doesn't parse or doesn't fill whole bars gives null.
 *
 * The beat (what the tempo counts) comes from the meter: dotted quarter for 6/8, 9/8, 12/8; half for x/2; otherwise a quarter.
 * A grouping's numbers are in the unit after its slash, or the meter's lower number without one. It may span several bars.
 * Not here: swing or feel.
 */
(function () {
  "use strict";
  const WHOLE = 96;                                  // ticks per whole note: 16th 6, triplet eighth 8, eighth 12, quarter 24
  const STEP = { "8":12, "3":8, "16":6 };
  const sum = a => a.reduce((x, y) => x + y, 0);
  function meterOf(text) {
    const m = /^\s*(\d{1,2})\s*\/\s*(2|4|8|16)\s*$/.exec(text || "");
    if (!m || +m[1] < 1) return null;
    const n = +m[1], d = +m[2], compound = d === 8 && (n === 6 || n === 9 || n === 12);
    return { n, d, compound, bar:n * WHOLE / d, beat:compound ? 36 : d === 2 ? 48 : 24 };
  }
  function defaults(m) {                             // group sizes in the meter's lower number
    if (m.compound) return Array(m.n / 3).fill(3);
    if (m.d === 8 && m.n === 5) return [3, 2];
    if (m.d === 8 && m.n === 7) return [2, 2, 3];
    return Array(m.n).fill(1);
  }
  function parse(m, text) {                          // -> group lengths in ticks, or null
    if (text == null || String(text).trim() === "") return defaults(m).map(x => x * WHOLE / m.d);
    const g = /^\s*(\d{1,2}(?:\s*\+\s*\d{1,2})*)\s*(?:\/\s*(2|4|8|16))?\s*$/.exec(text);
    if (!g) return null;
    const unit = WHOLE / (g[2] ? +g[2] : m.d), ticks = g[1].split("+").map(x => +x * unit);
    return ticks.every(t => t > 0) && sum(ticks) % m.bar === 0 ? ticks : null;
  }
  const wholeQuarters = ticks => ticks.every(t => t % 24 === 0);
  function countBar(m, groups) {                     // plain beats; a bar that isn't a whole number of beats counts its groups
    if (m.bar % m.beat === 0) return Array(m.bar / m.beat).fill(m.beat);
    const first = []; let at = 0;
    for (const g of groups) { if (at >= m.bar) break; first.push(g); at += g; }
    return at === m.bar ? first : parse(m, null);
  }
  function cycle(meter, grouping, pulse) {
    const m = meterOf(meter); if (!m) return null;
    const groups = parse(m, grouping); if (!groups) return null;
    pulse = STEP[pulse] && (pulse !== "3" || wholeQuarters(groups)) ? String(pulse) : "off";
    const step = STEP[pulse], clicks = [];
    groups.forEach((g, i) => {
      const n = step ? Math.ceil(g / step) : 1;
      for (let k = 0; k < n; k++) clicks.push({ len:(step ? Math.min(step, g - k * step) : g) / m.beat, level:k ? 1 : i ? 2 : 3 });
    });
    const beats = x => x / m.beat;
    return { meter:m.n + "/" + m.d, grouping:grouping || "", pulse, bar:beats(m.bar), bars:sum(groups) / m.bar, beats:beats(sum(groups)),
      groups:groups.map(beats), count:countBar(m, groups).map(beats), clicks };
  }
  function options(meter) {
    const m = meterOf(meter); if (!m) return [];
    const list = [defaults(m).join("+") + "/" + m.d];
    const add = (...a) => a.forEach(x => { if (!list.includes(x)) list.push(x); });
    const k = m.n + "/" + m.d;
    if (k === "4/4") add("3+3+2/8", "3+2+3/8", "2+3+3/8", "3+3+4+2+4/8");
    if (k === "6/8") add("2+2+2/8", "1+1+1+1+1+1/8");
    if (k === "7/8") add("3+2+2/8", "2+3+2/8");
    if (k === "5/8") add("2+3/8");
    return list;
  }
  const pulses = (meter, grouping) => {
    const m = meterOf(meter), g = m && parse(m, grouping);
    return !g ? [] : wholeQuarters(g) ? ["off", "8", "3", "16"] : ["off", "8", "16"];
  };
  window.Rhythm = { cycle, options, pulses };
})();

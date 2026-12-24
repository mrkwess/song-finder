/* pitch.js: a pitch described by note, octave, temperament or partial, in; hertz out. And back: the nearest note to a frequency. Pure: no sound, no screen.
 *
 * Precedent, what the user sees: tuner apps (reference pitch, temperament with a root, note name and cents off).
 * Precedent, how it's built: a temperament is a table of 12 offsets in cents from equal temperament, counted from its root.
 *
 *   Pitch.hz({ note:9, octave:4, a4:440, temperament:"equal", root:0 })  -> 440     note and root: 0 = C ... 11 = B
 *   Pitch.nearest(442, 440)  -> { note:9, octave:4, name:"A", cents:7.85 }           cents from equal temperament, as a tuner shows it
 *   Pitch.partial(110, 3)    -> 330
 *   Pitch.temperaments       -> [{ id, name, cents:[12] }], equal first.   To add one, add a line to the table below.
 *
 * The root keeps its equal-tempered pitch and the other notes move around it, so away from equal, A4 may not land on the reference.
 */
(function () {
  "use strict";
  const NAMES = ["C", "C♯", "D", "E♭", "E", "F", "F♯", "G", "A♭", "A", "B♭", "B"];
  const cents = r => 1200 * Math.log2(r);
  const ratios = list => list.map((r, i) => cents(r) - 100 * i);
  // a chain of equal-sized fifths: how many fifths from the root each semitone is, folded into one octave
  const fifths = (fifth, chain) => chain.map((n, i) => { const c = n * cents(fifth); return c - 1200 * Math.floor(c / 1200) - 100 * i; });
  const temperaments = [
    { id:"equal", name:"Equal", cents:Array(12).fill(0) },
    { id:"just", name:"Just (5-limit)", cents:ratios([1, 16/15, 9/8, 6/5, 5/4, 4/3, 45/32, 3/2, 8/5, 5/3, 9/5, 15/8]) },
    { id:"pythagorean", name:"Pythagorean", cents:fifths(3/2, [0, -5, 2, -3, 4, -1, 6, 1, -4, 3, -2, 5]) },
    { id:"meantone", name:"Quarter-comma meantone", cents:fifths(Math.pow(5, 1/4), [0, 7, 2, -3, 4, -1, 6, 1, 8, 3, -2, 5]) },
  ];
  const mod = n => ((n % 12) + 12) % 12;
  function hz(o) {
    const t = temperaments.find(x => x.id === o.temperament) || temperaments[0];
    const semis = o.note + 12 * (o.octave + 1) - 69 + t.cents[mod(o.note - (o.root || 0))] / 100;
    return (o.a4 || 440) * Math.pow(2, semis / 12);
  }
  function nearest(f, a4) {
    if (!(f > 0)) return null;
    const x = 69 + 12 * Math.log2(f / (a4 || 440)), m = Math.round(x), note = mod(m);
    return { note, octave:Math.floor(m / 12) - 1, name:NAMES[note], cents:(x - m) * 100 };
  }
  window.Pitch = { names:NAMES, temperaments, hz, nearest, partial:(f, n) => f * n };
})();

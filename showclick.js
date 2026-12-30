/* showclick.js: the optional count-off in a show (release 103).
 *
 * Precedent, what the user sees: the click button on a song in a live backing-track or setlist app. Precedent, how it's built:
 * a thin caller of metronome.js, like the metronome screen; the song's cycle, the sound, boost and volume are Rehearse's.
 *
 * ShowClick.parts(song) → [button, dot]   for the current song { id, tempo, meter, grouping, pulse }; [] with no tempo.
 *   Starts only by the tap: 2 bars of click, then silence, and the dot keeps flashing the beat until tapped off.
 * ShowClick.stop()                        the page calls it when the song changes or the show screen is left.
 */
(() => {
  const BARS = 2;
  let met = null, on = null;   // on: the song id being counted
  const q = s => document.querySelector(s);
  const paint = () => { const b = q("[data-showclick]"), d = q("[data-showbeat]"), live = !!b && b.dataset.showclick === on;
    if (b) b.setAttribute("aria-pressed", String(live)); if (d) d.hidden = !live; };
  function stop() { if (met) met.stop(); on = null; paint(); }
  function beat() {
    if (!q(`[data-showclick="${CSS.escape(on || "")}"]`)) return stop();
    const d = q("[data-showbeat]"); if (d) { d.classList.add("on"); setTimeout(() => d.classList.remove("on"), 90); }
  }
  function start(s) {
    const p = Rehearse.beat(s);
    met = met || Metronome.make(); on = s.id;
    met.start({ bpm:s.tempo, click:"count", count:BARS * p.cycle.count.length, cycle:p.cycle, voice:p.voice, volume:p.volume, onBeat:beat });
    paint();
  }
  function parts(s) {
    if (on && on !== s.id) stop();
    if (!(s.tempo > 0)) return [];
    const b = document.createElement("button"), d = document.createElement("div");
    b.type = "button"; b.className = "showclick"; b.dataset.showclick = s.id; b.textContent = "\u2669 " + s.tempo;
    b.setAttribute("aria-label", "Count off at " + s.tempo + " beats per minute"); b.setAttribute("aria-pressed", String(on === s.id));
    b.onclick = () => on === s.id ? stop() : start(s);
    d.className = "reh-beat"; d.dataset.showbeat = ""; d.hidden = on !== s.id; d.setAttribute("aria-hidden", "true");
    return [b, d];
  }
  document.addEventListener("visibilitychange", () => { if (document.hidden) stop(); });
  window.ShowClick = { parts, stop };
})();

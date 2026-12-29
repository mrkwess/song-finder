/* meterscreen.js: the level meter. mount() is the picture alone: give it readings from meter.js and it draws them. app() is the
 * app's screen: the picture, the microphone and its buttons (the lab page has its own).
 *
 * Precedent, what the user sees: a real-time analyser: a bar per band on one dB scale, the overall bar set apart at the right.
 *   const s = MeterScreen.mount(el, { weighting:"A", line:"overall" });
 *   s.feed(read);  s.reset();  s.offset = dB or null (null = not calibrated);  s.weighting = "A" | "C";  s.line = "overall" | "bands"
 *   s.tracker, s.picked (band index or null)
 *   s.setFloor() -> the averages so far become zero, each band by its own (false if there's too little to go on);  s.floor = that or null
 *
 *   MeterScreen.app(parent)  listens on opening;  MeterScreen.stop();  .running.   A relative measure: a phone turns its microphone
 *   down for a few seconds after a hit near its maximum (Dec 29, gain test), so loud readings run low and the screen says so.
 */
(function () {
  "use strict";
  const CSS = `.mt{user-select:none;-webkit-user-select:none}.mt-top{display:flex;justify-content:space-between;align-items:end;gap:12px;padding:10px 0 6px;text-align:left}
.mt-big{font-size:52px;line-height:1;font-weight:600;font-variant-numeric:tabular-nums}.mt-big small{font-size:18px;font-weight:400;color:var(--mut);margin-left:6px}
.mt-side{color:var(--mut);font-variant-numeric:tabular-nums;text-align:right}.mt-side b{color:var(--ink)}
.mt canvas{display:block;width:100%;height:300px;touch-action:manipulation}.mt-row{display:flex;gap:8px;justify-content:center;margin-top:10px;flex-wrap:wrap}.mt-row button{min-height:44px}.mt-band{min-height:1.5em;font-variant-numeric:tabular-nums;text-align:center}`;
  function mount(el, o) {
    if (!document.getElementById("mt-css")) { const s = document.createElement("style"); s.id = "mt-css"; s.textContent = CSS; document.head.append(s); }
    el.innerHTML = `<div class="mt"><div class="mt-top"><div class="mt-big"><span data-k="now">–</span><small data-k="unit"></small></div><div class="mt-side">average <b data-k="avg">–</b><br>peak <b data-k="peak">–</b></div></div><canvas></canvas><div class="mt-band" data-k="band"></div></div>`;
    const q = k => el.querySelector(`[data-k=${k}]`), cv = el.querySelector("canvas"), g = cv.getContext("2d");
    const tr = Meter.tracker(), L = 34, R = 34, GAP = 10, TOP = 8, BOT = 20, SPAN = 90;
    let last = null, shown = [], big = null, at = 0, offset = null, floor = null, w = o.weighting || "A", line = o.line || "overall", picked = null;
    // what a level reads as: over the floor when one is set (each band against its own), else plus the source's calibration
    const less = (d, f) => d == null || f == null || d <= Meter.FLOOR || f <= Meter.FLOOR ? null : d - f;
    const band = (d, i) => floor ? less(d, floor.bands[i]) : less(d, -(offset || 0)), all = d => less(d, floor ? floor[w] : -(offset || 0)), spike = d => less(d, floor ? floor.Z : -(offset || 0));
    const fmt = v => v == null ? "–" : (floor && Math.round(v) > 0 ? "+" : "") + (Math.round(v) || 0);
    const set = () => last ? Meter.bands(last.bands.length === 10 ? 1 : 3) : Meter.bands(3);
    const plotW = () => cv.clientWidth - L - R - GAP;
    const lineAt = () => {                                            // the reference line, as it reads
      if (!tr.reads) return null;
      if (line === "overall") return all(tr.avg[w]);
      const a = tr.bandAvg.map(band).filter(v => v != null); return a.length ? a.reduce((s, d) => s + d, 0) / a.length : null;
    };
    function draw() {
      const W = cv.clientWidth, H = cv.clientHeight, r = window.devicePixelRatio || 1; if (!W) return;
      if (cv.width !== Math.round(W * r)) { cv.width = Math.round(W * r); cv.height = Math.round(H * r); }
      const css = getComputedStyle(el), v = n => css.getPropertyValue(n).trim() || "#888";
      const ink = v("--ink"), mut = v("--mut"), rule = v("--line"), acc = v("--acc");
      const top = floor ? Math.max(30, -floor[w]) : offset || 0, hi = Math.ceil(top / 10) * 10, lo = floor ? -10 : hi - SPAN, base = H - BOT;      // the top is as loud as the source can carry
      const y = v => TOP + (hi - Math.max(lo, Math.min(hi, v))) / (hi - lo) * (base - TOP);
      g.setTransform(r, 0, 0, r, 0, 0); g.clearRect(0, 0, W, H); g.font = "11px system-ui,sans-serif"; g.textBaseline = "middle";
      g.textAlign = "right"; g.lineWidth = 1;
      const ref = lineAt(), refY = ref == null ? null : y(ref);
      for (let d = lo; d <= hi; d += 10) { const yy = y(d); g.strokeStyle = rule; g.beginPath(); g.moveTo(L, yy); g.lineTo(W, yy); g.stroke();
        if ((floor ? d % 20 === 0 : (d - lo) % 20 === 10) && (refY == null || Math.abs(yy - refY) > 11)) { g.fillStyle = mut; g.fillText(d, L - 5, yy); } }
      const B = set(), bw = plotW() / B.length; g.textAlign = "center";
      B.forEach((b, i) => {
        const x = L + i * bw, d = band(shown[i], i), m = band(tr.bandMax[i], i);
        if (d != null) { g.fillStyle = acc; g.globalAlpha = picked == null || picked === i ? 1 : 0.4; g.fillRect(x + 1, y(d), bw - 2, base - y(d)); g.globalAlpha = 1; }
        if (m != null) { g.fillStyle = ink; g.fillRect(x + 1, y(m) - 1, bw - 2, 2); }
        if (["63", "250", "1k", "4k", "16k"].includes(b.label)) { g.fillStyle = mut; g.fillText(b.label, x + bw / 2, H - 8); }
      });
      const ox = W - R; g.fillStyle = mut; g.fillText("All", ox + R / 2, H - 8);
      const now = all(big), sp = tr.reads ? spike(tr.spike) : null;
      if (now != null) { g.fillStyle = ink; g.globalAlpha = 0.75; g.fillRect(ox + 3, y(now), R - 6, base - y(now)); g.globalAlpha = 1; }
      if (sp != null) { g.fillStyle = ink; g.fillRect(ox + 3, y(sp) - 1, R - 6, 3); }
      if (refY != null) { g.strokeStyle = ink; g.setLineDash([5, 4]); g.beginPath(); g.moveTo(L, refY); g.lineTo(W, refY); g.stroke(); g.setLineDash([]);
        g.fillStyle = ink; g.font = "600 11px system-ui,sans-serif"; g.textAlign = "right"; g.fillText(fmt(ref), L - 5, refY); }
    }
    function text() {
      q("unit").textContent = floor ? "dB over floor" : offset == null ? `dB${w} (0 = mic's maximum)` : `dB${w}`;
      q("now").textContent = last ? (offset == null || floor ? "" : "≈ ") + fmt(all(big)) : "–";
      q("avg").textContent = tr.reads ? fmt(all(tr.avg[w])) : "–"; q("peak").textContent = tr.reads ? fmt(spike(tr.spike)) + (tr.clipped ? " (max)" : "") : "–";
      const b = picked == null ? null : set()[picked], a = b && tr.bandAvg[picked];
      q("band").textContent = b ? `${b.label.replace("k", " k")}${b.label.includes("k") ? "Hz" : " Hz"} average: ${a == null ? "–" : fmt(band(a, picked)) + (floor ? " dB over floor" : " dB")}` : "";
    }
    const paint = () => { text(); draw(); };
    cv.addEventListener("click", e => {
      const x = e.clientX - cv.getBoundingClientRect().left - L, i = Math.floor(x / plotW() * set().length);
      picked = i < 0 || i >= set().length || i === picked ? null : i; paint();
    });
    const again = () => { shown = []; big = null; draw(); }; window.addEventListener("resize", again);
    paint();
    return { tracker:tr,
      feed(r) {
        const now = performance.now(), drop = Math.min(1, (now - at) / 1000) * 30; at = now;          // rises at once, falls 30 dB a second
        if (last && last.bands.length !== r.bands.length) { tr.reset(); shown = []; picked = null; }
        last = r; tr.add(r);
        shown = r.bands.map((d, i) => d == null ? null : Math.max(d, shown[i] == null ? d : shown[i] - drop));
        big = big == null ? r[w] : Math.max(r[w], big - drop); paint();
      },
      reset() { tr.reset(); paint(); },
      setFloor() { if (tr.reads < 15) return false; floor = { ...tr.avg, bands:tr.bandAvg }; tr.reset(); paint(); return true; },
      set floor(v) { floor = v; paint(); }, get floor() { return floor; },
      set offset(v) { offset = v; paint(); }, get offset() { return offset; },
      set weighting(v) { w = v; big = last ? last[w] : null; paint(); }, get weighting() { return w; },
      set line(v) { line = v; paint(); }, get line() { return line; }, get lineAt() { return lineAt(); }, get picked() { return picked; } };
  }

  // ---- the app's screen
  let M = null, S = null, root = null, floorNow = null, wNow = "A", loudAt = 0, watching = false;   // the floor lasts until the app is closed: tomorrow's room is another room
  const showing = () => !!root && root.isConnected, f = k => root.querySelector(`[data-m=${k}]`);
  function prompt(why) {                                            // the button only shows when a tap is needed, as on the tuner
    if (!showing()) return;
    const b = f("listen"); b.hidden = !!M && M.running && M.state !== "suspended";
    b.textContent = why === "denied" ? "Microphone refused. Tap to try again" : why === "unsupported" ? "No microphone support" : "Tap to listen";
  }
  function labels() { f("floor").textContent = floorNow ? "Clear floor" : "Set floor"; f("w").textContent = "dB" + wNow; }
  function note() {
    f("note").textContent = performance.now() - loudAt < 5000 && loudAt ? "Too loud for this mic: readings run low for a few seconds."
      : floorNow ? "0 is the quiet you set. Loud hits can read low." : "In the quiet room: Reset, wait 10 seconds, then Set floor.";
  }
  function heard(r) { if (!showing()) return M.stop(); if (r.spike >= -1) loudAt = performance.now(); S.feed(r); note(); }
  function start() {
    M = M || Meter.mic({ onRead:heard, onEnd:why => prompt(why) });
    if (M.running) { M.resume(); prompt(); return Promise.resolve(true); }
    const p = M.start(); prompt(); return p.then(ok => { if (ok) { prompt(); setTimeout(() => prompt(), 300); } return ok; });
  }
  const stop = () => { if (M) M.stop(); };
  function app(parent) {
    root = document.createElement("div");
    root.innerHTML = `<div data-m="pic"></div><div class="mt-row"><button type="button" data-m="floor"></button><button type="button" data-m="reset">Reset</button><button type="button" data-m="w" aria-label="Weighting"></button></div>
      <p class="mut" data-m="note" role="status" style="text-align:center;margin:10px 0 0;min-height:2.8em"></p><div class="mt-row"><button type="button" data-m="listen" hidden></button></div>`;
    parent.append(root); loudAt = 0;
    S = mount(f("pic"), { weighting:wNow }); S.floor = floorNow; labels(); note();
    f("reset").onclick = () => S.reset();
    f("w").onclick = () => { wNow = S.weighting = wNow === "A" ? "C" : "A"; labels(); };
    f("floor").onclick = () => { if (floorNow) S.floor = floorNow = null; else if (S.setFloor()) floorNow = S.floor; else { f("note").textContent = "Give it a few seconds first."; return; } S.reset(); labels(); note(); };
    f("listen").onclick = () => start();
    root.addEventListener("pointerdown", () => { if (M && M.running) { M.resume(); setTimeout(() => prompt(), 200); } });
    if (!watching) { watching = true; let was = false; document.addEventListener("visibilitychange", () => {
      if (document.hidden) { was = !!M && M.running; stop(); } else if (was && showing()) { was = false; start(); } }); }
    start();
  }
  window.MeterScreen = { mount, app, stop, get running() { return !!M && M.running; } };
})();

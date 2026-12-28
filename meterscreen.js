/* meterscreen.js: the level meter's picture. Give it readings from meter.js and it draws them; it opens no microphone.
 *
 * Precedent, what the user sees: a real-time analyser: a bar per band on one dB scale, the overall bar set apart at the right.
 *   const s = MeterScreen.mount(el, { weighting:"A", line:"overall" });
 *   s.feed(read);  s.reset();  s.offset = dB or null (null = not calibrated);  s.weighting = "A" | "C";  s.line = "overall" | "bands"
 *   s.tracker, s.picked (band index or null)
 */
(function () {
  "use strict";
  const CSS = `.mt{user-select:none;-webkit-user-select:none}.mt-top{display:flex;justify-content:space-between;align-items:end;gap:12px;padding:10px 0 6px;text-align:left}
.mt-big{font-size:52px;line-height:1;font-weight:600;font-variant-numeric:tabular-nums}.mt-big small{font-size:18px;font-weight:400;color:var(--mut);margin-left:6px}
.mt-side{color:var(--mut);font-variant-numeric:tabular-nums;text-align:right}.mt-side b{color:var(--ink)}
.mt canvas{display:block;width:100%;height:300px;touch-action:manipulation}.mt-band{min-height:1.5em;font-variant-numeric:tabular-nums;text-align:center}`;
  function mount(el, o) {
    if (!document.getElementById("mt-css")) { const s = document.createElement("style"); s.id = "mt-css"; s.textContent = CSS; document.head.append(s); }
    el.innerHTML = `<div class="mt"><div class="mt-top"><div class="mt-big"><span data-k="now">–</span><small data-k="unit"></small></div><div class="mt-side">average <b data-k="avg">–</b><br>peak <b data-k="peak">–</b></div></div><canvas></canvas><div class="mt-band" data-k="band"></div></div>`;
    const q = k => el.querySelector(`[data-k=${k}]`), cv = el.querySelector("canvas"), g = cv.getContext("2d");
    const tr = Meter.tracker(), L = 34, R = 34, GAP = 10, TOP = 8, BOT = 20, SPAN = 90;
    let last = null, shown = [], big = null, at = 0, offset = null, w = o.weighting || "A", line = o.line || "overall", picked = null;
    const fmt = d => d <= Meter.FLOOR ? "–" : String(Math.round(d + (offset || 0)));
    const set = () => last ? Meter.bands(last.bands.length === 10 ? 1 : 3) : Meter.bands(3);
    const plotW = () => cv.clientWidth - L - R - GAP;
    const lineAt = () => {                                            // the reference line, before the offset
      if (!tr.reads) return null;
      if (line === "overall") return tr.avg[w];
      const a = tr.bandAvg.filter(d => d != null && d > Meter.FLOOR); return a.length ? a.reduce((s, d) => s + d, 0) / a.length : null;
    };
    function draw() {
      const W = cv.clientWidth, H = cv.clientHeight, r = window.devicePixelRatio || 1; if (!W) return;
      if (cv.width !== Math.round(W * r)) { cv.width = Math.round(W * r); cv.height = Math.round(H * r); }
      const css = getComputedStyle(el), v = n => css.getPropertyValue(n).trim() || "#888";
      const ink = v("--ink"), mut = v("--mut"), rule = v("--line"), acc = v("--acc");
      const off = offset || 0, hi = Math.ceil(off / 10) * 10, lo = hi - SPAN, base = H - BOT;      // the top is as loud as the source can carry
      const y = d => TOP + (hi - Math.max(lo, Math.min(hi, d + off))) / SPAN * (base - TOP);
      g.setTransform(r, 0, 0, r, 0, 0); g.clearRect(0, 0, W, H); g.font = "11px system-ui,sans-serif"; g.textBaseline = "middle";
      g.textAlign = "right"; g.lineWidth = 1;
      const ref = lineAt(), refY = ref == null ? null : y(ref);
      for (let d = lo; d <= hi; d += 10) { const yy = y(d - off); g.strokeStyle = rule; g.beginPath(); g.moveTo(L, yy); g.lineTo(W, yy); g.stroke();
        if ((d - lo) % 20 === 10 && (refY == null || Math.abs(yy - refY) > 11)) { g.fillStyle = mut; g.fillText(d, L - 5, yy); } }
      const B = set(), bw = plotW() / B.length; g.textAlign = "center";
      B.forEach((b, i) => {
        const x = L + i * bw, d = shown[i], m = tr.bandMax[i];
        if (d != null) { g.fillStyle = acc; g.globalAlpha = picked == null || picked === i ? 1 : 0.4; g.fillRect(x + 1, y(d), bw - 2, base - y(d)); g.globalAlpha = 1; }
        if (m != null && m > Meter.FLOOR) { g.fillStyle = ink; g.fillRect(x + 1, y(m) - 1, bw - 2, 2); }
        if (["63", "250", "1k", "4k", "16k"].includes(b.label)) { g.fillStyle = mut; g.fillText(b.label, x + bw / 2, H - 8); }
      });
      const ox = W - R; g.fillStyle = mut; g.fillText("All", ox + R / 2, H - 8);
      if (big != null) { g.fillStyle = ink; g.globalAlpha = 0.75; g.fillRect(ox + 3, y(big), R - 6, base - y(big)); g.globalAlpha = 1; }
      if (tr.reads && tr.spike > Meter.FLOOR) { g.fillStyle = ink; g.fillRect(ox + 3, y(tr.spike) - 1, R - 6, 3); }
      if (refY != null) { g.strokeStyle = ink; g.setLineDash([5, 4]); g.beginPath(); g.moveTo(L, refY); g.lineTo(W, refY); g.stroke(); g.setLineDash([]);
        g.fillStyle = ink; g.font = "600 11px system-ui,sans-serif"; g.textAlign = "right"; g.fillText(fmt(ref), L - 5, refY); }
    }
    function text() {
      q("unit").textContent = offset == null ? `dB${w}, not calibrated` : `dB${w}`;
      q("now").textContent = last ? (offset == null ? "" : "≈ ") + fmt(big) : "–";
      q("avg").textContent = tr.reads ? fmt(tr.avg[w]) : "–"; q("peak").textContent = tr.reads ? fmt(tr.spike) + (tr.clipped ? " (max)" : "") : "–";
      const b = picked == null ? null : set()[picked], a = b && tr.bandAvg[picked];
      q("band").textContent = b ? `${b.label.replace("k", " k")}${b.label.includes("k") ? "Hz" : " Hz"} average: ${a == null ? "–" : fmt(a) + " dB"}` : "";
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
      set offset(v) { offset = v; paint(); }, get offset() { return offset; },
      set weighting(v) { w = v; big = last ? last[w] : null; paint(); }, get weighting() { return w; },
      set line(v) { line = v; paint(); }, get line() { return line; }, get lineAt() { return lineAt(); }, get picked() { return picked; } };
  }
  window.MeterScreen = { mount };
})();

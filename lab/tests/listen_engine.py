"""listen.js detector alone, Dec 17: no mic, no page. Synthetic sound is built in the page: a clap is a burst of noise that dies in about 8 ms,
a stick a 3 kHz ping that dies in about 4 ms, over room noise. Hit times come back in ms of audio and are compared with where each hit was placed.
Run: python3 lab/tests/listen_engine.py   (needs playwright + chromium; no server)"""
import asyncio, pathlib
from playwright.async_api import async_playwright
ROOT = pathlib.Path(__file__).resolve().parents[2]
fails = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  ({info})" if info else "")); ok or fails.append(name)
SYN = """
window.rng = (s => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; })(7);
window.gauss = () => Math.sqrt(-2 * Math.log(1 - rng())) * Math.cos(2 * Math.PI * rng());
// sig(secs, sr, noise, hits [[ms, amp, kind]], extra(i, t) -> added sample)
window.sig = (secs, sr, noise, hits, extra, noiseEnd) => { const n = Math.round(secs * sr), x = new Float32Array(n);
  for (let i = 0; i < n; i++) { const t = i / sr, nz = noiseEnd == null ? noise : noise + (noiseEnd - noise) * t / secs; x[i] = nz * gauss() + (extra ? extra(i, t) : 0); }
  for (const [ms, amp, kind] of hits) { const s0 = Math.round(ms / 1000 * sr), tau = (kind === "stick" ? 0.004 : 0.008) * sr;
    for (let j = 0; j < sr * 0.06 && s0 + j < n; j++) x[s0 + j] += amp * Math.exp(-j / tau) * (kind === "stick" ? Math.sin(2 * Math.PI * 3000 * j / sr) : gauss()); }
  return x; };
window.run = (x, sr, opts, chunk) => { const d = Listen.detector({ sampleRate: sr, ...(opts || {}) }); const out = [];
  if (!chunk) return d.push(x); for (let i = 0; i < x.length; i += chunk) out.push(...d.push(x.subarray(i, i + chunk))); return out; };
window.every = (a, b, n, from) => Array.from({ length: n }, (_, i) => (from ?? a) + i * b);
0
"""
def close(got, want, tol): return len(got) == len(want) and all(abs(g - w) <= tol for g, w in zip(got, want))   # a hit is stamped with the start of the 3 ms frame that heard it

async def main():
  async with async_playwright() as p:
    b = await p.chromium.launch(); pg = await (await b.new_context()).new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.goto("data:text/html,<html><body></body></html>")
    await pg.add_script_tag(path=str(ROOT / "listen.js")); await pg.add_script_tag(path=str(ROOT / "tempo.js")); await pg.evaluate(SYN)
    ev = pg.evaluate

    H = "every(0, 500, 8, 300).map(t => [t, 0.4])"
    got = await ev(f"run(sig(5, 44100, 0.005, {H}), 44100)"); want = [300 + 500 * i for i in range(8)]
    check("8 claps 500 ms apart over quiet room noise: 8 hits, each within 4 ms of where it was placed", close(got, want, 4), str([round(g - w, 1) for g, w in zip(got, want)]) if len(got) == 8 else str(len(got)))
    got = await ev(f"run(sig(5, 48000, 0.005, {H}), 48000)")
    check("the same at 48000 Hz", close(got, want, 4), str(len(got)))
    got = await ev("run(sig(5, 44100, 0.005, every(0, 500, 8, 300).map(t => [t, 0.3, 'stick'])), 44100)")
    check("8 stick pings: 8 hits", close(got, want, 4), str(len(got)))
    for lvl in (0.01, 0.05):
        got = await ev(f"run(sig(10, 44100, {lvl}, []), 44100)")
        check(f"10 s of room noise at {lvl} with nothing in it: no hits", got == [], str(len(got)))
    got = await ev("run(sig(4, 44100, 0.005, every(0, 200, 15, 300).map(t => [t, 0.4])), 44100)")
    check("300 bpm (200 ms apart): all 15 found", close(got, [300 + 200 * i for i in range(15)], 4), str(len(got)))
    got = await ev("run(sig(4, 44100, 0.01, [[300, 0.5], [800, 0.12], [1300, 0.5], [1800, 0.12]]), 44100)")
    check("a soft hit (0.12, a quarter as loud) among loud ones (0.5) is still heard", len(got) == 4, str(len(got)))
    got = await ev("run(sig(3, 44100, 0.01, [[500, 1], [620, 1], [740, 1], [860, 1], [980, 1], [1300, 0.12]]), 44100)")
    check("a roll of five very loud hits does not deafen it to a soft one 320 ms later", len(got) == 6, str(len(got)))
    got = await ev("run(sig(2, 44100, 0.005, [[500, 0.4], [550, 0.4]]), 44100)")
    check("two hits 50 ms apart are one (gap 100 ms)", len(got) == 1, str(got))
    got = await ev("run(sig(2, 44100, 0.005, [[500, 0.4], [650, 0.4]]), 44100)")
    check("two hits 150 ms apart are two", len(got) == 2, str(got))
    got = await ev("run(sig(2, 44100, 0.005, [[50, 0.4], [400, 0.4]]), 44100)")
    check("a hit in the first 150 ms (the mic opening) is ignored, the real one at 400 ms is heard", len(got) == 1 and abs(got[0] - 400) <= 4, str(got))
    got = await ev("run(sig(4, 44100, 0.005, [], (i, t) => t > 0.5 ? 0.5 * Math.sin(2 * Math.PI * 2000 * t) : 0), 44100)")
    check("a loud tone that starts and holds for 3.5 s is one hit, not a stream", len(got) == 1, str(got))
    got = await ev(f"run(sig(5, 44100, 0.005, {H}, (i, t) => 0.3 * Math.sin(2 * Math.PI * 50 * t)), 44100)")
    check("a loud 50 Hz hum under it all changes nothing: still 8 hits", close(got, want, 4), str(len(got)))
    got = await ev("run(sig(10, 44100, 0.005, every(0, 700, 12, 1000).map(t => [t, 0.6]), null, 0.05), 44100)")
    check("room noise rising tenfold over 10 s: no false hits, all 12 claps found", close(got, [1000 + 700 * i for i in range(12)], 6), str(len(got)))
    a = await ev(f"run(sig(5, 44100, 0.005, {H}), 44100)")
    for ch in (1, 128, 441, 1000, 4096):
        c = await ev(f"run(sig(5, 44100, 0.005, {H}), 44100, null, {ch})")
        check(f"the same hit times however the samples arrive (chunks of {ch})", c == a, str(len(c)))
    r = await ev("(() => { const d = Listen.detector({ sampleRate: 44100 }); const x = sig(2, 44100, 0.005, [[500, 0.4]]); const a = d.push(x), t = d.timeMs; d.reset(); const b = d.push(x); return [a, b, t, d.timeMs]; })()")
    check("reset() starts the clock and the average over; timeMs counts audio", r[0] == r[1] and len(r[0]) == 1 and abs(r[2] - 2000) < 0.1 and abs(r[3] - 2000) < 0.1, str(r))
    hz = await ev(f"(() => {{ const e = Tempo.estimator(); return run(sig(5, 44100, 0.005, {H}), 44100).map(t => e.hit(t)); }})()")
    check("hits go straight into tempo.js: 500 ms claps read as 120 bpm (+-1)", hz[-1] is not None and abs(hz[-1] - 120) <= 1, str(hz))
    check("no page errors", not errs, "; ".join(errs))
    await b.close()
  print("\nFAILED: " + ", ".join(fails) if fails else "\nall pass"); raise SystemExit(1 if fails else 0)
asyncio.run(main())

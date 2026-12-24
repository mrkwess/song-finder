"""clicks.js alone (no app, no server): a fake AudioContext records each burst, and an OfflineAudioContext renders the real ones.
Run: python3 lab/tests/clicks_engine.py   (needs playwright + chromium)"""
import asyncio, pathlib
from playwright.async_api import async_playwright
SRC = pathlib.Path(__file__).resolve().parents[2] / "clicks.js"
fails = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  ({info})" if info else "")); ok or fails.append(name)
RECORD = """(a) => { const [name, level, vol] = a, got = {}; let buffers = 0;
  const c = window.__c || (window.__c = { sampleRate: 1000, destination: {}, n: 0,
    createBuffer(ch, len) { this.n++; return { getChannelData: () => new Float32Array(len) }; },
    createBufferSource() { return { connect() {}, start() {}, stop() {} }; },
    createBiquadFilter() { const f = { frequency: { value: 0 }, Q: { value: 0 }, connect() {} }; window.__f = f; return f; },
    createGain() { return { gain: { setValueAtTime() {}, linearRampToValueAtTime(v) { window.__peak = v; }, exponentialRampToValueAtTime(v, t) { window.__end = t; } }, connect() {} }; } });
  Clicks.voice(name)(c, 1, level, vol);
  return { type: __f.type, hz: __f.frequency.value, peak: __peak, decay: __end - 1, buffers: c.n }; }"""
RENDER = """async (a) => { const [name, level] = a, c = new OfflineAudioContext(1, 4410, 44100); Clicks.voice(name)(c, 0, level, 0.6);
  const d = (await c.startRendering()).getChannelData(0); let peak = 0; for (const x of d) peak = Math.max(peak, Math.abs(x)); return peak; }"""

async def main():
  async with async_playwright() as p:
    b = await p.chromium.launch(); pg = await b.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.goto("data:text/html,<html><body></body></html>"); await pg.add_script_tag(path=str(SRC))
    check("three sounds, Stick first", await pg.evaluate("Clicks.names") == ["Stick", "Dry", "Thud"])
    for name, kind in (("Stick", "bandpass"), ("Dry", "highpass"), ("Thud", "lowpass")):
        r = [await pg.evaluate(RECORD, [name, lv, 0.3]) for lv in (3, 2, 1)]
        check(f"{name}: {kind} noise, and start > group > pulse in loudness", all(x["type"] == kind for x in r) and r[0]["peak"] > r[1]["peak"] > r[2]["peak"] > 0, str([round(x["peak"], 2) for x in r]))
        check(f"{name}: never above full scale at volume 1", all([(await pg.evaluate(RECORD, [name, lv, 1]))["peak"] <= 1 for lv in (3, 2, 1)]))
        out = [await pg.evaluate(RENDER, [name, lv]) for lv in (3, 2, 1)]
        check(f"{name}: audible and unclipped when really rendered", all(0.01 < x <= 1 for x in out), str([round(x, 3) for x in out]))
    for name in ("Stick", "Dry", "Thud"):
        plain = [(await pg.evaluate(RECORD, [name, lv, 0.6]))["peak"] for lv in (3, 2, 1)]
        for boost, up in (("one", (3,)), ("groups", (3, 2))):
            got = await pg.evaluate("""a => [3,2,1].map(lv => { const c = window.__c; Clicks.voice(a[0], a[1])(c, 1, lv, 0.6); return window.__peak; })""", [name, boost])
            check(f"{name} boost {boost}: boosted levels don't drop, the rest halve", all(g >= min(q, got[0]) * 0.6 if lv in up else abs(g - q / 2) < 1e-9 for lv, g, q in zip((3, 2, 1), got, plain)) and got[0] >= 1.6 * got[2], str([round(g, 2) for g in got]))
        loud = await pg.evaluate("""async name => { let m = 0; for (let k = 0; k < 20; k++) { const c = new OfflineAudioContext(1, 4410, 44100); Clicks.voice(name, "one")(c, 0, 3, 1);
          for (const x of (await c.startRendering()).getChannelData(0)) m = Math.max(m, Math.abs(x)); } return m; }""", name)
        check(f"{name}: a boosted beat 1 doesn't clip at volume 1", loud <= 1, str(round(loud, 3)))
    check("the noise buffer is made once per context", (await pg.evaluate(RECORD, ["Dry", 3, 0.5]))["buffers"] == 1)
    r = await pg.evaluate(RECORD, ["Beep", 3, 0.3])
    check("an unknown name plays Stick", r["type"] == "bandpass" and r["hz"] == 4200)
    check("no page errors", not errs, "; ".join(errs))
    await b.close()
  print("\nFAILED: " + ", ".join(fails) if fails else "\nall pass"); raise SystemExit(1 if fails else 0)
asyncio.run(main())

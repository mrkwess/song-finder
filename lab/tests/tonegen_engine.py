"""pitch.js, tonegen.js and lab/tone.html (no app, no server). Pitches are checked as numbers; sounds are really rendered in an OfflineAudioContext.
Run: python3 lab/tests/tonegen_engine.py [folder for screenshots]   (needs playwright + chromium)"""
import asyncio, math, pathlib, sys
from playwright.async_api import async_playwright
ROOT = pathlib.Path(__file__).resolve().parents[2]
fails = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  ({info})" if info else "")); ok or fails.append(name)
near = lambda a, b, tol=0.01: abs(a - b) <= tol
# one second of sound: peak, RMS and pitch (upward zero crossings) after the fade-in
RENDER = """async s => { const c = new OfflineAudioContext(1, 48000, 48000), g = ToneGen.make({ ctx:c }); g.set(s); g.start();
  const d = (await c.startRendering()).getChannelData(0).slice(14400); let peak = 0, sum = 0, up = 0;
  for (let i = 0; i < d.length; i++) { peak = Math.max(peak, Math.abs(d[i])); sum += d[i] * d[i]; if (i && d[i-1] < 0 && d[i] >= 0) up++; }
  return { peak, rms:Math.sqrt(sum / d.length), hz:up / (d.length / 48000) }; }"""
# energy within 5% of each of two frequencies
BAND = """async a => { const [s, ...at] = a, c = new OfflineAudioContext(1, 48000, 48000), g = ToneGen.make({ ctx:c }); g.set(s); g.start();
  const d = (await c.startRendering()).getChannelData(0).slice(14400);
  return at.map(f => { let e = 0; for (let k = -5; k <= 5; k++) { const w = 2 * Math.PI * f * (1 + k / 100) / 48000; let x = 0, y = 0; d.forEach((v, i) => { x += v * Math.cos(w * i); y += v * Math.sin(w * i); }); e += x * x + y * y; } return e; }); }"""

async def main():
  async with async_playwright() as p:
    b = await p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"]); pg = await b.new_page(viewport={"width":390, "height":800}, has_touch=True)
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.goto((ROOT / "lab/tone.html").as_uri())
    hz = lambda **o: pg.evaluate("o => Pitch.hz(o)", o)
    # pitch.js
    check("A4 is the reference", near(await hz(note=9, octave=4, a4=442), 442) and near(await hz(note=0, octave=4), 261.626))
    for t, ratio in (("just", 5/4), ("pythagorean", 81/64), ("meantone", 5/4)):
        r = [await hz(note=n, octave=4, temperament=t, root=0) for n in (0, 4)]
        check(f"{t}: major third over the root", near(r[1] / r[0], ratio, 1e-6) and near(r[0], 261.626))
    r = [await hz(note=n, octave=o, temperament="just", root=9) for n, o in ((9, 3), (1, 4), (4, 4))]
    check("just on A: C sharp and E follow the root across the octave", near(r[0], 220) and near(r[1], 275) and near(r[2], 330))
    check("every offset is a small shift", await pg.evaluate("Pitch.temperaments.every(t => t.cents.length === 12 && t.cents.every(c => Math.abs(c) < 45))"))
    n = await pg.evaluate("Pitch.nearest(330, 440)"); check("nearest note, with cents", n["name"] == "E" and n["octave"] == 4 and near(n["cents"], 1.955))
    # tonegen.js
    base = dict(hz=440, source="sine", filter="off", cutoff=1000, resonance=0, volume=1)
    for s in ("sine", "triangle", "square", "sawtooth"):
        r = await pg.evaluate(RENDER, {**base, "source": s}); check(f"{s}: sounds at 440", abs(r["hz"] - 440) < 3, f"{r['hz']:.1f}")
    worst, quiet = (0, ""), (9, "")
    for s in ("sine", "triangle", "square", "sawtooth", "white", "pink"):
        for f in ("off", "lowpass", "bandpass", "highpass"):
            for res in (0, 0.5, 1):
                for h in (60, 1000):
                    r = await pg.evaluate(RENDER, {**base, "source": s, "filter": f, "resonance": res, "hz": h, "cutoff": h})
                    tag = f"{s} {f} {res} {h}"; worst = max(worst, (r["peak"], tag))
                    if s not in ("white", "pink") or f in ("off", "bandpass"): quiet = min(quiet, (r["rms"], tag))   # noise with its body filtered away is meant to be quiet
    check("no setting passes full scale at full volume", worst[0] <= 1, f"{worst[0]:.2f} {worst[1]}")
    check("no setting goes silent with the filter at the pitch", quiet[0] > 0.02, f"{quiet[0]:.3f} {quiet[1]}")
    for h in (200, 4000):
        r = await pg.evaluate(BAND, [{**base, "source": "white", "filter": "bandpass", "resonance": 1, "hz": h}, h, 1000])
        check(f"noise through a band sits at hz ({h}), not at cutoff", r[0] > 20 * r[1], f"{r[0] / r[1]:.0f} times")
    # the page
    txt = lambda i: pg.inner_text("#" + i)
    check("opens on A4, 440, stopped", await txt("hz") == "440.00 Hz" and await txt("near") == "A4" and await txt("go") == "Start")
    if len(sys.argv) > 1: await pg.screenshot(path=sys.argv[1] + "/tone-note.png", full_page=True)
    await pg.click('#partial [data-v="3"]'); check("partial 3 of A4", await txt("hz") == "1320.0 Hz" and (await txt("near")).startswith("E6 +2 "), await txt("near"))
    await pg.click('#partial [data-v="1"]'); await pg.select_option("#temper", "just"); check("just on C moves A", await txt("hz") == "436.04 Hz", await txt("hz"))
    await pg.select_option("#temper", "equal"); check("the root is off under equal", await pg.is_disabled("#root"))
    await pg.locator("#cols > div:nth-child(2) .rb").first.click(); await pg.wait_for_timeout(1500); check("octave up", await txt("hz") == "880.00 Hz", await txt("hz"))
    await pg.click("#go"); check("Start", await txt("go") == "Stop" and await pg.evaluate("ToneScreen.generator.playing"))
    await pg.click('#by [data-v="hz"]'); check("Hertz keeps the pitch", await pg.input_value("#typed") == "880")
    await pg.fill("#typed", "432,5"); await pg.press("#typed", "Enter"); await pg.wait_for_timeout(50); check("a typed frequency", await txt("hz") == "432.50 Hz", await txt("hz"))
    await pg.fill("#typed", ""); await pg.press("#typed", "Enter"); await pg.wait_for_timeout(50); check("an empty box changes nothing", await pg.input_value("#typed") == "432.5")
    await pg.click("#fine button:nth-child(4)"); check("fine step", await txt("hz") == "432.60 Hz")
    await pg.evaluate("ToneScreen.setHz(5000)"); check("partials past 20 kHz are off", await pg.is_disabled('#partial [data-v="5"]') and not await pg.is_disabled('#partial [data-v="4"]'))
    await pg.evaluate("ToneScreen.setHz(100)"); await pg.click('#source [data-v="pink"]'); check("noise says it has no pitch", await txt("hz") == "Pink noise" and await pg.is_visible("#nopitch"))
    await pg.click('#filter [data-v="bandpass"]'); check("band: the pitch aims it", await txt("hz") == "100.00 Hz" and await pg.is_hidden("#cut"))
    st = await pg.evaluate("ToneScreen.generator.state"); check("the sound got what the page shows", st["source"] == "pink" and st["filter"] == "bandpass" and st["hz"] == 100 and await pg.evaluate("ToneScreen.generator.playing"))
    if len(sys.argv) > 1: await pg.screenshot(path=sys.argv[1] + "/tone-hz.png", full_page=True)
    await pg.click("#go"); check("Stop", not await pg.evaluate("ToneScreen.generator.playing") and await txt("go") == "Start")
    check("nothing wider than the phone", await pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
    check("no page errors", not errs, "; ".join(errs)); await b.close()
  print("\nFAILED: " + ", ".join(fails) if fails else "\nall pass"); raise SystemExit(1 if fails else 0)
asyncio.run(main())

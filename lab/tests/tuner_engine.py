"""tuner.js and lab/tuner.html: detection on tones built in the page (low strings, weak or missing fundamental, noise), then the page
once for real with Chrome's fake microphone playing a low E. Run: python3 lab/tests/tuner_engine.py   (needs playwright + chromium; no server)"""
import asyncio, pathlib, struct, wave, tempfile, math, random, mimetypes
from playwright.async_api import async_playwright
ROOT = pathlib.Path(__file__).resolve().parents[2]
fails = []
def check(name, ok, info=""):
    ok or (fails.append(name), print("FAIL " + name + f"  ({info})"))
SYN = """window.tone = (f, sr, n, amps, noise) => { const x = new Float32Array(n); let s = 1; const r = () => { s = (s * 16807) % 2147483647; return s / 2147483647 - 0.5; };
  for (let i = 0; i < n; i++) { let v = (noise || 0) * r(); amps.forEach((a, k) => v += a * Math.sin(2 * Math.PI * f * (k + 1) * i / sr + k)); x[i] = v; } return x; };
window.off = (f, sr, n, amps, noise) => { const d = Tuner.detect(tone(f, sr, n, amps, noise), sr); return d.hz ? 1200 * Math.log2(d.hz / f) : null; }; 0"""
async def main():
  async with async_playwright() as p:
    b = await p.chromium.launch(); pg = await b.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.goto("data:text/html,<body></body>"); await pg.add_script_tag(path=str(ROOT / "spectrum.js")); await pg.add_script_tag(path=str(ROOT / "tuner.js")); await pg.evaluate(SYN)
    cases = {"sine": [0.3], "string": [0.3, 0.2, 0.15, 0.1], "weak fundamental": [0.02, 0.3, 0.2, 0.1], "no fundamental": [0, 0.3, 0.2, 0.1]}
    for sr in (44100, 48000):
        for f in (30.87, 41.2, 82.41, 110, 196, 329.63, 440, 987.77, 1760):
            for label, amps in cases.items():
                if label == "sine" or f < 1000:
                    c = await pg.evaluate("a => off(...a)", [f, sr, 8192, amps, 0.01])
                    check(f"{f} Hz {label} at {sr} within 2 cents", c is not None and abs(c) < 2, str(c))
    for label, args in (("silence", [100, 48000, 8192, [0], 0]), ("noise", [100, 48000, 8192, [0], 0.5]), ("faint hum", [60, 48000, 8192, [0.002], 0])):
        c = await pg.evaluate("a => off(...a)", args); check(f"{label} reads as nothing", c is None, str(c))
    for sr in (44100, 48000):
      for f in (2093, 2500, 4186, 7902, 12543, 16000, 19000):
        c = await pg.evaluate("a => off(...a)", [f, sr, 8192, [0.3], 0.01]); check(f"{f} Hz at {sr} within 2 cents", c is not None and abs(c) < 2, str(c))
    T = lambda hz, i, lock=None: pg.evaluate("a => Tuner.target(...a)", [hz, i, lock])
    t = await T(84, "guitar"); check("guitar: 84 Hz is the low E, sharp", t["string"] == 0 and t["note"] == 40 and 30 < t["cents"] < 36, str(t))
    t = await T(246.94, "guitar"); check("guitar: B3 is string 5", t["string"] == 4 and abs(t["cents"]) < 1, str(t))
    check("guitar: a bass note and a high note are ignored", await T(41.2, "guitar") is None and await T(880, "guitar") is None)
    check("guitar: locked on A, the low E (5 semitones off) is ignored", await T(82.41, "guitar", 1) is None)
    t = await T(98, "guitar", 1); check("guitar: locked on A, G2 reads 2 semitones flat of A", t["note"] == 45 and -202 < t["cents"] < -198, str(t))
    t = await T(30.87, "bass5"); check("5-string: low B", t["string"] == 0 and abs(t["cents"]) < 1, str(t))
    check("4-string ignores low B", await T(30.87, "bass4") is None)
    check("chromatic stops at 2000 Hz, full range goes on", await T(5000, "chromatic") is None and (await T(5000, "full"))["note"] == 111)
    await b.close()
    sr = 48000; rnd = random.Random(1)
    wav = pathlib.Path(tempfile.mkdtemp()) / "e.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(b"".join(struct.pack("<h", int(32767 * (sum(a * math.sin(2 * math.pi * 82.41 * (k + 1) * i / sr) for k, a in enumerate((0.3, 0.2, 0.1))) + 0.01 * (rnd.random() - 0.5)))) for i in range(sr * 12)))
    b = await p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", f"--use-file-for-fake-audio-capture={wav}"])
    c = await b.new_context(permissions=["microphone"], viewport={"width": 390, "height": 760}, has_touch=True, is_mobile=True); pg = await c.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    async def serve(r):
        f = ROOT / r.request.url.split("localhost/")[1].split("?")[0]
        await (r.fulfill(path=str(f), content_type=mimetypes.guess_type(f.name)[0]) if f.is_file() else r.fulfill(status=404))
    await pg.route("http://localhost/**", serve)
    await pg.goto("http://localhost/lab/tuner.html"); await pg.click("#go"); await pg.wait_for_timeout(1500)
    note = await pg.inner_text("#note"); check("page shows E2", note == "E2", note)
    await pg.click("#meas"); await pg.wait_for_timeout(5300); log = await pg.inner_text("#log")
    check("Measure logs a line for E2 with no other notes", "Medium: E2" in log and "other notes 0" in log, log)
    await pg.select_option("#inst", "guitar"); await pg.wait_for_timeout(800)
    check("guitar: six strings, E marked as heard, in tune", await pg.locator("#strings button").count() == 6 and await pg.locator("#strings button.heard").inner_text() == "E2" and await pg.inner_text("#turn") == "In tune", await pg.inner_text("#turn"))
    await pg.screenshot(path="/tmp/tuner.png")
    await pg.click("#strings button >> nth=1"); await pg.wait_for_timeout(800); check("locked on A, an E shows nothing", await pg.inner_text("#note") == "–", await pg.inner_text("#note"))
    await pg.click("#strings button >> nth=1"); await pg.wait_for_timeout(800); check("tapped again: back to nearest", await pg.inner_text("#note") == "E2")
    await pg.select_option("#inst", "bass4"); await pg.wait_for_timeout(800); check("4-string bass: E2 is high against D2", await pg.inner_text("#note") == "D2" and "down" in await pg.inner_text("#turn"), await pg.inner_text("#note"))
    print(log.strip())
    await pg.click("#go"); check("Stop lets the mic go", await pg.inner_text("#go") == "Start" and await pg.is_disabled("#meas"))
    check("no page errors", not errs, "; ".join(errs)); await b.close()
  print("FAILED: " + ", ".join(fails) if fails else "all pass"); raise SystemExit(1 if fails else 0)
asyncio.run(main())

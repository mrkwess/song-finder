"""meter.js, meterscreen.js and lab/meter.html: levels of made-up sound against known answers, then the page on Chrome's fake microphone."""
import asyncio, math, mimetypes, pathlib, random, struct, sys, tempfile, wave
from playwright.async_api import async_playwright
ROOT = pathlib.Path(__file__).resolve().parents[2]; fails = []
def check(n, ok, d=""):
    if not ok: fails.append(n); print("FAIL", n, d)
near = lambda a, b, t=0.3: abs(a - b) <= t
JS = """([kind, f, amp, per, sr]) => { const n = 16384, x = new Float32Array(n); let s = 7;
  for (let i = 0; i < n; i++) { if (kind === 'sine') x[i] = amp * Math.sin(2 * Math.PI * f * i / sr); else if (kind === 'noise') { s = (s * 16807) % 2147483647; x[i] = amp * (2 * s / 2147483647 - 1); } }
  if (kind === 'click') x[9000] = amp; return Meter.read(x, sr, per); }"""
async def main():
  async with async_playwright() as p:
    b = await p.chromium.launch(); pg = await b.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.set_content("<div id=s></div>")
    for f in ("spectrum.js", "mic.js", "meter.js", "meterscreen.js"): await pg.add_script_tag(path=str(ROOT / f))
    R = lambda *a: pg.evaluate(JS, list(a))
    r = await R("sine", 1000, 0.1, 3, 48000)
    check("1 kHz: overall, A, C and its band agree at -23", all(near(v, -23.01) for v in (r["Z"], r["A"], r["C"], r["bands"][17])), str(r))
    check("1 kHz: spike 3 dB over", near(r["spike"], -20, 0.1), r["spike"]); check("not clipped", r["clipped"] == 0)
    r = await R("sine", 100, 0.1, 3, 48000); check("100 Hz: A -19.1, C -0.3", near(r["A"] - r["Z"], -19.1) and near(r["C"] - r["Z"], -0.3), f'{r["A"]-r["Z"]} {r["C"]-r["Z"]}')
    r = await R("sine", 8000, 0.1, 3, 48000); check("8 kHz: A -1.1, C -3.0", near(r["A"] - r["Z"], -1.1) and near(r["C"] - r["Z"], -3.0))
    for sr in (44100, 48000):
      for i, f in enumerate(await pg.evaluate("Meter.bands(3).map(b => b.hz)")):
        r = await R("sine", f, 0.1, 3, sr); top = max(range(31), key=lambda k: r["bands"][k] if r["bands"][k] is not None else -999)
        check(f"{f:.0f} Hz at {sr} lands in its band", top == i and near(r["bands"][i], -23, 1.5 if f < 45 else 0.5), f'{top} {r["bands"][i]}')
    for per in (3, 1):
      r = await R("noise", 0, 0.5, per, 48000); s = 10 * math.log10(sum(10 ** (d / 10) for d in r["bands"]))
      check(f"noise: bands ({per}) add up to the overall", near(s, r["Z"], 0.4), f'{s} {r["Z"]}')
      check(f"noise: level right ({per})", near(r["Z"], 20 * math.log10(0.5 / math.sqrt(3)), 0.3), r["Z"])
    r = await R("sine", 1000, 1.2, 3, 48000); check("over the top counts as clipped", r["clipped"] > 0)
    r = await R("click", 0, 0.5, 3, 48000); check("one-sample click is a spike", near(r["spike"], -6.02, 0.1) and r["Z"] < -35, str(r["Z"]))
    check("click: a flat spectrum fills each band by its width", all(near(r["bands"][i] - r["bands"][17], 10 * (i - 17) / 3 * math.log10(2), 0.1) for i in range(30)), str(r["bands"]))
    r = await R("none", 0, 0, 3, 48000); check("silence is the floor, not NaN", r["Z"] == -140 and r["bands"][0] == -140)
    r = await R("sine", 1000, 0.1, 3, 16000); check("16 kHz source: bands above 8k are null", r["bands"][27] is None and r["bands"][25] is not None)
    t = await pg.evaluate("""() => { const t = Meter.tracker(), m = (z, s, b) => ({ Z:z, A:z, C:z, spike:s, clipped:0, bands:[b, null] });
      t.add(m(-20, -5, -30)); t.add(m(-40, -30, -50)); const a = { z:t.avg.Z, s:t.spike, b:t.bandAvg[0], x:t.bandMax[0] }; t.reset(); t.add(m(-40, -30, -50)); return [a, { z:t.avg.Z, s:t.spike, x:t.bandMax[0] }]; }""")
    check("average is of energy; spike and band peak hold", near(t[0]["z"], -22.97, .05) and t[0]["s"] == -5 and near(t[0]["b"], -32.97, .05) and t[0]["x"] == -30, str(t))
    check("Reset forgets", near(t[1]["z"], -40, .05) and t[1]["s"] == -30 and t[1]["x"] == -50, str(t))
    await b.close()
    wav = pathlib.Path(tempfile.mkdtemp()) / "n.wav"; rnd = random.Random(1); sr = 48000
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(b"".join(struct.pack("<h", int(32767 * (0.1 * math.sin(2 * math.pi * 1000 * i / sr) + 0.02 * (rnd.random() * 2 - 1)))) for i in range(sr * 10)))
    b = await p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", f"--use-file-for-fake-audio-capture={wav}"])
    c = await b.new_context(permissions=["microphone"], viewport={"width": 390, "height": 760}, has_touch=True, is_mobile=True, device_scale_factor=2); pg = await c.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    async def serve(r):
        f = ROOT / r.request.url.split("localhost/")[1].split("?")[0]
        await (r.fulfill(path=str(f), content_type=mimetypes.guess_type(f.name)[0]) if f.is_file() else r.fulfill(status=404))
    await pg.route("http://localhost/**", serve); await pg.goto("http://localhost/lab/meter.html")
    T = lambda k: pg.inner_text(f"[data-k={k}]")
    await pg.click("#go"); await pg.wait_for_timeout(2500)
    now = await T("now"); check("page reads about -23, marked not calibrated", now in ("-23", "-22") and "not calibrated" in await T("unit"), now)
    box = await pg.locator("canvas").bounding_box(); await pg.touchscreen.tap(box["x"] + 34 + 17.5 * (box["width"] - 78) / 31, box["y"] + 100)
    s = await T("band"); check("tap 1 kHz: its average", s in ("1 kHz average: -23 dB", "1 kHz average: -22 dB"), s)
    pg.once("dialog", lambda d: asyncio.ensure_future(d.accept("85"))); await pg.click("#cal"); await pg.wait_for_timeout(300)
    now = await T("now"); check("calibrated to 85", now in ("≈ 85", "≈ 86") and "not" not in await T("unit"), now)
    a = await pg.evaluate("scr.lineAt"); await pg.select_option("#line", "bands"); z = await pg.evaluate("scr.lineAt"); check("the line moves to the band average", z < a - 5, f"{a} {z}")
    await pg.select_option("#line", "overall"); await pg.wait_for_timeout(300); await pg.screenshot(path="/tmp/meter.png")
    await pg.click("#test"); await pg.wait_for_timeout(20600); log = await pg.inner_text("#log"); check("gain test logs, and says no claps heard", "claps too quiet" in log and "before -2" in log, log); print(log)
    await pg.click("#go"); check("Stop lets the microphone go", not await pg.evaluate("!!mic") and await pg.inner_text("#go") == "Start")
    await pg.reload(); await pg.click("#go"); await pg.wait_for_timeout(1500); check("calibration remembered for this source", "≈" in await T("now"))
    check("no page errors", not errs, str(errs)); await b.close()
  print("meter_engine:", "FAIL %d" % len(fails) if fails else "all pass"); sys.exit(bool(fails))
asyncio.run(main())

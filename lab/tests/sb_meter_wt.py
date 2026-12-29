# The level meter in the app (release 92), phone width, fake microphone: listens on opening, lets the mic go on leaving, Set floor makes
# the present level zero (overall and per band), and a hit near the mic's maximum is flagged. The levels themselves: meter_engine.py.
from harness import T
t = T(path="/setlist/?wt", view={"v": "home"}); pg = t.pg
pg.add_init_script("""window.TRACKS = []; window.AMP = 0.01;
  navigator.mediaDevices.getUserMedia = async () => { const c = new AudioContext(), o = c.createOscillator(), g = window.GAIN = c.createGain(), d = c.createMediaStreamDestination(); o.frequency.value = 1000; g.gain.value = AMP; o.connect(g); g.connect(d); o.start(); c.resume();
    TRACKS.push(d.stream.getTracks()[0]); return d.stream; };""")
pg.reload(); pg.wait_for_timeout(500)
live = lambda: pg.evaluate("TRACKS.filter(x => x.readyState === 'live').length")
K = lambda k: pg.inner_text(f"[data-k={k}]")
n = lambda s: int(s.replace("+", "").split()[0])
b = pg.locator('[data-tool="levels"]'); box = b.bounding_box()
t.ok(b.get_attribute("aria-label") == "Level meter" and box["x"] + box["width"] <= 390 and abs(box["y"] - pg.locator('[data-tool="search"]').bounding_box()["y"]) < 2, "five tools fit one row", box)
pg.set_viewport_size({"width": 360, "height": 760}); x = b.bounding_box(); t.ok(x["x"] + x["width"] <= 360, "and on a 360 phone", x); pg.set_viewport_size({"width": 390, "height": 760})
b.click(); pg.wait_for_timeout(1800)
t.ok(pg.locator("main h1").inner_text() == "Level meter" and pg.evaluate("MeterScreen.running") and live() == 1, "listens as soon as it opens")
t.ok(abs(n(K("now")) + 43) <= 1 and "0 = mic's maximum" in K("unit"), "a quiet tone reads -43, and the zero is named", K("now") + K("unit"))
pg.click("[data-m=reset]"); pg.wait_for_timeout(100); pg.click("[data-m=floor]")
t.ok("few seconds" in pg.inner_text("[data-m=note]") and pg.inner_text("[data-m=floor]") == "Set floor", "too soon after Reset: no floor yet")
pg.wait_for_timeout(1600); pg.click("[data-m=floor]"); pg.wait_for_timeout(900)
t.ok(abs(n(K("now"))) <= 1 and K("unit") == "dB over floor", "Set floor: the same tone is now 0", K("now") + K("unit"))
pg.evaluate("GAIN.gain.value = 0.1"); pg.wait_for_timeout(1200)
t.ok(abs(n(K("now")) - 20) <= 1 and K("now").startswith("+"), "ten times the signal is +20", K("now"))
pg.click("[data-m=reset]"); pg.wait_for_timeout(500); c = pg.locator(".mt canvas").bounding_box()
pg.touchscreen.tap(c["x"] + 34 + 17.5 * (c["width"] - 78) / 31, c["y"] + 100)
t.ok("over floor" in K("band") and abs(n(K("band").split(": ")[1]) - 20) <= 1, "tapped band: +20 over its own floor", K("band"))
t.ok("Too loud" not in pg.inner_text("[data-m=note]"), "no warning yet"); pg.screenshot(path="/tmp/meter-app.png")
pg.evaluate("GAIN.gain.value = 1.0"); pg.wait_for_timeout(500); t.ok("Too loud" in pg.inner_text("[data-m=note]"), "near the maximum: says readings run low")
pg.locator('button[aria-label="Back to Set Builder"]').click(); pg.wait_for_timeout(400)
t.ok(not pg.evaluate("MeterScreen.running") and live() == 0, "‹ lets the mic go")
b.click(); pg.wait_for_timeout(1200); t.ok(K("unit") == "dB over floor" and pg.inner_text("[data-m=floor]") == "Clear floor", "the floor is still set when you come back")
pg.click("[data-m=floor]"); t.ok("maximum" in K("unit"), "Clear floor goes back"); pg.locator("[data-home]").click(); pg.wait_for_timeout(400); t.ok(live() == 0, "⌂ lets the mic go")
pg.evaluate("() => { navigator.mediaDevices.getUserMedia = async () => { throw new Error('no'); }; }"); b.click(); pg.wait_for_timeout(500)
t.ok("refused" in pg.inner_text("[data-m=listen]"), "refused: says so, with a way to try again"); t.done()

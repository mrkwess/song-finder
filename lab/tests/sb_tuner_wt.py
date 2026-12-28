# The tuner in the app (release 91), behind ?wt, phone width, with a fake microphone: it listens on opening, lets the mic go on leaving,
# remembers the instrument, and offers Stop sound when the tone or metronome is going. The reading itself: tuner_engine.py.
from harness import T
t = T(path="/setlist/?wt", view={"v": "home"}); pg = t.pg
pg.add_init_script("""window.TRACKS = []; window.HZ = 110;
  navigator.mediaDevices.getUserMedia = async () => { const c = new AudioContext(), o = c.createOscillator(), d = c.createMediaStreamDestination(); o.frequency.value = HZ; o.connect(d); o.start(); c.resume();
    TRACKS.push(d.stream.getTracks()[0]); return d.stream; };""")
pg.reload(); pg.wait_for_timeout(500)
live = lambda: pg.evaluate("TRACKS.filter(x => x.readyState === 'live').length")
b = pg.locator('[data-tool="gauge"]')
t.ok(b.count() == 1 and b.get_attribute("aria-label") == "Tuner" and b.inner_text().strip() == "", "the tool row has a tuner symbol")
box = b.bounding_box(); t.ok(box["x"] + box["width"] <= 390, "four tools fit the phone's width", box)
b.click(); pg.wait_for_timeout(1200)
t.ok(pg.locator("main h1").inner_text() == "Tuner" and pg.evaluate("TunerScreen.running") and live() == 1, "it listens as soon as it opens")
t.ok(pg.inner_text("#note") == "A2", "and reads a 110 Hz tone", pg.inner_text("#note"))
t.ok(pg.locator("[data-tlisten]").is_hidden() and pg.locator("[data-tquiet]").is_hidden() and pg.locator("[data-home]").count() == 1, "no extra buttons when nothing needs them; ⌂ is there")
pg.select_option("#inst", "guitar"); pg.wait_for_timeout(600); pg.click("#strings button >> nth=1"); pg.wait_for_timeout(600)
t.ok(pg.inner_text("#turn") == "In tune", "guitar, A locked: in tune", pg.inner_text("#turn"))
pg.screenshot(path="/tmp/tuner-app.png")
pg.locator('button[aria-label="Back to Set Builder"]').click(); pg.wait_for_timeout(400)
t.ok(not pg.evaluate("TunerScreen.running") and live() == 0, "‹ lets the mic go")
b.click(); pg.wait_for_timeout(1000)
t.ok(pg.input_value("#inst") == "guitar" and pg.locator('#strings button[aria-pressed="true"]').count() == 0 and live() == 1, "reopens on Guitar, nothing locked")
pg.locator("[data-home]").click(); pg.wait_for_timeout(400); t.ok(live() == 0, "⌂ lets the mic go")
# other sound
pg.locator('[data-tool="metronome"]').click(); pg.wait_for_timeout(300); pg.locator(".ms .mgo").click(); pg.locator('button[aria-label="Back to Set Builder"]').click(); pg.wait_for_timeout(300)
b.click(); pg.wait_for_timeout(600); q = pg.locator("[data-tquiet]")
t.ok(q.is_visible() and pg.evaluate("MetroScreen.playing"), "metronome going: it keeps going, and Stop sound shows")
q.click(); t.ok(not pg.evaluate("MetroScreen.playing") and q.is_hidden(), "Stop sound silences it")
# a refused microphone
pg.locator("[data-home]").click(); pg.wait_for_timeout(300)
pg.evaluate("() => { navigator.mediaDevices.getUserMedia = async () => { throw new Error('no'); }; }"); b.click(); pg.wait_for_timeout(500)
btn = pg.locator("[data-tlisten]"); t.ok(btn.is_visible() and "refused" in btn.inner_text(), "refused: it says so, with a way to try again")
t.done()

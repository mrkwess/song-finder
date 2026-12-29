"""Rehearse step 4 in the app (?wt): Tap saves the song's tempo, the tempo and Tap lock during a count-in or take, count-in then the
take starts (tapped tempo recorded), Cancel count-in writes nothing, leaving the screen drops a count-in, the click starts and stops
with Go / Pause / Stop, and settings are kept. A stand-in for metronome.js records starts and stops. Run with the local server."""
from harness import T, seed_db

db = seed_db()
for d in db["Details"]:
    if d["Entry ID"] == "e0": d["Tempo"] = "120"; d["Key"] = "A"; d["Notes"] = "keep me"
t = T(path="/setlist/?wt", view={"v": "stage", "id": "sh-a", "mode": "reh"}, db=db); pg = t.pg
click = lambda name: (pg.get_by_role("button", name=name, exact=True).click(), pg.wait_for_timeout(150))
runs = lambda: t.db()["Runs"]
det = lambda i: next(d for d in t.db()["Details"] if d["Entry ID"] == i)
spy = """() => { const real = Metronome.make; window.__m = []; Metronome.make = () => { const m = real(); return {
  start: p => { __m.push(['start', p.bpm, p.count, p.click]); m.start(p); }, set: p => m.set(p),
  stop: () => { if (m.running) __m.push(['stop']); m.stop(); }, get running() { return m.running; } }; }; }"""
pg.evaluate(spy)
on = lambda: (pg.evaluate("__m.filter(x => x[0] == 'start').length - __m.filter(x => x[0] == 'stop').length"))

t.ok(pg.locator("[data-temporow]").count() == 1 and pg.locator(".tonebtn").inner_text() == "♪ A", "tempo row and pitch pipe")
t.ok("null" not in pg.locator("[data-rehearse]").inner_text(), "a song with no links shows no 'null'", pg.locator("[data-rehearse]").inner_text())
for _ in range(3): pg.locator("[data-tap]").click(); pg.wait_for_timeout(600)
bpm = int(det("e0")["Tempo"])
t.ok(85 <= bpm <= 102 and det("e0")["Notes"] == "keep me", "Tap saves the tempo and leaves the other fields", det("e0"))
click("Go"); t.ok(on() == 1, "a take starts the beat (flash on)")
t.ok(pg.locator("[data-temporow]").evaluate("e => e.inert"), "tempo and Tap locked during a take")
click("Pause"); t.ok(on() == 0, "Pause stops the beat")
click("Resume"); t.ok(on() == 1, "Resume starts it again")
click("Stop"); t.ok(on() == 0, "Stop stops it")

pg.evaluate("localStorage.setItem('rehearse.opts', JSON.stringify({countIn:2, click:'Take', vol:6, flash:true}))"); pg.reload(); pg.wait_for_timeout(500); pg.evaluate(spy)
n = len(runs()); click("Again")
t.ok(len(runs()) == n and pg.get_by_role("button", name="Cancel count-in").count() == 1, "count-in comes before the take")
pg.wait_for_timeout(2200)
go = runs()[-1]; t.ok(len(runs()) == n + 1 and go["Event"] == "go" and go["Tempo"] == bpm, "then the take starts, at the tapped tempo", go)
t.ok(pg.evaluate("__m[0]") == ["start", bpm, 2, True] and on() == 1, "one start, with the count-in and the click", pg.evaluate("__m"))
click("Stop"); n = len(runs())
click("Again"); click("Cancel count-in"); pg.wait_for_timeout(1800)
t.ok(len(runs()) == n and on() == 0, "Cancel count-in writes nothing")
click("Again"); click("Show"); pg.wait_for_timeout(1800)
t.ok(len(runs()) == n and on() == 0, "leaving the screen drops the count-in and the click", pg.evaluate("__m"))
# Boost (release 93): offered, kept, and passed to the click's voice; settings saved before it existed read as Off
click("Rehearse")
pg.evaluate("() => { const v = Clicks.voice; window.__v = []; Clicks.voice = (n, b) => { __v.push(b); return v(n, b); }; }")
t.ok(pg.locator('[aria-label="Boost the accented clicks"]').count() >= 1, "Boost is among the click options")
click("Again"); pg.wait_for_timeout(200); t.ok(pg.evaluate("__v.at(-1)") == "", "older saved settings: no boost", pg.evaluate("__v")); click("Cancel count-in")
pg.evaluate("localStorage.setItem('rehearse.opts', JSON.stringify({countIn:0, click:'Take', vol:6, flash:true, boost:'Beat 1'}))"); pg.reload(); pg.wait_for_timeout(500)
pg.evaluate("() => { const v = Clicks.voice; window.__v = []; Clicks.voice = (n, b) => { __v.push(b); return v(n, b); }; }")
click("Again"); t.ok(pg.evaluate("__v.at(-1)") == "one", "Boost on Beat 1 reaches the click", pg.evaluate("__v")); click("Stop")
t.ok(not t.errs, "no page errors", t.errs)
raise SystemExit(1 if t.fails else 0)

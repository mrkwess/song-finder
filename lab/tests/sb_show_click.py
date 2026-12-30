"""Count-off in a show (release 103): a tap counts 2 bars at the song's tempo, then silent flashing; stops on Next, leaving, tap."""
from harness import T, seed_db
db = seed_db()
db["Details"][0].update(Tempo="240", Meter="4/4")
db["Details"][1].update(Tempo="100")
db["Runs"] = [{"Run ID":"r1", "Show ID":"sh-a", "Set":"1", "Pos":"1", "Entry ID":"e0", "Event":"song", "Time":"2026-12-29T20:00:00Z"}]
SPY = """() => { window.CL = []; const o = Clicks.voice.bind(Clicks); Clicks.voice = (...a) => { const v = o(...a); return (c, at, l, vol) => { CL.push(l); v(c, at, l, vol); }; };
  window.FL = 0; new MutationObserver(m => m.forEach(x => { if (x.target.matches && x.target.matches('[data-showbeat].on')) FL++; })).observe(document.body, { subtree:true, attributes:true, attributeFilter:['class'] }); }"""
def go():
    t = T(view={"v":"stage", "id":"sh-a", "set":1}, db=db); pg = t.pg
    pg.evaluate("localStorage.setItem('sb.run.sh-a', JSON.stringify({ id:'r1' }))"); pg.reload(); pg.wait_for_timeout(500); pg.evaluate(SPY); return t, pg
t, pg = go()
n = lambda: pg.evaluate("[CL.length, FL]")
pressed = lambda: pg.get_attribute("[data-showclick]", "aria-pressed")
pg.wait_for_timeout(600); t.ok(n() == [0, 0] and pressed() == "false", "silent until tapped", n())
pg.click("[data-showclick]"); pg.wait_for_timeout(3200)
a = n(); t.ok(a[0] == 8, "8 clicks: 2 bars of 4/4", a)
t.ok(a[1] >= 11, "the flash carries on after the count", a)
pg.screenshot(path="/tmp/click.png")
pg.click("[data-showclick]"); b = n(); pg.wait_for_timeout(700); t.ok(n() == b and pressed() == "false", "a second tap stops it", [b, n()])
pg.click("[data-showclick]"); pg.wait_for_timeout(300); pg.click(".stg-btns .go"); b = n(); pg.wait_for_timeout(1500)
t.ok(n() == b and pressed() == "false" and pg.inner_text("[data-showclick]").endswith("100"), "Next stops it and starts nothing", [b, n()])
pg.click("[data-showclick]"); pg.wait_for_timeout(300); pg.click(".modeseg [data-mode=reh], .modeseg button:nth-child(2)"); pg.wait_for_timeout(200); b = n(); pg.wait_for_timeout(1500)
t.ok(n() == b, "switching to Rehearse stops it", [b, n()])
pg.click(".modeseg button:nth-child(1)"); pg.wait_for_timeout(200)
t.ok(pressed() == "false" and not pg.is_visible("[data-showbeat]"), "back in Show it is off")
pg.click(".stg-btns .go"); pg.wait_for_timeout(200)
t.ok(pg.locator("[data-showclick]").count() == 0, "no tempo, no button")
t.done()

# Grouping and Pulse per song (release 94): pickers in Song details once both columns are in the Details tab, following the meter;
# Rehearse's click uses them. Without the columns nothing new shows. The rhythms themselves: rhythm_engine.py.
from harness import T, seed_db
G, P = '[aria-label="Grouping of the beats"]', '[aria-label="Pulse: subdivision clicks"]'
t = T(path="/setlist/?wt", view={"v": "song", "key": "e0"}); pg = t.pg
t.ok(pg.locator("[data-pick=feel]").count() == 0 and pg.locator("[data-pick=meter]").count() == 1, "no columns in the sheet: no pickers"); t.b.close(); t.p.stop()
db = seed_db()
for d in db["Details"]: d["Grouping"] = d["Pulse"] = ""
db["Details"][0].update({"Meter": "4/4", "Tempo": "100", "Notes": "keep me"}); db["Details"][1].update({"Meter": "4/4", "Grouping": "my own words"}); db["Details"][2].update({"Meter": "N/A"})
t = T(path="/setlist/?wt", view={"v": "song", "key": "e0"}, db=db); pg = t.pg
det = lambda i: next(d for d in t.db()["Details"] if d["Entry ID"] == i)
def arrow(sel, n, times=1):
    for _ in range(times): pg.locator(f"[data-pick=feel] .pk, [data-pick=meter]").filter(has=pg.locator(sel)).last.locator(".rb").nth(n).click(); pg.wait_for_timeout(900)
t.ok(pg.locator(G).count() >= 1 and pg.locator(P).count() >= 1, "both columns there: both pickers")
t.ok(pg.locator('label', has_text='Grouping').count() == 0 and pg.locator('label', has_text='Pulse').count() == 0, "and not a second time as text boxes")
b = pg.locator("[data-pick=feel]").bounding_box(); t.ok(b["x"] + b["width"] <= 390, "they fit the phone", b); pg.screenshot(path="/tmp/feel.png")
arrow(G, 0); g = det("e0")["Grouping"]; t.ok(g in ("3+3+2/8", "3+3+4+2+4/8") and det("e0")["Notes"] == "keep me", "one step on Grouping saves it, other fields stay", g)
arrow(P, 0); pu = det("e0")["Pulse"]; t.ok(pu in ("8", "16"), "Pulse saves", pu)
view = lambda v: (pg.evaluate("v => { localStorage.setItem('sb.view', JSON.stringify(v)); history.replaceState(v, ''); }", v), pg.reload(), pg.wait_for_timeout(500))
view({"v": "stage", "solo": "e0"})
pg.evaluate("localStorage.setItem('rehearse.opts', JSON.stringify({countIn:0, click:'Take', vol:6, flash:true}))"); pg.reload(); pg.wait_for_timeout(500)
pg.evaluate("() => { const real = Metronome.make; window.__c = []; Metronome.make = () => { const m = real(); return { start:p => { __c.push([p.cycle.meter, p.cycle.grouping, p.cycle.pulse]); m.start(p); }, set:p => m.set(p), stop:() => m.stop(), get running() { return m.running; } }; }; }")
pg.get_by_role("button", name="Go", exact=True).click(); pg.wait_for_timeout(300)
t.ok(pg.evaluate("__c[0]") == ["4/4", g, pu], "Rehearse's click uses the song's grouping and pulse", pg.evaluate("__c")); pg.get_by_role("button", name="Stop", exact=True).click(); pg.wait_for_timeout(200)
view({"v": "song", "key": "e0"}); pg.evaluate("document.querySelector('[data-pick=meter]').scrollIntoView({block:'center'})")
top = pg.locator("[data-meter] .roller").first.locator(".rb"); top.nth(1).click(); pg.wait_for_timeout(1000)
t.ok(det("e0")["Meter"] in ("3/4", "5/4") and det("e0")["Grouping"] == "", "a new meter takes out a grouping that no longer fits", det("e0"))
view({"v": "song", "key": "e1"}); f = pg.locator("textarea, input:not([type=hidden])").last; f.fill("hello"); f.dispatch_event("change"); pg.wait_for_timeout(300)
t.ok(det("e1")["Grouping"] == "my own words", "text that isn't a grouping isn't overwritten by saving something else", det("e1"))
view({"v": "song", "key": "e2"}); t.ok(pg.locator("[data-pick=feel]").is_hidden(), "meter N/A: nothing to group"); t.done()

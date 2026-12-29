"""Rehearse screen in the app (Stage takes step 3, behind ?wt): the Show / Rehearse switch, takes into the Runs log with their own
run, pause, retake, Next, swipe left discards with Undo, lengths, a running take locks set and mode, Song details' timer button,
and nothing of it without ?wt. Run with the local server (see README)."""
from harness import T, seed_db

db = seed_db()
for d in db["Details"]:
    if d["Entry ID"] == "e0": d["Tempo"] = "120"
view = {"v": "stage", "id": "sh-a"}
t = T(path="/setlist/?wt", view=view, db=db); pg = t.pg
click = lambda name: (pg.get_by_role("button", name=name, exact=True).click(), pg.wait_for_timeout(120))
runs = lambda: t.db()["Runs"]
clock = lambda: pg.locator(".reh-time").inner_text()
title = lambda: pg.locator("[data-rehearse] .stg-now").inner_text()
OFF = [0]
def advance(sec):   # move the page's clock on (the total survives a reload)
    OFF[0] += sec * 1000
    pg.evaluate(f"() => {{ const D = Date; window.__off = {OFF[0]}; if (!window.__D) {{ window.__D = D; window.Date = class extends D {{ constructor(...a) {{ a.length ? super(...a) : super(D.now() + window.__off); }} static now() {{ return D.now() + window.__off; }} }}; }} }}")
    pg.wait_for_timeout(450)

t.ok(pg.locator("[data-mode=show]").count() == 1 and pg.locator("[data-rehearse]").count() == 0, "a show opens in Show mode")
click("Start: Alpha"); shown = len(runs())
click("Rehearse")
t.ok(pg.locator("[data-rehearse]").count() == 1 and title() == "Alpha", "Rehearse shows the set's first song")
click("Go"); advance(100)
go = runs()[-1]
t.ok(go["Event"] == "go" and go["Tempo"] == 120 and go["Take"] and go["Show ID"] == "sh-a" and go["Run ID"] != runs()[0]["Run ID"], "Go logs tempo and take, in its own run", go)
t.ok(clock() in ("1:40", "1:41"), "the clock runs", clock())
t.ok(pg.get_by_role("button", name="Show", exact=True).is_disabled() and pg.get_by_role("button", name="Next: Bravo").count() == 0, "a running take locks the mode and hides Next")
click("Pause"); held = clock(); advance(50); t.ok(clock() == held, "paused: the clock holds", clock())
pg.reload(); pg.wait_for_timeout(500); t.ok(clock() == held and title() == "Alpha", "a reload keeps the running take", clock())
advance(0)
click("Resume"); advance(100); click("Stop")
t.ok(pg.locator("#takelist [data-take]").count() == 1 and pg.get_by_role("button", name="Again", exact=True).count() == 1, "Stop keeps the take", pg.locator("#takelist").inner_text())
click("Again"); advance(30); click("Retake")
ev = [r["Event"] for r in runs()[-3:]]; t.ok(ev == ["go", "discard", "go"], "Retake discards and starts over", ev)
advance(202); click("Stop")
length = pg.locator("[data-length]").inner_text()
t.ok(pg.locator("#takelist [data-take]").count() == 2 and "2 rehearsals" in length, "two kept takes give the length", length)
t.swipe("#takelist [data-take]")
t.ok(pg.locator("#takelist [data-take]").count() == 1 and runs()[-1]["Event"] == "discard", "swipe left discards", runs()[-1])
t.undo()
t.ok(pg.locator("#takelist [data-take]").count() == 2 and runs()[-1]["Event"] == "undo", "Undo brings it back", runs()[-1])
t.swipe("#takelist [data-take]"); click("Go")
t.ok(not pg.locator("#undo button").is_visible(), "Go drops the pending Undo, which would pop the go")
advance(5); click("Stop")
click("Next: Bravo"); t.ok(title() == "Bravo" and clock() == "0:00", "Next moves on without starting")
click("Show")
t.ok(pg.get_by_role("button", name="Next: Bravo").count() == 1 and pg.locator("[data-rehearse]").count() == 0, "Show mode kept its place")
click("Undo"); t.ok(pg.get_by_role("button", name="Start: Alpha").count() == 1, "Show's Undo takes back its own tap only")

pg.evaluate("() => { const d = JSON.parse(localStorage.getItem('sb.db')); d.Shows[0].Type = 'rehearsal'; localStorage.setItem('sb.db', JSON.stringify(d)); localStorage.setItem('sb.view', JSON.stringify({v:'stage', id:'sh-a'})); history.replaceState(null, ''); }")
pg.reload(); pg.wait_for_timeout(500)
t.ok(pg.locator("[data-mode=reh]").count() == 1, "a rehearsal-type show opens in Rehearse")

pg.evaluate("() => { localStorage.setItem('sb.view', JSON.stringify({v:'song', key:'e2'})); history.replaceState(null, ''); }"); pg.reload(); pg.wait_for_timeout(500)
click("Rehearse this song"); t.ok(title() == "Charlie" and pg.locator("[data-rehlist]").count() == 0, "Song details' timer opens that song alone")
click("Go"); advance(60); click("Stop")
r = runs()[-1]; t.ok(r["Show ID"] == "" and r["Entry ID"] == "e2", "a lone take has no show", r)
pg.locator(".top .navb:not(.homeb)").click(); pg.wait_for_timeout(300); t.ok(pg.get_by_role("button", name="Rehearse this song").count() == 1, "Back returns to Song details")

pg.goto("http://localhost:8765/setlist/?classic"); pg.wait_for_timeout(400)
t.ok(pg.get_by_role("button", name="Rehearse this song").count() == 0, "no timer button without ?wt")
pg.evaluate("() => { localStorage.setItem('sb.view', JSON.stringify({v:'stage', id:'sh-a'})); history.replaceState(null, ''); }"); pg.reload(); pg.wait_for_timeout(500)
t.ok(pg.locator("[data-mode]").count() == 0 and pg.locator("[data-rehearse]").count() == 0, "no switch without ?wt, even for a rehearsal show")
t.done()

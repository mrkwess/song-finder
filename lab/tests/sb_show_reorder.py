"""Reorder during a show (release 102): hold-drag the songs still to come; it changes the set; Undo; played and current stay put."""
from harness import T, seed_db
db = seed_db()
db["Slots"] = [{"Show ID":"sh-a", "Set":"1", "Pos":str(n), "Entry ID":f"e{n-1}"} for n in range(1, 5)]
db["Runs"] = [{"Run ID":"r1", "Show ID":"sh-a", "Set":"1", "Pos":"2", "Entry ID":"e1", "Event":"song", "Time":"2026-12-29T20:00:00Z"}]
t = T(view={"v":"stage", "id":"sh-a", "set":1}, db=db); pg = t.pg
pg.evaluate("localStorage.setItem('sb.run.sh-a', JSON.stringify({ id:'r1' }))"); pg.reload(); pg.wait_for_timeout(500)
order = lambda: [s["Entry ID"] for s in sorted((s for s in t.db()["Slots"] if s["Set"] in (1, "1") and s["Entry ID"]), key=lambda s: int(s["Pos"]))]
nxt = lambda: pg.inner_text(".stg-btns .go")
t.ok(pg.locator("[data-show]").count() == 2, "only the two songs still to come can be lifted", pg.locator("[data-show]").count())
h = pg.locator("[data-show]").first.bounding_box()["height"]
t.hold_move("[data-show][data-key=e3]", -h * 1.2)
t.ok(order() == ["e0", "e1", "e3", "e2"], "Delta dragged above Charlie changes the set", order())
t.ok(nxt() == "Next: Delta", "Next follows the new order", nxt())
t.ok(pg.inner_text(".stg-now") == "Bravo", "current song unchanged", pg.inner_text(".stg-now"))
pg.screenshot(path="/tmp/show.png")
t.undo(); t.ok(order() == ["e0", "e1", "e2", "e3"], "Undo puts it back", order())
t.hold_move("[data-show][data-key=e3]", -h * 5)
t.ok(order() == ["e0", "e1", "e3", "e2"], "dragged far up it stops after the current song", order())
t.hold_move("[data-show][data-key=e3]", h * 1.5)
t.ok(order() == ["e0", "e1", "e2", "e3"], "and drags back down", order())
t.swipe("[data-show][data-key=e2]")
t.ok(order() == ["e0", "e1", "e2", "e3"] and pg.locator(".swipebg").count() == 0, "a swipe does nothing", order())
b = t.center(".slot.cur"); t.hold_move(".slot.cur", h * 2)
t.ok(order() == ["e0", "e1", "e2", "e3"], "the current song can't be moved", order())
t.done()

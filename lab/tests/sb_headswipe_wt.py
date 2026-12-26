# Swiping the right column's header turns sets (release 64), behind ?wt, phone width. Left = next, right = previous.
from harness import T, seed_db
db = seed_db()
for no, nm in (("2", "Late"), ("3", "Encore")):
    db["Sets"].append({"Show ID": "sh-a", "Set": no, "Name": nm, "Target (min)": "20", "Flex (min)": "0"})
    db["Slots"].append({"Show ID": "sh-a", "Set": no, "Pos": "1", "Entry ID": "e2"})
t = T(path="/setlist/?wt", view={"v": "show", "id": "sh-a"}, db=db); pg = t.pg
head = lambda side: f'#wt .laycols > [data-side="{side}"] > .boxh'
sides = lambda: pg.evaluate("[...document.querySelectorAll('#wt .laycols > [data-side]')].map(c => c.dataset.key)")
def swipe(sel, dx, shot=None):
    b = pg.locator(sel).bounding_box(); x, y = b["x"] + b["width"] / 2 - dx / 2, b["y"] + b["height"] / 2
    t.touch("touchStart", x, y)
    for i in range(1, 9): t.touch("touchMove", x + dx * i / 8, y); pg.wait_for_timeout(30)
    if shot:
        a, c = pg.locator(".swipebg").bounding_box(), pg.locator('#wt .laycols > [data-side="right"]').bounding_box()
        t.ok(abs(a["y"] - b["y"]) <= 2 and abs(a["height"] - b["height"]) <= 2 and abs(a["x"] - c["x"]) <= 2, "the panel with the set's name sits exactly behind the header", (a, b))
        pg.screenshot(path=shot)
    t.touch("touchEnd"); pg.wait_for_timeout(350)
t.ok(sides() == ["stage", "set:1"], "starts with the shortlist left, the first set right", sides())
t.ok(pg.eval_on_selector(head("right"), "e => getComputedStyle(e).touchAction") == "none", "the browser leaves the right header's sideways and upward moves to the app")
swipe(head("right"), -110, "/tmp/headswipe.png"); t.ok(sides() == ["stage", "set:2"], "swipe left: the next set", sides())
swipe(head("right"), -110); t.ok(sides() == ["stage", "set:3"], "again: the one after", sides())
swipe(head("right"), -110); t.ok(sides() == ["stage", "set:3"], "stops at the last set", sides())
swipe(head("right"), 110); t.ok(sides() == ["stage", "set:2"], "swipe right: the one before", sides())
swipe(head("right"), 110); swipe(head("right"), 110); t.ok(sides() == ["stage", "set:1"], "stops at the first set, never onto the shortlist", sides())
swipe(head("left"), -110); t.ok(sides() == ["stage", "set:1"], "the left header doesn't swipe", sides())
# with a set on the left, it's skipped
pg.locator(head("left") + " .boxt").click(); pg.locator(".boxpop button", has_text="Late").click(); pg.wait_for_timeout(300)
t.ok(sides() == ["set:2", "set:1"], "set 2 picked for the left", sides())
swipe(head("right"), -110); t.ok(sides() == ["set:2", "set:3"], "swipe left skips the left column's set", sides())
swipe(head("right"), 110); t.ok(sides() == ["set:2", "set:1"], "and back the same way", sides())
# from the shortlist on the right
pg.locator(head("left") + " .boxt").click(); pg.locator(".boxpop button", has_text="swaps").click(); pg.wait_for_timeout(300)
pg.locator('#wt .laytab[data-pane="stage"]').click(); pg.wait_for_timeout(300)
t.ok(sides() == ["set:1", "stage"], "shortlist on the right", sides())
swipe(head("right"), -110); t.ok(sides() == ["set:1", "set:2"], "swipe left from the shortlist: first set not on the left", sides())
t.done()

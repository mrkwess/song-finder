# The left column is picked from a list on its title (release 54), behind ?wt, phone width. A header tap no longer closes a column.
from harness import T, seed_db
db = seed_db(); db["Sets"].append({"Show ID": "sh-a", "Set": "2", "Name": "Late", "Target (min)": "20", "Flex (min)": "0"})
db["Slots"].append({"Show ID": "sh-a", "Set": "2", "Pos": "1", "Entry ID": "e2"})
t = T(path="/setlist/?wt", view={"v": "show", "id": "sh-a"}, db=db); pg = t.pg
title = lambda side: f'#wt .laycols > [data-side="{side}"] > .boxh .boxt'
sides = lambda: pg.evaluate("[...document.querySelectorAll('#wt .laycols > [data-side]')].map(c => c.dataset.key)")
items = lambda: pg.locator(".boxpop button").all_inner_texts()
def tap(sel):
    b = pg.locator(sel).first.bounding_box(); t.touch("touchStart", b["x"] + min(40, b["width"] / 2), b["y"] + b["height"] / 2); pg.wait_for_timeout(50); t.touch("touchEnd"); pg.wait_for_timeout(350)
def pick(word): pg.locator(".boxpop button", has_text=word).click(); pg.wait_for_timeout(300)
tap(title("right"))
t.ok(sides() == ["stage", "set:1"] and pg.locator(".boxpop").count() == 0, "tapping the right title does nothing (tabs pick that side)", sides())
tap(title("left"))
it = [x.replace("\n", " ") for x in items()]
t.ok(len(it) == 3 and "✓" in it[0] and "swaps sides" in it[1] and "Late" in it[2], "tapping the left title lists all three, marking what's on each side", it)
box = pg.locator(".boxpop").bounding_box() if pg.locator(".boxpop").count() else None
t.ok(box is not None and box["x"] >= 0 and box["x"] + box["width"] <= 390, "the list is on the screen", box)
pg.screenshot(path="/tmp/leftlist.png")
pick("Late")
t.ok(sides() == ["set:2", "set:1"] and pg.locator(".boxpop").count() == 0, "a set picked from the list shows on the left, the list closes", sides())
tap(title("left")); pick("swaps")
t.ok(sides() == ["set:1", "set:2"], "picking the right one's swaps them", sides())
pg.reload(); pg.wait_for_timeout(400)
t.ok(sides() == ["set:1", "set:2"], "remembered after a reload", sides())
tap(title("left")); pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
t.ok(pg.locator(".boxpop").count() == 0 and sides() == ["set:1", "set:2"], "Esc closes the list, nothing moves", sides())
# holding the left title and moving still drags it, without opening the list
a = pg.locator(title("left")).bounding_box(); b = pg.locator('#wt .laycols > [data-side="right"] > .boxb').bounding_box()
x0, y0, x1, y1 = a["x"] + 30, a["y"] + a["height"] / 2, b["x"] + b["width"] / 2, b["y"] + 60
t.touch("touchStart", x0, y0); pg.wait_for_timeout(450)
for i in range(1, 11): t.touch("touchMove", x0 + (x1 - x0) * i / 10, y0 + (y1 - y0) * i / 10); pg.wait_for_timeout(20)
t.touch("touchEnd"); pg.wait_for_timeout(450)
t.ok(sides() == ["set:1", "set:2"] and pg.locator(".boxpop").count() == 0, "hold and drag the left title onto the right: nothing swaps (release 82), no list", sides())
t.done()

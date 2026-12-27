# Drag a set's tab along the strip to reorder the sets (release 53), behind ?wt, phone width. Staging stays first.
from harness import T, seed_db
db = seed_db()
for n, e in ((2, "e2"), (3, "e3")):
    db["Sets"].append({"Show ID": "sh-a", "Set": str(n), "Name": ["Middle", "Last"][n - 2], "Target (min)": "20", "Flex (min)": "0"})
    db["Slots"].append({"Show ID": "sh-a", "Set": str(n), "Pos": "1", "Entry ID": e})
db["Sets"][0]["Name"] = "Opener"
t = T(path="/setlist/?wt", view={"v": "show", "id": "sh-a"}, db=db); pg = t.pg
R = '#wt .laycols > [data-side="right"]'
tab = lambda k: f'#wt .laytab[data-pane="{k}"]'
names = lambda: [s["Name"] for s in sorted([s for s in t.db()["Sets"] if s["Show ID"] == "sh-a"], key=lambda s: int(s["Set"]))]
first = lambda: [s["Entry ID"] for n in (1, 2, 3) for s in t.db()["Slots"] if str(s["Set"]) == str(n) and str(s["Pos"]) == "1"]
sides = lambda: pg.evaluate("[...document.querySelectorAll('#wt .laycols > [data-side]')].map(c => c.dataset.key)")
def drag(src, x1=None, y1=None, hold=450):
    a = pg.locator(src).first.bounding_box(); x0, y0 = a["x"] + a["width"] / 2, a["y"] + a["height"] / 2
    t.touch("touchStart", x0, y0); pg.wait_for_timeout(hold)
    for i in range(1, 11): t.touch("touchMove", x0 + (x1 - x0) * i / 10, y0 + (y1 - y0) * i / 10); pg.wait_for_timeout(20)
    marks = pg.locator("#wt .laytabs > .laymark").count()
    t.touch("touchEnd"); pg.wait_for_timeout(450); return marks
def at(k, frac=0.5): b = pg.locator(tab(k)).bounding_box(); return b["x"] + b["width"] * frac, b["y"] + b["height"] / 2
def see(k): pg.locator(tab(k)).evaluate("e => e.scrollIntoView({ inline:'nearest', block:'nearest' })")

see("set:2")
n = drag(tab("set:2"), *at("set:1", 0.2))
t.ok(names() == ["Middle", "Opener", "Last"] and first() == ["e2", "e0", "e3"], "Set 2 dragged before Set 1: the sets and their songs change places", (names(), first()))
t.ok(n == 1 and pg.locator("#wt .laymark").count() == 0, "a mark shows where it will land, and goes with the drop", n)
t.ok(sides() == ["stage", "set:2"], "the column keeps showing the set it had (now second)", sides())
t.undo(); t.ok(names() == ["Opener", "Middle", "Last"] and first() == ["e0", "e2", "e3"], "Undo puts the order back", (names(), first()))
see("set:1"); drag(tab("set:1"), *at("stage", 0.3))
t.ok(names() == ["Opener", "Middle", "Last"] and pg.locator("#wt .laytab").first.get_attribute("data-pane") == "stage", "dropped over Staging: still the first set, Staging stays first", names())
see("set:2"); x, y = at("set:2"); drag(tab("set:2"), x + 8, y)
t.ok(names() == ["Opener", "Middle", "Last"] and pg.locator("#wt input.inplace").count() == 1, "a small wiggle then letting go is a hold: rename opens, the order stays", names())
pg.locator("#wt input.inplace").press("Escape"); pg.wait_for_timeout(200)
see("set:2"); b = pg.locator(R).bounding_box(); drag(tab("set:2"), b["x"] + b["width"] / 2, b["y"] + b["height"] / 2)
t.ok(sides() == ["stage", "set:2"] and names() == ["Opener", "Middle", "Last"], "dropped on a column: it shows there, the order stays", (sides(), names()))
# a strip wider than the screen scrolls while the finger waits at its end
for _ in range(6): pg.locator("#wt .laytab.add").click(); pg.wait_for_timeout(300)
see("set:1"); pg.locator("#wt .layrest").evaluate("s => s.scrollLeft = 0")
wide = pg.locator("#wt .layrest").evaluate("s => s.scrollWidth - s.clientWidth")
a = pg.locator(tab("set:1")).bounding_box(); s = pg.locator("#wt .layrest").bounding_box()
t.touch("touchStart", a["x"] + a["width"] / 2, a["y"] + a["height"] / 2); pg.wait_for_timeout(450)
for i in range(1, 9): t.touch("touchMove", a["x"] + a["width"] / 2 + (s["x"] + s["width"] - 8 - a["x"] - a["width"] / 2) * i / 8, a["y"] + a["height"] / 2); pg.wait_for_timeout(20)
pg.wait_for_timeout(1200); sl = pg.locator("#wt .layrest").evaluate("s => s.scrollLeft"); t.touch("touchEnd"); pg.wait_for_timeout(450)
t.ok(wide > 0 and sl > 0, "holding a tab at the right end scrolls the strip", (wide, sl))
t.ok(names()[-1] == "Opener", "…and dropping there puts the set last", names())
# later as well as earlier
pg.locator("#wt .layrest").evaluate("s => s.scrollLeft = 0")
see("set:1"); was = names(); order = sorted(was, key=was.index); drag(tab(pg.evaluate("document.querySelector('#wt .laytab[data-pane^=set]').dataset.pane")), *at("set:2", 0.8))
t.ok(names() == [was[1], was[0]] + was[2:], "a set dragged later moves too", (was, names()))
t.done()

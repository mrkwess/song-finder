# Folder tabs, commit 1 (?wt&folders, Dec 25): left tab over the left column, the others as folders over the right one.
from harness import T, seed_db
db = seed_db()
for no, nm in (("2", "Late"), ("3", "Encore")):
    db["Sets"].append({"Show ID": "sh-a", "Set": no, "Name": nm, "Target (min)": "20", "Flex (min)": "0"})
    db["Slots"].append({"Show ID": "sh-a", "Set": no, "Pos": "1", "Entry ID": ""})
t = T(path="/setlist/?wt&folders", view={"v": "show", "id": "sh-a"}, db=db); pg = t.pg
sides = lambda: pg.evaluate("[...document.querySelectorAll('#wt .laycols > [data-side]')].map(c => c.dataset.key)")
tab = lambda k: f'#wt .laytab[data-pane="{k}"]'
box = lambda s: pg.locator(s).first.bounding_box()
def swipe(sel, dx):
    b = box(sel); x, y = b["x"] + b["width"] / 2 - dx / 2, b["y"] + b["height"] / 2
    t.touch("touchStart", x, y)
    for i in range(1, 9): t.touch("touchMove", x + dx * i / 8, y); pg.wait_for_timeout(30)
    t.touch("touchEnd"); pg.wait_for_timeout(350)
def joined(side, k):
    a, c = box(tab(k)), box(f'#wt .laycols > [data-side="{side}"]')
    return abs(a["y"] + a["height"] - c["y"]) <= 1.5 and a["x"] >= c["x"] - 1 and a["x"] + a["width"] <= c["x"] + c["width"] + 1
text = lambda k: pg.locator(tab(k)).inner_text().replace("\n", " ")
t.ok(sides() == ["stage", "set:1"], "starts shortlist left, set 1 in front", sides())
t.ok(joined("left", "stage") and joined("right", "set:1"), "each tab sits on its own column")
t.ok("Shortlist" in text("stage") and "▾" not in text("set:1"), "the left tab is named", text("stage"))
t.ok(text("set:2").startswith("La") and "Late" not in text("set:2"), "a back tab shows its short name and count", text("set:2"))
t.ok(all(box(tab(f"set:{n}"))["x"] + box(tab(f"set:{n}"))["width"] <= 390 for n in (1, 2, 3)) and box("#wt .laytab.add")["x"] + box("#wt .laytab.add")["width"] <= 390, "three sets and + fit a phone")
t.ok(not pg.locator('#wt .laycols [data-side="right"] .boxt b').is_visible(), "the header doesn't repeat the name")
pg.screenshot(path="/tmp/folders.png")
pg.locator(tab("set:2")).tap(); pg.wait_for_timeout(300)
t.ok(sides() == ["stage", "set:2"] and "Late" in text("set:2") and joined("right", "set:2"), "tap a back tab: it comes to the front", (sides(), text("set:2")))
swipe('#wt .laycols > [data-side="right"] > .boxh', -110); t.ok(sides() == ["stage", "set:3"], "swipe the header: next set", sides())
swipe('#wt .laycols > [data-side="right"] > .boxh', 110); t.ok(sides() == ["stage", "set:2"], "swipe back", sides())
pg.locator(tab("stage")).tap(); pg.wait_for_timeout(250)
t.ok(pg.locator(".boxpop button").count() == 4, "the left tab opens the list of lists", pg.locator(".boxpop button").count())
pg.locator(".boxpop button", has_text="Late").tap(); pg.wait_for_timeout(300)
t.ok(sides()[0] == "set:2" and joined("left", "set:2") and joined("right", sides()[1]), "picking one puts it on the left", sides())
# song onto a back tab: first empty slot
pg.locator(tab("set:2")).tap(); pg.locator(".boxpop button", has_text="Shortlist").tap(); pg.wait_for_timeout(300)
pg.locator(tab("set:1")).tap(); pg.wait_for_timeout(300)
a, b = box('#wt .wrow[data-drag="stage"][data-key="e2"]'), box(tab("set:3"))
x, y = a["x"] + 30, a["y"] + a["height"] / 2; t.touch("touchStart", x, y); pg.wait_for_timeout(450)
for i in range(1, 11): t.touch("touchMove", x + (b["x"] + b["width"] / 2 - x) * i / 10, y + (b["y"] + b["height"] / 2 - y) * i / 10); pg.wait_for_timeout(20)
t.touch("touchEnd"); pg.wait_for_timeout(400)
got = [s["Entry ID"] for s in t.db()["Slots"] if s["Set"] == "3" or s["Set"] == 3]
t.ok(got == ["e2"], "a song dropped on a back tab takes its first empty slot", got)
t.done()

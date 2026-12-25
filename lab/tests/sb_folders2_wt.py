# Folder tabs, commit 2 (?wt&folders, Dec 25): rename by hold brings the folder forward; reorder along the right-hand row.
from harness import T, seed_db
db = seed_db()
db["Sets"][0]["Name"] = "Opener"
for no, nm in (("2", "Middle"), ("3", "Last")):
    db["Sets"].append({"Show ID": "sh-a", "Set": no, "Name": nm, "Target (min)": "20", "Flex (min)": "0"})
    db["Slots"].append({"Show ID": "sh-a", "Set": no, "Pos": "1", "Entry ID": "e2" if no == "2" else "e3"})
t = T(path="/setlist/?wt&folders", view={"v": "show", "id": "sh-a"}, db=db); pg = t.pg
sides = lambda: pg.evaluate("[...document.querySelectorAll('#wt .laycols > [data-side]')].map(c => c.dataset.key)")
names = lambda: [s["Name"] for s in sorted(t.db()["Sets"], key=lambda s: int(s["Set"]))]
firsts = lambda: {int(s["Set"]): s["Entry ID"] for s in t.db()["Slots"] if int(s["Set"]) and str(s["Pos"]) == "1"}
tab = lambda k: f'#wt .laytab[data-pane="{k}"]'
box = lambda s: pg.locator(s).first.bounding_box()
def drag(frm, to=None, edge=0.2):
    a = box(tab(frm)); x, y = a["x"] + a["width"] / 2, a["y"] + a["height"] / 2
    t.touch("touchStart", x, y); pg.wait_for_timeout(450)
    if to:
        b = box(tab(to)); tx, ty = b["x"] + b["width"] * edge, b["y"] + b["height"] / 2
        for i in range(1, 11): t.touch("touchMove", x + (tx - x) * i / 10, y + (ty - y) * i / 10); pg.wait_for_timeout(20)
    t.touch("touchEnd"); pg.wait_for_timeout(450)
# reorder
drag("set:3", "set:2")
t.ok(names() == ["Opener", "Last", "Middle"] and firsts()[2] == "e3", "slide a tab before another: it lands there, songs with it", (names(), firsts()))
t.ok(sides() == ["stage", "set:1"], "the front folder is unchanged", sides())
t.undo(); t.ok(names() == ["Opener", "Middle", "Last"], "Undo puts it back", names())
drag("set:2", "set:2", 0.9); t.ok(names() == ["Opener", "Middle", "Last"] and pg.locator("input.inplace").count() <= 1, "a wiggle changes no order", names())
pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
drag("set:1", "set:2", 0.9); t.ok(names() == ["Middle", "Opener", "Last"], "a tab also slides later", names())
t.undo(); t.ok(names() == ["Opener", "Middle", "Last"], "and Undo", names())
# pin set 2: the row is 1, 3
pg.locator(tab("stage")).tap(); pg.locator(".boxpop button", has_text="Middle").tap(); pg.wait_for_timeout(300)
t.ok(sides()[0] == "set:2", "set 2 pinned left", sides())
drag("set:3", "set:1")
t.ok(names() == ["Last", "Opener", "Middle"] and sides()[0] == "set:3", "lands before the tab it's dropped on; the pinned set follows its new number", (names(), sides()))
t.undo(); t.ok(sides() == ["set:2", "set:1"], "Undo takes the columns back too", sides())
# the pinned tab dragged into the row
k = sides()[0]; drag(k, "set:1")
t.ok(names() == ["Middle", "Opener", "Last"] and sides()[0] == "set:1", "the pinned set's own tab drags into the row", (names(), sides()))
t.undo()
pg.locator(tab(sides()[0])).tap(); pg.locator(".boxpop button", has_text="Shortlist").tap(); pg.wait_for_timeout(300)
# rename by hold
drag("set:3")
inp = pg.locator("#wt input.inplace")
t.ok(inp.count() == 1 and inp.input_value() == "Last" and sides() == ["stage", "set:3"], "hold a back tab: it comes forward with a name box", sides())
t.ok(inp.count() == 1 and box("#wt input.inplace")["width"] >= 90, "the box is wide enough to type in")
pg.screenshot(path="/tmp/rename.png")
if inp.count(): inp.fill("Encore"); inp.press("Enter"); pg.wait_for_timeout(300)
t.ok(names() == ["Opener", "Middle", "Encore"], "the new name is saved", names())
# a deleted set: Undo puts it back in the column that was showing it
was = sides(); pg.evaluate("n => deleteSets('sh-a', [n])", int(was[1].split(":")[1])); pg.wait_for_timeout(300)
gone = sides(); t.undo(); t.ok(gone != was and sides() == was, "delete a shown set, Undo: it is shown again", (was, gone, sides()))
drag("stage"); t.ok(pg.locator("#wt input.inplace").count() == 0, "the Shortlist keeps its name")
t.done()

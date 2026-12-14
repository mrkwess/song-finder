# Set builder on a phone (390 px): Staging is a bottom sheet (box.js profile sheet, agreed Dec 14). Sits on the status bar,
# the page leaves room for it, swipes on its header step its height, songs drag up out of it onto set tiles, a set's song
# dropped on it goes back to staging, the page doesn't scroll while the finger is over it, Select works inside it.
from harness import T
t = T(view={"v": "show", "id": "sh-a"}, boxes={"sets": True}); pg = t.pg
B = lambda i: f'[data-box-scope="show:sh-a"][data-box="{i}"]'
SH = B("stage")
box = lambda sel: pg.locator(sel).first.bounding_box()
opened = lambda i: pg.locator(B(i)).evaluate("s => s.classList.contains('open')")
set1 = lambda: ",".join((s["Entry ID"] or "_") for s in sorted([s for s in t.db()["Slots"] if s["Show ID"] == "sh-a" and str(s["Set"]) == "1"], key=lambda s: float(s["Pos"])))
def vswipe(dy):
    b = box(SH + " > .boxh"); x, y = b["x"] + 60, b["y"] + b["height"] / 2
    t.touch("touchStart", x, y)
    for i in range(1, 9): t.touch("touchMove", x + 1, y + dy * i / 8); pg.wait_for_timeout(16)
    t.touch("touchEnd"); pg.wait_for_timeout(350)
def drag(x0, y0, x1, y1, hold=450, steps=12, mid=None):
    t.touch("touchStart", x0, y0); pg.wait_for_timeout(hold)
    if mid: mid()
    for i in range(1, steps + 1): t.touch("touchMove", x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps); pg.wait_for_timeout(20)
    t.touch("touchEnd"); pg.wait_for_timeout(400)

t.ok(pg.locator(SH).get_attribute("data-box-profile") == "sheet" and pg.locator("#showtop " + SH).count() == 0, "on a phone, Staging is a bottom sheet, not a tile in the page")
sh, st = box(SH), box("#status")
t.ok(abs(sh["y"] + sh["height"] - st["y"]) < 2 and not opened("stage"), "closed, it's a header sitting on the status bar", (sh, st))
pg.evaluate("scrollTo(0, document.body.scrollHeight)"); pg.wait_for_timeout(100)
t.ok(box(B("sets"))["y"] + box(B("sets"))["height"] <= box(SH)["y"] + 1, "the page leaves room: its last box scrolls clear of the sheet")
pg.evaluate("scrollTo(0, 0)")

vswipe(-60)
t.ok(opened("stage") and abs(box(SH)["y"] - 380) < 20, "swipe up on its header: it opens to half the screen (its top at the middle, the status bar included)", box(SH))
t.ok(box(B("set:1"))["y"] + box(B("set:1"))["height"] < box(SH)["y"], "Set 1's tile stays in view above it")

# drag a staged song up out of the sheet onto Set 1's closed tile; while the finger is still over the sheet the page doesn't scroll
row = '[data-drag="stage"][data-key="e2"]'
pg.locator(row).evaluate("r => r.scrollIntoView({ block:'nearest' })"); pg.wait_for_timeout(100)
r, tile = box(row), box(B("set:1") + " .slotdots")
y_before = pg.evaluate("scrollY"); seen = {}
def peek(): pg.wait_for_timeout(500); seen["y"] = pg.evaluate("scrollY"); seen["ghost"] = pg.locator(".ghost").count()
drag(r["x"] + 40, r["y"] + r["height"] / 2, tile["x"] + 20, tile["y"] + tile["height"] / 2, mid=peek)
t.ok(seen.get("ghost") == 1 and seen.get("y") == y_before, "lifted in the sheet, held there: the page doesn't scroll under it", (seen, y_before))
t.ok(set1() == "e0,e1,e2", "dropped on Set 1's tile: it fills the first empty slot", set1())
t.ok(pg.locator(".ghost").count() == 0 and pg.locator(".dropon").count() == 0, "nothing left floating or marked")
u = pg.locator("#undo")
t.ok(u.is_visible() and box("#undo")["y"] + box("#undo")["height"] <= box(SH)["y"] + 1, "the Undo pill sits above the sheet", (box("#undo"), box(SH)["y"]))

# a set's song dragged down onto the sheet goes back to staging (its slot left empty)
vswipe(60)
t.ok(not opened("stage"), "swipe down: the sheet closes to its header")
pg.locator(B("set:1") + " .slotdots").click(); pg.wait_for_timeout(250)
s1 = '[data-drag="slot"][data-set="1"][data-key="e1"]'
pg.locator(s1).evaluate("r => r.scrollIntoView({ block:'center' })"); pg.wait_for_timeout(100)
a, h = box(s1), box(SH + " > .boxh")
drag(a["x"] + 40, a["y"] + a["height"] / 2, h["x"] + 100, h["y"] + h["height"] / 2)
t.ok(set1() == "e0,_,e2", "a set's song dropped on the closed sheet goes back to staging, its slot left empty", set1())
t.undo()

# swipe up twice: full; Select songs from the sheet's ⋯ puts its bar inside the sheet
vswipe(-60); vswipe(-60)
t.ok(box(SH)["height"] > 0.7 * 760, "swipe up twice: nearly full", box(SH))
pg.click(SH + " > .boxh .boxm"); pg.click('.boxpop >> text="Select songs"'); pg.wait_for_timeout(250)
t.ok(pg.locator(SH + " .selbar.inbox").count() == 1, "Select songs: its bar is inside the sheet")
pg.click(SH + ' .selbar >> text="Done"'); pg.wait_for_timeout(150)
t.ok(t.screen_ok(), "no undefined / NaN on screen")
t.done()

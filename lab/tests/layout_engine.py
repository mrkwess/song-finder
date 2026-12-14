# layout.js on lab/layout.html, with box.js tiles and gestures.js: columns per screen, open cards span a row, no gap
# filling, hold-move reorders through the page (onMove), the engine stores no order, a drop outside does nothing.
from harness import T
t = T(path="/lab/layout.html"); pg = t.pg
pg.evaluate("localStorage.clear()"); pg.reload(); pg.wait_for_timeout(400)
S = lambda n: f'[data-set="{n}"]'
order = lambda: pg.evaluate("SETS.map(s => s.n).join('')")
cols = lambda: pg.evaluate("getComputedStyle(document.getElementById('sets')).gridTemplateColumns.split(' ').length")
box = lambda sel: pg.locator(sel).bounding_box()

t.ok(cols() == 2, "phone: 2 columns", cols())
t.ok(pg.locator("#top > .box").count() == 3 and box('[data-box="details"]')["y"] == box('[data-box="stage"]')["y"], "Show details and Staging sit side by side; Sets is its own group")

# open a card: it spans the row, the DOM order doesn't change, and the next card waits for the next row (no dense packing)
# open the SECOND card: that leaves a gap after the first, which dense packing would fill with the third
pg.locator(S("B") + " .boxx").click(); pg.wait_for_timeout(150)
b2, c, a = box(S("B")), box(S("C")), box(S("A"))
t.ok(b2["width"] > 1.8 * a["width"], "an open card takes the whole row", (b2["width"], a["width"]))
t.ok(c["y"] > b2["y"] + b2["height"] - 2 and order() == "ABCDE", "the gap after the first card stays: the next card starts below the open one")
t.ok(pg.evaluate("[...document.querySelectorAll('#sets > .box')].map(b => b.dataset.set).join('')") == "ABCDE", "DOM order is the page's order")
pg.click(S("B") + " .boxt"); pg.wait_for_timeout(150)

# real touch through CDP: hold a closed tile, move it, let go
cdp = t.cdp
def touch(kind, x=None, y=None): cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [] if kind == "touchEnd" else [{"x": x, "y": y}]})
def hold_to(src, to, hold=450, steps=12, mid=None):
    """to() gives the target point, measured after the source is scrolled into view (the page moves under a stale point)."""
    pg.locator(src).first.evaluate("e => e.scrollIntoView({ block:'center' })"); pg.wait_for_timeout(120)
    x2, y2 = to(); b = box(src); x, y = b["x"] + b["width"] * 0.3, b["y"] + b["height"] - 12
    touch("touchStart", x, y); pg.wait_for_timeout(hold)
    for i in range(1, steps + 1):
        touch("touchMove", x + (x2 - x) * i / steps, y + (y2 - y) * i / steps); pg.wait_for_timeout(16)
        if i == steps - 1 and mid: mid()
    touch("touchEnd"); pg.wait_for_timeout(350)
pg.evaluate("() => { window.__c = []; addEventListener('touchmove', e => __c.push(e.cancelable), { capture:true, passive:true }); }")
seen = {}
def peek(): seen["ghost"] = pg.locator(".ghost").count(); seen["mark"] = pg.locator("#sets > .laymark").count()
# Set A (first) to past the middle of Set C (third): lands after C
hold_to(S("A"), lambda: (lambda c: (c["x"] + c["width"] * 0.75, c["y"] + c["height"] / 2))(box(S("C"))), mid=peek)
t.ok(seen.get("ghost") == 1 and seen.get("mark") == 1, "while lifted: one floating copy and one landing mark", seen)
t.ok(order() == "BCADE" and pg.evaluate("MOVES") == [[0, 2]], "drop: onMove(0, 2); the page reorders and redraws", (order(), pg.evaluate("MOVES")))
t.ok(pg.locator(".ghost").count() == 0 and pg.locator(".laymark").count() == 0, "after the drop: no floating copy, no mark left")
t.ok(all(pg.evaluate("__c")), "every move of the hold-drag stayed ours (cancelable)")
t.ok(not pg.locator(S("A")).evaluate("b => b.classList.contains('open')"), "holding a tile doesn't also open it (the click after a gesture is eaten)")
keys = pg.evaluate("Object.keys(localStorage)")
t.ok(all(k.startswith("box.") for k in keys), "the engine stores no order (only box open/closed)", keys)
t.ok(pg.evaluate("(async () => 1)()") == 1, "(page alive)")

# the phone's scroll decision needs a blocking touchmove listener on document from the start (notion 63); headless can't feel it
L = cdp.send("DOMDebugger.getEventListeners", {"objectId": cdp.send("Runtime.evaluate", {"expression": "document"})["result"]["objectId"]})["listeners"]
t.ok(any(l["type"] == "touchmove" and not l["passive"] for l in L), "document holds a blocking touchmove listener")

# an open card lifts by its header: open D (fourth), hold its header, drop before the first card
pg.locator(S("D") + " .boxx").click(); pg.wait_for_timeout(150)
hold_to(S("D") + " > .boxh", lambda: (lambda b: (b["x"] + 8, b["y"] + 10))(box(S("B"))))
t.ok(pg.evaluate("MOVES")[-1] == [3, 0] and order() == "DBCAE", "an open card lifts by its header; dropped before the first card it goes first", (order(), pg.evaluate("MOVES")))

# an open card: holding in its body doesn't lift it (only the header does)
n = len(pg.evaluate("MOVES")); pg.locator(S("D") + " .boxb").evaluate("e => e.scrollIntoView({ block:'center' })"); bb = box(S("D") + " .boxb")
touch("touchStart", bb["x"] + 30, bb["y"] + 20); pg.wait_for_timeout(450); lifted = pg.locator(".ghost").count(); touch("touchEnd"); pg.wait_for_timeout(300)
t.ok(lifted == 0 and len(pg.evaluate("MOVES")) == n, "holding inside an open card's body lifts nothing")
pg.click(S("D") + " .boxt"); pg.wait_for_timeout(150)

# a drop outside the container does nothing
# (aim where a finger can land: below the sets group, on screen)
n = len(pg.evaluate("MOVES")); sb = lambda: box('[data-box="sets"]')
hold_to(S("D"), lambda: (200, sb()["y"] + sb()["height"] + 70))
t.ok(0 < sb()["y"] + sb()["height"] + 70 < 760, "(the outside point is on screen)", sb()["y"] + sb()["height"] + 70)
t.ok(len(pg.evaluate("MOVES")) == n and order() == "DBCAE" and pg.locator(".laymark").count() == 0, "a drop outside the sets does nothing", order())

# Show details lifts nothing (it isn't in the sets layout)
touch("touchStart", *(lambda b: (b["x"] + 30, b["y"] + 20))(box('[data-box="details"]'))); pg.wait_for_timeout(450); g = pg.locator(".ghost").count(); touch("touchEnd"); pg.wait_for_timeout(300)
t.ok(g == 0, "cards outside the layout the gestures are scoped to don't lift")

# desktop: 4 columns, same order
pg.set_viewport_size({"width": 1000, "height": 760}); pg.wait_for_timeout(200)
t.ok(cols() == 4 and order() == "DBCAE", "desktop: 4 columns, same order", cols())
t.done()

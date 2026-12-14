# Set builder show page: hold-drag, swipes per row kind, Undo, swipe feel (diagonal, browser never claims it), flick vs slow short swipe.
from harness import T
t = T(view={"v": "show", "id": "sh-a"})
set1 = lambda: ",".join((s["Entry ID"] or "_") for s in sorted([s for s in t.db()["Slots"] if s["Show ID"] == "sh-a" and s["Set"] in ("1", 1)], key=lambda s: float(s["Pos"])))
staged = lambda: sorted(s["Entry ID"] for s in t.db()["Slots"] if s["Show ID"] == "sh-a" and str(s["Set"]) == "0")
SONG = lambda k: f'[data-drag="slot"][data-key="{k}"]'
t.ok(set1() == "e0,e1,_", "seeded", set1())
t.hold_move(SONG("e0"), 70)
t.ok(set1() == "e1,e0,_", "hold then move reorders", set1())
t.undo()
t.ok(set1() == "e0,e1,_", "Undo restores the order", set1())
# headless Chrome doesn't claim a sideways move for scrolling the way a phone does, so check the rule itself
t.ok(t.pg.locator(SONG("e1")).evaluate("e => getComputedStyle(e).touchAction") == "pan-y", "rows are touch-action: pan-y (the phone never takes a sideways move)")
t.watch_cancelable()
t.path(SONG("e1"), [(-(i + 1) * 20, (i + 1) * 16) for i in range(12)])   # 1.25x more sideways than down
t.ok(set1() == "e0,_,_", "a slightly diagonal swipe sends the song back to staging", set1())
t.ok(all(t.cancelables()) and len(t.cancelables()) > 0, "every move stayed ours (cancelable), the browser never took it", t.cancelables()[:4])
t.ok("e1" in staged(), "the song is still in staging", staged())
t.undo()
t.path(SONG("e1"), [(-4 * i, 0) for i in range(1, 11)], ms=40)   # 40 px, slow
t.ok(set1() == "e0,e1,_", "slow short swipe springs back", set1())
t.path(SONG("e1"), [(-11 * i, 0) for i in range(1, 7)], ms=8)    # 66 px in ~50 ms: a flick
t.ok(set1() == "e0,_,_", "fast short flick completes", set1())
t.undo()
t.path(SONG("e1"), [(i * 3, -i * 22) for i in range(1, 12)])     # mostly vertical: a scroll
t.ok(set1() == "e0,e1,_", "a vertical move doesn't swipe", set1())
# Dec 14 bug: a redraw mid-drag (a sync landing) left the floating copy stuck on screen. Also: mouse events a phone adds.
ghosts = lambda: t.pg.evaluate("document.querySelectorAll('.ghost').length")
t.hold_move(SONG("e0"), 70, mid=lambda: t.pg.evaluate("render()"))
t.ok(ghosts() == 0, "a redraw in the middle of a drag leaves no floating copy", ghosts())
t.ok(set1() == "e1,e0,_", "and the drop still lands", set1())
t.undo()
t.hold_move(SONG("e0"), 70, mid=lambda: (t.pg.mouse.move(60, 300), t.pg.mouse.down(), t.pg.wait_for_timeout(400), t.pg.mouse.up()))
t.ok(ghosts() == 0, "mouse events during a touch hold don't make a second copy", ghosts())
t.undo()
t.swipe('[data-drag="slot"][data-set="1"][data-pos="3"]')
t.ok(set1() == "e0,e1", "swipe an empty slot removes it", set1())
t.answer = True; n = len(t.dialogs)
t.swipe('[data-drag="stage"][data-key="e5"]')
t.ok("e5" not in staged(), "swipe a staged song takes it out of the show", staged())
t.done()

# The worktable (port step 3, Dec 15), behind ?wt, phone width: tabs + two columns on the real show page and its sheet data.
from harness import T
t = T(path="/setlist/?wt", view={"v": "show", "id": "sh-a"}); pg = t.pg
sides = lambda: pg.evaluate("[...document.querySelectorAll('#wt .laycols > [data-side]')].map(c => c.dataset.key)")
slots = lambda n: ",".join((s["Entry ID"] or "_") for s in sorted([s for s in t.db()["Slots"] if s["Show ID"] == "sh-a" and str(s["Set"]) == str(n)], key=lambda s: float(s["Pos"])))
pool = lambda: sorted({s["Entry ID"] for s in t.db()["Slots"] if s["Show ID"] == "sh-a" and s["Entry ID"]})
L, R = '#wt .laycols > [data-side="left"]', '#wt .laycols > [data-side="right"]'
def see(sel):
    pg.locator(sel).first.evaluate("e => { if (e.closest('.laytabs')) e.scrollIntoView({ inline:'nearest', block:'nearest' }); const b = e.closest('.boxb'); if (b){ const r = e.getBoundingClientRect(), c = b.getBoundingClientRect(); b.scrollTop += r.top + r.height / 2 - (c.top + c.height / 2); } }")
    pg.wait_for_timeout(60); return pg.locator(sel).first.bounding_box()
def drag(src, dst, dy=0.5, steps=12):
    see(dst); a = see(src); b = pg.locator(dst).first.bounding_box()
    x0, y0, x1, y1 = a["x"] + min(40, a["width"] / 2), a["y"] + a["height"] / 2, b["x"] + b["width"] / 2, b["y"] + b["height"] * dy
    t.touch("touchStart", x0, y0); pg.wait_for_timeout(450)
    for i in range(1, steps + 1): t.touch("touchMove", x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps); pg.wait_for_timeout(18)
    t.touch("touchEnd"); pg.wait_for_timeout(450)
def tap(sel):
    b = see(sel); x, y = b["x"] + min(30, b["width"] / 2), b["y"] + b["height"] / 2
    t.touch("touchStart", x, y); pg.wait_for_timeout(50); t.touch("touchEnd"); pg.wait_for_timeout(350)
SONG = lambda side, k: f'{side} [data-drag][data-key="{k}"]'

t.ok(sides() == ["stage", "set:1"], "?wt: Staging on the left, Set 1 on the right", sides())
t.ok(pg.evaluate("document.scrollingElement.scrollHeight <= innerHeight + 1") and pg.locator("#showtop, .box.sheet").count() == 0, "the page doesn't scroll; no old grid, no sheet")
t.ok(pg.locator("#wt .laytab").count() == 3 and "Set 1" in pg.locator('#wt .laytab[data-pane="set:1"]').inner_text(), "tabs: Staging, ① Set 1, +", pg.evaluate("[...document.querySelectorAll('#wt .laytab')].map(b => b.textContent)"))
t.ok(pg.locator("#wt button[aria-label='Take out of the show'], #wt [aria-label='Up']").count() == 0, "compact rows: no ✕ in staging, no ↑↓ in sets")
# songs
drag(SONG(L, "e2"), f'{R} [data-drag="slot"][data-pos="3"]')
t.ok(slots(1) == "e0,e1,e2", "a staged song dropped on an empty slot in the other column fills it", slots(1))
drag(SONG(R, "e1"), f'{L} .boxb')
t.ok(slots(1) == "e0,_,e2", "a set's song dropped on the Staging column goes back, its slot left empty", slots(1))
drag(SONG(R, "e2"), SONG(R, "e0"), dy=0.2)
t.ok(slots(1) == "e2,e0,_", "reorder inside a column: dropped above the first song", slots(1))
t.swipe(SONG(R, "e0")); pg.wait_for_timeout(200)
t.ok(slots(1) == "e2,_,_", "swipe left on a set's song: back to staging", slots(1))
t.undo()
t.swipe(SONG(L, "e5")); pg.wait_for_timeout(200)
t.ok("e5" not in pool(), "swipe left on a staged song: out of the show", pool())
t.undo()
# tabs and headers
tap('#wt .laytab.add'); pg.wait_for_timeout(250)
t.ok(len([x for x in t.db()["Sets"] if x["Show ID"] == "sh-a"]) == 2 and sides() == ["stage", "set:2"], "'+' adds Set 2 and shows it on the right", sides())
drag(SONG(L, "e3"), '#wt .laytab[data-pane="set:1"]')
t.ok("e3" in slots(1).split(","), "a song dropped on a tab goes to that set's first empty slot", slots(1))
tap('#wt .laytab[data-pane="set:1"]')
t.ok(sides() == ["stage", "set:1"], "tap a tab: it shows on the right", sides())
drag('#wt .laytab[data-pane="set:2"]', f"{L} .boxb")
t.ok(sides() == ["stage", "set:1"], "a tab dropped on a column does nothing: the left list does that (release 82)", sides())
tap(f"{L} > .boxh .boxt"); pg.locator(".boxpop button").filter(has_text="Set 2").click(); pg.wait_for_timeout(250)
t.ok(sides() == ["set:2", "set:1"], "the left list puts Set 2 on the left", sides())
tap(f"{R} > .boxh .boxt")
t.ok(sides() == ["set:2", "set:1"], "tapping the right column's title no longer closes it (release 54)", sides())
tap('#wt .laytab[data-pane="stage"]')
t.ok(sides() == ["set:2", "stage"], "a tap on Staging's folder: it shows on the right", sides())
pg.reload(); pg.wait_for_timeout(400)
t.ok(sides() == ["set:2", "stage"], "remembered per show after a reload", sides())
# reorder (the drag itself is sb_tabs_wt.py): the columns follow their sets to their new numbers
pg.evaluate("moveSets('sh-a', [2], -1)"); pg.wait_for_timeout(300)
t.ok(sides() == ["set:1", "stage"] and "Set 2" in pg.locator(f"{L} > .boxh b").inner_text() and pg.locator(f"{L} > .boxh .boxmark").inner_text() == "1",
     "the set moved first (circled 1), keeps its name, and stays in its column", (sides(), pg.locator(f"{L} > .boxh b").inner_text()))
# select mode shades a tapped row: the picked look, not only the class (Dec 16: rows were marked but looked the same)
pg.locator(".wselb").tap(); pg.wait_for_timeout(300)
k0 = pg.locator(f"{R} [data-drag]").first.get_attribute("data-key"); tap(SONG(R, k0))
look = pg.evaluate(f"""(() => {{ const rs = [...document.querySelectorAll('{R} [data-drag]')], p = rs.find(r => r.classList.contains('picked')), q = rs.find(r => !r.classList.contains('picked'));
  return p && q ? [getComputedStyle(p).backgroundColor, getComputedStyle(q).backgroundColor, getComputedStyle(p).boxShadow] : null; }})()""")
t.ok(look and look[0] != look[1] and "inset" in look[2], "a selected row is shaded with a bar; the others aren't", look)
pg.locator(".wselb").tap(); pg.wait_for_timeout(300)
t.ok(pg.evaluate("Gestures && document.querySelector('#wt .laytab') && getComputedStyle(document.querySelector('#wt .laytab')).touchAction") == "pan-x", "tabs keep their sideways scroll (pan-x)")
t.ok(pg.locator("#wt .boxm, #wt .wfit").count() == 0, "no ⋯ and no fit line on the columns (release 62)")
t.ok(t.screen_ok(), "nothing reads undefined or NaN")
# without ?wt the page is the old one
pg.goto("http://localhost:8765/setlist/?classic"); pg.wait_for_timeout(400)
t.ok(pg.locator("#wt").count() == 0 and pg.locator("#showtop").count() == 1 and not pg.evaluate("document.body.classList.contains('wt')"), "without ?wt the show page is unchanged")
t.done()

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
t.ok(sides() == ["set:2", "set:1"], "hold a tab and drop it on the left column: it's there now", sides())
tap(f"{R} > .boxh .boxt")
t.ok(sides() == ["set:2", "set:1"], "tapping the right column's title no longer closes it (release 54)", sides())
drag('#wt .laytab[data-pane="stage"]', f"{R} .boxb")
t.ok(sides() == ["set:2", "stage"], "Staging's tab dropped on the right column: it's there", sides())
pg.reload(); pg.wait_for_timeout(400)
t.ok(sides() == ["set:2", "stage"], "remembered per show after a reload", sides())
# the set's ⋯: Move right; the columns follow their sets to their new numbers
pg.locator(f"{L} > .boxh .boxm").click(); pg.click('.boxpop >> text="Move left"'); pg.wait_for_timeout(300)
t.ok(sides() == ["set:1", "stage"] and "Set 2" in pg.locator(f"{L} > .boxh b").inner_text() and pg.locator(f"{L} > .boxh .boxmark").inner_text() == "1",
     "⋯ → Move left: the set is first now (circled 1), keeps its name, and stays in its column", (sides(), pg.locator(f"{L} > .boxh b").inner_text()))
# Select inside a column
pg.locator(f"{R} > .boxh .boxm").click(); pg.click('.boxpop >> text="Select songs"'); pg.wait_for_timeout(250)
t.ok(pg.locator(f"{R} .selbar.inbox").count() == 1, "Staging ⋯ → Select songs: its bar is inside the column")
# a tapped row shows it's selected: the picked look, not only the class (Dec 16: rows were marked but looked the same)
k0 = pg.locator(f"{R} [data-drag]").first.get_attribute("data-key"); tap(SONG(R, k0))
look = pg.evaluate(f"""(() => {{ const rs = [...document.querySelectorAll('{R} [data-drag]')], p = rs.find(r => r.classList.contains('picked')), q = rs.find(r => !r.classList.contains('picked'));
  return p && q ? [getComputedStyle(p).backgroundColor, getComputedStyle(q).backgroundColor, getComputedStyle(p).boxShadow] : null; }})()""")
t.ok(look and look[0] != look[1] and "inset" in look[2], "a selected row is shaded with a bar; the others aren't", look)
pg.click(f'{R} .selbar >> text="Done"'); pg.wait_for_timeout(200)
t.ok(pg.evaluate("Gestures && document.querySelector('#wt .laytab') && getComputedStyle(document.querySelector('#wt .laytab')).touchAction") == "pan-x", "tabs keep their sideways scroll (pan-x)")
# menus float in front (box.js, Dec 15 evening): each column's ⋯ menu is whole on screen and its left edge is the menu, not what's under it
for side in (L, R):
    pg.locator(f"{side} > .boxh .boxm").click(); pg.wait_for_timeout(150)
    seen = pg.evaluate("""() => { const m = document.querySelector('.boxpop'), r = m.getBoundingClientRect(), b = m.querySelector('button').getBoundingClientRect();
      const hit = document.elementFromPoint(r.left + 6, b.top + b.height / 2); return { inside: r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight, hit: !!(hit && m.contains(hit)) }; }""")
    t.ok(seen["inside"] and seen["hit"], f"{'left' if side == L else 'right'} column's menu: whole on screen and not clipped by its column", seen)
    pg.keyboard.press("Escape"); pg.wait_for_timeout(100)
t.ok(t.screen_ok(), "nothing reads undefined or NaN")
# without ?wt the page is the old one
pg.goto("http://localhost:8765/setlist/"); pg.wait_for_timeout(400)
t.ok(pg.locator("#wt").count() == 0 and pg.locator("#showtop").count() == 1 and not pg.evaluate("document.body.classList.contains('wt')"), "without ?wt the show page is unchanged")
t.done()

# layout.js profile split on lab/split.html, with box.js columns and gestures.js (pan-x tabs, scrollIn songs). Phone width.
from harness import T
t = T(path="/lab/split.html"); pg = t.pg
pg.evaluate("localStorage.removeItem('split.labsplit')"); pg.reload(); pg.wait_for_timeout(300)
sides = lambda: pg.evaluate("[...document.querySelectorAll('.laycols > [data-side]')].map(c => c.dataset.key)")
log = lambda: pg.evaluate("document.getElementById('log').innerText")
def press(sel, ms=60):
    pg.locator(sel).first.evaluate("e => e.scrollIntoView({ block:'nearest', inline:'nearest' })")
    b = pg.locator(sel).first.bounding_box(); x, y = b["x"] + b["width"] / 2, b["y"] + b["height"] / 2
    t.touch("touchStart", x, y); pg.wait_for_timeout(ms); t.touch("touchEnd"); pg.wait_for_timeout(450)
def hold_to(src, dst, dy=0.5, steps=12):
    for q in (dst, src): pg.locator(q).first.evaluate("e => { if (e.closest('.laytabs')) e.scrollIntoView({ block:'nearest', inline:'nearest' }) }")
    a, b = pg.locator(src).first.bounding_box(), pg.locator(dst).first.bounding_box()
    x0, y0, x1, y1 = a["x"] + min(30, a["width"] / 2), a["y"] + a["height"] / 2, b["x"] + b["width"] / 2, b["y"] + b["height"] * dy
    t.touch("touchStart", x0, y0); pg.wait_for_timeout(450)
    for i in range(1, steps + 1): t.touch("touchMove", x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps); pg.wait_for_timeout(20)
    t.touch("touchEnd"); pg.wait_for_timeout(450)
t.ok(sides() == ["stage", "a"], "first: Staging on the left, the first set on the right", sides())
w = pg.evaluate("[...document.querySelectorAll('.laycols > [data-side]')].map(c => c.getBoundingClientRect().width)")
t.ok(abs(w[0] - w[1]) < 2 and sum(w) < 390, "two equal columns within the screen", w)
t.ok(pg.evaluate("document.scrollingElement.scrollHeight <= innerHeight + 1"), "the page itself doesn't scroll")
press('.laytab[data-pane="b"]')
t.ok(sides() == ["stage", "b"], "tap a tab: it shows on the right, the left stays", sides())
press('.laytab[data-pane="stage"]')
t.ok(sides() == ["stage", "b"] and "pinned tap stage" in log(), "tap the left one's tab: nothing moves, the page hears it")
hold_to('.laytab[data-pane="c"]', '.laycols > [data-side="left"] > .boxb')
t.ok(sides() == ["c", "b"], "hold a tab and drop it on the left column: it shows there", sides())
t.ok(pg.locator('.laytab[data-pane="c"]').evaluate("b => b.classList.contains('pin')") and pg.locator('.laytab[data-pane="b"]').evaluate("b => b.classList.contains('on')"), "the left one's tab is marked pinned, the right one's on")
hold_to('.laycols > [data-side="right"] > .boxh .boxt', '.laycols > [data-side="left"] > .boxb')
t.ok(sides() == ["b", "c"], "hold the right column's header and drop it on the left: the two swap", sides())
pg.reload(); pg.wait_for_timeout(300)
t.ok(sides() == ["b", "c"], "which tab shows where is remembered after a reload", sides())
press('.laycols > [data-side="right"] > .boxh .boxt')
t.ok(sides() == ["b", "stage"], "tap a column's header: it closes, the next tab not showing takes its place (c → wraps to Staging)", sides())
press('.laycols > [data-side="left"] > .boxh .boxm')
t.ok(pg.locator(".boxpop").count() == 1 and sides() == ["b", "stage"], "the header's ⋯ opens its menu and doesn't close the column")
pg.keyboard.press("Escape")
press('.laytab.add')
t.ok(sides() == ["b", "s4"] and pg.locator('.laytab[data-pane="s4"]').count() == 1, "'+' adds a pane and the page shows it on the right", sides())
t.ok(pg.locator(".laytab").first.evaluate("b => getComputedStyle(b).touchAction") == "pan-x", "tabs are pan-x: the strip still scrolls under a finger")
# songs: across columns, onto a tab, and the edge-scroll inside a column
press('.laytab[data-pane="stage"]')   # it's on the right now? make Staging the right column
pg.evaluate("H.show('left', 'a'); H.show('right', 'stage')"); pg.wait_for_timeout(200)
hold_to('.row[data-song="Song 2"]', '.row[data-song="Angie"]', dy=0.3)
t.ok(pg.evaluate("pane('a').songs.join(',')") == "Alison,Song 2,Angie,Jolene", "a song dragged from one column into the other lands before the row it's dropped on", pg.evaluate("pane('a').songs.join(',')"))
hold_to('.row[data-song="Song 3"]', '.laytab[data-pane="c"]')
t.ok(pg.evaluate("pane('c').songs.join(',')") == "Song 3", "…and dropped on a tab it goes to that pane", pg.evaluate("pane('c').songs.join(',')"))
body = '.laycols > [data-side="right"] > .boxb'
st0 = pg.locator(body).evaluate("b => b.scrollTop"); bb = pg.locator(body).bounding_box(); a = pg.locator('.row[data-song="Song 4"]').bounding_box()
x0, y0 = a["x"] + 30, a["y"] + a["height"] / 2; y1 = bb["y"] + bb["height"] - 10
t.touch("touchStart", x0, y0); pg.wait_for_timeout(450)
for i in range(1, 9): t.touch("touchMove", x0, y0 + (y1 - y0) * i / 8); pg.wait_for_timeout(20)
pg.wait_for_timeout(700); st1 = pg.locator(body).evaluate("b => b.scrollTop"); sy = pg.evaluate("scrollY"); t.touch("touchEnd"); pg.wait_for_timeout(450)
t.ok(st1 > st0 + 40 and sy == 0, "holding a song near a column's bottom edge scrolls that column, not the page", (st0, st1, sy))
t.done()

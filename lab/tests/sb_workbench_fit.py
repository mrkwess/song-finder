# Work Bench header lines fit a phone (Dec 15 evening, from Yes's phone: "2 breaks…" fell to a second line, a set column's status wrapped).
# A busy show: date, start, length, three sets, a 12-slot set with warnings, shown on the right.
from harness import T, seed_db
db = seed_db(); db["Shows"][0].update({"Date": "2026-12-16", "Start": "20:00", "Length (min)": "190", "Type": "show"})
db["Sets"] = [{"Show ID": "sh-a", "Set": str(i), "Target (min)": "50", "Flex (min)": "0", "Name": n} for i, n in ((1, "Set 2"), (2, "Set 3"), (3, "Set 1"))]
db["Slots"] += [{"Show ID": "sh-a", "Set": "2", "Pos": str(p), "Entry ID": ""} for p in range(1, 13)]
t = T(path="/setlist/?wt", view={"v": "show", "id": "sh-a"}, db=db); pg = t.pg
pg.evaluate("localStorage.setItem('split.show:sh-a', JSON.stringify({left:'stage', right:'set:2'}))"); pg.reload(); pg.wait_for_timeout(500)
lines = lambda sel: pg.locator(sel).evaluate("e => { const lh = parseFloat(getComputedStyle(e).lineHeight) || parseFloat(getComputedStyle(e).fontSize) * 1.3; return Math.round(e.getBoundingClientRect().height / lh); }")
t.ok(pg.locator(".showstat").evaluate("e => new Set([...e.children].map(c => Math.round(c.getBoundingClientRect().bottom / 6))).size === 1") and "65:30" in pg.locator(".showstat").inner_text() and "2 ×" in pg.locator(".showstat").inner_text(), "the status line is one line: date · music · breaks", pg.locator(".showstat").inner_text())
t.ok(pg.locator(".showstat").evaluate("e => e.scrollWidth <= e.clientWidth + 1"), "and nothing on it is cut off on a phone")
for side in ("left", "right"):
    sel = f'#wt .laycols > [data-side="{side}"] > .boxh .boxs'
    t.ok(pg.locator(sel).evaluate("e => e.scrollWidth <= e.clientWidth + 1") and lines(sel) == 1, f"{side} column's status: one line, whole", pg.locator(sel).inner_text())
t.ok(pg.locator('#wt .laycols > [data-side="right"]').evaluate("e => e.classList.contains('column')"), "(the set is still a column box)")
t.done()

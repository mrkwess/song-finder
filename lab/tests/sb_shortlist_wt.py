# Staging reads "Shortlist" behind ?wt, in its own colours (Dec 15 evening: not to be confused with Stage). Data keeps the old word.
from harness import T
t = T(path="/setlist/?wt", view={"v": "show", "id": "sh-a"}); pg = t.pg
L, R = '#wt .laycols > [data-side="left"]', '#wt .laycols > [data-side="right"]'
nostage = lambda: "taging" not in pg.locator("body").inner_text() and "Staged" not in pg.locator("body").inner_text()
t.ok("Shortlist" in pg.locator('#wt .laytab[data-pane="stage"]').inner_text() and pg.locator(f"{L} > .boxh b").inner_text() == "Shortlist", "the tab and the column say Shortlist")
bg = lambda sel: pg.locator(sel).evaluate("e => getComputedStyle(e).backgroundColor")
t.ok(bg(f"{L} > .boxh") != bg(f"{R} > .boxh") and bg('#wt .laytab[data-pane="stage"]') != bg('#wt .laytab[data-pane="set:1"]') or pg.locator('#wt .laytab[data-pane="stage"]').evaluate("e => getComputedStyle(e).color") != pg.locator('#wt .laytab[data-pane="set:1"]').evaluate("e => getComputedStyle(e).color"),
     "the Shortlist's tab and header have their own colours, not a set's")
t.ok(pg.locator(f"{L}").evaluate("e => e.classList.contains('column')"), "(still a column box)")
t.ok(nostage(), "no 'staging' anywhere on the Work Bench")
t.swipe(f'{R} [data-drag][data-key="e0"]'); pg.wait_for_timeout(250)
t.ok("back to the shortlist" in pg.locator("#undo").inner_text(), "a set's song swiped out goes 'back to the shortlist'", pg.locator("#undo").inner_text())
t.undo()
t.ok(any(s["Show ID"] == "sh-a" and str(s["Set"]) == "0" for s in t.db()["Slots"]), "(the data still uses Set 0 for it)")
pg.evaluate("localStorage.setItem('sb.view', JSON.stringify({v:'home'}))"); pg.reload(); pg.wait_for_timeout(300)
t.ok("on the shortlist" in pg.locator('[data-show="sh-a"] small').inner_text() and nostage(), "home: 'n on the shortlist'")
pg.evaluate("localStorage.setItem('sb.view', JSON.stringify({v:'library'}))"); pg.reload(); pg.wait_for_timeout(300)
pg.click('button[aria-label="Select"]'); pg.wait_for_timeout(200)
t.ok("Shortlist in…" in pg.locator(".selbar").inner_text() and nostage(), "Song List: ticked songs go 'Shortlist in…'")
pg.goto("http://localhost:8765/setlist/?classic"); pg.evaluate("localStorage.setItem('sb.view', JSON.stringify({v:'show', id:'sh-a'}))"); pg.reload(); pg.wait_for_timeout(400)
t.ok("Staging" in pg.locator("body").inner_text(), "without ?wt it still says Staging")
t.done()

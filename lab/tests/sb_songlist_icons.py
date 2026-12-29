# Song List controls as icons behind ?wt (Dec 15 evening): search + filter / select / sort on one line; Group lives in the sort menu.
from harness import T
t = T(path="/setlist/?wt", view={"v": "library"}); pg = t.pg
icon = lambda lab: pg.locator(f'.sfrow button[aria-label="{lab}"] svg').get_attribute("data-icon") if pg.locator(f'.sfrow button[aria-label="{lab}"] svg').count() else None
t.ok(icon("Filter") == "filter" and icon("Select") == "select" and icon("Sort and group") == "sort", "Filter, Select and Sort are icons, named for screen readers")
t.ok(pg.locator(".sfrow input[type=search]").count() == 1 and pg.locator(".sfrow").evaluate("r => { const ys = [...r.children].map(c => Math.round(c.getBoundingClientRect().top + c.getBoundingClientRect().height / 2)); return Math.max(...ys) - Math.min(...ys) <= 2; }"),
     "search and the icons share one line")
t.ok(pg.locator("main .fctl > select").count() == 0, "no Sort / Group dropdowns")
order = lambda: pg.evaluate("[...document.querySelectorAll('main .row b')].map(b => b.textContent)")
pg.click('button[aria-label="Sort and group"]'); pg.wait_for_timeout(150)
t.ok("✓ A–Z" in pg.locator(".boxpop").inner_text() and "Group by key" in pg.locator(".boxpop").inner_text(), "the sort menu ticks the current sort and holds Group by")
pg.click('.boxpop >> text="Newest added"'); pg.wait_for_timeout(250)
t.ok(pg.evaluate("JSON.parse(localStorage.getItem('sb.sort'))") == "new" and pg.locator('button[aria-label="Sort and group"]').evaluate("b => b.classList.contains('on')"), "picking a sort applies it; the icon shows it's not the default")
pg.click('button[aria-label="Sort and group"]'); pg.click('.boxpop >> text="Group by key"'); pg.wait_for_timeout(250)
t.ok(pg.evaluate("JSON.parse(localStorage.getItem('sb.group'))") == "key", "Group by from the same menu")
pg.click('button[aria-label="Sort and group"]'); pg.click('.boxpop >> text="No groups"'); pg.click('button[aria-label="Sort and group"]'); pg.click('.boxpop >> text="A–Z"'); pg.wait_for_timeout(250)
t.ok(not pg.locator('button[aria-label="Sort and group"]').evaluate("b => b.classList.contains('on')"), "back to A–Z, no groups: the icon is plain again")
pg.click('button[aria-label="Filter"]'); pg.wait_for_timeout(150)
t.ok(pg.locator('button[aria-label="Filter"]').get_attribute("aria-expanded") == "true" and pg.locator(".fb").is_visible(), "the funnel opens the filter builder")
pg.click('button[aria-label="Filter"]')
pg.click('button[aria-label="Select"]'); pg.wait_for_timeout(200)
t.ok(pg.locator('.sfrow button[aria-label="Done selecting"]').inner_text().strip() == "Done" and pg.locator("main .row input[type=checkbox]").count() == 6, "the tick-box icon starts selecting; it reads Done while on")
pg.click('button[aria-label="Done selecting"]'); pg.wait_for_timeout(150)
pg.goto("http://localhost:8765/setlist/?classic"); pg.wait_for_timeout(400)
t.ok(pg.locator("main .fctl > select").count() == 2 and pg.locator('main button >> text="Filter"').count() == 1, "without ?wt the words and dropdowns are unchanged")
t.done()

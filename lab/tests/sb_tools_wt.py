# Home as portal (Dec 27), behind ?wt, phone width: the tool row, the tools, and the way home.
from harness import T
t = T(path="/setlist/?wt", view={"v": "home"}); pg = t.pg
row = pg.locator("main .tools")
t.ok(row.count() == 1 and row.bounding_box()["y"] < pg.locator('[data-homebox="shows"]').bounding_box()["y"], "a tool row sits above Shows")
b = pg.locator('[data-tool="search"]')
t.ok(b.get_attribute("aria-label") == "Finder" and b.inner_text().strip() == "", "Finder is a symbol, named for screen readers")
b.click(); pg.wait_for_timeout(700)
t.ok(pg.evaluate("location.pathname + location.search") == "/?from=sb", "it opens Finder")
pg.locator("#sbback").click(); pg.wait_for_timeout(700)
t.ok(pg.locator("main .tools").count() == 1, "‹ in Finder returns home")
t.done()

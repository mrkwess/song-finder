# Release 97: the old layout is gone. Any address the app has had (plain, ?wt, ?classic, ?folders) opens the one layout, and the
# old page's parts are nowhere in it.
from harness import T
for path in ("/setlist/", "/setlist/?wt", "/setlist/?wt&folders", "/setlist/?classic"):
    t = T(path=path, view={"v": "home"}); pg = t.pg
    t.ok(pg.locator("main .tools").count() == 1 and pg.locator("nav").count() == 0, f"{path}: home")
    pg.evaluate("go({ v:'show', id:'sh-a' })"); pg.wait_for_timeout(400)
    t.ok(pg.locator("#wt").count() == 1 and pg.locator(".box.sheet, .box.tile, #setgrid, #showtop").count() == 0, f"{path}: the Work Bench, no old boxes")
    # picks stay shaded through a redraw (the old Select's repaint used to clear them)
    pg.click('button[aria-label="Pick songs"]'); pg.wait_for_timeout(200); pg.click('#wt .wrow[data-key="e2"]'); pg.wait_for_timeout(100); pg.evaluate("render()"); pg.wait_for_timeout(100)
    t.ok(pg.locator('#wt .wrow.picked[data-key="e2"]').count() == 1, f"{path}: a picked song stays shaded after a redraw")
    if path != "/setlist/?classic": t.b.close(); t.p.stop(); assert not t.fails and not t.errs, t.fails + t.errs
t.done()

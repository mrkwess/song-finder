# Work Bench header (port step 4, release 63, ?wt): two rows, no sync bar; the sync dot opens the status and Sync now.
from harness import T
t = T(path="/setlist/?wt", view={"v": "show", "id": "sh-a"}); pg = t.pg; pg.wait_for_timeout(400)
y = lambda s: (lambda b: b["y"] + b["height"] / 2)(pg.locator(s).first.bounding_box())
r1 = ['#app > .top .navb', '.wtname h1', '#app > .top .info', '#app > .top [aria-haspopup=menu]']
r2 = ['.wtrow2 .showstat', '.wtrow2 .syncdot', '.wtrow2 .wselb', '.wtrow2 .playb']
for row, sels in (("first", r1), ("second", r2)):
    ys = [y(s) for s in sels]; t.ok(max(ys) - min(ys) < 8, f"{row} row on one line", ys)
t.ok(y(r2[0]) > y(r1[0]) + 20, "row two is below row one")
t.ok(pg.evaluate("document.documentElement.scrollWidth <= innerWidth") and pg.locator(".wtrow2 .playb").bounding_box()["x"] + 40 <= 392, "nothing runs off the right edge")
t.ok(not pg.locator("#status").is_visible() and not pg.locator(".wtname small").count(), "no sync bar, no mode label")
dot = pg.locator(".syncdot")
t.ok(dot.get_attribute("data-s") == "bad", "not connected: the dot is red", dot.get_attribute("data-s"))
dot.tap(); pg.wait_for_timeout(300)
t.ok("Not connected" in pg.locator(".synctext").inner_text() and pg.get_by_role("button", name="Sync now").is_visible(), "a tap on the dot shows the status and Sync now")
pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
pg.locator(".wselb").tap(); pg.wait_for_timeout(300)
t.ok(pg.locator(".wselb").get_attribute("aria-label") == "Done picking" and pg.locator(".wselb").inner_text().strip() == "" and pg.locator(".wselb .ico").count() == 1, "picking: the tick stays an icon, no word")
pg.locator(".wselb").tap(); pg.wait_for_timeout(300)
pg.locator(".wtrow2 .showstat").tap(); pg.wait_for_timeout(300)
t.ok(pg.locator("#dlg .setup").count() == 1, "the status line still opens Setup")
pg.goto("http://localhost:8765/setlist/?classic"); pg.wait_for_timeout(400)
t.ok(pg.locator("#status").is_visible() and not pg.locator(".syncdot").count(), "without ?wt the bar is as before")
t.done()

# Song details shows which shows a song is in (Dec 16, Yes #2), behind ?wt: "n shows" beside the writers opens the list with each
# show's set and place; a tap opens the show. Without ?wt nothing changes.
from harness import T
t = T(path="/setlist/?wt", view={"v": "song", "key": "e0", "from": {"v": "library"}}); pg = t.pg; pg.wait_for_timeout(400)
b = pg.locator("[data-inshows] button")
t.ok(b.count() == 1 and b.inner_text() == "1 show", "Song details: '1 show' beside the writers", b.inner_text() if b.count() else None)
b.click(); pg.wait_for_timeout(300)
row = pg.locator("#dlg .row")
t.ok(row.count() == 1 and "Pub night" in row.inner_text() and "#1" in row.inner_text(), "it lists the show with the song's set and place", row.inner_text() if row.count() else None)
row.click(); pg.wait_for_timeout(400)
t.ok(pg.evaluate("JSON.parse(localStorage.getItem('sb.view')).v") == "show" and pg.locator(".wtname h1").count() == 1, "a tap opens the show on the Work Bench")
pg.evaluate("go({v:'song', key:'e4', from:{v:'library'}})"); pg.wait_for_timeout(300)
t.ok(pg.locator("[data-inshows] button").inner_text() == "1 show" and pg.locator("[data-inshows] button").get_attribute("title") != "", "a song only on the shortlist shows it too, marked as not placed")
pg.goto("http://localhost:8765/setlist/?classic"); pg.evaluate("localStorage.setItem('sb.view', JSON.stringify({v:'song', key:'e0', from:{v:'library'}}))"); pg.reload(); pg.wait_for_timeout(400)
t.ok(pg.locator("[data-inshows]").count() == 0, "without ?wt Song details is unchanged")
t.ok(t.errs == [], "no page errors", t.errs)
t.done()

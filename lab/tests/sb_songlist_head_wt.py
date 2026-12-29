# Song List's header freezes while the list scrolls (Dec 16), behind ?wt, phone width: the title row (‹ Song List ＋) and the search row
# stay at the top; not while the filter editor is open; group headings stick just below the header; without ?wt nothing sticks.
from harness import T, seed_db
db = seed_db()
for i in range(6, 40):
    db["songs"].append({"id": f"e{i}", "title": f"Song {i:02d}", "writers": "W" + "ABCD"[i % 4], "mbid": "", "key": f"e{i}"})
    db["Details"].append({"Entry ID": f"e{i}", "Title": f"Song {i:02d}", "Duration": "3:00"})
t = T(path="/setlist/?wt", view={"v": "library"}, db=db); pg = t.pg; pg.wait_for_timeout(400)
pg.evaluate("document.activeElement && document.activeElement.blur()")
top = lambda sel: pg.evaluate(f"document.querySelector('{sel}').getBoundingClientRect().top")
t.ok(pg.locator(".libhead").count() == 1 and pg.evaluate("getComputedStyle(document.querySelector('.libhead')).position") == "sticky", "the header is one sticky block (kind checked)")
t.ok(pg.locator(".libhead h1").inner_text() == "Song List" and pg.locator(".libhead input[type=search]").count() == 1, "it holds the title row and the search row")
pg.mouse.wheel(0, 1500); pg.wait_for_timeout(300)
t.ok(pg.evaluate("scrollY") > 500 and abs(top(".libhead")) < 1 and 0 <= top(".libhead input[type=search]") < 120,
     "scrolled down, the title and search stay at the top", [pg.evaluate("scrollY"), top(".libhead"), top(".libhead input[type=search]")])
b = pg.locator('.libhead button[aria-label="Add songs"]').bounding_box()
hit = pg.evaluate(f"document.elementFromPoint({b['x'] + b['width'] / 2}, {b['y'] + b['height'] / 2}).closest('button')?.getAttribute('aria-label')")
t.ok(hit == "Add songs", "＋ is still on top and tappable, not covered by rows", hit)
pg.screenshot(path="/tmp/libhead.png")
# group by writer: the group heading sticks under the header, not under it
pg.mouse.wheel(0, -3000); pg.wait_for_timeout(200)
pg.evaluate("localStorage.setItem('sb.group', JSON.stringify('writer'))"); pg.reload(); pg.wait_for_timeout(500)
if pg.locator(".grp").count():
    pg.mouse.wheel(0, 900); pg.wait_for_timeout(300)
    hb = pg.evaluate("document.querySelector('.libhead').getBoundingClientRect().bottom")
    stuck = pg.evaluate(f"[...document.querySelectorAll('.grp')].map(g => g.getBoundingClientRect().top).filter(y => Math.abs(y - {hb}) < 2).length")
    t.ok(stuck >= 1, "a group heading sticks right under the header", [hb, pg.evaluate("[...document.querySelectorAll('.grp')].map(g => Math.round(g.getBoundingClientRect().top))")])
else: t.ok(False, "grouping by writer made group headings", pg.evaluate("localStorage.getItem('sb.group')"))
# the filter editor open: the header scrolls away with the page
pg.mouse.wheel(0, -3000); pg.locator('.libhead button[aria-label^="Filter"]').click(); pg.wait_for_timeout(300)
t.ok(pg.evaluate("getComputedStyle(document.querySelector('.libhead')).position") == "static", "with the filter editor open the header doesn't freeze")
pg.locator('.libhead button[aria-label^="Filter"]').click(); pg.wait_for_timeout(200)
# without ?wt: no frozen header
pg.goto("http://localhost:8765/setlist/?classic"); pg.evaluate("localStorage.setItem('sb.view', JSON.stringify({v:'library'}))"); pg.reload(); pg.wait_for_timeout(400)
t.ok(pg.locator(".libhead").count() == 0, "without ?wt Song List is unchanged")
t.ok(t.errs == [], "no page errors", t.errs)
t.done()

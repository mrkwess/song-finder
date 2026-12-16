# Set Builder home, Song List and Work Bench name (Dec 15 evening), behind ?wt, phone width.
from harness import T
t = T(path="/setlist/?wt", view={"v": "home"}); pg = t.pg
box = '[data-homebox="shows"]'
t.ok(pg.locator("main h1").first.inner_text() == "Set Builder" and not pg.locator("nav.apps").is_visible(), "the page is headed Set Builder; no app-switch strip")
t.ok(pg.locator(box).count() == 1 and "box" in pg.locator(box).get_attribute("class") and "3 shows" in pg.locator(f"{box} > .boxh").inner_text(),
     "Shows is a box (kind checked) with its count on the header")
t.ok(pg.locator(f'{box} >> text="＋ New show"').count() == 1 and pg.locator(f'{box} >> text="Select"').count() == 1 and pg.locator(f"{box} [data-show]").count() == 3,
     "New show, Select and the three shows are inside the Shows box")
pg.locator(f"{box} > .boxh .boxt").click(); pg.wait_for_timeout(250)
t.ok(pg.locator("[data-show]").count() == 0 and "3 shows" in pg.locator(f"{box} > .boxh").inner_text(), "closed: no rows, the count stays on the header")
pg.reload(); pg.wait_for_timeout(400)
t.ok(pg.locator("[data-show]").count() == 0, "closed is remembered after a reload")
pg.locator(f"{box} > .boxh .boxt").click(); pg.wait_for_timeout(250)
# swipe delete still works inside the box
t.answer = True; t.swipe('[data-show="sh-b"]'); pg.wait_for_timeout(300)
t.ok(not any(s["Show ID"] == "sh-b" for s in t.db()["Shows"]), "swipe left on a show inside the box deletes it")
t.undo(); pg.wait_for_timeout(200)
t.ok(any(s["Show ID"] == "sh-b" for s in t.db()["Shows"]), "Undo brings it back")
# Song List door
door = pg.locator('[data-door="songs"]')
t.ok(door.count() == 1 and "Song List" in door.inner_text() and "6 songs" in door.inner_text(), "Song List is a door with the song count", door.inner_text() if door.count() else "")
door.click(); pg.wait_for_timeout(300)
t.ok(pg.evaluate("JSON.parse(localStorage.getItem('sb.view')).v") == "library" and pg.locator("main h1").first.inner_text() == "Song List"
     and pg.locator("main .top button").first.inner_text().strip() == "‹" and pg.locator("main .top button").first.get_attribute("aria-label") == "Back to Set Builder",
     "the door opens the master list as Song List; back is ‹ alone (named for screen readers)")
pg.locator('button[aria-label="Add songs"]').click(); pg.wait_for_timeout(150)
items = pg.evaluate("[...document.querySelectorAll('.boxpop button')].map(b => b.textContent)")
t.ok(items == ["Find in Song Finder", "Add by hand"], "＋ holds both ways to grow the library", items)
pg.keyboard.press("Escape")
pg.locator("main .top button").first.click(); pg.wait_for_timeout(300)
t.ok(pg.locator(box).count() == 1, "back returns to Set Builder")
# Work Bench
pg.locator('[data-show="sh-a"] .t').click(); pg.wait_for_timeout(400)
t.ok(pg.locator('main .top button.playb[aria-label="Stage"] svg[data-icon="play"]').count() == 1, "the Work Bench's Stage is ▶")
t.ok(pg.locator(".wtname small").inner_text().strip().lower() == "work bench" and "Pub night" in pg.locator(".wtname h1").inner_text(), "a show opens on the Work Bench, named over the show's name")
pg.locator('button[aria-label="Back to Set Builder"]').click(); pg.wait_for_timeout(300)
t.ok(pg.locator(box).count() == 1, "‹ on the Work Bench goes back to Set Builder")
# Stage: back is ‹ alone too
t.ok(pg.locator('[data-show="sh-a"] button.playb svg[data-icon="play"]').count() == 1 and pg.locator('[data-show="sh-a"] button.playb').get_attribute("aria-label") == "Stage Pub night", "a show row's Stage is ▶, named for screen readers")
pg.locator('[data-show="sh-a"] button.playb').click(); pg.wait_for_timeout(300)
t.ok(pg.locator('main .top button[aria-label="Back to Work Bench"]').inner_text().strip() == "‹", "Stage: back to the Work Bench is ‹ alone")
pg.locator('main .top button[aria-label="Back to Work Bench"]').click(); pg.wait_for_timeout(300)
pg.locator('button[aria-label="Back to Set Builder"]').click(); pg.wait_for_timeout(300)
# Song Finder round trip: opened from Set Builder it shows ‹ (no app strip); ‹ returns to Song List
pg.locator('[data-door="songs"]').click(); pg.wait_for_timeout(300)
pg.locator('button[aria-label="Add songs"]').click(); pg.locator('.boxpop >> text="Find in Song Finder"').click(); pg.wait_for_timeout(600)
t.ok(pg.evaluate("location.pathname + location.search") == "/?from=sb", "Find in Song Finder opens Song Finder, saying where from", pg.evaluate("location.pathname + location.search"))
t.ok(pg.locator("#sbback").is_visible() and pg.locator("#sbback").inner_text().strip() == "‹" and not pg.locator("nav.apps").is_visible(), "Song Finder from Set Builder: ‹ back, no app-switch strip")
pg.locator("#sbback").click(); pg.wait_for_timeout(600)
t.ok(pg.evaluate("location.pathname + location.search") == "/setlist/?wt" and pg.locator("main h1").first.inner_text() == "Song List", "‹ returns to Song List on the Work Bench flag", pg.evaluate("location.pathname + location.search"))
pg.goto("http://localhost:8765/"); pg.wait_for_timeout(600)
t.ok(not pg.locator("#sbback").is_visible() and pg.locator("nav.apps").is_visible(), "Song Finder opened on its own: no ‹, the app strip as before")
# without ?wt nothing changes
pg.goto("http://localhost:8765/setlist/"); pg.evaluate("localStorage.setItem('sb.view', JSON.stringify({v:'home'}))"); pg.reload(); pg.wait_for_timeout(400)
t.ok(pg.locator("main h1").first.inner_text() == "Set builder" and pg.locator("nav.apps").is_visible() and pg.locator("[data-homebox]").count() == 0 and pg.locator('main h2 >> text="Shows"').count() == 1,
     "without ?wt the home page is unchanged")
t.done()

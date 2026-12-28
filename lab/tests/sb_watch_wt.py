# The Watchlist page (release 65): added names + writers of master list songs, add, swipe left, open in Finder. Phone width.
from harness import T, seed_db
db = seed_db(); db["songs"][0]["writers"] = "Alice Cooper, Dick Wagner"; db["songs"][1]["writers"] = "Alice Cooper / [traditional]"; db["hasWatch"] = True
t = T(path="/setlist/?wt", view={"v": "home"}, db=db); pg = t.pg
names = lambda: pg.locator("#app .swipezone .row b").all_inner_texts()
stored = lambda: [r["Name"] for r in t.db().get("Watch", [])]
ops = lambda: pg.evaluate("JSON.parse(localStorage.getItem('sb.ops') || '[]').filter(o => o.tab === 'Watch')")
t.ok("2 names" in pg.locator('[data-door="artists"]').inner_text(), "home has an Watchlist door with its count", pg.locator('[data-door="artists"]').inner_text())
pg.locator('[data-door="artists"]').click(); pg.wait_for_timeout(300)
t.ok(names() == ["Alice Cooper", "Dick Wagner"], "writers of the songs are listed without adding them; [traditional] isn't", names())
count = pg.locator("#app .swipezone .row").first.locator("[data-songs]")
t.ok("2 songs" in count.inner_text(), "with their song count", count.inner_text())
count.click(); pg.wait_for_timeout(200)
listed = lambda: pg.locator("[data-songlist] .row b").all_inner_texts()
t.ok(listed() == ["Alpha", "Bravo"] and "artist" not in pg.url and pg.locator("h1", has_text="Watchlist").count() == 1, "the count opens those songs, not Finder", listed())
pg.locator("[data-song]").first.click(); pg.wait_for_timeout(300)
t.ok(pg.locator("h1", has_text="Alpha").count() == 1, "a song opens Song Details")
pg.locator('[aria-label="Back to Watchlist"]').click(); pg.wait_for_timeout(300)
t.ok(listed() == ["Alpha", "Bravo"], "‹ returns to the Watchlist with the list still open", listed())
pg.locator("[data-song]").first.click(); pg.wait_for_timeout(300); pg.go_back(); pg.wait_for_timeout(300)
t.ok(listed() == ["Alpha", "Bravo"], "so does the phone's Back", listed())
pg.locator("[data-songs]").first.click(); pg.wait_for_timeout(200)
t.ok(pg.locator("[data-songlist]").count() == 0, "the count closes it again")
q = pg.locator('input[type=search]')
q.fill("Townes Van Zandt"); pg.wait_for_timeout(100); q.press("Enter"); pg.wait_for_timeout(300)
t.ok(stored() == ["Townes Van Zandt"] and names()[0] == "Townes Van Zandt" and q.input_value() == "", "Enter adds a name, shown first, box cleared", (stored(), names()))
t.ok(len(ops()) == 1, "queued for the sheet", ops())
q.fill("townes van zandt"); q.press("Enter"); pg.wait_for_timeout(200)
t.ok(stored() == ["Townes Van Zandt"], "not added twice", stored())
q.fill("wag"); pg.wait_for_timeout(100)
t.ok(names() == ["Dick Wagner"] and pg.locator("[data-add]").count() == 1, "typing narrows the list and still offers to add", names())
q.fill(""); pg.wait_for_timeout(100)
t.swipe('[data-watch="Townes Van Zandt"]'); t.ok(stored() == [] and "Townes Van Zandt" not in names(), "swipe left removes an added name", names())
t.undo(); t.ok(stored() == ["Townes Van Zandt"], "Undo brings it back", stored())
t.swipe('#app .swipezone .row:not([data-watch])'); t.ok("Alice Cooper" in names(), "a writer row doesn't swipe away", names())
pg.reload(); pg.wait_for_timeout(400)
t.ok(names()[0] == "Townes Van Zandt", "still there after a reload, on the same page", names())
pg.screenshot(path="/tmp/watch.png")
# no signal needed for the check: Finder gets the name in its box, as an artist search
pg.route("**musicbrainz.org/**", lambda r: r.fulfill(json={"count": 0, "artists": []}))
pg.locator("#app .swipezone .row", has_text="Dick Wagner").click(); pg.wait_for_timeout(1500)
t.ok(pg.locator("#q").input_value() == "Dick Wagner" and "artist=" not in pg.url and "from=sb" in pg.url, "a tap opens Finder on that name", pg.url)
pg.locator("#sbback").click(); pg.wait_for_timeout(700)
t.ok(pg.locator("h1", has_text="Watchlist").count() == 1, "its Back returns to the Watchlist page", pg.url)
# a sheet script from before the Watch tab: the name waits, and doesn't hold up the changes behind it
pg.goto("http://localhost:8765/setlist/?wt"); pg.wait_for_timeout(300)
sent = []
def script(route):
    r = route.request
    if r.method == "POST": sent.append(r.post_data_json); return route.fulfill(json={"ok": True})
    d = t.db(); route.fulfill(json={"ok": True, "features": ["sets"], "songs": [], "tables": {k: d[k] for k in ("Details", "Shows", "Sets", "Slots", "Runs")}})
pg.route("https://script.google.com/**", script)
pg.evaluate("""() => { localStorage.setItem('sb.sheet', 'x'); localStorage.setItem('ms.sheet', JSON.stringify('https://script.google.com/macros/s/x/exec'));
  localStorage.setItem('sb.ops', JSON.stringify([{action:'upsert', tab:'Watch', key:['Name'], rows:[{Name:'Parked', Added:'2026-01-01'}]}, {action:'append', tab:'Runs', rows:[{'Run ID':'r1'}]}])); }""")
pg.reload(); pg.wait_for_timeout(2500)
t.ok([x["tab"] for x in sent] == ["Runs"] and [o["tab"] for o in ops()] == ["Watch"], "old script: the Watch change waits, the change behind it is sent", (sent, ops()))
t.ok("Parked" in stored(), "and the name stays on the phone", stored())
t.done()

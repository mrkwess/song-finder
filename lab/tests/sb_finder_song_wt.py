# Release 89: a kept song's Finder page links to its Song Details; ‹ there steps back to that Finder page. Phone width.
from harness import T, seed_db
db = seed_db(); MB = "11111111-1111-1111-1111-111111111111"; db["songs"][0]["mbid"] = MB
t = T(path="/setlist/?wt", view={"v": "home"}, db=db); pg = t.pg
work = {"id": MB, "title": "Alpha", "relations": []}
pg.route("**musicbrainz.org/**", lambda r: r.fulfill(json=work if "/work/" in r.request.url else {"count": 0, "works": [], "artists": [], "recordings": []}))
pg.evaluate("id => localStorage.setItem('ms.kept', JSON.stringify([id]))", MB)
pg.goto("http://localhost:8765/?from=sb"); pg.wait_for_timeout(800)
card = lambda: pg.evaluate("id => { trail = [{ type:'work', id, name:'Alpha' }]; history.pushState({ trail, n:1 }, ''); render(); }", MB)
card(); pg.wait_for_timeout(2500)
link = pg.locator(".sbsong:visible")
t.ok(link.count() == 1, "a kept song's page has Song details")
def there_and_back(extra, label):
    link.click(); pg.wait_for_timeout(1200)
    t.ok(pg.locator("h1", has_text="Alpha").count() == 1 and "#song" not in pg.url, label + ": opens Song Details", pg.url)
    extra()
    pg.locator('[aria-label="Back to Finder"]').click(); pg.wait_for_timeout(2500)
    t.ok("setlist" not in pg.url and link.count() == 1 and pg.locator("h2", has_text="Alpha").count() + pg.locator("h1", has_text="Alpha").count() >= 1, label + ": ‹ returns to that song's Finder page", pg.url)
there_and_back(lambda: None, "straight back")
def rehearse():
    pg.locator('[aria-label="Rehearse this song"]').click(); pg.wait_for_timeout(400)
    pg.locator('#app .top .navb:not(.homeb)').first.click(); pg.wait_for_timeout(400)
there_and_back(rehearse, "after Rehearse and back")
def reload(): pg.reload(); pg.wait_for_timeout(1000)
there_and_back(reload, "after a reload")
pg.evaluate("localStorage.setItem('sb.db', JSON.stringify({ songs:[], Details:[], Shows:[], Sets:[], Slots:[], Runs:[], at:1 })); paintKeep()")
t.ok(link.count() == 0, "no link while Set Builder doesn't have the song yet")
t.done()

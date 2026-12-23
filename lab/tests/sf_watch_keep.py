# Release 66, Finder: ＋ Watch list, artist links from Set Builder, keeping songs MusicBrainz hasn't linked, typo-tolerant artists.
# Uses the real song list in the repo; MusicBrainz is answered here.
from harness import T, seed_db
A = "11111111-1111-1111-1111-111111111111"; R = "22222222-2222-2222-2222-222222222222"; G = "33333333-3333-3333-3333-333333333333"
db = seed_db(); db["songs"][0]["writers"] = "Alice Cooper"; db["hasWatch"] = True
t = T(path="/setlist/?wt", view={"v": "home"}, db=db); pg = t.pg
def mb(route):
    u = route.request.url
    if "release-group/" in u: j = {"first-release-date": "2020", "artist-credit": [{"artist": {"id": A, "name": "Zzyzx Band"}}], "releases": [{"id": "r1", "date": "2020", "status": "Official"}]}
    elif "release-group?" in u: j = {"release-groups": [{"id": G, "title": "Demo album", "first-release-date": "2020"}], "release-group-count": 1}
    elif "release/r1" in u: j = {"media": [{"tracks": [{"position": 1, "title": "Unlinked Tune", "recording": {"id": R, "relations": []}}]}]}
    elif "artist/" in u: j = {"type": "Group", "relations": [], "genres": []}
    else: j = {"count": 0, "artists": [], "works": [], "releases": []}
    route.fulfill(json=j)
pg.route("**musicbrainz.org/**", mb); pg.route("**wiki*.org/**", lambda r: r.fulfill(json={}))
t.ok(pg.evaluate("Watch.has('nobody')") is False, "watch.js loads in Set Builder")
# a name with an ID opens that artist's page directly
pg.goto(f"http://localhost:8765/?from=sb&artist=Zzyzx%20Band&id={A}"); pg.wait_for_timeout(1500)
t.ok(pg.locator("#chosen h2").inner_text() == "Zzyzx Band" and "artist=" not in pg.url, "?artist= with an ID opens the page", pg.url)
b = pg.locator("#chosen button", has_text="Watch list")
t.ok(b.count() == 1 and pg.locator("button", has_text="Save artist").count() == 0, "＋ Watch list stands where Save artist did")
b.click(); pg.wait_for_timeout(300)
t.ok("On watch list" in b.inner_text() and b.is_disabled(), "it says it's on the list", b.inner_text())
t.ok(pg.evaluate("JSON.parse(localStorage.getItem('ms.saveq'))[0].mbid") == A, "and the artist is still saved, as before")
# an album track with no linked song can be kept
pg.evaluate("localStorage.setItem('ms.sheet', JSON.stringify('https://script.google.com/macros/s/x/exec'))")
sent = []
def script(route):
    r = route.request
    if r.method == "POST": sent.append(r.post_data_json); return route.fulfill(json={"ok": True})
    route.fulfill(json={"ok": True, "songs": [], "tables": {}, "features": ["sets"]})
pg.route("https://script.google.com/**", script)
pg.goto(f"http://localhost:8765/?artist=Zzyzx%20Band&id={A}"); pg.wait_for_timeout(1500)
pg.evaluate(f"window.dispatchEvent(new CustomEvent('search:chosen', {{ detail:{{ type:'album', id:'{G}', name:'Demo album', fresh:true }} }}))"); pg.wait_for_timeout(4000)
kt = pg.locator(".srow .kt")
t.ok(kt.count() == 1, "the unlinked track has a ＋", pg.locator("#chosen").inner_text()[:300])
if kt.count():
    kt.click(); pg.wait_for_timeout(3500)
    songs = [s for p in sent for s in p.get("songs", [])]
    t.ok(songs and songs[0]["title"] == "Unlinked Tune" and songs[0]["writers"] == "" and songs[0]["mbid"] == R, "sent with its title, no writers, the recording's ID", songs)
# the song list: exact name opens the page, a typo still finds the artist
pg.goto("http://localhost:8765/"); pg.wait_for_timeout(500); pg.locator("#dlbtns button", has_text="Download").click(); pg.wait_for_selector("#fall", state="visible", timeout=60000); pg.wait_for_timeout(2000)
pg.locator("#q").fill("alice coopre"); pg.wait_for_timeout(1500)
t.ok("Alice Cooper" in pg.locator("#dd li b").all_inner_texts(), "typo: Alice Cooper is offered", pg.locator("#dd li b").all_inner_texts())
# two artists share this name (the man and the band): both are shown to pick from
pg.goto("http://localhost:8765/?artist=Alice%20Cooper"); pg.wait_for_selector("#dd li", timeout=30000)
t.ok(pg.locator("#dd li b").all_inner_texts()[:2] == ["Alice Cooper", "Alice Cooper"], "a shared name shows both", pg.locator("#dd li b").all_inner_texts())
pg.goto("http://localhost:8765/?artist=Dick%20Wagner"); pg.wait_for_timeout(8000)
t.ok(pg.locator("#chosen h2").count() == 1 or pg.locator("#dd li b").count() > 1, "another known name opens or offers", pg.locator("#chosen").inner_text()[:80])
pg.goto("http://localhost:8765/?artist=Townes%20Van%20Zandt"); pg.wait_for_selector("#chosen h2", timeout=30000)
t.ok(pg.locator("#chosen h2").inner_text() == "Townes Van Zandt", "a name only one artist has opens its page, no tap needed")
t.ok(pg.locator("#chosen button", has_text="Watch list").count() == 1, "song-list artist pages have the button too")
# Set Builder takes the names in
pg.goto("http://localhost:8765/setlist/?wt"); pg.wait_for_timeout(500)
w = t.db().get("Watch", [])
t.ok([r["Name"] for r in w] == ["Zzyzx Band"] and w[0]["MusicBrainz ID"] == A, "the name is on the Artists list with its ID", w)
# Song details: writers are links
pg.evaluate("db => { localStorage.removeItem('ms.sheet'); localStorage.setItem('sb.db', JSON.stringify(db)); localStorage.setItem('sb.view', JSON.stringify({v:'song', key:'e0', from:{v:'library'}})); }", db); pg.reload(); pg.wait_for_timeout(600)
a = pg.locator("#app a", has_text="Alice Cooper")
t.ok(a.count() == 1 and "artist=Alice%20Cooper" in (a.get_attribute("href") if a.count() else ""), "the writer on Song details links to Finder")
t.done()

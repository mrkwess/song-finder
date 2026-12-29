# Song details behind ?wt (Dec 16 evening, release 49): a magnifier beside Recording and Lyrics opens that search in a new tab (YouTube, Genius);
# no Chart search; no "Search YouTube · Search lyrics" line; Chart label is just "Chart"; text boxes can't be dragged and grow to fit their text.
from harness import T, seed_db
db = seed_db(); db["songs"][0].update({"mbid": "mb1", "title": "Alpha", "writers": "A. Writer"})
long = "\n".join(f"line {i}" for i in range(40))
db["Details"][0].update({"Lyrics": long, "Chart": "E | A"})
t = T(path="/setlist/?wt", view={"v": "song", "key": "e0"}, db=db); pg = t.pg
pg.wait_for_timeout(300)
yt = pg.locator('a.sicon[aria-label="Search YouTube"]'); ly = pg.locator('a.sicon[aria-label="Search lyrics"]')
t.ok(yt.count() == 1 and ly.count() == 1 and pg.locator("a.sicon").count() == 2, "two magnifiers: Recording and Lyrics, none for Chart")
t.ok("youtube.com/results?search_query=Alpha" in yt.get_attribute("href") and "genius.com/search?q=Alpha" in ly.get_attribute("href") and yt.get_attribute("target") == "_blank", "they open YouTube and Genius searches in a new tab")
t.ok(pg.locator('.lrow:has(svg[data-icon="recording"]) a.sicon').count() == 1 and pg.locator('.lrow:has(svg[data-icon="lyrics"]) a.sicon').count() == 1, "each sits beside its own label")
t.ok(pg.locator("a:text-is('Search YouTube'), a:text-is('Search lyrics')").count() == 0 and pg.locator("a[href='../']").count() == 1, "the old text line is gone; the app's own Finder link (page chrome) stays")
t.ok("form and changes" not in pg.locator("main").inner_text(), "Chart label has no extra wording")
b = t.center("a.sicon"); bb = yt.bounding_box(); t.ok(bb["width"] >= 36 and bb["height"] >= 28, "tap target is big enough", bb)
# text boxes
lyr = pg.locator("textarea").nth(1); cht = pg.locator("textarea").nth(0)
t.ok(lyr.evaluate("e => getComputedStyle(e).resize") == "none" and cht.evaluate("e => getComputedStyle(e).resize") == "none", "no drag handle")
t.ok(cht.evaluate("e => e.offsetHeight") == 160, "a short chart keeps the starting height (spacing unchanged)", cht.evaluate("e => e.offsetHeight"))
t.ok(lyr.evaluate("e => e.offsetHeight >= e.scrollHeight") and lyr.evaluate("e => e.offsetHeight") > 400, "long lyrics: the box is as tall as its text, no inner scroll", lyr.evaluate("e => [e.offsetHeight, e.scrollHeight]"))
lyr.fill(long + "\n" + long); lyr.dispatch_event("input"); pg.wait_for_timeout(100)
t.ok(lyr.evaluate("e => e.offsetHeight >= e.scrollHeight") and lyr.evaluate("e => e.offsetHeight") > 800, "typing more grows it", lyr.evaluate("e => [e.offsetHeight, e.scrollHeight]"))
lyr.fill("short"); lyr.dispatch_event("input"); pg.wait_for_timeout(100)
t.ok(lyr.evaluate("e => e.offsetHeight") == 160, "deleting text shrinks it back to the starting height")
# without ?wt nothing changes
pg.goto("http://localhost:8765/setlist/?classic"); pg.evaluate("localStorage.setItem('sb.view', JSON.stringify({v:'song', key:'e0'}))"); pg.reload(); pg.wait_for_timeout(400)
t.ok(pg.locator("a.sicon").count() == 0 and pg.locator("a:text-is('Search YouTube')").count() == 1 and pg.locator("textarea").first.evaluate("e => getComputedStyle(e).resize") != "none", "without ?wt: old links and resizable boxes stay")
t.ok(not t.errs, "no page errors", t.errs)
t.done()

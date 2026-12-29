# Chart / lyrics / recording behind ?wt (Dec 15 evening): no C L R D while building; the details page names each icon once; one Recording.
from harness import T, seed_db
db = seed_db(); db["Details"][0].update({"Recording": "https://youtu.be/abc123", "Demo": "https://drive.google.com/demo1", "Lyrics": "La la", "Chart": "E | A"})
t = T(path="/setlist/?wt", view={"v": "library"}, db=db); pg = t.pg
t.ok(pg.locator("main .row").count() == 6 and pg.locator("main .dots").count() == 0, "Song List rows: no C L R D")
pg.goto("http://localhost:8765/setlist/?wt"); pg.evaluate("localStorage.setItem('sb.view', JSON.stringify({v:'song', key:'e0'}))"); pg.reload(); pg.wait_for_timeout(400)
lab = lambda icon: pg.locator(f'.reslab:has(svg[data-icon="{icon}"])')
t.ok(lab("chart").count() == 1 and "Chart" in lab("chart").inner_text() and lab("lyrics").count() == 1 and "Lyrics" in lab("lyrics").inner_text(), "details: the chart and lyrics icons sit beside their words")
t.ok(lab("chart").locator("span").first.evaluate("e => getComputedStyle(e).color") != lab("lyrics").locator("span").first.evaluate("e => getComputedStyle(e).color"), "each in its own colour")
t.ok(pg.locator('input[inputmode=url]').count() == 1 and lab("recording").count() == 1, "one Recording field (Demo folded in)")
t.ok(pg.locator('a[href="https://youtu.be/abc123"]').count() == 1 and pg.locator('a[href="https://drive.google.com/demo1"]').count() == 1, "the recording is a full link; a different Demo link still shows, marked as from the Demo column")
pg.fill('input[inputmode=url]', "https://youtu.be/xyz"); pg.locator('input[inputmode=url]').dispatch_event("change"); pg.wait_for_timeout(200)
t.ok(next(d for d in t.db()["Details"] if d["Entry ID"] == "e0")["Recording"] == "https://youtu.be/xyz", "editing it saves to the Recording column")
# Stage: lyrics and chart icons only, only when the song has them; a tap opens it
pg.evaluate("localStorage.setItem('sb.view', JSON.stringify({v:'stage', id:'sh-a'}))"); pg.reload(); pg.wait_for_timeout(400)
icons = pg.evaluate("[...document.querySelectorAll('main .slot, main .row')].filter(r => r.querySelector('b')).map(r => [r.querySelector('b').textContent, [...r.querySelectorAll('.sresb svg')].map(s => s.dataset.icon)])")
alpha = next((i for n, i in icons if n == "Alpha"), None); bravo = next((i for n, i in icons if n == "Bravo"), None)
t.ok(alpha == ["lyrics", "chart"] and bravo == [] and pg.locator("main .dots").count() == 0, "Stage: Alpha shows lyrics and chart; Bravo (none) shows nothing; no C L R D", icons)
pg.locator('main .sresb[aria-label="Lyrics"]').first.click(); pg.wait_for_timeout(200)
t.ok("La la" in pg.locator("#dlg").inner_text(), "tapping the lyrics icon opens the lyrics")
pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
pg.goto("http://localhost:8765/setlist/?classic"); pg.evaluate("localStorage.setItem('sb.view', JSON.stringify({v:'library'}))"); pg.reload(); pg.wait_for_timeout(400)
t.ok(pg.locator("main .dots").count() == 6, "without ?wt the circles stay")
t.done()

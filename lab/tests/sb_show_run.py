"""Show run keeps its place by song (release 101): the set is reordered during a run, the current song stays current."""
from harness import T, seed_db
db = seed_db()
db["Slots"] = [{"Show ID":"sh-a", "Set":"1", "Pos":str(n), "Entry ID":e} for n, e in ((1, "e1"), (2, "e0"), (3, "e2"))]
# Alpha was started when it was first; it has since moved to second
db["Runs"] = [{"Run ID":"r1", "Show ID":"sh-a", "Set":"1", "Pos":"1", "Entry ID":"e0", "Event":"song", "Time":"2026-12-29T20:00:00Z"}]
t = T(view={"v":"stage", "id":"sh-a", "set":1}, db=db); pg = t.pg
pg.evaluate("localStorage.setItem('sb.run.sh-a', JSON.stringify({ id:'r1' }))"); pg.reload(); pg.wait_for_timeout(500)
t.ok(pg.inner_text(".stg-now") == "Alpha", "the song being played is still current", pg.inner_text(".stg-now"))
t.ok(pg.inner_text(".stg-btns .go") == "Next: Charlie", "Next is the song after it", pg.inner_text(".stg-btns .go"))
t.done()

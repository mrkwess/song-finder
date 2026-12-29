# Release 96: Setup says why a slot count stopped (songs in the way), its help names what's really there, and an empty slot
# on the Work Bench shows its flow target. All three were lost or stale when the old set cards went.
from harness import T, seed_db
db = seed_db(); db["Slots"][2].update({"Tempo target": "slow", "Energy target": "3"})
t = T(path="/setlist/", view={"v": "show", "id": "sh-a"}, db=db); pg = t.pg
rows = lambda: pg.evaluate("[...document.querySelectorAll('#wt [data-setbox=\"1\"] .wrow')].map(r => r.innerText.replace(/\\n/g, ' / '))")
t.ok("Empty slot / slow · E3" in rows()[2], "an empty slot shows its flow target", rows())
t.ok("E3" not in rows()[0], "a song's row doesn't", rows()[0])
pg.click('button[aria-label="Setup"]'); pg.wait_for_timeout(300)
t.ok("Fit suggestion" not in pg.inner_text("#dlg") and "“fits” beside Slots" in pg.inner_text("#dlg"), "Setup's help points at what's there")
note = pg.locator("#dlg [data-slotnote]")
t.ok(note.count() == 0, "no slot message to start with")
roll = pg.locator('#dlg [data-setrow="1"] [aria-label="Number of slots in Set 1"]').first
set_ = lambda n: (pg.evaluate("n => { setSlots('sh-a', 1, n, 'x'); setupDlg('sh-a'); }", n), pg.wait_for_timeout(200))
set_(1)
t.ok(note.count() == 1 and "can't go below 2 slots" in note.inner_text(), "below the songs in it: says why it stopped", note.all_inner_texts())
t.ok(pg.evaluate("slotsOf('sh-a', 1).length") == 2, "and no song was dropped")
set_(4); t.ok(note.count() == 0, "the message goes at the next change")
# by hand, through the real wheel
roll.scroll_into_view_if_needed(); roll.focus()
for _ in range(3): pg.keyboard.press("ArrowDown"); pg.wait_for_timeout(60)
pg.wait_for_timeout(1200)
t.ok(note.count() == 1, "the same through the Slots wheel", (note.all_inner_texts(), pg.evaluate("slotsOf('sh-a', 1).length")))
t.done()

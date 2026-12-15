# Set names (worktable port step 2, Dec 15): a set's name stays with it when sets move; its place shows as a circled number.
from harness import T
t = T(view={"v": "show", "id": "sh-a"}, boxes={"sets": True, "stage": True}); pg = t.pg
B = lambda k: f'[data-box-scope="show:sh-a"][data-box="{k}"]'
rows = lambda: sorted([x for x in t.db()["Sets"] if x["Show ID"] == "sh-a"], key=lambda x: int(x["Set"]))
head = lambda no: pg.locator(B(f"set:{no}") + " .boxt b").inner_text().replace("\xa0", " ")
t.ok(pg.locator('[data-setbox="1"]').evaluate("b => b.classList.contains('tile') && b.dataset.box === 'set:1'"), "a set is still a tile box (a name change once commented out the rest of its options)")
t.ok(head(1) == "1Set 1", "an unnamed set shows its place in a circle and 'Set n'", head(1))
pg.click(B("set:1") + " .boxm"); pg.click('.boxpop >> text="Rename…"'); pg.wait_for_timeout(120)
pg.fill('#dlg input[aria-label="Set name"]', "Opener"); pg.keyboard.press("Enter"); pg.wait_for_timeout(250)
t.ok(rows()[0].get("Name") == "Opener" and head(1) == "1Opener", "⋯ → Rename… writes Name to the Sets tab and the tile shows it", (rows()[0], head(1)))
t.undo(); t.ok(not rows()[0].get("Name") and head(1) == "1Set 1", "Undo takes the name back", rows()[0])
pg.click(B("set:1") + " .boxm"); pg.click('.boxpop >> text="Rename…"'); pg.fill('#dlg input[aria-label="Set name"]', "Opener"); pg.click('#dlg >> text=Save'); pg.wait_for_timeout(250)
pg.click(B("sets") + " .boxm"); pg.click('.boxpop >> text="Add a set"'); pg.wait_for_timeout(250)
t.ok([r.get("Name") for r in rows()] == ["Opener", "Set 2"], "a new set is named by its place ('Set 2'), or the next free number", [r.get("Name") for r in rows()])
pg.click(B("sets") + " .boxm"); pg.click('.boxpop >> text="Add a set"'); pg.wait_for_timeout(250)
pg.evaluate("moveSets('sh-a', [3], -1)"); pg.wait_for_timeout(250)    # the Select sets bar's Move up, called directly
t.ok([(r["Set"], r.get("Name")) for r in rows()] == [("1", "Opener"), ("2", "Set 3"), ("3", "Set 2")] or [(str(r["Set"]), r.get("Name")) for r in rows()] == [("1", "Opener"), ("2", "Set 3"), ("3", "Set 2")],
     "moving a set keeps its name: Set 3 moved up is now second and still 'Set 3'", [(r["Set"], r.get("Name")) for r in rows()])
t.ok(head(2) == "2Set 3" and head(3) == "3Set 2", "the circle shows the place, the name stays", (head(2), head(3)))
txt = pg.locator(B("stage") if pg.locator(B("stage")).count() else "body").inner_text()
pg.evaluate("go({ v:'stage', id:'sh-a' })"); pg.wait_for_timeout(250)
tabs = pg.evaluate("[...document.querySelectorAll('.seg button')].map(b => b.textContent)")
t.ok(tabs == ["1Opener", "2Set 3", "3Set 2"], "the Stage screen's tabs show place and name", tabs)
pg.evaluate("go({ v:'show', id:'sh-a' })"); pg.wait_for_timeout(250)
pg.click('button[aria-label="Setup"]'); pg.wait_for_timeout(200)
t.ok("Opener" in pg.locator("#dlg .setstab").inner_text(), "Setup lists sets by name")
pg.keyboard.press("Escape"); pg.wait_for_timeout(150)
staged = pg.locator('[data-drag="stage"] .setmark').all_inner_texts()
t.ok(any("Opener, #" in x for x in staged), "a staged song in a set is marked with the set's name", staged)
t.done()

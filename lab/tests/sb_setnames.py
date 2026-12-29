# Set names (worktable port step 2, Dec 15): a set's name stays with it when sets move; its place shows as a circled number.
from harness import T
t = T(view={"v": "show", "id": "sh-a"}, boxes={"sets": True, "stage": True}); pg = t.pg
B = lambda k: f'[data-box-scope="show:sh-a"][data-box="{k}"]'
rows = lambda: sorted([x for x in t.db()["Sets"] if x["Show ID"] == "sh-a"], key=lambda x: int(x["Set"]))
head = lambda no: pg.evaluate("n => { WTH.show('right', 'set:' + n); return document.querySelector(`#wt [data-setbox=\"${n}\"] .boxt b`).textContent; }", no).replace("\xa0", " ")
def rename(name):   # hold the column's title and let go: it becomes a text box there
    b = pg.locator('#wt [data-setbox="1"] > .boxh .boxt').bounding_box(); t.touch("touchStart", b["x"] + 20, b["y"] + b["height"] / 2); pg.wait_for_timeout(450); t.touch("touchEnd"); pg.wait_for_timeout(300)
    pg.fill("#wt .inplace", name)
t.ok(pg.locator('[data-setbox="1"]').evaluate("b => b.classList.contains('column') && b.dataset.box === 'set:1'"), "a set is a column box (a name change once commented out the rest of its options)")
t.ok(head(1) == "1Set 1", "an unnamed set shows its place in a circle and 'Set n'", head(1))
rename("Opener"); pg.keyboard.press("Enter"); pg.wait_for_timeout(250)
t.ok(rows()[0].get("Name") == "Opener" and head(1) == "1Opener", "hold its title → rename writes Name to the Sets tab and the column shows it", (rows()[0], head(1)))
t.undo(); t.ok(not rows()[0].get("Name") and head(1) == "1Set 1", "Undo takes the name back", rows()[0])
rename("Opener"); pg.evaluate("document.activeElement.blur()"); pg.wait_for_timeout(250)
pg.click("#wt .laytab.add"); pg.wait_for_timeout(250)
t.ok([r.get("Name") for r in rows()] == ["Opener", "Set 2"], "a new set is named by its place ('Set 2'), or the next free number", [r.get("Name") for r in rows()])
pg.click("#wt .laytab.add"); pg.wait_for_timeout(250)
pg.evaluate("renumberSets('sh-a', [1, 3, 2], 'moved')"); pg.wait_for_timeout(250)    # what dragging its tab does (the drag itself: sb_folders_wt.py)
t.ok([(r["Set"], r.get("Name")) for r in rows()] == [("1", "Opener"), ("2", "Set 3"), ("3", "Set 2")] or [(str(r["Set"]), r.get("Name")) for r in rows()] == [("1", "Opener"), ("2", "Set 3"), ("3", "Set 2")],
     "moving a set keeps its name: Set 3 moved up is now second and still 'Set 3'", [(r["Set"], r.get("Name")) for r in rows()])
t.ok(head(2) == "2Set 3" and head(3) == "3Set 2", "the circle shows the place, the name stays", (head(2), head(3)))
txt = pg.locator(B("stage") if pg.locator(B("stage")).count() else "body").inner_text()
pg.evaluate("go({ v:'stage', id:'sh-a' })"); pg.wait_for_timeout(250)
tabs = pg.evaluate("[...document.querySelectorAll('.seg:not(.modeseg) button')].map(b => b.textContent)")
t.ok(tabs == ["1Opener", "2Set 3", "3Set 2"], "the Stage screen's tabs show place and name", tabs)
pg.evaluate("go({ v:'show', id:'sh-a' })"); pg.wait_for_timeout(250)
pg.click('button[aria-label="Setup"]'); pg.wait_for_timeout(200)
t.ok("Opener" in [i.input_value() for i in pg.locator("#dlg .setstab .sname input").all()], "Setup lists sets by name")
pg.keyboard.press("Escape"); pg.wait_for_timeout(150)
staged = pg.locator('[data-drag="stage"] .setmark').all_inner_texts()
t.ok(any("Opener, #" in x for x in staged), "a staged song in a set is marked with the set's name", staged)
t.done()

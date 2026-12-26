# Back folder tabs show the set's own number, which travels with it (?wt&folders, Dec 25); a renamed set shows two letters.
from harness import T, seed_db
db = seed_db()
db["Sets"][0]["Name"] = ""
for no in ("2", "3", "4"):
    db["Sets"].append({"Show ID": "sh-a", "Set": no, "Name": "", "Target (min)": "20", "Flex (min)": "0"})
    db["Slots"].append({"Show ID": "sh-a", "Set": no, "Pos": "1", "Entry ID": ""})
t = T(path="/setlist/?wt&folders", view={"v": "show", "id": "sh-a"}, db=db); pg = t.pg
labels = lambda: pg.evaluate("[...document.querySelectorAll('#wt .laytab[data-pane^=\"set:\"] .laysh')].map(n => n.textContent)")
t.ok(labels() == ["1", "2", "3", "4"], "untouched sets read in order", labels())
pg.evaluate("renumberSets('sh-a', [2, 1, 3, 4], 'moved')"); pg.wait_for_timeout(400)
t.ok(labels() == ["2", "1", "3", "4"], "a moved set keeps its number on its tab", labels())
t.undo(); t.ok(labels() == ["1", "2", "3", "4"], "Undo puts the numbers back", labels())
pg.evaluate("saveSetName('sh-a', 3, 'Encore')"); pg.wait_for_timeout(400)
t.ok(labels() == ["1", "2", "En", "4"], "a renamed set shows its first two letters", labels())
t.done()

# After sets move, messages name a set by its own name, not its place (?wt&folders, Dec 26).
from harness import T, seed_db
db = seed_db(); db["Sets"][0]["Name"] = ""
db["Sets"].append({"Show ID": "sh-a", "Set": "2", "Name": "", "Target (min)": "20", "Flex (min)": "0"})
db["Slots"].append({"Show ID": "sh-a", "Set": "2", "Pos": "1", "Entry ID": ""})
t = T(path="/setlist/?wt&folders", view={"v": "show", "id": "sh-a"}, db=db); pg = t.pg
pg.evaluate("renumberSets('sh-a', [2, 1], 'moved')"); pg.wait_for_timeout(400)
text = lambda: pg.evaluate("document.body.textContent + [...document.querySelectorAll('[aria-label]')].map(n => n.getAttribute('aria-label')).join('|')")
def says(run, want, wrong, name):
    pg.evaluate(run); pg.wait_for_timeout(500); s = text()
    t.ok(want in s and wrong not in s, name, (want in s, wrong in s))
says("place('sh-a', 1, null, 'e1')", "into Set 2", "into Set 1", "adding a song names the set it went into")
t.done()

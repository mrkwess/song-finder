# Select mode's action bar (release 58 on), behind ?wt, phone. Grows a step at a time. Pool e0..e5; Set 1: e0, e1, empty; Set 2: e2, e3.
from harness import T, seed_db
db = seed_db(); db["Sets"].append({"Show ID": "sh-a", "Set": "2", "Target (min)": "20", "Flex (min)": "0"})
db["Slots"] += [{"Show ID": "sh-a", "Set": "2", "Pos": "1", "Entry ID": "e2"}, {"Show ID": "sh-a", "Set": "2", "Pos": "2", "Entry ID": "e3"}]
t = T(path="/setlist/?wt", view={"v": "show", "id": "sh-a"}, db=db); pg = t.pg
def rows(n, sh="sh-a"): return ",".join((s["Entry ID"] or "_") for s in sorted([s for s in t.db()["Slots"] if s["Show ID"] == sh and str(s["Set"]) == str(n)], key=lambda s: float(s["Pos"] or 0)))
def wait(): pg.wait_for_timeout(350)
def pick(*keys):
    if not pg.evaluate("WSEL.on"): pg.locator(".wselb").tap(); wait()
    for k in keys: pg.evaluate("k => WSEL.toggle(k)", k)
    wait()
bar = pg.locator("#wselbar")
def act(label):
    b = bar.locator("button", has_text=label)
    if not b.count() or not b.is_visible(): return False
    b.tap(); wait(); return True
def item(label):
    r = pg.locator("dialog[open] .row", has_text=label)
    if not r.count(): return False
    r.first.click(force=True); wait(); return True
def close():
    if pg.locator("dialog[open]").count(): pg.evaluate("closeDlg()"); wait()

# Move to
pg.locator(".wselb").tap(); wait()
t.ok(bar.count() == 1 and not bar.is_visible(), "no bar before anything is picked")
pick("e4", "e0")
t.ok(bar.count() == 1 and bar.is_visible() and "Move to" in bar.inner_text(), "a pick brings the bar")
if bar.is_visible():
    a, s = bar.bounding_box(), pg.locator("#status").bounding_box(); low = max(pg.locator("#wt .boxb").nth(i).bounding_box()["y"] + pg.locator("#wt .boxb").nth(i).bounding_box()["height"] for i in range(2))
    t.ok(a["y"] + a["height"] <= s["y"] + 1 and low <= a["y"] + 1, "the bar sits above the status line and covers no list", (low, a, s["y"]))
act("Move to")
heads = pg.locator("dialog[open] .row b").all_inner_texts()
t.ok(heads[:2] == ["Set 1 · 11:30", "Set 2 · 7:00"], "each set shows its time", heads)
item("Set 2")
t.ok(rows(2) == "e2,e3,e4,e0" and rows(1) == "_,e1,_", "Move to a set: tick order, the source slot stays as a hole", (rows(1), rows(2)))
t.ok(pg.evaluate("WSEL.on && WSEL.count === 0") and not bar.is_visible(), "picks cleared, mode stays, bar gone")
t.undo(); t.ok(rows(2) == "e2,e3" and rows(1) == "e0,e1,_", "Undo puts it back", (rows(1), rows(2)))
pick("e5", "e2"); act("Move to"); item("Set 1")
t.ok(rows(1) == "e0,e1,e5,e2" and rows(2) == "_,e3", "empty slot first, then a new one", (rows(1), rows(2)))
t.undo()
pick("e2", "e3"); act("Move to")
row = pg.locator("dialog[open] .row", has_text="Set 2")
t.ok(row.count() == 1 and row.get_attribute("aria-disabled") == "true" and "already all here" in row.inner_text(), "a set holding every pick is greyed")
item("Set 2"); t.ok(pg.locator("dialog[open]").count() == 1 and pg.evaluate("WSEL.count") == 2, "and does nothing")
close(); pick("e2", "e3")   # untick
pick("e3", "e0", "e4"); act("Move to"); item("New set")
t.ok(rows(3) == "e3,e0,e4" and rows(1) == "_,e1,_" and rows(2) == "e2,_", "New set: one slot per pick, tick order, holes left behind", (rows(1), rows(2), rows(3)))
st = [s for s in t.db()["Sets"] if s["Show ID"] == "sh-a" and str(s["Set"]) == "3"]
t.ok(st and str(st[0]["Target (min)"]) == "45" and st[0]["Name"] == "Set 3", "it is Set 3, 45 min", st)
t.undo(); t.ok(rows(3) == "" and rows(1) == "e0,e1,_" and len([s for s in t.db()["Sets"] if s["Show ID"] == "sh-a"]) == 2, "Undo removes the new set")
# Remove
def cant(label):
    r = pg.locator("dialog[open] .row", has_text=label)
    return r.count() == 1 and r.get_attribute("aria-disabled") == "true"
pick("e4", "e5"); act("Remove")
t.ok(cant("Back to the shortlist") and pg.locator("dialog[open] .row", has_text="Out of show").count() == 1, "none in a set: Back to Shortlist is greyed")
close(); pick("e4", "e5")
pick("e0", "e2", "e4"); act("Remove"); item("Back to the shortlist")
t.ok(rows(1) == "_,e1,_" and rows(2) == "_,e3" and all(k in rows(0) for k in ("e0", "e2", "e4")), "Back to Shortlist: out of their sets, holes stay, kept in the Shortlist", (rows(0), rows(1), rows(2)))
t.ok(pg.evaluate("WSEL.on && WSEL.count === 0") and not bar.is_visible(), "picks cleared after Remove")
t.undo(); t.ok(rows(1) == "e0,e1,_" and rows(2) == "e2,e3", "Undo puts them back", (rows(1), rows(2)))
pick("e0", "e4"); t.answer = False; t.dialogs.clear(); act("Remove"); item("Out of show")
t.ok(len(t.dialogs) == 1 and "Alpha is in Set 1, #1" in t.dialogs[0] and rows(1) == "e0,e1,_" and pg.evaluate("WSEL.count") == 2, "Out of show warns for a placed song; Cancel changes nothing and keeps the picks", (t.dialogs, rows(1)))
t.answer = True; act("Remove"); item("Out of show")
t.ok(rows(1) == "_,e1,_" and "e0" not in rows(0) and "e4" not in rows(0) and pg.evaluate("WSEL.count") == 0, "OK takes them out of the show", (rows(0), rows(1)))
t.undo(); t.ok(rows(1) == "e0,e1,_" and "e4" in rows(0), "Undo brings them back", (rows(0), rows(1)))

# Add to
pick("e4", "e0"); act("Add to")
names = pg.locator("dialog[open] .row b").all_inner_texts()
t.ok(sorted(names) == ["Empty gig", "Wedding"], "Add to lists the other shows, not this one", names)
item("Wedding")
t.ok(rows(0, "sh-c") == "e4,e0" and rows(1) == "e0,e1,_" and "e4" in rows(0) and pg.evaluate("view.id") == "sh-a", "a copy onto that show's shortlist, in tick order; this show keeps them and stays on screen", (rows(0, "sh-c"), rows(0), rows(1)))
t.ok(pg.evaluate("WSEL.on && WSEL.count === 0"), "picks cleared after Add to")
t.undo(); t.ok(rows(0, "sh-c") == "", "Undo takes them off the other show", rows(0, "sh-c"))
pick("e4"); act("Add to"); item("Wedding"); pick("e4", "e5"); act("Add to")
w = pg.locator("dialog[open] .row", has_text="Wedding")
t.ok(w.count() == 1 and "1 of these already there" in w.inner_text(), "says how many are already there", w.count())
item("Wedding"); t.ok(rows(0, "sh-c") == "e4,e5", "and doesn't add one twice", rows(0, "sh-c"))
pick("e4", "e5"); act("Add to")
t.ok(cant("Wedding") and "already all there" in pg.locator("dialog[open] .row", has_text="Wedding").inner_text(), "a show holding every pick is greyed")
close(); pick("e4", "e5")

pick("e4"); pg.locator(".wselb").tap(); wait(); t.ok(not bar.is_visible(), "Done takes the bar away")
pick("e4"); pg.evaluate("go({ v:'home' })"); wait(); t.ok(not bar.is_visible(), "leaving the show takes the bar away")
pg.evaluate("go({ v:'show', id:'sh-a' })"); wait()
t.done()

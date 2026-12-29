# Release 80 (?wt, ?wt&folders): swipe a set's tab or header up = delete (a set with songs asks first), one Undo; the column never stays empty.
from harness import T, seed_db
def db():
    d = seed_db()
    d["Sets"][0]["Name"] = "Set 1"
    for no in ("2", "3"):
        d["Sets"].append({"Show ID": "sh-a", "Set": no, "Name": "Set " + no, "Target (min)": "20", "Flex (min)": "0"})
        d["Slots"].append({"Show ID": "sh-a", "Set": no, "Pos": "1", "Entry ID": ""})
    return d
for q in ("?wt&folders", "?wt"):
    t = T(path="/setlist/" + (q or "?classic"), view={"v": "show", "id": "sh-a"}, db=db()); pg = t.pg
    print("--", q)
    names = lambda: [s["Name"] for s in sorted((x for x in t.db()["Sets"] if x["Show ID"] == "sh-a"), key=lambda x: int(x["Set"]))]
    sides = lambda: pg.evaluate("[...document.querySelectorAll('#wt .laycols > [data-side]')].map(c => c.dataset.key)")
    placed = lambda: sorted(x["Entry ID"] for x in t.db()["Slots"] if str(x["Set"]) == "1" and x["Entry ID"])
    tab = lambda k: f'#wt .laytab[data-pane="{k}"]'
    head = lambda side: f'#wt .laycols > [data-side="{side}"] > .boxh'
    def flick(sel, dx, dy, during=None):
        b = pg.locator(sel).first.bounding_box(); x, y = b["x"] + b["width"] / 2, b["y"] + b["height"] / 2
        t.touch("touchStart", x, y)
        for i in range(1, 7): t.touch("touchMove", x + dx * i / 6, y + dy * i / 6); pg.wait_for_timeout(16)
        got = pg.evaluate(during) if during else None
        t.touch("touchEnd"); pg.wait_for_timeout(350); return got
    ALL = ["Set 1", "Set 2", "Set 3"]
    t.ok(sides() == ["stage", "set:1"], "starts on Shortlist and Set 1", sides())
    flick(head("right"), 0, -25); t.ok(names() == ALL, "a 25px nudge deletes nothing", names())
    moved = pg.evaluate("document.querySelector('#wt .laycols > [data-side=right]').style.transform")
    t.ok(moved == "", "and the column is back in place", moved)
    t.answer = False; flick(head("right"), 0, -70); t.ok(names() == ALL and len(t.dialogs) == 1, "a set with songs asks first; Cancel keeps it", (names(), t.dialogs))
    t.answer = True; t.dialogs.clear()
    moved = flick(head("right"), 4, -70, "document.querySelector('#wt .laycols > [data-side=right]').style.transform")
    t.ok("translateY(-" in (moved or ""), "the column follows the thumb", moved)
    t.ok(names() == ["Set 2", "Set 3"], "a flick up on the header deletes a set that has songs", names())
    t.ok(len(t.dialogs) == 1 and "2 songs" in t.dialogs[0], "after OK, the confirm having counted its songs", t.dialogs)
    t.ok(sides() == ["stage", "set:1"], "the next set comes forward", sides())
    t.undo(); t.ok(names() == ALL and placed() == ["e0", "e1"] and sides() == ["stage", "set:1"], "Undo brings back the set, its songs and the view", (names(), placed(), sides()))
    flick(tab("set:1"), 0, -70); t.ok(names() == ["Set 2", "Set 3"], "a flick up on the front tab", names()); t.undo()
    flick(tab("set:2"), 0, -70); t.ok(names() == ["Set 1", "Set 3"] and sides() == ["stage", "set:1"], "a flick up on a back tab; the front stays", (names(), sides())); t.undo()
    pg.locator(tab("set:3")).click(); pg.wait_for_timeout(300)
    flick(head("right"), 0, -70); t.ok(names() == ["Set 1", "Set 2"] and sides() == ["stage", "set:2"], "deleting the last set brings the one before forward", (names(), sides())); t.undo()
    for sel in (head("left"), tab("stage")):
        flick(sel, 0, -80); t.ok(names() == ALL and sides()[0] == "stage", "the Shortlist can't be swiped away", sel)
    pg.locator(tab("set:1")).click(); pg.wait_for_timeout(300)
    flick(head("right"), -110, 4); t.ok(sides() == ["stage", "set:2"] and names() == ALL, "sideways on the header still turns sets", sides())
    pg.evaluate("WTH.show('left', 'set:1')"); pg.wait_for_timeout(300)
    flick(head("left"), 0, -70); t.ok(names() == ["Set 2", "Set 3"] and sides()[0] == "stage" and len(sides()) == 2, "a set on the left goes; the Shortlist takes its place", (names(), sides())); t.undo()
    t.ok(sides() == ["set:1", "set:2"], "Undo puts it back on the left", sides())
    pg.evaluate("deleteSets('sh-a', [1, 2, 3])"); pg.wait_for_timeout(400)
    t.ok(names() == [] and sides() == ["stage"], "with no sets left, only the Shortlist", (names(), sides())); t.undo()
    t.ok(names() == ALL, "Undo brings all three back", names())
    t.done() if q == "?wt" else None
    if q != "?wt":
        t.ok(t.screen_ok() and not t.errs, "no page errors", "|".join(t.errs)); t.b.close(); t.p.stop()
        if t.fails: raise SystemExit(1)

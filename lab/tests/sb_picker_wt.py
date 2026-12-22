"""Work Bench port step 3 (behind ?wt): the ＋ in each column header and the one song picker; hold-to-rename; Setup's name boxes and "fits n"."""
from harness import *

db = seed_db()
db["songs"] += [{"id": f"m{i}", "title": t, "writers": "", "mbid": "", "key": f"m{i}"} for i, t in enumerate(["River", "Shift"])]
t = T("/setlist/?wt", view={"v": "show", "id": "sh-a"}, db=db); pg = t.pg
PLUS = '#wt .laycols > [data-side="%s"] > .boxh .boxadd'
slots = lambda s: [x["Entry ID"] for x in sorted((x for x in t.db()["Slots"] if x["Show ID"] == "sh-a" and str(x["Set"]) == str(s)), key=lambda x: float(x.get("Pos") or 0))]
wait = lambda ms=400: pg.wait_for_timeout(ms)
def pick(k): pg.locator(f'#dlg [data-k="{k}"]').click()
def names(): return pg.locator("#dlg .prow").evaluate_all("r => r.map(x => x.dataset.k)")

t.ok(pg.locator(PLUS % "left").count() == 1 and pg.locator(PLUS % "right").count() == 1, "a ＋ in each column header")
# shortlist ＋: only songs not in the show; no keyboard until Search is tapped
pg.locator(PLUS % "left").click(); wait()
t.ok(pg.evaluate("document.querySelector('#dlg').classList.contains('full')"), "picker is full screen")
t.ok(pg.evaluate("document.activeElement.type") != "search", "opening leaves the keyboard down")
t.ok(pg.locator("#dlg .srcsw:visible").count() == 0, "the shortlist picker has no switch")
t.ok(sorted(names()) == ["m0", "m1"], "shortlist picker lists only songs not in the show", names())
pg.locator("#dlg input[type=search]").fill("riv"); wait()
t.ok(names() == ["m0"], "search narrows", names())
pick("m0"); t.ok(pg.locator("#dlg .pbar .main").inner_text() == "Add 1", "Add counts the picks")
pg.locator("#dlg .pbar .main").click(); wait()
t.ok("m0" in slots(0) and slots(1) == ["e0", "e1", ""], "shortlist pick joins the show, not a set", (slots(0), slots(1)))
# Cancel adds nothing
pg.locator(PLUS % "left").click(); wait(); pick("m1"); pg.locator("#dlg .pbar button", has_text="Cancel").click(); wait()
t.ok("m1" not in slots(0) and not pg.evaluate("document.querySelector('#dlg').open"), "Cancel adds nothing")
# set ＋: one source at a time, chosen by a switch; ticks are kept across it, extra picks are tagged Over
pg.locator(PLUS % "right").click(); wait()
on = lambda: pg.locator("#dlg .srcsw button.on").get_attribute("data-src")
counts = lambda: pg.locator("#dlg .srcsw button").all_text_contents()
src = lambda v: (pg.locator(f'#dlg .srcsw [data-src="{v}"]').click(), wait())
t.ok(pg.locator("#dlg .srcsw button").count() == 2 and on() == "show", "a set's picker opens on This show", counts())
mine = names()
grey = lambda: pg.locator("#dlg .prow.taken").evaluate_all("r => r.map(x => x.dataset.k)")
t.ok(sorted(grey()) == ["e0", "e1"] and "m1" not in mine and mine[-2:] == grey() and "e2" in mine, "songs already in a set are greyed, at the bottom", (mine, grey()))
t.ok(counts()[0] == f"This show {len(mine) - 2}", "the count is the pickable ones", counts())
pg.locator('#dlg [data-k="e0"]').click(force=True)
t.ok(pg.locator("#dlg .pbar .main").is_disabled(), "a greyed song can't be picked")
pg.locator("#dlg button", has_text="Pick all shown").click()
t.ok(pg.locator("#dlg .pbar .main").inner_text() == f"Add {len(mine) - 2}", "Pick all shown skips greyed songs")
pg.locator("#dlg .pbar button", has_text="Cancel").click(); wait(); pg.locator(PLUS % "right").click(); wait()
pg.locator("#dlg input[type=search]").fill("shift"); wait()
t.ok(counts() == ["This show 0", "Master list 1"], "counts follow the search", counts())
pg.locator("#dlg input[type=search]").fill(""); wait()
src("master"); t.ok(names() == ["m1"], "Master list shows only songs not in the show", names())
pick("m1"); t.ok(pg.locator("#dlg .overtag:visible").count() == 0, "first pick fits the empty slot")
src("show"); pick("e2")
over = pg.locator("#dlg .prow:has(.overtag:visible)").evaluate_all("r => r.map(x => x.dataset.k)")
t.ok(over == ["e2"], "the pick past the empty slots is tagged Over", over)
t.ok(pg.locator("#dlg .pbar .main").inner_text() == "Add 2", "Add counts both lists")
t.ok(pg.locator('#dlg [data-k="e2"] .pcb').inner_text() == "2", "tick numbers run across the lists")
src("master"); t.ok(pg.locator('#dlg [data-k="m1"] .pcb').inner_text() == "1", "a tick survives switching")
pg.locator("#dlg .pbar .main").click(); wait()
t.ok(slots(1) == ["e0", "e1", "m1", "e2"], "picks fill in tick order", slots(1))
t.ok("m1" in slots(0), "a master pick joins the show and the set", slots(0))
t.ok("undefined" not in pg.inner_text("body"), "nothing reads undefined")
# empty slot → Fill → the same picker
u = pg.locator(".undo button")
if u.count(): u.click(); wait()
pg.locator('#wt [data-drag="slot"].empty .t').first.click(); wait()
pg.locator("#dlg button", has_text="Fill from").click(); wait()
title = pg.locator("#dlg .pbar h2").inner_text() if pg.locator("#dlg .pbar h2").count() else ""
t.ok(title.startswith("Fill from slot"), "an empty slot's Fill opens the same picker", title)
pg.locator("#dlg .pbar button", has_text="Cancel").click(); wait()
# picking mode hides the ＋
pg.locator(".wselb").click(); wait(); t.ok(pg.locator(".boxadd").count() == 0, "no ＋ while picking"); pg.locator(".wselb").click(); wait()
# hold a tab, let go: rename in place; hold a title the same
def hold(sel):
    b = t.center(sel); x, y = b["x"] + b["width"] / 2, b["y"] + b["height"] / 2
    t.touch("touchStart", x, y); wait(500); t.touch("touchEnd"); wait(300)
for sel, new in (('#wt .laytab[data-pane="set:1"]', "Openers"), ('#wt .laycols > [data-side="right"] > .boxh', "Rockers")):
    hold(sel); box = pg.locator("#wt input.inplace")
    t.ok(box.count() == 1, "hold and let go opens a rename box: " + sel)
    if box.count():
        box.fill(new); box.press("Enter"); wait()
        t.ok(t.db()["Sets"][0].get("Name") == new, "the new name is saved", t.db()["Sets"][0].get("Name"))
hold('#wt .laytab[data-pane="stage"]')
t.ok(pg.locator("#wt input.inplace").count() == 0, "the shortlist keeps its name")
# Setup: a name box per set and "fits n"
pg.locator(".info").click(); wait()
inp = pg.locator("#dlg .sname input")
t.ok(inp.count() == 1 and inp.input_value() == "Rockers", "Setup has a name box")
t.ok(pg.locator("#dlg .fitsn").inner_text().startswith("fits "), "Setup says how many songs fit")
inp.fill("Closers"); inp.press("Enter"); wait()
t.ok(t.db()["Sets"][0]["Name"] == "Closers", "Setup rename saves")
pg.locator("#dlg .sname input").fill("Encore"); pg.keyboard.press("Escape"); wait()
t.ok(t.db()["Sets"][0]["Name"] == "Encore", "a name typed when Setup closes is kept", t.db()["Sets"][0]["Name"])
t.ok(not t.errs, "no page errors", t.errs)
t.done()

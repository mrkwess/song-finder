# Select mode on the Work Bench (select.js, release 51, Dec 18), behind ?wt, phone width, seeded show with two sets.
# The pool is e0..e5; Set 1 holds e0, e1 and an empty slot; Set 2 holds e2, e3. A placed song is also in Staging, so it shows twice.
from harness import T, seed_db
db = seed_db(); db["Sets"].append({"Show ID": "sh-a", "Set": "2", "Target (min)": "20", "Flex (min)": "0"})
db["Slots"] += [{"Show ID": "sh-a", "Set": "2", "Pos": "1", "Entry ID": "e2"}, {"Show ID": "sh-a", "Set": "2", "Pos": "2", "Entry ID": "e3"}]
t = T(path="/setlist/?wt", view={"v": "show", "id": "sh-a"}, db=db); pg = t.pg
L, R = '#wt .laycols > [data-side="left"]', '#wt .laycols > [data-side="right"]'
sides = lambda: pg.evaluate("[...document.querySelectorAll('#wt .laycols > [data-side]')].map(c => c.dataset.key)")
def see(sel):
    pg.locator(sel).first.evaluate("e => { if (e.closest('.laytabs')) e.scrollIntoView({ inline:'nearest', block:'nearest' }); const b = e.closest('.boxb'); if (b){ const r = e.getBoundingClientRect(), c = b.getBoundingClientRect(); b.scrollTop += r.top + r.height / 2 - (c.top + c.height / 2); } }")
    pg.wait_for_timeout(60); return pg.locator(sel).first.bounding_box()
def tap(sel, dx=30):
    b = see(sel); x, y = b["x"] + min(dx, b["width"] / 2), b["y"] + b["height"] / 2
    t.touch("touchStart", x, y); pg.wait_for_timeout(50); t.touch("touchEnd"); pg.wait_for_timeout(350)
def drag(src, dst, dy=0.5, steps=12):
    see(dst); a = see(src); b = pg.locator(dst).first.bounding_box()
    x0, y0, x1, y1 = a["x"] + min(40, a["width"] / 2), a["y"] + a["height"] / 2, b["x"] + b["width"] / 2, b["y"] + b["height"] * dy
    t.touch("touchStart", x0, y0); pg.wait_for_timeout(450)
    for i in range(1, steps + 1): t.touch("touchMove", x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps); pg.wait_for_timeout(18)
    t.touch("touchEnd"); pg.wait_for_timeout(450)
SONG = lambda side, k: f'{side} .wrow[data-key="{k}"]'
SEL = '.wselb'
picked = lambda: pg.evaluate("WSEL.keys().join(',')")
mark = lambda side, k: pg.locator(SONG(side, k)).first.evaluate("e => e.classList.contains('picked')")
tabtxt = lambda key: pg.locator(f'#wt .laytab[data-pane="{key}"]').inner_text().replace("\n", " ")
sub = lambda: pg.locator(".wtname small").text_content()
slots = lambda n: ",".join((s["Entry ID"] or "_") for s in sorted([s for s in t.db()["Slots"] if s["Show ID"] == "sh-a" and str(s["Set"]) == str(n)], key=lambda s: float(s["Pos"])))

t.ok(sides() == ["stage", "set:1"] and sub() == "Work Bench", "starts as the Work Bench, Staging left, Set 1 right", (sides(), sub()))
t.ok(pg.locator(SEL).count() == 1 and pg.locator(SEL).get_attribute("aria-label") == "Pick songs", "a tick icon in the header")
t.ok(tabtxt("set:1").endswith("2/3") and tabtxt("set:2").endswith("2/2"), "tabs show filled/slots before picking", (tabtxt("set:1"), tabtxt("set:2")))

# turn it on
tap(SEL, 10)
t.ok(pg.locator(SEL).inner_text() == "Done" and sub() == "Pick songs" and pg.evaluate("document.body.classList.contains('wselecting')"), "the icon becomes Done, the header says Pick songs", (pg.locator(SEL).inner_text(), sub()))
t.ok(sides() == ["stage", "set:1"], "the columns stay where they were")

# a tap picks, and doesn't open the song or a menu
tap(SONG(L, "e2") + " .t")
t.ok(picked() == "e2" and mark(L, "e2") and sub() == "1 picked", "a tap on a staged song picks it; the header counts", (picked(), sub()))
t.ok(pg.evaluate("view.v") == "show" and pg.locator(".boxpop").count() == 0, "the tap did not open the song")
tap(SONG(L, "e0") + " .t")
t.ok(picked() == "e2,e0", "picks come back in tick order", picked())
t.ok(tabtxt("stage").endswith("✓2") and tabtxt("set:1").endswith("✓1") and tabtxt("set:2").endswith("✓1"), "tabs count what they hold: e0 shows in Staging and Set 1, e2 in Staging and Set 2", (tabtxt("stage"), tabtxt("set:1"), tabtxt("set:2")))
t.ok(mark(R, "e0"), "the same song in its set is ticked too (one pick, a song is in a show once)")

# picks stay across tabs; tapping the set row picks the same song
tap('#wt .laytab[data-pane="set:2"]')
t.ok(sides() == ["stage", "set:2"] and mark(R, "e2") and not mark(R, "e3"), "switching tabs keeps the picks (Set 2 shows e2 ticked)", (sides(), mark(R, "e2")))
tap(SONG(R, "e3") + " .t")
t.ok(picked() == "e2,e0,e3" and tabtxt("set:2").endswith("✓2"), "pick from the other tab: 3 picks, Set 2 counts 2", (picked(), tabtxt("set:2")))
tap(SONG(R, "e2") + " .t")
t.ok(picked() == "e0,e3" and not mark(L, "e2"), "un-ticking in the set also clears the Staging row", (picked(), mark(L, "e2")))

# empty slots and drag are off
tap('#wt .laytab[data-pane="set:1"]')
tap(f'{R} .wrow.empty')
t.ok(pg.locator(".boxpop").count() == 0 and picked() == "e0,e3" and pg.locator("dialog[open]").count() == 0, "an empty slot does nothing while picking", picked())
drag(SONG(L, "e4"), f'{R} .wrow.empty')
t.ok(slots(1) == "e0,e1,_" and picked() == "e0,e3", "drag is off: a held song doesn't move", slots(1))
b = see(SONG(L, "e5")); y = b["y"] + b["height"] / 2; t.touch("touchStart", b["x"] + b["width"] * 0.8, y)
for i in range(1, 11): t.touch("touchMove", b["x"] + b["width"] * 0.8 - b["width"] * 0.07 * i, y); pg.wait_for_timeout(14)
t.touch("touchEnd"); pg.wait_for_timeout(350)
t.ok("e5" in [s["Entry ID"] for s in t.db()["Slots"]], "swipe left removes nothing while picking")

# pick all / clear in this tab, from the column's menu
tap('#wt .laytab[data-pane="set:2"]')
tap(f'{R} .boxm', 10)
items = pg.evaluate("[...document.querySelectorAll('.boxpop button')].map(b => b.textContent)")
t.ok(items and items[0] == "Pick all here (2)" and "Clear picks here" in items, "the column's ⋯ has Pick all here and Clear picks here", items)
pg.locator(".boxpop button", has_text="Pick all here").click(); pg.wait_for_timeout(300)
t.ok(picked() == "e0,e3,e2" and tabtxt("set:2").endswith("✓2"), "Pick all here adds the missing ones after the others", picked())
tap(f'{R} .boxm', 10); pg.locator(".boxpop button", has_text="Clear picks here").click(); pg.wait_for_timeout(300)
t.ok(picked() == "e0" and tabtxt("set:2").endswith("2/2"), "Clear picks here takes this tab's picks out (back to the usual label)", (picked(), tabtxt("set:2")))
tap(f'{L} .boxm', 10)
t.ok(pg.evaluate("[...document.querySelectorAll('.boxpop button')][0].textContent") == "Pick all here (6)", "Staging's menu counts its 6 songs")
pg.keyboard.press("Escape"); pg.wait_for_timeout(200)

# the old Select and this one don't run at once
tap(f'{L} .boxm', 10); pg.locator(".boxpop button", has_text="Select songs").click(); pg.wait_for_timeout(400)
t.ok(not pg.evaluate("WSEL.on") and pg.evaluate("SSEL.on") and pg.locator(".selbar.inbox").count() == 1 and pg.locator(SEL).inner_text() != "Done", "the box's own Select turns this mode off", pg.evaluate("[WSEL.on, SSEL.on]"))
pg.locator(".selbar.inbox button", has_text="Done").click(); pg.wait_for_timeout(300)
tap(SEL, 10)
t.ok(pg.evaluate("WSEL.on && !SSEL.on"), "and this one turns the old one off")

# Done leaves; nothing stays picked
tap(SONG(L, "e4") + " .t"); tap(SEL, 10)
t.ok(pg.locator(SEL).get_attribute("aria-label") == "Pick songs" and picked() == "" and sub() == "Work Bench" and pg.locator("#wt .wrow.picked").count() == 0 and not pg.evaluate("document.body.classList.contains('wselecting')"), "Done: icon back, no picks, no ticks, header back", (sub(), picked()))
t.ok("✓" not in tabtxt("stage") + tabtxt("set:1") + tabtxt("set:2"), "tabs show their usual labels again", (tabtxt("stage"), tabtxt("set:1")))
tap(SONG(L, "e2") + " .t")
t.ok(pg.evaluate("view.v") == "song", "with the mode off a tap opens the song again")
pg.evaluate("go({ v:'show', id:'sh-a' })"); pg.wait_for_timeout(300)

# leaving the show ends the mode
tap(SEL, 10); tap(SONG(L, "e2") + " .t")
pg.evaluate("go({ v:'home' })"); pg.wait_for_timeout(300); pg.evaluate("go({ v:'show', id:'sh-a' })"); pg.wait_for_timeout(300)
t.ok(not pg.evaluate("WSEL.on") and picked() == "" and pg.locator(SEL).get_attribute("aria-label") == "Pick songs", "leaving the show ends the mode and its picks")

# the old page has no icon
pg.goto("http://localhost:8765/setlist/"); pg.wait_for_timeout(500)
t.ok(pg.locator(".wselb").count() == 0 and pg.locator("#wt").count() == 0, "without ?wt there is no select icon (the old page is unchanged)")
t.done()

# Rename in place behind ?wt (Dec 16, Yes #8): the show's title on the Work Bench, a set by holding its column's title (no dialog),
# a template from its ✎ in New show. Enter saves, leaving the box saves, Esc cancels. Without ?wt the dialogs stay.
from harness import T, seed_db
db = seed_db(); db["Shows"].append({"Show ID": "tp-1", "Name": "Pub 3x45", "Type": "template", "Gap (sec)": "30"})
db["Sets"].append({"Show ID": "tp-1", "Set": "1", "Target (min)": "45", "Flex (min)": "0"})
t = T(path="/setlist/?wt", view={"v": "show", "id": "sh-a"}, db=db); pg = t.pg; pg.wait_for_timeout(400)
name = lambda sid: next(s for s in t.db()["Shows"] if s["Show ID"] == sid)["Name"]
inp = ".inplace"
# show title
pg.locator(".wtname h1").click(); pg.wait_for_timeout(150)
t.ok(pg.locator(inp).count() == 1 and pg.locator(inp).input_value() == "Pub night" and pg.evaluate("document.activeElement.classList.contains('inplace')") and not pg.evaluate("document.getElementById('dlg').open"),
     "a tap on the title makes it a text box in place (no dialog), focused")
pg.keyboard.press("Control+a"); pg.keyboard.type("Friday pub"); pg.keyboard.press("Enter"); pg.wait_for_timeout(300)
t.ok(name("sh-a") == "Friday pub" and "Friday pub" in pg.locator(".wtname h1").inner_text() and pg.locator(inp).count() == 0, "Enter saves and the title shows it", name("sh-a"))
pg.locator(".wtname h1").click(); pg.keyboard.type("zzz"); pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
t.ok(name("sh-a") == "Friday pub" and pg.locator(inp).count() == 0, "Esc cancels")
pg.locator(".wtname h1").click(); pg.keyboard.press("Control+a"); pg.keyboard.type("Friday pub 2"); pg.evaluate("document.activeElement.blur()"); pg.wait_for_timeout(300)
t.ok(name("sh-a") == "Friday pub 2", "leaving the box saves", name("sh-a"))
# a set: hold its column's title and let go (release 62: the column ⋯ is gone)
R = '#wt .laycols > [data-side="right"]'
h = pg.locator(f"{R} > .boxh .boxt").bounding_box(); t.touch("touchStart", h["x"] + 20, h["y"] + h["height"] / 2); pg.wait_for_timeout(450); t.touch("touchEnd"); pg.wait_for_timeout(300)
t.ok(pg.locator(f"{R} > .boxh {inp}").count() == 1 and not pg.evaluate("document.getElementById('dlg').open"), "hold and let go renames in the column's header, no dialog")
b = pg.locator(f"{R} > .boxh {inp}").bounding_box(); t.touch("touchStart", b["x"] + 20, b["y"] + b["height"] / 2); pg.wait_for_timeout(40); t.touch("touchEnd"); pg.wait_for_timeout(250)
t.ok(pg.locator(f"{R} > .boxh {inp}").count() == 1 and pg.locator(f"{R}").count() == 1, "a tap inside the box keeps editing; the column stays")
pg.keyboard.press("Control+a"); pg.keyboard.type("Opener"); pg.keyboard.press("Enter"); pg.wait_for_timeout(400)
sn = next(s for s in t.db()["Sets"] if s["Show ID"] == "sh-a" and str(s["Set"]) == "1").get("Name")
t.ok(sn == "Opener" and "Opener" in pg.locator('#wt .laytab[data-pane="set:1"]').inner_text() and pg.locator(f"{R} > .boxh .boxt").count() == 1, "Enter saves the set's name; the header is back", sn)
t.ok("Opener" in pg.locator('#wt .laytab[data-pane="set:1"]').inner_text(), "its tab shows the new name too")
# a template, from its ✎ in New show
pg.evaluate("newShow()"); pg.wait_for_timeout(400)
pg.locator('#dlg button[aria-label^="Rename template"]').click(); pg.wait_for_timeout(150)
t.ok(pg.locator(f"#dlg {inp}").input_value() == "Pub 3x45", "✎ edits the template's name in place")
pg.locator(f"#dlg {inp}").click(); pg.wait_for_timeout(250)
t.ok(pg.locator(f"#dlg {inp}").count() == 1, "a tap inside the box keeps editing (it doesn't reach the row, which would pick the template and redraw)")
pg.keyboard.press("Control+a"); pg.keyboard.type("Pub night 3 sets"); pg.keyboard.press("Enter"); pg.wait_for_timeout(300)
t.ok(name("tp-1") == "Pub night 3 sets" and pg.evaluate("document.getElementById('dlg').open") and "Pub night 3 sets" in pg.locator("#dlg").inner_text(), "Enter saves; New show stays open showing the new name", name("tp-1"))
pg.locator('#dlg button[aria-label^="Rename template"]').click(); pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
t.ok(pg.evaluate("document.getElementById('dlg').open") and name("tp-1") == "Pub night 3 sets", "Esc in the box cancels the rename and doesn't close New show")
pg.evaluate("closeDlg()")
# without ?wt: the dialog
pg.goto("http://localhost:8765/setlist/?classic"); pg.evaluate("localStorage.setItem('sb.view', JSON.stringify({v:'show', id:'sh-a'}))"); pg.reload(); pg.wait_for_timeout(400)
pg.locator("main h1[title=Rename]").click(); pg.wait_for_timeout(200)
t.ok(pg.evaluate("document.getElementById('dlg').open") and pg.locator("#dlg h2").inner_text() == "Rename show" and pg.locator(inp).count() == 0, "without ?wt the title opens the Rename dialog as before")
t.ok(t.errs == [], "no page errors", t.errs)
t.done()

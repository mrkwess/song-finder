# Setup (worktable port step 1, Dec 15): set-once things off the worktable (notion 74). Phone width.
from harness import T
t = T(view={"v": "show", "id": "sh-a"}); pg = t.pg
sets = lambda: [x for x in t.db()["Sets"] if x["Show ID"] == "sh-a"]
dlg_open = lambda: pg.evaluate("document.getElementById('dlg').open && !!document.querySelector('#dlg .setup')")
pg.click('button[aria-label="Setup"]'); pg.wait_for_timeout(200)
t.ok(dlg_open(), "ⓘ opens Setup")
txt = pg.locator("#dlg .setup").inner_text()
t.ok("Show length" in txt and "Gap between songs" in txt and "Song times:" in txt, "Setup holds the show's fields and how song times are measured")
t.ok(pg.locator("#dlg .setstab [data-setrow='1']").count() == 1, "Setup lists the sets in a table")
full = pg.evaluate("(r => r.width >= innerWidth - 2 && r.height >= innerHeight - 2)(document.getElementById('dlg').getBoundingClientRect())")
t.ok(full, "Setup is full screen on a phone")
pg.click("#dlg >> text=＋ Add a set"); pg.wait_for_timeout(300)
t.ok(len(sets()) == 2 and pg.locator("#dlg .setstab [data-setrow='2']").count() == 1 and dlg_open(), "＋ Add a set adds Set 2 and the table shows it; Setup stays open", len(sets()))
pg.go_back(); pg.wait_for_timeout(250)
t.ok(not pg.evaluate("document.getElementById('dlg').open"), "Back closes Setup")
pg.click(".showstat"); pg.wait_for_timeout(200)
t.ok(dlg_open(), "a tap on the show's status line opens Setup too")
pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
# a set's ⋯ → Length and slots… opens Setup on that set's row
pg.locator('[data-setbox="2"]').first.scroll_into_view_if_needed()
pg.click('[data-setbox="2"] .boxm'); pg.wait_for_timeout(100); pg.click('.boxpop >> text="Length and slots… (Setup)"'); pg.wait_for_timeout(250)
t.ok(dlg_open() and pg.locator("#dlg .setrow.hi[data-setrow='2']").count() == 1, "a set's ⋯ → Length and slots… opens Setup with that set marked")
pg.click("#dlg button[aria-label='Delete Set 2']"); pg.wait_for_timeout(300)
t.ok(len(sets()) == 1 and pg.locator("#dlg .setstab [data-setrow='2']").count() == 0, "× in the table deletes a set", len(sets()))
# step 1b: Show details and the set rollers are off the page; the status line carries date and start; a new show opens in Setup
t.ok(pg.locator('[data-box="details"]').count() == 0, "no Show details box on the show page")
pg.locator('[data-setbox="1"] .boxt').first.click() if not pg.locator('[data-setbox="1"]').first.evaluate("b => b.classList.contains('open')") else None
pg.wait_for_timeout(150)
t.ok(pg.locator('[data-setbox="1"] .setnums').count() == 0 and pg.locator('[data-setbox="1"] .fitline').count() == 1, "an open set has no Length / ± / Slots rollers (Setup has them); its fit line stays", pg.locator('[data-setbox="1"]').inner_text()[:120])
pg.evaluate("(() => { const n = { ...showOf('sh-a'), Date:'2026-12-18', Start:'21:00' }; saveShow(n); reindex(); render(); })()"); pg.wait_for_timeout(150)
t.ok("21:00" in pg.locator(".showstat").inner_text(), "the status line shows the date and start", pg.locator(".showstat").inner_text())
pg.click(".back") if pg.locator(".back").count() else pg.go_back(); pg.wait_for_timeout(300)
pg.evaluate("go({ v:'home' })"); pg.wait_for_timeout(200)
pg.click("text=＋ New show"); pg.wait_for_timeout(250); pg.click("#dlg >> text=Create show"); pg.wait_for_timeout(500)
t.ok(pg.evaluate("view.v") == "show" and dlg_open(), "a new show opens in Setup")
pg.go_back(); pg.wait_for_timeout(300)
t.ok(not pg.evaluate("document.getElementById('dlg').open") and pg.evaluate("view.v") == "show", "Back from that Setup stays on the new show", pg.evaluate("view.v"))
t.done()

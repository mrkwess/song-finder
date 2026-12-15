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
t.done()

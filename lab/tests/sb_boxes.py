# Set builder show page as boxes (box.js): defaults, one home per action, Expand / Collapse all from the show's ⋯.
from harness import T
t = T(view={"v": "show", "id": "sh-a"}); pg = t.pg
B = lambda i: f'[data-box-scope="show:sh-a"][data-box="{i}"]'
opened = lambda i: pg.locator(B(i)).evaluate("s => s.classList.contains('open')")
def menu(label):
    pg.click('[aria-label="Actions on this show"]'); pg.wait_for_timeout(80); pg.click(f'.boxpop >> text="{label}"'); pg.wait_for_timeout(150)
# step A: Show details
t.ok(pg.locator(B("details")).count() == 1, "Show details is a box")
t.ok(not opened("details"), "a show with songs placed opens with Show details collapsed")
t.ok("of music" in pg.locator(".showstat").inner_text(), "the show's numbers sit on a status line under its name", pg.locator(".showstat").inner_text())
menu("Expand all")
t.ok(opened("details"), "show ⋯ → Expand all opens Show details")
body = pg.locator(B("details") + " .boxb").inner_text()
t.ok("Copy this show" not in body and "Delete show" not in body, "Copy and Delete are no longer in Show details (one home: the show's ⋯)")
t.ok("Song times:" in body, "how song times are measured is inside Show details")
menu("Collapse all")
t.ok(not opened("details"), "show ⋯ → Collapse all closes it")
# step B: sets
menu("Expand all")
t.ok(pg.locator(B("set:1") + " .boxs").inner_text().startswith("2/3 · "), "a set's header: filled/slots · time", pg.locator(B("set:1") + " .boxs").inner_text())
t.ok(pg.locator(B("set:1") + " .boxw").count() == 1, "a set's ⚠ is a button on its header")
t.ok(pg.locator(B("set:1") + " .boxb").get_by_role("button", name="Remove set").count() == 0, "Remove set is no longer inside the set (it's Delete set in the set's ⋯)")
pg.click(B("set:1") + " .boxt"); pg.wait_for_timeout(120)
t.ok(not opened("set:1") and pg.locator('[data-drag="slot"][data-set="1"]').count() == 0, "a closed set shows no slots")
pg.click(B("set:1") + " .boxt"); pg.wait_for_timeout(120)
t.answer = True; pg.click(B("set:1") + " .boxm"); pg.click('.boxpop >> text="Delete set"'); pg.wait_for_timeout(250)
t.ok(not [x for x in t.db()["Sets"] if x["Show ID"] == "sh-a"] and pg.locator(B("set:1")).count() == 0, "set ⋯ → Delete set removes it (asks first)", t.dialogs[-1:])
t.undo()
t.ok(pg.locator(B("set:1")).count() == 1, "and Undo brings it back")
# step C: staging
t.ok(pg.locator(B("stage") + " .boxs").inner_text() == "6 songs · 4 not in a set", "staging's header: n songs · m not in a set", pg.locator(B("stage") + " .boxs").inner_text())
t.ok(pg.locator(B("stage") + ' [data-drag="stage"]').count() == 6 and pg.locator(B("stage") + " .boxb").get_by_role("button", name="Copy from a show").count() == 1, "staging's songs and its tools are inside it")
pg.click(B("stage") + " .boxt"); pg.wait_for_timeout(120)
t.ok(not opened("stage") and pg.locator('[data-drag="stage"]').count() == 0, "closed staging shows no songs")
pg.evaluate("localStorage.setItem('sb.view', JSON.stringify({v:'show', id:'sh-b'}))"); pg.reload(); pg.wait_for_timeout(400)
t.ok(pg.locator('[data-box-scope="show:sh-b"][data-box="details"]').evaluate("s => s.classList.contains('open')"), "a show with no songs placed opens with Show details expanded")
t.done()

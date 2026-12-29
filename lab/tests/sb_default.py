# Release 95: the new layout is what a plain address opens; ?wt still works; the old one is at ?classic.
from harness import T
for path, new in (("/setlist/", True), ("/setlist/?wt", True), ("/setlist/?classic", False)):
    t = T(path=path, view={"v": "home"}); pg = t.pg
    t.ok((pg.locator("main .tools").count() == 1) == new and pg.evaluate("document.body.classList.contains('wtapp')") == new, f"{path}: {'new' if new else 'old'} home")
    pg.evaluate("go({ v:'show', id:'sh-a' })"); pg.wait_for_timeout(400)
    t.ok((pg.locator("#wt").count() == 1) == new, f"{path}: {'new' if new else 'old'} show page")
    if path != "/setlist/?classic": t.b.close(); t.p.stop(); assert not t.fails and not t.errs, t.fails + t.errs
t.done()

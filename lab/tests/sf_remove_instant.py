# Song finder: tapping ✓ on a kept song turns it back to ＋ at once (before the sheet answers),
# and flips back to ✓ if the sheet keeps it because it has notes.
import json, sys
from playwright.sync_api import sync_playwright
SHEET = "https://sheet.test/exec"
state = {"noted": False, "kept": True}
def sheet(route):
    req = route.request
    if req.method == "GET":
        body = {"ok": True, "count": 1, "songs": [{"title": "Test Song", "writers": "A", "mbid": "mb-1", "id": "k-1"}] if state["kept"] else [], "saved": [], "features": ["remove"]}
        return route.fulfill(status=200, body=json.dumps(body))
    if not state["noted"]: state["kept"] = False
    body = {"ok": True, "removed": 0, "noted": ["Test Song"]} if state["noted"] else {"ok": True, "removed": 1}
    route.fulfill(status=200, body=json.dumps(body))
fails = []
def check(name, cond, got):
    print(("PASS " if cond else "FAIL ") + name + " :: " + repr(got)); cond or fails.append(name)
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 390, "height": 760})
    pg.route(SHEET + "**", sheet)
    pg.goto("http://localhost:8765/"); pg.evaluate(f"localStorage.setItem('ms.sheet', {json.dumps(json.dumps(SHEET))})"); pg.reload()
    pg.wait_for_function("typeof kept !== 'undefined' && kept.has('mb-1')", timeout=10000)
    # a slow sheet: every POST answers 1.5 s late (the route itself can't wait without blocking the test)
    pg.evaluate("() => { const f = window.fetch; window.fetch = (u, o) => o && o.method === 'POST' ? new Promise(r => setTimeout(r, 1500)).then(() => f(u, o)) : f(u, o); }")
    pg.evaluate("() => { const so = sM('mb-1', 'Test Song', 'A'); const b = keepToggle(so); b.id = 'tg'; document.body.prepend(b); paintKeep(); }")
    icon = lambda: pg.locator("#tg").inner_text()
    check("kept song shows ✓", icon() == "✓", icon())
    pg.locator("#tg").click(); pg.wait_for_timeout(150)
    check("tap ✓: shows ＋ at once, before the sheet answers", icon() == "＋", icon())
    pg.wait_for_timeout(2300)   # the 2 s settle window (sf_settle.py), then the remove goes
    check("bar says removing", "Removing" in pg.locator("#ktext").inner_text(), pg.locator("#ktext").inner_text())
    pg.wait_for_timeout(2500)
    check("after the sheet answers: still ＋", icon() == "＋", icon())
    # second case: the sheet keeps it (notes) -> flips back to ✓ and asks
    state["noted"] = True; state["kept"] = True
    pg.evaluate("() => { kept.add('mb-1'); paintKeep(); }")
    pg.locator("#tg").click(); pg.wait_for_timeout(150)
    check("noted case: ＋ at once", icon() == "＋", icon())
    pg.wait_for_timeout(4500)
    check("noted case: back to ✓ with the question", icon() == "✓" and "notes" in pg.locator("#ktext").inner_text(), (icon(), pg.locator("#ktext").inner_text()))
    b.close()
sys.exit(1 if fails else 0)

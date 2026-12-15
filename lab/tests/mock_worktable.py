"""Mockup lab/worktable.html: the Tabs worktable with the app's behaviour (touch through CDP, like a finger).
Run: python3 lab/tests/mock_worktable.py   (needs playwright + chromium; opens the file directly, no server)"""
import asyncio, pathlib, json
from playwright.async_api import async_playwright
URL = (pathlib.Path(__file__).resolve().parents[1] / "worktable.html").as_uri()
fails = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  ({info})" if info else "")); ok or fails.append(name)

async def main():
  async with async_playwright() as p:
    b = await p.chromium.launch()
    ctx = await b.new_context(viewport={"width": 390, "height": 780}, device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.goto(URL); await pg.evaluate("localStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(200)
    cdp = await ctx.new_cdp_session(pg)
    async def t(type, x=None, y=None): await cdp.send("Input.dispatchTouchEvent", {"type": type, "touchPoints": [] if x is None else [{"x": x, "y": y}]})
    async def box(sel): return await pg.locator(sel).first.bounding_box()
    slots = lambda k: pg.evaluate(f"setOf('{k}').slots")
    pool = lambda: pg.evaluate("D.pool")
    # a finger only drops on what it can see: centre each end in its own column, then check it's inside the column and the screen
    VIS = "e=>{const r=e.getBoundingClientRect(),cb=e.closest('.cb'),c=cb?cb.getBoundingClientRect():{top:0,bottom:innerHeight,left:0,right:innerWidth};return r.top>=c.top-1&&r.bottom<=c.bottom+1&&r.left>=Math.max(0,c.left-1)&&r.right<=Math.min(innerWidth,c.right+1)}"
    async def see(sel):
      await pg.locator(sel).first.evaluate("e=>{if(e.closest('#tabs'))e.scrollIntoView({inline:'nearest'});const cb=e.closest('.cb');if(cb){const r=e.getBoundingClientRect(),c=cb.getBoundingClientRect();cb.scrollTop+=r.top+r.height/2-(c.top+c.height/2)}}")
      assert await pg.locator(sel).first.evaluate(VIS), f"can't see {sel}"
    async def drag(src, dst, dy=0.5, hold_ms=450, steps=15):
      await see(src); await see(dst)
      a = await box(src); bb = await box(dst)
      sx, sy = a["x"] + 40, a["y"] + a["height"] / 2; tx, ty = bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] * dy
      await t("touchStart", sx, sy); await pg.wait_for_timeout(hold_ms)
      for i in range(1, steps + 1): await t("touchMove", sx + (tx - sx) * i / steps, sy + (ty - sy) * i / steps); await pg.wait_for_timeout(16)
      await t("touchEnd"); await pg.wait_for_timeout(450)       # the page ignores taps for 400 ms after a drop
    async def swipe(sel, frac=0.7, steps=10, ms=16):
      await see(sel); a = await box(sel); y = a["y"] + a["height"] / 2; x0 = a["x"] + a["width"] - 20
      await t("touchStart", x0, y)
      for i in range(1, steps + 1): await t("touchMove", x0 - a["width"] * frac * i / steps, y); await pg.wait_for_timeout(ms)
      await t("touchEnd"); await pg.wait_for_timeout(450)
    async def tap(sel):
      await see(sel); a = await box(sel); x, y = a["x"] + a["width"] / 2, a["y"] + a["height"] / 2
      await t("touchStart", x, y); await pg.wait_for_timeout(60); await t("touchEnd"); await pg.wait_for_timeout(120)
    vis = lambda: pg.evaluate("[...document.querySelectorAll('#board .col')].map(c=>c.dataset.key)")

    # ---- two columns: left stays, right shows the tapped tab
    check("two columns: Staging on the left, Set 1 on the right", await vis() == ["stage", "a"], await vis())
    ws = await pg.evaluate("[...document.querySelectorAll('#board .col')].map(c=>c.offsetWidth)")
    check("each column is half the width; nothing scrolls sideways", abs(ws[0] - ws[1]) <= 1 and sum(ws) <= 390 - 12 and await pg.evaluate("(b=>b.scrollWidth<=b.clientWidth)(document.getElementById('board'))"), ws)
    check("a '+' tab ends the tab row", await pg.locator(".tab.add").count() == 1)
    check("the page itself never scrolls", await pg.evaluate("document.scrollingElement.scrollHeight<=innerHeight+1"))
    # ---- drags (fresh: Set 1 = 10,13,2,5 + 6 empty)
    await drag('.col[data-stage] .row[data-sid="6"]', '.col[data-key="a"] .row[data-i="6"]', .5)
    s = await slots("a"); check("staging song onto an empty slot fills that slot (#7)", s[6] == 6 and len(s) == 10, s)
    await drag('.col[data-stage] .row[data-sid="7"]', '.col[data-key="a"] .row[data-i="1"]', .2)
    s = await slots("a"); check("staging song between #1 and #2: inserted, an empty slot below taken, same slot count", s[:5] == [10, 7, 13, 2, 5] and len(s) == 10 and s[6] == 6, s)   # the empty #5 is taken; #7 stays put
    await drag('.col[data-key="a"] .row[data-sid="10"]', '.col[data-key="a"] .row[data-i="2"]', .8)
    s = await slots("a"); check("move down to the middle (below #3)", s[:5] == [7, 13, 10, 2, 5], s)
    b3 = await slots("c")
    await drag('.col[data-stage] .row[data-sid="8"]', '.tab[data-set="c"]', .5)
    s = await slots("c"); check("song dropped on a closed set's tab goes to its first empty slot", s[1] == 8 and len(s) == len(b3), s)
    await drag('.col[data-key="a"] .row[data-sid="13"]', '.tab[data-stage]', .5)
    s = await slots("a"); check("set song dropped on the Staging tab goes back, slot left empty", 13 not in s and s[1] is None and 13 in await pool(), s)
    await drag('.col[data-key="a"] .row[data-sid="2"]', '.col[data-stage] .row[data-sid="20"]', .5)
    s = await slots("a"); check("…and on Staging's column", 2 not in s, s)
    # ---- swipes
    s0 = await slots("a")
    await swipe('.col[data-key="a"] .row[data-sid="10"]')
    s = await slots("a"); check("swipe left on a set song: to staging, slot left empty", 10 not in s and len(s) == len(s0) and 10 in await pool(), s)
    n0 = len(s)
    await swipe('.col[data-key="a"] .row.e')
    check("swipe left on an empty slot removes it", len(await slots("a")) == n0 - 1, await slots("a"))
    await swipe('.col[data-stage] .row[data-sid="0"]')
    check("swipe left on a staged song: out of the show", 0 not in await pool())
    p0 = await pool()
    await swipe('.col[data-stage] .row[data-sid="1"]', frac=0.2, steps=10, ms=60)
    check("a short slow swipe springs back", await pool() == p0 and await pg.locator('.col[data-stage] .row[data-sid="1"]').evaluate("e=>getComputedStyle(e).transform") in ("none", "matrix(1, 0, 0, 1, 0, 0)"))
    await pg.click("#undo"); await pg.wait_for_timeout(100)
    check("Undo brings the swiped song back", 0 in await pool())
    # ---- tap an empty slot: Fill / Remove
    await tap('.col[data-key="a"] .row.e')
    check("tap an empty slot opens its menu", await pg.locator("#menu").is_visible() and "Fill from staging" in await pg.text_content("#menu"))
    # an outside tap only closes it (doesn't also act on what's under it)
    cols0 = await vis(); await pg.mouse.click(30, 200); await pg.wait_for_timeout(100)
    check("outside tap closes the menu and nothing else happens", not await pg.locator("#menu").is_visible() and await vis() == cols0)
    # ---- column ⋯
    n0 = len(await slots("a"))
    await pg.click('.col[data-key="a"] .more'); await pg.click('#menu button:has-text("Add an empty slot")')
    check("⋯ → Add an empty slot", len(await slots("a")) == n0 + 1)
    await pg.click('.col[data-key="a"] .more'); await pg.keyboard.press("Escape")
    check("Esc closes the menu", not await pg.locator("#menu").is_visible())
    await pg.click('.col[data-key="a"] .more'); await pg.click('#menu button:has-text("Move right")')
    hd = await pg.text_content('.col[data-key="a"] .ch b'); tb = await pg.text_content('.tab[data-set="a"]')
    check("⋯ → Move right: the set keeps its name, its circled number says 2", await pg.evaluate("D.sets.map(x=>x.id).join('')") == "bac" and hd == "2Set 1" and tb.startswith("2Set 1"), f"{hd} | {tb}")
    await pg.click("#undo"); await pg.wait_for_timeout(100)
    # ---- select mode, its bar inside the column
    await pg.click('.col[data-key="a"] .more'); await pg.click('#menu button:has-text("Select slots")')
    filled = [x for x in await slots("a") if x is not None][:2]
    for sid in filled: await tap(f'.col[data-key="a"] .row[data-sid="{sid}"]')
    inbar = await pg.locator('.col[data-key="a"] .selbar').count()
    check("Select: taps tick, the bar sits inside the column", inbar == 1 and "2 selected" in await pg.text_content('.col[data-key="a"] .selbar'))
    await pg.click('.col[data-key="a"] .selbar button:has-text("To staging")')
    s = await slots("a"); check("Select → To staging empties both slots", not any(x in s for x in filled), s)
    await pg.click('.col[data-key="a"] .selbar button:has-text("Done")')
    check("Done leaves select mode", await pg.locator(".selbar").count() == 0)
    # ---- the tick list
    await pg.click('.col[data-key="a"] .more'); await pg.click('#menu button:has-text("Add or remove")')
    await pg.fill("#pksearch", "mustang, shout")
    names = await pg.evaluate("[...document.querySelectorAll('#pklist .pick b')].map(b=>b.textContent)")
    check("tick list: comma search", names == ["Mustang Sally", "Shout", "Twist and Shout"], names)
    before = await pg.text_content("#pkcount"); await pg.click('#pklist .pick[data-sid="6"]') if 6 not in await slots("a") else None
    await pg.click('#pklist .pick[data-sid="7"]') if 7 not in await slots("a") else await pg.click('#pklist .pick[data-sid="6"]')
    after = await pg.text_content("#pkcount")
    check("tick list: the countdown line moves with each tick", before != after and "−" in after, f"{before} → {after}")
    await pg.fill("#pksearch", ""); await pg.click("#pksave"); await pg.wait_for_timeout(150)
    check("Save applies and closes", not await pg.evaluate("document.getElementById('picker').open"))
    # ---- setup
    await pg.click("#info"); l0 = await pg.evaluate("setOf('a').len")
    await pg.click('#setrows tr[data-id="a"] button[data-a="len+"]')
    check("ⓘ → Setup: a set's length steps by a minute", await pg.evaluate("setOf('a').len") == l0 + 60)
    await pg.go_back(); await pg.wait_for_timeout(150)
    check("Back closes Setup", not await pg.evaluate("document.getElementById('setup').open"))
    # ---- which column shows what (the two-column worktable)
    await pg.click('.tab[data-set="b"]'); await pg.wait_for_timeout(100)
    check("tap a tab: it shows on the right, the left stays", await vis() == ["stage", "b"], await vis())
    await pg.click('.tab[data-stage]'); await pg.wait_for_timeout(100)
    check("tap the left column's tab: nothing moves", await vis() == ["stage", "b"], await vis())
    async def hold_to(src, dst):
      await pg.locator(src).first.evaluate("e=>e.scrollIntoView({inline:'nearest',block:'nearest'})")
      a = await box(src); bb = await box(dst); sx, sy = a["x"] + a["width"] / 2, a["y"] + a["height"] / 2; tx, ty = bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2
      await t("touchStart", sx, sy); await pg.wait_for_timeout(450)
      for i in range(1, 13): await t("touchMove", sx + (tx - sx) * i / 12, sy + (ty - sy) * i / 12); await pg.wait_for_timeout(16)
      await t("touchEnd"); await pg.wait_for_timeout(450)
    await hold_to('.tab[data-set="c"]', '.col.left .cb')
    check("hold a tab, drop it on the left column: it's pinned there, the right stays", await vis() == ["c", "b"], await vis())
    check("the pinned tab is marked", await pg.locator('.tab[data-set="c"]').evaluate("e=>e.classList.contains('pin')"))
    await hold_to('.col.right .ch .nm', '.col.left .cb')
    check("hold the right column's header, drop it on the left: the two swap", await vis() == ["b", "c"], await vis())
    await hold_to('.tab[data-stage]', '.col.right .cb')
    check("a tab dropped on the right column shows there", await vis() == ["b", "stage"], await vis())
    await hold_to('.tab[data-set="b"]', '.col.right .cb')
    check("the left one dropped on the right: they swap", await vis() == ["stage", "b"], await vis())
    # ---- search popup
    await pg.click("#find"); await pg.fill("#fdq", "funky")
    names = await pg.evaluate("[...document.querySelectorAll('#fdlist .fd b')].map(b=>b.textContent)")
    wh = await pg.text_content("#fdlist .fd .where")
    check("⌕ opens a search popup over the master list; a result says where the song is", names == ["Play That Funky Music"] and wh == "Not in show", f"{names} {wh}")
    await pg.click("#fdlist .fd"); vis_menu = await pg.locator("#menu").is_visible()
    await pg.click('#menu button:has-text("Add to Set 1")'); await pg.wait_for_timeout(100)
    check("a tap offers what fits (menu shows over the popup); Add to Set 1", vis_menu and 34 in await pg.evaluate("D.pool") and 34 in await slots("a") and "Set 1" in await pg.text_content("#fdlist .fd .where"))
    await pg.fill("#fdq", "valerie"); await pg.click("#fdlist .fd"); await pg.click('#menu button:has-text("Show it")'); await pg.wait_for_timeout(200)
    check("Show it closes the popup and brings its set into view", not await pg.evaluate("document.getElementById('finder').open") and "b" in await vis(), await vis())
    # tap a column's header: it closes, the next tab (not already showing) takes its place
    await pg.click('.col.right .ch .nm'); await pg.wait_for_timeout(100)
    check("tap the right header: it closes, the next tab takes its place", await vis() == ["stage", "c"], await vis())
    await pg.click('.col.left .ch .nm'); await pg.wait_for_timeout(100)
    check("tap the left header: the next tab not already showing fills the left", await vis() == ["a", "c"], await vis())
    await pg.click('.col.left .more'); await pg.keyboard.press("Escape")
    check("the header's ⋯ doesn't close it", await vis() == ["a", "c"], await vis())
    await pg.evaluate("V={left:'stage',right:'b'};save();draw()")
    # ---- + tab
    await pg.click(".tab.add"); await pg.wait_for_timeout(200)
    check("'+' adds Set 4 and shows it on the right", await pg.evaluate("D.sets.length") == 4 and await vis() == ["stage", "s4"], await vis())
    check("a new set gets the first free name", await pg.evaluate("D.sets[3].name") == "Set 4")
    await pg.click('.col[data-key="s4"] .more'); await pg.click('#menu button:has-text("Rename")'); await pg.fill("#rnq", "Closer"); await pg.click("#rnok"); await pg.wait_for_timeout(150)
    check("⋯ → Rename: tab and header show the new name", "Closer" in await pg.text_content('.tab[data-set="s4"]') and "Closer" in await pg.text_content('.col[data-key="s4"] .ch b'))
    # ---- rules a phone needs (headless can't feel them)
    ta = await pg.locator("#board .row").first.evaluate("e=>getComputedStyle(e).touchAction")
    check("rows are pan-y (sideways is ours)", ta == "pan-y", ta)
    doc = await cdp.send("Runtime.evaluate", {"expression": "document"})
    ls = await cdp.send("DOMDebugger.getEventListeners", {"objectId": doc["result"]["objectId"]})
    check("document holds a blocking touchmove listener", any(l["type"] == "touchmove" and not l["passive"] for l in ls["listeners"]))
    await pg.screenshot(path="/tmp/shots/worktable_end.png")
    check("no page errors", not errs, errs)
    await b.close()
  print("ALL PASS" if not fails else f"{len(fails)} FAILED: {fails}")
  raise SystemExit(1 if fails else 0)
asyncio.run(main())

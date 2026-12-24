"""Mockup lab/tabhead.html (stacked folder tabs), from the file, with real touch events: a mouse drag passes where a thumb may not.
Run: python3 lab/tests/mock_tabhead.py   (needs playwright + chromium)"""
import asyncio, pathlib
from playwright.async_api import async_playwright
URL = (pathlib.Path(__file__).resolve().parents[1] / "tabhead.html").as_uri()
fails = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  ({info})" if info else "")); ok or fails.append(name)
STATE = "[LISTS.map(l => l.id).join(''), pinned, front]"

async def main():
  async with async_playwright() as p:
    b = await p.chromium.launch(); c = await b.new_context(viewport={"width":360, "height":640}, has_touch=True, is_mobile=True)
    g = await c.new_page(); errs = []; g.on("pageerror", lambda e: errs.append(str(e))); s = await c.new_cdp_session(g)
    async def swipe(sel, dx, dy, fresh=True):
        if fresh: await g.goto(URL)
        bx = await g.locator(sel).bounding_box(); x, y = bx["x"] + bx["width"] / 2, bx["y"] + bx["height"] / 2
        touch = lambda t, pts: s.send("Input.dispatchTouchEvent", {"type":t, "touchPoints":pts})
        await touch("touchStart", [{"x":x, "y":y}])
        for i in range(1, 7): await touch("touchMove", [{"x":x + dx * i / 6, "y":y + dy * i / 6}])
        await touch("touchEnd", []); await g.wait_for_timeout(200); return await g.evaluate(STATE)
    for part in ("name", "head"):
        r = await swipe(f"#stack .front .{part}", 8, -60); check(f"a 60px flick up on the {part} deletes the front set", r == ["023", 0, 2], str(r))
    await g.click("#undo button"); r = await g.evaluate(STATE); check("Undo puts it back, in front", r == ["0123", 0, 1], str(r))
    r = await swipe("#stack .front .name", 0, -25); check("a 25px nudge does nothing", r == ["0123", 0, 1], str(r))
    r = await swipe("#left .name", 0, -90); check("the Shortlist can't be swiped away", r == ["0123", 0, 1], str(r))
    for part in ("name", "head"):
        r = await swipe(f"#stack .front .{part}", -90, 4); check(f"swipe left on the {part} shows the next set", r == ["0123", 0, 2], str(r))
    r = await swipe("#stack .front .head", 90, 0, fresh=False); check("swipe right on the header goes back", r == ["0123", 0, 1], str(r))
    n = "LISTS.map(l => l.songs.length).join()"
    for col, want in (("#stack .front", "14,9,3,4"), ("#left", "13,10,3,4")):
        r = await swipe(f"{col} .row >> nth=1", -100, 3); got = await g.evaluate(n)
        check(f"swipe a song left in {col}: it goes, the list stays in front", got == want and r == ["0123", 0, 1], f"{got} {r}")
    await g.click("#undo button"); check("Undo puts the song back", await g.evaluate(n) == "14,10,3,4")
    await swipe("#stack .front .row >> nth=1", -30, 0); check("a short song swipe puts it back", await g.evaluate(n) == "14,10,3,4")
    r = await swipe("#stack .front .row >> nth=1", 100, 0); check("swipe right on a song does nothing", await g.evaluate(n) == "14,10,3,4" and r == ["0123", 0, 1])
    await g.click("#stack .col[data-id='3'] .name"); check("tapping a back tab brings it forward", await g.evaluate("front") == 3)
    check("no page errors", not errs, "; ".join(errs))
    await b.close()
  print("\nFAILED: " + ", ".join(fails) if fails else "\nall pass"); raise SystemExit(1 if fails else 0)
asyncio.run(main())

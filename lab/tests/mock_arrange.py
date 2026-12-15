"""Mockup lab/arrange.html: song drags in every layout (touch through CDP, like a finger).
Run: python3 lab/tests/mock_arrange.py   (needs playwright + chromium)"""
import asyncio, pathlib
from playwright.async_api import async_playwright
URL = (pathlib.Path(__file__).resolve().parents[1] / "arrange.html").as_uri()
fails = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  ({info})" if info else "")); ok or fails.append(name)

async def main():
  async with async_playwright() as p:
    b = await p.chromium.launch()
    ctx = await b.new_context(viewport={"width": 390, "height": 780}, device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.goto(URL)
    cdp = await ctx.new_cdp_session(pg)
    async def t(type, x=None, y=None): await cdp.send("Input.dispatchTouchEvent", {"type": type, "touchPoints": [] if x is None else [{"x": x, "y": y}]})
    async def box(sel): return await pg.locator(sel).first.bounding_box()
    async def drag(src, dst, dy=0.5, hold_ms=450, steps=15, wait_end=0):
      # a finger only drops on what it can see: centre the pair in their scroll box (or each in its own), then check
      await pg.evaluate("""([a,b])=>{const A=document.querySelector(a),B=document.querySelector(b),pa=A.closest('.pb'),pbb=B.closest('.pb');
        const centre=(pb,top,bot)=>{if(!pb||pb.scrollHeight<=pb.clientHeight)return;const c=pb.getBoundingClientRect();pb.scrollTop+=(top+bot)/2-(c.top+c.height/2)};
        if(pa&&pa===pbb){const ra=A.getBoundingClientRect(),rb=B.getBoundingClientRect();centre(pa,Math.min(ra.top,rb.top),Math.max(ra.bottom,rb.bottom))}
        else for(const e of [B,A]){const r=e.getBoundingClientRect();centre(e.closest('.pb'),r.top,r.bottom)}}""", [src, dst])
      VIS = "e=>{const r=e.getBoundingClientRect(),pb=e.closest('.pb'),c=pb?pb.getBoundingClientRect():{top:60,bottom:innerHeight-50};return r.top>=Math.max(60,c.top)&&r.bottom<=Math.min(innerHeight-50,c.bottom)}"
      assert await pg.locator(src).first.evaluate(VIS) and await pg.locator(dst).first.evaluate(VIS), f"can't see both {src} and {dst}"
      a = await box(src); bb = await box(dst)
      sx, sy = a["x"] + 40, a["y"] + a["height"] / 2; tx, ty = bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] * dy
      await t("touchStart", sx, sy); await pg.wait_for_timeout(hold_ms)
      for i in range(1, steps + 1): await t("touchMove", sx + (tx - sx) * i / steps, sy + (ty - sy) * i / steps); await pg.wait_for_timeout(16)
      if wait_end: await pg.wait_for_timeout(wait_end)
      await t("touchEnd"); await pg.wait_for_timeout(450)   # the page ignores taps for 400 ms after a drop
    lists = lambda: pg.evaluate("sets.map(x=>x.list.join(','))")
    # Free, Columns: everything visible at once
    await pg.click('#seg button[data-m="free"]')
    await drag('.song[data-id="0"]', '.settile[data-set="2"]', .3)
    check("staging song onto a closed tile goes to its end", (await lists())[1] == "11,14,0", await lists())
    await pg.locator('.settile[data-set="2"]').click()        # open Set 2
    await drag('.settile[data-set="2"] .sl[data-id="0"]', '.settile[data-set="2"] .sl[data-id="11"]', .2)
    check("reorder inside an open set (drop above #1)", (await lists())[1] == "0,11,14", await lists())
    # move down to the MIDDLE (below #2): the end of the list would hide an off-by-one, since the insert clamps there
    await drag('.settile[data-set="2"] .sl[data-id="0"]', '.settile[data-set="2"] .sl[data-id="11"]', .8)
    check("move down inside a set (drop below #2)", (await lists())[1] == "11,0,14", await lists())
    await drag('.song[data-id="1"]', '.settile[data-set="2"] .sl[data-id="14"]', .2)
    check("staging song between two slots", (await lists())[1] == "11,0,1,14", await lists())
    await drag('.settile[data-set="2"] .sl[data-id="1"]', '.settile[data-set="2"] .sl.e', .5)
    check("song onto an empty slot goes to the first empty one", (await lists())[1] == "11,0,14,1", await lists())
    # Set 1 is above the open Set 2, out of sight: hold at the window's top edge until it scrolls into view, then drop
    await pg.locator('.settile[data-set="2"] .sl[data-id="1"]').evaluate("e=>e.scrollIntoView({block:'center'})")
    a = await box('.settile[data-set="2"] .sl[data-id="1"]'); c = await box("#sets>.pb")
    sx, sy = a["x"] + 40, a["y"] + a["height"] / 2; ex, ey = c["x"] + 100, c["y"] + 14
    await t("touchStart", sx, sy); await pg.wait_for_timeout(450)
    for i in range(1, 11): await t("touchMove", sx + (ex - sx) * i / 10, sy + (ey - sy) * i / 10); await pg.wait_for_timeout(16)
    for _ in range(40):
      if await pg.evaluate("document.querySelector('#sets>.pb').scrollTop") == 0: break
      await pg.wait_for_timeout(50)
    tile = await box('.settile[data-set="1"]'); tx, ty = tile["x"] + tile["width"] / 2, tile["y"] + tile["height"] * .6
    for i in range(1, 6): await t("touchMove", ex + (tx - ex) * i / 5, ey + (ty - ey) * i / 5); await pg.wait_for_timeout(16)
    await t("touchEnd"); await pg.wait_for_timeout(450)
    check("set song onto another (closed) set", (await lists())[:2] == ["10,13,1", "11,0,14"], await lists())
    await drag('.settile[data-set="2"] .sl[data-id="14"]', '#staging .song[data-id="5"]', .5)
    check("set song dropped on Staging goes back", (await lists())[1] == "11,0", await lists())
    txt = await pg.text_content('.song[data-id="0"] small')
    check("staging row shows the song's set and slot", "Set 2, #2" in txt, txt)
    # edge-scroll inside the Sets window: Set 3 open below; hold near its bottom edge
    await pg.locator('.settile[data-set="3"]').click()
    pb = pg.locator("#sets>.pb"); top0 = await pb.evaluate("e=>e.scrollTop")
    r = await box("#sets>.pb"); s = await box('.song[data-id="2"]')
    await t("touchStart", s["x"] + 40, s["y"] + 20); await pg.wait_for_timeout(450)
    for i in range(1, 11): await t("touchMove", s["x"] + 40 + (r["x"] + 100 - s["x"] - 40) * i / 10, s["y"] + 20 + (r["y"] + r["height"] - 12 - s["y"] - 20) * i / 10); await pg.wait_for_timeout(16)
    await pg.wait_for_timeout(600); top1 = await pb.evaluate("e=>e.scrollTop"); await t("touchEnd")
    check("Sets window scrolls when a song is held at its bottom edge", top1 > top0 + 20, f"{top0}->{top1}")
    # sheet mode: closed tile still takes a drop
    await pg.click('#seg button[data-m="smooth"]'); await pg.evaluate("scrollTo(0,0)")
    await pg.evaluate("st.openSets={}; drawSets()")     # all sets closed (a tap on each header would do the same)
    await pg.click('#staging>.ph'); await pg.click('#staging>.ph')   # closed, then reopened
    # at half height the sheet hides the set tiles (Show details is open): hold just above the sheet until the page brings Set 1 up
    st_ = await box('#staging'); tile = await box('.settile[data-set="1"]')
    check("Smooth: half sheet hides Set 1 at first (the problem being compared)", tile["y"] + tile["height"] / 2 > st_["y"], f"tile {tile['y']:.0f} sheet {st_['y']:.0f}")
    a = await box('.song[data-id="3"]'); sx, sy = a["x"] + 40, a["y"] + a["height"] / 2; ex, ey = 120, st_["y"] - 20
    await t("touchStart", sx, sy); await pg.wait_for_timeout(450)
    for i in range(1, 11): await t("touchMove", sx + (ex - sx) * i / 10, sy + (ey - sy) * i / 10); await pg.wait_for_timeout(16)
    for _ in range(60):
      tile = await box('.settile[data-set="1"]')
      if tile["y"] + tile["height"] < st_["y"] - 50: break
      await pg.wait_for_timeout(50)
    tx, ty = tile["x"] + tile["width"] / 2, tile["y"] + tile["height"] / 2
    for i in range(1, 6): await t("touchMove", ex + (tx - ex) * i / 5, ey + (ty - ey) * i / 5); await pg.wait_for_timeout(16)
    await t("touchEnd"); await pg.wait_for_timeout(450)
    check("Smooth: edge-scroll above the sheet brings Set 1 up, and the drop lands", (await lists())[0].endswith("3"), await lists())
    check("no page errors", not errs, errs)
    await b.close()
  print("ALL PASS" if not fails else f"{len(fails)} FAILED: {fails}")
asyncio.run(main())

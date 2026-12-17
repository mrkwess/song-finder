"""Mockup lab/stage.html: Rehearse (Stage takes), Dec 17. Phone, touch through CDP; the clock is pinned with window.__t.
Run: python3 lab/tests/mock_stage.py   (needs playwright + chromium; opens the file directly, no server)"""
import asyncio, pathlib
from playwright.async_api import async_playwright
URL = (pathlib.Path(__file__).resolve().parents[1] / "stage.html").as_uri()
T0 = 1797537600000  # 2026-12-17T20:00:00Z
fails = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  ({info})" if info else "")); ok or fails.append(name)

async def main():
  async with async_playwright() as p:
    b = await p.chromium.launch()
    ctx = await b.new_context(viewport={"width": 390, "height": 780}, device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.goto(URL); await pg.wait_for_timeout(200)
    cdp = await ctx.new_cdp_session(pg)
    async def t(type, x=None, y=None): await cdp.send("Input.dispatchTouchEvent", {"type": type, "touchPoints": [] if x is None else [{"x": x, "y": y}]})
    txt = lambda sel: pg.locator(sel).first.inner_text()
    async def at(ms):  # pin the clock to T0 + ms, repaint
        await pg.evaluate(f"window.__t={T0}+{ms}; paint()")
    async def takes(): return await pg.locator("#takelist [data-take]").all_inner_texts()

    # 1. the seeded song: 3 kept takes, the faster one scaled to the current tempo, the gap added
    est = await txt("#est")
    check("Alpha: length from 3 takes scaled to 120 bpm, with the gap", "from 3 takes, scaled to 120 bpm" in est and "3:23" in est and "3:53 in a set" in est, est)
    check("take rows: tempo of each, scaled one shows its scaled length", any("130 bpm" in r and "at 120" in r for r in await takes()), str(await takes()))
    check("idle: Go, no Stop", await pg.locator("#go").count() == 1 and await pg.locator("#stop").count() == 0)

    # 2. a take with a pause: played time excludes the pause (30 s + 30 s of 100 s total = 1:30 played... see below)
    await at(0); await pg.click("#go")
    check("running: Stop, Pause, Retake; no Go", all([await pg.locator(s).count() == 1 for s in ("#stop", "#pause", "#retake")]) and await pg.locator("#go").count() == 0)
    await at(60000); check("timer counts played time", await txt("#timer") == "1:00", await txt("#timer"))
    await pg.click("#pause"); await at(100000)
    check("paused: timer holds at 1:00, Resume shown", await txt("#timer") == "1:00" and await pg.locator("#resume").count() == 1, await txt("#timer"))
    await pg.click("#resume"); await at(130000); await pg.click("#stop")
    rows = await takes()
    check("stop: take kept at 1:30 (the 40 s pause not counted), tempo 120", rows and "1:30" in rows[0] and "120 bpm" in rows[0], str(rows[:1]))
    check("after a take the button reads Again", await txt("#go") == "Again")
    check("1:30 is an outlier next to ~3:23 takes: tagged, and the length still comes from 3", "not counted" in rows[0] and "from 3 takes" in await txt("#est"), await txt("#est"))

    # 3. retake discards the running take and starts another
    await at(200000); await pg.click("#go"); await at(210000); await pg.click("#retake")
    ev = await pg.evaluate("EV.slice(-3).map(r=>r.Event)")
    check("retake logs discard then go", ev[-2:] == ["discard", "go"], str(ev))
    check("retake: one live take, timer restarts", await pg.locator("#stop").count() == 1 and await txt("#timer") == "0:00", await txt("#timer"))
    await at(215000); await pg.click("#stop")   # a 5 s take: too short to count
    rows = await takes()
    check("a 5 s take is kept but tagged not counted", "0:05" in rows[0] and "not counted" in rows[0], str(rows[:1]))
    check("the discarded take is not listed", len(rows) == 5, str(len(rows)))

    # 4. a song can't be switched while a take runs
    await at(300000); await pg.click("#go")
    await pg.locator("[data-song=e2]").click()
    check("switching songs mid-take is refused", await pg.evaluate("cur") == "e0" and "Stop the take first" in await txt("#pilltext"))
    await at(380000); await pg.click("#stop")

    # 5. swipe left discards a take, with Undo
    n0 = len(await takes())
    box = await pg.locator("#takelist [data-take]").first.bounding_box(); y = box["y"] + box["height"] / 2
    await t("touchStart", 340, y)
    for i in range(1, 13):
        await t("touchMove", 340 - i * 22, y); await pg.wait_for_timeout(16)
    await t("touchEnd"); await pg.wait_for_timeout(500)
    check("swipe left discards the take", len(await takes()) == n0 - 1, f"{n0} → {len(await takes())}")
    check("Undo pill appears", "Take discarded" in await txt("#pilltext") and await pg.locator("#pill").is_visible())
    await pg.click("#pillundo"); await pg.wait_for_timeout(100)
    check("Undo brings the take back", len(await takes()) == n0, str(len(await takes())))
    ev = await pg.evaluate("EV.slice(-2).map(r=>r.Event)")
    check("the log only ever grows: discard then undo rows", ev == ["discard", "undo"], str(ev))

    lg = await pg.locator("#log").text_content()
    check("log shows the rows that would go to the sheet (go, stop, discard, undo)", all(w in lg for w in ("go", "stop", "discard", "undo")), lg[:120])

    # 6. a tempo change rescales the old takes instead of dropping them
    await pg.evaluate("song('e0').tempo=124; render()")
    est = await txt("#est")
    check("tempo 124: still counted, now scaled to 124", "scaled to 124 bpm" in est, est)
    check("a 130 bpm take shows its length at 124", any("130 bpm" in r and "at 124" in r for r in await takes()))

    # 7. a song with no tempo records none, and nothing is scaled
    await pg.locator("[data-song=e1]").click(); await at(500000); await pg.click("#go"); await at(560000); await pg.click("#stop")
    r = await takes()
    check("no tempo: take says so, no scaling", "no tempo" in r[0] and "at " not in r[0], str(r[:1]))
    await at(600000); await pg.click("#go"); await at(660000); await pg.click("#stop")
    check("two takes of a tempo-less song count unscaled", "from 2 takes" in await txt("#est") and "scaled" not in await txt("#est"), await txt("#est"))

    # 8. count-in: beats at the song's tempo, the take starts when it ends
    await pg.evaluate("window.__t=null; song('e0').tempo=300; opts.countIn=2; render()")
    await pg.locator("[data-song=e0]").click(); await pg.click("#go"); await pg.wait_for_timeout(120)
    check("count-in shows, no take yet", await pg.evaluate("!!cin") and await pg.locator("#stop").count() == 0)
    await pg.wait_for_timeout(700)
    check("take starts when the count-in ends", await pg.locator("#stop").count() == 1 and not await pg.evaluate("!!cin"))
    await pg.click("#stop")

    check("no page errors", not errs, "; ".join(errs))
    await b.close()
  print("\nFAILED: " + ", ".join(fails) if fails else "\nall pass"); raise SystemExit(1 if fails else 0)
asyncio.run(main())

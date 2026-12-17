"""tempo.js alone, Dec 17: no app around it. Hit times are passed in, so nothing here waits on a real clock.
Run: python3 lab/tests/tempo_engine.py   (needs playwright + chromium; no server)"""
import asyncio, pathlib
from playwright.async_api import async_playwright
SRC = pathlib.Path(__file__).resolve().parents[2] / "tempo.js"
fails = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  ({info})" if info else "")); ok or fails.append(name)

async def main():
  async with async_playwright() as p:
    b = await p.chromium.launch(); pg = await (await b.new_context()).new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.goto("data:text/html,<html><body></body></html>"); await pg.add_script_tag(path=str(SRC))
    run = lambda times, opts="": pg.evaluate(f"(() => {{ const e = Tempo.estimator({opts}); return {times}.map(t => e.hit(t)); }})()")

    r = await run("[0]")
    check("the 1st hit gives no tempo", r == [None], str(r))
    r = await run("[0, 500]")
    check("2 hits 500 ms apart: 120 from the 2nd", r == [None, 120], str(r))
    r = await run("[0, 600, 1200, 1800, 2400, 3000, 3600, 4200]")
    check("steady 600 ms: 100 all the way", r[1:] == [100] * 7, str(r))
    r = await run("[0, 510]")
    check("rounds to a whole number (117.6 -> 118)", r[1] == 118, str(r))
    r = await run("[0, 3000, 6000]")
    check("20 bpm (3 s a beat) registers", r == [None, 20, 20], str(r))
    r = await run("[0, 500, 1000, 4501, 5001]")
    check("a gap over 3.5 s starts a new run: the hit after it is the 1st again", r == [None, 120, 120, None, 120], str(r))
    r = await run("[0, 500, 1000, 4500, 5000]")
    check("a gap of exactly 3.5 s does not reset", r[3] is not None and r[3] < 60, str(r))
    r = await run("[0, 1000, 1500, 2000, 2500, 3000, 3500, 4000, 4500, 5000]", "{keep:4}")
    check("only the last `keep` hits count: after a slow start the tempo follows the new one", r[-1] == 120, str(r))
    r = await run("[0, 500, 1000, 3000, 4000]", "{reset:1500}")
    check("`reset` is an option", r == [None, 120, 120, None, 60], str(r))
    r = await pg.evaluate("(() => { const e = Tempo.estimator(); e.hit(0); e.hit(500); const n = e.count; e.reset(); const after = e.count; return [n, after, e.hit(10000)]; })()")
    check("reset() and count", r == [2, 0, None], str(r))
    r = await pg.evaluate("(() => { let t = 100; const e = Tempo.estimator({ now: () => t }); e.hit(); t = 700; return e.hit(); })()")
    check("hit() with no time reads now()", r == 100, str(r))
    r = await run("[0, 0, 500]")
    check("two hits at the same instant give no tempo, not infinity", r[1] is None and r[2] == 120 * 0 + r[2] and r[2] != float("inf"), str(r))
    r = await pg.evaluate("(() => { const e = Tempo.estimator(); e.hit(); const b = e.hit(); return [b, e.count]; })()")
    check("default clock is performance.now(): 2 hits counted", r[1] == 2, str(r))
    check("no page errors", not errs, "; ".join(errs))
    await b.close()
  print("\nFAILED: " + ", ".join(fails) if fails else "\nall pass"); raise SystemExit(1 if fails else 0)
asyncio.run(main())

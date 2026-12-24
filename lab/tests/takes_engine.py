"""takes.js alone, Dec 24: no page around it. Event rows are written here, so nothing waits on a real clock.
Run: python3 lab/tests/takes_engine.py   (needs playwright + chromium; no server)"""
import asyncio, json, pathlib
from playwright.async_api import async_playwright
SRC = pathlib.Path(__file__).resolve().parents[2] / "takes.js"
fails = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  ({info})" if info else "")); ok or fails.append(name)

T0 = 1_766_000_000_000  # ms
def row(ev, sec, take="", tempo="", entry="e0"):
    from datetime import datetime, timezone
    return {"Run ID": "r", "Entry ID": entry, "Event": ev, "Take": take, "Tempo": tempo,
            "Time": datetime.fromtimestamp((T0 + sec * 1000) / 1000, timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")}

async def main():
  async with async_playwright() as p:
    b = await p.chromium.launch(); pg = await (await b.new_context()).new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.goto("data:text/html,<html><body></body></html>"); await pg.add_script_tag(path=str(SRC))
    ev = lambda js: pg.evaluate(js)
    replay = lambda rows: ev(f"Takes.replay({json.dumps(rows)})")

    t = await replay([row("go", 0, "t1", 120), row("stop", 200, "t1")])
    check("go then stop: one take, 200 s, done, tempo 120", len(t) == 1 and t[0]["played"] == 200 and t[0]["done"] and t[0]["tempo"] == 120, str(t))
    t = await replay([row("go", 0, "t1", 120), row("pause", 50, "t1"), row("resume", 80, "t1"), row("stop", 230, "t1")])
    check("a pause is left out of the time played (230 - 30 = 200)", t[0]["played"] == 200, str(t[0].get("played")))
    t = await replay([row("go", 0, "t1"), row("pause", 50, "t1"), row("stop", 90, "t1")])
    check("stop while paused counts only up to the pause", t[0]["played"] == 50, str(t[0].get("played")))
    t = await replay([row("go", 0, "t1", ""), row("stop", 100, "t1")])
    check("an empty Tempo reads as no tempo", t[0]["tempo"] is None, str(t[0]["tempo"]))
    t = await replay([row("go", 0, "t1"), row("stop", 100, "t1"), row("undo", 101)])
    check("undo pops the stop: the take is running again", not t[0]["done"], str(t[0]))
    t = await replay([row("go", 0, "t1"), row("stop", 100, "t1"), row("discard", 110, "t1")])
    check("discard marks the named take", t[0]["discarded"], str(t[0]))
    t = await replay([row("go", 0, "t1"), row("stop", 100, "t1"), row("discard", 110, "t1"), row("undo", 111)])
    check("undo after discard keeps the take", not t[0]["discarded"], str(t[0]))
    t = await replay([{**row("go", 0, "t1"), "Show ID": "sh-g"}, row("stop", 100, "t1"), row("go", 200, "t2"), row("stop", 300, "t2")])
    check("a take keeps its go row's show (empty with none)", [x["show"] for x in t] == ["sh-g", ""], str([x.get("show") for x in t]))
    t = await replay([row("stop", 5, "t9"), row("pause", 6, "t9"), row("resume", 7, "t9")])
    check("stray rows with no go make no take", t == [], str(t))

    live = await ev(f"Takes.live(Takes.replay({json.dumps([row('go', 0, 't1'), row('stop', 100, 't1'), row('go', 200, 't2')])}))")
    check("live: the last take, still running", live and live["id"] == "t2", str(live))
    live = await ev(f"Takes.live(Takes.replay({json.dumps([row('go', 0, 't1'), row('stop', 100, 't1')])}))")
    check("live: none once stopped", live is None, str(live))
    live = await ev(f"Takes.live(Takes.replay({json.dumps([row('go', 0, 't1'), row('discard', 10, 't1')])}))")
    check("live: none once discarded (Retake)", live is None, str(live))
    pl = await ev(f"(() => {{ const t = Takes.live(Takes.replay({json.dumps([row('go', 0, 't1'), row('pause', 30, 't1')])})); return Takes.played(t, {T0} + 90000); }})()")
    check("played while paused stops at the pause (30)", pl == 30, str(pl))
    pl = await ev(f"(() => {{ const t = Takes.live(Takes.replay({json.dumps([row('go', 0, 't1'), row('pause', 30, 't1'), row('resume', 50, 't1')])})); return Takes.played(t, {T0} + 90000); }})()")
    check("played after resume: 90 - 20 paused = 70", pl == 70, str(pl))

    m = await ev("(() => { const r = Takes.median([200, 210, 205]); return r && [r.s, r.n]; })()")
    check("median of 3 plausible values", m == [205, 3], str(m))
    m = await ev("Takes.median([10, 2000])")
    check("nothing between 45 s and 20 min: null", m is None, str(m))
    m = await ev("(() => { const r = Takes.median([200, 205, 210, 400]); return [r.s, r.n, r.ok(400), r.ok(205)]; })()")
    check("an outlier past 1.6x the median is left out", m == [205, 3, False, True], str(m))
    m = await ev("(() => { const r = Takes.median([45, 1200]); return r && r.n; })()")
    check("45 s and 20 min pass the range, then the 0.6x rule drops 45 (median 1200)", m == 1, str(m))

    rows = [row("go", 0, "t1", 120), row("stop", 202, "t1"), row("go", 600, "t2", 120), row("stop", 808, "t2"),
            row("go", 1200, "t3", 130), row("stop", 1387, "t3"), row("go", 1800, "t4", 120), row("stop", 1810, "t4"),
            row("go", 2400, "t5", 120, "e1"), row("stop", 2600, "t5", entry="e1"), row("go", 3000, "t6", 120), row("discard", 3100, "t6")]
    e = await ev(f"(() => {{ const r = Takes.estimate(Takes.replay({json.dumps(rows)}), 'e0', 120); return {{ s:r.s, n:r.n, kept:r.kept, v:r.mine.map(x => Math.round(x.v * 10) / 10), sc:r.mine.map(x => x.scaled), c:r.mine.map(x => x.counted) }}; }})()")
    check("estimate: only this song's done, kept takes (4 of 6 rows' takes)", e["kept"] == 4, str(e))
    check("estimate: the 130 take is scaled to 120 (187 * 130/120 = 202.6)", e["v"][2] == 202.6 and e["sc"] == [False, False, True, False], str(e))
    check("estimate: a 10 s take is kept but not counted", e["c"] == [True, True, True, False], str(e))
    check("estimate: median of the counted takes, n = 3", e["n"] == 3 and abs(e["s"] - 202.6) < 0.1, str(e))
    e = await ev(f"(() => {{ const r = Takes.estimate(Takes.replay({json.dumps(rows)}), 'e0', null); return [Math.round(r.s), r.mine.some(x => x.scaled)]; }})()")
    check("estimate with no current tempo: nothing scaled", e == [202, False], str(e))
    e = await ev(f"(() => {{ const r = Takes.estimate(Takes.replay({json.dumps(rows)}), 'zz', 120); return [r.n, r.kept, r.s === undefined]; }})()")
    check("estimate for a song with no takes: n 0, nothing kept", e == [0, 0, True], str(e))

    check("no page errors", not errs, "; ".join(errs))
    await b.close()
  print("ALL PASS" if not fails else f"{len(fails)} FAILED"); raise SystemExit(1 if fails else 0)

asyncio.run(main())

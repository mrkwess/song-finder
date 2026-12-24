"""metronome.js alone, Dec 17: no app around it. A fake AudioContext records every click the engine schedules (time, pitch, loudness),
so the beat grid, accent, count-in, live tempo change, volume, stop, and the no-sound cases are checked without a speaker.
Run: python3 lab/tests/metronome_engine.py   (needs playwright + chromium; no server)"""
import asyncio, pathlib
from playwright.async_api import async_playwright
SRC = pathlib.Path(__file__).resolve().parents[2] / "metronome.js"
RHYTHM = SRC.parent / "rhythm.js"
FAKE = """
window.__osc = [];
class FakeAC { constructor() { this.state = window.__acstate || 'running'; this.destination = {}; }
  get currentTime() { return performance.now() / 1000; } resume() {}
  createGain() { const g = { gain: { setValueAtTime() {}, linearRampToValueAtTime(v) { g._v = v; }, exponentialRampToValueAtTime() {} }, connect() {} }; return g; }
  createOscillator() { const o = { frequency: { value: 0 }, connect(g) { o._g = g; }, start(at) { window.__osc.push({ at, freq: o.frequency.value, vol: o._g._v }); }, stop() {} }; return o; } }
window.AudioContext = FakeAC;
"""
NONE = "window.__osc = []; window.AudioContext = undefined; window.webkitAudioContext = undefined;"
SUSP = "window.__acstate = 'suspended';"
fails = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  ({info})" if info else "")); ok or fails.append(name)

async def page(b, init):
    ctx = await b.new_context(); pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.add_init_script(init)
    await pg.goto("data:text/html,<html><body></body></html>"); await pg.add_script_tag(path=str(SRC))
    await pg.evaluate("window.B = []; window.M = Metronome.make(); window.rec = (i, a) => B.push({ i, a, t: performance.now() }); 0")  # trailing 0: evaluate would CALL a function result
    return pg, errs
diffs = lambda xs: [round((b - a), 4) for a, b in zip(xs, xs[1:])]

async def main():
  async with async_playwright() as p:
    b = await p.chromium.launch()

    # 1. the beat grid, accent and loudness
    pg, errs = await page(b, FAKE)
    await pg.evaluate("M.start({ bpm:300, bar:4, volume:0.3, onBeat:rec })"); await pg.wait_for_timeout(2300); await pg.evaluate("M.stop()")
    osc = await pg.evaluate("__osc"); n = len(osc)
    check("clicks scheduled (about 11 in 2.3 s at 300 bpm)", 9 <= n <= 13, str(n))
    d = diffs([o["at"] for o in osc])
    check("one click every 0.200 s, within 2 ms", all(abs(x - 0.2) < 0.002 for x in d), str(d[:6]))
    check("accent (1600 Hz) on beats 0, 4, 8; 1000 Hz elsewhere", [o["freq"] for o in osc] == [1600 if i % 4 == 0 else 1000 for i in range(n)], str([o["freq"] for o in osc]))
    check("volume 0.3 is the peak loudness", all(abs(o["vol"] - 0.3) < 1e-9 for o in osc))
    bt = await pg.evaluate("B")
    check("onBeat fires for every click, indices 0.., accent flag on 0, 4, 8", [x["i"] for x in bt] == list(range(len(bt))) and [x["a"] for x in bt] == [i % 4 == 0 for i in range(len(bt))] and len(bt) == n, f"{len(bt)} vs {n}")
    off = [abs(x["t"] - o["at"] * 1000) for x, o in zip(bt, osc)]
    check("onBeat arrives within 30 ms of its click", max(off) < 30, f"max {max(off):.1f} ms")
    await pg.wait_for_timeout(600)
    check("stop: no beats and no clicks after it", len(await pg.evaluate("B")) == len(bt) and len(await pg.evaluate("__osc")) == n)
    check("running is false after stop", not await pg.evaluate("M.running"))

    # 2. click off: silence, but the beat still comes (the flash follows onBeat)
    await pg.evaluate("__osc.length = 0; B.length = 0; M.start({ bpm:300, click:false, onBeat:rec })"); await pg.wait_for_timeout(900)
    check("click:false makes no sound but onBeat keeps coming", len(await pg.evaluate("__osc")) == 0 and len(await pg.evaluate("B")) >= 4)
    await pg.evaluate("__osc.length = 0; M.set({ click:true })"); await pg.wait_for_timeout(600)
    check("set({click:true}) turns the sound on without a restart", len(await pg.evaluate("__osc")) >= 2 and (await pg.evaluate("B"))[-1]["i"] > 4)
    await pg.evaluate("__osc.length = 0; M.set({ volume:0 })"); await pg.wait_for_timeout(500)
    check("volume 0 is silent", len(await pg.evaluate("__osc")) == 0)
    await pg.evaluate("M.stop()")

    # 3. tempo change while running: no restart, no gap, no double beat
    await pg.evaluate("__osc.length = 0; B.length = 0; M.start({ bpm:300, onBeat:rec })"); await pg.wait_for_timeout(700)
    await pg.evaluate("M.set({ bpm:150 })"); await pg.wait_for_timeout(1500); await pg.evaluate("M.stop()")
    osc = await pg.evaluate("__osc"); d = diffs([o["at"] for o in osc]); fast = [x for x in d if abs(x - 0.2) < 0.003]; slow = [x for x in d if abs(x - 0.4) < 0.003]
    check("after set({bpm:150}) the spacing becomes 0.4 s, nothing in between", len(fast) + len(slow) == len(d) and len(slow) >= 2 and len(fast) >= 2 and d[-1] > 0.39, str(d))
    check("fast spacing comes first, then slow, once (no restart, no jump back)", all(y - x > -0.002 for x, y in zip(d, d[1:])), str(d))
    check("the beat index keeps counting through the change", [x["i"] for x in await pg.evaluate("B")] == list(range(len(osc))))

    # 4. count-in: beats 0..n-1, then beat n is accented, onCountEnd once, the beat goes on
    await pg.evaluate("__osc.length = 0; B.length = 0; window.E = []; M.start({ bpm:300, bar:4, count:3, onBeat:rec, onCountEnd:() => E.push(B.length) })")
    await pg.wait_for_timeout(2000); await pg.evaluate("M.stop()")
    osc = await pg.evaluate("__osc"); E = await pg.evaluate("E")
    check("onCountEnd fires once, right after beat 3's onBeat", E == [4], str(E))
    check("the beat goes on after the count-in", len(osc) >= 8, str(len(osc)))
    check("bar restarts after the count: accents on beats 0, 3, 7 (not 4)", [i for i, o in enumerate(osc) if o["freq"] == 1600][:3] == [0, 3, 7], str([o["freq"] for o in osc][:9]))
    check("the count-in beat grid has no seam", all(abs(x - 0.2) < 0.002 for x in diffs([o["at"] for o in osc])))

    # 4b. click:"count": the count-in beats sound, the beat after them and the rest do not; onBeat keeps coming
    await pg.evaluate("__osc.length = 0; B.length = 0; M.start({ bpm:300, count:2, click:'count', onBeat:rec })"); await pg.wait_for_timeout(1300); await pg.evaluate("M.stop()")
    osc = await pg.evaluate("__osc"); bt = await pg.evaluate("B")
    check('click:"count": exactly the 2 count-in clicks sound (beat 2 and later are silent)', len(osc) == 2 and len(bt) >= 5, f"{len(osc)} clicks, {len(bt)} beats")

    # 5. stop inside onCountEnd (a page that only wanted the count-in)
    await pg.evaluate("B.length = 0; M.start({ bpm:300, count:2, onBeat:rec, onCountEnd:() => M.stop() })"); await pg.wait_for_timeout(1200)
    bt = await pg.evaluate("B")
    check("stop() inside onCountEnd ends it: beats 0, 1, 2 only", [x["i"] for x in bt] == [0, 1, 2] and not await pg.evaluate("M.running"), str([x["i"] for x in bt]))

    # 6. start again restarts at beat 0
    await pg.evaluate("B.length = 0; M.start({ bpm:300, onBeat:rec })"); await pg.wait_for_timeout(500)
    await pg.evaluate("B.length = 0; M.start({ bpm:300, onBeat:rec })"); await pg.wait_for_timeout(250)
    bt = await pg.evaluate("B"); await pg.evaluate("M.stop()")
    check("a second start() begins again at beat 0, and the first run is gone", [x["i"] for x in bt][:2] == [0, 1] and len(bt) <= 3, str([x["i"] for x in bt]))
    check("no page errors (with sound)", not errs, "; ".join(errs))

    # 6b. a cycle from rhythm.js (Dec 23)
    pg, errs = await page(b, FAKE); await pg.add_script_tag(path=str(RHYTHM))
    async def play(js, ms):
        await pg.evaluate("M.stop(); __osc.length = 0; B.length = 0; " + js); await pg.wait_for_timeout(ms)
        osc, bt = await pg.evaluate("__osc"), await pg.evaluate("B"); await pg.evaluate("M.stop()")
        return osc, bt, diffs([o["at"] for o in osc])
    near = lambda xs, ys: len(xs) >= len(ys) and all(abs(x - y) < 0.003 for x, y in zip(xs, ys))
    plain = await play("M.start({ bpm:300, onBeat:rec })", 1500); four = await play("M.start({ bpm:300, cycle:Rhythm.cycle('4/4'), onBeat:rec })", 1500)
    key = lambda r: [(o["freq"], round(o["vol"], 3)) for o in r[0]][:7]
    check("a 4/4 cycle with no pulses is exactly the plain beat: pitch, loudness, spacing, onBeat", key(plain) == key(four) and near(four[2], plain[2][:6]) and [(x["i"], x["a"]) for x in plain[1]][:7] == [(x["i"], x["a"]) for x in four[1]][:7])
    osc, bt, d = await play("M.start({ bpm:300, cycle:Rhythm.cycle('4/4','3+3+2/8','8'), onBeat:rec })", 1900)
    check("3+3+2 with 8ths: a click every half beat", near(d, [0.1] * 12), str(d))
    check("three levels: 1600 on the cycle start, 1000 on groups, quieter pulses", [(o["freq"], round(o["vol"], 2)) for o in osc][:9] == [(1600, .6), (1000, .24), (1000, .24), (1000, .6), (1000, .24), (1000, .24), (1000, .6), (1000, .24), (1600, .6)], str(osc[:9]))
    check("onBeat fires on groups only, index counts groups, accent on the cycle start", [(x["i"], x["a"]) for x in bt][:4] == [(0, True), (1, False), (2, False), (3, True)], str(bt[:4]))
    check("onBeat spacing follows the groups", all(abs(x - y) < 40 for x, y in zip(diffs([x["t"] for x in bt]), [300, 300, 200, 300])), str(diffs([x["t"] for x in bt])))
    await pg.evaluate("window.E = []")
    osc, bt, d = await play("M.start({ bpm:300, count:4, cycle:Rhythm.cycle('4/4','3+3+2/8','8'), onBeat:rec, onCountEnd:() => E.push(B.length) })", 1800)
    check("count-in: four plain beats with no pulses, then the cycle", near(d, [0.2] * 4 + [0.1] * 4) and await pg.evaluate("E") == [5] and [o["freq"] for o in osc][:5] == [1600, 1000, 1000, 1000, 1600], str(d))
    osc, bt, d = await play("M.start({ bpm:300, count:3, cycle:Rhythm.cycle('7/8','3+2+2'), onBeat:rec })", 1500)
    check("7/8 counts its groups", near(d, [0.3, 0.2, 0.2, 0.3]), str(d))
    for first in ("cycle:Rhythm.cycle('4/4')", "bar:4"):
        await pg.evaluate("M.stop(); __osc.length = 0; M.start({ bpm:300, " + first + " })"); await pg.wait_for_timeout(300)
        await pg.evaluate("M.set({ cycle:Rhythm.cycle('4/4',null,'8') })"); await pg.wait_for_timeout(1100)
        d = diffs([o["at"] for o in await pg.evaluate("__osc")]); await pg.evaluate("M.stop()")
        check(f"a new cycle set over {first.split(':')[0]} waits for the next cycle start", near(d, [0.2] * 4 + [0.1] * 4), str(d))
    await pg.evaluate("window.V = []; M.start({ bpm:300, cycle:Rhythm.cycle('4/4',null,'8'), voice:(c, at, level, v) => V.push(level) })"); await pg.wait_for_timeout(500)
    await pg.evaluate("M.stop()")
    check("voice replaces the beep and gets each click's level", (await pg.evaluate("V"))[:4] == [3, 1, 2, 1] and not errs, str(await pg.evaluate("V")) + "; ".join(errs))

    # 7. no sound possible: suspended context, and no AudioContext at all. The beat and the count-in still arrive.
    for name, init in (("suspended context", FAKE + SUSP), ("no AudioContext", NONE)):
        pg, errs = await page(b, init)
        await pg.evaluate("window.E = []; M.start({ bpm:300, count:2, onBeat:rec, onCountEnd:() => E.push(performance.now()) })"); await pg.wait_for_timeout(1000)
        bt = await pg.evaluate("B"); E = await pg.evaluate("E"); await pg.evaluate("M.stop()")
        check(f"{name}: no clicks, beats on a 0.2 s grid, count-in ends on time", len(await pg.evaluate("__osc")) == 0 and len(bt) >= 4 and all(abs(x - 200) < 40 for x in diffs([y["t"] for y in bt])) and len(E) == 1 and abs((E[0] - bt[0]["t"]) - 400) < 60,
              f"{len(bt)} beats, count end {E[0] - bt[0]['t'] if E else None}")
        check(f"{name}: no page errors", not errs, "; ".join(errs))
    await b.close()
  print("\nFAILED: " + ", ".join(fails) if fails else "\nall pass"); raise SystemExit(1 if fails else 0)
asyncio.run(main())

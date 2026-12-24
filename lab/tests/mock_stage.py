"""Mockup lab/stage.html: Rehearse (Stage takes), Dec 17. Phone, touch through CDP; the clock is pinned with window.__t.
Run: python3 lab/tests/mock_stage.py   (needs playwright + chromium; opens the file directly, no server)"""
import asyncio, pathlib
from playwright.async_api import async_playwright
URL = (pathlib.Path(__file__).resolve().parents[1] / "stage.html").as_uri()
T0 = 1797537600000  # 2026-12-17T20:00:00Z
FAKE_AC = """window.__osc = []; class FakeAC { constructor() { this.state = 'running'; this.destination = {}; } get currentTime() { return performance.now() / 1000; } resume() {}
  createGain() { const g = { gain: { setValueAtTime() {}, linearRampToValueAtTime(v) { g._v = v; }, exponentialRampToValueAtTime() {} }, connect() {} }; return g; }
  createOscillator() { const o = { frequency: { value: 0 }, connect(g) { o._g = g; }, start(at) { window.__osc.push({ at, freq: o.frequency.value, vol: o._g._v }); }, stop() {} }; return o; } }
window.AudioContext = FakeAC;
// the clicks are noise bursts (clicks.js): __osc records each one's start, filter frequency and peak loudness
FakeAC.prototype.createBuffer = (ch, len) => ({ getChannelData: () => new Float32Array(len) });
FakeAC.prototype.createBiquadFilter = () => { const f = { frequency: { value: 0 }, Q: { value: 0 }, connect(g) { f._g = g; } }; return f; };
FakeAC.prototype.createBufferSource = function () { const s = { connect(f) { s._f = f; }, start(at) { window.__osc.push({ at, freq: s._f.frequency.value, vol: s._f._g._v, type: s._f.type }); }, stop() {} }; return s; };
FakeAC.prototype.sampleRate = 44100; FakeAC.prototype.close = function () { this.closed = true; };
FakeAC.prototype.createMediaStreamSource = function () { return { connect() {}, disconnect() {} }; };
FakeAC.prototype.createScriptProcessor = function () { const n = { connect() {}, disconnect() {}, onaudioprocess: null }; window.__proc = n; return n; };
window.__tracks = []; window.__deny = false;
Object.defineProperty(navigator, 'mediaDevices', { configurable: true, value: { getUserMedia: async () => { if (window.__deny) throw new Error('denied'); const t = { stopped: false, stop() { t.stopped = true; } }; window.__tracks.push(t); return { getTracks: () => [t] }; } } });
window.feed = (x) => { for (let i = 0; i < x.length; i += 512) { const b = x.subarray(i, i + 512); window.__proc && window.__proc.onaudioprocess && window.__proc.onaudioprocess({ inputBuffer: { getChannelData: () => b } }); } };
window.clap = (secs, hits) => { const sr = 44100, x = new Float32Array(Math.round(secs * sr)); let s = 1; const r = () => { s = (s * 16807) % 2147483647; return s / 2147483647 - 0.5; };
  for (let i = 0; i < x.length; i++) x[i] = 0.004 * r();
  for (const ms of hits) { const s0 = Math.round(ms / 1000 * sr); for (let j = 0; j < 2000 && s0 + j < x.length; j++) x[s0 + j] += 0.8 * r() * Math.exp(-j / 350); }
  return x; };"""
fails = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  ({info})" if info else "")); ok or fails.append(name)

async def main():
  async with async_playwright() as p:
    b = await p.chromium.launch()
    ctx = await b.new_context(viewport={"width": 390, "height": 780}, device_scale_factor=2, has_touch=True, is_mobile=True)
    await ctx.add_init_script(FAKE_AC)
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

    # 9. the audible click (Dec 17): Off by default; Count = the count-in beats only; Take = the whole take, beat 1 higher; muted at a demo speed
    await pg.evaluate("window.__t=null; song('e0').tempo=300; opts.countIn=2; opts.click='Off'; opts.flash=true; render(); __osc.length=0")
    await pg.locator("[data-song=e0]").click(); await pg.click("#go"); await pg.wait_for_timeout(900); await pg.click("#stop")
    check("click Off: no sound, flash only", await pg.evaluate("__osc.length") == 0)
    await pg.evaluate("opts.click='Count'; render(); __osc.length=0")
    await pg.click("#go"); await pg.wait_for_timeout(900); await pg.click("#stop"); await pg.wait_for_timeout(300)
    check("click Count: the 2 count-in clicks only, none in the take", await pg.evaluate("__osc.length") == 2, str(await pg.evaluate("__osc.length")))
    await pg.evaluate("opts.click='Take'; opts.vol=5; render(); __osc.length=0")
    await pg.click("#go"); await pg.wait_for_timeout(1500); osc = await pg.evaluate("__osc"); await pg.click("#stop"); await pg.wait_for_timeout(400)
    after = await pg.evaluate("__osc.length")
    check("click Take: count-in then the take keep one steady beat, beat 1 of the take accented (Stick 4200 Hz)", len(osc) >= 6 and all(abs(b["at"] - a["at"] - 0.2) < 0.003 for a, b in zip(osc, osc[1:])) and osc[2]["freq"] == 4200 and osc[1]["freq"] == 3000 and osc[3]["freq"] == 3000, str([o["freq"] for o in osc]))
    check("volume 5 on Stick: beat 1 at 1.0, the other beats at 0.75", all(abs(o["vol"] - (1 if o["freq"] == 4200 else 0.75)) < 1e-9 for o in osc), str([o["vol"] for o in osc]))
    check("Stop silences the click", after == len(await pg.evaluate("__osc")) and not await pg.evaluate("MET.running"))
    await pg.click("#go"); await pg.wait_for_timeout(700); await pg.click("#pause"); await pg.wait_for_timeout(100); n1 = await pg.evaluate("__osc.length"); await pg.wait_for_timeout(600)
    check("Pause silences the click", await pg.evaluate("__osc.length") == n1 and not await pg.evaluate("MET.running"))
    await pg.click("#resume"); await pg.wait_for_timeout(500)
    check("Resume starts it again", await pg.evaluate("__osc.length") > n1 and await pg.evaluate("MET.running"))
    await pg.click("#retake"); await pg.wait_for_timeout(150)
    check("Retake restarts the beat (count-in again)", await pg.evaluate("!!cin && MET.running"))
    await pg.wait_for_timeout(900)
    check("after Retake the count-in runs and the new take starts when it ends", await pg.locator("#stop").count() == 1 and not await pg.evaluate("!!cin"))
    await pg.click("#stop")
    await pg.evaluate("document.getElementById('speed').value='10'; document.getElementById('speed').dispatchEvent(new Event('change')); __osc.length=0")
    await pg.click("#go"); await pg.wait_for_timeout(900)
    check("demo clock x10: click muted, note shown, flash still runs", await pg.evaluate("__osc.length") == 0 and "muted" in await pg.evaluate("document.getElementById('clicknote').textContent") and await pg.evaluate("MET.running"))
    await pg.click("#stop")
    await pg.evaluate("document.getElementById('speed').value='1'; document.getElementById('speed').dispatchEvent(new Event('change')); song('e1').tempo=null; opts.countIn=2; opts.click='Take'; __osc.length=0; cur='e1'; render()")
    await pg.click("#go"); await pg.wait_for_timeout(1700); n = await pg.evaluate("__osc.length"); await pg.wait_for_timeout(700)
    ms = await pg.evaluate("__osc.map(o=>o.at*1000)"); await pg.click("#stop")
    check("no tempo: count-in at 90 (0.667 s apart) plus the take's first beat, then silence", n == 3 and len(ms) == 3 and all(abs(b - a - 667) < 4 for a, b in zip(ms, ms[1:])), str(ms))
    check("no tempo: the note says why the take has no click", "no tempo" in await pg.evaluate("document.getElementById('clicknote').textContent"))

    # 9b. sound, meter, grouping and pulse (rhythm step 4)
    await pg.evaluate("document.getElementById('speed').value='1'; document.getElementById('speed').dispatchEvent(new Event('change')); cur='e0'; song('e0').tempo=300; opts.countIn=0; opts.click='Take'; opts.vol=3; buildTempo(); render(); document.getElementById('opts').open=true")
    now_of = lambda label: pg.locator(f'[role=spinbutton][aria-label^="{label}"], [aria-label^="{label}"] .rv').first
    async def picked(*names):  # each picker's current value (its neighbours are in the text too)
        return [await pg.locator(".pk", has=pg.locator(f"b:text-is('{n}')")).locator("[aria-valuetext]").get_attribute("aria-valuetext") for n in names]
    v = await picked("Sound", "Meter", "Grouping", "Pulse")
    check("Sound starts on Stick; Meter 4/4, Grouping 1+1+1+1/4, Pulse Off", v == ["Stick", "4/4", "1+1+1+1/4", "Off"], str(v))
    async def step(name, times=1):  # the ^ arrow of the picker under this heading
        for _ in range(times):
            await pg.locator(".pk", has=pg.locator(f"b:text-is('{name}')")).locator(".rb").first.click(); await pg.wait_for_timeout(120)
        await pg.wait_for_timeout(900)
    async def clicks(ms=1400):
        await pg.evaluate("__osc.length=0"); await pg.click("#go"); await pg.wait_for_timeout(ms); o = await pg.evaluate("__osc"); await pg.click("#stop"); await pg.wait_for_timeout(200); return o
    await step("Sound")
    o = await clicks(600)
    check("the next sound up is Dry, and it is what plays", await pg.evaluate("opts.sound") == "Dry" and o and all(x["type"] == "highpass" for x in o), str(o[:2]))
    check("the sound is remembered on the phone", await pg.evaluate("localStorage.getItem('rehearse.click')") == "Dry")
    await step("Grouping")
    await step("Pulse")
    check("pickers set this song's grouping and pulse", await pg.evaluate("[song('e0').grouping, song('e0').pulse]") == ["3+3+2/8", "8"], str(await pg.evaluate("[song('e0').grouping, song('e0').pulse]")))
    o = await clicks()
    gaps = [b["at"] - a["at"] for a, b in zip(o, o[1:])]
    check("3+3+2 with 8ths: a click every half beat, three loudnesses", len(o) >= 9 and all(abs(x - 0.1) < 0.003 for x in gaps) and len({round(x["vol"], 4) for x in o}) == 3, str([round(x["vol"], 2) for x in o][:9]))
    await pg.locator("[data-song=e1]").click()
    v = await picked("Grouping", "Pulse")
    check("another song keeps its own: 4/4, Pulse Off", v == ["1+1+1+1/4", "Off"], str(v))
    await pg.locator("[data-song=e0]").click()
    check("back on the first song its grouping is still there", await picked("Grouping") == ["3+3+2/8"])
    await step("Meter", 3)
    check("changing the meter offers that meter's groupings", await pg.evaluate("[song('e0').meter, song('e0').grouping]") == ["6/8", ""] and await picked("Grouping") == ["3+3/8"], str(await picked("Meter", "Grouping")))
    await pg.evaluate("__osc.length=0"); await pg.click("#go"); await pg.wait_for_timeout(500); await pg.evaluate("song('e0').meter='4/4'; song('e0').pulse='off'; render()"); await pg.wait_for_timeout(900); o = await pg.evaluate("__osc"); await pg.click("#stop")
    check("a rhythm change mid-take applies without restarting the click", len(o) >= 7 and all(b["at"] > a["at"] for a, b in zip(o, o[1:])) and abs((o[-1]["at"] - o[-2]["at"]) - 0.2) < 0.003 and abs((o[1]["at"] - o[0]["at"]) - 0.2 / 3) < 0.003, str([round(b["at"] - a["at"], 2) for a, b in zip(o, o[1:])]))
    await pg.reload(); await pg.wait_for_timeout(300)
    check("after a reload the sound is still Dry", await pg.evaluate("opts.sound") == "Dry")
    await pg.evaluate("localStorage.removeItem('rehearse.click')"); await pg.reload(); await pg.wait_for_timeout(300)

    # the pitch pipe (tone.js): one button for the current song, rebuilt with the tempo controls, never stacked
    await pg.evaluate("cur='e2'; buildTempo(); buildTempo(); render()")
    check("one pitch-pipe button, naming the song's key, and one Tap button", await pg.locator("#toneSlot .tonebtn").all_inner_texts() == ["\u266a B\u266d"] and await pg.locator("#tapbtn").count() == 1)

    # 10. tap tempo (Dec 17): tempo.js turns real taps into a bpm; the wheel follows; locked during a take; the take's tempo is the one at Go
    await pg.evaluate("document.getElementById('speed').value='1'; document.getElementById('speed').dispatchEvent(new Event('change')); opts.countIn=0; opts.click='Off'; cur='e0'; song('e0').tempo=100; buildTempo(); render()")
    tapb = pg.locator("#tapbtn")
    check("a Tap button sits beside the tempo wheel", await tapb.count() == 1 and await pg.evaluate("document.getElementById('tempoSlot').contains(document.getElementById('tapbtn'))"))
    for i in range(4):
        await tapb.dispatch_event("pointerdown"); await pg.wait_for_timeout(500)
    bpm = await pg.evaluate("song('e0').tempo")
    check("4 taps about 0.5 s apart set about 120 bpm at once (no wait for the wheel to save)", 112 <= bpm <= 128, str(bpm))
    check("the wheel shows the tapped number", abs(int(await pg.locator("#tempoSlot .roller [aria-valuenow]").first.get_attribute("aria-valuenow")) - bpm) <= 1, str(await pg.locator("#tempoSlot .roller [aria-valuenow]").first.get_attribute("aria-valuenow")))
    check("the button counts the taps in dots (4 at most)", (await tapb.inner_text()).strip() == "Tap \u2022\u2022\u2022\u2022", await tapb.inner_text())
    await pg.evaluate("song('e2').tempo=96"); await pg.locator("[data-song=e2]").click(); await tapb.dispatch_event("pointerdown"); await pg.wait_for_timeout(100)
    check("changing song starts the taps over: one tap on the next song changes nothing", await pg.evaluate("song('e2').tempo") == 96)
    await pg.locator("[data-song=e0]").click()
    for i in range(3):
        await tapb.dispatch_event("pointerdown"); await pg.wait_for_timeout(500)
    tapped = await pg.evaluate("song('e0').tempo"); await pg.click("#go"); await pg.wait_for_timeout(150)
    check("Go right after tapping records the tapped tempo, not the wheel's old one", await pg.evaluate("EV.filter(r => r.Event === 'go').at(-1).Tempo") == tapped, str(tapped))
    check("during a take the tempo wheel and Tap are locked", await pg.evaluate("document.getElementById('tempoSlot').inert"))
    await pg.evaluate("tap(); tap(); tap()")
    check("a tap during a take changes nothing", await pg.evaluate("song('e0').tempo") == tapped)
    await pg.click("#stop")
    check("after Stop they unlock", not await pg.evaluate("document.getElementById('tempoSlot').inert"))

    # 11. Listen (Dec 17): the phone mic hears a count-off; listen.js times the hits; tempo.js reads them; the wheel follows. The mic here is a fake that is fed sound by the test.
    await pg.evaluate("cur='e0'; song('e0').tempo=100; buildTempo(); render(); __tracks.length = 0; __proc = null")
    lb = pg.locator("#listenbtn")
    check("a Listen button sits beside Tap", await lb.count() == 1 and (await lb.inner_text()).strip() == "Listen")
    await lb.click(); await pg.wait_for_timeout(100)
    check("pressing it opens the mic and the button says so", await pg.evaluate("LISTEN.running") and (await lb.inner_text()).startswith("Listening"), await lb.inner_text())
    await pg.evaluate("feed(clap(4, [300, 800, 1300, 1800]))"); heard = await pg.evaluate("song('e0').tempo")
    check("4 claps 500 ms apart set 120 bpm", heard == 120, str(heard))
    check("the wheel shows it and the button counts the hits", await pg.locator("#tempoSlot .roller [aria-valuenow]").first.get_attribute("aria-valuenow") == "120" and (await lb.inner_text()).strip() == "Listening \u2022\u2022\u2022\u2022", await lb.inner_text())
    await pg.evaluate("feed(clap(1.0, []))"); on = await pg.evaluate("LISTEN.running"); await pg.evaluate("feed(clap(0.5, []))")
    check("it stops itself 3.5 s after the last hit, the button goes back to Listen and the mic is let go", on and not await pg.evaluate("LISTEN.running") and (await lb.inner_text()).strip() == "Listen" and await pg.evaluate("__tracks.every(t => t.stopped)"))
    check("hearing something is not an error: no 'heard nothing' pill", await pg.locator("#pill").evaluate("e => getComputedStyle(e).display") == "none")
    await lb.click(); await pg.wait_for_timeout(100); await pg.evaluate("feed(clap(9, []))")
    check("a Listen that hears nothing says so", "Heard nothing" in await pg.locator("#pilltext").inner_text(), await pg.locator("#pilltext").inner_text())
    await pg.evaluate("__deny = true"); await lb.click(); await pg.wait_for_timeout(150)
    check("microphone refused: the pill says so and nothing is running", "microphone" in (await pg.locator("#pilltext").inner_text()).lower() and not await pg.evaluate("LISTEN.running"), await pg.locator("#pilltext").inner_text())
    await pg.evaluate("__deny = false"); await lb.click(); await pg.wait_for_timeout(100); await lb.click(); await pg.wait_for_timeout(50)
    check("pressing Listen again while it listens stops it", not await pg.evaluate("LISTEN.running") and (await lb.inner_text()).strip() == "Listen")
    await lb.click(); await pg.wait_for_timeout(100); await tapb.dispatch_event("pointerdown"); await pg.wait_for_timeout(50)
    check("pressing Tap while listening stops listening", not await pg.evaluate("LISTEN.running"))
    await pg.evaluate("song('e0').tempo=100; buildTempo(); render()"); lb = pg.locator("#listenbtn"); await lb.click(); await pg.wait_for_timeout(100)
    await pg.locator("[data-song=e2]").click(); await pg.wait_for_timeout(100)
    check("choosing another song while listening stops listening and the mic is let go", not await pg.evaluate("LISTEN.running") and await pg.evaluate("__tracks.at(-1).stopped") and (await pg.locator("#listenbtn").inner_text()).strip() == "Listen")
    await pg.locator("[data-song=e0]").click(); await pg.wait_for_timeout(100)
    await pg.evaluate("song('e0').tempo=100; buildTempo(); render()"); lb = pg.locator("#listenbtn"); await lb.click(); await pg.wait_for_timeout(100); await pg.evaluate("feed(clap(2, [300, 800, 1300, 1800]))")
    await pg.click("#go"); await pg.wait_for_timeout(120)
    check("Go while listening stops it, and the take records the tempo that was heard", not await pg.evaluate("LISTEN.running") and await pg.evaluate("EV.filter(r => r.Event === 'go').at(-1).Tempo") == 120)
    check("during a take Listen is locked too", await pg.evaluate("document.getElementById('tempoSlot').inert"))
    await pg.evaluate("listenToggle()"); await pg.wait_for_timeout(100)
    check("a press that gets through the lock does not open the mic", not await pg.evaluate("LISTEN.running"))
    await pg.click("#stop")

    check("no page errors", not errs, "; ".join(errs))
    await b.close()
  print("\nFAILED: " + ", ".join(fails) if fails else "\nall pass"); raise SystemExit(1 if fails else 0)
asyncio.run(main())

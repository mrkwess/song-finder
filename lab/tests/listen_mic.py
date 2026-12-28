"""listen.js microphone wrapper, Dec 17: a fake getUserMedia and a fake AudioContext, so the wiring is checked with no microphone and no waiting:
what is asked of the mic, hits stamped from the sample count, the stop rules, the mic let go, no feedback path, and every way it can fail.
Then once for real: Chromium's fake microphone plays a generated clip of claps 500 ms apart (a real stream, a real ScriptProcessor).
Run: python3 lab/tests/listen_mic.py   (needs playwright + chromium; no server)"""
import asyncio, pathlib, struct, wave, tempfile, math, random
from playwright.async_api import async_playwright
ROOT = pathlib.Path(__file__).resolve().parents[2]
fails = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  ({info})" if info else "")); ok or fails.append(name)
FAKE = """
window.LOG = []; window.CALLS = 0; window.TRACKS = []; window.DENY = false;
window.mkTrack = () => { const t = { stopped: false, stop() { t.stopped = true; } }; TRACKS.push(t); return t; };
window.fakeGum = async (c) => { LOG.push(['gum', JSON.stringify(c)]); CALLS++; if (DENY) throw new Error('denied'); const t = mkTrack(); return { getTracks: () => [t] }; };
class FakeAC { constructor() { this.sampleRate = 44100; this.state = window.__state || 'running'; this.destination = { name: 'dest' }; window.AC = this; this.closed = false; }
  resume() { LOG.push(['resume']); } close() { this.closed = true; }
  createMediaStreamSource() { const n = { name: 'src', connect(x) { LOG.push(['connect', 'src', x.name]); }, disconnect() {} }; return n; }
  createScriptProcessor(size) { const n = { name: 'proc', size, connect(x) { LOG.push(['connect', 'proc', x.name]); }, disconnect() { n.gone = true; } }; window.PROC = n; return n; }
  createGain() { const n = { name: 'gain', gain: { value: 1 }, connect(x) { LOG.push(['connect', 'gain', x.name, n.gain.value]); }, disconnect() {} }; return n; } }
window.AudioContext = FakeAC;
window.feed = (x) => { for (let i = 0; i < x.length; i += 512) { const b = x.subarray(i, i + 512); PROC.onaudioprocess && PROC.onaudioprocess({ inputBuffer: { getChannelData: () => b } }); } };
window.clap = (secs, hits) => { const sr = 44100, x = new Float32Array(Math.round(secs * sr)); let s = 1; const r = () => { s = (s * 16807) % 2147483647; return s / 2147483647 - 0.5; };
  for (let i = 0; i < x.length; i++) x[i] = 0.004 * r();
  for (const ms of hits) { const s0 = Math.round(ms / 1000 * sr); for (let j = 0; j < 2000 && s0 + j < x.length; j++) x[s0 + j] += 0.8 * r() * Math.exp(-j / 350); }
  return x; };
window.H = []; window.ENDS = [];
window.mk = (o) => { H = []; ENDS = []; return Listen.mic({ getUserMedia: fakeGum, onHit: ms => H.push(ms), onEnd: w => ENDS.push(w), ...(o || {}) }); };
0
"""

async def main():
  async with async_playwright() as p:
    b = await p.chromium.launch(args=["--use-fake-ui-for-media-stream"])
    ctx = await b.new_context(); pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.goto("data:text/html,<html><body></body></html>")
    await pg.add_script_tag(path=str(ROOT / "mic.js")); await pg.add_script_tag(path=str(ROOT / "listen.js")); await pg.evaluate(FAKE); ev = pg.evaluate

    # 1. wiring and what is asked of the microphone
    await ev("window.M = mk(); 0"); r = await ev("M.start()")
    check("start() resolves true and the mic is running", r is True and await ev("M.running"))
    gum = await ev("LOG.find(l => l[0] === 'gum')[1]")
    check("it asks for audio with echo cancelling, noise suppression and auto-gain all off", all(f'"{k}":false' in gum for k in ("echoCancellation", "noiseSuppression", "autoGainControl")), gum)
    log = await ev("LOG.filter(l => l[0] === 'connect')")
    check("graph: mic -> processor -> gain(0) -> speakers; the mic never reaches the speakers directly", log == [["connect", "src", "proc"], ["connect", "proc", "gain"], ["connect", "gain", "dest", 0]], str(log))
    check("a second start() while running does nothing (one mic request)", await ev("M.start()") is True and await ev("CALLS") == 1)

    # 2. hits come out stamped from the sample count
    await ev("feed(clap(4, [300, 800, 1300, 1800]))")
    h = await ev("H")
    check("4 claps 500 ms apart: 4 hits stamped 300, 800, 1300, 1800 ms (within 4 ms)", len(h) == 4 and all(abs(a - w) <= 4 for a, w in zip(h, [300, 800, 1300, 1800])), str(h))
    check("still listening while the hits are recent", await ev("M.running"))

    # 3. stops itself after 3.5 s of silence, and lets go of the mic
    await ev("feed(clap(1.0, []))"); still = await ev("M.running")      # the 4 s of sound above ends 2.2 s after the last hit; +1.0 s = 3.2 s
    await ev("feed(clap(0.5, []))")
    check("3.2 s after the last hit: still on; past 3.5 s: it stops itself", still and not await ev("M.running") and await ev("ENDS") == ["idle"], str(await ev("ENDS")))
    check("the microphone track is stopped and the context closed", await ev("TRACKS.every(t => t.stopped) && AC.closed"))
    check("the processor no longer hears anything after the stop", await ev("PROC.onaudioprocess") is None and await ev("PROC.gone === true"))
    n = len(await ev("H")); await ev("feed(clap(1, [300]))")
    check("a hit after the stop is not reported", len(await ev("H")) == n)

    # 4. no hit at all: it gives up after 8 s, not 3.5
    await ev("window.M = mk(); 0"); await ev("M.start()"); await ev("feed(clap(7.5, []))"); a = await ev("M.running"); await ev("feed(clap(1, []))")
    check("no hit at all: still waiting at 7.5 s, gives up past 8 s (the first count-off may be late)", a and not await ev("M.running") and await ev("ENDS") == ["idle"])

    # 5. stop() and every way it fails
    await ev("window.M = mk(); 0"); await ev("M.start()"); await ev("M.stop()")
    check("stop() ends it with reason 'stopped' and lets the mic go", not await ev("M.running") and await ev("ENDS") == ["stopped"] and await ev("TRACKS.at(-1).stopped"))
    await ev("window.M = mk(); DENY = true; 0"); r = await ev("M.start()")
    check("permission denied: start() resolves false, ends with 'denied', nothing running", r is False and not await ev("M.running") and await ev("ENDS") == ["denied"])
    await ev("DENY = false; window.M = mk(); 0"); pr = await ev("(async () => { const p = M.start(); M.stop(); return [await p, M.running, ENDS]; })()")
    check("stopped while the permission prompt is still open: the stream that arrives is let go at once", pr[0] is False and pr[1] is False and await ev("TRACKS.at(-1).stopped"), str(pr))
    u = await ev("(async () => { const m = Listen.mic({ getUserMedia: null, AudioContext: null, onEnd: w => (window.U = w) }); const r = await m.start(); return [r, window.U]; })()")
    check("no microphone support: start() resolves false, ends with 'unsupported'", u[0] is False and u[1] == "unsupported", str(u))
    await ev("window.__state = 'suspended'; window.M = mk(); LOG.length = 0; 0"); await ev("M.start()")
    check("a suspended context (iOS) is resumed inside start()", await ev("LOG.some(l => l[0] === 'resume')")); await ev("M.stop(); window.__state = null; 0")
    # a start after a stop works again
    await ev("window.M = mk(); 0"); await ev("M.start()"); await ev("M.stop()"); r = await ev("M.start()")
    check("it can be started again after a stop", r is True and await ev("M.running")); await ev("M.stop()")
    check("no page errors (fake part)", not errs, "; ".join(errs))
    await b.close()

    # 6. once for real: Chromium's fake microphone plays a clip of claps 500 ms apart (looping), through the real getUserMedia and ScriptProcessor
    sr = 44100; rnd = random.Random(3); frames = []
    for i in range(sr * 4):
        t = i / sr; x = 0.004 * (rnd.random() - 0.5)
        for k in range(8):
            d = i - round((0.25 + 0.5 * k) * sr)
            if 0 <= d < 2000: x += 0.7 * (rnd.random() - 0.5) * math.exp(-d / 350)
        frames.append(max(-1, min(1, x)))
    wav = pathlib.Path(tempfile.mkdtemp()) / "claps.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(b"".join(struct.pack("<h", int(v * 32767)) for v in frames))
    async with async_playwright() as p2:
        b2 = await p2.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", f"--use-file-for-fake-audio-capture={wav}"])
        c2 = await b2.new_context(permissions=["microphone"]); pg2 = await c2.new_page(); errs2 = []; pg2.on("pageerror", lambda e: errs2.append(str(e)))
        await pg2.route("http://localhost/**", lambda r: r.fulfill(body="<html><body></body></html>", content_type="text/html"))   # localhost counts as a secure page, which getUserMedia needs
        await pg2.goto("http://localhost/"); await pg2.add_script_tag(path=str(ROOT / "mic.js")); await pg2.add_script_tag(path=str(ROOT / "listen.js")); await pg2.add_script_tag(path=str(ROOT / "tempo.js"))
        res = await pg2.evaluate("""(async () => { const e = Tempo.estimator(), hits = [], bpms = []; const m = Listen.mic({ onHit: ms => { hits.push(ms); bpms.push(e.hit(ms)); }, onEnd: w => (window.END = w) });
          const ok = await m.start(); await new Promise(r => setTimeout(r, 3300)); const n = hits.length, still = m.running; m.stop(); return { ok, n, hits, last: bpms.filter(x => x).at(-1), still, end: window.END }; })()""")
        check("real fake-microphone stream: it started and heard the clip", res["ok"] is True and res["n"] >= 5, str(res["n"]))
        gaps = [round(b - a) for a, b in zip(res["hits"], res["hits"][1:])]
        check("the claps come out about 500 ms apart (the clip loops, so the gaps stay 500)", len(gaps) >= 4 and all(abs(g - 500) <= 6 for g in gaps), str(gaps))
        check("fed to tempo.js that reads as 120 bpm (+-1)", res["last"] is not None and abs(res["last"] - 120) <= 1, str(res["last"]))
        check("no page errors (real part)", not errs2, "; ".join(errs2))
        await b2.close()
  print("\nFAILED: " + ", ".join(fails) if fails else "\nall pass"); raise SystemExit(1 if fails else 0)
asyncio.run(main())

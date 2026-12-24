"""tone.js alone (no app, no server), with a fake AudioContext that records every oscillator and gain ramp.
Run: python3 lab/tests/tone_engine.py   (needs playwright + chromium)"""
import os, sys
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FAKE = """window.__o = []; window.__resumed = 0;
window.AudioContext = class { constructor(){ this.currentTime = 5; this.state = "suspended"; this.destination = {}; }
  resume(){ window.__resumed++; this.state = "running"; return Promise.resolve(); }
  createOscillator(){ const o = { frequency:{ value:0 }, type:"", started:null, stopped:null, connect(){}, start(t){ o.started = t; }, stop(t){ o.stopped = t; } }; window.__o.push(o); return o; }
  createGain(){ const g = { value:0, ramps:[], setValueAtTime(v){ g.value = v; }, linearRampToValueAtTime(v, t){ g.ramps.push([v, t]); }, cancelScheduledValues(){} }; return { gain:g, connect(){} }; } };"""
fails = []
def ok(c, name, got=""): print(("PASS " if c else "FAIL ") + name + (" :: " + repr(got) if got != "" else "")); c or fails.append(name)
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 390, "height": 760}); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.route("http://localhost/**", lambda r: r.fulfill(body="<body></body>", content_type="text/html"))
    pg.clock.install(); pg.goto("http://localhost/"); pg.add_script_tag(content=FAKE); pg.add_script_tag(path=os.path.join(ROOT, "tone.js"))
    n = lambda k: (pg.evaluate("k => Tone.note(k)", k) or {}).get("name")
    cases = {"E":"E", "Bb":"B♭", "bb":"B♭", "B♭":"B♭", "F#m":"F♯", "E flat":"E♭", "C / G":"C", "Am7":"A", "Ebm":"E♭", "Bbmaj7":"B♭", "bm":"B", "G sharp minor":"G♯",
             "":None, "Drop D":None, "Capo 2":None, "Bass":None, "?":None}
    got = {k: n(k) for k in cases}; ok(got == cases, "key text to root note", {k: v for k, v in got.items() if v != cases[k]} or "")
    f = lambda k, r=440: round(pg.evaluate("([k,r]) => Tone.freq(k,r)", [k, r]), 2)
    ok((f("A"), f("C"), f("B"), f("A", 432)) == (440, 261.63, 493.88, 432), "frequencies, middle-C octave, A adjustable", [f("A"), f("C"), f("B"), f("A", 432)])
    ok(pg.evaluate("[Tone.a4(), Tone.a4(442), Tone.a4(900), Tone.a4()]") == [440, 442, 442, 442], "A=440 by default, stored, out of range ignored")
    pg.evaluate("Tone.a4(440); window.key = 'A'; window.pressed = 0; window.tb = Tone.button({ key:() => window.key, onPress:() => pressed++ }); document.body.append(tb)")
    O = lambda: pg.evaluate("__o.map(o => ({f:o.frequency.value, type:o.type, on:o.started, off:o.stopped}))")
    btn = pg.locator(".tonebtn"); box = btn.bounding_box(); x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    ok(btn.inner_text() == "♪ A", "the button names the note", btn.inner_text())
    pg.mouse.move(x, y); pg.mouse.down(); o = O()
    ok(len(o) == 1 and o[0]["f"] == 440 and o[0]["type"] == "triangle" and o[0]["on"] is not None and o[0]["off"] is None, "press: one triangle wave at 440, sounding", o)
    ok(pg.evaluate("__resumed") >= 1 and pg.evaluate("pressed") == 1, "the audio is woken and the page is told")
    pg.wait_for_timeout(300); ok(O()[0]["off"] is None, "still sounding while held")
    pg.mouse.move(x + 150, y + 150); ok(O()[0]["off"] is None, "a finger drifting off keeps it sounding")
    pg.wait_for_timeout(200); pg.mouse.up(); ok(O()[0]["off"] is not None and "on" not in (btn.get_attribute("class") or "").split(), "release after a hold stops it", O())
    pg.evaluate("__o.length = 0"); btn.focus(); pg.keyboard.down("Space"); pg.keyboard.down("Space"); ok(len(O()) == 1 and O()[0]["off"] is None, "Space held sounds once")
    pg.wait_for_timeout(500); pg.keyboard.up("Space"); ok(O()[0]["off"] is not None, "Space released after a hold stops")
    lit = lambda: "on" in (btn.get_attribute("class") or "").split()
    tap = lambda: (pg.mouse.move(x, y), pg.mouse.down(), pg.mouse.up())
    pg.evaluate("__o.length = 0"); tap(); ok(len(O()) == 1 and O()[0]["off"] is None and lit() and btn.get_attribute("aria-pressed") == "true", "a tap latches it on", O())
    pg.mouse.click(5, 600); pg.wait_for_timeout(300); ok(O()[0]["off"] is None, "tapping elsewhere leaves a latched tone on")
    tap(); ok(len(O()) == 1 and O()[0]["off"] is not None and not lit(), "the second tap stops it", O())
    pg.evaluate("__o.length = 0"); tap(); pg.clock.run_for(29000); ok(O()[0]["off"] is None, "latched: still on at 29 s")
    pg.clock.run_for(1500); ok(O()[0]["off"] is not None and not lit(), "latched: stops by itself at 30 s", O())
    pg.evaluate("__o.length = 0"); tap(); pg.evaluate("tb.stop()"); ok(O()[0]["off"] is not None and not lit(), "stop() silences a latched tone")
    pg.evaluate("__o.length = 0"); tap(); pg.evaluate("Object.defineProperty(document, 'hidden', {value:true, configurable:true}); document.dispatchEvent(new Event('visibilitychange')); delete document.hidden")
    ok(O()[0]["off"] is not None, "leaving the app stops a latched tone")
    pg.evaluate("__o.length = 0"); pg.mouse.move(x, y); pg.mouse.down(); pg.evaluate("tb.remove()"); pg.wait_for_timeout(350)
    ok(O()[0]["off"] is not None, "the button redrawn away while held: no stuck tone", O()); pg.mouse.up()
    pg.evaluate("__o.length = 0; document.body.append(tb); window.key = ''; tb.refresh()")
    ok(btn.is_disabled() and btn.inner_text() == "♪", "no key: disabled")
    ok(not errs, "no page errors", errs); b.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED"); sys.exit(1 if fails else 0)

"""Song details, tempo Listen (release 100): a fake microphone plays clicks every 500 ms, so the tempo is 120."""
from harness import T
FAKE = """() => { navigator.mediaDevices.getUserMedia = async () => { const c = new AudioContext(), d = c.createMediaStreamDestination(), sr = c.sampleRate;
  const b = c.createBuffer(1, sr / 2, sr), x = b.getChannelData(0); if (window.CLICKS !== false) for (let i = 0; i < 400; i++) x[i] = (Math.random() - .5) * Math.exp(-i / 80) * 1.6;
  const s = c.createBufferSource(); s.buffer = b; s.loop = true; s.connect(d); s.start(); return d.stream; }; }"""
t = T(view={"v":"song", "key":"e0"}); pg = t.pg
pg.evaluate(FAKE)
pg.click("[data-tempolisten]"); pg.wait_for_timeout(4000)
t.ok(pg.inner_text("[data-tempolisten]").startswith("Listening"), "shows it is listening")
pg.click("[data-tempolisten]"); pg.wait_for_timeout(1500)
got = [r for r in t.db()["Details"] if r["Entry ID"] == "e0"][0].get("Tempo")
t.ok(got and abs(int(got) - 120) <= 2, "clicks set about 120 and save it", got)
t.ok(pg.inner_text("[data-tempolisten]") == "Listen", "Stop stops")
pg.click("[data-tempolisten]"); pg.click("[data-keylisten]")
t.ok(pg.inner_text("[data-tempolisten]") == "Listen" and pg.inner_text("[data-keylisten]") == "Stop", "Key Listen stops tempo Listen")
pg.click("[data-tempolisten]")
t.ok(pg.inner_text("[data-keylisten]") == "Listen", "tempo Listen stops Key Listen")
pg.click("[data-tempolisten]")
w = pg.evaluate("() => { const r = s => document.querySelector(s).getBoundingClientRect(); return [r('[data-pick=meter]').width, r('[data-pick=meter]').right, r('[data-tempolisten]').right, innerWidth, document.documentElement.scrollWidth]; }")
t.ok(w[0] >= 60 and w[1] <= w[3] and w[2] <= w[3] and w[4] <= w[3], "phone width: nothing squeezed or off screen", w)
t.ok(not t.errs, "no page errors", t.errs)
pg.locator("[data-pick=tempo]").evaluate("e => e.scrollIntoView({ block:'center' })")
b = pg.locator("[data-pick=tempo]").bounding_box(); pg.screenshot(path="/tmp/tempo.png", clip={"x":0, "y":max(0, b["y"] - 20), "width":390, "height":b["height"] + 40})
import sys; sys.exit(1 if t.fails else 0)

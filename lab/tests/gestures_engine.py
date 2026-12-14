# gestures.js on its own, for what the page tests don't reach: vertical swipes (swipeUp / swipeDown) on a bottom sheet's
# header (lab/box.html?sheet, with gestures.js added), touch-action per item, and taps still working.
from harness import T
t = T(path="/lab/box.html?sheet"); pg = t.pg
pg.evaluate("localStorage.removeItem('box.lab'); localStorage.removeItem('boxsnap.lab')"); pg.reload(); pg.wait_for_timeout(300)
pg.add_script_tag(url="/gestures.js"); pg.wait_for_timeout(100)
pg.evaluate("""() => { window.ran = [];
  Gestures.attach({ profile:"construct", item:'[data-box="sheet"] > .boxh', gestures:{ swipeLeft:null, swipeUp:"grow", swipeDown:"shrink" },
    actions:{ grow:{ run:() => { ran.push("up"); Box.step("lab", "sheet", 1); } }, shrink:{ run:() => { ran.push("down"); Box.step("lab", "sheet", -1); } } } });
  Gestures.attach({ profile:"construct", item:'#boxes .row', gestures:{ swipeLeft:null }, actions:{} }); }""")
SH = '[data-box="sheet"]'
h = lambda: pg.locator(SH).bounding_box()["height"]
opened = lambda: pg.locator(SH).evaluate("s => s.classList.contains('open')")
def vswipe(dy, steps=8):
    b = pg.locator(SH + " > .boxh").bounding_box(); x, y = b["x"] + b["width"] * 0.3, b["y"] + b["height"] / 2
    t.touch("touchStart", x, y)
    for i in range(1, steps + 1): t.touch("touchMove", x + 1, y + dy * i / steps); pg.wait_for_timeout(16)
    t.touch("touchEnd"); pg.wait_for_timeout(300)
t.ok(pg.locator(SH + " > .boxh").evaluate("e => getComputedStyle(e).touchAction") == "none", "an item with vertical swipes gets touch-action: none")
pg.evaluate("Box.setOpen('lab', 'details', true)"); pg.wait_for_timeout(80)
t.ok(pg.locator("#boxes .row").first.evaluate("e => getComputedStyle(e).touchAction") == "pan-y", "other items keep pan-y (the page still scrolls from them)")
vswipe(-60)
t.ok(pg.evaluate("ran") == ["up"] and opened() and 300 < h() < 460, "swipe up on the header: one step, closed → half", (pg.evaluate("ran"), h()))
vswipe(-60)
t.ok(h() > 570, "swipe up again: full", h())
vswipe(60)
t.ok(opened() and 300 < h() < 460, "swipe down: back to half", h())
vswipe(60)
t.ok(not opened() and h() < 80, "swipe down again: closed", h())
t.ok(pg.evaluate("ran") == ["up", "up", "down", "down"], "each swipe ran once, and its release wasn't also a tap", pg.evaluate("ran"))
pg.wait_for_timeout(300)   # past the eaten-click window of the last swipe
b = pg.locator(SH + " > .boxh .boxt b").bounding_box(); t.touch("touchStart", b["x"] + 5, b["y"] + 5); pg.wait_for_timeout(40); t.touch("touchEnd"); pg.wait_for_timeout(300)
t.ok(opened(), "a plain touch tap on the header still opens it")
t.done()

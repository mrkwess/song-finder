# Song details' pitch pipe (release 68): a hold-to-sound button beside Key(s), with and without ?wt, that follows the box as it is typed.
from harness import T, seed_db
def run(wt):
    tag = "?wt" if wt else "no ?wt"
    t = T(path="/setlist/?wt" if wt else "/setlist/", view={"v": "song", "key": "e0"}, db=seed_db()); pg = t.pg; pg.wait_for_timeout(300)
    row = pg.locator("[data-keyrow]"); b = row.locator(".tonebtn"); i = row.locator("input")
    t.ok(row.count() == 1 and b.count() == 1, f"{tag}: one button beside Key(s)", [row.count(), b.count()])
    i.fill("F#m"); t.ok(b.inner_text() == "♪ F♯" and b.is_enabled(), f"{tag}: it follows the box while typing", b.inner_text())
    bi, bb = i.bounding_box(), b.bounding_box()
    t.ok(abs(bi["y"] - bb["y"]) < 12 and bb["x"] + bb["width"] <= 390 and bi["width"] >= 70, f"{tag}: same line, on screen, box still usable", [bi, bb])
    pg.mouse.move(bb["x"] + 20, bb["y"] + 10); pg.mouse.down(); pg.wait_for_timeout(200)
    t.ok("on" in b.get_attribute("class").split(), f"{tag}: lit while held"); pg.wait_for_timeout(300); pg.mouse.up()
    t.ok("on" not in b.get_attribute("class").split(), f"{tag}: off on release after a hold")
    b.tap(); pg.wait_for_timeout(300); t.ok("on" in b.get_attribute("class").split(), f"{tag}: a finger tap latches it")
    b.tap(); t.ok("on" not in b.get_attribute("class").split(), f"{tag}: the next tap stops it")
    pg.wait_for_timeout(1000); t.ok(t.db()["Details"][0].get("Key") == "F#m", f"{tag}: the key is still saved", t.db()["Details"][0].get("Key"))
    i.fill(""); t.ok(b.is_disabled(), f"{tag}: disabled with no key")
    t.ok(not t.errs, f"{tag}: no page errors", t.errs)
    ok = not t.fails; t.b.close(); t.p.stop(); return ok
a = run(True); b2 = run(False)
raise SystemExit(0 if a and b2 else 1)

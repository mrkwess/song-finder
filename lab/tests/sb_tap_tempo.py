# Song details' Tap button (Dec 17): tap along and the tempo follows. Pins what the button did when its math lived inline (release 42..49),
# so moving it onto tempo.js changes nothing the user sees. Both ways it shows: with ?wt (the tempo is a wheel; dots count the taps) and without (a text box; "Tap (123)").
import re
from harness import T, seed_db
TAP = re.compile(r"^Tap")
def run(wt):
    path = "/setlist/?wt" if wt else "/setlist/?classic"; tag = "?wt" if wt else "no ?wt"
    t = T(path=path, view={"v": "song", "key": "e0"}, db=seed_db()); pg = t.pg; pg.wait_for_timeout(300)
    b = pg.locator("button", has_text=TAP).first; label = lambda: b.inner_text().strip()
    tempo = lambda: t.db()["Details"][0].get("Tempo")
    shown = lambda: pg.locator("[data-pick=tempo] [aria-valuenow]").first.get_attribute("aria-valuenow") if wt else pg.locator("input[inputmode=numeric]").first.input_value()
    t.ok(label() == "Tap" and tempo() in (None, ""), f"{tag}: starts as Tap, no tempo yet", [label(), tempo()])
    b.click(); t.ok(label() == ("Tap \u2022" if wt else "Tap\u2026") and tempo() in (None, ""), f"{tag}: the 1st tap shows no number", [label(), tempo()])
    seen = []
    for i in range(3):
        pg.wait_for_timeout(500); b.click(); seen.append(label())
    if wt: t.ok(seen == ["Tap \u2022\u2022", "Tap \u2022\u2022\u2022", "Tap \u2022\u2022\u2022\u2022"], f"{tag}: the dots count the taps (2, 3, 4)", seen)
    n = int(shown() or 0)
    t.ok(100 <= n <= 130, f"{tag}: 4 taps about 0.5 s apart read about 120 bpm", n)
    t.ok(label() == ("Tap \u2022\u2022\u2022\u2022" if wt else f"Tap ({n})"), f"{tag}: the button says so", label())
    pg.wait_for_timeout(1000)
    t.ok(str(tempo()) == str(n), f"{tag}: it is saved to the song", tempo())
    pg.wait_for_timeout(3700); b.click()
    t.ok(label() == ("Tap \u2022" if wt else "Tap\u2026") and str(tempo()) == str(n), f"{tag}: after a pause over 3.5 s the next tap starts over and changes nothing", [label(), tempo()])
    pg.wait_for_timeout(2000); b.click(); m = int(shown() or 0)
    t.ok(26 <= m <= 34, f"{tag}: a slow tempo (taps 2 s apart, 30 bpm) is read, not mistaken for a pause", m)
    t.ok(not t.errs, f"{tag}: no page errors", t.errs)
    ok = not t.fails; t.b.close(); t.p.stop(); return ok
a = run(True); b2 = run(False)
raise SystemExit(0 if a and b2 else 1)

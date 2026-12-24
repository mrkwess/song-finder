"""rhythm.js alone, Dec 23: meter + grouping + pulse -> one cycle of clicks. No app, no server, no sound.
Run: python3 lab/tests/rhythm_engine.py   (needs playwright + chromium)"""
import pathlib
from playwright.sync_api import sync_playwright
SRC = pathlib.Path(__file__).resolve().parents[2] / "rhythm.js"
fails = []
def check(name, ok, info=""):
    ok or (print(f"FAIL {name}  ({info})"), fails.append(name))

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto("data:text/html,<html><body></body></html>"); pg.add_script_tag(path=str(SRC))
    cyc = lambda m, g=None, u=None: pg.evaluate("a => Rhythm.cycle(a[0], a[1], a[2])", [m, g, u])
    lv = lambda c: [x["level"] for x in c["clicks"]]
    ln = lambda c: [x["len"] for x in c["clicks"]]
    # the design table
    for m, g, want, bars in [("4/4", None, [1, 1, 1, 1], 1), ("4/4", "3+3+2/8", [1.5, 1.5, 1], 1), ("6/8", None, [1, 1], 1),
                             ("7/8", "2+2+3", [1, 1, 1.5], 1), ("7/8", None, [1, 1, 1.5], 1), ("4/4", "3+3+4+2+4/8", [1.5, 1.5, 2, 1, 2], 2)]:
        c = cyc(m, g)
        check(f"{m} {g}: group lengths and bars", ln(c) == want and c["groups"] == want and c["bars"] == bars, str(c))
        check(f"{m} {g}: level 3 once, then 2", lv(c) == [3] + [2] * (len(want) - 1), str(lv(c)))
    # bad input
    for m, g in [("4/4", "3+3/8"), ("4/4", "3+x"), ("4/4", "0+4"), ("four", None), ("4/5", None)]:
        check(f"{m} {g}: null", cyc(m, g) is None)
    # pulses
    c = cyc("4/4", "3+3+2/8", "8")
    check("3+3+2 with 8ths: eight half-beat clicks", ln(c) == [0.5] * 8 and lv(c) == [3, 1, 1, 2, 1, 1, 2, 1], str(c["clicks"]))
    c = cyc("6/8", None, "8")
    check("6/8 with 8ths: three per beat", lv(c) == [3, 1, 1, 2, 1, 1] and all(abs(x - 1 / 3) < 1e-9 for x in ln(c)), str(c["clicks"]))
    c = cyc("4/4", None, "3")
    check("4/4 triplets: three per beat", len(c["clicks"]) == 12 and abs(sum(ln(c)) - 4) < 1e-9, str(c["clicks"]))
    c = cyc("4/4", "3+3+2/8", "3")
    check("triplets refused when a group isn't whole quarters", c["pulse"] == "off" and len(c["clicks"]) == 3)
    check("pulses() offers triplets only when they fit",
          pg.evaluate("[Rhythm.pulses('4/4'), Rhythm.pulses('4/4','3+3+2/8'), Rhythm.pulses('6/8')]") == [["off", "8", "3", "16"], ["off", "8", "16"], ["off", "8", "16"]])
    c = cyc("4/4", "3+3+2/16+1/8+3/8", "8")
    check("two units in one grouping give null", c is None)
    # count-in: plain beats; a bar of 3.5 beats counts its groups
    check("count 4/4 3+3+2 is four plain beats", cyc("4/4", "3+3+2/8", "16")["count"] == [1, 1, 1, 1])
    check("count 6/8 is two beats", cyc("6/8")["count"] == [1, 1])
    check("count 7/8 3+2+2 follows the groups", cyc("7/8", "3+2+2")["count"] == [1.5, 1, 1])
    # every offered option parses, default first
    for m in ["2/4", "3/4", "4/4", "5/8", "6/8", "7/8", "9/8", "12/8", "2/2"]:
        o = pg.evaluate("m => Rhythm.options(m)", m)
        check(f"{m}: options all parse, first = default", bool(o) and all(cyc(m, g) for g in o) and cyc(m, o[0])["groups"] == cyc(m)["groups"], str(o))
    check("no page errors", not errs, "; ".join(errs))
    b.close()
print("\nFAILED: " + ", ".join(fails) if fails else "all pass"); raise SystemExit(1 if fails else 0)

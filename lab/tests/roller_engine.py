# roller.js alone (lab/roller.html, Dec 16): the column layout (˄ value ˅), value lists (Meter), the unset state (Tempo starts at 90,
# saves nothing until touched), and the old − value + layout unchanged. Phone width, touch.
from harness import T
t = T(path="/lab/roller.html"); pg = t.pg
def box(sel): return pg.locator(sel).first.bounding_box()
def logtext(): return pg.locator("#log").inner_text()
def settle(): pg.wait_for_timeout(800)   # the roller saves ~700 ms after the last change
def cur(sel): return pg.locator(sel + " .rv").first.get_attribute("aria-valuetext")   # the wheel shows neighbours too
def drag(sel, dy, slow=True):
    # a flick: few big moves (the test's own per-event delay would otherwise slow it below a flick)
    b = t.center(sel + " .rv"); x, y = b["x"] + b["width"] / 2, b["y"] + b["height"] / 2; n = max(2, abs(dy) // 6) if slow else 3; t.touch("touchStart", x, y)
    for i in range(1, n + 1):
        t.touch("touchMove", x, y - dy * i / n)
        pg.wait_for_timeout(45 if slow else 8)   # a finger's moves arrive ~8–16 ms apart; a flick is fast, never instant
    t.touch("touchEnd"); pg.wait_for_timeout(900)

# old layout untouched: − value + in a row, text buttons, no column class
old = "#b1 .roller"
o = pg.evaluate(f"(() => {{ const r = document.querySelector('{old}'); return {{ col: r.classList.contains('col'), kids: [...r.children].map(e => e.className + ':' + e.textContent) }}; }})()")
t.ok(not o["col"] and o["kids"] == ["rb:−", "rv:45", "rb:+"], "the default layout is still − value + in a row", o)

# column layout: ˄ above the number above ˅, chevrons drawn, the arrows as wide as the column
c = '[data-pk="len1"] .roller'
k = pg.evaluate(f"(() => {{ const r = document.querySelector('{c}'); return {{ col: r.classList.contains('col'), kinds: [...r.children].map(e => e.className), svg: r.querySelectorAll('.rb svg').length,"
                f" labels: [...r.querySelectorAll('.rb')].map(b => b.getAttribute('aria-label')) }}; }})()")
t.ok(k["col"] and k["kinds"] == ["rb", "rv", "rb"] and k["svg"] == 2 and k["labels"] == ["More", "Less"], "column layout: More, value, Less, with chevrons", k)
up, num, dn = [pg.locator(f"{c} > *").nth(i).bounding_box() for i in range(3)]
t.ok(up["y"] + up["height"] <= num["y"] + 1 and num["y"] + num["height"] <= dn["y"] + 1, "˄ sits above the number, ˅ below it", [up["y"], num["y"], dn["y"]])
t.ok(up["height"] >= 40 and abs(up["width"] - dn["width"]) < 1, "the arrows are at least 40 px tall and the same width", [up["height"], up["width"], dn["width"]])
r1, r2 = box('[data-pk="len1"]'), box('[data-pk="flex1"]')
t.ok(abs(r1["y"] - r2["y"]) < 2 and r2["x"] > r1["x"] + r1["width"] - 1, "Length and ± sit side by side, not stacked", [r1, r2])

# a tap on ˄ steps once and saves once
pg.locator(f"{c} .rb[aria-label=More]").click(); settle()
t.ok(cur(c) == "46" and "Length (len1): 46" in logtext(), "˄ adds one step and saves", logtext()[:60])
# tap the number to type
pg.locator(f"{c} .rv").click(); pg.wait_for_timeout(100)
t.ok(pg.locator(f"{c} .rin").count() == 1, "a tap on the number opens typing")
pg.keyboard.type("60"); pg.keyboard.press("Enter"); pg.wait_for_timeout(150)
t.ok(cur(c) == "60" and "Length (len1): 60" in logtext(), "typed 60 is kept and saved")
# roll: drag up on the Gap number, 14 px per step, step 5
g = '[data-pk="gap"] .roller'
drag(g, 52)
t.ok(cur(g) == "40" and "Gap (gap): 40" in logtext(), "a slow drag up of two rows (52 px) rolls exactly two steps (30 → 40) and saves", cur(g))
drag(g, 52, slow=False)
t.ok(int(cur(g)) > 50, "a flick of the same distance carries on past two steps and settles on a value", cur(g))
# a flick saves once, when the wheel stops, not when the finger lifts (a page that redraws on save would cut the slowdown)
n0 = logtext().count("Gap (gap)"); b = t.center(g + " .rv"); x, y = b["x"] + b["width"] / 2, b["y"] + b["height"] / 2; t.touch("touchStart", x, y)
for i in range(1, 4):
    t.touch("touchMove", x, y - 60 * i / 3); pg.wait_for_timeout(8)
t.touch("touchEnd"); pg.wait_for_timeout(60)
mid = logtext().count("Gap (gap)") - n0; pg.wait_for_timeout(900)
t.ok(mid == 0 and logtext().count("Gap (gap)") - n0 == 1, "a flick saves nothing while the wheel turns, then once when it stops", [mid, logtext()[:40]])
drag(g, -400, slow=False)
t.ok(cur(g) == "0", "a long flick down stops at the minimum", cur(g))
# the wheel's look: neighbours faded, the well and the arrows clearly different
w = pg.evaluate(f"""(() => {{ const r = document.querySelector('[data-pk="len1"] .roller'), n = r.querySelector('.rv'), a = r.querySelector('.rb'), kids = [...n.children];
  return {{ rows: kids.map(k => k.textContent), side: kids.filter(k => k.classList.contains('side')).every(k => +k.style.opacity < 1), well: getComputedStyle(n).backgroundColor, arrow: getComputedStyle(a).backgroundColor,
    border: getComputedStyle(n).borderTopWidth }}; }})()""")
t.ok(len(w["rows"]) >= 3 and w["side"], "the wheel shows the value with faded neighbours", w["rows"])
t.ok(w["well"] != w["arrow"] and w["border"] != "0px", "the wheel's well and the arrows look different (fill and border)", w)

# Tempo: unset, nothing saved on load, the first ˄ lands on 90
tp = '[data-pk="tempo"] .roller'
st = pg.evaluate(f"(() => {{ const n = document.querySelector('{tp} .rv'); return [n.innerText.trim(), n.classList.contains('unset'), n.getAttribute('aria-valuetext'), n.hasAttribute('aria-valuenow')]; }})()")
t.ok(st == ["—", True, "not set", False] and "Tempo" not in logtext(), "Tempo starts unset: —, 'not set' for screen readers, nothing saved", st)
pg.locator(f"{tp} .rb[aria-label=More]").click(); settle()
t.ok(cur(tp) == "90" and "Tempo (tempo): 90" in logtext(), "the first ˄ lands on 90 (not 91) and saves 90", cur(tp))
pg.locator(f"{tp} .rb[aria-label=Less]").click(); settle()
t.ok(cur(tp) == "89", "after that, ˅ steps from 90")
pg.reload(); pg.wait_for_timeout(300)
drag(tp, 52)
t.ok(cur(tp) == "92", "a slow roll from unset starts at 90 (two rows up = 92)", cur(tp))
pg.reload(); pg.wait_for_timeout(300)
pg.locator(f"{tp} .rv").click(); pg.wait_for_timeout(100)
t.ok(pg.locator(f"{tp} .rin").input_value() == "", "typing into an unset Tempo starts empty")
pg.keyboard.press("Escape"); pg.wait_for_timeout(100)
t.ok(cur(tp) == "not set" and "Tempo" not in logtext(), "Esc leaves it unset, nothing saved")
# Tap tempo drives the wheel from the 2nd tap and saves once the taps stop
for _ in range(4): pg.locator('[data-pk="tempo"] button.tap').click(); pg.wait_for_timeout(500)
settle()
bpm = int(cur(tp)); t.ok(100 <= bpm <= 125 and f"Tempo (tempo): {bpm}" in logtext() and logtext().count("Tempo (tempo)") == 1, "four taps 0.5 s apart set the wheel to about 120 and save once", [bpm, logtext()[:80]])
# slow: taps 2.4 s apart (25 bpm) still count (they reset at 2 s before Dec 16)
pg.reload(); pg.wait_for_timeout(300)
for _ in range(3): pg.locator('[data-pk="tempo"] button.tap').click(); pg.wait_for_timeout(2400)
slow = cur(tp); t.ok(slow not in ("not set", None) and 22 <= int(slow) <= 26, "taps 2.4 s apart give about 25 bpm", slow)

# Meter: two lists; N/A below 1; the bottom only powers of two; typing snaps or matches
mtr = '[data-pk="meter"] .roller'
top, bot = pg.locator(mtr).nth(0), pg.locator(mtr).nth(1)
bot.locator(".rb[aria-label=More]").click(); pg.wait_for_timeout(100)
t.ok(bot.locator(".rv").get_attribute("aria-valuetext") == "8", "the bottom steps 4 → 8")
for _ in range(3): bot.locator(".rb[aria-label=Less]").click()
pg.wait_for_timeout(100)
t.ok(bot.locator(".rv").get_attribute("aria-valuetext") == "1" and bot.locator(".rb[aria-label=Less]").is_disabled(), "4 → 2 → 1; ˅ stops at 1", bot.locator(".rv").get_attribute("aria-valuetext"))
bot.locator(".rv").click(); pg.keyboard.type("12"); pg.keyboard.press("Enter"); pg.wait_for_timeout(100)
t.ok(bot.locator(".rv").get_attribute("aria-valuetext") in ("8", "16"), "typing 12 snaps to a note value", bot.locator(".rv").get_attribute("aria-valuetext"))
for _ in range(4): top.locator(".rb[aria-label=Less]").click()
settle()
t.ok(top.locator(".rv").get_attribute("aria-valuetext") == "N/A" and "na" in pg.locator('[data-pk="meter"] .frac').get_attribute("class") and "Meter: N/A" in logtext(), "4 → 1 → N/A; the bottom greys out; saved as N/A", logtext()[:40])
top.locator(".rv").click(); pg.keyboard.type("7"); pg.keyboard.press("Enter"); settle()
t.ok(top.locator(".rv").get_attribute("aria-valuetext") == "7" and "Meter: 7/" in logtext(), "typing 7 on the top gives 7/…", logtext()[:40])
top.locator(".rv").click(); pg.keyboard.type("n/a"); pg.keyboard.press("Enter"); pg.wait_for_timeout(100)
t.ok(top.locator(".rv").get_attribute("aria-valuetext") == "N/A", "typing n/a matches N/A")
t.ok(t.errs == [], "no page errors", t.errs)
t.done()

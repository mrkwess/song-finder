# roller.js alone (lab/roller.html, Dec 16): the column layout (˄ value ˅), value lists (Meter), the unset state (Tempo starts at 90,
# saves nothing until touched), and the old − value + layout unchanged. Phone width, touch.
from harness import T
t = T(path="/lab/roller.html"); pg = t.pg
def box(sel): return pg.locator(sel).first.bounding_box()
def logtext(): return pg.locator("#log").inner_text()
def settle(): pg.wait_for_timeout(800)   # the roller saves ~700 ms after the last change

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
t.ok(pg.locator(f"{c} .rv").inner_text() == "46" and "Length (len1): 46" in logtext(), "˄ adds one step and saves", logtext()[:60])
# tap the number to type
pg.locator(f"{c} .rv").click(); pg.wait_for_timeout(100)
t.ok(pg.locator(f"{c} .rin").count() == 1, "a tap on the number opens typing")
pg.keyboard.type("60"); pg.keyboard.press("Enter"); pg.wait_for_timeout(150)
t.ok(pg.locator(f"{c} .rv").inner_text() == "60" and "Length (len1): 60" in logtext(), "typed 60 is kept and saved")
# roll: drag up on the Gap number, 14 px per step, step 5
g = '[data-pk="gap"] .roller .rv'; b = t.center(g); x, y = b["x"] + b["width"] / 2, b["y"] + b["height"] / 2
t.touch("touchStart", x, y)
for i in range(1, 8): t.touch("touchMove", x, y - i * 6)
t.touch("touchEnd"); pg.wait_for_timeout(200)
t.ok(pg.locator(g).inner_text() == "45" and "Gap (gap): 45" in logtext(), "dragging the number up 42 px rolls it three steps (30 → 45) and saves", pg.locator(g).inner_text())

# Tempo: unset, nothing saved on load, the first ˄ lands on 90
tp = '[data-pk="tempo"] .roller'
st = pg.evaluate(f"(() => {{ const n = document.querySelector('{tp} .rv'); return [n.textContent, n.classList.contains('unset'), n.getAttribute('aria-valuetext'), n.hasAttribute('aria-valuenow')]; }})()")
t.ok(st == ["—", True, "not set", False] and "Tempo" not in logtext(), "Tempo starts unset: —, 'not set' for screen readers, nothing saved", st)
pg.locator(f"{tp} .rb[aria-label=More]").click(); settle()
t.ok(pg.locator(f"{tp} .rv").inner_text() == "90" and "Tempo (tempo): 90" in logtext(), "the first ˄ lands on 90 (not 91) and saves 90", pg.locator(f"{tp} .rv").inner_text())
pg.locator(f"{tp} .rb[aria-label=Less]").click(); settle()
t.ok(pg.locator(f"{tp} .rv").inner_text() == "89", "after that, ˅ steps from 90")
pg.reload(); pg.wait_for_timeout(300)
b = t.center(f"{tp} .rv"); x, y = b["x"] + b["width"] / 2, b["y"] + b["height"] / 2
t.touch("touchStart", x, y)
for i in range(1, 6): t.touch("touchMove", x, y - i * 6)
t.touch("touchEnd"); pg.wait_for_timeout(200)
t.ok(pg.locator(f"{tp} .rv").inner_text() == "92", "a roll from unset starts at 90 (two steps up = 92)", pg.locator(f"{tp} .rv").inner_text())
pg.reload(); pg.wait_for_timeout(300)
pg.locator(f"{tp} .rv").click(); pg.wait_for_timeout(100)
t.ok(pg.locator(f"{tp} .rin").input_value() == "", "typing into an unset Tempo starts empty")
pg.keyboard.press("Escape"); pg.wait_for_timeout(100)
t.ok(pg.locator(f"{tp} .rv").inner_text() == "—" and "Tempo" not in logtext(), "Esc leaves it unset, nothing saved")

# Meter: two lists; N/A below 1; the bottom only powers of two; typing snaps or matches
mtr = '[data-pk="meter"] .roller'
top, bot = pg.locator(mtr).nth(0), pg.locator(mtr).nth(1)
bot.locator(".rb[aria-label=More]").click(); pg.wait_for_timeout(100)
t.ok(bot.locator(".rv").inner_text() == "8", "the bottom steps 4 → 8")
for _ in range(3): bot.locator(".rb[aria-label=Less]").click()
pg.wait_for_timeout(100)
t.ok(bot.locator(".rv").inner_text() == "1" and bot.locator(".rb[aria-label=Less]").is_disabled(), "4 → 2 → 1; ˅ stops at 1", bot.locator(".rv").inner_text())
bot.locator(".rv").click(); pg.keyboard.type("12"); pg.keyboard.press("Enter"); pg.wait_for_timeout(100)
t.ok(bot.locator(".rv").inner_text() in ("8", "16"), "typing 12 snaps to a note value", bot.locator(".rv").inner_text())
for _ in range(4): top.locator(".rb[aria-label=Less]").click()
settle()
t.ok(top.locator(".rv").inner_text() == "N/A" and "na" in pg.locator('[data-pk="meter"] .frac').get_attribute("class") and "Meter: N/A" in logtext(), "4 → 1 → N/A; the bottom greys out; saved as N/A", logtext()[:40])
top.locator(".rv").click(); pg.keyboard.type("7"); pg.keyboard.press("Enter"); settle()
t.ok(top.locator(".rv").inner_text() == "7" and "Meter: 7/" in logtext(), "typing 7 on the top gives 7/…", logtext()[:40])
top.locator(".rv").click(); pg.keyboard.type("n/a"); pg.keyboard.press("Enter"); pg.wait_for_timeout(100)
t.ok(top.locator(".rv").inner_text() == "N/A", "typing n/a matches N/A")
t.ok(t.errs == [], "no page errors", t.errs)
t.done()

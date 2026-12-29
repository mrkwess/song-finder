# Pickers behind ?wt (Dec 16): every roller is the column wheel; Setup and New show group them side by side with short captions;
# Song details' Tempo (unset until touched, starts at 90) and Meter (beats / note value, N/A) are pickers. Without ?wt nothing changes.
from harness import T, seed_db
db = seed_db(); db["Details"][1]["Meter"] = "4/4 then 7/8"; db["Details"][2]["Tempo"] = "128"; db["Details"][2]["Meter"] = "6/8"
t = T(path="/setlist/?wt", view={"v": "show", "id": "sh-a"}, db=db); pg = t.pg
cur = lambda sel: pg.locator(sel).first.get_attribute("aria-valuetext")
det = lambda k: next(r for r in t.db()["Details"] if r["Entry ID"] == k)
def settle(): pg.wait_for_timeout(900)

# Setup
pg.evaluate("setupDlg('sh-a')"); pg.wait_for_timeout(400)
k = pg.evaluate("[...document.querySelectorAll('.setup .roller')].map(r => r.classList.contains('col'))")
t.ok(len(k) >= 5 and all(k), "every picker in Setup is the column wheel (kind checked)", k)
caps = pg.evaluate("[...document.querySelectorAll('.setup [data-setrow=\"1\"] .setnums .pk')].map(p => p.firstChild.textContent)")
t.ok(caps == ["Length", "±", "Slots"], "a set's pickers: Length · ± | Slots, side by side", caps)
L = '.setup [data-setrow="1"] .pk:nth-child(1)'
r1, r2 = pg.locator(L).bounding_box(), pg.locator('.setup [data-setrow="1"] .pk:nth-child(2)').bounding_box()
t.ok(abs(r1["y"] - r2["y"]) < 2 and r2["x"] > r1["x"], "Length and ± sit on one row", [r1, r2])
before = cur(f"{L} .rv")
pg.locator(f"{L} .rb[aria-label=More]").click(); settle()
tgt = next(s for s in t.db()["Sets"] if s["Show ID"] == "sh-a" and str(s["Set"]) == "1")["Target (min)"]
t.ok(str(tgt) == str(int(before) + 1), "˄ on a set's Length saves its length", [before, tgt])
# a flick on a set's wheel slows down on the same wheel: Setup redraws on save, so the save must wait for the wheel to stop (Dec 16, Yes: "clunky")
W = '.setup [data-setrow="1"] .pk:nth-child(1) .rv'; pg.locator(W).scroll_into_view_if_needed(); pg.wait_for_timeout(200)
pg.evaluate(f"window.__w = document.querySelector('{W}')"); v0 = int(cur(W)); b = pg.locator(W).bounding_box(); x, y = b["x"] + b["width"] / 2, b["y"] + b["height"] / 2
t.touch("touchStart", x, y)
for i in range(1, 4):
    t.touch("touchMove", x, y - 60 * i / 3); pg.wait_for_timeout(8)
t.touch("touchEnd"); pg.wait_for_timeout(100)
spin = pg.evaluate("[__w.isConnected, [...__w.children].map(e => e.style.transform)]"); pg.wait_for_timeout(1000)
tgt2 = next(s for s in t.db()["Sets"] if s["Show ID"] == "sh-a" and str(s["Set"]) == "1")["Target (min)"]
t.ok(spin[0] and int(cur(W)) > v0 + 2 and str(tgt2) == cur(W), "a flick spins down on the same wheel (not replaced mid-spin), then saves where it stops", [spin[0], v0, cur(W), tgt2])
show = '.setup .pk:has(> .unit:text-is("h:mm")) .rv'
t.ok(pg.locator(show).count() == 1 and ":" in cur(show), "Setup's show length reads h:mm", cur(show))
pg.locator(show).click(); pg.keyboard.type("3:10"); pg.keyboard.press("Enter"); settle()
sh = next(s for s in t.db()["Shows"] if s["Show ID"] == "sh-a")
t.ok(cur(show) == "3:10" and str(sh["Length (min)"]) == "190", "typing 3:10 saves 190 minutes", [cur(show), sh["Length (min)"]])
pg.keyboard.press("Escape"); pg.evaluate("closeDlg()"); pg.wait_for_timeout(200)
# New show
pg.evaluate("newShow()"); pg.wait_for_timeout(400)
nc = pg.evaluate("[...document.querySelectorAll('#dlg .setnums .pk')].map(p => [p.firstChild.textContent, !!p.querySelector('.roller.col')])")
t.ok([c[0] for c in nc] == ["Sets", "Length", "±", "Show"] and all(c[1] for c in nc), "New show: Sets · Length · ± and Show, all wheels with captions above", nc)
t.ok(":" in cur('#dlg .pk:has(> .unit:text-is("h:mm")) .rv'), "New show's show length reads h:mm too")
pg.evaluate("closeDlg()"); pg.wait_for_timeout(200)

# Song details: e0 has no tempo or meter
def open_song(k): pg.evaluate(f"go({{v:'song', key:'{k}', from:{{v:'library'}}}})"); pg.wait_for_timeout(400)
open_song("e0"); TP, M = '[data-pick="tempo"]', '[data-pick="meter"]'
t.ok(pg.locator(f"{TP} .roller.col").count() == 1 and pg.locator('input[list="meters"]').count() == 0 and pg.locator(f"{M} .roller.col").count() == 2,
     "Tempo is one wheel, Meter two; no Meter text box to autofill")
t.ok(cur(f"{TP} .rv") == "not set" and cur(f"{M} .roller >> nth=0 >> .rv") == "not set" and not det("e0").get("Tempo") and not det("e0").get("Meter"),
     "unset Tempo and Meter show —, and nothing is saved on opening")
pg.locator(f"{TP} .rb[aria-label=More]").click(); settle()
t.ok(cur(f"{TP} .rv") == "90" and str(det("e0").get("Tempo")) == "90", "the first ˄ on Tempo saves 90", det("e0").get("Tempo"))
top, bot = pg.locator(f"{M} .roller").nth(0), pg.locator(f"{M} .roller").nth(1)
top.locator(".rb[aria-label=More]").click(); settle()
t.ok(det("e0").get("Meter") == "4/4" and bot.locator(".rv").get_attribute("aria-valuetext") == "4", "touching the top gives 4/4 (the bottom fills in)", det("e0").get("Meter"))
bot.locator(".rb[aria-label=More]").click(); top.locator(".rb[aria-label=Less]").click(); top.locator(".rb[aria-label=Less]").click(); settle()
t.ok(det("e0").get("Meter") == "2/8", "4/4 → bottom ˄ → 4/8 → top ˅ twice → 2/8", det("e0").get("Meter"))
for _ in range(2): top.locator(".rb[aria-label=Less]").click()
settle()
t.ok(det("e0").get("Meter") == "N/A" and "na" in pg.locator(f"{M} .frac").get_attribute("class"), "below 1 is N/A; the note value greys out", det("e0").get("Meter"))
for _ in range(3): pg.locator(f"{TP} button:text-is('Tap'), {TP} button:has-text('Tap')").first.click(); pg.wait_for_timeout(500)
settle(); bpm = int(cur(f"{TP} .rv"))
t.ok(105 <= bpm <= 130 and str(det("e0").get("Tempo")) == str(bpm), "Tap drives the Tempo wheel and saves", [bpm, det("e0").get("Tempo")])
# e1: odd meter text is shown, not overwritten; e2: existing values load
open_song("e1")
t.ok(pg.locator("[data-oddmeter]").count() == 1 and "4/4 then 7/8" in pg.locator("[data-oddmeter]").inner_text() and det("e1")["Meter"] == "4/4 then 7/8",
     "text in the sheet that isn't a meter is shown and left alone")
open_song("e2")
t.ok(cur(f"{TP} .rv") == "128" and [pg.locator(f"{M} .roller").nth(i).locator(".rv").get_attribute("aria-valuetext") for i in (0, 1)] == ["6", "8"], "saved 128 and 6/8 load into the wheels")
# without ?wt: the old text boxes
pg.goto("http://localhost:8765/setlist/?classic"); pg.evaluate("localStorage.setItem('sb.view', JSON.stringify({v:'song', key:'e0', from:{v:'library'}}))"); pg.reload(); pg.wait_for_timeout(400)
t.ok(pg.locator('input[list="meters"]').count() == 1 and pg.locator(".roller.col").count() == 0, "without ?wt Song details keeps its text boxes")
t.ok(t.errs == [], "no page errors", t.errs)
t.done()

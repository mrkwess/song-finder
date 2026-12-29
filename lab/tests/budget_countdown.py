# Set tick list: countdown line ("−n songs · −m:ss", "+n songs" when over) and "Over" tags on the extra ticks.
import json, sys
from playwright.sync_api import sync_playwright
songs = [{"id": f"k{i}", "title": f"Song {i}", "writers": "", "mbid": ""} for i in range(1, 7)]
db = {"songs": [dict(s, key=s["id"]) for s in songs],
      "Details": [{"Entry ID": f"k{i}", "Title": f"Song {i}", "Duration": "3:00"} for i in range(1, 7)],
      "Shows": [{"Show ID": "S1", "Name": "Test show", "Gap (sec)": "30", "Type": ""}],
      "Sets": [{"Show ID": "S1", "Set": "1", "Target (min)": "20", "Flex (min)": "0"}],
      "Slots": [{"Show ID": "S1", "Set": "1", "Pos": str(p), "Entry ID": "", "Optional": ""} for p in (1, 2, 3)]
             + [{"Show ID": "S1", "Set": "0", "Pos": str(p), "Entry ID": f"k{p}", "Optional": ""} for p in range(1, 7)],
      "Runs": [], "at": 1}
fails = []
def check(name, cond, got):
    print(("PASS " if cond else "FAIL ") + name + " :: " + repr(got)); cond or fails.append(name)
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 390, "height": 760})
    pg.goto("http://localhost:8765/setlist/?classic")
    pg.evaluate("([db]) => { localStorage.setItem('sb.db', JSON.stringify(db)); localStorage.setItem('sb.view', JSON.stringify({v:'show', id:'S1'})); localStorage.setItem('box.show:S1', JSON.stringify({'set:1': true})); }", [db])
    pg.reload(); pg.wait_for_timeout(500)
    pg.get_by_role("button", name="Add or remove").first.click(); pg.wait_for_timeout(200)
    line = lambda: pg.locator("p.budget").inner_text()
    over = lambda: [t.get_attribute("data-over") for t in pg.locator("[data-over]").all() if t.is_visible()]
    tick = lambda i: pg.locator("label.row", has_text=f"Song {i}").locator("input").click()
    check("nothing ticked: 3 to fill", line() == "−3 songs · −6:30", line())
    tick(1); tick(2)
    check("two ticked", line() == "−1 song · −8:30", line())
    tick(3)
    check("full", line().startswith("Slots full"), line())
    tick(4); tick(5)
    check("two over, amber", line().startswith("+2 songs") and "warn" in pg.locator("p.budget").get_attribute("class"), line())
    check("Over tags on the last two ticked", over() == ["k4", "k5"], over())
    tick(1)
    check("untick an earlier one: only the last stays over", over() == ["k5"] and line().startswith("+1 song"), (line(), over()))
    b.close()
sys.exit(1 if fails else 0)

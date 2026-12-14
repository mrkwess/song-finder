# Song finder, Keep all / Remove all (replaces Select): counts, one batch through settle-then-send, Cancel sends nothing,
# a big list asks first.
import json, sys
from playwright.sync_api import sync_playwright
SHEET = "https://sheet.test/exec"
st = {"kept": {"mb-1"}, "posts": []}
def sheet(route):
    r = route.request
    if r.method == "POST":
        b = json.loads(r.post_data)
        if b.get("action") not in (None, "remove"): return route.fulfill(status=200, body=json.dumps({"ok": True}))   # housekeeping (link)
        st["posts"].append(b)
        if "songs" in b: st["kept"] |= {x["mbid"] or x["id"] for x in b["songs"]}; return route.fulfill(status=200, body=json.dumps({"ok": True}))
        if b.get("action") == "remove":
            n = len(st["kept"] & set(b["keys"])); st["kept"] -= set(b["keys"]); return route.fulfill(status=200, body=json.dumps({"ok": True, "removed": n}))
    songs = [{"title": k, "writers": "", "mbid": k, "id": "id-" + k} for k in sorted(st["kept"])]
    route.fulfill(status=200, body=json.dumps({"ok": True, "count": len(songs), "songs": songs, "saved": [], "features": ["remove"]}))
fails = []
def ok(c, name, got=""):
    print(("PASS " if c else "FAIL ") + name + (" :: " + repr(got) if got != "" else "")); c or fails.append(name)
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 390, "height": 760})
    pg.route(SHEET + "**", sheet)
    pg.goto("http://localhost:8765/"); pg.evaluate(f"localStorage.setItem('ms.sheet', {json.dumps(json.dumps(SHEET))})"); pg.reload()
    pg.wait_for_function("typeof kept !== 'undefined' && kept.has('mb-1')", timeout=10000)
    pg.evaluate("""() => { const box = document.createElement('div'); box.id = 'tbox'; document.body.prepend(box);
      const ids = ['mb-1', 'mb-2', 'mb-3'], so = ids.map(id => sM(id, id, 'A')); allBar(box, () => so, () => 'test');
      ids.forEach((id, i) => { const w = songRow(id, 'note', () => {}, id, so[i]); w.id = 'r-' + id; box.append(w); });
      const big = Array.from({ length: 150 }, (_, i) => sM('big-' + i, 'Big ' + i, 'B')); const b2 = document.createElement('div'); b2.id = 'bbox'; document.body.prepend(b2); allBar(b2, () => big, () => 'big'); paintKeep(); }""")
    bar = lambda: pg.locator("#tbox .selb").inner_text()
    icons = lambda: [pg.locator(f"#r-{i} button.kt").inner_text() for i in ("mb-1", "mb-2", "mb-3")]
    click = lambda name: pg.locator("#tbox .selb button", has_text=name).click()
    ok("Keep all 2" in bar() and "Remove all 1" in bar(), "counts: 2 to keep, 1 to remove", bar())
    click("Keep all"); ok(icons() == ["✓", "✓", "✓"] and "Cancel" in bar(), "Keep all: all ✓ at once, Cancel offered", (icons(), bar()))
    click("Cancel"); ok(icons() == ["✓", "＋", "＋"] and "Cancel" not in bar(), "Cancel puts them back", icons())
    pg.wait_for_timeout(2600); ok(not st["posts"], "Keep all then Cancel sends nothing", st["posts"])
    click("Keep all"); pg.wait_for_timeout(3000)
    adds = [x for x in st["posts"] if "songs" in x]
    ok(len(adds) == 1 and len(adds[0]["songs"]) == 2, "Keep all sends one batch", adds)
    ok("Remove all 3" in bar() and "Keep all 0" in bar(), "counts after", bar())
    click("Remove all"); pg.wait_for_timeout(3000)
    rms = [x for x in st["posts"] if x.get("action") == "remove"]
    ok(len(rms) == 1 and icons() == ["＋", "＋", "＋"], "Remove all: one remove call", (rms, icons()))
    asked = []; pg.on("dialog", lambda d: (asked.append(d.message), d.dismiss()))
    pg.locator("#bbox .selb button", has_text="Keep all").click(); pg.wait_for_timeout(200)
    ok(len(asked) == 1 and "150" in asked[0], "a list over 100 asks first", asked)
    ok("Keep all 150" in pg.locator("#bbox .selb").inner_text(), "and No changes nothing", pg.locator("#bbox .selb").inner_text())
    b.close()
sys.exit(1 if fails else 0)

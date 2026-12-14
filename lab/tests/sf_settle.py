# Song finder, settle then send: a tap flips at once; ~2 s after the last tap one batch goes; a tap and its undo send
# nothing; a read from the sheet doesn't repaint a song with a change waiting; kept rows are tinted, waiting ones amber.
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
      for (const id of ['mb-1', 'mb-2', 'mb-3']) { const w = songRow(id, 'note', () => {}, id, sM(id, id, 'A')); w.id = 'r-' + id; box.append(w); } paintKeep(); }""")
    icon = lambda id: pg.locator(f"#r-{id} button.kt").inner_text()
    cls = lambda id: pg.locator(f"#r-{id}").get_attribute("class")
    tap = lambda id: pg.locator(f"#r-{id} button.kt").click()
    ok(icon("mb-1") == "✓" and "kept" in cls("mb-1") and icon("mb-2") == "＋" and "kept" not in cls("mb-2"), "kept row tinted with ✓, others ＋", (cls("mb-1"), cls("mb-2")))
    tap("mb-2"); ok(icon("mb-2") == "✓" and "pending" in cls("mb-2"), "tap ＋: ✓ at once, amber (waiting)", cls("mb-2"))
    tap("mb-2"); ok(icon("mb-2") == "＋" and "pending" not in cls("mb-2"), "tap again: back to ＋, nothing waiting", cls("mb-2"))
    pg.wait_for_timeout(2600); ok(not st["posts"], "a tap and its undo send nothing", st["posts"])
    tap("mb-2"); tap("mb-3"); tap("mb-1")
    pg.evaluate("refreshKept()"); pg.wait_for_timeout(400)
    ok(icon("mb-2") == "✓" and icon("mb-1") == "＋", "a read from the sheet doesn't repaint songs with a change waiting", (icon("mb-2"), icon("mb-1")))
    ok(not st["posts"], "nothing sent before things settle", st["posts"])
    pg.wait_for_timeout(3500)
    adds = [x for x in st["posts"] if "songs" in x]; rms = [x for x in st["posts"] if x.get("action") == "remove"]
    ok(len(adds) == 1 and len(adds[0]["songs"]) == 2, "one batch for the two keeps", adds)
    ok(len(rms) == 1, "one remove call", rms)
    ok(icon("mb-1") == "＋" and icon("mb-2") == "✓" and icon("mb-3") == "✓" and "pending" not in cls("mb-2"), "after sending: the sheet agrees", (icon("mb-1"), icon("mb-2"), icon("mb-3")))
    b.close()
sys.exit(1 if fails else 0)

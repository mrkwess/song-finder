# The set builder's offline cache (setlist/sw.js) must never serve a stale copy while online. GitHub Pages sends
# Cache-Control: max-age=600, so a plain fetch() inside the service worker got the browser's 10-minute copy after a push
# (Dec 14: "I don't see changes yet"). This runs its own server with that header, changes a file, reloads once.
import http.server, threading, shutil, tempfile, os, sys
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
tmp = tempfile.mkdtemp(); shutil.copytree(os.path.join(ROOT, "setlist"), os.path.join(tmp, "setlist"))
for f in os.listdir(ROOT):   # every shared script, as the site serves them (a fixed list missed icons.js, Dec 15)
    if f.endswith(".js"): shutil.copy(os.path.join(ROOT, f), tmp)
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *a, **k): super().__init__(*a, directory=tmp, **k)
    def end_headers(s): s.send_header("Cache-Control", "max-age=600"); super().end_headers()   # what GitHub Pages sends
    def log_message(s, *a): pass
srv = http.server.ThreadingHTTPServer(("localhost", 8766), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
fails = []
def ok(c, name, got=""): print(("PASS " if c else "FAIL ") + name + (" :: " + repr(got) if got != "" else "")); c or fails.append(name)
# the release number in the page's script addresses matches the cache name in sw.js (forgetting one of them fails here)
import re as _re
_ix, _sw = open(os.path.join(ROOT, "setlist", "index.html")).read(), open(os.path.join(ROOT, "setlist", "sw.js")).read()
_vs, _c = set(_re.findall(r'<script src="\.\./\w+\.js\?v=(\d+)"', _ix)), _re.search(r'"setbuilder-v(\d+)"', _sw).group(1)
ok(len(_vs) == 1 and _vs == {_c} and len(_re.findall(r'<script src="\.\./\w+\.js"', _ix)) == 0, "every shared script carries ?v= equal to the cache name's number", (_vs, _c))
# Song finder (the root page, no offline cache) loads the same shared scripts: same release number (Dec 15 evening)
_sf = open(os.path.join(ROOT, "index.html")).read(); _sv = set(_re.findall(r'<script src="\w+\.js\?v=(\d+)"', _sf))
ok(_sv == {_c} and len(_re.findall(r'<script src="\w+\.js"', _sf)) == 0, "Song finder's shared scripts carry the same ?v= release", (_sv, _c))
def ok(c, name, got=""): print(("PASS " if c else "FAIL ") + name + (" :: " + repr(got) if got != "" else "")); c or fails.append(name)
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 390, "height": 760})
    pg.goto("http://localhost:8766/setlist/"); pg.wait_for_timeout(800); pg.reload(); pg.wait_for_timeout(800)
    ok(pg.evaluate("!!navigator.serviceWorker.controller"), "the offline cache controls the page")
    marker = lambda: pg.evaluate("window.LAYOUT_MARK || null")
    # a push, as it really happens: layout.js changes, and the page and sw.js get the next release number (a second later:
    # this server's Last-Modified counts whole seconds; GitHub compares content hashes)
    import time, re; time.sleep(1.2)
    with open(os.path.join(tmp, "layout.js"), "a") as f: f.write("\nwindow.LAYOUT_MARK = 'new';\n")
    ix = os.path.join(tmp, "setlist", "index.html"); s = open(ix).read(); n = int(re.search(r"\?v=(\d+)", s).group(1))
    open(ix, "w").write(s.replace("<title>", "<title>NEW ", 1).replace(f"?v={n}", f"?v={n + 1}"))
    sw = os.path.join(tmp, "setlist", "sw.js"); w = open(sw).read(); open(sw, "w").write(w.replace(f"setbuilder-v{n}", f"setbuilder-v{n + 1}"))
    pg.goto("http://localhost:8766/setlist/"); pg.wait_for_timeout(800)   # opening the app again (a plain visit, not a reload)
    ok(marker() == "new", "after a push, opening the app again gets the new layout.js (not the browser's 10-minute copy)", marker())
    ok(pg.title().startswith("NEW "), "and the new page", pg.title())
    # offline: the saved copies still open the page (once the new release has been cached)
    pg.wait_for_timeout(800); pg.context.set_offline(True); pg.goto("http://localhost:8766/setlist/"); pg.wait_for_timeout(800)
    ok(pg.title().startswith("NEW ") and marker() == "new", "offline, the last copies still open", (pg.title(), marker()))
    b.close()
srv.shutdown(); shutil.rmtree(tmp)
print("ALL PASS" if not fails else f"{len(fails)} FAILED"); sys.exit(1 if fails else 0)

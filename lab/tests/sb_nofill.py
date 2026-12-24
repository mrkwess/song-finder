"""No field in the app may bring up the browser's password / card / address strip (nofill.js, Dec 24, release 70).
Android Chrome shows it on any single-line box that isn't type=search, so on touch every field a finger can type in must be
type=search or a textarea, with autocomplete off. The strip itself can't be seen headless: only a real phone shows it.
Run: python3 -m http.server 8765 (repo root), then python3 lab/tests/sb_nofill.py"""
from harness import T, BASE
BAD = """() => [...document.querySelectorAll('input,textarea')].filter(e => !/^(checkbox|radio|hidden|button|submit|file|range|date|time)$/.test(e.type))   // date and time open a picker, no keyboard
  .filter(e => e.autocomplete !== 'off' || (e.tagName === 'INPUT' && e.type !== 'search')).map(e => e.outerHTML.slice(0, 120))"""
COUNT = "() => document.querySelectorAll('input:not([type=checkbox]):not([type=hidden]),textarea').length"
fails = []
for path, view, least in (("/setlist/", {"v":"song", "key":"e0"}, 5), ("/setlist/?wt", {"v":"song", "key":"e0"}, 5), ("/setlist/", {"v":"library"}, 1), ("/setlist/?wt", {"v":"library"}, 1),
                          ("/setlist/?wt", {"v":"show", "id":"sh-a"}, 1), ("/setlist/?wt", {"v":"watch"}, 1)):
    t = T(path, view=view); pg = t.pg; tag = path + " " + view["v"]
    if view["v"] == "show": pg.locator(".info").click(); pg.wait_for_timeout(400)   # Setup
    bad = pg.evaluate(BAD); t.ok(not bad, f"{tag}: no field offers autofill ({pg.evaluate(COUNT)} fields)", bad)
    t.ok(pg.evaluate(COUNT) >= least, f"{tag}: there are fields to check", pg.evaluate(COUNT))
    if view["v"] == "song":
        k = pg.locator("[data-keyrow] input").first
        k.fill("Bb"); k.press("Escape"); pg.wait_for_timeout(100)
        t.ok(k.input_value() == "Bb" and k.evaluate("e => e.type") == "search", f"{tag}: Esc doesn't empty a field")
        k.dispatch_event("change"); pg.wait_for_timeout(200)
        t.ok(next(d for d in t.db()["Details"] if d["Entry ID"] == "e0").get("Key") == "Bb", f"{tag}: the Key still saves")
    t.ok(not t.errs, f"{tag}: no page errors", t.errs); fails += t.fails; last = t; 
    if view["v"] != "watch": t.b.close(); t.p.stop()
# Finder, including a field added later, with number and address boxes; then the same page with a mouse
pg = last.pg; pg.goto(BASE + "/"); pg.wait_for_timeout(500)
ADD = "() => { for (const y of ['text', 'number', 'url']) { const i = document.createElement('input'); i.type = y; i.id = 'x' + y; document.body.append(i); } }"
pg.evaluate(ADD); pg.wait_for_timeout(50); bad = pg.evaluate(BAD); last.ok(not bad, "Finder: static fields and fields added later are covered", bad)
pg.locator("#xnumber").press_sequentially("1a9b7"); last.ok(pg.locator("#xnumber").input_value() == "197", "a number box still takes digits only")
last.ok(pg.locator("#xurl").get_attribute("inputmode") == "url", "an address box keeps its keyboard")
d = last.b.new_page(); d.goto(BASE + "/"); d.evaluate(ADD); d.wait_for_timeout(50)
last.ok(d.evaluate("['text','number','url'].every(y => { const e = document.getElementById('x' + y); return e.type === y && e.autocomplete === 'off'; })"), "with a mouse the types stay, autocomplete is off")
fails = fails + [f for f in last.fails if f not in fails]; last.b.close(); last.p.stop()
print("\nFAILED: " + ", ".join(fails) if fails else "\nall pass"); raise SystemExit(1 if fails else 0)

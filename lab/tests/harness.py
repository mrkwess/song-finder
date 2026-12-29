"""Shared helpers for the set builder tests: seeded local copy (values as text, no sheet), phone screen, real touch via CDP.
See README.md, "How to build a test here"."""
import json, sys
from playwright.sync_api import sync_playwright

BASE = "http://localhost:8765"
SONGS = ["Alpha", "Bravo", "Charlie", "Delta", "Echo", "Foxtrot"]

def seed_db():
    songs = [{"id": f"e{i}", "title": t, "writers": "", "mbid": "", "key": f"e{i}"} for i, t in enumerate(SONGS)]
    slots = [{"Show ID": "sh-a", "Set": "1", "Pos": "1", "Entry ID": "e0"}, {"Show ID": "sh-a", "Set": "1", "Pos": "2", "Entry ID": "e1"},
             {"Show ID": "sh-a", "Set": "1", "Pos": "3", "Entry ID": ""}]
    slots += [{"Show ID": "sh-a", "Set": "0", "Pos": "", "Entry ID": f"e{i}"} for i in (2, 3, 4, 5)]
    return {"songs": songs, "Details": [{"Entry ID": f"e{i}", "Title": t, "Duration": "3:00"} for i, t in enumerate(SONGS)],
            "Shows": [{"Show ID": "sh-a", "Name": "Pub night", "Gap (sec)": "30", "Type": ""},
                      {"Show ID": "sh-b", "Name": "Empty gig", "Gap (sec)": "30", "Type": ""},
                      {"Show ID": "sh-c", "Name": "Wedding", "Gap (sec)": "30", "Type": ""}],
            "Sets": [{"Show ID": "sh-a", "Set": "1", "Target (min)": "20", "Flex (min)": "0"}], "Slots": slots, "Runs": [], "at": 1}

class T:
    def __init__(self, path="/setlist/?classic", view=None, db=None, boxes=None, width=390):
        """width: 390 = a phone (Staging is a bottom sheet); 760 = the wide layout (Staging a tile), still with touch."""
        """boxes: which show-page boxes start open (box.js remembers them per show); default Set 1 and staging, as the tests expect."""
        self.p = sync_playwright().start(); self.b = self.p.chromium.launch()
        self.ctx = self.b.new_context(viewport={"width": width, "height": 760}, has_touch=True, is_mobile=True)
        self.pg = self.ctx.new_page(); self.errs = []; self.fails = []
        self.dialogs = []; self.answer = True
        self.pg.on("pageerror", lambda e: self.errs.append(str(e)))
        self.pg.on("dialog", lambda d: (self.dialogs.append(d.message), d.accept() if self.answer else d.dismiss()))
        self.pg.goto(BASE + path)
        self.pg.evaluate("([db, v, bx]) => { localStorage.clear(); localStorage.setItem('sb.db', JSON.stringify(db)); if (v) localStorage.setItem('sb.view', JSON.stringify(v)); if (v && v.id) localStorage.setItem('box.show:' + v.id, JSON.stringify(bx)); }", [db or seed_db(), view, boxes if boxes is not None else {"set:1": True, "stage": True}])
        self.pg.reload(); self.pg.wait_for_timeout(400)
        self.cdp = self.ctx.new_cdp_session(self.pg)
    def db(self): return self.pg.evaluate("JSON.parse(localStorage.getItem('sb.db'))")
    def ok(self, cond, name, got=""):
        print(("PASS " if cond else "FAIL ") + name + (" :: " + repr(got) if got != "" else "")); cond or self.fails.append(name)
    def center(self, sel):
        """Scroll the target to the middle and check a finger there would land on it (notion 54)."""
        self.pg.locator(sel).first.evaluate("e => e.scrollIntoView({ block: 'center' })"); self.pg.wait_for_timeout(120)
        b = self.pg.locator(sel).first.bounding_box()
        hit = self.pg.evaluate("([s, x, y]) => { const t = document.querySelector(s), e = document.elementFromPoint(x, y); return !!(t && e && t.contains(e)); }", [sel, b["x"] + b["width"] * 0.8, b["y"] + b["height"] / 2])
        if not hit: raise RuntimeError("target covered: " + sel)
        return b
    def touch(self, kind, x=None, y=None):
        self.cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [] if kind == "touchEnd" else [{"x": x, "y": y}]})
    def watch_cancelable(self):
        self.pg.evaluate("() => { window.__c = []; addEventListener('touchmove', e => __c.push(e.cancelable), { capture: true, passive: true }); }")
    def cancelables(self): return self.pg.evaluate("window.__c || []")
    def path(self, sel, pts, ms=14, start=0.8):
        """Touch the row at `start` of its width, move through (dx, dy) offsets, let go."""
        b = self.center(sel); x0, y0 = b["x"] + b["width"] * start, b["y"] + b["height"] / 2
        self.touch("touchStart", x0, y0)
        for dx, dy in pts: self.touch("touchMove", x0 + dx, y0 + dy); self.pg.wait_for_timeout(ms)
        self.touch("touchEnd"); self.pg.wait_for_timeout(350)
    def swipe(self, sel, frac=0.7, steps=12, ms=14):
        w = self.pg.locator(sel).first.bounding_box()["width"]
        self.path(sel, [(-w * frac * i / steps, 0) for i in range(1, steps + 1)], ms)
    def hold_move(self, sel, dy, hold=450, mid=None):
        """Hold, then move dy px in 10 steps; mid() runs halfway through the move (e.g. a redraw)."""
        b = self.center(sel); x, y = b["x"] + 40, b["y"] + b["height"] / 2
        self.touch("touchStart", x, y); self.pg.wait_for_timeout(hold)
        for i in range(1, 11):
            self.touch("touchMove", x, y + dy * i / 10); self.pg.wait_for_timeout(16)
            if i == 5 and mid: mid()
        self.touch("touchEnd"); self.pg.wait_for_timeout(350)
    def undo(self):
        """Press the Undo pill if it's showing (a failed step may not have made one; the test goes on)."""
        u = self.pg.locator("#undo button")
        if u.count() and u.first.is_visible(): u.first.click(); self.pg.wait_for_timeout(250)
    def screen_ok(self):
        import re; return not re.search(r"\b(undefined|NaN)\b", self.pg.evaluate("document.body.innerText"))
    def done(self):
        self.ok(self.screen_ok(), "no undefined/NaN on screen"); self.ok(not self.errs, "no page errors", "|".join(self.errs))
        self.b.close(); self.p.stop(); sys.exit(1 if self.fails else 0)

"""Mockup lab/workbench.html (tightened Work Bench, Dec 21): rename survives the phone keyboard, the left column's
drop-down, and the split's rule (each column shows something that exists, never the same twice) under random actions.
Run: python3 lab/tests/mock_workbench.py   (needs playwright + chromium; opens the file directly, no server)"""
import pathlib, sys
from playwright.sync_api import sync_playwright
URL = (pathlib.Path(__file__).resolve().parents[1] / "workbench.html").as_uri()
fails = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  ({info})" if info else "")); ok or fails.append(name)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 412, "height": 915}, has_touch=True, is_mobile=True)
    g = ctx.new_page(); errs = []; g.on("pageerror", lambda e: errs.append(str(e)))
    g.goto(URL); g.get_by_role("button", name="Your layout, tightened").tap(); g.locator("[data-k=live] [data-val=true]").tap()
    cdp = ctx.new_cdp_session(g)
    def press(sel, ms=60):
        l = g.locator("#phoneBox " + sel).first; l.scroll_into_view_if_needed(); r = l.bounding_box()
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": r["x"] + r["width"] / 2, "y": r["y"] + r["height"] / 2}]})
        g.wait_for_timeout(ms); cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []}); g.wait_for_timeout(300)
    for sel, ms in (("[data-id=name] h1", 60), (".col.c1 [data-settitle]", 600), ('[data-tab="1"]', 600)):
        press(sel, ms); g.set_viewport_size({"width": 412, "height": 520}); g.wait_for_timeout(300)
        check(f"rename box survives the keyboard: {sel}", g.locator(".renamebox").count() == 1)
        g.keyboard.press("Escape"); g.set_viewport_size({"width": 412, "height": 915}); g.wait_for_timeout(200)
    press("[data-id=Ladd]"); check("opening a list leaves the keyboard down", not g.evaluate("document.activeElement.matches('input')")); press("[data-sh=close]")
    press(".col.c0 [data-left]"); press('[data-opt="1"]')
    check("left drop-down puts Set 2 on the left", g.evaluate("T.left") == 1)
    bad = g.evaluate("""()=>{ const bad={}; let seed=7; const R=n=>{ seed=(seed*1103515245+12345)%2147483648; return (seed>>16)%n; };
      const note=k=>{ bad[k]=(bad[k]||0)+1; };
      for(let i=0;i<3000;i++){ const n=T.sets.length, op=R(9);
        if(op===0) putIn(0, R(n+1)===n ? "st" : R(n||1));
        else if(op===1){ const v=R(n+1)===n?"st":R(n||1); showRight(v); render(); }
        else if(op===2 && n) sheetAct("del:"+R(n));
        else if(op===3 && n<7) sheetAct("newset");
        else if(op===4 && n) dropSet(R(n), {to:R(n+1)});
        else if(op===5 && n) dropSet(R(n), {col:R(2)});
        else if(op===6 && n){ T.picks=new Set(T.staging.filter(()=>!R(6))); if(T.picks.size) doMove(R(n+1)===n?"new":R(n)); }
        else if(op===7){ T.picks=new Set(T.staging.filter(()=>!R(8))); doRemove(R(4)?"back":"out"); }
        else if(n){ const k=R(n); T.pick={i:k, pos:R(T.sets[k].slots.length+1), sel:["m"+(1+R(6))], q:""}; savePicks(); }
        if(T.left===T.shown[0]) note("same list in both columns");
        if([T.left,T.shown[0]].some(v=>v!=="st" && !T.sets[v] && T.sets.length)) note("column shows a missing set");
        const all=T.sets.flatMap(x=>x.slots.filter(Boolean));
        if(new Set(all).size!==all.length) note("song in two slots");
        if(all.some(id=>!T.staging.includes(id))) note("placed song not in the show");
      } return bad; }""")
    check("3000 random actions keep the columns and songs consistent", not bad, bad)
    check("no page errors", not errs, errs[:2])
sys.exit(1 if fails else 0)

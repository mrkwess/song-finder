"""select.js alone, Dec 18: no app around it, no server. Keys are plain strings; the groups stand in for tabs.
Checks the mode switch, tick order, picks that stay across groups, per-group counts, add / remove / prune, one change call per
change (none for a no-op), stop clearing everything, the drag block, and that two selections don't share state.
Run: python3 lab/tests/select_engine.py   (needs playwright + chromium; no server). SELECT_SRC=path tests another copy."""
import asyncio, os, pathlib
from playwright.async_api import async_playwright
SRC = pathlib.Path(os.environ.get("SELECT_SRC") or pathlib.Path(__file__).resolve().parents[2] / "select.js")
fails = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  ({info})" if info else "")); ok or fails.append(name)

SETUP = """
window.where = { a:['stage','set:1'], b:['stage'], c:['stage','set:2'], d:['stage','set:1'] };   // a song shows in the Shortlist and in its set
window.log = [];
window.S = Select.make({ profile:'songs', groupsOf:k => where[k], onChange:s => log.push(s.count + ':' + s.keys().join('')) });
0"""

async def main():
  async with async_playwright() as p:
    b = await p.chromium.launch(); ctx = await b.new_context(); pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.goto("data:text/html,<html><body></body></html>"); await pg.add_script_tag(path=str(SRC)); await pg.evaluate(SETUP)
    ev = pg.evaluate

    # 1. off by default; ticking does nothing until the mode is on
    check("off by default, no picks", await ev("!S.on && S.count === 0 && S.keys().length === 0"))
    check("toggle and add do nothing while off", await ev("S.toggle('a') === false && S.add(['a','b']) === 0 && S.count === 0 && log.length === 0"))
    check("drag is not blocked while off", await ev("S.blocksDrag === false"))
    await ev("S.start()")
    check("start turns it on and tells the page once", await ev("S.on === true && log.length === 1"))
    await ev("S.start()")
    check("start again changes nothing and says nothing", await ev("log.length === 1"))
    check("drag is blocked while selecting (songs profile)", await ev("S.blocksDrag === true"))

    # 2. tick, untick, tick order
    await ev("log.length = 0; S.toggle('b'); S.toggle('a'); S.toggle('c')")
    check("keys come back in tick order", await ev("S.keys().join('') === 'bac'"), await ev("S.keys().join('')"))
    check("has / count", await ev("S.has('a') && !S.has('d') && S.count === 3"))
    await ev("S.toggle('b'); S.toggle('b')")
    check("un-ticking and ticking again puts it last", await ev("S.keys().join('') === 'acb'"), await ev("S.keys().join('')"))
    check("toggle returns the new state", await ev("S.toggle('d') === true && S.toggle('d') === false"))
    check("one change call per toggle, none lost", await ev("log.length === 3 + 2 + 2"), str(await ev("log.length")))

    # 3. picks stay across groups; counts per group; a key in two groups counts in both, count stays the number of picks
    await ev("S.stop(); S.start(); S.toggle('a'); S.toggle('b'); S.toggle('c')")
    check("counts per group", await ev("JSON.stringify(S.counts()) === JSON.stringify({ stage:3, 'set:1':1, 'set:2':1 })"), await ev("JSON.stringify(S.counts())"))
    check("count is picks, not group memberships", await ev("S.count === 3"))
    await ev("S.toggle('a')")
    check("un-ticking drops it from every group's count", await ev("JSON.stringify(S.counts()) === JSON.stringify({ stage:2, 'set:2':1 })"), await ev("JSON.stringify(S.counts())"))
    await ev("window.S2 = Select.make({ profile:'songs' }); S2.start(); S2.toggle('a')")
    check("no groupsOf means no counts, no crash", await ev("JSON.stringify(S2.counts()) === '{}' && S2.count === 1"))

    # 4. add / remove: all-in-this-tab
    await ev("S.stop(); S.start(); S.toggle('c'); log.length = 0")
    check("add skips what is picked, keeps its place, returns how many are new", await ev("S.add(['a','c','b']) === 2 && S.keys().join('') === 'cab'"), await ev("S.keys().join('')"))
    check("add calls onChange once", await ev("log.length === 1"))
    await ev("log.length = 0")
    check("add of picked keys changes nothing and says nothing", await ev("S.add(['a','b']) === 0 && log.length === 0"))
    check("remove takes the named ones out, in any state", await ev("S.remove(['a','zzz']) === 1 && S.keys().join('') === 'cb' && log.length === 1"))
    await ev("log.length = 0")
    check("remove of absent keys says nothing", await ev("S.remove(['a']) === 0 && log.length === 0"))

    # 5. prune: picks that are gone
    await ev("S.stop(); S.start(); S.add(['a','b','c','d']); log.length = 0")
    check("prune drops picks not in the list, keeps the order of the rest, one call", await ev("S.prune(['d','b','x']) === 2 && S.keys().join('') === 'bd' && log.length === 1"), await ev("S.keys().join('')"))
    await ev("log.length = 0")
    check("prune with everything still there says nothing", await ev("S.prune(['b','d']) === 0 && log.length === 0"))

    # 6. stop clears everything; a new start is fresh
    await ev("log.length = 0; S.stop()")
    check("stop: off, no picks, drag free again, one call", await ev("!S.on && S.count === 0 && !S.blocksDrag && log.length === 1"))
    await ev("log.length = 0; S.stop()")
    check("stop while already off and empty says nothing", await ev("log.length === 0"))
    await ev("S.start(); S.toggle('a'); S.stop(); S.start()")
    check("picks do not survive stop and start", await ev("S.count === 0 && JSON.stringify(S.counts()) === '{}'"))

    # 7. keys() is a copy; two selections are independent; unknown profile is an error
    await ev("S.toggle('a'); S.keys().push('hack')")
    check("keys() is a copy", await ev("S.keys().join('') === 'a'"))
    check("two selections do not share picks", await ev("S2.keys().join('') === 'a' && (S.toggle('b'), S2.has('b') === false)"))
    check("an unknown profile throws", await ev("(() => { try { Select.make({ profile:'nope' }); return false; } catch (e) { return /unknown profile/.test(e.message); } })()"))
    check("no page errors", not errs, str(errs))
    await b.close()
  print("\n%d failed" % len(fails) if fails else "\nall passed"); raise SystemExit(1 if fails else 0)
asyncio.run(main())

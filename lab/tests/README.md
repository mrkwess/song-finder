# Set builder tests

Playwright scripts on a phone-sized screen (390 × 760), seeded with data written as text the way the sheet sends it.
They don't touch the sheet. Not needed to run the app; GitHub Pages serves this folder but nothing links to it.

Run from the repo root, with the local server started in the same command:

    pip install playwright && playwright install chromium   # once
    (python3 -m http.server 8765 >/dev/null 2>&1 & sleep 1; python3 lab/tests/budget_countdown.py; kill %1)

Each script prints PASS/FAIL per check and exits 1 on any failure.
A fix ships with a test that fails on the commit before it (notion 50).

| Script | Checks |
|---|---|
| budget_countdown.py | A set's tick list: "−n songs · −m:ss" countdown, "+n" amber when over, Over tags on the last songs ticked past the empty slots (`f34ae77`) |
| sf_remove_instant.py | Song finder: tapping ✓ shows ＋ at once while "Removing…"; flips back to ✓ if the sheet keeps the song for its notes. Fake sheet via `page.route`; slow sheet by wrapping `fetch` in the page (a route handler can't wait without blocking the test) |

## How to build a test here (method, kept from Dec 13)

- **Seed, don't sync:** write `sb.db` (and `sb.view`, e.g. `{v:"show", id:"S1"}`) into localStorage, then reload. With no `ms.sheet` set, nothing is sent anywhere.
- **Seed values as text**, the way the sheet sends them (`"Set":"1"`, `"Duration":"3:00"`) (notion 48).
- **Real touch needs CDP:** Playwright's `tap()` is not a real touch sequence. For swipes and hold-drags, send `Input.dispatchTouchEvent` (touchStart / touchMove… / touchEnd) through `page.context().newCDPSession(page)`, with short waits between moves.
- **Did the browser steal the gesture?** Record `e.cancelable` on every `touchmove` (capture, passive). `false` from move 2 on means Chrome claimed the touch for scrolling (the Dec 13 swipe bug).
- **Aim where a finger can land:** scroll the target to the centre first and check `document.elementFromPoint` hits inside it; fixed bars (sync bar, Undo pill) cover rows near the edges (notion 54).
- **Confirm boxes:** answer them with `page.on("dialog", d => …accept()/dismiss())`; record the message to check it.
- **Read results from the data, not only the screen:** `JSON.parse(localStorage.getItem("sb.db"))` after each action; also check the page text for `undefined` / `NaN` and collect `pageerror`s.
- **Prove the test aims at the change:** run it on the commit before (`git stash`, run, `git stash pop`); it must fail there (notion 50).
- **Server and test in one command** (a server left running from an earlier command is stopped between calls).
- **Rebuild, don't hoard:** a test for older code gets rebuilt when that code is about to change, against the code as it is then.

## Not yet rebuilt

The 7 scripts from Dec 13 (show-page gestures, home swipe delete, home Select/Delete, swipe feel, flick, fill from staging, old budget line) were lost with that chat's workspace. Rebuild t1 show-page gestures, swipe feel and flick at the start of gestures module step 3, before the inline gesture code is deleted.

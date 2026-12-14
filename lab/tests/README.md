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

Still missing: the 7 scripts from Dec 13 (show-page gestures, home swipe delete, home Select/Delete, swipe feel, flick, fill from staging, budget line); they were lost with that chat's workspace.

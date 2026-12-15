# Set builder tests

Playwright scripts on a phone-sized screen (390 × 760; `T(width=760)` for the wide layout, which `sb_boxes.py` and `sb_gestures_show.py` use since Staging became a sheet on phones), seeded with data written as text the way the sheet sends it.
They don't touch the sheet. Not needed to run the app; GitHub Pages serves this folder but nothing links to it.

Run from the repo root, with the local server started in the same command:

    pip install playwright && playwright install chromium   # once
    python3 -m http.server 8765 >/dev/null 2>&1 & SP=$!; sleep 1
    cd lab/tests && for f in *.py; do [ "$f" = harness.py ] || { timeout 90 python3 "$f" >/dev/null 2>&1; echo "$f: $?"; }; done; kill $SP

(Use the server's PID, not `kill %1`: job numbers got mixed up and killed the test run.)

Each script prints PASS/FAIL per check and exits 1 on any failure.
A fix ships with a test that fails on the commit before it (notion 50).

| Script | Checks |
|---|---|
| budget_countdown.py | A set's tick list: "−n songs · −m:ss" countdown, "+n" amber when over, Over tags on the last songs ticked past the empty slots (`f34ae77`) |
| sb_gestures_show.py | Show page: hold-drag reorder, Undo, diagonal swipe, rows pan-y, slow short swipe springs back, flick completes, vertical move scrolls, swipe per row kind (song → staging, empty slot removed, staged → out of show), no stuck floating copy when the page redraws mid-drag or the phone adds mouse events, and the drop still lands; `document` holds a blocking touchmove listener from touch start (else a phone's Chrome scrolls under a lifted row; headless can't feel this, so the listener is checked through CDP `DOMDebugger.getEventListeners`). Uses `harness.py` |
| box_engine.py | `box.js` alone on `lab/box.html`: fold by header, aria-expanded, closed boxes build no body, remembered after reload, Expand / Collapse all (remembered), ⚠ runs without folding, ⋯ menu (one at a time, closes on outside tap, Esc, or an item), Box.menu, Box.setOpen (remembered), o.lead before the name without folding; profiles (Dec 14): row by default, tile shows o.tile while closed, opens from a tap anywhere but its ⚠ / ⋯, closes from its header, spans the row when open (the page's CSS), remembered. Checked to fail with remembering removed, bodies always built, tap-anywhere off, and tile extras kept while open |
| sb_boxes.py | Show page as boxes: Show details folds (collapsed when songs are placed, expanded for a show with none), status line under the show name, Copy / Delete only in the show's ⋯, song-times note inside Show details, Expand / Collapse all from the show's ⋯; each set a box (header filled/slots · time, ⚠ button, ⋯ → Delete set with Undo, closed = no slots); staging a box (n songs · m not in a set, its tools and songs inside); Select per box (set ⋯ → its slots only, staging ⋯ → its songs, show ⋯ → sets with header ticks: Move up keeps state and ticks, Delete renumbers; checked to fail when other boxes' rows can tick); header gestures: a song dropped on a closed set's header fills its first empty slot or a new one, hold a set's header then move reorders sets, tap still folds, no swipe on headers (checked to fail without holdOn and without the header drop). Grows with each port step |
| layout_engine.py | `layout.js` on `lab/layout.html` with box.js tiles and gestures.js: 2 columns on a phone, 4 on desktop; Show details and Staging side by side, Sets its own group; an open card spans its row and the gap before it stays (no dense packing); DOM order is the page's; hold-move a closed tile (real touch via CDP): one floating copy and one mark while lifted, `onMove(from, to)`, the page reorders, nothing left behind, every move cancelable, the hold doesn't also open the tile; the engine stores no order; `document` holds a blocking touchmove listener; an open card lifts by its header only (not its body); a drop outside does nothing; cards outside the scoped layout don't lift. Checked to fail with dense packing, open cards not spanning, aim never null outside, a whole open card lifting, and no engine |
| sb_sheet.py | **Phone (390 px):** Staging is a bottom sheet (box.js sheet): on the status bar, the page leaves room, swipe up / down on its header steps closed / half / full, a staged song drags up out of it onto a set tile (first empty slot), the page doesn't scroll while the finger is over it (gestures.js `edges`), the Undo pill sits above it, a set's song dropped on the closed sheet goes back to staging, Select songs puts its bar inside it. Fails 5 checks on the commit before |
| gestures_engine.py | `gestures.js` alone on `lab/box.html?sheet`: swipeUp / swipeDown on a sheet header (one step each, release not also a tap, plain touch tap still works), touch-action none for items with vertical swipes, pan-y for others. Fails on the commit before |
| sw_fresh.py | The set builder's offline cache never serves a stale copy while online: its own server sends GitHub Pages' `Cache-Control: max-age=600`; after a push (file changed, release number bumped) opening the app again gets the new page and the new shared script; offline the last copies still open; every shared script's `?v=` equals the number in sw.js's cache name. Fails on the commit before, and with either half of the fix alone. Needs no other server |
| mock_worktable.py | Mockup `lab/worktable.html` (Tabs worktable, Dec 15), from the file: two columns (left stays, right shows the tapped tab; hold a tab or header, drop on a column = put there or swap; tap a header = it closes, the next tab not showing takes its place); set names stay with the set, position as a circled number; Rename, the page never scrolls; ⌕ search popup (where each song is, Add to / Move to / Show it, menu shown inside the dialog); drags onto an empty slot, between slots (takes the nearest empty slot below), mid-list move down, onto a closed set's tab, back to Staging by tab (open or closed); swipe left per row kind, a short slow swipe springs back, Undo; empty-slot menu; menus close on an outside tap without acting under it, on Esc; ⋯ Add slot, Move right; Select bar inside the column, To staging; tick list comma search and countdown; Setup length step, Back closes; '+' adds a set; rows pan-y; blocking touchmove listener. Seen to fail with the empty-slot take, swipes, the menu veil and the blocking listener each broken |
| sb_setup.py | Setup (worktable port step 1, Dec 15), phone: ⓘ and a tap on the status line open it full screen; it holds the show's fields and the song-times note, and the sets (length, ±, slots, ×); ＋ Add a set adds and redraws with Setup still open; Back and Esc close it; a set's ⋯ → Length and slots… opens it with that set marked; × deletes a set. Step 1b: no Show details box, no rollers in a set (fit line stays), date and start on the status line, a new show opens in Setup and Back stays on it. Each step fails on the commit before |
| sb_gestures_home.py | Home list: swipe delete with Undo, question only for shows with placed songs, Cancel keeps, Undo restores all rows, no swipes while selecting |
| sf_remove_instant.py | Song finder: tapping ✓ shows ＋ at once while "Removing…"; flips back to ✓ if the sheet keeps the song for its notes. Fake sheet via `page.route`; slow sheet by wrapping `fetch` in the page (a route handler can't wait without blocking the test) |

## How to build a test here (method, kept from Dec 13)

- **Seed, don't sync:** write `sb.db` (and `sb.view`, e.g. `{v:"show", id:"S1"}`) into localStorage, then reload. With no `ms.sheet` set, nothing is sent anywhere.
- **Seed values as text**, the way the sheet sends them (`"Set":"1"`, `"Duration":"3:00"`) (notion 48).
- **Real touch needs CDP:** Playwright's `tap()` is not a real touch sequence. For swipes and hold-drags, send `Input.dispatchTouchEvent` (touchStart / touchMove… / touchEnd) through `page.context().newCDPSession(page)`, with short waits between moves.
- **Did the browser steal the gesture?** Record `e.cancelable` on every `touchmove` (capture, passive). `false` from move 2 on means Chrome claimed the touch for scrolling (the Dec 13 swipe bug). **But** headless Chrome didn't claim it even with `touch-action: pan-y` removed (checked Dec 14 by breaking the code on purpose), so the test also checks the computed `touch-action` itself.
- **When headless can't feel it, check the rule:** a phone's Chrome decides at touchstart whether to wait for the page (blocking touchmove listener present?) and whether to scroll (`touch-action`); headless doesn't. Check those directly: computed style, and `DOMDebugger.getEventListeners` on `document` through the CDP session (Dec 14 pm, after a fix moved the listener and broke drag on the phone only).
- **Make the test bite:** break the code on purpose (sed out the rule) and see a FAIL, then restore with `git checkout`. A test that passes on broken code is checking the wrong thing.
- **Boxes start closed** on the show page (remembered per show in `box.show:<id>`); `T(boxes=…)` seeds which are open (default Set 1 and staging).
- **Shared helpers** live in `harness.py` (`T`: seeded page, `swipe`, `path`, `hold_move`, `center`, `undo`, `db`, `ok`, `done`).
- **Aim where a finger can land:** scroll the target to the centre first and check `document.elementFromPoint` hits inside it; fixed bars (sync bar, Undo pill) cover rows near the edges (notion 54).
- **Confirm boxes:** answer them with `page.on("dialog", d => …accept()/dismiss())`; record the message to check it.
- **Read results from the data, not only the screen:** `JSON.parse(localStorage.getItem("sb.db"))` after each action; also check the page text for `undefined` / `NaN` and collect `pageerror`s.
- **Prove the test aims at the change:** run it on the commit before (`git stash`, run, `git stash pop`); it must fail there (notion 50).
- **Server and test in one command** (a server left running from an earlier command is stopped between calls).
- **Rebuild, don't hoard:** a test for older code gets rebuilt when that code is about to change, against the code as it is then.

- **Look at it:** `python3 shot.py out.png` saves a full-page phone screenshot of the seeded show page (optional JS to run first). Look at every UI step before committing it (notion 51).
- **An open menu covers what's under it:** a real tap there lands on the menu. To reach a covered button in a test, press it from script (`locator.evaluate("b => b.click()")`) and say why.
- **Aim past a midline:** a drag that ends exactly on a target's midline is ambiguous (before or after?). Aim clearly past it, the way a finger would.
- **Break from a saved copy, never with `git checkout`:** while the change is uncommitted, `git checkout <file>` after a deliberate break also throws away the change itself (Dec 14 eve: the tile work vanished and the "clean" runs failed). Copy the good files to `/tmp/good/` first and restore with `cp`; or commit first and break against the commit.
- **Measure a target after the scroll:** a helper that scrolls the source into view moves the page, so a point measured before it lands somewhere else. Pass the target as a function measured after the scroll (`hold_to(src, lambda: …)` in `layout_engine.py`).
- **Build the situation the rule protects:** a check for "gaps are never filled" needs a gap (open the *second* card of two columns, not the third); a check for "a drop outside does nothing" needs a drop that would otherwise change something (not the last card dropped at the end).
- **Break the whole rule:** `0 && a || b || c` switches off only `a`. Replace the whole condition (by script, with an exact-once check), and see the FAIL.
- **Reproduce caching with the real header:** a plain local server sends no `Cache-Control`, so a staleness bug can't show. Serve with the production header (`sw_fresh.py` sends GitHub Pages' `max-age=600`), and change a file at least a second after serving it (Python's server compares whole seconds).
- **One test file per port, growing a step at a time** (`sb_boxes.py`): each step adds its checks, run on the commit before (fails) and after (passes).

- **Mockups get tests too** (Dec 14, night): `mock_arrange.py` drives `lab/arrange.html` straight from the file (no server), with real touches through CDP.
- **A finger only drops on what it can see:** centre both ends of a drag in their scroll box (a window body, a column, the sheet), then check each is inside the screen *and* inside its scroll box. A row clipped by its scroll box still has a bounding box on screen, so a touch "on" it lands on whatever is in front.
- **Some targets are only reachable by edge-scroll:** script it the way a hand does it: hold at the edge, poll until the target is in view, then move onto it and drop. That also tests the edge-scroll.
- **Guards the page adds show up in tests:** the mockup ignores taps for 400 ms after a drop (so a drop doesn't also open a tile); a test's quick tap after a drop vanished. Wait the guard out.
- **Phone emulation widens the page:** an element wider than the screen (a `white-space: nowrap` label in a flex row) makes `innerWidth` grow, and everything sized from it grows too (windows came out 520 px on a 390 px screen). Give flex labels `min-width: 0`.
- **Screenshots catch transitions mid-turn:** a chevron rotating 0.15 s looked wrong in a screenshot taken right after the tap. Wait for the transition, or read the computed style.
- **Move to the middle, not the end:** an insert that clamps at the end of a list hides an off-by-one (the "move down" check passed with the adjustment removed until it dropped mid-list).

## Not yet rebuilt

From the 7 Dec 13 scripts lost with that chat: home Select → Delete n, and Fill from staging. Rebuild when that code next changes.

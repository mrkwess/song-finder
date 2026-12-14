# Engines and profiles

How the shared modules here are shaped (Dec 14, 2026). Every new family of things (lists, boxes, gestures, filters, layout) follows this. The rule: things that are alike behave the same everywhere. One engine does the work, a profile says what it means for that family, and a page can tweak its profile. Never copy an engine.

## The six slots

| Slot | What it is | Where it lives |
|---|---|---|
| 1. Engine | The mechanism. No word from the domain (no song, show or set). | `<name>.js`, one IIFE, one global (`window.Gestures`) |
| 2. Profile | A named preset of what things *mean* and how they *feel*, e.g. `construct`: swipe left = remove, hold 350 ms. | A `PROFILES` table in the engine file. Added only when a **second real use** needs different behaviour. |
| 3. Page tweaks | What this page changes on top of its profile, and what each meaning *does* here. | The options object passed to `attach` / `make` / `mount` |
| 4. Stored overrides | View state or settings remembered on this device, always with a reset. | localStorage. The engine owns the mechanism; the page names the key (a scope). |
| 5. Test page | The engine alone, with no app around it. | `lab/<name>.html` |
| 6. Tests | Engine tests first, then one growing test file per port. | `lab/tests/<name>_engine.py`, `lab/tests/<page>_<name>.py` |

Layering order is always: profile, then page tweaks, then stored overrides (`gestures.js`: `Object.assign(map, prof.gestures, o.gestures, over)`).

## Rules

1. **The engine knows mechanism; the page knows meaning.** The page passes callbacks (`actions`, `drag`, `body`, `fields`). The engine never reaches into the page.
2. **Engines don't call each other.** The page composes them. An engine may offer a helper shaped for another engine's options (e.g. a `{aim, clear, drop}` for `gestures.js`) without importing it.
3. **View state vs content.** An engine may remember *view* state (open/closed, a card's height). It never stores *content* (a set's order, a filter's rules, the songs). Content belongs to the page and the sheet.
4. **One handle back.** `attach` / `make` / `mount` returns something with the state the page may need and a way to undo it (`detach`), or the element.
5. **CSS is injected once by the engine**, using the page's CSS variables with fallbacks (`var(--line,#d9dfdb)`).
6. **The header comment states the precedent** at two levels: what the user sees, and how it's built (notion 57).
7. **Profiles wait for the second real use** (notion 58). One use means options, not a profile.

## The modules today

| | gestures.js | box.js | filter.js | layout.js (next) |
|---|---|---|---|---|
| Engine | yes | yes | yes (`compile`, `parse`, `mount`…) | to build |
| Profile | `construct` (`explore` planned for album swipe) | none yet; `row` and `tile` come with the layout engine (decided Dec 14: a closed card on the grid is a box with its second look) | none, correctly: what varies is data (the field list), not behaviour | `stack`, `grid` (both used on the show page) |
| Page tweaks | `gestures`, `actions`, `drag`, `kind`, `holdOn` | `name`, `status`, `warn`, `menu`, `body`, `lead` | `fields`, `find`, `resolve` | groups, columns, what a tile shows |
| Stored | `o.store` overrides (hook only; nothing writes it) | open/closed per scope; reset = `setAll` | none in the engine; the page stores the query (content) and "Show as text" via `o.text` | view only (desktop card height). **Not order:** the page hands order in and gets moves back (decided Dec 14) |
| Test page | `lab/gestures.html` | `lab/box.html` | **none** | `lab/layout.html` |
| Tests | `sb_gestures_show.py`, `sb_gestures_home.py` (no engine-only file) | `box_engine.py`, `sb_boxes.py` | **none** | `layout_engine.py`, then `sb_layout.py` |

Gaps, left until that code changes (tests are rebuilt when code is about to change, not hoarded): `filter.js` has no test page or tests; `gestures.js` has no engine-only test file; Song finder still draws its own filter builder instead of `Filter.mount`. `roller.js` is a single widget, not a family: no profile, no slots needed.

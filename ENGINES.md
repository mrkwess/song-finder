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

| | gestures.js | box.js | filter.js | layout.js |
|---|---|---|---|---|
| Engine | yes | yes | yes (`compile`, `parse`, `mount`…) | yes (`mount`, `dragFor`, `lift`) |
| Profile | `construct` (`explore` planned for album swipe); options `pan:"x"` (tab strips) and `scrollIn` (edge-scroll the box under the finger) since Dec 15 | `row`, `tile` (a closed card on a grid), `sheet` (pinned to the bottom of a phone screen), `column` (fills its height, body scrolls, header tap → the page; Dec 15) | none, correctly: what varies is data (the field list), not behaviour | `stack`, `grid` (both used on the show page); `split` (tabs + two columns, Dec 15: `Layout.split`, remembers which tab sits on each side per scope) |
| Page tweaks | `gestures` (incl. `swipeUp` / `swipeDown`), `actions`, `drag`, `kind`, `holdOn`, `edges` | `name`, `status`, `warn`, `menu`, `body`, `lead`, `tile` | `fields`, `find`, `resolve` | groups, columns, what a tile shows |
| Stored | `o.store` overrides (hook only; nothing writes it) | open/closed per scope, a sheet's height; reset = `setAll` | none in the engine; the page stores the query (content) and "Show as text" via `o.text` | nothing. **Not order:** the page hands order in and gets moves back (decided Dec 14) |
| Test page | `lab/gestures.html` | `lab/box.html` (`?sheet`, `?column`) | **none** | `lab/layout.html`, `lab/split.html` |
| Tests | `gestures_engine.py`, `sb_gestures_show.py`, `sb_gestures_home.py`, `layout_split.py` | `box_engine.py`, `sb_default.py` | **none** | `layout_engine.py`, `layout_split.py`, `sb_boxes.py` |

Lab only since release 97 (the old set builder layout used them; for the later trim to decide): box.js `tile` and `sheet`, layout.js `mount` / `dragFor` / `lift` (the grid) and `split` without `stack` (the tab strip).

`metronome.js` (Dec 17) has no profile: one use (Rehearse's count-in and click in `lab/stage.html`), engine test `lab/tests/metronome_engine.py`, lab page `lab/clicks.html` (compare click sounds, groupings and pulses).

`nofill.js` (Dec 24, release 70) keeps the browser's password, card and address offers off every field, including ones added later. Any new page with a typing field loads it first. No profile; test `lab/tests/sb_nofill.py`.

`clicks.js` (Dec 24) is the click sounds: `Clicks.voice(name)` (Stick, Dry, Thud: unpitched noise bursts) plugs into `metronome.js`'s `voice`. No profile; engine test `lab/tests/clicks_engine.py`.

`rhythm.js` (Dec 23) is pure: `Rhythm.cycle(meter, grouping, pulse)` returns one cycle of clicks (length in beats, level 3 / 2 / 1) for `metronome.js` to play; `options(meter)` and `pulses(meter, grouping)` say what a picker can offer. No profile, no page of its own; engine test `lab/tests/rhythm_engine.py`.

`mic.js` (Dec 28, release 90) opens the microphone and lets it go (`Mic.open({connect, onEnd})`); `listen.js` and `tuner.js` both use it, so load it first. Engine test: `lab/tests/listen_mic.py`.

`tunerscreen.js` (release 91) is its screen, shared by the app and `lab/tuner.html`, as `tonescreen.js` is.

`tuner.js` (Dec 28) hears a held note: `Tuner.detect(samples, sampleRate)` gives hertz (YIN; a strong pitch above 1900 Hz is read from `spectrum.js`, which the planned level meter will share), `Tuner.target(hz, instrument, locked)` says what to tune to (a new instrument is one line), `Tuner.mic()` feeds it from the microphone. No profile; test `lab/tests/tuner_engine.py`.

`meter.js` (Dec 28; in the app since release 92) measures level: `Meter.read(samples, sampleRate, perOctave)` gives the overall (unweighted, A, C), the highest spike and a level per band; `Meter.tracker()` keeps averages and peaks until reset; `Meter.tap(ctx, node, …)` reads any Web Audio node and `Meter.mic({ deviceId })` is one source among others. `MeterScreen.mount` draws readings alone, `MeterScreen.app` adds the microphone and Set floor (the app's screen). Calibration is one offset per source. No profile; test `lab/tests/meter_engine.py`.

`pitch.js` (Dec 24) is pure: `Pitch.hz({note, octave, a4, temperament, root})`, `nearest(hz, a4)`, `partial(hz, n)`; a temperament is one line in its table (12 cent offsets from equal). `tonegen.js` (Dec 24) is a steady test tone in hertz: source, filter, volume. Neither has a profile or is used by the app; both are used by `lab/tone.html`. Kept apart from `tone.js` (the pitch pipe) so the app is untouched. Engine test for both: `lab/tests/tonegen_engine.py`.

`tempo.js` (Dec 17) is the estimator that turns beats into a tempo: `Tempo.estimator({reset, keep})`, `hit(ms?)` returns a bpm or null. One use so far (the tap button in `lab/stage.html`); Song details still has its own inline copy, which moves onto it as a separate commit with its own test, and mic onsets feed `hit(ms)` later. Engine test `lab/tests/tempo_engine.py`; no test page, no profile (rule 7).

`listen.js` (Dec 17) hears sharp hits and stamps each one from the sample count: `Listen.detector({sampleRate, rise, floor, gap, warm})` (`push(samples)` returns hit times in ms) and `Listen.mic({onHit, onEnd, idle, wait})` (`start()` inside a tap, `stop()`). One use so far (the Listen button in `lab/stage.html`, feeding `tempo.js` through its own estimator because its times are on the audio clock). Engine tests `lab/tests/listen_engine.py` (synthetic sound) and `listen_mic.py` (fake mic wiring, and Chromium's fake microphone fed a generated clip); no test page, no profile (rule 7). Not here: hearing a beat inside music, starting a take from a count-off.

`select.js` (Dec 18) keeps a mode and a set of picked keys in tick order: `Select.make({profile, groupsOf, onChange})`, `start / stop / toggle / add / remove / prune`, `keys()`, `counts()`, `blocksDrag`. State only, not yet loaded by any page (step 1 of select mode, `docs/05-lists-and-verbs.md`); `engine test lab/tests/select_engine.py`. One profile (`songs`) so far. **Clean-up owed:** the old `SSEL` states in `setlist/index.html` (slots in one set, sets, home) are ported onto it later, each its own commit with a profile, and the box-scoped bars are retired once Yes has tried select mode on his phone.

Gaps, left until that code changes (tests are rebuilt when code is about to change, not hoarded): `filter.js` has no test page or tests; Finder still draws its own filter builder instead of `Filter.mount`.

`takes.js` (Dec 24) is pure: the rehearsal log in, takes and a length out. `Takes.replay(rows)` (go / pause / resume / stop / discard, an undo pops the row before it), `live`, `played(take, nowMs)`, `estimate(takes, entry, tempo)` (kept takes scaled by tempo), and `median(values)`, the plausibility rule (45 s to 20 min, within 0.6–1.6× the median) that the Show runs' `measure()` shares since release 71, when `measure()` also started counting kept takes as rehearsals (take + gap, scaled to the current tempo). Each take keeps its go row's `show`. No profile; used by `lab/stage.html` and the set builder; engine test `lab/tests/takes_engine.py`.

`tone.js` (Dec 23) is the pitch pipe: `Tone.button({key, onPress})` sounds the key's root while held, or latched by a tap (30 s at most; `stop()`); `Tone.a4()` is the reference pitch, stored on the device. Used by Song details and Rehearse; no profile (rule 7), engine test `lab/tests/tone_engine.py`. The A setting's only control is in Rehearse's Options for now.

## Releases

Pages that load these modules give them a release number (`../box.js?v=23`) equal to the number in their offline cache's name (`setbuilder-v23`), and bump both on every change: new addresses are the only thing no cache layer can serve stale (Dec 14; `lab/tests/sw_fresh.py` checks the two match). `icons.js` (Dec 15 evening) is a single widget too: inline SVG symbols from Lucide (ISC), `Icons.el(name)`, test page `lab/icons.html`; an icon goes in only where a known precedent exists. `roller.js` is a single widget, not a family: no profile, no slots needed. Since Dec 16 it has options, not profiles: `layout:"column"` (˄ value ˅, for pickers side by side), `values` (a list to pick from, e.g. note values), and an unset state (`value:null` + `start`: shows —, saves nothing until touched); test page `lab/roller.html`.

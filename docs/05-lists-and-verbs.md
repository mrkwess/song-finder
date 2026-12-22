# Lists and verbs: what did what (map of Dec 18, 2026)

A read-only map of every way a song gets into, out of, or between lists, taken at repo head `30a113e` (app release 50, `03727d5`). It is the baseline for the "lists and verbs" redesign and the notion 53 list of what the old paths did before any of them are replaced. Line numbers are `setlist/index.html` at that commit.

## The model (Yes, Dec 18; the frame for everything below)

- **Item:** a song. It lives once in the library; everything else holds references to it.
- **Containers hold items.** The **Show** contains the **Shortlist** and the **Sets**. The Shortlist carries songs with no fixed compartments; compartments can be made on the fly by definable groupings. A **Set** is divided into compartments called **slots**: a slot is the set's structure, holding a song, not a thing of its own (so slots are never picked; editing them is editing the set's shape, "Length and slots…").
- **Stencils.** Slot targets (tempo, energy, key…) are a stencil laid over the container: they describe a shape and suggest what should go where. **Suggestion authority only:** a song that misses its target is still placed (a warning at most, never a block), and the stencil itself is edited at its own overlay level. Today's code already behaves this way: `fit()` only ranks choices in Pick for slot, and set issues are warnings.
- **Attributes:** every type (song, set, show) has definable fields, edited the same way everywhere (the pickers).
- **Views:** filter, group and sort are lenses over a container. A filter uses fixed categories (`filter.js` field rules) and/or fuzzy matching (the search module). Song List's Group by and the Shortlist's groupings are one concept.
- **Verbs:** Add, Remove and Move act on items (below). **Select is a mode,** turned on or off.
- **A placement is a reference with a few fields of its own** (position; later any per-show note): "this song in this set", not the song.
- **Plugins:** tempo, tone, metronome, listen, Song finder and the like attach to the core rather than living in it, so features can be added and their connections decided per layer. **Don't write the plugin contract yet** (rule of three): write it down once tempo, metronome, listen and the next one or two show what they share. Likely questions it answers: which type it attaches to, which fields it reads and writes, where its controls show (notion 59).
- **The sheet stays the record.** Its tabs already fit the model (Shows = show attributes; the index rows = containment); nothing is restructured, things are just named by the model.

## Select mode (decided Dec 18; built, releases 51-52 and 58-61, behind `?wt`)

**Built (releases 51 and 52, reshaped after Yes's phone try, notion 104):** a tick-box icon in the Work Bench header (the screen owns the selection, notion 59) turns it into Done; the header reads "Pick songs" / "n picked". While on: tabs and columns work as normal; **every song row shows a checkbox** (not empty slots); **each list's title has a tri-state checkbox** (empty / dash / tick: tap = pick every song in that list, again = clear that list); a tap on a row picks it. No counts on the tabs. **Picks are keyed by song ID** (a song is in a show once, so its Staging row and its set row are one pick; notion 106) and kept in tick order. **Songs only** (no slots, no sets; picking sets stays its own selection, later the same engine with a sets profile). **Drag and swipe left are off** on rows while selecting (tabs and headers still rearrange). Engine: `select.js` (state only, `ENGINES.md`), page glue `WSEL` in `setlist/index.html`; the old box-scoped `SSEL` stays beside it and each turns the other off.

**Actions built (Dec 22, releases 58-61):** a bar at the foot once something is picked. **Move to ▸** this show's sets with their time, or ＋ New set (one slot per pick, 45 ± 5); tick order, empty slots first. **Add to ▸** another show's Shortlist only (Yes, Dec 22; not a set there), a copy, with Undo; no ＋ New show row. **Remove ▸** Back to the shortlist / Out of show. **Source slots stay as holes** after Move and Remove (Yes, Dec 22). Choices that would change nothing are greyed; picks clear after an action, the mode stays. **Still to do:** then Yes's phone check of the whole mode; then retire the old box-scoped bars one commit each and port slots, sets and home onto `select.js` (clean-up owed, `ENGINES.md`). Batch "Remove slots" moves to the set's shape editing. The 2-into-3 sets case is one pass: pick from Sets 1 and 2, Move to → ＋ New set. Phone-check questions: the header is crowded (the show name is clipped), and a list's status line is clipped by its title checkbox.

**The show's ⋯ on the Work Bench** (Dec 18, notion 105): Copy this show, Save as template, Delete show. Rename is the show's name; Expand / Collapse all are the tabs. The old page's menu is unchanged.

## Why this map exists (the lesson)

Features were added one request at a time, and each got its own doorway: its own dialog, its own selection state, its own action bar. Looked at together, most of them are the same few concepts. **The data had stayed unified; the interaction layer had not.** Lesson for any project: every so often, list the doorways by the concept underneath them, not by the feature that added them. Duplication shows up as several doorways for one concept.

## The verbs and levels (decided by Yes, Dec 18)

**Library ⊃ Show (its Shortlist) ⊃ Set.** Each level is a subset of the one above it. The same three verbs mean the same thing at every level:

- **Add**: pull from the parent level.
- **Remove**: send it back to the parent (out of a set, it stays in the Shortlist; out of the show, it stays in the library; only from the library is it a real delete, and that never shares a button with Remove).
- **Move**: sideways to a sibling (set to set, show to show).

**Select is a mode** (Yes, Dec 18): on the Work Bench, move between sets and pick songs from any of them, then decide what to do with them. Test case: turn 2 long sets into 3 shorter ones with the same songs (more than one target, not just "move to one set").

## The data layer (already one structure)

- A show is one list of rows `{Set, Pos, Entry ID}`. **Set 0 is the Shortlist** (shown text only; data and code say "staging"); Set 1, 2… are the sets.
- **One mutator:** `editIndex(id, fn, msg)` (428) copies the rows, runs `fn`, saves, redraws and offers Undo.
- **Primitives** (446–480): `toStaging` (add to Shortlist if absent), `unplace` (clear the song from other sets, keep it in the Shortlist), `intoSet` (into a set, filling empty slots first, no duplicates), `dropFromShow` (out of the Shortlist, its set slots left empty), `place` (1096: into a given slot; a swapped-out song stays in the Shortlist).
- **Invariants:** a placed song is always also in the Shortlist; a song is in at most one set per show; no duplicates in a list.
- **Copy rules differ by level:** library → anything is a copy (the library never loses a song); Shortlist → set leaves it in the Shortlist; set → set moves it; set → Shortlist empties the slot.

## The doorways (what did what)

### Selection states: 3 states, 5 action bars

| State | Where | Selects | Bar offers |
|---|---|---|---|
| `SEL` | Song List (623) | library songs; ticks survive filter and sort; All = every match | Stage in…, Copy (clipboard) |
| `SSEL`, box `"stage"` | Work Bench, Shortlist ⋯ → Select songs | Shortlist songs, **one box only** | All, Place in…, Out of show, Done |
| `SSEL`, box `"set:n"` | a set's ⋯ → Select slots | slots in **one set only** | All, Move to…, To Shortlist, Remove slots, Out of show, Done |
| `SSEL`, box `"sets"` | Sets ⋯ → Select sets | whole sets | All, Move up, Move down, Delete sets, Done |
| `HSEL` | home (898) | shows | Delete |

`paintSel` (905) paints the four Work Bench bars inside the selecting box; `paintHomeSel` (898) paints home's.

### Pickers (tick songs from a list, then Save): 6 entries

| Function | Entry | Does |
|---|---|---|
| `addToStaging` (1172) | Shortlist ⋯ → Add or remove songs… | search the library, ticked = in the Shortlist; Save applies the difference (+n, −n), checks `okToRemove` |
| `setPicker` (1131) | set ⋯ → Add or remove songs… | pick from the Shortlist or the library into a set, **live budget countdown**, new ticks fill empty slots in tick order, extras tagged "Over" |
| `pickFor` (1081) | an empty slot's menu | one song for one slot, **ranked by fit** to the slot's tempo / key targets, then `place` |
| `stageIn` (654) | Song List selection → Stage in… | choose a show (or ＋ New show); adds to its Shortlist, skips songs already there |
| `newShow(keys)` (547) | Stage in… → ＋ New show | a new show from a template, with these songs in its Shortlist |
| `copyStaging` (1195) | Shortlist ⋯ → Copy from a show… | choose another show; every song it holds (Shortlist and placed) joins this Shortlist |

### Destination choosers: 3 dialogs

`stageIn` (choose a show), `moveDlg` (952: choose a set; "Move to…" and "Place in…"; songs go in tick order, empty slots filled first), `copyStaging` (choose a *source* show, the reverse direction).

### One song at a time

- **Drag** (`drop`, 1302): any row to any list in the show. From the Shortlist the song stays there; from a set it moves; onto the Shortlist it leaves the set (an empty slot is removed instead).
- **Swipe left** (`rowAction`, 1258): Shortlist → out of show; set song → back to Shortlist; empty slot → removed.
- **Row ⋯** (`slotMenu`, 1046): pick for this slot, targets, open song.

## What's limited today

1. Selection is boxed to one list: songs from Set 1 and Set 2 can't be ticked together.
2. Nothing moves or adds songs between shows except copying a whole Shortlist.
3. Batch actions are behind each box's ⋯ → Select, so they're hard to find.

## The shape this points to (design, not decided in detail)

1. **One select engine** with a profile per level (songs, slots, sets, shows). Selection is a mode that spans the Work Bench's lists.
2. **One "Where to?" chooser**: the tree itself (Shows › Shortlist / Set n), showing only legal targets. Replaces the three destination dialogs. Must allow more than one target (the 2-into-3 case).
3. **One picker**: the ⌕ search module in multi-select mode, returning song IDs. Replaces the six pick dialogs. The set's live budget and the fit ranking become options of the set profile.
4. **Drag stays** as the one-song shortcut for Move and Remove.

**Kept separate on purpose:** slots and their targets (set profile only); Copy to clipboard (an export, not a list edit); library delete (never beside Remove); the per-level copy rules above (carried by each profile, notion 58).

This replaces step 4 (the ⌕ popup) and gives the codebase trim its spine: most of the 6 pickers and 5 bars come out once the shared pieces work, each removal its own commit (notions 46, 53).

# Testable notions: music search build

Moved from the claude.ai project (`claude/03-testable-notions.md`) to the repo on Dec 16, 2026, so debriefs can append and edit by line without reading the whole file. **This is the working copy; append-only.** Notions 1–32 were synced from https://claude.ai/artifact/GyMtLhKomWVmoFLkx9nLAE on Dec 11; each session's debrief adds its candidates here (1–101 as of Dec 17).

Each notion was earned on a single project, so each is a **candidate**. Promote one to a hard rule in the Design doctrine only once it holds up on a second project.

Each notion lists what it claims, where it came from, how to test it next time, and what counts as a pass.

## Process notions

### 1. Open with a story
- **Notion:** A short story of use ("I type this, it finds that, then I do this next"), plus hard rules and what done looks like, prevents most detours.
- **Came from:** The real goal (find a half-remembered song, then its writer, then what else they wrote) surfaced mid-morning. Most of the earlier work on ranking performers was dropped.
- **Test:** Open the next project with the story, the rules and what done looks like, before any exploring.
- **Pass if:** No major line of work gets abandoned because the goal turned out to be different.

### 2. State hard rules before proposals
- **Notion:** Rules that live only in your head get discovered by being broken.
- **Came from:** The one-source-of-truth rule only came out after a Wikidata list was pitched. ListenBrainz was then removed.
- **Test:** List hard rules in the first message.
- **Pass if:** No proposal is rejected for breaking a rule that wasn't stated.

### 3. Predict before building
- **Notion:** If the outcome can be predicted, predict it instead of building it.
- **Came from:** The typo slider was built, tested at every level, and dropped. Low was already the setting, and MusicBrainz caps typos at 2.
- **Test:** Before each build, Claude states whether it expects the change to matter, and why.
- **Pass if:** Nothing gets built and then dropped for a reason that was known beforehand.
- **Dec 12:** pass (type detection predicted to fail, dropped unbuilt).
- **Dec 13:** pass (batch drag predicted to misfire on a phone and the gesture settings screen predicted to be premature; both deferred unbuilt).

### 4. Check proposals against the doctrine
- **Notion:** The doctrine should filter ideas before they're suggested, not after.
- **Came from:** Status labels at intake were proposed, breaking "grab first, judge later."
- **Test:** Claude checks each proposal against the Design doctrine before raising it.
- **Pass if:** You never have to cite the doctrine to reject an idea.

### 5. Measure before guessing
- **Notion:** One measurement beats hours of reasoning about speed.
- **Came from:** Asking for 25 songs instead of 100 turned out up to 9 times faster, after hours of guessing at fixes.
- **Test:** Before any speed fix, time what happens now.
- **Pass if:** The fix chosen is the one the measurement points to.
- **Dec 13:** pass (the `?trace` recorder settled "the gesture module fails on the phone" in one round: it was a stale copy of the page).
- **Dec 13, late:** pass (one `?trace` screenshot turned "swipes feel finicky" into two named failures, and the fixes followed them; became notion 50).

### 6. Test it yourself, early
- **Notion:** Ten real tries by you beat fifty by Claude.
- **Came from:** Nearly all the evidence came from Claude's runs on a shared server, which hammered MusicBrainz and likely skewed the numbers.
- **Test:** Run 10 real cases yourself after the first build.
- **Pass if:** Your results change or confirm at least one decision.
- **Dec 12:** partly open. Yes's first look at the set builder turned up a real confusion (notion 41); the filter and album navigation are still untried on the phone.
- **Dec 13:** pass. Two screenshots from Yes's phone found bugs that every browser test missed (buttons under Chrome's bottom toolbar, the keyboard covering the slot menu). Became notion 44.
- **Dec 13, late:** pass (Yes's trace drove the swipe fixes; his phone test confirmed the set builder changes; his screenshot corrected the Jon Batiste diagnosis).
- **Dec 14:** pass (the phone found the ✓ flicker, the stuck floating copy, and the show page's misplaced Select and duplicate buttons; no browser test had).
- **Dec 14, late:** pass (the phone found the drag regression from the stuck-copy fix; no test could).
- **Dec 14, evening:** pass (Yes confirmed `lab/layout.html` on his phone before the port).
- **Dec 14, night:** pass (every mockup round was Yes on his phone; his screenshot also showed a stale copy).

### 7. Name the mode
- **Notion:** Theory sessions and build sessions should be separate, and each starts by naming its mode.
- **Came from:** Theory (ETL, RAG, CORS, indexing) slid into building without a decision. Build mode was only called at 11:30.
- **Test:** State explore or build at the start of every session.
- **Pass if:** Every switch between modes is a deliberate decision.

### 8. Test the instinct before arguing it
- **Notion:** When an instinct and Claude disagree, the smallest real test settles it faster than debate.
- **Came from:** Work as the anchor. Claude doubted performers could be ranked from MusicBrainz alone; one test put Respect first for Aretha.
- **Test:** On disagreement, run the smallest test against real data before arguing further.
- **Pass if:** It's settled by evidence within one exchange.
- **Dec 13:** pass ("the set builder points at the whole database" settled by reading the sheet's row count).

## Design notions

### 9. One door to each outside source
- **Notion:** Every outside service goes through a single gatekeeper that handles caching, pacing, retries and stats.
- **Came from:** The MusicBrainz gateway. The storage plan for the master list follows the same idea.
- **Test:** Next project with an outside source or storage, route everything through one module.
- **Pass if:** Swapping the source or storage method touches only that module.

### 10. Local first, network second
- **Notion:** Keep what you're sent and do the thinking on your own machine. Speed comes from not asking.
- **Came from:** The pool ranks on every keystroke, so suggestions appear before the network answers.
- **Test:** Check whether the next tool can answer repeat questions with no network at all.
- **Pass if:** Repeat actions are instant and still work offline.

### 11. Guess with words, commit with an ID
- **Notion:** Fuzzy matching belongs before the choice and exact keys after it. The handoff between them is a tiny contract.
- **Came from:** The handoff of type, ID and name, which made the explorer, trail and Back button simple.
- **Test:** In the next design, mark where guessing ends and the key takes over.
- **Pass if:** Nothing after that point depends on typed text.

### 12. Ask cheap before expensive
- **Notion:** Strict before fuzzy, a count before a list, a small page before a big one.
- **Came from:** Strict query first, typo pass second; work counts before lists; 25 results before 100.
- **Test:** For each slow step, ask what cheaper question could come first.
- **Pass if:** The expensive call happens only when the cheap one falls short.

### 13. Drop work nobody wants
- **Notion:** When the user moves on, cancel the old work instead of finishing it.
- **Came from:** Out-of-date searches are dropped from the queue before they use a request.
- **Test:** Look for any queue or long-running task in the next tool.
- **Pass if:** Nothing finishes for a request the user has abandoned.
- **Dec 14:** applied (settle-then-send: a keep and its undo within the window cancel out and nothing is sent).

### 14. Build in a way to see what's happening
- **Notion:** A small stats view turns a vague complaint into a diagnosis.
- **Came from:** The stats panel turned "it's slow" into "MusicBrainz is refusing about half the requests."
- **Test:** Give the next tool a minimal view of what it's doing and how long each step takes.
- **Pass if:** The first time something feels wrong, the view explains it.
- **Dec 13:** pass (same recorder: a raw view of what Chrome sends, built in when the problem appeared).
- **Dec 13, late:** pass again (the same recorder explained the finicky swipes).

## Notions from the second half (Dec 10, evening)

Added after the build moved to a hosted app, a Google Sheet and a song list stored on the phone. Notions that repeated 1, 2, 5 and 11 were left out.

### 15. Riskiest piece first, then the smallest working path
- **Notion:** Prove the part most likely to fail before building on it, then get one thin path working end to end.
- **Came from:** The sheet connection was tested with one song before Keep was built, and the phone was tested with the full song list before the app was rewired.
- **Test:** At the start of each build, name the riskiest piece and test it alone.
- **Pass if:** Nothing gets built on a piece that later turns out not to work.

### 16. Test the way it's really used
- **Notion:** Stand-ins hide bugs. Each release needs one test through the real path: real service, real device, real download.
- **Came from:** The forgotten sheet address and the renamed index (1).html both passed Claude's tests and reached the user.
- **Test:** Before each release, run one test on the real service and real device.
- **Pass if:** No bug reaches the user that a real-path test would have caught.
- **Dec 12:** partly open. The sheet script is confirmed deployed (its tabs exist in the real sheet); the Dec 12 app releases were tested only in a browser with stand-ins.
- **Dec 13:** pass, same evidence as 6: the real phone caught what stand-ins couldn't.
- **Dec 14:** open for Song finder (no test has seen a real artist or album card with today's keep changes; the real song list didn't load in the test browser). Pass for the set builder (the phone found the stuck copy).

### 17. Ask what could go wrong before building
- **Notion:** A deliberate critique of a plan finds flaws that building would only reveal later.
- **Came from:** Asking for a critique of the band-songs plan exposed the top-8 gap: covers of famous songs would mostly be missing.
- **Test:** Before each build, ask for the failure modes and fixes.
- **Pass if:** At least one real flaw is found before code, not after.
- **Dec 12:** pass (filter ambiguity and the album-data limit found before code).
- **Dec 13:** pass (the pool rule's storage, batch drag and the settings screen were challenged before code; each changed the plan).
- **Dec 13, evening:** fail once (a duplicate fill-from-staging list built after noticing the overlap; discarded uncommitted). Became notion 49.
- **Dec 13, late:** pass (the fill-from-staging merge would have dropped the flow-target sort; the budget line was argued into slots plus time; a second data source was argued down to "same row, extra link").
- **Dec 14:** pass (engine copies argued down to profiles; Keep all on a 3,000-song list given a count and a question; recovering the lost harness argued down to keeping the method).

### 18. One source of truth isn't one live server
- **Notion:** Copy what rarely changes from the source; ask live for the rest. The rule is about where facts come from, not where they're stored.
- **Came from:** MusicBrainz refused most phone requests, so its song list moved onto the phone, still MusicBrainz data only.
- **Test:** When a source is slow or unreliable, check what changes rarely enough to copy.
- **Pass if:** Speed improves without adding a second source of facts.

### 19. New parts fail soft
- **Notion:** An added piece should leave the app working as before if it's missing or broken.
- **Came from:** Without the artist details file, the app behaves exactly as it did before artist search.
- **Test:** For each new piece, try the app with it removed.
- **Pass if:** Nothing that worked before stops working.

### 20. Estimates are guesses: say so, and correct them out loud
- **Notion:** Sizes, speeds and effort are hypotheses until measured.
- **Came from:** "Nearly free" composer search wasn't, and a 1–2 MB artist file came out at 5.7 MB.
- **Test:** Label each estimate as a guess, and report the real figure next to it.
- **Pass if:** No decision rests on an estimate that was never checked.

### 21. Show uncertainty; don't hide it
- **Notion:** Messy data is better labelled than filtered.
- **Came from:** June's version silently dropped songs without an ISWC. The new version shows "likely duplicate" and "years not listed" instead.
- **Test:** Where the data is incomplete, look for a label instead of a filter.
- **Pass if:** Nothing disappears without the user knowing why.
- **Dec 13, late:** applied in a plan (songs kept from album tracks with no song record get a label instead of being refused).

### 22. Park ideas with a trigger
- **Notion:** A parked idea needs the condition that brings it back, not just a note.
- **Came from:** Smart lookup, the shareable setlist and own-songs-versus-covers were each parked until a named condition is met.
- **Test:** Give each parked idea a "revisit when".
- **Pass if:** Parked ideas come back at the right moment, not by accident.
- **Dec 12:** applied; every sidepath in the debrief has a trigger.
- **Dec 13, late:** pass (the in-app confirm's trigger came up and was weighed at the right moment; kept parked on purpose).

### 23. Count the handling cost
- **Notion:** Every upload, rename or reconnect is friction, and friction causes errors.
- **Came from:** Two evening problems were handling: a file renamed by the Downloads folder, and a sheet address entered again on every reload.
- **Test:** Count the manual steps per release.
- **Pass if:** The count goes down over time, starting with giving Claude write access to the GitHub project.

## Notions from the second build (Dec 11)

Storage and structure lessons from the rebuild system, albums, saved artists and Wikipedia paragraphs. Notions 31 and 32 come from Yes's own look back at the end of the build.

### 24. One authority per kind of data
- **Notion:** Each kind of data has exactly one authority. Everything else is a cache of it.
- **Came from:** Three layers settled out: MusicBrainz IDs for identity, MusicBrainz data for facts, the sheet for Yes's own choices. Devices rebuild their view from the sheet each time the app opens.
- **Test:** For each new kind of data, name its authority before deciding where it's stored.
- **Pass if:** No two places can disagree about the same fact without one of them being plainly a cache.

### 25. How fast data changes decides where it lives
- **Notion:** Big and slow-changing data gets copied close; long-tail data is fetched and cached; data you author lives in the shared record.
- **Came from:** 412,928 songs copied to the phone monthly, albums and Wikipedia fetched live and cached, kept songs and saved artists in the sheet.
- **Test:** For each kind of data, note its size, how often it changes and who writes it, before picking a store.
- **Pass if:** No data sits somewhere chosen only for convenience.

### 26. Never reuse a name for different content
- **Notion:** Anything that can change gets a version, and old versions stay until nothing points at them.
- **Came from:** A forced rebuild republished different data under the same date, overwrote the files phones depended on, and broke band details. Revision numbers (2026-12-10.02) fixed it.
- **Test:** For every published file, ask what happens to readers of the old one when it changes.
- **Pass if:** No reader is ever handed new content under an old name.

### 27. Positions save space; IDs carry meaning
- **Notion:** A reference by position is only valid inside its version. Anything that crosses versions or devices uses a stable ID.
- **Came from:** The phone's list refers to artists by position (compact), while Keep and Saved use MusicBrainz IDs, so they survive rebuilds.
- **Test:** Mark every reference in a design as positional or stable, and check that no positional one leaves its version.
- **Pass if:** A rebuild never changes what a saved reference points to.

### 28. Store the index, fetch the content
- **Notion:** Keep the "which" in your record, not a copy of the "what".
- **Came from:** Saved artists store name, type and ID in the sheet; the card's details come from MusicBrainz, cached. Copying cards into the sheet was rejected as a second, staling copy of the facts.
- **Test:** Before storing a copy of outside data, ask whether an ID and a cache would do.
- **Pass if:** The shared record holds no facts that can go stale.

### 29. Every link type needs a story of use
- **Notion:** Tying anything to anything produces mush. A kind of link earns its place only when a concrete story needs it.
- **Came from:** Every good decision traced to a story (find a half-remembered song, then its writer). Every detour came from reasoning without one.
- **Test:** For each new kind of link between things, write the one-line story that uses it.
- **Pass if:** No link type exists that no story uses.

### 30. Measure a fix against what it breaks
- **Notion:** A fix is judged by what it breaks as well as what it repairs.
- **Came from:** A guard against misdated releases "fixed" 63,000 songs, mostly by throwing out real originals (As Time Goes By by Rudy Vallée). Sampling the changes exposed it, and plain "earliest known recording" stayed.
- **Test:** Before accepting a data fix, sample what it changed, not just the cases it was meant for.
- **Pass if:** No fix ships whose side effects were never looked at.

### 31. Cheap failures are specifications
- **Notion:** Often what you want only becomes clear when something fails. Make failures cheap and early, then read them as requirements.
- **Came from:** The overwrite incident defined versioning; the mis-tap concern defined the 3-visit rule; the slow first searches defined local-first.
- **Test:** Get a thin version in front of real use quickly, and write down what each failure taught.
- **Pass if:** Each significant failure turns into a stated rule or requirement.
- **Dec 14:** pass (the ✓ flicker became settle-then-send and notion 62; the misplaced Select became notion 59 and the box module).

### 32. Name the space before reasoning in it
- **Notion:** It's easy to think you're working in one kind of space when it's really another. Name the structure first: list, tree, graph, timeline, namespace.
- **Came from:** "Same date, same data" was treated as safe until rebuilds proved the file names were a namespace with collisions. Version strings had to be zero-padded so ".10" still sorts after ".9". A song's history looked like a timeline but had misdated points.
- **Test:** At the start of a design, say what kind of structure each piece of data really is, and what that structure's known traps are.
- **Pass if:** No bug comes from treating data as a different kind of structure than it is.
- **Dec 14:** applied (the show page named as a tree of layers: show → sets → slots, plus staging; each level selects its own children).

## Notions from the filter and navigation session (Dec 12)

From the session that consolidated the two Dec 12 chats, then built album navigation, the filter module and the app switcher. Full context in sessions/2026-12-12-debrief.md.

### 33. One thread per codebase
- **Notion:** Two chats changing the same code drift apart; one thread plus a written state is cheaper than any merge.
- **Came from:** Two chats changed the sheet script at once and the copies had to be merged by hand.
- **Test:** Before a second chat touches the same repo, close the first or hand it a written state.
- **Pass if:** No merge of parallel edits is needed.
- **Dec 13, late:** pass (confirmed only chat at the brief; no merge needed).

### 34. Start from what's proven; customize on top (don't rebuild the wheel)
- **Notion:** Most problems, in interaction, code structure and data, are already solved somewhere. Start from the proven version and spend invention only where it adds something of your own. Customizing and sideways thinking are welcome, but on top of a proven base, as a deliberate choice with a stated reason, not as the default.
- **Came from:** Dec 12: conditional formatting → Excel's Advanced Filter → iTunes smart playlists settled the filter design in three exchanges. Widened Dec 13 at Yes's request ("it's good to reuse what is already proven at times"), after the same move worked four more times in one session: grouping (Excel's "sort by, then by", the music app's group-by-artist), dragging and swiping (the gestures every phone app uses), the "Done · Undo" bar (mail apps), and tap-outside / Back to close dialogs. Became a ground rule for gestures (00-start-here).
- **Test:** For each new interaction, module or data pattern, name the existing tool or convention that already solved it, then list only the deliberate departures from it, each with its reason.
- **Pass if:** Designs converge in a few exchanges, users never have to learn a gesture or layout that a familiar app does differently without a reason, and every departure from the convention is written down.
- **Dec 13:** pass (four designs settled by naming the precedent; the one deliberate departure, holding back swipe right, was stated with its reason).
- **Dec 13, late:** pass (Gmail's undo bar; Android's ItemTouchHelper for slop and flick speed; photo pickers' "n of N" for the budget line; MusicBrainz's own recording-before-work model and Picard/beets for keeping tracks by recording; forScore/OnSong page-turner pedals for a footswitch. One departure stated: shows with songs placed ask before a swipe delete).
- **Dec 14:** pass, with a gap that became notion 57 (Twitter's counter, Gmail's undo send and in-email swipe, iOS Files' Select, Material cards, Spotify's "in library" check, Gestalt proximity; but profiles were only recognised once Yes named them, because the precedent search had stayed at the behaviour level).
- **Dec 14, late:** pass (Keep, the iOS home screen, Trello, Gridstack, widgets, bottom sheets settled cards on a table; macOS spring-loaded folders considered and rejected with a reason).
- **Dec 14, evening:** pass (CSS Grid spans, Gridstack rejected with a reason; bottom sheets for Staging on a phone; Google Slides' Import slides for importing sets; number vs title for set names).
- **Dec 14, night:** pass (Google Maps sheets, Samsung pop-up windows, Trello / Jira boards, Excel sheet tabs, iOS ⓘ, Photoshop workspaces, Android home-screen edit mode).

### 35. Restate the request in its exact reading
- **Notion:** Natural-language logic is ambiguous; write it back with brackets before building.
- **Came from:** "Jagger or Richards not kept or on Some Girls" had three valid readings.
- **Test:** For any boolean or multi-condition request, write the bracketed reading back first.
- **Pass if:** Nothing gets built on the wrong reading.
- **Dec 13:** pass (each request written back before building: slot count, two-way staging, the pool rule, Group by option 1).
- **Dec 13, late:** pass (fill order (a) vs (b) and slots vs slots plus time settled by the restatement before code).
- **Dec 14:** pass (countdown sign, settle window and the layered reading of Select settled before code).

### 36. Declare what you could infer
- **Notion:** Guessed metadata drifts as data changes and silently breaks whatever depends on it. Declare it instead.
- **Came from:** Auto-detecting column types was dropped before code: a column's guessed type flips, and saved filters stop matching. (Kin to 26 and 27.)
- **Test:** When tempted to infer a schema, ask what breaks when the guess changes.
- **Pass if:** No saved artifact depends on a guess.

### 37. "Reusable" names its second user
- **Notion:** Calling something reusable is a claim; test it against a named second consumer.
- **Came from:** The filter was called reusable, but only its logic was; the rule-builder screen lived in one page, which surfaced when the set builder asked for it.
- **Test:** When calling something reusable, name the second consumer and what it would need.
- **Pass if:** Reuse costs only what was predicted.
- **Dec 13:** pass for `Filter.mount` (the set builder used it at the predicted cost; Song finder's switch still to come). Applied before writing the gestures module: its second user is Song finder's lists.
- **Dec 13, late:** pass for `gestures.js` (its second list, the home list of shows, attached with a map and one action; the only module change it needed, no lift without a hold action, was small and general).
- **Dec 14:** applied (the box module's second family named before building: Song finder's foldable lists).

### 38. One thing can have several IDs
- **Notion:** "Missing" data is often the same entity under another identity. Check the source's own equivalence links first.
- **Came from:** Elvis Costello's songs looked missing: 57 are credited to his legal name, Declan Patrick MacManus, a separate artist linked by "is person".
- **Test:** Before calling data missing, check aliases, legal names and merges in the source.
- **Pass if:** No "missing data" report turns out to be an identity split.
- **Dec 13, late:** open (Jon Batiste's thin card is mostly the 3-recording cutoff and unlinked tracks; a "Jonathan Batiste" split wasn't ruled out, and a grep of the artists file didn't find him at all, still unexplained).

### 39. Mock up the screen before building it
- **Notion:** A mockup round is the cheapest place to change a design's structure.
- **Came from:** Two rounds on the filter mockup changed three decisions (group style, dropdowns, text toggle) at no code cost.
- **Test:** Give any new screen a mockup round first.
- **Pass if:** The built screen needs no structural change after the user first sees it.
- **Dec 14:** queued (the box module's show page gets a mockup round first).
- **Dec 14, late:** pass (one mockup round, then `box.js` and the port; the built page needed no structural change: "everything works". Two more rounds for cards on a table before any layout code; Yes's regrouping came from the mockup).
- **Dec 14, evening:** pass (cards on a table built to the mockup; the fixes after were visual, not structural).
- **Dec 14, night:** pass at full strength (six mockup rounds, no app code; the mockup carried real song drags so it could be judged by feel; became 71).

### 40. UI state belongs to the history entry
- **Notion:** What Back restores is part of every screen's design.
- **Came from:** Back collapsed the Albums list and reset the scroll; the fix was to store open lists and scroll position with each history entry.
- **Test:** For each screen, ask what Back should restore.
- **Pass if:** Back never resets something the user set.
- **Dec 13:** applied (Back closes an open dialog and stays on the page).

### 41. Every view says which data it shows
- **Notion:** When two views look alike, the user can't tell which dataset they're in unless the screen says so.
- **Came from:** Two look-alike pages and a button called "Filter all songs" made the phone's 412,928-song list look like the master list. Reading the real sheet settled it in one step.
- **Test:** Every list's title or entry point names its source (master list, every song on the phone).
- **Pass if:** The user never mistakes one dataset for another.
- **Dec 13:** applied (counts read "n of N songs in your master list").

## Notions from the set builder fixes (Dec 13)

From a morning of fixes from Yes's notes: filter and sort, slots, drag and swipe, the pool rule, Undo, dialogs on a real phone. Full context in sessions/2026-12-13-debrief.md.

### 42. Undo is what makes bold interactions safe
- **Notion:** Fast, direct actions (drag, swipe, batch moves, remove-everywhere) are only acceptable when each can be undone. Undo beats "are you sure?".
- **Came from:** Every Dec 13 change to a show goes through one function that snapshots the show first, so one Undo pill covers drag, swipe, ticks, moves and removals.
- **Test:** Any action that changes or removes more than one thing gets Undo in the same commit.
- **Pass if:** No destructive action ships without Undo, and no confirmation prompt is added where Undo would do.
- **Dec 13, late:** pass (deleting shows restores whole shows; the budget line warns instead of blocking; confirms kept only for shows with songs placed and for batch deletes, as agreed).
- **Dec 14:** pass in a new form (Song finder's settle window is an undo before sending: Cancel or a second tap within ~2 s sends nothing; a question only above 100 songs).

### 43. Find the rule underneath a run of requests
- **Notion:** Several requests about the same data usually imply one invariant. State it first; the features then follow from it.
- **Came from:** Requests about adding and removing in sets and staging, warnings and batches collapsed into one rule: staging is the show's pool, a set picks from it. Most of the behaviour fell out of that rule.
- **Test:** When two or more requests touch the same data, write the invariant they imply before building any of them.
- **Pass if:** The features are built as consequences of a stated rule, not one at a time.
- **Dec 14:** pass (Select placement, duplicate buttons, collapsing and remembered state collapsed into notion 59 and one box module).

### 44. The phone's own chrome is part of the screen
- **Notion:** Browser toolbars, the on-screen keyboard, the Back gesture and the long-press menu all change the layout. A design isn't checked until it's checked against them.
- **Came from:** Browser tests passed, but Yes's phone showed buttons hidden under Chrome's bottom toolbar and the keyboard covering the slot menu.
- **Test:** Every new dialog or fixed element is checked with a short viewport, a simulated keyboard (half the height) and Back.
- **Pass if:** No layout bug of this kind reaches the phone.
- **Dec 13, late:** applied (the set tick list checked on a 560 px tall screen, Save visible). Also: Chrome's own scroll claiming a sideways touch is this kind of chrome too (the swipe fix).

### 45. Tests aim at stable handles, not wording
- **Notion:** A test that finds a button by its label breaks when the label improves.
- **Came from:** Renaming "Add songs" to "Add or remove" and replacing "Close" with × broke four test scripts.
- **Test:** Tests find elements by data attributes or aria-labels.
- **Pass if:** A wording change never breaks a test.
- **Dec 13, late:** fail (the new tests still find buttons by text: "Add or remove", "Fill from staging", "Select"). Open.
- **Dec 14:** improving, still open (the rebuilt gesture tests use `data-*` selectors; some still find buttons by text: "Add or remove", "Select", "Keep all").
- **Dec 14, late:** still open (box tests use `data-box`, `data-setbox`, aria-labels; menu items and bar buttons are still found by text).
- **Dec 14, evening:** still open (same; menu items found by text).

### 46. Build alongside, switch over, then remove
- **Notion:** (Yes's separation discipline.) A new module is written standalone, the app is ported to it and tested, and only then is the old inline code deleted, each step its own commit. Tangled code is where unforeseen consequences come from.
- **Came from:** Yes, Dec 13, planning the gestures module. Same shape as the filter: logic shared first, then the screen (`Filter.mount`), with Song finder switching last.
- **Test:** The gestures module.
- **Pass if:** At every commit the app works, and the final removal changes no behaviour.
- **Dec 13:** pass so far (the flag made the switch-back at 14:19 one line; step 3, removing the old code, still to come).
- **Dec 14:** pass (profiles: added alongside, pages ported, old form removed, tests green at each step; Keep all / Remove all the same way before Select was deleted).
- **Dec 14, late:** pass (`box.js` standalone with its own test page, then the show page in steps A–C, then per-box Select replacing the show-wide one).
- **Dec 14, evening:** pass (`layout.js` and the tile and sheet profiles standalone with test pages; the port in steps A–D; the old set-header code removed last).
- **Dec 15:** pass (box.js column, gestures.js options and layout.js split standalone with test pages, then the show page behind `?wt`; removal of the old layout is step 5).

### 47. Every step has a known way back
- **Notion:** One commit per change, a rollback table in the debrief, and no app change that silently needs a matching data change.
- **Came from:** Ten commits on Dec 13, each revertable alone; none touched the sheet script or the sheet's structure. Yes: "go ahead with all pushes as long as we can roll back".
- **Test:** Each debrief lists the known-good commit before and after the session.
- **Pass if:** Any rollback is one revert and touches nothing else.
- **Dec 13:** pass (used for the gestures switch-back and the discarded duplicate list).
- **Dec 13, late:** pass (eight commits, `65d4cd3` → `7eccd95`, none touching the sheet).
- **Dec 14:** pass (twelve commits, `7eccd95` → `05b04ad`, none touching the sheet).
- **Dec 14, late:** pass (twelve commits, `05b04ad` → `85153e0`, none touching the sheet).
- **Dec 14, evening:** pass (nineteen commits, `85153e0` → `48b31bb`, none touching the sheet). See 66: a restore must be scoped to its change.

### 48. Type data at the door
- **Notion:** Values read from a sheet are text until something says otherwise. Convert them once, where they're read, and test with data in the same shape the sheet sends.
- **Came from:** "Add a set" made "Set 21": the last set's number arrived as "2" and "2" + 1 = "21". The browser tests used numbers typed as numbers and never produced it. Kin to 36.
- **Test:** Convert each value to its type where it comes in from the sheet; load test data as text.
- **Pass if:** No bug comes from a number that was really text.
- **Dec 13, late:** applied in tests (the new harness seeds every value as text).
- **Dec 14:** applied (the rebuilt Python harness seeds as text too).
- **Dec 14, evening:** pass, again: the Sets group's ⚠ read set numbers as text from fresh sheet data; the test missed it until it ran before other steps rewrote the data as numbers.

### 49. Pushback is per request, not per session
- **Notion:** Every request, however small, gets the same steps before code: restate, name the precedent, push back or offer alternatives, get the decision. Long threads erode this, so a session restarts from the brief when it runs long.
- **Came from:** Dec 13 evening: as requests got smaller the pushback thinned, and a duplicate of an existing feature (a second tick list for filling a set) was built after the overlap had been noticed. Yes caught it and asked for a fresh session.
- **Test:** Each request in the next session gets the four steps; the session is restarted from the brief after roughly a day of work.
- **Pass if:** Nothing gets built that the pushback step would have stopped.
- **Dec 13, late:** pass (six requests, each with the four steps; one judgment call made without asking, keeping the browser's confirm box, was stated before building).
- **Dec 14:** pass (every request had the four steps; the session was ended for a fresh start before the box module).
- **Dec 14, late:** pass (swipe right, header gestures, cards on a table, pinch resize: each restated, given precedent and pushback, then decided by Yes).
- **Dec 14, evening:** pass (layout API, tile vs restyle, Yes's two staging options, search and repeats, set names, import sets).
- **Dec 14, night:** pass (free placement, tabs as columns and settings-to-setup each restated with precedent and costs; cheap mockup tweaks built straight away, and said so).

## Notions from the late session (Dec 13, late)

From the fresh session after the day thread: home list delete, swipe feel from a trace, fill from staging, the slot budget line, and the Jon Batiste data question. Full context in sessions/2026-12-13-late-debrief.md.

### 50. Reproduce the measured failure before fixing it
- **Notion:** A trace names the failure; a test that shows the same signature on the old code proves the fix aims at it.
- **Came from:** Yes's `?trace` screenshot showed `cancelable=false` from the second touch move (Chrome had taken the swipe for scrolling). The test harness reproduced exactly that on the old code and passed after the fix (`336cf83`). Kin to 5 and 30.
- **Test:** Every bug fix ships with a test that fails on the commit before it.
- **Pass if:** No fix is claimed without that test.
- **Dec 14:** pass (countdown, instant remove, stuck copy, settle-then-send: each test failed on the commit before).
- **Dec 14, late:** pass with a twist: the drag regression couldn't be reproduced headless, so the test checks the rule (a blocking listener on `document`), and that check fails on the commit before.
- **Dec 14, evening:** pass (the stale-copy bug reproduced with GitHub's real cache header before the fix; fails with either half of the fix alone).

### 51. Look at what the user saw before explaining it
- **Notion:** A report about a screen is explained from the screen first, then the data.
- **Came from:** "Jon Batiste shows only a few songs" was diagnosed from the data files ("he isn't in your phone's list, so the card is live MusicBrainz"). Yes's screenshot showed the card came from the phone's list and said so; the explanation had to be retracted.
- **Test:** For any "the app shows X" report, ask for the screenshot or reason from the screen's own labels before diagnosing.
- **Pass if:** No explanation is retracted after a screenshot arrives.
- **Dec 14:** pass (the stuck box diagnosed from "2 · Alison" sitting in row 1; the show page and Show details checked on screen before answering; the chat history checked before answering "album swipe doesn't work", which hadn't been built).
- **Dec 14, evening:** pass (six issues found from screenshots of each step: tile status wrapping, a wrapped name, the ⚠ undercount, the sheet over the status bar twice, the half sheet over the sets).
- **Dec 14, night:** pass (Yes's three screenshots read first: the sheet covering the sets, a stale mockup copy, the Stage screen as the cleanest look).

### 52. Before bending a rule, restate what it protects
- **Notion:** A rule that blocks a request often protects something narrower than its wording. State its purpose; the request may fit inside it, and if not, the rule gets reworded on purpose rather than broken.
- **Came from:** Yes wanted to keep songs MusicBrainz has no song record for, "breaching the one source rule". The rule protects identity, not what can be kept, and every album track already has a MusicBrainz recording ID. The fix is a reworded rule, not an exception.
- **Test:** When a rule blocks a request, write the rule's purpose in one line and check whether a narrower reading allows the request.
- **Pass if:** Rules change only by deliberate rewording, never by quiet exceptions.

### 53. When one path replaces another, list what the old one did
- **Notion:** Merging two ways of doing something is where working features quietly disappear.
- **Came from:** Routing Fill from staging through the set's tick list would have dropped the one-pick list's flow-target sort and time left. Listing them first carried both over (the time grew into the live budget line). The "never regress" ground rule, applied to merges.
- **Test:** Before merging two paths, write down every feature of the one going away.
- **Pass if:** No merge loses a working feature.
- **Dec 14:** pass (Select's features listed before Keep all / Remove all replaced it).
- **Dec 14, late:** pass (the show page's features listed before the box port; Select's actions carried into each box; one loss by design, stated).
- **Dec 14, evening:** pass (the show page's placement features listed before the layout port).
- **Dec 15:** pass (the show page's inventory, item by item, agreed before any worktable code; two deliberate drops stated: Select sets, Expand / Collapse all).

### 54. Touch tests aim where a finger can land
- **Notion:** A test touch that lands on a fixed bar instead of its target fails for the wrong reason, or passes for the wrong reason.
- **Came from:** The first run of the new harness failed even on known-good code: the target row sat under the fixed sync bar. Rows are now scrolled to the centre before touching. Kin to 44.
- **Test:** Touch helpers centre the target and check `elementFromPoint` lands inside it.
- **Pass if:** No test result comes from a covered target.
- **Dec 14:** applied (built into `harness.py`'s `center()`).

## Notion from the covers import (Dec 13, late)

### 55. Title matches need a second key
- **Notion:** Matching by title alone ties songs to the wrong record; a writer or performer match has to confirm it.
- **Came from:** Title-only matching tied "Friend" and "Loneliness" to Japanese songs, and "Pretty Woman" to Roy Orbison's song. Requiring a writer or performer match caught all three. Kin to 11 and 38.
- **Test:** Any bulk import matches on title plus one artist field, and lists what didn't pass.
- **Pass if:** No wrong song gets in without being named for review.

## Notions from the phone-testing session (Dec 14)

From a day driven by phone tests: the tick-list countdown, gesture profiles, the stuck floating copy, settle-then-send, Keep all, and the show page's layout. Full context in sessions/2026-12-14-debrief.md. The umbrella principle (families of things share one module, with a profile per family) is in 00's ground rules.

### 56. Explore, gather, construct
- **Notion:** Exploring wants low friction and fast navigation; constructing wants power, batches and undo; gathering sits on the edge between them and borrows construct's safety. Choose interactions by phase.
- **Came from:** Yes, testing Song finder's keep flow against the set builder's Select. Precedent: information foraging (Pirolli & Card), Lightroom's Library vs Develop, Ableton's Session vs Arrangement.
- **Test:** For each new interaction, name its phase first.
- **Pass if:** No interaction is copied from one phase into another without a stated reason.

### 57. Look for precedent at two levels
- **Notion:** Search for what the user sees and for how it's built. A behavioural precedent alone misses structural patterns.
- **Came from:** The gestures module had profiles half-built (a per-page map and a stored-override hook) but nobody named the pattern, because precedent was searched only at the behaviour level (Gmail's swipe feel), never at the structure level (editor keymap profiles).
- **Test:** Every precedent search names a behavioural precedent and a structural one.
- **Pass if:** No structural pattern gets reinvented that a known tool already has.
- **Dec 14, late:** pass (behaviour: Material cards, Notion toggles, Keep; structure: VS Code views and Figma layers for fold state, Gridstack for the layout engine).
- **Dec 14, evening:** pass (behaviour: bottom sheets, widgets; structure: CSS Grid spans, versioned asset addresses).
- **Dec 14, night:** pass (behaviour: boards, sheet tabs; structure: the board as a `layout.js` profile, saved layouts as `ENGINES.md`'s stored-overrides slot).

### 58. Mechanism vs policy: one engine, profiles on top
- **Notion:** An engine does the work; a profile says what the work means here. Families of similar things share one module, with a profile per family, so they behave the same everywhere. Add the profile layer at the second real variation; never copy the engine.
- **Came from:** Gestures (construct now, explore next); already true of `filter.js` (each page's field list) and the MusicBrainz gateway (timing); next the box module. Yes: "ensure consistency of behaviours within families of things".
- **Test:** When a second page needs an engine to behave differently, add a profile, not a fork.
- **Pass if:** Every fix to an engine lands once and reaches every page (first evidence: the stuck-copy fix, Dec 14).
- **Dec 14, late:** pass (header gestures reused `gestures.js` with one general option, `holdOn`, not a fork). Rule of three reached (gestures, boxes, next layout): write the shared shape down before `layout.js`.
- **Dec 14, evening:** pass (shape written down in `ENGINES.md` and 04; `box.js` grew tile and sheet profiles, `gestures.js` grew options, `layout.js` has stack / grid; no forks).

### 59. Controls live with what they affect
- **Notion:** A control's position says what it acts on (Gestalt proximity; Material Design cards). Actions on a whole piece go in that piece's ⋯; actions on its contents live inside it; status sits on its header line, short or symbolic, with details in the expanded view. Each level selects its own children. Each action has one home. Remembered view state comes with a reset (Expand all / Collapse all).
- **Came from:** The set builder's show-wide Select sat in a summary box beside a paragraph about song times; Copy and Delete appeared both in Show details and in the ⋯.
- **Test:** For every control, say what it acts on, and check it sits inside, or on the header of, that thing.
- **Pass if:** No control needs explaining by where it is, and no action appears twice.
- **Dec 14, late:** pass (Select in each box with its bar inside it; Copy / Delete only in the show's ⋯; status on header lines). Next: Select sets and Add a set move to the Sets group's ⋯.
- **Dec 14, evening:** pass (done: Add a set and Select sets in the Sets group's ⋯, the select bar inside the group).

### 60. A test counts once you've seen it fail on broken code
- **Notion:** Break the code on purpose before trusting a test. And a headless browser is not the phone.
- **Came from:** Removing `touch-action: pan-y` on purpose didn't fail the "browser never took it" check in headless Chrome, which doesn't claim sideways moves the way a phone does. The test now checks the computed `touch-action` too.
- **Test:** Each new test gets one deliberate break before it's relied on.
- **Pass if:** No test is relied on that has never failed.
- **Dec 14, late:** pass (five deliberate breaks, all caught). And the headless blind spot struck again: the drag regression passed every test, so the rule itself is checked through CDP.
- **Dec 14, evening:** pass, with a lesson: several breaks first went uncaught, each exposing a weak test (became 67).
- **Dec 14, night:** pass (every new mockup check broken first: staging drop, move-down, closed strips, sideways scroll, tab drops).
- **Dec 15:** pass with a repeat lesson (77): `sb_setnames.py` passed while the set box had lost its tile profile; every other new check was broken first.

### 61. Nothing important lives only in a chat's workspace
- **Notion:** A chat's workspace ends with the chat. Anything worth reusing is committed or written to the project before the session ends.
- **Came from:** The Dec 13 harness and seven tests vanished with that chat's workspace.
- **Test:** At each debrief, check the workspace for anything not yet in the repo or the project.
- **Pass if:** Nothing has to be rebuilt because a chat ended.
- **Dec 14, late:** pass (the screenshot helper `shot.py` and the session's test methods committed).
- **Dec 14, evening:** pass (all tests and methods committed; only scratch copies left in the workspace).
- **Dec 14, night:** pass (mockup, its test and the methods committed).

### 62. Show the change at once; send it once it settles; never repaint what the user is holding
- **Notion:** Optimistic changes need a settle window before sending, and background updates (syncs, reads) must never repaint something the user is in the middle of changing.
- **Came from:** Two phone bugs with one cause: ✓ / ＋ flickering back after a double tap (each tap sent alone, and a late sheet read repainted the newer state), and the floating copy stuck after a sync redrew the page mid-drag. Precedent: autosave, Gmail's undo send.
- **Test:** For every action that talks to the sheet, ask what happens if a sync lands mid-action, and if the user reverses it within a second.
- **Pass if:** No flicker, no stuck state, no needless send.

## Notions from the box module session (Dec 14, late)

From the drag regression, `box.js`, the show page's port to boxes, and two mockup rounds for cards on a table. Full context in sessions/2026-12-14-late-debrief.md.

### 63. When code moves, list what its old place did implicitly
- **Notion:** Where code lives can do work of its own. Moving a listener, a handler or a check can drop that work silently.
- **Came from:** `32cada0` moved the `touchmove` listener from `document` to the touched element to fix a stuck copy. Its old place on `document` had also been what made a phone's Chrome wait for the page before scrolling, so drag broke on the phone only. Kin to 53, at the level of where code lives.
- **Test:** Before moving a listener, handler or check, write down what its old location gave for free.
- **Pass if:** No regression comes from relocating code.
- **Dec 14, evening:** pass (the set header's jobs listed before the port; the removed comment's decision, no swipe on sets, moved with the code).

### 64. Layout follows the tree
- **Notion:** Siblings sit together; each level of the tree is a visual group; position means order within a group.
- **Came from:** Yes regrouped the show's cards: Show details and Staging are the top level, the sets a group of their own. That contained the gap problem and gave Select sets and Add a set their right home (the Sets group's ⋯). Kin to 32 and 59.
- **Test:** Before laying out a screen, draw its tree and make each level a group.
- **Pass if:** No card or control needs explaining by where it sits, and no reorder crosses a level by accident.
- **Dec 14, evening:** pass (built: Show details and Staging together, the Sets group of tiles).
- **Dec 14, night:** challenged on purpose by the Free mode; the Board and Tabs mockups follow it (sets are sibling columns).

### 65. Sizes snap; nothing scrolls inside a scroll on a phone
- **Notion:** Resizable regions offer a few snap sizes, not free stretching, and on a phone they grow the page instead of scrolling inside it.
- **Came from:** The pinch-to-resize idea for open cards: pinch is the browser's zoom, and a scroll area inside a scrolling page traps the finger and confuses edge-scroll during drags. Precedent: widgets (fixed sizes), bottom sheets (snap heights), Gridstack (snap rows).
- **Test:** For any resizable or scrolling region on a phone, check for snap sizes and no nested scroller.
- **Pass if:** No touch is ever ambiguous between two scrollers.
- **Dec 14, evening:** pass (Yes's fixed-window idea became a bottom sheet with three snap heights, outside the page's scroll).
- **Dec 14, night:** the Board and Tabs mockups satisfy it by construction (the page never scrolls; only columns do). Free broke it on purpose (windows scrolling inside), and the tinted headers only helped tell the layers apart.

## Notions from the layout session (Dec 14, evening)

From `ENGINES.md`, `layout.js`, the show page's port to a grid, the phone's Staging sheet and the cache fix. Full context in sessions/2026-12-14-eve-debrief.md.

### 66. A way back must be scoped to the change
- **Notion:** A restore puts back everything it covers, not just the part you meant.
- **Came from:** Restoring a deliberately broken, uncommitted file with `git checkout` also threw away the change it was protecting. Kin to 47.
- **Test:** Before any restore (checkout, revert, stash), say exactly what it will put back.
- **Pass if:** No restore removes more than the change it undoes.
- **Dec 14, night:** pass (every deliberate break made from a saved copy and restored with `cp`).

### 67. A test must build the situation its rule protects
- **Notion:** A check whose situation never arises passes on broken code.
- **Came from:** Four checks passed on broken code: "no dense packing" with no gap to fill, "a drop outside does nothing" with a drop that changed nothing anyway, an outside point that was off screen, and a text-number check on data already converted. Kin to 60.
- **Test:** For each check, write the situation the rule protects, confirm the test creates it, then break the code.
- **Pass if:** No check is found passing on broken code because its situation never arose.
- **Dec 14, night:** fail once, caught: "move down inside a set" dropped at the end of the list, where the insert clamps and hides the off-by-one; it now drops mid-list.

### 68. When things nest, re-check every operation that assumed a flat list
- **Notion:** Adding a level to a structure quietly breaks whatever walked it as one level.
- **Came from:** Expand all walked the boxes on the page in one pass, so sets inside a closed group were never reached; sticky headers needed an offset when nested; a scroll box inside a scrolling page traps the finger. Kin to 63 and 64.
- **Test:** When a structure gains a level, list the operations that walk it and test each with the nested case.
- **Pass if:** No bug comes from an operation that only reached the top level.

### 69. Caches come in layers: find each one between the server and the screen
- **Notion:** Fixing one cache layer can leave a page half old. Versioned addresses are the one fix every layer respects.
- **Came from:** "I don't see changes" was GitHub's 10-minute header, the offline cache using it, and Chrome reusing scripts from memory without asking the offline cache. Kin to 26.
- **Test:** For any cached app, list every layer and test with the production headers.
- **Pass if:** A push shows on the next open, and offline still works.

### 70. A test helper that refuses impossible user actions turns failures into findings
- **Notion:** Helpers that do what no finger could (drag off screen, through a fixed bar) hide design problems.
- **Came from:** The drag helper raised "both ends don't fit" instead of dragging off screen; that was the first sign that Staging above the sets made long drags, and it led to the bottom sheet. Kin to 54.
- **Test:** Touch helpers check that each gesture is one a finger could make on that screen.
- **Pass if:** No test passes by doing something a person couldn't.

## Notions from the arrange mockup (Dec 14, night)

From six rounds of a phone mockup (`lab/arrange.html`): Now, Smooth, Side, Free with saved layouts, Board, Tabs, with real song drags. It ended with a pause for a fresh look at the worktable. Full context in sessions/2026-12-14-night-debrief.md. Each is tagged with its doctrine link (Insights D1) or "new".

### 71. Decide interaction layouts by feel, in a mockup with real gestures and real content
- **Notion:** *(Confirms 39 and 6; new in that the mockup carries real behaviour, not just looks.)* A layout for hands is judged by using it; a static mockup can't tell you how a drag across it feels.
- **Came from:** Each of Yes's turns tonight (smooth, side, free, saved layouts, board, tabs) came from working in the previous round on his phone; "I need to know how it feels realistically to work in the space" made song drags part of the mockup.
- **Test:** Before choosing between layouts or gestures, mock each with the real gesture and real-looking data and use it on the phone.
- **Pass if:** No layout decision is made on paper alone.
- **Dec 15:** pass (two columns, close-by-header and names all came from Yes using `lab/worktable.html` on his phone).

### 72. When each answer adds a mode, stop and compare with the simplest screen that already works
- **Notion:** *(New; kin to Insights P2 and P3.)* Options pile up when a design keeps answering with "also". The simplest working screen in the app is the yardstick.
- **Came from:** Six modes in one evening; Yes called the pause and pointed at the Stage screen (plain set tabs, one list) as the cleanest look so far.
- **Test:** Count options added in a design session; at three added and none removed, hold a fresh-look review against the simplest existing screen.
- **Pass if:** A design session ends with fewer options than it started with, or names why not.
- **Dec 15:** pass (six modes → one layout, in three rounds).

### 73. A tool for arranging layouts is a sign the layout isn't found yet
- **Notion:** *(Confirms Insights P3 and hard rule 4's brake.)* When a design grows an editor for its own arrangement, it's searching for a fixed layout.
- **Came from:** Free grew into a locked, saved-layout editor (Edit, Save Mine 1 / 2, presets); the Board then made it look unnecessary.
- **Test:** When a mockup grows settings for its own arrangement, ask what fixed layout it's searching for and try that first.
- **Pass if:** No layout editor is built before a fixed layout has been tried and rejected.
- **Dec 15:** pass (Free / saved layouts stayed parked; a fixed two-column layout won).

### 74. Setup and construction are different phases: keep setup off the worktable
- **Notion:** *(Extends 56 with a third phase; meets 59.)* Set-once controls (a show's details, set lengths, copy, delete) belong in a setup screen; the worktable holds the materials, the work and short status. A per-thing setting keeps one home in setup, with a door from the thing (its ⋯).
- **Came from:** Yes: Show details is rarely touched once a show is set up (→ ⓘ, full screen), then "put settings all together in the details box". The tension with 59 is resolved by a sets table in setup reached from each set's ⋯. Not yet decided.
- **Test:** For each control on a work screen, ask whether it's set once or used while working; set-once controls move to setup.
- **Pass if:** The worktable holds only materials, work and status, and no setting has two homes.
- **Dec 15:** pass, decided and built (Setup, releases 24–25; doors from ⓘ, the status line and each set's ⋯; Fit stays on the worktable as a working action).

### 75. A test touch must see its target inside its own scroll box, not just on the screen
- **Notion:** *(Confirms 54 and 70.)* A row clipped by its scroll box still reports an on-screen bounding box; a touch "on" it lands on whatever is in front.
- **Came from:** Mockup drags in windowed layouts hit the wrong window until the helper centred both ends in their scroll box and checked visibility against it.
- **Test:** Touch helpers check visibility against the nearest scroll container, and reach hidden targets by a scripted edge-scroll.
- **Pass if:** No touch test lands on something in front of its target.

## Notions from the worktable session (Dec 15)

From the worktable mockup and the port's steps 1–3 (Setup, set names, the worktable behind `?wt`). Full context in sessions/2026-12-15-debrief.md.

### 76. Port in order of risk: set-once things, then data, then the layout behind a flag
- **Notion:** *(Extends 46.)* When a mockup wins, ship the steps that don't change the layout first, as ordinary releases; bring the layout in last, beside the old one.
- **Came from:** Setup (24–25) and set names (26–27) shipped live; the worktable came in behind `?wt` (28).
- **Test:** Order the next port so non-layout steps ship first.
- **Pass if:** Every step before the layout ships without a flag, and none needs a revert.

### 77. A new test that passes first time gets broken on purpose, and checks the thing's shape, not only its data
- **Notion:** *(Confirms 60 and 67.)* A test that reads only content can pass while the element has lost what kind of thing it is.
- **Came from:** `sb_setnames.py` passed while a stray `//` had stripped the set box of its tile profile; the older `sb_boxes.py` caught it.
- **Test:** Each new test has one check on the element's kind (profile, role) besides its content.
- **Pass if:** No regression in a thing's shape is caught only by an older test.

### 78. A scripted edit never adds a comment mid-line
- **Notion:** In one-line object literals, `// …` after code comments out the rest of the line.
- **Came from:** The set box's options lost to an inline comment (Dec 15).
- **Test:** Comments go on their own line in scripted edits.
- **Pass if:** No `//` is added after code on a line.

### 79. Room for buttons is margin, not padding
- **Notion:** Padding reserved for absolutely placed buttons puts a label's hit box under them.
- **Came from:** box.js closed tiles: a tap on the name's centre landed on ⚠ once the name grew a mark. Fixed in the engine.
- **Test:** A tap on the centre of any label lands on the label.
- **Pass if:** No hit box overlaps a sibling button.

### 80. Behind a flag, beside the old one
- **Notion:** *(Kin to 47.)* A new layout ships behind a URL flag so it's tried on real data with the old page as the way back; the switch-over is its own commit.
- **Came from:** `?wt` (Dec 15).
- **Test:** Any layout change ships behind a flag until Yes has tried it on the phone.
- **Pass if:** The default changes only in a separate commit after the phone check.

### 81. A checkpoint keeps restart points safe without stopping work
- **Notion:** A long thread's risk is restart points that exist only in the chat; a short update to 02 removes it.
- **Came from:** Nine hours in; Yes asked whether a debrief was needed with little done; a two-minute checkpoint instead.
- **Test:** Past about six hours or three releases in one thread, write the checkpoint.
- **Pass if:** No restart point exists only in a chat.

### 82. Mockup rounds converge when each round answers one question on the phone
- **Notion:** *(Confirms 71 and 72.)* Open-ended rounds add modes; rounds that answer what the user just felt converge.
- **Came from:** Dec 14 night: six modes; Dec 15: three rounds (tabs → two columns → names and close), one layout.
- **Test:** Each mockup round names the one question it answers.
- **Pass if:** The design ends with fewer options than it started with.

## Notions from the UI tweaks session (Dec 15, evening)

From Yes's tweaks to the worktable: Set Builder home, Song List, Work Bench, symbols, floating menus, Undo in Setup, Shortlist (releases 29–39). Full context in sessions/2026-12-15-eve-debrief.md. Tested: 49, 47, 69, 80, 51, 22, 77 pass; the phone check done for 29–33, not yet for 34–39.

### 83. Anything that floats belongs to the screen, not to the box it came from
- **Notion:** *(New; engine-level.)* Menus, pills and toasts placed inside a box or under a modal get clipped or covered.
- **Came from:** A Work Bench column clipped its ⋯ menu (box.js 31); a modal Setup covered the Undo pill (release 34).
- **Test:** Every floating element is placed on the body or on the open dialog.
- **Pass if:** No floating element is clipped or covered on any page.

### 84. Rename by the display layer
- **Notion:** *(New; kin to 80.)* A rename changes the words shown, not the data, sheet or code.
- **Came from:** Staging → Shortlist through `SLW()`, behind `?wt`.
- **Test:** A rename touches shown text only, behind the flag.
- **Pass if:** No sheet or data change for a rename; switching the flag off restores the old words.

### 85. A label says what it does, not where it goes
- **Notion:** *(New.)* The destination in a label is noise and costs width.
- **Came from:** "Length and slots… (Setup)" was the only menu item that wrapped.
- **Test:** Menu items name the action.
- **Pass if:** No menu item wraps on a phone.

### 86. Teach a symbol beside its word once, then use it alone
- **Notion:** *(New; extends 59.)* Symbols declutter only where they're common or were learned on a screen the user visits first.
- **Came from:** Chart / Lyrics icons labelled on song details, alone on Stage; Group stayed a word in the Sort menu (no common symbol).
- **Test:** Each symbol used alone appears with its word somewhere the user visits first.
- **Pass if:** Yes never asks what a symbol means.

### 87. A test that names the system's parts drifts; mirror the system's own list
- **Notion:** *(New; kin to 53.)* A fixed list in a test goes stale the day the system gains a part.
- **Came from:** `sw_fresh.py` copied five named scripts; `icons.js` broke the cache only in the test.
- **Test:** Tests read lists (scripts, files) from the code they check.
- **Pass if:** Adding a file never needs a test edit to stay honest.

## Notions from the pickers session (Dec 16)

From the column picker (roller.js as a wheel), pickers everywhere behind `?wt`, tap tempo, the Work Bench selection fix, the frozen Song List header, "n shows" on Song details and rename in place (releases 40–48). Full context in sessions/2026-12-16-debrief.md. Tested today: 49, 69, 80, 81, 58, 34 / 57, 22 pass; 51 pass twice, fail once (→ 89); 77 fail, caught by Yes (a class checked, not its look); 60 / 67 two catches (→ 89, 90); 54 / 75 and 78 one slip each, caught.

### 88. A control saves when it settles, not when the finger lifts
- **Notion:** *(New; engine-level; kin to 62.)* A page that redraws on save replaces an animating control and cuts its animation.
- **Came from:** Setup redrew on save and replaced a spinning wheel within 40 ms of a flick; Yes: "clunky, no smooth slowdown".
- **Test:** Any animated control commits at the end of its animation, never mid-gesture.
- **Pass if:** No page that redraws on save cuts an animation short.

### 89. Before calling something a bug, break it and see the symptom
- **Notion:** *(New; kin to 51 and 60.)* A bug read from code can be wrong; a reproduction settles it.
- **Came from:** "Tapping a caption presses the picker" was claimed from the markup; putting the labels back changed nothing (the roller acts on press).
- **Test:** A bug found by reading code is reproduced before it's reported or fixed.
- **Pass if:** No bug is reported, or fix shipped, that a reproduction would have disproved.

### 90. Test a guard where its failure can happen
- **Notion:** *(Confirms 67.)* A guard used in several places is tested at the place it actually protects.
- **Came from:** The rename box's tap guard: the set header couldn't be hurt and was tested; the template row could and wasn't, until a deliberate break went uncaught.
- **Test:** For each place a guard protects, one check creates the harm it prevents.
- **Pass if:** Removing the guard fails a check at every place it matters.

### 91. A default is a starting point, not data
- **Notion:** *(New; kin to 21 and 36.)* Showing a default must not write it; existing text that doesn't fit a new control is shown, not overwritten.
- **Came from:** Tempo's wheel starts at 90 but saves nothing until touched; Meter text that isn't a meter is shown until a meter is picked.
- **Test:** A field with a default shows it without writing it.
- **Pass if:** No value appears in the sheet that the user didn't set.

### 92. A debrief writes the session file first
- **Notion:** *(New.)* A debrief can be cut off; the most useful single write is the session file.
- **Came from:** The Dec 15 evening chat ended after its README commit, before any project doc; the next morning had to rebuild the debrief from the chat.
- **Test:** The session file is a debrief's first write.
- **Pass if:** An interrupted debrief still leaves its session file.

### 93. A note given mid-build goes into the project at once
- **Notion:** *(New; kin to 61.)* Ideas that arrive during other work are the easiest to lose.
- **Came from:** Six of Yes's notes arrived mid-task on Dec 16 (pickers everywhere, Song details pickers, Feel grouping, clap tempo, Stage reorder, trimming the codebase); each went into 02 within a minute.
- **Test:** Every "note for later" is in 02 before the next step of other work.
- **Pass if:** No idea exists only in a chat.

## Notions from the token-budget session (Dec 16, evening)

### 94. Session length is the cost; what a session reads is a multiplier
- **Notion:** *(New.)* Every turn re-sends the whole chat, so anything read early is paid again on every later turn. Short sessions and small reads beat any single trim.
- **Came from:** A 7-hour session with a ~30k-token brief and hundreds of tool calls used up Yes's allowance.
- **Test:** Sessions end after 2–3 releases or one feature; the brief reads only 00 and `current.md`.
- **Pass if:** No session runs past the mark without Claude saying so.

### 95. A subagent starts with nothing: check its tools before delegating
- **Notion:** *(New; kin to 37.)* Delegation fails when the helper can't reach what the job needs.
- **Came from:** A Haiku agent asked to copy project docs had no Projects tool; the copy fell back to the main chat.
- **Test:** Before delegating, name the tools the job needs and confirm the subagent has them.
- **Pass if:** No delegated job comes back undone for a missing tool.

### 96. Look at the whole page before asking whether something will be lost
- **Notion:** *(New; kin to 34 and 63.)* Before asking Yes whether dropping a piece is okay, check what else on the page already does its job.
- **Came from:** Dec 16 night: Claude asked whether dropping the "Song finder" link with the old link row was okay; the page already had its own Song finder link. Listing the page's anchors first would have saved the question.
- **Test:** Before a "this goes away, okay?" question, list what's on the rendered page (anchors, labels) and name where the function survives.
- **Pass if:** No such question is asked about something that was never lost.

### 97. A "gone" check names exactly the thing that went
- **Notion:** *(New; kin to 60.)* A test that something is gone must match only that thing, or it fails on an unrelated twin (or passes on nothing).
- **Came from:** Dec 16 night: "the old text line is gone" matched the page's own Song finder link and failed. The fix named the old line's words and added a check that the other link stays.
- **Test:** For every removal, the test names the removed element's own words and also checks the neighbour that must stay.
- **Pass if:** A removal test fails on the commit before and passes on the one after, for the right reason.

### 98. A release number lives in three places; the test knows, memory doesn't
- **Notion:** *(Extends 69.)* The release number is in `setlist/sw.js`, the set builder's script tags, and the Song finder's `index.html` (it loads the shared scripts too).
- **Came from:** Dec 16 night: `sw_fresh.py` failed after a bump that missed the root page's `filter.js?v=`.
- **Test:** Run `sw_fresh.py` after every bump, before committing.
- **Pass if:** No release ships with `sw_fresh.py` red.

### 99. A demo clock turns a long take into a quick phone check
- **Notion:** A mockup whose timer can run ×10 or ×30 lets the person feel a three-minute take in seconds, so the check on the phone happens before any port.
- **Came from:** Dec 17: the Stage mockup `lab/stage.html` has a demo clock; Yes tried it and said it works well. The click is muted at a demo speed.
- **Test:** Next mockup with a long-running thing in it gets a demo clock first.
- **Pass if:** Yes can judge the feel on his phone within a minute, with no waiting.

### 100. A tempo is a time marking: store the note value with the number
- **Notion:** A bare number says nothing in compound or grouped time; the note value (♩. = 120) and the grouping that marks the time are part of the tempo.
- **Came from:** Dec 17: Yes entered his 6/8 and 12/8 tempos as the dotted quarter = the beat, and wants clave and tala style groupings to mark the time. The engine takes an accent list for a cycle, not a bar.
- **Test:** Build `rhythm.js` and the Tempo unit against his real songs in 6/8, 12/8 and 4/4.
- **Pass if:** Every existing tempo plays at the speed he meant, with nothing converted by hand.

### 101. Time hits by counting samples, and test the real device path with a generated clip
- **Notion:** A hit's time should come from the sample count of the audio itself, never from when the page's callback ran; and a sound path is only believed after the browser's own fake microphone has played a generated clip through it.
- **Came from:** Dec 17, `listen.js`: the detector stamps each hit from the samples it has seen, so a busy page can't smear it; Chromium's `--use-file-for-fake-audio-capture` fed a WAV of claps 500 ms apart through the real `getUserMedia` and ScriptProcessor and came out at gaps of exactly 500 ms, 120 bpm. The first synthetic test also lied the other way: a check that passed first time had a guard (the clamp on the running average) nothing exercised, until a case was built that needed it.
- **Test:** The next sound input gets a synthetic-signal test, a fake-device wiring test and a generated-clip test through the real browser path, and each guard is removed once to see a test fail.
- **Pass if:** The clip's known gaps come out of the real path within a few ms, and no guard survives its own removal.

### 102. Map the doorways by concept, not by the feature that added them
- **Notion:** Features added one request at a time each get their own doorway (a dialog, a selection state, a bar); the data can stay unified while the interaction layer fragments. Every so often, list every way in by the concept underneath; several doorways for one concept is the duplication to fold.
- **Came from:** Dec 18: Yes sensed add / remove / select were one thing. The map (`docs/05-lists-and-verbs.md`) found one mutator and five primitives underneath, but 3 selection states, 5 action bars, 6 pickers and 3 destination dialogs on top.
- **Test:** Before the codebase trim and before any new feature that adds a dialog or a bar, check the map for an existing doorway of the same concept.
- **Pass if:** The count of doorways per concept goes down, and no new feature adds a second doorway for a concept that has one.

### 103. A target is a stencil: it suggests, it never blocks
- **Notion:** Attributes that describe a shape (slot targets for tempo, energy, key) are an overlay on the container with suggestion authority only: they rank and warn, they never refuse a placement, and they're edited at their own level.
- **Came from:** Dec 18, Yes on slots: "like a stencil overtop of the container", "limited to suggestion authority that can be overridden". The code already ranks by `fit()` and only warns.
- **Test:** Any new rule built from targets (a safeguard, a balance check, a Spread verb).
- **Pass if:** Every placement the person makes is accepted; the rule only orders choices or shows a warning.

### 104. Picking shows its state on the thing it describes, not beside it
- **Notion:** A selection mode puts a checkbox on every item and a tri-state checkbox (empty, dash, tick) in the title of every list; the list's own control lives in the list's title (notion 59). Counts shown elsewhere (a ✓n on a tab, a menu item "Pick all") read as clutter.
- **Came from:** Dec 18, Yes's phone try of release 51 (a highlight on picked rows, ✓n on the tabs, Pick all in the ⋯): "select displays checkboxes for all songs", "each list has its own select/clear all checkbox in the list title", "the check count above sets is clutter". Release 52 reshaped it.
- **Test:** Any new mode that marks items (picking, filtering, a bulk action): can the person see what is in and out of it, per item and per list, without opening a menu or reading a number from another place?
- **Pass if:** Yes picks across two lists in one pass and never asks which items are in or where the control is.

### 105. When a layout replaces another, audit the menus
- **Notion:** A menu entry that repeats a direct gesture (Rename: tap the name) or does nothing in the new layout (Expand all / Collapse all when the boxes became tabs and columns) is removed with the layout change, not carried along. Keep entries that have no other doorway.
- **Came from:** Dec 18, Yes: the Work Bench's ⋯ is "mostly redundant". Of its six entries, three had another doorway or no effect; Copy, Save as template and Delete had none.
- **Test:** After each port step behind `?wt`, list each menu's entries against the new screen: another doorway, a dead entry, or the only door.
- **Pass if:** Every remaining entry is the only way to do its thing from that screen.

### 106. Read the data's invariants before asking about edge cases
- **Notion:** Before asking the person what should happen when an item sits in two places, check what the code already guarantees. The question may already be answered by a rule that the key can follow (one song is in a show once, so a pick is keyed by the song, not the row).
- **Came from:** Dec 18: Claude asked about the same song ticked in the Shortlist and in a set; the code already guaranteed one song once per show (`docs/05`, Invariants) and Yes's answer restated it. Picks are keyed by song ID.
- **Test:** Before a question that starts "what if the same X appears in two places", grep the invariants (`docs/05`, `docs/02-state.md`) and the primitives.
- **Pass if:** The question is asked only when the code leaves it open.

## Notions from the Work Bench layout mockup (Dec 21)

### 107. Judge a layout with live numbers against today's
- **Notion:** A layout is compared by rows and pixels measured on the same device size, not by eye.
- **Came from:** Dec 21: the layout lab measured +106 px of list that a screenshot would not have shown.
- **Test:** Before choosing between two layouts, measure both.
- **Pass if:** The choice quotes the numbers.

### 108. Look at a layout in every mode it has
- **Notion:** A header that fits at rest can grow or squeeze in another mode.
- **Came from:** Dec 21: select mode wrapped the header to a third row, and tick plus ＋ erased a set's name.
- **Test:** Check each new header in select mode, with a warning showing, at the narrowest width.
- **Pass if:** Nothing wraps or disappears that wasn't decided.

### 109. Typing is tested with the keyboard's resize
- **Notion:** The phone keyboard changes the page height; a redraw on resize throws away the box being typed in.
- **Came from:** Dec 21: rename in the mockup closed before Yes could type; a height change in the test reproduced it.
- **Test:** For any text box, shrink the viewport after it opens.
- **Pass if:** The box, its text and the cursor are still there.

### 110. Before giving a tap a new meaning, find what it does now
- **Notion:** A hint or shortcut added to a tap can take navigation away.
- **Came from:** Dec 21: a "hold to rename" message on the set title replaced the app's tap-to-switch-column.
- **Test:** Grep the app for the tap before changing it in a mockup or a build.
- **Pass if:** The old action is kept or its replacement is named.

## Where to test next

- **Household plan:** notions 1, 5, 9, 14, 34, 36, 41, 51, 52, 56, 58, 59
- **MDU estimating:** notions 1, 2, 6, 11, 34, 35, 52, 55
- **Set builder / Song finder:** notions 99 (demo clock), 100 (tempo marking), 101 (sound by sample count), 1 (worktable story), 4, 8, 12, 16 (real cards), 24–32, 38 (Jon Batiste), 45, 46 (gestures step 3, the worktable port), 48, 49, 50, 53 (what the show page does before the port), 57, 58 (explore profile, board profile), 59, 60, 63, 66, 67, 68 (set names, import sets), 69 (Song finder's ?v=), 70, 72 (fresh look), 74 (setup screen), 104 (picking shows its state), 105 (audit menus when a layout replaces another), 106 (read the invariants first)
- **Any new project:** 71 (decide by feel), 72 (options pile up), 73 (layout editors), 33 (one thread), 34 (start from what's proven), 38 (identity splits in outside data), 43 (the rule underneath requests), 46 (build alongside, switch, remove), 47 (a known way back), 51 (screen before data), 52 (a rule's purpose), 56 (name the phase), 57 (precedent at two levels), 58 (engines with profiles), 61 (nothing lives only in a chat), 63 (what code's old place did), 64 (layout follows the tree), 66 (scoped restores), 67 (build the situation), 69 (cache layers)

## Notions from the port's first steps (Dec 21, night)

### 111. Rebuild a missing record from the commits first
- **Notion:** A lost debrief is rebuilt from the docs commit and git log; the old chat is read only for what they don't hold.
- **Came from:** Dec 21: the morning debrief was written this way, though two pages of the old chat were also read, which the commit mostly covered.
- **Test:** Before opening an old chat, `git show` its docs commit.
- **Pass if:** The record is written without paging the whole chat.

## Notions from port step 3 (Dec 21, late night)

### 112. Carry an open question in its own words
- **Notion:** A pending question is quoted from where it was recorded, not rephrased from memory in the brief.
- **Came from:** Dec 21: the brief turned "master list position in the picker" (where the section sits) into "each song's master list position"; Yes answered the wrong question.
- **Test:** Before asking, compare the question with its recorded line.
- **Pass if:** The answer settles the question that was recorded.

## Notions from the picker follow-ups (Dec 22)

### 113. Show what can't be chosen as unavailable; don't hide a move under a pick
- **Notion:** In an "add" picker, an item already used is visible, greyed, unpickable and says where it is. A pick never silently moves something.
- **Came from:** Dec 22: a song in another set could be picked, which moved it; only a small note said so, and Yes read it as "nothing to prevent picking same song again".
- **Test:** For each row in a picker, ask what tapping it changes besides adding.
- **Pass if:** Nothing already placed can be changed by ticking.

## Notions from the header swipe and Artists page (Dec 22, night)

### 114. Check a gesture while it's happening
- **Notion:** A swipe or drag test asserts where the feedback is drawn mid-gesture, not only the state after release.
- **Came from:** Dec 22: the header swipe passed every end-state check while its name panel was drawn far below the header; a mid-swipe screenshot showed it.
- **Test:** During the gesture, compare the feedback's box with the thing it belongs to.
- **Pass if:** The check fails when the panel is out of place.

### 115. A change the server can't take yet waits aside
- **Notion:** A queued write that the sheet's script doesn't know about is held, and the writes behind it still go.
- **Came from:** Dec 22: the new Watch tab would have been refused by the old script and blocked the whole queue until Yes redeployed.
- **Test:** Queue a new-kind change ahead of an ordinary one against the old script.
- **Pass if:** The ordinary change is sent and the new one is still waiting.

### 116. A rename is searched ignoring case
- **Notion:** When a name changes, the old one is searched for in any capitals.
- **Came from:** Dec 23: renaming Song finder to Finder matched capitals exactly and missed "Song Finder" in the Song List ＋ menu.
- **Test:** After a rename, grep the app for the old name with -i.
- **Pass if:** Only the address, repo name and deliberate history remain.

### 117. A release is heard on the thing held, not on whatever else lets go
- **Notion:** A hold that ends on "blur" checks what lost focus; a capture listener on the window hears every field.
- **Came from:** Dec 23: pressing ♪ took focus from the Key box, whose blur stopped the tone at once.
- **Test:** Type in the box, then hold the button without leaving the box first.
- **Pass if:** It sounds until the finger lifts.

### 118. An edit added mid-line never ends in a line comment
- **Notion:** When code is inserted into a long line, a comment after it is closed (/* */), or it swallows the rest.
- **Came from:** Dec 23: a `//` in Rehearse's buildTempo switched off clearing the tempo controls; the existing mockup test caught it.
- **Test:** Run the page's existing test after any mid-line insertion.
- **Pass if:** It passes unchanged.

### 119. Ask whether an odd value is real before arguing from it
- **Notion:** A value in the sheet may be a test entry; when one contradicts a rule, ask what it is before proposing a fix or a design change.
- **Came from:** Dec 23, night: 202 on a 6/8 song seemed to break "the dotted quarter is the beat"; Yes had only been trying the tap button.
- **Test:** Next time one row contradicts a rule, ask about the row first.
- **Pass if:** No correction or design change rests on a value Yes hasn't confirmed.

### 120. Alike on a diagram is not a reason to share code
- **Notion:** Before merging two functions into one module, compare their job, how they're played or triggered, their controls and when they're used. If those differ, keep them apart, even when the inner steps look the same.
- **Came from:** Dec 23, late: a mini synth was proposed as the source of both the click and the tone generator. The shared chain was about ten lines of standard audio code; everything else differed. Claude agreed too fast; Yes's "I don't want to force a synthesis" turned it.
- **Test:** Next time a shared module is proposed, fill in that four-row table first.
- **Pass if:** The module is shared only when most rows match, or a second real use already needs it.

### 121. Time-keeping sounds should have no pitch
- **Notion:** A click with a clear pitch can imply a key to a musician. Use filtered noise, and mark accents by loudness and length, not by a change of pitch.
- **Came from:** Dec 23, late: Yes on his phone turned down Wood and Clave as too tonal and kept Stick, Dry and Thud.
- **Test:** Play the click against songs in several keys in Rehearse.
- **Pass if:** Yes doesn't hear a note in it, and still finds beat 1 and the groups.

### 122. A "none found" test must show it looked at something
- **Notion:** A check that passes when nothing bad is found also passes when there was nothing to check. Assert the count first.
- **Came from:** Dec 24: the no-autofill test passed on four screens with 0 fields on them; a wrong view name and a closed Setup dialog hid it.
- **Test:** For every "no X" check, print and require a minimum number of things examined.
- **Pass if:** The check fails when the screen is empty.

### 123. Swapping a control's type brings its key habits with it
- **Notion:** Before changing what kind of control something is, list what its keys and gestures do in both kinds (notion 53, for browser controls).
- **Came from:** Dec 24: text boxes became search boxes to keep Android's password strip away. Search boxes empty themselves on Esc; the first guard against that stopped Esc closing Setup. The full test run caught it.
- **Test:** After a type swap, try Enter, Esc and Back inside a dialog, and run the full suite.
- **Pass if:** Each does what it did before the swap.

### 124. Say where a change can be seen
- **Notion:** A report of work names the page that shows it, and says plainly when the app itself hasn't changed.
- **Came from:** Dec 24: rhythm step 4 was built in the Rehearse mockup; Yes looked for the metronome in the set builder.
- **Test:** Every brief and release note that names a feature also names the page it is on.
- **Pass if:** Nobody has to ask where it is.

### 125. An answer to one question can reopen another decision
- **Notion:** When the user's answer changes something already decided, name the earlier decision and the conflict, and get a yes on the new reading before building on it.
- **Came from:** Dec 24: asked where Rehearse opens from, Yes described a Show / Rehearse mode on Stage. That overturned Dec 17's "Rehearse is a separate screen, not a set walk". Restating the conflict led to one screen fed either the set or a single song.
- **Test:** When an answer doesn't fit a recorded decision, the reply names the decision by date before any code.
- **Pass if:** No build rests on a decision the user has since changed without saying so.

### 126. Check the data a feature will write to one step before it writes
- **Notion:** Before the step that first writes new fields, read the real destination (sheet headers, table shape) and say what is missing.
- **Came from:** Dec 24: the Runs tab had no Take or Tempo column; a take written there would have lost both silently (the script drops a key with no column). Found by reading the header before step 3, not during it.
- **Test:** A release that writes a new field is preceded by a read of the destination's header in the same or the previous session.
- **Pass if:** No field is silently dropped on its first real write.


### 127. Test a gesture with touch, at the distance a thumb really moves
- **Notion:** A gesture test sends touch events and uses a short flick. A mouse drag of a generous length proves neither.
- **Came from:** Dec 24: swipe-up delete passed with a 130px mouse drag and did nothing on Yes's phone (it needed 90px). The touch test written afterwards also found the sideways swipe over the song rows dead on touch: the rows are a scroll container, so the parent's `touch-action` didn't reach them.
- **Test:** Each new gesture has a touch-event check at a short distance, started on every surface it claims to work on.
- **Pass if:** No gesture fails on the phone after passing headless.

### 128. Things that must move together are one element
- **Notion:** If two pieces have to feel like one, make them one element (or one stack), not two synced by script.
- **Came from:** Dec 24: a tab strip linked to the columns by scroll events. Yes: no lag, make the tab and column one piece. Folder tabs on the columns, then his idea of stacking them, gave both one piece and every tab visible.
- **Test:** A layout with linked movement is checked for whether one element could do it, before any scroll or pointer syncing.
- **Pass if:** No script exists only to keep two visible things aligned.

### 129. Two modes on one append-only log get their own runs
- **Notion:** Where Undo means "take back the last row", each mode that writes to the log has its own run, and a pending Undo is dropped as soon as anything else is logged.
- **Came from:** Dec 24: rehearsal takes and show timings both go to the Runs tab. Sharing a run, Undo in one could pop the other's row and Show mode would lose its place.
- **Test:** A new writer to a shared log has a test that undoes after the other mode, or after a later action, has logged.
- **Pass if:** No Undo removes a row other than the one it offered to.

### 130. A flag hides a screen, not its writes
- **Notion:** Before asking for a try-out, say what it writes to the real record, and whether there is a way to try without writing.
- **Came from:** Dec 24: trying things behind `?wt` filled the sheet; Yes asked for manual sync because it "updates constantly" while testing or after an error.
- **Test:** A request to try a feature names what it writes and how to take it back.
- **Pass if:** No unwanted row or value reaches the sheet from a try-out.

### 131. A check on random output measures the worst of many runs
- **Notion:** Where the thing under test uses random numbers (noise, shuffles), one run passes by luck; test the worst of many, or seed it.
- **Came from:** Dec 24: the click "never clips" check rendered one noise buffer; over 400, Dry went to 1.6 with Boost off, though the check had passed.
- **Test:** A check on random output says how many runs it covers or which seed it uses.
- **Pass if:** The same code gives the same result every time the check runs.

### 132. Look for what shouldn't be on the screen
- **Notion:** Checks assert what should appear; a stray value shows only to someone looking, so one screenshot of the plainest case goes with a new screen.
- **Came from:** Dec 24: "null" sat under every Rehearse song with no links from release 72; all checks passed and the seed songs had no links.
- **Test:** A new screen is looked at once with the emptiest data it can have.
- **Pass if:** No "null", "undefined" or empty box on screen.

### 133. Restyle what already carries the gestures
- **Notion:** A new look for a control keeps the same elements and their hooks, so the gestures on them come along; a second set would have to earn each one again.
- **Came from:** Dec 25: the folder tabs are the old tab buttons rearranged; song drop on a tab and rename by hold worked in them with no new code.
- **Test:** A redesign says which elements it keeps before it is built.
- **Pass if:** Existing gestures work on the new look without a second implementation.

### 134. A reorder is tested both ways
- **Notion:** Moving an item earlier and later are different index sums; a test of one says little about the other.
- **Came from:** Dec 25: the tab reorder test had only ever dragged a set earlier (release 53); later worked, but nothing checked it.
- **Test:** A reorder test drags one item earlier and one later.
- **Pass if:** Both orders come out right.

### 135. Undo takes back the view too
- **Notion:** Where an action also moves what is on screen, its Undo moves it back, not only the data.
- **Came from:** Dec 25: Undo after a reorder or delete restored the sets, but the columns showed other sets (fixed in release 77).
- **Test:** After Undo, compare what is on screen as well as what is stored.
- **Pass if:** Both match what they were before the action.

### 136. Show a change as before and after
- **Notion:** A proposed screen change is explained by what the person will see, before and after, not by its side effects.
- **Came from:** Dec 25: "1 2 3 4 becomes 2 1 3 4" got the go-ahead; a list of side effects (including a circle not on Yes's screen) only got "not sure what you mean".
- **Test:** The first reply about a screen change has one before and after example.
- **Pass if:** Yes can decide without asking what is meant.

### 137. A label names the thing, not its place
- **Notion:** Where items move, every label and message that means one item uses its own name; place is shown by order.
- **Came from:** Dec 25–26: sets kept their names but tabs and messages built "Set n" from the place (releases 78, 79).
- **Test:** Reorder, then read every label and message that mentions an item.
- **Pass if:** Each one names the item that moved.

### 138. Ask so that "yes" can only mean one thing
- **Notion:** A decision is asked as options or as a single proposal ("Drop the confirm?"), never a question followed by an opposite suggestion.
- **Came from:** Dec 26: "should it still ask to confirm? I suggest dropping it" got "decision yes", meaning keep; release 80 dropped it, release 81 put it back.
- **Test:** Read each decision question and answer it "yes".
- **Pass if:** There is only one thing that yes can mean.

### 139. A test on random output draws the same numbers every run
- **Notion:** Seed the randomness, run many draws, and set the limit at the worst measured; never pick one draw that happens to pass.
- **Came from:** Dec 26: `clicks_engine.py` failed now and then on noise; with one fixed draw every sound read under 1.0, though 400 draws reached 1.54.
- **Test:** Run the test twice, then break the code it protects.
- **Pass if:** Both runs report the same numbers and the broken code fails.

### 140. Run the old path's tests on the new one before saying what's lost
- **Notion:** When one path replaces another, the list of lost behaviour comes from the old path's tests run against the new one, not only from reading code.
- **Came from:** Dec 26: before release 82 the list named the tab-to-column drag but missed the column-header drag; `sb_leftlist_wt.py` found it.
- **Test:** Before the switch-over, run the old tests with the new path on.
- **Pass if:** Every failure is named to Yes as a change or fixed.

### 141. Before proposing a design, look at what the app already has for each thing it names
- **Notion:** Notion 34 applied before the first proposal, not after Yes agrees: search the page for every noun in the idea (library, song page, chart, watchlist) and say what exists.
- **Came from:** Dec 27: a "page per song" and a home for charts were proposed, and Yes agreed, before the code was read. Song Details already had both, and the Song List view is already called `library`.
- **Test:** At the first design reply, list what already exists for each noun.
- **Pass if:** No agreed proposal is later withdrawn because the app already had it.

### 142. Ask before a cut or a behaviour choice; check it against what was already decided
- **Notion:** "Go" covers what was agreed. Leaving a part out, or choosing how something behaves, is put to Yes before the build, after reading what was already decided about it.
- **Came from:** Dec 27: the metronome screen shipped without grouping and pulse (decided Dec 23), and tone and metronome stopped on leaving; neither was asked, and the list of what it lacked left grouping and pulse out.
- **Test:** Before building, list what will be left out and each behaviour not specified, and ask.
- **Pass if:** Yes finds no missing part or behaviour he wasn't asked about.

### 143. A way back returns to the page that was left, in the state it was left
- **Notion:** ‹ from a page reached across apps steps back through history to the very page it came from; a plain link to the other app lands on its front instead. Carry the depth in the history entry, so detours and a reload don't break it.
- **Came from:** Dec 27: Finder's song page → Song Details. A link back to Finder would have lost the song page.
- **Test:** Go there and back three ways: straight, after a detour inside, after a reload.
- **Pass if:** All three land on the page that was left.

### 144. A second method for part of a range is tested at the hand-over with every signal shape
- **Notion:** When one method takes over from another above some point, run every kind of input across the joint, not only the inputs that motivated the new method.
- **Came from:** Dec 28: the tuner's high-pitch path read a B5 with strong overtones an octave up. Only the older weak-fundamental tests caught it.
- **Test:** List the existing signal shapes; run each just below and just above the hand-over.
- **Pass if:** No shape reads differently because of which method took it.

### 145. Confirm a deliberate break landed before trusting the result
- **Notion:** Notion 60's break is checked (diff or grep) before the test is run. A break that changed nothing looks like a test that can't fail, or passes unnoticed as "seen".
- **Came from:** Dec 28: a sed matched nothing and "all pass" came back on unbroken code.
- **Test:** After breaking, show the diff; then run.
- **Pass if:** Every "seen to fail" claim has a non-empty diff behind it.

### 146. Before blaming a change for a failing timing test, run the old code several times
- **Notion:** A real-time check that fails once is run repeatedly on the commit before, from a second worktree, before anything is changed.
- **Came from:** Dec 28: `listen_mic.py`'s 500 ms gap check failed after the mic refactor; the old code failed it 2 times in 12.
- **Test:** Same test, old code, a dozen runs.
- **Pass if:** A flake is named as one, with a count, and nothing is "fixed" to chase it.

### 147. A control on a try-out page says what it changes, or Claude settles it
- **Notion:** Yes judges by trying. A setting whose effect isn't visible in its name goes unused; say what it does beside it, or pick the value.
- **Came from:** Dec 28: the tuner test page's window-length choice; "not sure what window really did anyway". No Measure results came back.
- **Test:** For each control, can he tell what to expect before touching it?
- **Pass if:** No setting comes back as unexplained.

### 148. A total hides its small parts: test with a signal that fills every part
- **Notion:** Checking that the parts add up to the whole only tests the biggest parts. Add an input that puts a known amount in each part.
- **Came from:** Dec 28: sharing bins wrongly among the meter's narrow low bands passed "noise adds up to the overall"; a one-sample click (flat spectrum) caught it.
- **Test:** Break the handling of the smallest part on purpose.
- **Pass if:** The test fails, and names that part.

### 149. A reading names its zero
- **Notion:** A number on a scale says what zero means, on the screen, before it is calibrated as well as after.
- **Came from:** Dec 28: the level meter showed negative values marked "not calibrated"; Yes asked what the zero was and what it meant physically.
- **Test:** Can he say what 0 and a negative value mean from the screen alone?
- **Pass if:** He doesn't have to ask.

### 150. A verdict looks at the whole run, not at chosen moments
- **Notion:** A test that prints pass or fail judges every reading it took, and prints them beside the verdict.
- **Came from:** Dec 29: the gain test called run 3 "steady" because it sampled from second 12; the per-second line showed an 11 dB dip at seconds 9 to 12.
- **Test:** Feed it a run with the fault placed outside the sampled moments.
- **Pass if:** The verdict says so.

### 151. When a tool can't be trusted in absolute terms, give it a reference the user sets
- **Notion:** A relative tool ships sooner than an exact one, if its zero is something he chose and its known blind spot is stated on the screen.
- **Came from:** Dec 29: the level meter's true dB waits on a new phone and maybe a microphone; Yes wanted the noise floor now.
- **Test:** Does he use Set floor at a rehearsal or gig without asking what the number means?
- **Pass if:** He can say how far over the room's quiet the band was.

### 152. A written limit on what can be done goes stale
- **Notion:** Before handing him a chore because of an old note saying it can't be done for him, check the tools there are now.
- **Came from:** Dec 29: the state doc said the sheet could be read but not edited, so he was asked to type two column headers; the connector could add them.
- **Test:** Before asking him to do something by hand, is there a tool that does it today?
- **Pass if:** He is only asked for what needs him or his phone.

### 153. Before an old path goes, check what only it said out loud
- **Notion:** Listing what an old screen did (notion 53) catches its actions; its messages and labels need their own pass, because code can go on writing a message nothing shows any more.
- **Came from:** Dec 29: "can't go below 2 slots" was still written on every try, but only the old set card printed it; Setup's help promised a Fit button that was gone; flow targets had no label left.
- **Test:** For each message, warning and help line in the code being removed, where does the user read it afterwards?
- **Pass if:** Every one has a place on the new screen or was dropped on purpose.

### 154. Move the tests off the old path before deleting it
- **Notion:** A test that runs on the old path can be guarding shared code. Point it at the new path in its own commit first; then the removal is checked by tests that were already passing.
- **Came from:** Dec 29: the harness opened `?classic` by default, so drag, swipe, set names and Setup were only tested on the page about to go.
- **Test:** Before the removal commit, does any test for code that stays still open the old path?
- **Pass if:** None does, and the ported tests fail on deliberately broken code.

### 155. Fold a flag with a parser, not by hand
- **Notion:** Removing a flag used in dozens of places is safer done by a script that reads the code's structure, then a check for functions nothing calls and names nothing defines.
- **Came from:** Dec 29: 51 `WT()` branches folded in one pass, 16 uncalled functions found, screens the same pixel for pixel before and after.
- **Test:** After a removal, do the uncalled and undefined lists come back empty, and do the main screens match?
- **Pass if:** Nothing turns up missing on his phone.

### 156. Measure a new control in the narrowest cell it can land in
- **Notion:** Adding a control to an existing row can squeeze its neighbour to nothing even when every behaviour test passes. Measure the neighbours at phone width.
- **Came from:** Dec 29: Listen beside the Key box, in a half-width cell next to Feel, shrank the box to 22 px; an older layout check (`sb_tone.py`) and a screenshot caught it.
- **Test:** Does the new control's test measure the width of what sits beside it on a 390 px screen?
- **Pass if:** The neighbour stays usable and nothing runs off the screen.

### 157. Each condition in a rule needs an input only it rejects
- **Notion:** When a rule has several checks, a test input that two of them reject proves neither.
- **Came from:** Dec 29: with keyear.js's "still sliding" check switched off, the slow-slide test still passed; a semitone-a-second slide was needed.
- **Test:** Switch off each condition in turn.
- **Pass if:** A test fails every time.

### 158. A value's ways of being set follow it to every screen
- **Notion:** If one screen can set a value by tapping, typing or listening, people expect the same ways wherever else they can set it.
- **Came from:** Dec 29: Yes looked for tempo Listen in Song details; it was only in Rehearse, though Tap was in both (added as release 100).
- **Test:** For each value set on two screens, compare the ways offered.
- **Pass if:** They match, or the difference was chosen on purpose.

### 159. A live pointer follows the thing, not its place
- **Notion:** Anything that remembers "where we are" in a list that can be reordered stores the item's identity, not its position.
- **Came from:** Dec 29: Show found the current song by place number, so a reorder mid-run marked the wrong song (fixed in release 101, before reorder was added).
- **Test:** Before adding reorder to a list, find everything that stores a position in it.
- **Pass if:** Each one survives a reorder, with a test.

### 160. Trying the buttons is not using the tool
- **Notion:** Before calling something finished, look in its own records for one real use from start to finish. A phone check shows that the controls work, not that the tool does its job.
- **Came from:** Dec 29, the evolution review: at release 103 the Runs tab held 88 events, and no song in it ran longer than about 45 seconds.
- **Test:** At each milestone, name the real job and find the record of it being done.
- **Pass if:** The record exists, or the first real use has a date.

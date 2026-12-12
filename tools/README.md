# Song finder: build tools

These rebuild the data files the app loads. Normally GitHub runs them: **Actions → Rebuild song data → Run workflow**, or the app's **Check for update → Rebuild** (through the sheet's script). The workflow is `.github/workflows/rebuild.yml`. It stops early if MusicBrainz has nothing newer than what `version.json` says was used.

Inputs, from data.metabrainz.org (public domain):
- json-dumps/<latest>/work.tar.xz (about 650 MB)
- fullexport/<latest>/mbdump.tar.bz2 (about 7.8 GB). Only these tables are extracted: artist, artist_credit_name, recording, l_recording_work, l_artist_artist, link, work, area, plus track (cut to its recording and disc columns), medium, release_country, release_unknown_country for each song's earliest known recording

Steps, in order. Settings come from environment variables: `WORK` (scratch folder), `MB` (folder with the extracted tables), `OUT` (where the published files go), `DATE` (e.g. 2026-12-20, written into the files and file names), `SOURCE` (the MusicBrainz dump id).
1. `xz -dc work.tar.xz | tar -xOf - mbdump/work | WORK=... python3 1-extract-works.py` → works.tsv, writers.tsv
2. `WORK=... MB=... python3 2-count-performers.py` → workperf.pkl (who recorded each song, and how often)
3. `WORK=... MB=... OUT=... DATE=... SOURCE=... python3 3-build-files.py` → songs.tsv.gz, ids-<date>/, artists-<date>.tsv.gz, version.json

A rebuild of the same MusicBrainz data gets a revision number (2026-12-10.02), so phones still see it as newer.

Publish together, never separately: songs.tsv.gz, ids-<date>/, artists-<date>.tsv.gz, version.json. Keep the previous version's ids- and artists- files too, so phones that haven't updated yet still work. The workflow does this and removes anything older.

To run it by hand: Python 3 with pandas, numpy and orjson; about 20 GB of free disk (8 GB less if track is cut to its 3rd and 4th columns) and 6 GB of memory.

sheet-apps-script.txt is the Apps Script behind the Google Sheet. Its GitHub key is kept in the script's properties, never in the code.

## Set builder (setlist/)

A separate page at /setlist/ that uses the same sheet. It needs the sheet script from sheet-apps-script.txt (the version with `tables_` and `tableWrite_`): paste it into the script editor, then Manage deployments → edit → New version. The script address stays the same.

Tabs it reads and writes: Details (one row per song you're working up, matched on Entry ID), Shows, Sets, Slots (the index; set 0 is staging), Runs (the timing log; only ever grows). Columns are found by header, so you can reorder them or add your own; a new Details column shows up on the song page. The script rewrites a tab's values when it saves, so formulas in your own columns of these tabs would be replaced by their values: keep formulas on a separate tab.

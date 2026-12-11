# Song finder: build tools (December 10, 2026)

These rebuild the data files the app loads. They run on a machine with Python 3, pandas, numpy, orjson, about 40 GB of free disk and 8 GB of memory.

Inputs, from data.metabrainz.org (public domain):
- json-dumps/<latest>/work.tar.xz (about 650 MB)
- fullexport/<latest>/mbdump.tar.bz2 (about 7.8 GB). Extract: artist, artist_credit_name, recording, l_recording_work, l_artist_artist, link, link_type, work, area

Steps, in order:
1. `xz -dc work.tar.xz | tar -xOf - mbdump/work | python3 1-extract-works.py` → works.tsv, writers.tsv
2. `python3 2-count-performers.py` → workperf.pkl (who recorded each song, and how often)
3. `python3 3-build-song-list.py` → songs.tsv.gz and the ids-<date>/ folder (keep songs recorded 3+ times)
4. `python3 4-build-artist-details.py` → artists-<date>.tsv.gz (members, years, related bands)

Paths inside the scripts point to /home/claude/dump; change them to your own folder.
The date (2026-12-10) is written into the files and file names; change it when rebuilding.
Step 4 checks that the song list it aligns with is the one you uploaded. On a new build, remove that check.

Upload together, never separately: index.html, songs.tsv.gz, ids-<date>/, artists-<date>.tsv.gz.

sheet-apps-script.txt is the Apps Script behind the Google Sheet.

"""Song lengths from rehearsal takes (release 71, Dec 24): measure() reads take rows in the Runs log through takes.js.
Rule (Yes, Dec 24): each kept take + its show's gap (30 s with no show), scaled to the song's current tempo, counts in the
rehearsal bucket with rehearsal-type show runs; show runs still win at 2+. No screen changes: checked through songTime().
Run with the local server (see README)."""
import json
from datetime import datetime, timezone
from harness import T, seed_db

T0 = 1_766_000_000  # s
def at(sec): return datetime.fromtimestamp(T0 + sec, timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
rows = []
def take(run, entry, tid, start, played, tempo="", show="", pause=0, discard=False):
    base = {"Run ID": run, "Show ID": show, "Set": "", "Pos": "", "Entry ID": entry, "Take": tid, "Tempo": ""}
    rows.append({**base, "Event": "go", "Tempo": str(tempo), "Time": at(start)})
    if pause: rows.append({**base, "Event": "pause", "Time": at(start + 10)}); rows.append({**base, "Event": "resume", "Time": at(start + 10 + pause)})
    rows.append({**base, "Event": "stop", "Time": at(start + played + pause)})
    if discard: rows.append({**base, "Event": "discard", "Time": at(start + played + pause + 5)})
def song_run(run, show, entries, start, each):
    for i, e in enumerate(entries + [None]):
        rows.append({"Run ID": run, "Show ID": show, "Set": "1", "Pos": str(i + 1), "Entry ID": e or "", "Event": "song" if e else "end", "Take": "", "Tempo": "", "Time": at(start + i * each)})

# Alpha (e0, tempo 120): 200 and 206 at 120, 187 at 130 (= 202.6 at 120), one paused 50 s (played 204), one discarded (999)
take("r1", "e0", "t1", 0, 200, 120); take("r1", "e0", "t2", 1000, 206, 120); take("r1", "e0", "t3", 2000, 187, 130)
take("r1", "e0", "t4", 3000, 204, 120, pause=50); take("r1", "e0", "t5", 4000, 300, 120, discard=True)
# Bravo (e1): 2 takes, and 2 show runs start-to-start of 250 s: the show runs win
take("r2", "e1", "t1", 0, 150); take("r2", "e1", "t2", 1000, 152)
song_run("r3", "sh-a", ["e1"], 10000, 250); song_run("r4", "sh-a", ["e1"], 20000, 250)
# Charlie (e2): takes in a show with a 60 s gap
take("r5", "e2", "t1", 0, 180, show="sh-g"); take("r5", "e2", "t2", 1000, 184, show="sh-g")
# Delta (e3): one take and one rehearsal-type show run pooled: 2 rehearsals
take("r6", "e3", "t1", 0, 170); song_run("r7", "sh-r", ["e3"], 30000, 200)
# Echo (e4): one take only, under 45 s: not plausible, typed duration stays
take("r8", "e4", "t1", 0, 20)

db = seed_db()
db["Runs"] = rows
db["Shows"] += [{"Show ID": "sh-g", "Name": "Gap 60", "Gap (sec)": "60", "Type": ""}, {"Show ID": "sh-r", "Name": "Reh", "Gap (sec)": "30", "Type": "rehearsal"}]
for d in db["Details"]:
    if d["Entry ID"] == "e0": d["Tempo"] = "120"
t = T(db=db)
st = lambda k, gap=30: t.pg.evaluate(f"songTime({json.dumps(k)}, {gap})")

a = st("e0")
t.ok(a["how"] == "measured" and "4 rehearsals" in a["label"], "Alpha: 4 kept takes count as rehearsals (discarded one left out)", a)
vals = sorted([200, 206, 187 * 130 / 120, 204]); t.ok(abs(a["s"] - (vals[2] + 30)) < 0.5, "Alpha: upper median of [200, 202.6, 204, 206] + 30 s gap = 234 (130 take scaled to 120, pause left out)", a)
b = st("e1")
t.ok("2 shows" in b["label"] and abs(b["s"] - 250) < 0.5, "Bravo: 2 show runs still win over 2 takes", b)
c = st("e2")
t.ok(abs(c["s"] - (184 + 60)) < 0.5, "Charlie: a take in a show gets that show's gap (60)", c)
d = st("e3")
t.ok("2 rehearsals" in d["label"] and d["how"] == "measured", "Delta: a take and a rehearsal show run pool together", d)
e = st("e4")
t.ok(e["how"] == "typed", "Echo: a 20 s take is not plausible; typed 3:00 stays", e)
t.ok(not t.errs, "no page errors", t.errs)
t.done()

/* Watch list: names to check out later, shared by Finder and Set Builder (same site, same device storage).
   Set Builder owns the list (its copy in sb.db, and the sheet's Watch tab). Finder never writes that copy, which an open
   Set Builder page would overwrite: it leaves names in an inbox, and Set Builder takes them in. */
const Watch = (() => {
  const IN = "watch.in";
  const read = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
  const write = v => { try { localStorage.setItem(IN, JSON.stringify(v)); } catch {} };
  const key = n => String(n).normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ").trim() || String(n).toLowerCase();
  const waiting = () => read(IN, []);
  const has = n => { const k = key(n); return waiting().some(r => key(r.Name) === k) || (read("sb.db", {}).Watch || []).some(r => key(r.Name) === k); };
  // adding a name again only fills in an ID it didn't have
  function add(name, mbid){ const k = key(name), l = waiting(), f = l.find(r => key(r.Name) === k);
    if (f){ if (mbid) f["MusicBrainz ID"] = mbid; }
    else if (!has(name) || mbid) l.push({ Name:name, Added:new Date().toISOString(), "MusicBrainz ID":mbid || "" });
    write(l); }
  function take(){ const l = waiting(); if (l.length) write([]); return l; }
  return { IN, key, has, add, take };
})();

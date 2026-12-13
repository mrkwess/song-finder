/* Filter: rules joined by "all" or "any", with one level of groups (the iTunes smart-playlist shape).
   It knows nothing about songs. A page hands it a list of fields; each field has a type, and the type decides
   which match choices the dropdown offers and how a rule is tested. Used by Song finder; meant for the set builder too.

   A filter is plain data:
     { match:"all"|"any", rules:[ rule | { match:"all"|"any", rules:[rule…] } ] }
     rule = { field:"wrote", op:"any", values:[…] }
   Values by type:  artist / list / member: [{ id, name }]   text: ["words"]   number: [a] or [a, b]   bool: [true|false]

   A field:  { key, label, type, short?, get?(row), has?(row, id), prep?(rule) → Promise<(row) → bool> }
     get   returns the row's value (text, number, bool).        has   answers "does this row have this id" (artist, list).
     prep  (optional) runs once before testing, for fields that need lookups first (an album's tracks, kept songs).
     short is the word used in the typed version ("by" for Wrote). */
(function(){
"use strict";
const OPS = {
  artist:[["is", "is"], ["not", "is not"], ["any", "is any of"], ["none", "is none of"]],
  list:  [["is", "is"], ["not", "is not"], ["any", "is any of"], ["none", "is none of"]],
  text:  [["has", "contains"], ["hasnt", "doesn't contain"], ["starts", "starts with"], ["is", "is"]],
  number:[["eq", "is"], ["ne", "is not"], ["lt", "is less than"], ["gt", "is more than"], ["between", "is between"]],
  bool:  [["is", "is"], ["not", "is not"]],
  member:[["in", "is"], ["out", "is not"]]
};
const MULTI = { any:1, none:1 };
const fold = s => " " + String(s ?? "").normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().replace(/[’'`]/g, "").replace(/[^\p{L}\p{N}]+/gu, " ").trim() + " ";
const isGroup = r => r && Array.isArray(r.rules);
const blank = (fields, key) => { const f = fields.find(x => x.key === key) || fields[0]; return { field:f.key, op:OPS[f.type][0][0], values:f.type === "bool" ? [true] : [] }; };
const ready = (r, f) => f && (f.type === "bool" ? r.values.length === 1 : f.type === "number" ? (r.op === "between" ? r.values.length === 2 && r.values.every(v => v !== "" && !isNaN(v)) : r.values[0] !== "" && r.values[0] != null && !isNaN(r.values[0])) : r.values.length > 0 && r.values.some(v => v !== "" && v != null));

// Turns a filter into one test function. Rules still being filled in are skipped, so a half-built filter still works.
async function compile(q, fields){
  const byKey = new Map(fields.map(f => [f.key, f]));
  const one = async r => {
    if (isGroup(r)){ const ts = (await Promise.all(r.rules.map(one))).filter(Boolean); if (!ts.length) return null;
      return r.match === "any" ? row => ts.some(t => t(row)) : row => ts.every(t => t(row)); }
    const f = byKey.get(r.field); if (!ready(r, f)) return null;
    if (f.prep){ const t = await f.prep(r); return t || null; }
    const v = r.values;
    switch (f.type){
      case "artist": case "list": { const ids = v.map(x => x.id);
        if (r.op === "is" || r.op === "any") return row => ids.some(id => f.has(row, id));
        return row => !ids.some(id => f.has(row, id)); }
      case "text": { const w = fold(v[0]).trim(); if (!w) return null; const fx = f.folded ? x => x : fold;
        if (r.op === "has") return row => fx(f.get(row)).includes(" " + w) || fx(f.get(row)).includes(w);
        if (r.op === "hasnt") return row => !fx(f.get(row)).includes(w);
        if (r.op === "starts") return row => fx(f.get(row)).startsWith(" " + w);
        return row => fx(f.get(row)).trim() === w; }
      case "number": { const a = +v[0], b = +v[1], lo = Math.min(a, b), hi = Math.max(a, b);
        const t = { eq:x => x === a, ne:x => x !== a, lt:x => x < a, gt:x => x > a, between:x => x >= lo && x <= hi }[r.op];
        return row => { const x = f.get(row); return x != null && !isNaN(x) && t(x); }; }
      case "bool": { const want = r.op === "is" ? !!v[0] : !v[0]; return row => !!f.get(row) === want; }
    }
    return null;
  };
  return (await one(q)) || (() => true);
}

// Plain English: "Wrote Mick Jagger or Keith Richards, and (Kept is no, or On album is Some Girls)".
function describe(q, fields){
  const byKey = new Map(fields.map(f => [f.key, f]));
  const one = (r, top) => {
    if (isGroup(r)){ const ps = r.rules.map(x => one(x, false)).filter(Boolean); if (!ps.length) return "";
      const s = ps.join(r.match === "any" ? ", or " : ", and "); return top || ps.length === 1 ? s : "(" + s + ")"; }
    const f = byKey.get(r.field); if (!ready(r, f)) return "";
    const op = (OPS[f.type].find(o => o[0] === r.op) || [])[1] || r.op, v = r.values;
    const names = (j) => v.map(x => typeof x === "object" ? x.name : x).join(j);
    if (f.type === "bool") return `${f.label} is ${(r.op === "is") === !!v[0] ? "yes" : "no"}`;
    if (f.type === "number") return `${f.label} ${op} ${r.op === "between" ? v[0] + " and " + v[1] : v[0]}`;
    if (f.type === "text") return `${f.label} ${op} “${v[0]}”`;
    if (r.op === "any") return `${f.label} ${names(" or ")}`;
    if (r.op === "none") return `${f.label} not ${names(" or ")}`;
    return `${f.label} ${op} ${names(", ")}`;
  };
  return one(q, true) || "Every song";
}

/* ===== The typed version, for people who'd rather type: =====
   by:jagger|richards (-kept | on:"some girls")
   Words side by side must all match; | between them means any. ( ) makes one group (one level only).
   -word or -field:… turns a rule around. field:a|b means any of them. Plain words search the title field.
   Numbers: year:1978  year:>1975  year:<1980  year:1970..1979  year:70s. Yes/no fields on their own: kept, -kept. */
function print(q, fields){
  const byKey = new Map(fields.map(f => [f.key, f]));
  const quote = s => /^[^\s"|()-][^\s"|()]*$/.test(s) ? s : '"' + String(s).replace(/"/g, "") + '"';
  const one = (r, top) => {
    if (isGroup(r)){ const ps = r.rules.map(x => one(x, false)).filter(Boolean); if (!ps.length) return "";
      const s = ps.join(r.match === "any" ? " | " : " "); return top || ps.length === 1 ? s : "(" + s + ")"; }
    const f = byKey.get(r.field); if (!ready(r, f)) return ""; const k = f.short || f.key, v = r.values;
    if (f.type === "bool") return ((r.op === "is") === !!v[0] ? "" : "-") + k;
    if (f.type === "number"){ const n = { eq:v[0], ne:v[0], lt:"<" + v[0], gt:">" + v[0], between:v[0] + ".." + v[1] }[r.op]; return (r.op === "ne" ? "-" : "") + k + ":" + n; }
    if (f.type === "text"){ const neg = r.op === "hasnt"; return (neg ? "-" : "") + k + ":" + (r.op === "starts" ? "^" : r.op === "is" ? "=" : "") + quote(v[0]); }
    const neg = r.op === "not" || r.op === "none" || r.op === "out";
    return (neg ? "-" : "") + k + ":" + v.map(x => quote(x.name)).join("|");
  };
  return one(q, true);
}

// Reads the typed version back into a filter. Names come back as { name } with no id: the page's resolve(field, name)
// finds the real artist or album, so a typed name ends up exactly like one picked from the list.
async function parse(text, fields, resolve){
  const toks = [], re = /\s*(\(|\)|\||-?(?:[^\s()"|]*"[^"]*"|[^\s()"|]+)(?:\|(?:"[^"]*"|[^\s()"|]+))*)/y; let m, s = String(text || "");
  while (re.lastIndex < s.length && (m = re.exec(s))) if (m[1]) toks.push(m[1]);
  if (s.slice(re.lastIndex).trim()) throw new Error("couldn't read “" + s.slice(re.lastIndex).trim().slice(0, 20) + "”");
  let i = 0, depth = 0;
  const mix = () => new Error("use brackets to mix side-by-side words with “|”");
  const seq = () => { const items = []; let mode = null;
    while (i < toks.length && toks[i] !== ")"){
      if (toks[i] === "|") throw new Error("“|” needs something before it");
      items.push(item());
      if (toks[i] === "|"){ i++; if (mode === "all") throw mix(); mode = "any"; if (i >= toks.length || toks[i] === ")") throw new Error("“|” needs something after it"); }
      else if (i < toks.length && toks[i] !== ")"){ if (mode === "any") throw mix(); mode = "all"; }
    }
    return { match:mode === "any" ? "any" : "all", rules:items };
  };
  const item = () => { const t = toks[i];
    if (t === "("){ if (depth) throw new Error("only one level of brackets"); depth++; i++; const g = seq(); if (toks[i] !== ")") throw new Error("a bracket isn't closed"); i++; depth--; return g; }
    i++; return term(t); };
  const term = t => {
    let neg = false; if (t.startsWith("-") && t.length > 1){ neg = true; t = t.slice(1); }
    const c = t.indexOf(":"), key = c > 0 ? t.slice(0, c).toLowerCase() : "", raw = c > 0 ? t.slice(c + 1) : t;
    let f = key ? fields.find(x => (x.short || x.key) === key || x.key === key) : null;
    if (key && !f) throw new Error(`there's no field called “${key}”`);
    if (!f){ const b = fields.find(x => x.type === "bool" && ((x.short || x.key) === raw.toLowerCase() || x.key === raw.toLowerCase()));
      if (b) return { field:b.key, op:"is", values:[!neg] };
      f = fields.find(x => x.type === "text"); }
    const unq = x => x.replace(/^"|"$/g, ""), parts = raw.match(/"[^"]*"|[^|]+/g) || [];
    if (parts.length > 1 && !["artist", "list", "member"].includes(f.type)) throw new Error("put spaces around | to mean “or” between rules");
    if (f.type === "bool") return { field:f.key, op:"is", values:[!/^(no|false|0)$/i.test(raw) !== neg] };
    if (f.type === "number"){ let mm;
      if ((mm = raw.match(/^(\d+)s$/))){ let d = +mm[1]; if (d < 100) d += 1900; return { field:f.key, op:"between", values:[d, d + 9] }; }
      if ((mm = raw.match(/^(\d+(?:\.\d+)?)\.\.(\d+(?:\.\d+)?)$/))) return { field:f.key, op:"between", values:[+mm[1], +mm[2]] };
      if ((mm = raw.match(/^([<>])(\d+(?:\.\d+)?)$/))) return { field:f.key, op:mm[1] === "<" ? "lt" : "gt", values:[+mm[2]] };
      if (/^\d+(?:\.\d+)?$/.test(raw)) return { field:f.key, op:neg ? "ne" : "eq", values:[+raw] };
      throw new Error(`“${raw}” isn't a number for ${f.label}`); }
    if (f.type === "text"){ const op = neg ? "hasnt" : raw.startsWith("^") ? "starts" : raw.startsWith("=") ? "is" : "has"; return { field:f.key, op, values:[unq(raw.replace(/^[\^=]/, ""))] }; }
    const names = parts.map(unq).filter(Boolean), many = names.length > 1;
    const op = f.type === "member" ? (neg ? "out" : "in") : neg ? (many ? "none" : "not") : (many ? "any" : "is");
    return { field:f.key, op, values:names.map(name => ({ name })) };
  };
  const q = seq(); if (i < toks.length) throw new Error("a bracket closes that wasn't opened");
  // Look up the names (artists, albums) so they become real picks.
  const fix = async r => { if (isGroup(r)) { for (const x of r.rules) await fix(x); return; }
    const f = fields.find(x => x.key === r.field); if (!["artist", "list", "member"].includes(f.type)) return;
    for (const v of r.values){ if (v.id != null) continue; const hit = resolve ? await resolve(f, v.name, q) : null;
      if (!hit) throw new Error(`no ${f.type === "member" ? "album" : f.type === "artist" ? "artist" : "value"} called “${v.name}” was found for ${f.label}`); Object.assign(v, hit); } };
  await fix(q); return q;
}

window.Filter = { OPS, MULTI, compile, describe, print, parse, blank, ready, isGroup, fold };
})();

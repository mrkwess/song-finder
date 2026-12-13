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
OPS.duration = OPS.number;   // a number of seconds, typed and shown as m:ss
const NUMERIC = { number:1, duration:1 };
// "4:10" → 250 seconds; a plain number is minutes ("4.5" → 270). Shown back as m:ss.
const secs = v => { v = String(v ?? "").trim(); if (!v) return null; const m = v.match(/^(\d+):(\d{1,2})$/); if (m) return +m[1] * 60 + +m[2]; const n = parseFloat(v); return isFinite(n) && /^\d*\.?\d+$/.test(v) ? Math.round(n * 60) : null; };
const mss = s => { s = Math.round(+s); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"); };
const MULTI = { any:1, none:1 };
const fold = s => " " + String(s ?? "").normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().replace(/[’'`]/g, "").replace(/[^\p{L}\p{N}]+/gu, " ").trim() + " ";
const isGroup = r => r && Array.isArray(r.rules);
const blank = (fields, key) => { const f = fields.find(x => x.key === key) || fields[0]; return { field:f.key, op:OPS[f.type][0][0], values:f.type === "bool" ? [true] : [] }; };
const ready = (r, f) => f && (f.type === "bool" ? r.values.length === 1 : NUMERIC[f.type] ? (r.op === "between" ? r.values.length === 2 && r.values.every(v => v !== "" && !isNaN(v)) : r.values[0] !== "" && r.values[0] != null && !isNaN(r.values[0])) : r.values.length > 0 && r.values.some(v => v !== "" && v != null));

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
      case "number": case "duration": { const a = +v[0], b = +v[1], lo = Math.min(a, b), hi = Math.max(a, b);
        const t = { eq:x => x === a, ne:x => x !== a, lt:x => x < a, gt:x => x > a, between:x => x >= lo && x <= hi }[r.op];
        return row => { const x = f.get(row); return x != null && !isNaN(x) && t(x); }; }
      case "bool": { const want = r.op === "is" ? !!v[0] : !v[0]; return row => !!f.get(row) === want; }
      case "member": { if (!f.has) return null; const ids = v.map(x => x.id);   // a field with no prep: the page answers "is this row in it"
        return r.op === "in" ? row => ids.some(id => f.has(row, id)) : row => !ids.some(id => f.has(row, id)); }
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
    if (f.type === "duration") return `${f.label} ${op} ${r.op === "between" ? mss(v[0]) + " and " + mss(v[1]) : mss(v[0])}`;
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
    if (f.type === "duration"){ const n = { eq:mss(v[0]), ne:mss(v[0]), lt:"<" + mss(v[0]), gt:">" + mss(v[0]), between:mss(v[0]) + ".." + mss(v[1]) }[r.op]; return (r.op === "ne" ? "-" : "") + k + ":" + n; }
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
    if (f.type === "duration"){ const D = "(\\d+(?::\\d{1,2})?(?:\\.\\d+)?)", bad = () => new Error(`“${raw}” isn't a length for ${f.label} (use m:ss, like 4:10)`); let mm;
      if ((mm = raw.match(new RegExp("^" + D + "\\.\\." + D + "$")))){ const a = secs(mm[1]), b = secs(mm[2]); if (a == null || b == null) throw bad(); return { field:f.key, op:"between", values:[a, b] }; }
      if ((mm = raw.match(new RegExp("^([<>])" + D + "$")))){ const a = secs(mm[2]); if (a == null) throw bad(); return { field:f.key, op:mm[1] === "<" ? "lt" : "gt", values:[a] }; }
      const a = secs(raw); if (a == null) throw bad(); return { field:f.key, op:neg ? "ne" : "eq", values:[a] }; }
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

// How many rules are filled in: what a "Filter (3 rules)" button shows.
const count = (q, fields) => { const byKey = new Map(fields.map(f => [f.key, f])), n = r => isGroup(r) ? r.rules.reduce((a, x) => a + n(x), 0) : ready(r, byKey.get(r.field)) ? 1 : 0; return q ? n(q) : 0; };

/* ===== The rule-builder screen, for any page. =====
   Filter.mount(box, o) draws the builder into box and returns { paint, error(msg) }.
     o.fields               the page's fields (above).
     o.get() / o.set(q)     where the filter lives; set is called after every change, so the page can save it.
     o.onChange()           the filter changed: run it again.
     o.text                 { get(), set(on) }: remembers "Show as text" (off by default).
     o.find(f, text, q)     optional: suggestions for artist / list / member values → Promise<[{ id, name, note? }]>.
     o.resolve(f, name, q)  optional: a typed name → { id, name }.
   A list or member field can instead carry options() → [{ id, name, note? }]: the values that exist (keys found in the
   list, shows that exist). Up to 40 are shown as buttons to tap; more get a search box. o.find, when given, wins. */
function mount(box, o){
  const F = o.fields, field = k => F.find(x => x.key === k) || F[0];
  const h = (tag, cls, ...kids) => { const e = document.createElement(tag); if (cls) e.className = cls; for (const k of kids.flat()) if (k != null && k !== false) e.append(k); return e; };
  const btn = (t, cls, fn, label) => { const b = h("button", cls, t); b.type = "button"; if (label) b.setAttribute("aria-label", label); b.addEventListener("click", fn); return b; };
  const sel = (label, opts, val, onch, bold) => { const s = h("select", "fsel" + (bold ? " b" : "")); s.setAttribute("aria-label", label);
    for (const [v, t] of opts){ const x = h("option", "", t); x.value = v; s.append(x); } s.value = val; s.addEventListener("change", () => onch(s.value)); return s; };
  const xbtn = (label, fn) => btn("×", "fx", fn, label), link = (t, fn) => btn(t, "flink", fn);
  let err = "", read, errBox, textBox;
  const changed = redraw => { o.set(o.get()); o.onChange(); if (redraw) paint(); else paintRead(); };
  const paintRead = () => { if (!read) return; read.lastChild.textContent = describe(o.get(), F) + "."; errBox.textContent = err;
    if (textBox && document.activeElement !== textBox) textBox.value = print(o.get(), F); };
  // What a list or member value can be: the page's search, or the field's own options filtered by what's typed.
  const options = async (f, text) => { if (o.find) return o.find(f, text, o.get()); const all = f.options ? f.options() : [], w = fold(text).trim();
    return !w ? all : all.filter(x => fold(x.name).includes(" " + w) || fold(x.name).includes(w)).sort((a, b) => fold(b.name).startsWith(" " + w) - fold(a.name).startsWith(" " + w)); };
  const resolve = async (f, name, q) => { if (o.resolve) return o.resolve(f, name, q); const w = fold(name), all = f.options ? f.options() : [];
    const hit = all.find(x => fold(x.name) === w) || all.find(x => fold(x.name).startsWith(w.trimEnd())) || all.find(x => fold(x.name).includes(w.trim())); return hit ? { id:hit.id, name:hit.name } : null; };
  function paint(){
    const q = o.get(); box.replaceChildren(); textBox = null;
    read = h("div", "fread", h("small", "", "Reads as"), h("span", "")); box.append(read);
    if (o.top) box.append(o.top());
    box.append(h("div", "fline", "Match", sel("Match all or any", [["all", "all"], ["any", "any"]], q.match, v => { q.match = v; changed(true); }, true), "of these rules"));
    q.rules.forEach((r, k) => box.append(isGroup(r) ? groupBox(q, r, k) : ruleRow(r, q.rules, k)));
    const add = h("div", "fline"); add.style.gap = "18px";
    add.append(link("＋ Rule", () => { q.rules.push(blank(F, F[0].key)); changed(true); }), link("＋ Group", () => { q.rules.push({ match:"any", rules:[blank(F, F[0].key)] }); changed(true); }));
    if (q.rules.length) add.append(link("Clear all", () => { o.set({ match:"all", rules:[] }); o.onChange(); paint(); }));
    box.append(add);
    const tc = h("input"); tc.type = "checkbox"; tc.checked = !!(o.text && o.text.get()); tc.addEventListener("change", () => { o.text && o.text.set(tc.checked); paint(); });
    box.append(h("label", "fline ftoggle", tc, "Show as text"));
    if (tc.checked){ const t = textBox = h("input", "fin ftext"); t.setAttribute("aria-label", "Filter as text"); t.autocapitalize = "off"; t.spellcheck = false;
      t.placeholder = F.slice(0, 3).map(f => (f.short || f.key) + ":…").join(" ");
      const go = async () => { errBox.textContent = "Reading…"; try { const nq = await parse(t.value, F, resolve); err = ""; o.set(nq); t.blur(); o.onChange(); paint(); } catch (x){ errBox.textContent = "Couldn't use that: " + x.message + "."; } };
      t.addEventListener("keydown", e => { if (e.key === "Enter"){ e.preventDefault(); go(); } }); box.append(h("div", "fline", t, btn("Use", "", go))); }
    errBox = h("div", "ferr"); errBox.setAttribute("role", "status"); box.append(errBox);
    paintRead();
  }
  function groupBox(q, g, k){
    const sp = h("span"); sp.style.flex = "1";
    const box2 = h("div", "fgroup", h("div", "fline", "Group: match", sel("Group matches all or any", [["all", "all"], ["any", "any"]], g.match, v => { g.match = v; changed(true); }, true), "of", sp,
      xbtn("Remove this group", () => { q.rules.splice(k, 1); changed(true); })));
    g.rules.forEach((r, j) => box2.append(ruleRow(r, g.rules, j, () => { if (!g.rules.length) q.rules.splice(k, 1); })));
    box2.append(link("＋ Rule in this group", () => { g.rules.push(blank(F, F[0].key)); changed(true); })); return box2;
  }
  function ruleRow(r, arr, k, after){
    const f = field(r.field), val = h("div", "fline");
    const line = h("div", "fline", sel("Field", F.map(x => [x.key, x.label]), f.key, v => { arr[k] = blank(F, v); changed(true); }, true),
      sel("Match", OPS[f.type], r.op, v => { r.op = v; if (!MULTI[v] && ["artist", "list"].includes(f.type)) r.values = r.values.slice(0, 1); if (NUMERIC[f.type] && v !== "between") r.values = r.values.slice(0, 1); changed(true); }));
    const row = h("div", "frule", h("div", "", line, val), xbtn("Remove this rule", () => { arr.splice(k, 1); after && after(); changed(true); }));
    if (f.type === "bool") val.append(sel("Value", [["1", "Yes"], ["0", "No"]], r.values[0] ? "1" : "0", v => { r.values = [v === "1"]; changed(true); }));
    else if (f.type === "text"){ const t = h("input", "fin"); t.value = r.values[0] || ""; t.setAttribute("aria-label", f.label + " words"); t.addEventListener("input", () => { r.values = [t.value]; changed(false); }); val.append(t); }
    else if (NUMERIC[f.type]){ const dur = f.type === "duration";
      const box3 = (j, lab) => { const t = h("input", "fin"); t.style.flex = "0 1 110px"; t.setAttribute("aria-label", lab);
        if (dur){ t.inputMode = "decimal"; t.placeholder = "m:ss"; t.value = r.values[j] != null && r.values[j] !== "" ? mss(r.values[j]) : ""; t.addEventListener("input", () => { const x = secs(t.value); r.values[j] = x == null ? "" : x; changed(false); }); }
        else { t.type = "number"; t.inputMode = "numeric"; t.value = r.values[j] ?? ""; t.addEventListener("input", () => { r.values[j] = t.value === "" ? "" : +t.value; changed(false); }); }
        return t; };
      val.append(box3(0, f.label)); if (r.op === "between") val.append("and", box3(1, f.label + ", upper end")); }
    else pickBox(r, f, val);
    return row;
  }
  function pickBox(r, f, val){
    r.values.forEach((v, j) => val.append(h("span", "fchip", v.name, xbtn("Remove " + v.name, () => { r.values.splice(j, 1); changed(true); }))));
    const one = f.type !== "member" && !MULTI[r.op]; if (one && r.values.length) return;
    const take = v => { if (!r.values.some(x => x.id === v.id)) r.values.push({ id:v.id, name:v.name }); changed(true); };
    const left = list => list.filter(x => !r.values.some(v => v.id === x.id));
    if (!o.find && f.options && f.options().length <= 40){   // a short list: every value as a button
      const all = left(f.options()); if (!all.length && !r.values.length) val.append(h("span", "mut", "Nothing to pick yet: none of your songs has a " + f.label.toLowerCase() + "."));
      for (const x of all) val.append(btn(x.name, "fopt", () => take(x), (r.values.length ? "Also " : "") + x.name)); return; }
    const t = h("input", "fin"), sug = h("div", "fsug"); sug.hidden = true; t.placeholder = "Find " + f.label.toLowerCase() + "…"; t.setAttribute("aria-label", t.placeholder); t.autocapitalize = "off";
    let n = 0; t.addEventListener("input", async () => { const me = ++n, x = t.value.trim(); const items = x.length < 1 ? [] : left(await options(f, x)).slice(0, 8); if (me !== n) return;
      sug.replaceChildren(...items.map(it => { const b = h("button", "", it.name); b.type = "button"; if (it.note) b.append(h("small", "", it.note)); b.addEventListener("click", () => take(it)); return b; })); sug.hidden = !items.length; });
    val.append(t); val.after(sug);
  }
  paint();
  return { paint, error:msg => { err = msg || ""; paintRead(); } };
}

window.Filter = { OPS, MULTI, compile, describe, print, parse, blank, ready, isGroup, fold, count, mount, secs, mss };
})();

/* icons.js: the app's symbols, one drawing each (Dec 15 evening; Yes: navigate and act by symbol where a symbol is common,
   to declutter and to read in any language). A single widget like roller.js: no profiles.
   Precedent: what you see is the convention apps share (funnel = filter, up/down arrows = sort, ticked box = select,
   ▶ = start, a quote bubble = lyrics as in Apple Music, a music page = chart, headphones = recording,
   stopwatch = time it). How it's built:
   inline SVG, stroked in currentColor so an icon takes its button's colour and size (1em); no font, no network.
   Rule: an icon goes in only where a known precedent exists; otherwise the word stays.
   Drawings from Lucide v1.92.0 (https://lucide.dev), ISC licence:
   Copyright (c) 2026 Lucide Icons and Contributors. Permission to use, copy, modify, and/or distribute this software for
   any purpose with or without fee is hereby granted, provided that the above copyright notice and this permission notice
   appear in all copies. THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES.
   Use: Icons.el("filter") → an <svg> (aria-hidden; the button carries the aria-label). Icons.names lists them. */
(() => {
const P = {
  filter:'<path d="M10 20a1 1 0 0 0 .553.895l2 1A1 1 0 0 0 14 21v-7a2 2 0 0 1 .517-1.341L21.74 4.67A1 1 0 0 0 21 3H3a1 1 0 0 0-.742 1.67l7.225 7.989A2 2 0 0 1 10 14z"/>',
  sort:'<path d="m21 16-4 4-4-4"/> <path d="M17 20V4"/> <path d="m3 8 4-4 4 4"/> <path d="M7 4v16"/>',
  select:'<path d="M21 10.656V19a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h12.344"/> <path d="m9 11 3 3L22 4"/>',
  play:'<path d="M5 5a2 2 0 0 1 3.008-1.728l11.997 6.998a2 2 0 0 1 .003 3.458l-12 7A2 2 0 0 1 5 19z"/>',
  lyrics:'<path d="M14 14a2 2 0 0 0 2-2V8h-2"/> <path d="M22 17a2 2 0 0 1-2 2H6.828a2 2 0 0 0-1.414.586l-2.202 2.202A.71.71 0 0 1 2 21.286V5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2z"/> <path d="M8 14a2 2 0 0 0 2-2V8H8"/>',
  chart:'<path d="M11.65 22H18a2 2 0 0 0 2-2V8a2.4 2.4 0 0 0-.706-1.706l-3.588-3.588A2.4 2.4 0 0 0 14 2H6a2 2 0 0 0-2 2v10.35"/> <path d="M14 2v5a1 1 0 0 0 1 1h5"/> <path d="M8 20v-7l3 1.474"/> <circle cx="6" cy="20" r="2"/>',
  timer:'<line x1="10" x2="14" y1="2" y2="2"/> <line x1="12" x2="15" y1="14" y2="11"/> <circle cx="12" cy="14" r="8"/>',
  wave:'<path d="M2 13a2 2 0 0 0 2-2V7a2 2 0 0 1 4 0v13a2 2 0 0 0 4 0V4a2 2 0 0 1 4 0v13a2 2 0 0 0 4 0v-4a2 2 0 0 1 2-2"/>',
  metronome:'<path d="M9 3h6l3 18H6z"/> <path d="M12 16 17 6"/> <path d="M7.5 16h9"/>',   // our own drawing: the wooden pyramid with its arm
  gauge:'<path d="m12 14 4-4"/> <path d="M3.34 19a10 10 0 1 1 17.32 0"/>',
  levels:'<path d="M2 10v3"/> <path d="M6 6v11"/> <path d="M10 3v18"/> <path d="M14 8v7"/> <path d="M18 5v13"/> <path d="M22 10v3"/>',
  home:'<path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8"/> <path d="M3 10a2 2 0 0 1 .709-1.528l7-6a2 2 0 0 1 2.582 0l7 6A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
  search:'<path d="m21 21-4.34-4.34"/> <circle cx="11" cy="11" r="8"/>',
  recording:'<path d="M3 14h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-7a9 9 0 0 1 18 0v7a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3"/>'
};
const NS = "http://www.w3.org/2000/svg";
function el(name, o){ o = o || {}; if (!P[name]) throw new Error("icons.js: no icon " + name);
  const s = document.createElementNS(NS, "svg");
  for (const [k, v] of Object.entries({ viewBox:"0 0 24 24", width:"1em", height:"1em", fill:"none", stroke:"currentColor", "stroke-width":o.weight || 2,
    "stroke-linecap":"round", "stroke-linejoin":"round", "aria-hidden":"true", focusable:"false", class:"ico ico-" + name, "data-icon":name })) s.setAttribute(k, v);
  s.innerHTML = P[name]; s.style.verticalAlign = "-0.125em"; s.style.flex = "none"; return s; }
window.Icons = { el, names:Object.keys(P) };
})();

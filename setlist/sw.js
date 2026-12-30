// Keeps the set builder page on the device so it opens with no signal. Network first, so updates arrive when there is one.
// Its scope is this folder only: Finder at the site's root is not affected.
const C = "setbuilder-v103", V = C.split("-v")[1], FILES = ["./", "./index.html", "./manifest.json", ...["nofill", "watch", "filter", "gestures", "roller", "box", "layout", "icons", "tempo", "select", "tone", "takes", "rhythm", "clicks", "metronome", "mic", "listen", "rehearse", "showclick", "pitch", "tonegen", "tonescreen", "metroscreen", "spectrum", "tuner", "tunerscreen", "keyear", "meter", "meterscreen"].map(f => `../${f}.js?v=${V}`)];   // filter.js is shared with Finder
self.addEventListener("install", e => { e.waitUntil(caches.open(C).then(c => c.addAll(FILES)).then(() => self.skipWaiting())); });
self.addEventListener("activate", e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith("setbuilder-") && k !== C).map(k => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin) return;   // the sheet and other sites are never cached here
  // cache:"no-cache" asks the server every time whether the file changed (a cheap "not modified" when it didn't). A plain fetch
  // took the browser's own copy, which GitHub Pages lets it keep 10 minutes: after a push the page stayed old (Dec 14).
  e.respondWith(fetch(u.href, { cache:"no-cache", credentials:"same-origin" }).then(r => { if (r.ok) { const copy = r.clone(); caches.open(C).then(c => c.put(e.request, copy)); } return r; })
    .catch(() => caches.match(e.request, { ignoreSearch:true }).then(r => r || caches.match("./index.html"))));
});

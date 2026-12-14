// Keeps the set builder page on the device so it opens with no signal. Network first, so updates arrive when there is one.
// Its scope is this folder only: Song finder at the site's root is not affected.
const C = "setbuilder-v22", FILES = ["./", "./index.html", "./manifest.json", "../filter.js", "../gestures.js", "../roller.js", "../box.js", "../layout.js"];   // filter.js is shared with Song finder
self.addEventListener("install", e => { e.waitUntil(caches.open(C).then(c => c.addAll(FILES)).then(() => self.skipWaiting())); });
self.addEventListener("activate", e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith("setbuilder-") && k !== C).map(k => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin) return;   // the sheet and other sites are never cached here
  e.respondWith(fetch(e.request).then(r => { if (r.ok) { const copy = r.clone(); caches.open(C).then(c => c.put(e.request, copy)); } return r; })
    .catch(() => caches.match(e.request, { ignoreSearch:true }).then(r => r || caches.match("./index.html"))));
});

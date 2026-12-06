/* Offline cache for the standalone site. Pages: network first, so updates show up when online.
   Models and icons: cache first, since they rarely change. Bump VERSION to drop old caches. */
const VERSION = 'th-v4';
const CORE = ['./', 'index.html', 'app.webmanifest', 'icon-192.png', 'icon-512.png'];
const MODELS = ['arm-circles','bird-dog','cat-cow','chair-squat','dead-bug','glute-bridge','good-morning',
  'incline-pushup','knee-pushup','march','mountain-climber','plank','pushup','reverse-lunge','shadow-boxing',
  'shoulder-taps','side-plank','squat-thrust','squat','step-jack','superman','walkout','wall-sit'].map(s => 'glb/' + s + '.glb');

self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(CORE.concat(MODELS))).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== VERSION).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== location.origin) return;
  if (req.mode === 'navigate' || req.url.endsWith('.html') || req.url.endsWith('/')) {
    e.respondWith(fetch(req).then(r => { const c = r.clone(); caches.open(VERSION).then(x => x.put(req, c)); return r; })
      .catch(() => caches.match(req, {ignoreSearch: true}).then(r => r || caches.match('index.html'))));
    return;
  }
  e.respondWith(caches.match(req).then(r => r || fetch(req).then(res => {
    if (res.ok) { const c = res.clone(); caches.open(VERSION).then(x => x.put(req, c)); }
    return res;
  })));
});

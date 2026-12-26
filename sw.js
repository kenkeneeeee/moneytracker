const CACHE_NAME = 'money-tracker-pwa-v15';
const APP_SHELL = [
  './',
  './index.html',
  './manifest.json?v=2',
  './logo.png',
  './icon-192.png?v=2',
  './icon-512.png?v=2'
];

// Install: Cache core local app shell
self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(APP_SHELL))
  );
  self.skipWaiting();
});

// Activate: Clean up ALL outdated caches immediately
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

// Fetch: Bypass Firebase/Google APIs;
// Use Network-First for HTML, manifest.json, and prices.json so updates & icons never stay stale.
self.addEventListener('fetch', (event) => {
  const url = new URL(event.request.url);

  if (
    event.request.method !== 'GET' ||
    url.hostname.includes('googleapis.com') ||
    url.hostname.includes('firebaseio.com') ||
    url.hostname.includes('identitytoolkit') ||
    url.hostname.includes('open.er-api.com')
  ) {
    return;
  }

  const isFreshResource =
    url.pathname.endsWith('/prices.json') ||
    url.pathname.endsWith('/manifest.json') ||
    url.pathname.endsWith('/index.html') ||
    url.pathname.endsWith('/') ||
    event.request.mode === 'navigate';

  if (isFreshResource) {
    event.respondWith(
      fetch(event.request)
        .then((networkResponse) => {
          if (networkResponse && networkResponse.status === 200) {
            const clone = networkResponse.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(event.request, clone));
          }
          return networkResponse;
        })
        .catch(() => caches.match(event.request))
    );
    return;
  }

  event.respondWith(
    caches.match(event.request).then((cachedResponse) => {
      const fetchPromise = fetch(event.request)
        .then((networkResponse) => {
          if (networkResponse && networkResponse.status === 200) {
            const clone = networkResponse.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(event.request, clone));
          }
          return networkResponse;
        })
        .catch(() => cachedResponse);

      return cachedResponse || fetchPromise;
    })
  );
});

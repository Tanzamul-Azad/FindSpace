// Only an anonymous fallback and the wordmark. No page, RSC payload, photo or API
// response is ever cached. Bump the version when the fallback or its assets change.
const prefix = 'findspace-offline-';
const cacheId = prefix + 'v1';
const shell = ['/offline.html', '/icons/findspace.svg'];

self.addEventListener('install', (event) => {
  event.waitUntil(
    (async () => {
      const cache = await caches.open(cacheId);
      await cache.addAll(
        shell.map((path) => new Request(path, { credentials: 'omit', cache: 'reload' })),
      );
      await self.skipWaiting();
    })(),
  );
});
self.addEventListener('activate', (event) => {
  event.waitUntil(
    (async () => {
      const keys = await caches.keys();
      await Promise.all(
        keys
          .filter((key) => key.startsWith(prefix) && key !== cacheId)
          .map((key) => caches.delete(key)),
      );
      await self.clients.claim();
    })(),
  );
});
self.addEventListener('fetch', (event) => {
  const request = event.request;
  if (request.method !== 'GET') return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;
  if (
    request.mode === 'navigate' &&
    (url.pathname === '/' || /^\/(en|bn)(\/|$)/.test(url.pathname))
  ) {
    event.respondWith(
      fetch(request).catch(async () => {
        const fallback = await caches.match('/offline.html', { cacheName: cacheId });
        return fallback || Response.error();
      }),
    );
  } else if (shell.includes(url.pathname)) {
    event.respondWith(
      fetch(request).catch(
        async () => (await caches.match(url.pathname, { cacheName: cacheId })) || Response.error(),
      ),
    );
  }
});

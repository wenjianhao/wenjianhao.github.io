const CACHE_NAME = 'homepage-media-v1';
const MAX_ENTRIES = 40;

self.addEventListener('install', event => {
  event.waitUntil(self.skipWaiting());
});
self.addEventListener('activate', event => {
  event.waitUntil(self.clients.claim());
});

self.addEventListener('fetch', event => {
  const {request} = event;
  const url = new URL(request.url);
  if (request.method !== 'GET' || request.headers.has('range')
      || url.origin !== self.location.origin
      || !/^\/home-media\/[^/]+\.(gif|webp)$/.test(url.pathname)
      || !/^[a-f0-9]{12}$/.test(url.searchParams.get('v') || '')) return;

  const result = (async () => {
    let cache;
    try {
      cache = await caches.open(CACHE_NAME);
      const hit = await cache.match(request);
      if (hit) return {response: hit};
    } catch (_) {
      // Private browsing or storage restrictions must not prevent loading.
    }
    const response = await fetch(request);
    return {response, cache, copy: cache && response.status === 200 ? response.clone() : null};
  })();

  event.respondWith(result.then(({response}) => response));
  event.waitUntil(result.then(async ({cache, copy}) => {
    if (!copy) return;
    try {
      await cache.put(request, copy);
      // Content hashes prevent stale images; discard superseded versions.
      for (const key of await cache.keys()) {
        if (key.url !== request.url && new URL(key.url).pathname === url.pathname) {
          await cache.delete(key);
        }
      }
      const keys = await cache.keys();
      for (const key of keys.slice(0, Math.max(0, keys.length - MAX_ENTRIES))) {
        await cache.delete(key);
      }
    } catch (_) {
      // Quota failures leave the successfully loaded network response intact.
    }
  }).catch(() => {}));
});

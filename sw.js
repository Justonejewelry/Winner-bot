/* Chica Ching service worker — offline app shell, never stale HTML forever.
   HTML + discovery data: network-first (cache fallback offline).
   Assets/icons: cache-first. Everything else GET: stale-while-revalidate. */
const CACHE = 'winner-bot-os-v24';
const SHELL = [
  './',
  './index.html',
  './scripts/discovery-evidence.js',
  './assets/clearview/ching-today.jpg',
  './assets/clearview/ching-samples.jpg',
  './assets/clearview/ching-approval.jpg',
  './manifest.webmanifest',
  './assets/chica-ching-180.png',
  './assets/chica-ching-192.png',
  './assets/chica-map-green.svg',
  './assets/chica-ching-512.png',
  './assets/icon-192.svg',
  './assets/icon-512.svg',
  './assets/icon-maskable-512.svg',
  './assets/apple-touch-icon.svg',
  './assets/hero-treasure-chest.svg',
  './assets/hundred-dollar-frame.svg',
  './assets/vault-door.svg',
  './assets/treasure-map.svg',
  './assets/prize-presentation.svg',
  './assets/gold-bars.svg',
  './assets/trophy.svg',
  './assets/gemstones.svg',
  './assets/crown.svg',
  './assets/category-grants.svg',
  './assets/category-sweepstakes.svg',
  './assets/category-samples.svg',
  './assets/sprite-20oz.png',
  './assets/neilmed-sinus-rinse.jpg',
  './assets/kong-classic.jpg',
  './assets/category-testing.svg',
  './assets/category-benefits.svg',
  './assets/category-unclaimed.svg'
];

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE)
      .then(cache => cache.addAll(SHELL))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => k.startsWith('winner-bot-') && k !== CACHE).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', event => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  const isHtml = req.mode === 'navigate' || url.pathname.endsWith('/') || url.pathname.endsWith('/index.html');
  const isData = url.pathname.endsWith('/data/discoveries.json');

  if (isData) {
    // Label the actual transport; navigator.onLine cannot distinguish cached fallback.
    const label = (response, source) => {
      const headers = new Headers(response.headers);
      headers.set('X-Chica-Discovery-Source', source);
      return new Response(response.body, { status: response.status, statusText: response.statusText, headers });
    };
    event.respondWith(
      fetch(req).then(async res => {
        if (!res.ok) return res;
        // Complete the write before a client can close its last tab after refreshing.
        // A cache failure must not replace a successful response with an older snapshot.
        try {
          const cache = await caches.open(CACHE);
          await cache.put('./data/discoveries.json', res.clone());
        } catch { /* Network data is still usable when storage is unavailable. */ }
        return label(res, 'network');
      }, async () => {
        const cached = await caches.match('./data/discoveries.json', { ignoreSearch: true });
        return cached ? label(cached, 'cache') : Response.error();
      })
    );
    return;
  }

  if (isHtml) {
    // Network-first: fresh when online, cached shell when offline.
    event.respondWith(
      fetch(req)
        .then(res => {
          if (res.ok) { const copy = res.clone();
          event.waitUntil(caches.open(CACHE).then(cache => cache.put('./index.html', copy))); }
          return res;
        })
        .catch(() => caches.match('./index.html', { ignoreSearch: true }))
    );
    return;
  }

  if (url.pathname.includes('/assets/')) {
    // Cache-first for vault art and icons.
    event.respondWith(
      caches.match(req, { ignoreSearch: true }).then(hit => hit || fetch(req).then(res => {
        if (res.ok) { const copy = res.clone();
        caches.open(CACHE).then(cache => cache.put(req, copy)); }
        return res;
      }))
    );
    return;
  }

  // Stale-while-revalidate for the rest.
  event.respondWith(
    caches.match(req, { ignoreSearch: true }).then(hit => {
      const network = fetch(req).then(res => {
        const copy = res.clone();
        caches.open(CACHE).then(cache => cache.put(req, copy));
        return res;
      }).catch(() => hit);
      return hit || network;
    })
  );
});

/* Daily auto-run reminder (best-effort; browsers may throttle periodic sync).
   The worker cannot read localStorage, so this is a generic nudge; the app
   itself shows the exact due count and sends a precise notification on open. */
self.addEventListener('periodicsync', event => {
  if (event.tag === 'winner-auto-run') {
    event.waitUntil(self.registration.showNotification("Chica Ching: today's auto-run", {
      body: 'Your sweepstakes and sample reviews may be due. Tap to review them.',
      icon: 'assets/chica-ching-192.png',
      tag: 'winner-auto-run'
    }));
  }
});

self.addEventListener('notificationclick', event => {
  event.notification.close();
  event.waitUntil(
    self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(clients => {
      for (const client of clients) {
        if ('focus' in client) return client.focus();
      }
      return self.clients.openWindow('./');
    })
  );
});

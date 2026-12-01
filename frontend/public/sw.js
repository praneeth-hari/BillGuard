const SHELL_CACHE = "billguard-shell-v1";
const SHELL_URLS = ["/", "/index.html", "/manifest.webmanifest", "/icon.svg"];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(SHELL_CACHE).then((cache) => cache.addAll(SHELL_URLS))
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== SHELL_CACHE).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  const { request } = event;
  const url = new URL(request.url);

  // Never cache API responses or bill data.
  if (
    request.method !== "GET" ||
    url.pathname.startsWith("/bills") ||
    url.pathname.startsWith("/health") ||
    url.origin !== self.location.origin
  ) {
    return;
  }

  // App shell navigation / static assets only.
  event.respondWith(
    caches.match(request).then((cached) => cached || fetch(request))
  );
});

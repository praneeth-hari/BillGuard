const SHELL_CACHE = "billguard-shell-v2";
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

  // Pages and the shell files: network first, so a new deploy shows up at once.
  // The cached copy is only a fallback when the user is offline.
  const isShell = request.mode === "navigate" || SHELL_URLS.includes(url.pathname);
  if (isShell) {
    event.respondWith(
      fetch(request)
        .then((response) => {
          if (response.ok) {
            const copy = response.clone();
            caches.open(SHELL_CACHE).then((cache) => cache.put(request, copy));
          }
          return response;
        })
        .catch(() => caches.match(request).then((cached) => cached || caches.match("/index.html")))
    );
    return;
  }

  // Other static assets (hashed filenames): cache first.
  event.respondWith(
    caches.match(request).then((cached) => cached || fetch(request))
  );
});

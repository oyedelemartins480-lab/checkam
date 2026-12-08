// Minimal service worker: makes Checkam installable and shows an offline message.
// It never caches check results or anything a user pasted.
const OFFLINE_HTML = `<!doctype html><meta name=viewport content="width=device-width,initial-scale=1">
<title>Checkam is offline</title><body style="font-family:system-ui;padding:2rem;color:#14213d;background:#f6f7fb">
<h1>You're offline</h1><p>Checkam needs internet to check links. Until you're back online, don't open links you're unsure about, and never share your PIN, OTP or BVN.</p></body>`;

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));

self.addEventListener("fetch", (event) => {
  if (event.request.mode !== "navigate") return;
  event.respondWith(
    fetch(event.request).catch(() => new Response(OFFLINE_HTML, { headers: { "Content-Type": "text/html" } }))
  );
});

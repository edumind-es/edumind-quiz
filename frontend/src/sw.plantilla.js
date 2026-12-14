// Service worker de EDUmind Quiz (se genera al compilar: ver vite.config.js).
// Guarda en el navegador los ficheros de la app para que abra sin conexión.
// Nunca guarda datos: todo lo que empieza por /api va siempre a la red.
const VERSION = '__VERSION__';
const COPIA = `quiz-${VERSION}`;
const FICHEROS = __FICHEROS__;

self.addEventListener('install', (evento) => {
  evento.waitUntil(caches.open(COPIA).then((copia) => copia.addAll(FICHEROS)).then(() => self.skipWaiting()));
});

// Al activarse una versión nueva se borran las copias de las anteriores
self.addEventListener('activate', (evento) => {
  evento.waitUntil(
    caches.keys()
      .then((nombres) => Promise.all(nombres.filter((n) => n.startsWith('quiz-') && n !== COPIA).map((n) => caches.delete(n))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (evento) => {
  const peticion = evento.request;
  const url = new URL(peticion.url);
  if (peticion.method !== 'GET' || url.origin !== self.location.origin || url.pathname.startsWith('/api/')) return;

  // Páginas de la app: primero la red (para recibir versiones nuevas); sin red, la copia
  if (peticion.mode === 'navigate') {
    evento.respondWith(fetch(peticion).catch(() => caches.match('/', { cacheName: COPIA })));
    return;
  }
  // Ficheros de la app: primero la copia; si no está, la red
  evento.respondWith(caches.match(peticion, { cacheName: COPIA }).then((guardado) => guardado || fetch(peticion)));
});

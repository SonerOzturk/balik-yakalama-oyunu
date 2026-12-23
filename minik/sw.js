const prefix = 'minik-balikci-';
const cacheName = prefix + 'v10';
const files = [
  './gizlilik.html',
  './ayarlar.js',
  './icon-180.png',
  './icon-192.png',
  './icon-512.png',
  './index.html',
  './manifest.webmanifest',
  './models/fish_anchovy.glb',
  './models/fish_blue.glb',
  './models/fish_butterfly.glb',
  './models/fish_clown.glb',
  './models/fish_gold.glb',
  './models/fish_green.glb',
  './models/fish_king.glb',
  './models/fish_neon.glb',
  './models/fish_pink.glb',
  './models/fish_purple.glb',
  './models/fish_tuna.glb',
  './models/jellyfish.glb',
  './models/octopus.glb',
  './models/puffer.glb',
  './models/rod.glb',
  './models/shark.glb',
  './models/squid.glb',
  './models/starfish.glb',
  './models/swordfish.glb',
  './models/whale_shark.glb',
  './oyun-sesi.js',
  './sahne/akdeniz-koyu.webp',
  './sesler/cirpinma.mp3',
  './sesler/gol-muzigi.mp3',
  './sesler/irem-anchovy.mp3',
  './sesler/irem-basla.mp3',
  './sesler/irem-blue_tang.mp3',
  './sesler/irem-butterflyfish.mp3',
  './sesler/irem-cek.mp3',
  './sesler/irem-clownfish.mp3',
  './sesler/irem-emerald_trout.mp3',
  './sesler/irem-goldfish.mp3',
  './sesler/irem-gole.mp3',
  './sesler/irem-jellyfish.mp3',
  './sesler/irem-neon_tetra.mp3',
  './sesler/irem-octopus.mp3',
  './sesler/irem-pink_snapper.mp3',
  './sesler/irem-puffer.mp3',
  './sesler/irem-rainbow_king.mp3',
  './sesler/irem-royal_purple.mp3',
  './sesler/irem-shark.mp3',
  './sesler/irem-squid.mp3',
  './sesler/irem-starfish.mp3',
  './sesler/irem-swordfish.mp3',
  './sesler/irem-tebrik.mp3',
  './sesler/irem-tuna.mp3',
  './sesler/irem-whale_shark.mp3',
  './sesler/misina.mp3',
  './sesler/su.mp3',
  './style.css',
  './turnuva-sahne.js',
  './turnuva.css',
  './turnuva.js',
  './vendor/GLTFLoader.js',
  './vendor/confetti.browser.min.js',
  './vendor/game.css',
  './vendor/three.min.js',
];
self.addEventListener('install', event => {
  event.waitUntil(caches.open(cacheName).then(cache => cache.addAll(files)));
});
self.addEventListener('activate', event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k.startsWith(prefix) && k !== cacheName).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', event => {
  if (event.request.method !== 'GET' || !event.request.url.startsWith(self.registration.scope)) return;
  const url = new URL(event.request.url);
  const key = event.request.mode === 'navigate' ? (url.pathname.endsWith('/') ? './index.html' : url.pathname) : event.request;
  event.respondWith(caches.open(cacheName).then(async cache => (await cache.match(key)) || fetch(event.request)));
});

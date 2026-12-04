/* MBT — Panel inwestycji: service worker (wersja {{ version }}).
   Zasady:
   * cache'ujemy WYŁĄCZNIE statyczne pliki wyglądu (CSS, JS, ikony, logo, fonty z /static/),
   * strony panelu, dokumenty i modele zawsze idą z sieci — dane inwestora nie trafiają do pamięci urządzenia,
   * gdy brak sieci, zamiast strony panelu pokazujemy ekran „Brak połączenia”. */
'use strict';
var CACHE = 'mbt-panel-v{{ version }}';
var OFFLINE = '/static/inwestycje/offline.html?v={{ version }}';
var PRECACHE = [
  OFFLINE,
  '/static/inwestycje/panel.css?v={{ version }}',
  '/static/inwestycje/panel.js?v={{ version }}',
  '/static/inwestycje/viewer.js?v={{ version }}',
  '/static/inwestycje/app.js?v={{ version }}',
  '/static/inwestycje/icons/icon-192.png?v={{ version }}',
  '/static/img/mbt/logo-with-name-white.svg'
];
var STATIC_OK = /^\/static\/(inwestycje\/|fonts\/remixicon|img\/mbt\/logo|img\/inwestycje\/)/;

self.addEventListener('install', function (e) {
  e.waitUntil(caches.open(CACHE).then(function (c) { return c.addAll(PRECACHE); }).then(function () { return self.skipWaiting(); }));
});

self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (keys) {
    return Promise.all(keys.filter(function (k) { return k.indexOf('mbt-panel-') === 0 && k !== CACHE; })
      .map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});

self.addEventListener('fetch', function (e) {
  var req = e.request;
  if (req.method !== 'GET') return;
  var url = new URL(req.url);
  if (url.origin !== self.location.origin) return;          // fonty z CDN itp. — zwykła ścieżka przeglądarki

  // strony panelu: zawsze sieć, bez zapisywania; offline -> ekran informacyjny
  if (req.mode === 'navigate') {
    e.respondWith(fetch(req).catch(function () {
      return caches.match(OFFLINE).then(function (r) { return r || Response.error(); });
    }));
    return;
  }

  // statyczne pliki wyglądu: z pamięci od razu, w tle odświeżenie
  if (STATIC_OK.test(url.pathname)) {
    e.respondWith(caches.open(CACHE).then(function (c) {
      return c.match(req).then(function (hit) {
        var net = fetch(req).then(function (res) {
          if (res && res.ok && res.type === 'basic') c.put(req, res.clone());
          return res;
        }).catch(function () { return hit; });
        return hit || net;
      });
    }));
  }
  // wszystko inne (dokumenty, model.bin, model.usdz, CMS) — bez ingerencji
});

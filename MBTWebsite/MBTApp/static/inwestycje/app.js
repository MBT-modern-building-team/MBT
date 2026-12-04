/* MBT — Panel inwestycji jako aplikacja na ekranie głównym (PWA).
   * rejestruje service worker (/panel-inwestycji/sw.js),
   * na telefonie pokazuje kartę „Dodaj do ekranu głównego”:
     Android/Chrome — systemowe okno instalacji, iPhone/iPad — krótka instrukcja Safari. */
(function () {
  'use strict';
  var KEY = 'mbt-panel-install-dismissed';
  var standalone = window.matchMedia('(display-mode: standalone)').matches || window.navigator.standalone === true;
  document.documentElement.classList.toggle('pi-standalone', standalone);
  // aplikacja z ekranu głównego -> dłuższa sesja (30 dni), przeglądarka -> 1 dzień
  if (standalone) document.querySelectorAll('[data-app-flag]').forEach(function (i) { i.value = '1'; });

  var secure = location.protocol === 'https:' || location.hostname === 'localhost' || location.hostname === '127.0.0.1';
  if ('serviceWorker' in navigator && secure) {
    window.addEventListener('load', function () {
      navigator.serviceWorker.register('/panel-inwestycji/sw.js', { scope: '/panel-inwestycji/' }).catch(function () {});
    });
  }

  // strona przywrócona z pamięci przeglądarki (wstecz / stara karta) ma nieaktualny
  // token formularza — przeładuj, zanim ktoś spróbuje się zalogować albo wylogować
  window.addEventListener('pageshow', function (e) { if (e.persisted) location.reload(); });

  // powitanie zależne od pory dnia
  var g = document.querySelector('[data-greeting]');
  if (g) {
    var h = new Date().getHours();
    g.textContent = h < 5 ? 'Dobry wieczór' : h < 18 ? 'Dzień dobry' : 'Dobry wieczór';
  }

  if (standalone) return;
  var slots = document.querySelectorAll('.pi-install-slot');
  if (!slots.length) return;
  var dismissed = false;
  try { dismissed = localStorage.getItem(KEY) === '1'; } catch (e) {}
  if (dismissed) return;

  var ua = navigator.userAgent;
  var isIOS = !/Android/i.test(ua) && (/iPhone|iPad|iPod/.test(ua) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1));
  var isMobile = isIOS || /Android/i.test(ua) || window.matchMedia('(pointer: coarse)').matches;
  var deferred = null;

  function card() {
    var el = document.createElement('div');
    el.className = 'pi-install';
    el.innerHTML =
      '<img src="/static/inwestycje/icons/icon-192.png?v=11" alt="" width="52" height="52" class="pi-install__icon">' +
      '<div class="pi-install__txt"><strong>Panel jako aplikacja</strong>' +
      '<span>Dodaj do ekranu głównego i otwieraj jednym dotknięciem.</span></div>' +
      '<button type="button" class="pi-install__btn">Dodaj</button>' +
      '<button type="button" class="pi-install__x" aria-label="Nie teraz"><i class="ri-close-line"></i></button>';
    el.querySelector('.pi-install__x').addEventListener('click', function () {
      try { localStorage.setItem(KEY, '1'); } catch (e) {}
      document.querySelectorAll('.pi-install').forEach(function (n) { n.remove(); });
    });
    el.querySelector('.pi-install__btn').addEventListener('click', function () {
      if (deferred) {
        deferred.prompt();
        deferred.userChoice.then(function (c) {
          if (c && c.outcome === 'accepted') document.querySelectorAll('.pi-install').forEach(function (n) { n.remove(); });
          deferred = null;
        });
      } else {
        sheet();
      }
    });
    return el;
  }

  function sheet() {
    var s = document.createElement('div');
    s.className = 'pi-sheet';
    s.setAttribute('role', 'dialog');
    s.setAttribute('aria-modal', 'true');
    s.setAttribute('aria-label', 'Jak dodać panel do ekranu głównego');
    var steps = isIOS
      ? '<li><span>1</span><p>Dotknij <b><i class="ri-share-box-line"></i> Udostępnij</b> na pasku Safari.</p></li>' +
        '<li><span>2</span><p>Przewiń w dół i wybierz <b><i class="ri-add-box-line"></i> Do ekranu początkowego</b>.</p></li>' +
        '<li><span>3</span><p>Potwierdź przyciskiem <b>Dodaj</b>. Ikona MBT pojawi się na ekranie.</p></li>'
      : '<li><span>1</span><p>Otwórz menu przeglądarki <b><i class="ri-more-2-fill"></i></b>.</p></li>' +
        '<li><span>2</span><p>Wybierz <b><i class="ri-smartphone-line"></i> Zainstaluj aplikację</b> lub <b>Dodaj do ekranu głównego</b>.</p></li>' +
        '<li><span>3</span><p>Potwierdź. Ikona MBT pojawi się na ekranie.</p></li>';
    s.innerHTML =
      '<div class="pi-sheet__card">' +
      '<span class="pi-sheet__grab" aria-hidden="true"></span>' +
      '<div class="pi-sheet__head"><img src="/static/inwestycje/icons/icon-192.png?v=11" alt="" width="56" height="56">' +
      '<div><strong>MBT Inwestycje</strong><span>Panel na ekranie głównym</span></div></div>' +
      '<ol class="pi-sheet__steps">' + steps + '</ol>' +
      '<button type="button" class="pi-btn pi-btn--cta pi-btn--block" data-close>Rozumiem</button></div>';
    document.body.appendChild(s);
    document.body.classList.add('pi-noscroll');
    requestAnimationFrame(function () { s.classList.add('is-open'); });
    function close() {
      s.classList.remove('is-open');
      document.body.classList.remove('pi-noscroll');
      setTimeout(function () { s.remove(); }, 250);
    }
    s.addEventListener('click', function (e) { if (e.target === s || e.target.closest('[data-close]')) close(); });
  }

  function show() {
    if (document.querySelector('.pi-install')) return;
    slots.forEach(function (slot) { slot.appendChild(card()); });
  }

  window.addEventListener('beforeinstallprompt', function (e) {
    e.preventDefault();
    deferred = e;
    show();
  });
  window.addEventListener('appinstalled', function () {
    document.querySelectorAll('.pi-install').forEach(function (n) { n.remove(); });
  });
  if (isMobile) show();
})();

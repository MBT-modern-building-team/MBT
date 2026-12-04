/* MBT — Panel inwestycji: zakładki, wyszukiwanie dokumentów, AR, lightbox. */
(function () {
  'use strict';

  // ---- AR Quick Look (iPhone / iPad) ----
  var probe = document.createElement('a');
  var arOk = !!(probe.relList && probe.relList.supports && probe.relList.supports('ar'));
  document.querySelectorAll('.pi-ar-btn, .pi-quick__ar').forEach(function (b) { b.hidden = !arOk; });
  if (arOk && document.querySelector('.pi-quick__ar')) {
    document.querySelectorAll('.pi-quick__alt').forEach(function (b) { b.hidden = true; });
  }
  if (arOk) {
    document.querySelectorAll('.pi-ar-hint').forEach(function (h) {
      h.innerHTML = 'Dotknij <strong>„Zobacz w AR”</strong> i skieruj telefon na biurko — makieta stanie przed Tobą.';
    });
  }

  // ---- podświetlanie aktywnej zakładki ----
  var tabs = Array.prototype.slice.call(document.querySelectorAll('.pi-tabs a[href^="#"]'));
  var sections = tabs.map(function (a) { return document.querySelector(a.getAttribute('href')); });
  function onScroll() {
    var y = window.scrollY + 160, idx = -1;
    sections.forEach(function (s, i) { if (s && s.offsetTop <= y) idx = i; });
    tabs.forEach(function (a, i) { a.classList.toggle('is-active', i === idx); });
    if (idx >= 0 && window.innerWidth >= 820 && tabs[idx].parentNode.scrollWidth > tabs[idx].parentNode.clientWidth + 4) {
      var bar = tabs[idx].parentNode;
      var left = tabs[idx].offsetLeft - 16;
      if (Math.abs(bar.scrollLeft - left) > 40) bar.scrollTo({ left: left, behavior: 'smooth' });
    }
  }
  if (tabs.length) {
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }

  // ---- dokumenty: kategorie (chipy) + wyszukiwanie ----
  var search = document.querySelector('[data-doc-search]');
  var chips = Array.prototype.slice.call(document.querySelectorAll('[data-doc-cat]'));
  var cat = '';
  var norm = function (s) { return (s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, ''); };
  function filterDocs() {
    var q = search ? norm(search.value.trim()) : '', any = false;
    document.querySelectorAll('[data-doc-group]').forEach(function (g) {
      var vis = 0, catOk = !cat || g.getAttribute('data-doc-group') === cat;
      g.querySelectorAll('[data-doc]').forEach(function (li) {
        var ok = catOk && (!q || norm(li.getAttribute('data-doc')).indexOf(q) >= 0);
        li.hidden = !ok; if (ok) vis++;
      });
      g.hidden = vis === 0; if (vis) any = true;
    });
    var empty = document.querySelector('.pi-empty-search');
    if (empty) empty.hidden = any;
  }
  if (search) search.addEventListener('input', filterDocs);
  chips.forEach(function (c) {
    c.addEventListener('click', function () {
      cat = c.getAttribute('data-doc-cat');
      chips.forEach(function (x) { x.classList.toggle('is-active', x === c); });
      filterDocs();
    });
  });

  // ---- lightbox ----
  var lb = document.querySelector('.pi-lightbox');
  if (lb) {
    var img = lb.querySelector('img');
    document.addEventListener('click', function (e) {
      var a = e.target.closest('[data-lightbox]');
      if (!a) return;
      e.preventDefault();
      img.src = a.getAttribute('href');
      lb.hidden = false;
    });
    var close = function () { lb.hidden = true; img.removeAttribute('src'); };
    lb.addEventListener('click', function (e) { if (e.target === lb || e.target.closest('.pi-lightbox__close')) close(); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') close(); });
  }
})();

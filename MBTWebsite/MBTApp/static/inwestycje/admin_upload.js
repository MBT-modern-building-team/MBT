/* CMS MBT — wgrywanie plików inwestycji prosto do PRYWATNEGO magazynu R2.
   1) serwer daje podpisany link PUT (ważny godzinę, tylko dla pracownika MBT),
   2) przeglądarka wysyła plik bezpośrednio do bucketu (bez limitu 4,5 MB),
   3) pole „Plik” dostaje wpis „r2:<klucz>”, rozmiar i nazwa uzupełniają się same. */
(function () {
  'use strict';
  function csrf() {
    var i = document.querySelector('input[name=csrfmiddlewaretoken]');
    if (i) return i.value;
    var m = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
    return m ? decodeURIComponent(m[1]) : '';
  }
  function folder() {
    var m = location.pathname.match(/\/investment\/(\d+)\//);
    return m ? m[1] : 'nowa';
  }
  function sibling(input, field) {
    var name = input.name.replace(/file$|model_web$|model_usdz$/, field);
    return name !== input.name ? document.querySelector('[name="' + name + '"]') : null;
  }

  document.addEventListener('click', function (e) {
    var btn = e.target.closest('.pi-up-btn');
    if (!btn) return;
    e.preventDefault();
    btn.parentNode.querySelector('.pi-up-file').click();
  });

  document.addEventListener('change', function (e) {
    var fileInput = e.target.closest('.pi-up-file');
    if (!fileInput || !fileInput.files.length) return;
    var wrap = fileInput.parentNode;
    var text = wrap.querySelector('input[type=text]');
    var status = wrap.querySelector('.pi-up-status');
    var btn = wrap.querySelector('.pi-up-btn');
    var file = fileInput.files[0];
    var say = function (msg, err) { status.textContent = msg; status.style.color = err ? '#ED7121' : '#023E7C'; };
    btn.disabled = true;
    say('Przygotowuję…');

    var fd = new FormData();
    fd.append('filename', file.name);
    fd.append('content_type', file.type || '');
    fd.append('folder', folder());
    fetch('/panel-inwestycji/cms/wgraj/', { method: 'POST', body: fd, credentials: 'same-origin',
      headers: { 'X-CSRFToken': csrf() } })
      .then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); })
      .then(function (res) {
        if (!res.ok || !res.j.ok) throw new Error(res.j.error || 'Błąd serwera');
        return new Promise(function (resolve, reject) {
          var x = new XMLHttpRequest();
          x.open('PUT', res.j.upload_url, true);
          x.setRequestHeader('Content-Type', res.j.content_type);
          x.upload.onprogress = function (ev) {
            if (ev.lengthComputable) say('Wgrywam… ' + Math.round(ev.loaded / ev.total * 100) + '%');
          };
          x.onload = function () { x.status < 300 ? resolve(res.j) : reject(new Error('Magazyn odrzucił plik (kod ' + x.status + ')')); };
          x.onerror = function () { reject(new Error('Brak połączenia z magazynem (sprawdź CORS bucketu)')); };
          x.send(file);
        });
      })
      .then(function (j) {
        text.value = j.ref;
        var size = sibling(text, 'size_bytes');
        if (size) size.value = file.size;
        var title = sibling(text, 'title');
        if (title && !title.value) title.value = file.name.replace(/\.[^.]+$/, '').replace(/[_]+/g, ' ');
        say('Wgrano ✓ — zapisz formularz');
      })
      .catch(function (err) { say(err.message || 'Nie udało się wgrać pliku', true); })
      .then(function () { btn.disabled = false; fileInput.value = ''; });
  });
})();

/* MBT — Panel inwestycji: lekka przeglądarka modelu 3D (WebGL2, bez bibliotek).
 *
 * Format pliku .bin (export_ar_usdz.py → write_web_model):
 *   "MBT3" | uint32 długość nagłówka | nagłówek JSON | uint16[x,y,z] na wierzchołek
 * Nagłówek: {bbox:[[lo],[hi]], parts:[{color:[r,g,b] sRGB, opacity, emissive, count}]}
 *
 * Wydajność: model ładuje się dopiero, gdy sekcja jest blisko ekranu; klatka
 * rysuje się tylko przy zmianie (obrót, gest, animacja), a poza ekranem nic się nie liczy.
 */
(function () {
  'use strict';

  var root = document.querySelector('.pi-viewer[data-model]');
  if (!root || !root.getAttribute('data-model')) {
    if (root) { var l = root.querySelector('.pi-viewer__loading'); if (l) l.hidden = true; }
    return;
  }
  var canvas = root.querySelector('canvas');
  var loading = root.querySelector('.pi-viewer__loading');
  var progressTxt = root.querySelector('[data-progress]');
  var fallback = root.querySelector('.pi-viewer__fallback');

  function fail() { loading.hidden = true; fallback.hidden = false; canvas.hidden = true; }

  var gl = canvas.getContext('webgl2', { antialias: true, alpha: true, premultipliedAlpha: true, powerPreference: 'high-performance' });
  if (!gl) { fail(); return; }

  // ------------------------------------------------------------------ shadery
  var VS = '#version 300 es\n' +
    'in vec3 aPos; uniform vec3 uLo; uniform vec3 uSpan; uniform mat4 uMVP; out vec3 vPos;\n' +
    'void main(){ vPos = uLo + aPos * uSpan; gl_Position = uMVP * vec4(vPos, 1.0); }';
  var FS = '#version 300 es\nprecision highp float;\n' +
    'in vec3 vPos; uniform vec3 uColor; uniform float uOpacity; uniform float uEmissive; uniform vec3 uEye;\n' +
    'uniform vec3 uSun; out vec4 outColor;\n' +
    'void main(){\n' +
    '  vec3 n = normalize(cross(dFdx(vPos), dFdy(vPos)));\n' +
    '  vec3 v = normalize(uEye - vPos);\n' +
    '  if (dot(n, v) < 0.0) n = -n;\n' +
    '  vec3 base = pow(uColor, vec3(2.2));\n' +
    '  float sun = max(dot(n, uSun), 0.0);\n' +
    '  float sky = 0.5 + 0.5 * n.y;\n' +
    '  vec3 amb = mix(vec3(0.20, 0.21, 0.23), vec3(0.46, 0.50, 0.58), sky);\n' +
    '  vec3 lit = base * (amb + vec3(1.0, 0.97, 0.92) * sun * 0.95);\n' +
    '  float spec = pow(max(dot(reflect(-uSun, n), v), 0.0), 24.0) * 0.08;\n' +
    '  lit += spec;\n' +
    '  if (uEmissive > 0.5) lit = base * 1.15 + 0.15;\n' +
    '  vec3 c = pow(lit, vec3(1.0 / 2.2));\n' +
    '  outColor = vec4(c * uOpacity, uOpacity);\n' +
    '}';

  function shader(type, src) {
    var s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
    return s;
  }
  var prog;
  try {
    prog = gl.createProgram();
    gl.attachShader(prog, shader(gl.VERTEX_SHADER, VS));
    gl.attachShader(prog, shader(gl.FRAGMENT_SHADER, FS));
    gl.bindAttribLocation(prog, 0, 'aPos');
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
  } catch (e) { console.error(e); fail(); return; }
  var U = {};
  ['uLo', 'uSpan', 'uMVP', 'uColor', 'uOpacity', 'uEmissive', 'uEye', 'uSun'].forEach(function (n) { U[n] = gl.getUniformLocation(prog, n); });

  // ------------------------------------------------------------------ macierze
  function perspective(fovy, aspect, near, far) {
    var f = 1 / Math.tan(fovy / 2), nf = 1 / (near - far);
    return [f / aspect, 0, 0, 0, 0, f, 0, 0, 0, 0, (far + near) * nf, -1, 0, 0, 2 * far * near * nf, 0];
  }
  function lookAt(e, t) {
    var zx = e[0] - t[0], zy = e[1] - t[1], zz = e[2] - t[2], l = Math.hypot(zx, zy, zz);
    zx /= l; zy /= l; zz /= l;
    var xx = zz, xy = 0, xz = -zx; l = Math.hypot(xx, xy, xz) || 1; xx /= l; xz /= l;   // up = Y
    var yx = zy * xz - zz * xy, yy = zz * xx - zx * xz, yz = zx * xy - zy * xx;
    return [xx, yx, zx, 0, xy, yy, zy, 0, xz, yz, zz, 0,
      -(xx * e[0] + xy * e[1] + xz * e[2]), -(yx * e[0] + yy * e[1] + yz * e[2]), -(zx * e[0] + zy * e[1] + zz * e[2]), 1];
  }
  function mul(a, b) {
    var o = new Array(16);
    for (var c = 0; c < 4; c++) for (var r = 0; r < 4; r++) {
      o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3];
    }
    return o;
  }

  // ------------------------------------------------------------------ stan kamery
  var parts = [], lo, span, size = 1;
  var cam = { yaw: 0.6, pitch: 0.42, dist: 1, tx: 0, ty: 0, tz: 0 };
  var anim = null, autoRotate = true, dirty = true, visible = false, ready = false;
  var VIEWS;

  function setupViews(header) {
    lo = header.bbox[0]; var hi = header.bbox[1];
    span = [hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]];
    size = Math.max(span[0], span[2]);
    var cy = lo[1] + span[1] * 0.12;
    // Oś Z modelu (USD): +Z = front SW, -Z = doki NE; -X = otwarta ściana hali NW.
    VIEWS = {
      sw: { yaw: 0.42, pitch: 0.36, dist: size * 1.2, tx: 0, ty: cy, tz: 0 },
      ne: { yaw: Math.PI + 0.42, pitch: 0.36, dist: size * 1.2, tx: 0, ty: cy, tz: 0 },
      nw: { yaw: -Math.PI / 2 - 0.18, pitch: 0.2, dist: size * 0.5, tx: 0, ty: lo[1] + span[1] * 0.22, tz: -size * 0.09 },
      top: { yaw: 0.0, pitch: 1.45, dist: size * 1.75, tx: 0, ty: cy, tz: 0 }
    };
    Object.assign(cam, VIEWS.sw);
  }

  function goTo(name) {
    var t = VIEWS[name]; if (!t) return;
    var from = Object.assign({}, cam);
    var dy = ((t.yaw - from.yaw + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI;
    anim = { from: from, to: Object.assign({}, t, { yaw: from.yaw + dy }), t0: performance.now(), dur: 900 };
    autoRotate = name !== 'nw' && name !== 'top' ? autoRotate : false;
    syncRotateBtn();
    kick();
  }

  // ------------------------------------------------------------------ rysowanie
  var raf = 0, last = 0;
  function kick() { dirty = true; if (!raf && visible && ready) raf = requestAnimationFrame(frame); }

  function resize() {
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    var w = canvas.clientWidth, h = canvas.clientHeight;
    if (w * dpr > 2600) dpr = 2600 / w;
    var W = Math.max(1, Math.round(w * dpr)), H = Math.max(1, Math.round(h * dpr));
    if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; dirty = true; }
  }

  function ease(x) { return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; }

  function frame(now) {
    raf = 0;
    var dt = last ? Math.min(now - last, 50) : 16; last = now;
    var moving = false;
    if (anim) {
      var k = Math.min((now - anim.t0) / anim.dur, 1), e = ease(k);
      ['yaw', 'pitch', 'dist', 'tx', 'ty', 'tz'].forEach(function (p) { cam[p] = anim.from[p] + (anim.to[p] - anim.from[p]) * e; });
      if (k >= 1) anim = null; else moving = true;
      dirty = true;
    } else if (autoRotate && !dragging) {
      cam.yaw += dt * 0.00012; moving = true; dirty = true;
    }
    if (dirty) { draw(); dirty = false; }
    if ((moving || dirty) && visible) raf = requestAnimationFrame(frame); else last = 0;
  }

  function draw() {
    resize();
    gl.viewport(0, 0, canvas.width, canvas.height);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    var cp = Math.cos(cam.pitch);
    var eye = [cam.tx + cam.dist * cp * Math.sin(cam.yaw), cam.ty + cam.dist * Math.sin(cam.pitch), cam.tz + cam.dist * cp * Math.cos(cam.yaw)];
    var aspect = canvas.width / canvas.height;
    // wąski (pionowy) ekran: poszerzamy kąt widzenia, żeby makieta mieściła się w kadrze
    var fovy = aspect < 1 ? Math.min(1.2, 2 * Math.atan(Math.tan(0.31) / aspect)) : 0.62;
    var proj = perspective(fovy, aspect, cam.dist * 0.02, cam.dist * 12);
    var mvp = mul(proj, lookAt(eye, [cam.tx, cam.ty, cam.tz]));
    gl.useProgram(prog);
    gl.uniformMatrix4fv(U.uMVP, false, mvp);
    gl.uniform3fv(U.uLo, lo); gl.uniform3fv(U.uSpan, span); gl.uniform3fv(U.uEye, eye);
    var s = [0.45, 0.78, 0.43], sl = Math.hypot(s[0], s[1], s[2]);
    gl.uniform3f(U.uSun, s[0] / sl, s[1] / sl, s[2] / sl);
    gl.enable(gl.DEPTH_TEST);
    gl.disable(gl.CULL_FACE);
    for (var pass = 0; pass < 2; pass++) {
      if (pass === 1) { gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false); }
      for (var i = 0; i < parts.length; i++) {
        var p = parts[i];
        if ((p.opacity < 1) !== (pass === 1)) continue;
        gl.bindVertexArray(p.vao);
        gl.uniform3fv(U.uColor, p.color); gl.uniform1f(U.uOpacity, p.opacity); gl.uniform1f(U.uEmissive, p.emissive ? 1 : 0);
        gl.drawArrays(gl.TRIANGLES, 0, p.count);
      }
    }
    gl.disable(gl.BLEND); gl.depthMask(true); gl.bindVertexArray(null);
  }

  // ------------------------------------------------------------------ wczytanie
  function upload(buf) {
    var dv = new DataView(buf);
    if (String.fromCharCode(dv.getUint8(0), dv.getUint8(1), dv.getUint8(2), dv.getUint8(3)) !== 'MBT3') throw new Error('zły format');
    var hl = dv.getUint32(4, true);
    var header = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 8, hl)));
    var data = new Uint16Array(buf, 8 + hl);
    setupViews(header);
    var off = 0;
    header.parts.forEach(function (p) {
      var vao = gl.createVertexArray(); gl.bindVertexArray(vao);
      var vbo = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
      gl.bufferData(gl.ARRAY_BUFFER, data.subarray(off * 3, (off + p.count) * 3), gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0, 3, gl.UNSIGNED_SHORT, true, 0, 0);
      parts.push({ vao: vao, count: p.count, color: p.color, opacity: p.opacity, emissive: p.emissive });
      off += p.count;
    });
    gl.bindVertexArray(null);
  }

  function load() {
    fetch(root.getAttribute('data-model'), { credentials: 'same-origin' }).then(function (r) {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      var total = +r.headers.get('Content-Length') || 0;
      if (!r.body || !total) return r.arrayBuffer();
      var reader = r.body.getReader(), got = 0, chunks = [];
      return (function pump() {
        return reader.read().then(function (res) {
          if (res.done) {
            var out = new Uint8Array(got), o = 0;
            chunks.forEach(function (c) { out.set(c, o); o += c.length; });
            return out.buffer;
          }
          chunks.push(res.value); got += res.value.length;
          progressTxt.textContent = 'Wczytuję model… ' + Math.min(99, Math.round(got / total * 100)) + '%';
          return pump();
        });
      })();
    }).then(function (buf) {
      upload(buf);
      ready = true; loading.hidden = true;
      kick();
    }).catch(function (e) { console.error(e); fail(); });
  }

  // ------------------------------------------------------------------ widoczność
  var started = false;
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        visible = en.isIntersecting;
        if (visible && !started) { started = true; load(); }
        if (visible) kick();
      });
    }, { rootMargin: '300px 0px' }).observe(root);
  } else { visible = true; started = true; load(); }
  document.addEventListener('visibilitychange', function () { if (!document.hidden) kick(); });
  if ('ResizeObserver' in window) new ResizeObserver(function () { kick(); }).observe(canvas);
  else window.addEventListener('resize', kick);
  canvas.addEventListener('webglcontextlost', function (e) { e.preventDefault(); fail(); });

  // ------------------------------------------------------------------ sterowanie
  var pointers = new Map(), dragging = false, pinch0 = null;

  function stopAuto() { if (autoRotate) { autoRotate = false; syncRotateBtn(); } anim = null; }
  function clampCam() {
    cam.pitch = Math.max(0.04, Math.min(1.5, cam.pitch));
    cam.dist = Math.max(size * 0.08, Math.min(size * 3, cam.dist));
  }
  function pan(dx, dy) {
    var k = cam.dist * 0.0016;
    var rx = Math.cos(cam.yaw), rz = -Math.sin(cam.yaw);
    cam.tx -= dx * k * rx; cam.tz -= dx * k * rz;
    cam.ty += dy * k;
  }

  canvas.addEventListener('pointerdown', function (e) {
    canvas.setPointerCapture(e.pointerId);
    pointers.set(e.pointerId, { x: e.clientX, y: e.clientY, btn: e.button, shift: e.shiftKey });
    dragging = true; stopAuto(); clearViewBtns();
    if (pointers.size === 2) pinch0 = null;
  });
  canvas.addEventListener('pointermove', function (e) {
    var p = pointers.get(e.pointerId); if (!p) return;
    var dx = e.clientX - p.x, dy = e.clientY - p.y;
    p.x = e.clientX; p.y = e.clientY;
    if (pointers.size === 1) {
      if (p.btn === 2 || p.shift) pan(dx, dy);
      else { cam.yaw -= dx * 0.006; cam.pitch += dy * 0.005; }
    } else if (pointers.size === 2) {
      var pts = Array.from(pointers.values());
      var d = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y);
      var mx = (pts[0].x + pts[1].x) / 2, my = (pts[0].y + pts[1].y) / 2;
      if (pinch0) { cam.dist *= pinch0.d / d; pan(mx - pinch0.mx, my - pinch0.my); }
      pinch0 = { d: d, mx: mx, my: my };
    }
    clampCam(); kick();
  });
  function up(e) {
    pointers.delete(e.pointerId); pinch0 = null;
    if (!pointers.size) dragging = false;
  }
  canvas.addEventListener('pointerup', up);
  canvas.addEventListener('pointercancel', up);
  canvas.addEventListener('contextmenu', function (e) { e.preventDefault(); });
  canvas.addEventListener('wheel', function (e) {
    e.preventDefault(); stopAuto();
    cam.dist *= Math.exp(e.deltaY * (e.deltaMode ? 0.05 : 0.0012));
    clampCam(); kick();
  }, { passive: false });
  canvas.addEventListener('dblclick', function () { goTo('sw'); });

  // przyciski widoków i narzędzi
  var viewBtns = root.querySelectorAll('[data-view]');
  function clearViewBtns() { viewBtns.forEach(function (b) { b.classList.remove('is-active'); }); }
  viewBtns.forEach(function (b) {
    b.addEventListener('click', function () {
      if (!ready) return;
      clearViewBtns(); b.classList.add('is-active');
      goTo(b.getAttribute('data-view'));
    });
  });
  var rotBtn = root.querySelector('[data-action="rotate"]');
  function syncRotateBtn() { if (rotBtn) rotBtn.setAttribute('aria-pressed', autoRotate ? 'true' : 'false'); }
  if (rotBtn) rotBtn.addEventListener('click', function () { autoRotate = !autoRotate; syncRotateBtn(); kick(); });
  var fullBtn = root.querySelector('[data-action="full"]');
  if (fullBtn) fullBtn.addEventListener('click', function () {
    if (document.fullscreenElement) { document.exitFullscreen(); return; }
    if (root.requestFullscreen) { root.requestFullscreen().catch(function () { root.classList.toggle('is-full'); kick(); }); }
    else { root.classList.toggle('is-full'); document.body.classList.toggle('pi-noscroll'); kick(); }
  });
  document.addEventListener('fullscreenchange', kick);
})();

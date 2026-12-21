/* Σκηνή κύλισης — istoselides, δεξιότητα skini-kylisis. Χωρίς εξαρτήσεις.
 * Μοτίβα (στρώματα, διαδρομή, ταινία καρέ, χρονική αντιστοίχιση): προσαρμογή από scrolltide/ai-studio-skill,
 * MIT © 2026 Scrolltide (references/scrolltide/LICENSE). Μηχανή: δική μας — χωρίς Lenis, η κύλιση μένει του περιηγητή.
 *
 *   SkiniKylisis.skini(section, { grapse: function (p, section) {…}, telos: 0.6, diarkeia: 2600 })
 *
 * Υπολογιστής: p 0→1 με την κύλιση, με αδράνεια τ = 0,26 s (ΜΗ-73), γεωμετρία από μνήμης (ΜΗ-36).
 * Κινητό / αφή: χωρίς δέσιμο στην κύλιση (ΜΗ-35)· p 0→telos μία φορά με χρόνο, όταν φανεί η σκηνή.
 * Μειωμένη κίνηση: p = telos αμέσως. telos = το καρέ που διαβάζεται μόνο του. */
(function (W, D) {
  'use strict';
  var TAU = 0.26, REDUCED = W.matchMedia('(prefers-reduced-motion: reduce)');
  var DESK = W.matchMedia('(min-width: 1069px) and (hover: hover) and (pointer: fine)');
  var skines = [], vh = W.innerHeight, zitithike = false;

  function clamp(v, a, b) { return Math.min(b, Math.max(a, v)); }
  function range(v, a, b) { return clamp((v - a) / (b - a), 0, 1); }
  function lerp(a, b, t) { return a + (b - a) * t; }
  function easeOut(t) { return 1 - Math.pow(1 - t, 3); }
  function smooth(t) { return t * t * (3 - 2 * t); }

  function metra() {
    vh = W.innerHeight;
    var y = W.scrollY, i, r;
    for (i = 0; i < skines.length; i++) { r = skines[i].el.getBoundingClientRect(); skines[i].top = r.top + y; skines[i].h = r.height; }
  }
  function dose(s, p) { if (p !== s.last) { s.last = p; s.o.grapse(p, s.el); } }

  function kare(now) {
    zitithike = false;
    var y = W.scrollY, xana = false;
    skines.forEach(function (s) {
      if (s.mode !== 'kylisi') return;
      var stoxos = clamp((y - s.top) / Math.max(1, s.h - vh), 0, 1);
      var mesa = y + vh > s.top - vh * .3 && y < s.top + s.h + vh * .3;
      if (mesa !== s.mesa) { s.mesa = mesa; s.el.classList.toggle('sk-energi', mesa); }
      // Εκτός κάδρου: κατευθείαν στην τελική τιμή, μία εγγραφή, κανένα επιπλέον καρέ.
      if (!mesa) { s.cur = stoxos; s.t = 0; dose(s, stoxos); return; }
      var dt = s.t ? Math.min(.05, (now - s.t) / 1000) : 1 / 60;
      s.cur += (stoxos - s.cur) * (1 - Math.exp(-dt / TAU));
      if (Math.abs(stoxos - s.cur) < .0004) { s.cur = stoxos; s.t = 0; } else { s.t = now; xana = true; }
      dose(s, s.cur);
    });
    if (xana) zitise();
  }
  function zitise() { if (!zitithike) { zitithike = true; W.requestAnimationFrame(kare); } }

  function paixe(s) {
    var t0 = 0;
    (function vima(now) {
      if (s.mode !== 'xronos') return;
      t0 = t0 || now;
      var k = clamp((now - t0) / s.o.diarkeia, 0, 1);
      dose(s, s.o.telos * smooth(k));
      if (k < 1) W.requestAnimationFrame(vima); else s.paixtike = true;
    })(W.performance.now());
  }
  function mode(s) {
    var m = REDUCED.matches ? 'telos' : DESK.matches ? 'kylisi' : 'xronos';
    if (m === s.mode) return;
    s.mode = m; s.t = 0;
    s.el.classList.toggle('sk-kylisi', m === 'kylisi');
    if (m !== 'kylisi') s.el.classList.remove('sk-energi');
    if (s.io) { s.io.disconnect(); s.io = null; }
    if (m === 'telos' || (m === 'xronos' && (s.paixtike || !W.IntersectionObserver))) return dose(s, s.o.telos);
    if (m === 'xronos') {
      dose(s, 0);
      s.io = new W.IntersectionObserver(function (es) {
        if (es.some(function (e) { return e.isIntersecting; })) { s.io.disconnect(); s.io = null; paixe(s); }
      }, { threshold: s.o.katofli });
      s.io.observe(s.el.querySelector('.sk-pin') || s.el);
    }
  }
  function ola() { skines.forEach(mode); metra(); zitise(); }

  function skini(el, o) {
    if (!el || !o || typeof o.grapse !== 'function') return null;
    var s = { el: el, cur: 0, t: 0, last: -1, mode: '', mesa: null, top: 0, h: 0,
      o: { grapse: o.grapse, telos: o.telos == null ? 1 : o.telos, diarkeia: o.diarkeia || 2600, katofli: o.katofli || .35 } };
    skines.push(s); mode(s); metra(); zitise();
    return s;
  }

  /* Διαδρομή που σχεδιάζεται. Οι διαδρομές έχουν pathLength="1". Επιστρέφει γράψε(u) με u 0→πλήθος σκελών. */
  function diadromi(paths, dromeas) {
    paths = Array.prototype.slice.call(paths);
    var mikos = paths.map(function (p) { p.style.strokeDasharray = '1 1'; return p.getTotalLength(); });
    return function (u) {
      var energo = clamp(Math.floor(u), 0, paths.length - 1);
      paths.forEach(function (p, i) {
        var k = smooth(clamp(u - i, 0, 1));
        p.style.strokeDashoffset = String(1 - k);
        p.style.opacity = k > 0 ? '1' : '0';   // αλλιώς η στρογγυλή άκρη αφήνει τελεία
        if (i === energo && dromeas) {
          var pt = p.getPointAtLength(mikos[i] * k);
          dromeas.setAttribute('transform', 'translate(' + pt.x + ' ' + pt.y + ')');
        }
      });
      return energo;
    };
  }

  /* Πρόοδος → δευτερόλεπτα ταινίας, μονότονη κυβική (Fritsch–Carlson): παύσεις στις στιγμές, ποτέ προς τα πίσω. */
  function xronos(beats) {
    var n = beats.length, x = [], y = [], d = [], m = [], i, a, b, q, t;
    beats.forEach(function (z) { x.push(z[0]); y.push(z[1]); });
    for (i = 0; i < n - 1; i++) d.push((y[i + 1] - y[i]) / (x[i + 1] - x[i]));
    m[0] = d[0]; m[n - 1] = d[n - 2];
    for (i = 1; i < n - 1; i++) m[i] = d[i - 1] * d[i] <= 0 ? 0 : (d[i - 1] + d[i]) / 2;
    for (i = 0; i < n - 1; i++) {
      if (!d[i]) { m[i] = m[i + 1] = 0; continue; }
      a = m[i] / d[i]; b = m[i + 1] / d[i]; q = a * a + b * b;
      if (q > 9) { t = 3 / Math.sqrt(q); m[i] = t * a * d[i]; m[i + 1] = t * b * d[i]; }
    }
    return function (p) {
      var u = clamp(p, x[0], x[n - 1]), j = 0;
      while (j < n - 2 && u > x[j + 1]) j++;
      var h = x[j + 1] - x[j], s = (u - x[j]) / h, s2 = s * s, s3 = s2 * s;
      return (2 * s3 - 3 * s2 + 1) * y[j] + (s3 - 2 * s2 + s) * h * m[j] + (3 * s2 - 2 * s3) * y[j + 1] + (s3 - s2) * h * m[j + 1];
    };
  }

  /* Ταινία καρέ σε καμβά. o: { plithos, url(i), estiasi:[fx,fy] }. Φόρτωση μόνο όταν πλησιάζει η σκηνή,
   * αραιά → πυκνά, 6 παράλληλα. Επιστρέφει δείξε(i). Στο κινητό: στατική εικόνα, όχι ταινία. */
  function tainia(canvas, o) {
    var ctx = canvas.getContext('2d'), kare = [], n = o.plithos, twra = 0, seira = [], idi = {}, st, i;
    var f = o.estiasi || [.5, .5];
    function vale(k) { if (!idi[k]) { idi[k] = 1; seira.push(k); } }
    vale(0); for (st = 32; st >= 1; st /= 2) for (i = 0; i < n; i += st) vale(i); vale(n - 1);
    function kontino(k) { for (var d = 0; d < n; d++) { if (kare[k - d]) return kare[k - d]; if (kare[k + d]) return kare[k + d]; } return null; }
    function zografise() {
      var im = kontino(twra); if (!im) return;
      var w = canvas.width, h = canvas.height, s = Math.max(w / im.naturalWidth, h / im.naturalHeight), a = im.naturalWidth * s, b = im.naturalHeight * s;
      ctx.drawImage(im, clamp(w / 2 - f[0] * a, w - a, 0), clamp(h / 2 - f[1] * b, h - b, 0), a, b);
    }
    function megethos() { var r = Math.min(W.devicePixelRatio || 1, 2); canvas.width = Math.round(canvas.clientWidth * r); canvas.height = Math.round(canvas.clientHeight * r); zografise(); }
    function epomeno() {
      if (!seira.length) return;
      var k = seira.shift(), im = new Image(); im.decoding = 'async';
      im.onload = function () { kare[k] = im; if (kontino(twra) === im) zografise(); epomeno(); };
      im.onerror = epomeno; im.src = o.url(k);
    }
    megethos(); new W.ResizeObserver(megethos).observe(canvas);
    var io = new W.IntersectionObserver(function (es) {
      if (!es.some(function (e) { return e.isIntersecting; })) return;
      io.disconnect(); for (var z = 0; z < 6; z++) epomeno();
    }, { rootMargin: '100% 0px' });
    io.observe(canvas);
    return function (k) { k = clamp(Math.round(k), 0, n - 1); if (k !== twra) { twra = k; zografise(); } };
  }

  W.addEventListener('scroll', zitise, { passive: true });
  W.addEventListener('resize', ola); W.addEventListener('load', ola);
  [REDUCED, DESK].forEach(function (q) { if (q.addEventListener) q.addEventListener('change', ola); });
  if (W.ResizeObserver) new W.ResizeObserver(function () { metra(); zitise(); }).observe(D.body);

  W.SkiniKylisis = { skini: skini, diadromi: diadromi, xronos: xronos, tainia: tainia,
    range: range, lerp: lerp, clamp: clamp, easeOut: easeOut, smooth: smooth, isDesktop: function () { return DESK.matches && !REDUCED.matches; } };
})(window, document);

/* Αρχική: η κύλιση αλλάζει τα μαλλιά μπροστά στον επισκέπτη, σε τρεις πράξεις.
 * 0,00–0,04 ακίνητη πρώτη οθόνη · 0,04–0,15 το όνομα φεύγει γράμμα γράμμα, έρχεται το «Φως»
 * 0,13–0,29 balayage σε τούφες · 0,32–0,47 κουρτίνα χάλκινη (αλλαγή πράξης στο 0,395)
 * 0,48–0,62 χάλκινο · 0,65–0,79 κουρτίνα σκούρα (αλλαγή στο 0,72) · 0,80–0,93 fade · ως 1,00 στάση
 * Κινητό: κάθε μορφή αλλάζει μία φορά με χρόνο, όταν φανεί. Χωρίς WebGL2: ευθεία γραμμή και σβήσιμο. */
(function () {
  var K = window.SkiniKylisis, G = window.SkiniGL, S = document.getElementById('skini'); if (!K || !S) return;
  document.documentElement.classList.add('js-ok');
  var r = K.range, eo = K.easeOut, sm = K.smooth, q = function (e, s) { return e.querySelector(s); };
  function grammata(l) {
    var s = q(l, 'span'), t = s.textContent; l.textContent = '';
    return Array.from(t).map(function (x) { var g = document.createElement('span'); g.className = 'gr'; g.textContent = x; l.appendChild(g); return g; });
  }
  var P = [].map.call(S.querySelectorAll('.praxi'), function (e) {
    var l = q(e, '.lexi:not(.lexi-onoma)');
    return { e: e, m: q(e, '.morfi'), l: l, gr: grammata(l), z: q(e, '.lez'), a: q(e, '.w-prin'), ai: q(e, '.w-prin img'), b: q(e, '.w-meta'), bi: q(e, '.w-meta img'), g: q(e, '.grammi'), k: -1, gl: null };
  });
  var on = q(S, '.lexi-onoma'), onG = grammata(on), eis = q(S, '.eis'), kathara = true;
  var ku = K.isDesktop() && G ? G.kourtina(q(S, '.kourtina')) : null;
  // σκούρο · κύριο · λάμψη
  var XALKINO = [[.10, .03, .015], [.78, .27, .07], [1, .66, .30]], SKOURO = [[.035, .02, .012], [.30, .17, .085], [.93, .70, .34]];

  // όπου υπάρχουν μαλλιά στο κάδρο: x από, x έως, y έως, ένταση λάμψης
  var ZONES = [[.20, .82, .76, 1], [.23, .80, 1.0, 1], [.06, .97, .60, .55]];

  function y(e, v) { e.style.transform = 'translate3d(0,' + v.toFixed(3) + '%,0)'; }
  function allagi(p, k) {
    if (k === p.k) return; p.k = k;
    if (p.gl) p.gl(k); else { y(p.b, (k - 1) * 100); y(p.bi, (1 - k) * 100); y(p.a, k * 100); y(p.ai, -k * 100); }
    p.g.style.transform = 'translate3d(0,' + (k * p.m.clientHeight).toFixed(1) + 'px,0)';
    p.g.style.opacity = String(Math.min(r(k, .06, .14), 1 - r(k, .72, .86)));
  }
  // το WebGL αναλαμβάνει μόλις αποκωδικοποιηθούν οι δύο εικόνες· ως τότε φαίνεται το απλό HTML
  if (G && !matchMedia('(prefers-reduced-motion: reduce)').matches) P.forEach(function (p) {
    Promise.all([p.ai.decode(), p.bi.decode()]).then(function () {
      var c = document.createElement('canvas'); c.setAttribute('aria-hidden', 'true'); p.m.insertBefore(c, p.g); p.m.classList.add('gl');
      p.gl = G.morfi(c, p.ai, p.bi, ZONES[P.indexOf(p)]);
      if (!p.gl) { p.m.classList.remove('gl'); c.remove(); return; }
      c.addEventListener('webglcontextlost', function () { p.gl = null; var k = p.k; p.k = -1; allagi(p, Math.max(k, 0)); });
      var k = Math.max(p.k, 0); p.k = -1; allagi(p, k);
    }, function () {});
  });

  function op(e, v) { e.style.opacity = v >= 1 ? '1' : v.toFixed(3); e.style.visibility = v <= 0 ? 'hidden' : 'visible'; }
  function lexi(gr, mesa, exo) {
    var n = gr.length;
    gr.forEach(function (g, i) {
      var a = eo(r(mesa, i / n * .5, i / n * .5 + .5)), b = sm(r(exo, i / n * .45, i / n * .45 + .55));
      g.style.transform = 'translate3d(0,' + ((1 - a) * 34 - b * 40).toFixed(2) + '%,0)'; op(g, a * (1 - b));
    });
  }
  function praxi(p, fainetai, mesa, prox) {
    op(p.e, fainetai);
    p.m.style.transform = 'translate3d(-50%,' + ((1 - mesa) * 7).toFixed(3) + 'svh,0) scale(' + (1 + prox * .08).toFixed(4) + ')';
    p.l.style.transform = 'translate3d(' + K.lerp(3, -3, prox).toFixed(3) + 'vw,0,0)';
    lexi(p.gr, mesa, 0); op(p.z, eo(r(mesa, .45, 1)));
  }
  function kathari() {
    if (kathara) return; kathara = true;
    P.forEach(function (p) { [p.e, p.m, p.l, p.z].concat(p.gr).forEach(function (e) { e.removeAttribute('style'); }); p.l.style.setProperty('--l', p.l.dataset.l); p.m.style.transformOrigin = '50% 100%'; p.k = -1; allagi(p, 1); });
    onG.concat(eis).forEach(function (e) { e.style.opacity = e.style.visibility = e.style.transform = ''; });
    if (ku) ku(0);
  }
  P.forEach(function (p) {
    p.m.style.transformOrigin = '50% 100%';
    K.skini(p.m, { telos: 1, diarkeia: 3400, katofli: .62, grapse: function (k) { if (!S.classList.contains('sk-kylisi')) allagi(p, k); } });
  });
  K.skini(S, { telos: 1, grapse: function (t) {
    if (!S.classList.contains('sk-kylisi')) return kathari();
    kathara = false;
    var ex = r(t, .045, .095), gl = ku && ku.zei();
    op(eis, 1 - ex); eis.style.transform = 'translate3d(0,' + (-ex * 3).toFixed(3) + 'svh,0)';
    lexi(onG, 1, r(t, .04, .11));
    // με κουρτίνα η πράξη αλλάζει πίσω της, ακαριαία· χωρίς, σβήνει η μία μέσα στην άλλη
    var f2 = gl ? +(t >= .395) : sm(r(t, .36, .43)), f3 = gl ? +(t >= .72) : sm(r(t, .685, .755));
    praxi(P[0], 1 - f2, 1, r(t, 0, .42)); lexi(P[0].gr, r(t, .08, .15), 0); op(P[0].z, eo(r(t, .10, .15)));
    praxi(P[1], f2 * (1 - f3), r(t, .395, .49), r(t, .395, .75));
    praxi(P[2], f3, r(t, .72, .81), r(t, .72, 1));
    allagi(P[0], r(t, .12, .30)); allagi(P[1], r(t, .47, .63)); allagi(P[2], r(t, .79, .94));
    if (ku) { if (t < .56) ku(r(t, .32, .47), XALKINO); else ku(r(t, .65, .79), SKOURO); }
  } });
})();

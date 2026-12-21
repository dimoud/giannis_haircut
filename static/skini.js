/* Αρχική: η κύλιση αλλάζει τα μαλλιά μπροστά στον επισκέπτη, σε τρεις πράξεις.
 * Κανόνας: η λέξη δεν κρύβεται ποτέ πίσω από τη μορφή. Κάθε πράξη: λέξη μεγάλη και ολόκληρη (η μορφή δεν
 * έχει μπει) → η λέξη μικραίνει και πάει αριστερά → ανεβαίνει η μορφή → αλλάζει το χρώμα.
 * 0,00–0,10 το όνομα · 0,08–0,15 «Φως» · 0,145–0,235 άκρη/μορφή · 0,23–0,345 balayage · 0,36–0,48 κουρτίνα (αλλαγή 0,42)
 * 0,49–0,60 άκρη/μορφή · 0,59–0,69 χάλκινο · 0,70–0,81 κουρτίνα (αλλαγή 0,755) · 0,82–0,91 άκρη/μορφή · 0,90–0,985 fade
 * Κινητό: λέξη πάνω, μορφή από κάτω· αλλάζει μία φορά με χρόνο. Χωρίς WebGL2: ευθεία γραμμή και σβήσιμο. */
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

  var KORYFI = [.085, .03, .06];   // κορυφή κεφαλιού ως ποσοστό του ύψους της εικόνας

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
  /* Γεωμετρία από μνήμης: πού καταλήγει η μικρή λέξη (αριστερά από τα μαλλιά) και πόσο χαμηλά περιμένει η μορφή. */
  var geo = '', teleytaio = 0;
  function metra() {
    var vw = innerWidth, vh = innerHeight, kl = vw + 'x' + vh; if (kl === geo) return; geo = kl;
    P.forEach(function (p, i) {
      var em = parseFloat(getComputedStyle(p.l).fontSize), a = p.gr[0], z = p.gr[p.gr.length - 1];
      var x0 = p.l.offsetLeft + a.offsetLeft + .16 * em, w = z.offsetLeft + z.offsetWidth - a.offsetLeft - .32 * em;
      var mw = p.m.offsetWidth, mh = p.m.offsetHeight, L = q(p.z, '.a').offsetLeft;
      var xoros = vw / 2 - (.5 - ZONES[i][0]) * mw * 1.08 - L - Math.max(20, vw * .016);
      p.sc = Math.min(.62, xoros / w); p.tx = L - p.sc * x0;
      p.ty = vh * .37 - p.l.offsetTop - p.sc * .62 * em;
      // κορυφή κεφαλιού ακριβώς κάτω από τη μεγάλη λέξη
      var kato = i ? p.l.offsetTop + 1.19 * em : Math.max(p.l.offsetTop + 1.19 * em, on.offsetTop + 1.19 * parseFloat(getComputedStyle(on).fontSize));
      // πρώτη οθόνη: το κεφάλι φαίνεται κάτω από το όνομα· στις άλλες πράξεις η μορφή περιμένει εκτός οθόνης, η λέξη στέκει μόνη στο κέντρο
      p.pe = i ? mh * 1.02 : Math.max(0, kato - (vh - mh + KORYFI[i] * mh));
      p.y0 = i ? vh * .53 - p.l.offsetTop - .62 * em : 0;
    });
  }
  // s: 0 = λέξη μεγάλη στο κέντρο, μορφή χαμηλά · 1 = λέξη μικρή αριστερά, μορφή στη θέση της
  function praxi(p, fainetai, mpainei, s, prox) {
    op(p.e, fainetai);
    var a = sm(r(s, 0, .55)), b = eo(r(s, .5, 1));
    p.m.style.transform = 'translate3d(-50%,' + ((1 - b) * p.pe).toFixed(1) + 'px,0) scale(' + (1 + prox * .08).toFixed(4) + ')';
    p.l.style.transform = 'translate3d(' + (a * p.tx).toFixed(1) + 'px,' + K.lerp(p.y0, p.ty, a).toFixed(1) + 'px,0) scale(' + K.lerp(1, p.sc, a).toFixed(4) + ')';
    lexi(p.gr, mpainei, 0); op(p.z, eo(r(s, .75, 1)));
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
  function grapse(t) {
    teleytaio = t;
    if (!S.classList.contains('sk-kylisi')) { geo = ''; return kathari(); }
    kathara = false; metra();
    var ex = r(t, .04, .09), gl = ku && ku.zei();
    op(eis, 1 - ex); eis.style.transform = 'translate3d(0,' + (-ex * 3).toFixed(3) + 'svh,0)';
    lexi(onG, 1, r(t, .035, .10));
    // με κουρτίνα η πράξη αλλάζει πίσω της, ακαριαία· χωρίς, σβήνει η μία μέσα στην άλλη
    var f2 = gl ? +(t >= .42) : sm(r(t, .385, .455)), f3 = gl ? +(t >= .755) : sm(r(t, .72, .79));
    praxi(P[0], 1 - f2, r(t, .08, .14), r(t, .145, .235), r(t, .19, .46));
    praxi(P[1], f2 * (1 - f3), r(t, .42, .48), r(t, .49, .60), r(t, .545, .79));
    praxi(P[2], f3, r(t, .755, .815), r(t, .82, .91), r(t, .865, 1));
    allagi(P[0], r(t, .23, .345)); allagi(P[1], r(t, .59, .69)); allagi(P[2], r(t, .90, .985));
    if (ku) { if (t < .6) ku(r(t, .36, .48), XALKINO); else ku(r(t, .70, .81), SKOURO); }
  }
  K.skini(S, { telos: 1, grapse: grapse });
  function xana() { geo = ''; requestAnimationFrame(function () { grapse(teleytaio); }); }
  addEventListener('resize', xana); if (document.fonts && document.fonts.ready) document.fonts.ready.then(xana);
})();

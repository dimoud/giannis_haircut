/* karouzel.js — κινείται μόνο του και σύρεται με δάχτυλο ή ποντίκι (nakou, 12/2026).
   Κλήση: Karouzel(στοιχείο .kar, { roi: 34, dir: 1, vima: 4000 }, 'ετικέτα για αναγνώστες')
   roi = συνεχής κύλιση σε px/s, ατέλειωτη λούπα (οι κάρτες αντιγράφονται πριν και μετά) · dir = 1 προς τα αριστερά, -1 προς τα δεξιά · μόνο vima = μία κάρτα κάθε τόσα ms */
window.Karouzel = (function () {
    'use strict';
    var reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var kar = function (t, how, label) {
        if (!t || t.children.length < 2) return;
        t.tabIndex = 0; t.setAttribute('aria-label', label); if (t.tagName !== 'UL') t.setAttribute('role', 'group');
        /* how.roi = συνεχής αργή κύλιση (px/s) σε ατέλειωτη λούπα, how.dir = φορά (1 προς τα αριστερά, -1 προς τα δεξιά) · how.vima = μία κάρτα κάθε τόσα ms.
           Γράφουμε εμείς το scrollLeft: το scrollTo({behavior:'smooth'}) με scroll-snap δεν κινείται σε όλα τα κινητά.
           Με «Μείωση κίνησης» οι κάρτες αλλάζουν χωρίς ολίσθηση. */
        var roi = reduced ? 0 : how.roi || 0, vima = how.vima || 5000;
        var step = 1, max = 0, W = 0, dir = how.dir || 1, pos = 0, last = 0, raf = 0, timer = 0, seen = false, held = false, over = false, x0 = null, s0 = 0, moved = false;
        /* λούπα: οι κάρτες επαναλαμβάνονται πριν και μετά τις αρχικές και η θέση γυρίζει κατά ένα πλήρες σετ (W), χωρίς να φαίνεται */
        var N = t.children.length, set = [].slice.call(t.children);
        var copy = function (before) {
            var f = document.createDocumentFragment();
            set.forEach(function (c) {
                var k = c.cloneNode(true); k.setAttribute('aria-hidden', 'true');
                k.querySelectorAll('a').forEach(function (a) { a.tabIndex = -1; }); f.appendChild(k);
            });
            t.insertBefore(f, before ? t.firstChild : null);
        };
        if (roi) { t.classList.add('kar-roi'); copy(true); copy(false); }
        var wrap = function () {
            if (!W) return 0;
            var a = t.scrollLeft, d = a < W * 0.5 ? W : a >= W * 1.5 ? -W : 0;
            if (d) { t.scrollLeft = a + d; pos += d; s0 += d; }
            return d;
        };
        var size = function () {
            step = t.children[1].offsetLeft - t.children[0].offsetLeft || 1;
            if (roi) {
                var w = t.children[N].offsetLeft - t.children[0].offsetLeft; if (!w) return;
                while (t.children.length * w / N < w * 1.5 + t.clientWidth) copy(false);
                if (w !== W) { var q = W ? t.scrollLeft / W : 1 + step * 0.4 / w; W = w; pos = t.scrollLeft = q * w; }
            }
            max = t.scrollWidth - t.clientWidth;
        };
        var halt = function () { cancelAnimationFrame(raf); raf = 0; clearTimeout(timer); t.classList.remove('kar-go'); };
        var free = function () { return seen && !held && !over && !document.hidden && max > 8; };
        var drift = function (now) {
            var dt = Math.min(50, now - last); last = now; pos += dir * roi * dt / 1000;
            if (pos >= W * 1.5) pos -= W; else if (pos < W * 0.5) pos += W;
            t.scrollLeft = pos; raf = requestAnimationFrame(drift);
        };
        var next = function () {
            var a = t.scrollLeft; if (a >= max - 4) dir = -1; else if (a < 4) dir = 1;
            var b = Math.max(0, Math.min(max, (Math.round(a / step) + dir) * step)), t0 = performance.now();
            if (reduced) { t.scrollLeft = b; return run(vima); }
            t.classList.add('kar-go');
            (function f(now) {
                var p = Math.max(0, Math.min(1, (now - t0) / 700)), e = p < .5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2;
                t.scrollLeft = a + (b - a) * e;
                if (p < 1) raf = requestAnimationFrame(f); else { raf = 0; t.classList.remove('kar-go'); run(vima); }
            })(t0);
        };
        var run = function (ms) {
            halt(); if (!free()) return;
            timer = setTimeout(function () {
                if (!free()) return;
                if (roi) { pos = t.scrollLeft; last = performance.now(); raf = requestAnimationFrame(drift); } else next();
            }, ms);
        };
        /* ο επισκέπτης έχει πάντα προτεραιότητα: σταματά στο άγγιγμα, συνεχίζει 2,5″ αφού ηρεμήσει */
        t.addEventListener('touchstart', function () { held = true; halt(); }, { passive: true });
        ['touchend', 'touchcancel'].forEach(function (e) { t.addEventListener(e, function () { held = false; run(2500); }, { passive: true }); });
        ['wheel', 'keydown'].forEach(function (e) { t.addEventListener(e, function () { run(2500); }, { passive: true }); });
        t.addEventListener('scroll', function () { if (roi && !raf) wrap(); if (!raf && !held) run(Math.max(2500, roi ? 0 : vima)); }, { passive: true });
        t.addEventListener('pointerenter', function (e) { if (e.pointerType === 'mouse') { over = true; halt(); } });
        t.addEventListener('pointerleave', function (e) { if (e.pointerType === 'mouse') { over = false; run(600); } });
        t.addEventListener('focusin', function () { if (t.querySelector(':focus-visible') || t.matches(':focus-visible')) { over = true; halt(); } });
        t.addEventListener('focusout', function () { over = false; run(1500); });
        /* με το ποντίκι: κράτα και σύρε */
        t.addEventListener('pointerdown', function (e) { if (e.pointerType === 'mouse' && e.button === 0) { x0 = e.clientX; s0 = t.scrollLeft; moved = false; } });
        window.addEventListener('pointermove', function (e) {
            if (x0 === null) return;
            if (!moved && Math.abs(e.clientX - x0) < 6) return;
            moved = true; t.classList.add('syrsimo'); t.scrollLeft = s0 - (e.clientX - x0);
        }, { passive: true });
        window.addEventListener('pointerup', function () { if (x0 === null) return; x0 = null; t.classList.remove('syrsimo'); });
        t.addEventListener('click', function (e) { if (moved) { e.preventDefault(); e.stopPropagation(); moved = false; } }, true);
        t.addEventListener('dragstart', function (e) { e.preventDefault(); });
        if ('ResizeObserver' in window) new ResizeObserver(size).observe(t); size(); window.addEventListener('load', size);
        var io = new IntersectionObserver(function (es) { seen = es[es.length - 1].isIntersecting; if (seen) run(roi ? 300 : vima / 2); else halt(); }, { threshold: 0.15 }); io.observe(t);
        document.addEventListener('visibilitychange', function () { run(600); });
    };
    return kar;
})();

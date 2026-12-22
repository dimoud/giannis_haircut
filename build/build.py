#!/usr/bin/env python3
"""Γεννήτρια στατικού ιστότοπου «Κομμωτήριο Γιάννης».

    python3 build/build.py                      # → _site/  (τοπικά, βάση "/")
    python3 build/build.py --base /giannis_haircut --tomeas https://expertease.eu/giannis_haircut
    python3 build/build.py --dedomena _dedomena  # περιεχόμενο από τον Πίνακα (Φύλλο), αλλιώς periexomeno/

Μία πηγή για κεφαλίδα/μενού/υποσέλιδο (kelyfos). Όλες οι σελίδες είναι στατικές· μόνο η /kratisi/ μιλά με το API.
"""
import argparse, html, json, re, shutil, sys, unicodedata
from datetime import date
from pathlib import Path

RIZA = Path(__file__).resolve().parent.parent
E = html.escape

# ───────────────────────── βοηθητικά ─────────────────────────

def slugify(s):
    tr = {'α':'a','β':'v','γ':'g','δ':'d','ε':'e','ζ':'z','η':'i','θ':'th','ι':'i','κ':'k','λ':'l','μ':'m','ν':'n',
          'ξ':'x','ο':'o','π':'p','ρ':'r','σ':'s','ς':'s','τ':'t','υ':'y','φ':'f','χ':'x','ψ':'ps','ω':'o'}
    s = unicodedata.normalize('NFD', s.lower())
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    s = ''.join(tr.get(c, c) for c in s)
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')[:60]

def lepta(tm):
    return sum(int(x.strip()[1:]) for x in tm.split(',') if x.strip())

def diarkeia_keimeno(tm, c=None):
    m = lepta(tm)
    en = c is not None and c.lang == 'en'
    if m < 60:
        return f'{m} min' if en else f'{m}΄'
    h, r = divmod(m, 60)
    if en:
        return f'{h} h' + (f' {r} min' if r else '')
    return (f'{h} ώρα' if h == 1 else f'{h} ώρες') + (f' {r}΄' if r else '')

class Ctx:
    pass

def t(c, el, en):
    return en if c.lang == 'en' else el

def L(c, o, k):
    """πεδίο στη γλώσσα της σελίδας (κλειδί_en στα αγγλικά, αλλιώς το ελληνικό)"""
    if c.lang == 'en' and o.get(k + '_en') not in (None, '', []):
        return o[k + '_en']
    return o.get(k)

# ───────────────────────── κέλυφος ─────────────────────────

def MENU(c):
    return [
        ('ypiresies', t(c, 'Υπηρεσίες', 'Services'), '/ypiresies/'),
        ('douleies', t(c, 'Δουλειές μας', 'Our work'), '/douleies/'),
        ('omada', t(c, 'Ομάδα', 'Team'), '/omada/'),
        ('epikoinonia', t(c, 'Επικοινωνία', 'Contact'), '/epikoinonia/'),
    ]

def u(c, path):
    """διαδρομή με τη βάση (GitHub Pages σε υποφάκελο ή δικός τομέας) και τη γλώσσα"""
    if path.startswith(('http', '#', 'tel:', 'mailto:')):
        return path
    if path.startswith(('/static/', '/meson/')):
        return c.base + path
    return c.base + ('/en' if c.lang == 'en' else '') + path

def u_glossa(c, path, lang):
    if path == '/404.html':
        path = '/'
    return c.base + ('/en' if lang == 'en' else '') + path

def apolyto(c, path, lang=None):
    lang = lang or c.lang
    return c.tomeas + ('/en' if lang == 'en' else '') + path

def eikona(c, onoma, alt, cls='', sizes='(max-width: 734px) 92vw, 46vw', lazy=True, vt=None, ratio=(4, 5)):
    w, h = ratio[0] * 400, ratio[1] * 400
    src = u(c, f'/meson/eikones/{onoma}-800.webp')
    srcset = f"{u(c, f'/meson/eikones/{onoma}-800.webp')} 800w, {u(c, f'/meson/eikones/{onoma}-1600.webp')} 1600w"
    st = f' style="view-transition-name:{vt}"' if vt else ''
    fort = 'loading="lazy" ' if lazy else 'fetchpriority="high" '
    return (f'<img class="{cls}" src="{src}" srcset="{srcset}" sizes="{sizes}" width="{w}" height="{h}" '
            f'alt="{E(alt)}" {fort}decoding="async"{st}>')

def orario_html(c):
    return ''.join(f'<li><span>{E(L(c, o, "onoma"))}</span><span>{t(c, "Κλειστά", "Closed") if o.get("kleisto") else o["apo"] + "–" + o["eos"]}</span></li>'
                   for o in c.r['orario'])

def orario_synoptiko(c):
    """[('Τρίτη–Παρασκευή', '09:00–21:00'), ('Σάββατο', '09:00–17:00'), ('Κυριακή–Δευτέρα', 'Κλειστά')]"""
    o = c.r['orario']; wres = lambda x: t(c, 'Κλειστά', 'Closed') if x.get('kleisto') else x['apo'] + '–' + x['eos']
    arxi = next((i for i in range(len(o)) if wres(o[i]) != wres(o[i - 1])), 0)   # κυκλικά: Κυριακή–Δευτέρα μαζί
    o = o[arxi:] + o[:arxi]; om = []
    for x in o:
        if om and om[-1][2] == wres(x): om[-1][1] = x
        else: om.append([x, x, wres(x)])
    return [(L(c, a, 'onoma') + ('' if a is b else '–' + L(c, b, 'onoma')), w) for a, b, w in om]

def orario_syn_html(c):
    return ''.join(f'<li><span>{E(d)}</span><span>{E(w)}</span></li>' for d, w in orario_synoptiko(c))

def dieythynsi(c, br=True):
    r = c.r
    sep = '<br>' if br else ', '
    return f"{E(L(c, r, 'odos'))}, {E(L(c, r, 'perioxi'))}{sep}{E(r['tk'])} {E(L(c, r, 'poli'))}"

def jsonld_epixeirisi(c):
    r = c.r
    days = {2: 'Tuesday', 3: 'Wednesday', 4: 'Thursday', 5: 'Friday', 6: 'Saturday'}
    oh = [{'@type': 'OpeningHoursSpecification', 'dayOfWeek': days[o['imera']], 'opens': o['apo'], 'closes': o['eos']}
          for o in r['orario'] if not o.get('kleisto')]
    return {
        '@context': 'https://schema.org', '@type': 'HairSalon', '@id': c.tomeas + '/#salon',
        'name': r['onoma'], 'alternateName': 'Giannis Hair Salon', 'url': c.tomeas + '/', 'telephone': r['tilefono_e164'], 'email': r['email'],
        'image': c.tomeas + '/meson/eikones/' + ('pm-balayage-meta' if 'salon' in getattr(c, 'prosorines', []) else 'salon') + '-1600.webp',
        'address': {'@type': 'PostalAddress', 'streetAddress': r['odos'], 'addressLocality': 'Πολίχνη',
                    'addressRegion': 'Θεσσαλονίκη', 'postalCode': r['tk'].replace(' ', ''), 'addressCountry': 'GR'},
        'geo': {'@type': 'GeoCoordinates', 'latitude': r['lat'], 'longitude': r['lng']},
        'openingHoursSpecification': oh, 'paymentAccepted': 'Cash, Credit Card, Contactless',
        'knowsLanguage': ['el', 'en'], 'sameAs': [r['instagram']],
        'potentialAction': {'@type': 'ReserveAction', 'target': {'@type': 'EntryPoint', 'urlTemplate': c.tomeas + '/kratisi/',
                            'inLanguage': 'el', 'actionPlatform': ['http://schema.org/DesktopWebPlatform', 'http://schema.org/MobileWebPlatform']}},
    }

def kelyfos(c, path, titlos, perigrafi, soma, energo='', jsonld=None, sxima='skoteino', scripts=(), og_eikona='salon', psixoula=None, css=()):
    r = c.r
    if og_eikona in c.prosorines:
        og_eikona = 'pm-balayage-meta'
    en = c.lang == 'en'
    canon = apolyto(c, path)
    ld = [jsonld_epixeirisi(c)] + (jsonld or [])
    if psixoula:
        ld.append({'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': apolyto(c, p)} for i, (n, p) in enumerate(psixoula)]})
    ld_html = ''.join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld)
    AC = ' aria-current="page"'
    nav = ''.join(f'<li><a href="{u(c, p)}"{AC if energo == k else ""}>{E(n)}</a></li>' for k, n, p in MENU(c))
    allo = 'el' if en else 'en'
    glossa = (f'<a class="glossa" href="{u_glossa(c, path, allo)}" hreflang="{allo}" lang="{allo}" '
              f'aria-label="{"Ελληνικά" if en else "English"}">{"ΕΛ" if en else "EN"}</a>')
    robots = '<meta name="robots" content="noindex, nofollow">' if r.get('dokimastiko') else ''
    fonts = ''.join(f'<link rel="preload" href="{u(c, "/static/fonts/" + f)}" as="font" type="font/woff2" crossorigin>'
                    for f in (('noto-serif-display-latin-300-normal.woff2', 'noto-serif-display-latin-300-italic.woff2', 'manrope-latin-400-normal.woff2') if en else
                              ('noto-serif-display-greek-300-normal.woff2', 'noto-serif-display-greek-300-italic.woff2', 'manrope-greek-400-normal.woff2')))
    sc = ''.join(f'<script src="{u(c, "/static/" + s)}?v={c.ekdosi}" defer></script>' for s in scripts)
    cfg = json.dumps({'base': c.base, 'lang': c.lang, 'v': c.ekdosi, 'api': r.get('api_url', ''), 'kleidi': r.get('api_kleidi', ''),
                      'tilefono': r['tilefono'], 'tel': r['tilefono_e164'], 'ga': r.get('ga_id', '')}, ensure_ascii=False)
    psixoula_html = ''
    if psixoula and len(psixoula) > 1:
        psixoula_html = f'<nav class="psixoula wrap" aria-label="{t(c, "Διαδρομή", "Breadcrumb")}"><ol>' + ''.join(
            (f'<li><a href="{u(c, p)}">{E(n)}</a></li>' if i < len(psixoula) - 1 else f'<li aria-current="page">{E(n)}</li>')
            for i, (n, p) in enumerate(psixoula)) + '</ol></nav>'
    yp_links = ''.join(f'<li><a href="{u(c, "/ypiresies/" + g["slug"] + "/")}">{E(L(c, g, "titlos_plires"))}</a></li>' for g in c.yp['omades'])
    return f'''<!doctype html>
<html lang="{c.lang}" data-sxima="{sxima}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{E(titlos)}</title>
<meta name="description" content="{E(perigrafi)}">
{robots}
<link rel="canonical" href="{canon}">
<link rel="alternate" hreflang="el" href="{apolyto(c, path, 'el')}">
<link rel="alternate" hreflang="en" href="{apolyto(c, path, 'en')}">
<link rel="alternate" hreflang="x-default" href="{apolyto(c, path, 'el')}">
<meta property="og:type" content="website"><meta property="og:locale" content="{'en_US' if en else 'el_GR'}"><meta property="og:locale:alternate" content="{'el_GR' if en else 'en_US'}">
<meta property="og:site_name" content="{E(r['onoma'] if not en else 'Giannis Hair Salon')}">
<meta property="og:title" content="{E(titlos)}"><meta property="og:description" content="{E(perigrafi)}">
<meta property="og:url" content="{canon}"><meta property="og:image" content="{c.tomeas}/meson/eikones/{og_eikona}-1600.webp">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#14100b">
<link rel="icon" href="{u(c, '/static/favicon.svg')}" type="image/svg+xml">
{fonts}
<link rel="stylesheet" href="{u(c, '/static/site.css')}?v={c.ekdosi}">
<link rel="stylesheet" href="{u(c, '/static/expertease-credit.css')}?v={c.ekdosi}">
{''.join(f'<link rel="stylesheet" href="{u(c, "/static/" + s)}?v={c.ekdosi}">' for s in css)}
<script>document.documentElement.classList.add('js');window.SALON={cfg};setTimeout(function(){{document.documentElement.classList.add('kinisi-asfaleia')}},2500)</script>
{ld_html}
</head>
<body>
<a class="skip" href="#kyrio">{t(c, 'Μετάβαση στο περιεχόμενο', 'Skip to content')}</a>
<header class="kefalida" data-kefalida>
  <div class="wrap kefalida-in">
    <a class="logo" href="{u(c, '/')}" aria-label="{E(t(c, r['onoma'] + ', αρχική', 'Giannis Hair Salon, home'))}">
      <span class="logo-g">{spira_svg('spira-logo', grammes=False, gid='xg-logo')}{t(c, 'Γιάννης', 'Giannis')}</span><span class="logo-s">{E(L(c, r, 'ypotitlos'))}</span>
    </a>
    <nav class="menou" aria-label="{t(c, 'Κύριο μενού', 'Main menu')}" id="menou">
      <ul>{nav}</ul>
      {glossa}
      <a class="btn btn-mikro" href="{u(c, '/kratisi/')}">{t(c, 'Κλείσε ραντεβού', 'Book now')}</a>
    </nav>
    <button class="menou-btn" aria-expanded="false" aria-controls="menou" aria-label="{t(c, 'Άνοιγμα μενού', 'Open menu')}"><span></span><span></span></button>
  </div>
</header>
<div class="menou-fonto" hidden></div>
{psixoula_html}
<main id="kyrio">
{soma}
</main>
<footer class="ypo">
  <div class="wrap ypo-plegma">
    <div class="ypo-onoma">
      <p class="logo-g">{spira_svg('spira-logo', grammes=False, gid='xg-ypo')}{t(c, 'Γιάννης', 'Giannis')}</p>
      <p>{dieythynsi(c, br=False)}</p>
      <p><a href="tel:{r['tilefono_e164']}">{E(r['tilefono'])}</a> · <a href="mailto:{r['email']}">{E(r['email'])}</a></p>
      <p><a href="{r['instagram']}" rel="noopener" target="_blank">Instagram {E(r['instagram_onoma'])}</a></p>
    </div>
    <div class="ypo-orario"><p class="ypo-titlos">{t(c, 'Ωράριο', 'Opening hours')}</p><ul class="orario orario-syn">{orario_syn_html(c)}</ul></div>
    <div><p class="ypo-titlos">{t(c, 'Υπηρεσίες', 'Services')}</p><ul>{yp_links}<li><a href="{u(c, '/nyfiko-xtenisma/')}">{t(c, 'Νυφικό χτένισμα', 'Bridal hair')}</a></li></ul></div>
    <div><p class="ypo-titlos">{t(c, 'Πληροφορίες', 'Information')}</p><ul>
      <li><a href="{u(c, '/kratisi/')}">{t(c, 'Online κράτηση', 'Online booking')}</a></li>
      <li><a href="{u(c, '/oroi-kratiseon/')}">{t(c, 'Όροι κρατήσεων', 'Booking terms')}</a></li>
      <li><a href="{u(c, '/aporrito/')}">{t(c, 'Απόρρητο και cookies', 'Privacy and cookies')}</a></li>
      <li><a href="{u(c, '/prosvasimotita/')}">{t(c, 'Προσβασιμότητα', 'Accessibility')}</a></li>
      <li><a href="{c.base}/diaxeirisi/" rel="nofollow">{t(c, 'Διαχείριση', 'Admin')}</a></li></ul></div>
  </div>
  <div class="xsig"><a class="xsig-a" href="https://expertease.eu/webdesign" target="_blank" rel="noopener"><span class="xsig-by">{t(c, 'Σχεδίαση ιστοτόπου', 'Website by')}</span><span class="xsig-m" aria-hidden="true"><i></i><i></i><i></i></span><span class="xsig-n">Expertease Designs</span></a><span class="xsig-copy"><span class="xsig-l">{t(c, 'Με επιφύλαξη παντός δικαιώματος', 'All rights reserved')} </span>© {date.today().year}<span class="xsig-l"> {E(t(c, r['onoma'], 'Giannis Hair Salon'))}</span></span></div>
</footer>
<nav class="kato-bara" aria-label="{t(c, 'Γρήγορες ενέργειες', 'Quick actions')}">
  <a class="btn" href="{u(c, '/kratisi/')}">{t(c, 'Ραντεβού', 'Book')}</a>
  <a class="btn btn-deyt" href="tel:{r['tilefono_e164']}">{t(c, 'Κλήση', 'Call')}</a>
</nav>
<script src="{u(c, '/static/karouzel.js')}?v={c.ekdosi}" defer></script>
<script src="{u(c, '/static/site.js')}?v={c.ekdosi}" defer></script>
{sc}
</body>
</html>
'''

# ───────────────────────── κοινά κομμάτια ─────────────────────────

def energeies(c, kratisi='/kratisi/', keimeno=None, cls=''):
    r = c.r
    keimeno = keimeno or t(c, 'Κλείσε ραντεβού', 'Book now')
    return (f'<div class="energeies {cls}"><a class="btn" href="{u(c, kratisi)}">{E(keimeno)}</a>'
            f'<a class="btn btn-til" href="tel:{r["tilefono_e164"]}">{t(c, "Κάλεσε", "Call")} {E(r["tilefono"])}</a></div>')

def etiketa(x):
    return f'<p class="etiketa" data-reveal>{E(x)}</p>'

def sygkrisi(c, a, lazy=True, sizes='(max-width: 734px) 92vw, 46vw'):
    """λεπίδα «Πριν | Μετά»: αριστερά το μετά, δεξιά το πριν· σύρσιμο και πληκτρολόγιο"""
    tl = L(c, a, 'titlos')
    return f'''<figure class="pm" data-pm style="--p:2">
  <div class="pm-fotos">
    {eikona(c, a['prin'], t(c, 'Πριν: ', 'Before: ') + tl, 'pm-prin', sizes=sizes, lazy=lazy)}
    <div class="pm-meta-wrap">{eikona(c, a['meta'], t(c, 'Μετά: ', 'After: ') + tl, 'pm-meta', sizes=sizes, lazy=lazy)}</div>
    <span class="pm-lbl pm-lbl-a">{t(c, 'Πριν', 'Before')}</span><span class="pm-lbl pm-lbl-b">{t(c, 'Μετά', 'After')}</span>
    <div class="pm-lepida" aria-hidden="true"></div>
  </div>
</figure>'''

def ypiresia_by_id(c):
    m = {}
    for g in c.yp['omades']:
        for s in g['ypiresies']:
            m[s['id']] = (g, s)
    m[c.yp['nyfiko']['id']] = (None, c.yp['nyfiko'])
    return m

def to_kommoti(c, k):
    """«με τον Γιάννη» / «with Giannis» — το προσωρινό μέλος χωρίς άρθρο"""
    if c.lang == 'en':
        return 'with ' + L(c, k, 'onoma')
    if k.get('prosorino'):
        return 'με ' + k['onoma'].lower()
    if k.get('arthro'):
        return f"με {k['arthro']} {k['onoma']}"
    return 'με τον ' + {'Γιάννης': 'Γιάννη', 'Παναγιώτης': 'Παναγιώτη'}.get(k['onoma'], k['onoma'])

def kartela_anartisis(c, a):
    g, s = c.ymap.get(a['ypiresia'], (None, None))
    eik = a.get('meta') or a['fotografies'][0]
    k = next((k for k in c.omada if k['id'] == a.get('kommotis')), None)
    return f'''<a class="douleia" href="{u(c, a['url'])}" data-omada="{g['id'] if g else 'nyfiko'}" data-reveal>
  {eikona(c, eik, L(c, a, 'titlos'), 'douleia-img', sizes='(max-width: 734px) 46vw, 30vw', vt=f"an-{a['slug']}")}
  <span class="douleia-txt"><span class="douleia-yp">{E(L(c, s, 'onoma') if s else '')}</span><span class="douleia-t">{E(L(c, a, 'titlos'))}</span>
  {f'<span class="douleia-k">{E(L(c, k, "onoma"))}</span>' if k else ''}</span>
</a>'''

def kleisimo(c, titlos=None):
    r = c.r
    titlos = titlos or t(c, 'Κλείσε την ώρα σου.', 'Book your time.')
    maps = f'https://www.google.com/maps?q={r["lat"]},{r["lng"]}&z=17&output=embed&hl={c.lang}'
    return f'''<section class="enotita kleisimo" data-sxima="skoteino">
  <div class="wrap kleisimo-plegma">
    <div>
      {etiketa(t(c, 'Ραντεβού', 'Appointments'))}
      <h2 class="dilosi" data-reveal>{E(titlos)}</h2>
      <div class="eisitirio" data-eisitirio aria-live="polite">
        <span class="eis-etik">{t(c, 'Επόμενο ελεύθερο', 'Next available')}</span>
        <span class="eis-ora" data-epomeno-ora>{t(c, 'Δες τις ελεύθερες ώρες', 'See the free times')}</span>
        <span class="eis-k" data-epomeno-k></span>
        <a class="eis-link" href="{u(c, '/kratisi/')}" data-epomeno-link>{t(c, 'Κράτησε αυτή την ώρα ›', 'Book this time ›')}</a>
      </div>
      {energeies(c)}
    </div>
    <div class="kleisimo-plirof" data-reveal>
      <p class="ypo-titlos">{t(c, 'Ωράριο', 'Opening hours')}</p><ul class="orario orario-syn">{orario_syn_html(c)}</ul>
      {xartis(c)}
    </div>
  </div>
</section>'''

XARTIS_SVG = ('<svg class="xartis-svg" viewBox="0 0 400 260" aria-hidden="true" preserveAspectRatio="xMidYMid slice">'
  '<g fill="none" stroke="currentColor" stroke-linecap="round">'
  '<path d="M-10 70 L410 40 M-10 150 L410 120 M-10 228 L410 205 M60 -10 L95 270 M170 -10 L190 270 M285 -10 L300 270 M-10 20 L180 270" stroke-width="10" opacity=".16"/>'
  '<path d="M-10 108 L410 82 M-10 190 L410 165 M128 -10 L145 270 M235 -10 L246 270 M345 -10 L352 270" stroke-width="4" opacity=".12"/>'
  '</g><circle cx="200" cy="128" r="46" class="xartis-palmos"/><circle cx="200" cy="128" r="22" class="xartis-palmos x2"/>'
  '<path d="M200 150 C190 132 180 122 180 110 a20 20 0 0 1 40 0 c0 12 -10 22 -20 40z" class="xartis-pin"/><circle cx="200" cy="110" r="7" fill="#14100b"/></svg>')

def xartis(c):
    r = c.r
    maps = f'https://www.google.com/maps?q={r["lat"]},{r["lng"]}&z=17&output=embed&hl={c.lang}'
    odigies = f'https://www.google.com/maps/dir/?api=1&destination={r["lat"]},{r["lng"]}'
    return f'''<div class="xartis-plaisio">
      <div class="xartis" data-xartis data-src="{E(maps)}" data-titlos="{E(t(c, 'Χάρτης: Μαυρομιχάλη 15, Πολίχνη', 'Map: 15 Mavromichali St., Polichni'))}">
        {XARTIS_SVG}
        <p class="xartis-lez">{t(c, 'Μαυρομιχάλη 15 & Ευκλείδη', '15 Mavromichali & Efkleidou St.')}<small>{t(c, 'Άγιος Παντελεήμονας, Πολίχνη', 'Agios Panteleimonas, Polichni')}</small></p>
        <button type="button" class="xartis-btn">{t(c, 'Άνοιξε τον χάρτη Google', 'Open Google map')}</button>
      </div>
      <a class="syndesmos" href="{odigies}" rel="noopener" target="_blank">{t(c, 'Οδηγίες με το Google Maps ›', 'Directions in Google Maps ›')}</a>
    </div>'''

def forma(c):
    return f'''<form class="forma" data-forma novalidate>
      <div class="forma-pedio"><label for="f-onoma">{t(c, 'Όνομα', 'Name')}</label><input id="f-onoma" name="onoma" autocomplete="name" required maxlength="80"></div>
      <div class="forma-dyo">
        <div class="forma-pedio"><label for="f-til">{t(c, 'Τηλέφωνο', 'Phone')}</label><input id="f-til" name="tilefono" type="tel" autocomplete="tel" inputmode="tel" maxlength="30"></div>
        <div class="forma-pedio"><label for="f-email">Email</label><input id="f-email" name="email" type="email" autocomplete="email" maxlength="120"></div>
      </div>
      <div class="forma-pedio"><label for="f-min">{t(c, 'Μήνυμα', 'Message')}</label><textarea id="f-min" name="minima" rows="5" required maxlength="2000"></textarea></div>
      <div class="forma-pagida" aria-hidden="true"><label for="f-web">Website</label><input id="f-web" name="website" tabindex="-1" autocomplete="off"></div>
      <p class="forma-sim">{t(c, 'Χρειαζόμαστε τηλέφωνο ή email για να σου απαντήσουμε. Τα στοιχεία σου χρησιμοποιούνται μόνο για την απάντηση', 'We need a phone number or email to reply. Your details are used only to answer you')} (<a href="{u(c, '/aporrito/')}">{t(c, 'απόρρητο', 'privacy')}</a>).</p>
      <button class="btn" type="submit">{t(c, 'Στείλε το μήνυμα', 'Send message')}</button>
      <p class="forma-katastasi" role="status" aria-live="polite"></p>
    </form>'''

def epafi(c, titlos=None, h='h2', etik=None):
    """επικοινωνία: φόρμα αριστερά, χάρτης-ωράριο-τηλέφωνο δεξιά"""
    r = c.r
    titlos = titlos or t(c, 'Γράψε μας ή πέρασε<br class="d"> <em>από το κομμωτήριο.</em>', 'Write to us or drop<br class="d"> <em>by the salon.</em>')
    return f'''<section class="enotita epafi" data-sxima="skoteino" aria-labelledby="ep-t" id="epikoinonia">
  <div class="wrap">
    {etiketa(etik or t(c, 'Επικοινωνία', 'Contact'))}
    <{h} id="ep-t" class="dilosi" data-reveal>{titlos}</{h}>
    <div class="epafi-plegma">
      <div class="epafi-forma" data-reveal>{forma(c)}</div>
      <div class="epafi-plirof" data-reveal>
        {xartis(c)}
        <div class="epafi-stoixeia">
          <div><p class="ypo-titlos">{t(c, 'Τηλέφωνο', 'Phone')}</p><p><a class="epafi-til" href="tel:{r['tilefono_e164']}">{E(r['tilefono'])}</a></p>
          <p><a href="mailto:{r['email']}">{E(r['email'])}</a></p></div>
          <div><p class="ypo-titlos">{t(c, 'Ωράριο', 'Opening hours')}</p><ul class="orario orario-syn">{orario_syn_html(c)}</ul></div>
        </div>
      </div>
    </div>
  </div>
</section>'''

def _xrysi_spira():
    """πλακόστρωση Fibonacci 89×55 με συνεχή χρυσή σπείρα (τόξα με κέντρο σε γωνία κάθε τετραγώνου)"""
    fib = [1, 1]
    while len(fib) < 10: fib.append(fib[-1] + fib[-2])
    sq = [(0, 0, 1)]; mnx, mny, mxx, mxy = 0, 0, 1, 1
    for k in range(1, 10):
        sd, d = fib[k], 'RDLU'[(k - 1) % 4]
        x, y = {'R': (mxx, mny), 'D': (mnx, mxy), 'L': (mnx - sd, mny), 'U': (mnx, mny - sd)}[d]
        sq.append((x, y, sd)); mnx, mny, mxx, mxy = min(mnx, x), min(mny, y), max(mxx, x + sd), max(mxy, y + sd)
    def gon(x, y, sd): return {(x, y), (x + sd, y), (x, y + sd), (x + sd, y + sd)}
    for P0 in sorted(gon(*sq[0])):
        for C0 in sorted(gon(*sq[0])):
            if C0 == P0 or (C0[0] != P0[0] and C0[1] != P0[1]): continue
            for Q0 in sorted(gon(*sq[0])):
                if Q0 in (P0, C0) or (Q0[0] != C0[0] and Q0[1] != C0[1]): continue
                ch, ok = [(P0, C0, Q0)], True
                for (x, y, sd) in sq[1:]:
                    _, Cp, P = ch[-1]
                    ux, uy = Cp[0] - P[0], Cp[1] - P[1]; n = abs(ux) + abs(uy)
                    C = (P[0] + ux / n * sd, P[1] + uy / n * sd); g = gon(x, y, sd)
                    if P not in g or C not in g: ok = False; break
                    ch.append((P, C, [q for q in g if q not in (P, C) and (q[0] == C[0] or q[1] == C[1])][0]))
                if ok:
                    k, ox, oy = 10, -mnx, -mny
                    rects = ''.join(f'<rect x="{(x + ox) * k:g}" y="{(y + oy) * k:g}" width="{sd * k}" height="{sd * k}"/>' for x, y, sd in sq)
                    d = f'M{(ch[0][0][0] + ox) * k:g} {(ch[0][0][1] + oy) * k:g}'
                    for (P, C, Q), (x, y, sd) in zip(ch, sq):
                        vx, vy, wx, wy = P[0] - C[0], P[1] - C[1], Q[0] - C[0], Q[1] - C[1]
                        d += f' A{sd * k} {sd * k} 0 0 {1 if vx * wy - vy * wx > 0 else 0} {(Q[0] + ox) * k:g} {(Q[1] + oy) * k:g}'
                    return (mxx - mnx) * k, (mxy - mny) * k, rects, d
XS_W, XS_H, XS_RECTS, XS_D = _xrysi_spira()

def spira_svg(cls='', grammes=True, gid='xg'):
    return (f'<svg class="spira {cls}" viewBox="-6 -6 {XS_W + 12} {XS_H + 12}" aria-hidden="true" style="--xg:url(#{gid})">'
            f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#9c7421"/><stop offset=".35" stop-color="#f5dc8a"/>'
            '<stop offset=".55" stop-color="#c99a2e"/><stop offset=".75" stop-color="#fff3c4"/><stop offset="1" stop-color="#b8862a"/></linearGradient></defs>'
            + (f'<g class="spira-tetr">{XS_RECTS}</g>' if grammes else '') +
            f'<path class="spira-d" d="{XS_D}" pathLength="1"/></svg>')

def sel_hero(c, etik, titlos, lead, extra=''):
    return f'''<section class="sel-hero" data-sxima="skoteino"><canvas class="toufes toufes-mikro" data-toufes data-mikro aria-hidden="true"></canvas>
<div class="wrap"><p class="etiketa xoro">{E(etik)}</p><h1 class="titlos-sel xoro">{titlos}</h1>
<p class="hero-lead xoro">{lead}</p>{extra}</div></section>'''

# ───────────────────────── σελίδες ─────────────────────────

def selida_arxiki(c):
    r = c.r
    IK = {'kal': '<path d="M4 7h16v13H4zM4 11h16M8 4v5M16 4v5"/>', 'til': '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a1 1 0 0 1-1 1A16 16 0 0 1 4 5a1 1 0 0 1 1-1z"/>',
          'kourema': '<circle cx="6" cy="18" r="3"/><circle cx="18" cy="18" r="3"/><path d="M8 16 19 3M16 16 5 3"/>',
          'vafes-balayage': '<path d="M3 12h15a7.5 7.5 0 0 1-15 0zM13 12l7-9M18 6l2 2"/>',
          'xtenisma': '<path d="M15 3c-5 0-8 4-8 9 0 4-2 6-4 8 4 0 7-2 8-5M15 3c4 0 6 3 6 7 0 5-3 8-2 11M12 8c-1 3 0 6 2 8"/>',
          'therapeies': '<path d="M12 20c-4-3-5-8-0-14 5 6 4 11 0 14zM12 20c-5 0-9-3-9-8 3 0 6 2 7 4M12 20c5 0 9-3 9-8-3 0-6 2-7 4"/>'}
    def ik(k): return f'<svg class="ik" viewBox="0 0 24 24" aria-hidden="true">{IK[k]}</svg>'
    EIS_Y = [('kourema', t(c, 'Κουρέματα', 'Cuts')), ('vafes-balayage', t(c, 'Βαφές', 'Colour')), ('xtenisma', t(c, 'Χτενίσματα', 'Styling')), ('therapeies', t(c, 'Θεραπείες', 'Treatments'))]
    eis_ypiresies = '<nav class="eis-y" aria-label="' + t(c, 'Υπηρεσίες', 'Services') + '">' + ''.join(f'<a href="{u(c, "/ypiresies/" + s + "/")}">{ik(s)}<span>{n}</span></a>' for s, n in EIS_Y) + '</nav>'
    r_btn = f'''<div class="kou"><a class="btn" href="{u(c, '/kratisi/')}">{ik('kal')}{t(c, 'Κλείσε ραντεβού', 'Book now')}</a><a class="btn" href="tel:{r['tilefono_e164']}">{ik('til')}<span>{t(c, 'Κάλεσε', 'Call')} <b>{E(r['tilefono'])}</b></span></a></div>'''
    # Σκηνή κύλισης σε τρεις πράξεις (static/skini.js). Οι μορφές είναι αποκομμένες (διαφανές φόντο): sk-<όνομα>-prin/meta-720/1200.
    # Για νέα φωτογραφία: ζεύγος με ίδια στάση και κάδρο 4:5, αποκοπή φόντου, σβήσιμο στο κάτω 20 %.
    praxeis = [
        ('balayage', 'balayage', t(c, 'Φως', 'Light'), '24vw', t(c, 'Γυναικείο, χρώμα', 'Women, colour'), 'Balayage',
         t(c, 'Το περνάμε με πινέλο, τούφα τούφα, εκεί που θα άνοιγε το μαλλί από τον ήλιο. Η ρίζα μένει στο φυσικό της και δεν κάνει γραμμή όταν μεγαλώνει.', 'We brush it on by hand, one section at a time, where the sun would lighten your hair anyway. Your roots stay natural, so there’s no line as it grows out.'),
         t(c, 'Μετά: balayage σε καστανά μαλλιά', 'After: balayage on brown hair')),
        ('copper', 'entona', t(c, 'Χρώμα', 'Colour'), '23vw', t(c, 'Γυναικείο, χρώμα', 'Women, colour'), t(c, 'Χάλκινο', 'Copper'),
         t(c, 'Όταν το παλιό χρώμα έχει ξεθωριάσει, δεν είναι παντού το ίδιο. Πρώτα ισιώνουμε τη βάση και μετά περνάμε το χάλκινο.', 'Faded colour is never the same all over. We even out the base first, then put the copper on.'),
         t(c, 'Μετά: χάλκινο χρώμα σε μακριά ίσια μαλλιά', 'After: copper colour on long straight hair')),
        ('fade', 'fade', t(c, 'Γραμμή', 'Contour'), '20vw' if c.lang == 'el' else '22vw', t(c, 'Ανδρικό, fade', 'Men, fade'), t(c, 'Ανδρικό κούρεμα', 'Men’s haircut'),
         t(c, 'Στα πλάγια μηχανή, όλο και πιο κοντά προς τα κάτω. Το σβήσιμο το τελειώνουμε με ψαλίδι και χτένα, και πάνω αφήνουμε μήκος.', 'Clippers on the sides, shorter towards the neck. We finish the fade with scissors and comb and leave some length on top.'),
         t(c, 'Μετά: ανδρικό fade με υφή στην κορυφή', 'After: men’s fade with texture on top')),
    ]
    def morfi(k, alt, proti):
        def im(v, al):
            b = '/meson/eikones/sk-' + k + '-' + v
            return (f'<img src="{u(c, b + "-720.webp")}" srcset="{u(c, b + "-720.webp")} 720w, {u(c, b + "-1200.webp")} 1200w" '
                    f'sizes="(min-width: 1069px) 68svh, 100vw" width="720" height="900" alt="{E(al)}" decoding="async"{proti}>')
        return (f'<div class="morfi"><div class="w-prin" aria-hidden="true">{im("prin", "")}</div><div class="w-meta">{im("meta", alt)}</div>'
                f'<span class="grammi" aria-hidden="true"><b>{t(c, "Μετά", "After")}</b><b>{t(c, "Πριν", "Before")}</b></span></div><div class="vasi"></div>')
    def praxi(i, x):
        k, yid, lex, lm, eid, tit, kei, alt = x
        syn = {'balayage': t(c, 'Ραντεβού για balayage ›', 'Book balayage ›'), 'entona': t(c, 'Ραντεβού για χρώμα ›', 'Book colour ›'), 'fade': t(c, 'Ραντεβού για κούρεμα ›', 'Book a haircut ›')}[yid]
        onoma = f'<p class="lexi lexi-onoma" style="--l:23vw" aria-hidden="true"><span>{t(c, "Γιάννης", "Giannis")}</span></p>' if i == 0 else ''
        return f'''<article class="praxi p{i + 1}"><div class="fos"></div>{onoma}<p class="lexi" data-l="{lm}" style="--l:{lm}" aria-hidden="true"><span>{lex}</span></p>
  {morfi(k, alt, ' fetchpriority="high"' if i == 0 else '')}
  <div class="lez"><div class="a"><p class="eid">{E(eid)}</p><h2>{E(tit)}</h2></div><div class="b"><p class="kei">{E(kei)}</p><p><a class="syndesmos" href="{u(c, '/kratisi/?y=' + yid)}">{syn}</a></p></div></div></article>'''
    skini = f'''<section class="sk" id="skini" aria-label="{t(c, 'Τρεις αλλαγές: balayage, χάλκινο, ανδρικό κούρεμα', 'Three changes: balayage, copper, men’s haircut')}"><div class="sk-pin">
  <div class="eis"><svg class="eis-kampyli eis-k1" viewBox="0 0 400 60" preserveAspectRatio="none" aria-hidden="true"><path d="M0 8C60 40 160 52 240 34S360 4 400 2" /></svg><img class="eis-mallia" src="{u(c, '/meson/eikones/eis-mallia-420.webp')}" srcset="{u(c, '/meson/eikones/eis-mallia-420.webp')} 420w, {u(c, '/meson/eikones/eis-mallia-800.webp')} 800w" sizes="60vw" width="420" height="1050" alt="" fetchpriority="high"><h1>{t(c, 'Κομμωτήριο <em>Γιάννης</em>', 'Giannis <em>Hair Salon</em>')}</h1><div class="dex"><p>{t(c,
        'Κουρέματα, βαφές, χτενίσματα και θεραπείες. Θα μας βρεις Μαυρομιχάλη 15 και Ευκλείδη.',
        'Cuts, colour, styling and treatments. You’ll find us at 15 Mavromichali and Efkleidou St., Thessaloniki.')}</p>{r_btn}</div>{eis_ypiresies}<svg class="eis-kampyli eis-k2" viewBox="0 0 400 80" preserveAspectRatio="none" aria-hidden="true"><path d="M0 70C90 66 180 40 260 30S370 16 400 14" /><path d="M40 80C140 70 230 52 300 44S380 36 400 36" /></svg></div>
  {''.join(praxi(i, x) for i, x in enumerate(praxeis))}
  <canvas class="kourtina" aria-hidden="true"></canvas>
</div></section>'''
    perig = {'kourema': t(c, 'Γυναικεία, ανδρικά και παιδικά.', 'Women, men and children.'),
             'vafes-balayage': t(c, 'Ρίζα, ανταύγειες, balayage, ombré και έντονα χρώματα.', 'Roots, highlights, balayage, ombré and bold colours.'),
             'xtenisma': t(c, 'Φορμάρισμα για κάθε μέρα, βραδινά και νυφικά.', 'Everyday blow-dries, evening styles and bridal hair.'),
             'therapeies': t(c, 'Κερατίνη, Olaplex και αναδόμηση, όταν το μαλλί έχει ταλαιπωρηθεί.', 'Keratin, Olaplex and repair, for hair that’s been through a lot.')}
    pana = ''.join(f'''<li class="pano"><a href="{u(c, '/ypiresies/' + g['slug'] + '/')}">{eikona(c, g['foto'], '', sizes='(max-width: 1068px) 50vw, 45vw', vt='yp-' + g['id'])}<div><h3>{E(L(c, g, 'titlos_plires'))}</h3><p>{E(perig.get(g['slug']) or L(c, g, 'lead'))}</p></div></a></li>''' for g in c.yp['omades'])
    ypiresies = f'''<section class="pana" data-sxima="skoteino" aria-labelledby="kf-t"><h2 id="kf-t" data-reveal>{t(c, 'Τι κάνουμε <em>στο κομμωτήριο.</em>', 'What we do <em>at the salon.</em>')}</h2><ul>{pana}</ul></section>'''
    st = [[], [], []]
    for i, a in enumerate(c.anartiseis[:9]):
        st[i % 3].append(kartela_anartisis(c, a))
    douleies = f'''<section class="enotita douleies-en" data-sxima="skoteino" aria-labelledby="dl-t">
  <div class="wrap">
    {etiketa(t(c, 'Δουλειές μας', 'Our work'))}
    <h2 id="dl-t" class="dilosi" data-reveal>{t(c, 'Οι τελευταίες<br class="d"> <em>δουλειές μας.</em>', 'Our latest<br class="d"> <em>work.</em>')}</h2>
    <div class="douleies-plegma dl-arxiki">{''.join(kartela_anartisis(c, a) for a in [x for x in c.anartiseis if not x.get('prosorini')][:6])}</div>
    <div class="energeies"><a class="btn" href="{u(c, '/douleies/')}">{t(c, 'Όλες οι δουλειές', 'All our work')}</a><a class="syndesmos" href="{r['instagram']}" rel="noopener" target="_blank">Instagram {E(r['instagram_onoma'])} ›</a></div>
  </div>
</section>'''
    omada = f'''<section class="enotita omada-kr" data-sxima="skoteino" aria-labelledby="om-t" id="rantevou">
  <div class="omada-fos" aria-hidden="true"></div>
  <div class="wrap">
    {etiketa(t(c, 'Η ομάδα · Ραντεβού', 'The team · Booking'))}
    <h2 id="om-t" class="dilosi" data-reveal>{t(c, 'Κλείσε ραντεβού<br class="d"> <em>με όποιον θέλεις.</em>', 'Book with<br class="d"> <em>whoever you like.</em>')}</h2>
    <p class="hero-lead" data-reveal>{t(c, 'Βλέπεις ποιες ώρες έχει ελεύθερες ο καθένας και κλείνεις από εδώ, χωρίς τηλέφωνο.', 'See when each of us is free and book right here, no phone call needed.')}</p>
    <div class="omada-plegma">{meli(c, megalo=True)}</div>
  </div>
</section>'''
    kr = c.kritikes
    kritikes_html = ''
    if kr:
        kart = ''.join(f'<li class="kritiki"><span class="asteria" aria-label="{k["asteria"]} {t(c, "αστέρια", "stars")}">{"★" * int(k["asteria"])}</span>'
                       f'<p>«{E(L(c, k, "keimeno"))}»</p><span class="kr-onoma">{E(L(c, k, "onoma"))} · {E(k.get("pigi", "Google"))}</span></li>' for k in kr)
        # features/karouzel: φυσική κύλιση (δάχτυλο, ποντίκι, πληκτρολόγιο) + αυτόματη λούπα· τα αντίγραφα τα φτιάχνει το karouzel.js (ΜΗ-110)
        kritikes_html = f'<ul class="kar kar-kritikes" data-kar data-kar-etiketa="{t(c, "Κριτικές πελατών", "Customer reviews")}">{kart}</ul>'
    vath = r['vathmologia'] if c.lang == 'el' else r['vathmologia'].replace(',', '.')
    empistosyni = f'''<section class="enotita empistosyni" data-sxima="skoteino" aria-labelledby="em-t">
  <div class="wrap">
    <div class="kr-kef" data-reveal>
      <h2 id="em-t" class="kr-titlos"><span class="kr-g">Google</span><span class="kr-ast" aria-hidden="true">★★★★★</span>
        <span class="kr-v">{E(vath)}/5 · {t(c, f"{r['kritikes_plithos']} κριτικές", f"{r['kritikes_plithos']} reviews")}</span></h2>
      <a class="syndesmos" href="{r['google_profil']}" rel="noopener" target="_blank">{t(c, 'Όλες οι κριτικές στο Google ›', 'All reviews on Google ›')}</a>
    </div>
  </div>
  {kritikes_html}
  <div class="wrap"><p class="proionta" data-reveal><span>{t(c, 'Δουλεύουμε με', 'We work with')}</span> {' · '.join(E(p) for p in r['proionta'])}</p></div>
</section>'''
    pragmatikes = [a for a in c.anartiseis if not a.get('prosorini')]
    soma = skini + ypiresies + (douleies if len(pragmatikes) >= 3 else '') + empistosyni + omada + epafi(c)
    return kelyfos(c, '/', t(c, f"{r['onoma']} · Κομμωτήριο στην Πολίχνη Θεσσαλονίκης", 'Giannis Hair Salon · Hairdresser in Polichni, Thessaloniki'),
                   t(c, 'Κομμωτήριο στην Πολίχνη Θεσσαλονίκης για άνδρες, γυναίκες και παιδιά: κουρέματα, fade, βαφές, balayage, χτενίσματα, κερατίνη. Online ραντεβού.',
                     'Hair salon in Polichni, Thessaloniki, for men, women and children: cuts, fades, colour, balayage, styling, keratin. Book online.'),
                   soma, scripts=('skini-kylisis.js', 'skini-gl.js', 'skini.js', 'skines.js', 'epomeno.js', 'forma.js'), css=('skini-kylisis.css', 'skini.css'))

def melos(c, k, megalo=False):
    on = L(c, k, 'onoma')
    foto = eikona(c, k['foto'], on, 'melos-img', sizes='(max-width: 734px) 92vw, 30vw') if k.get('foto') else \
        f'<span class="melos-mono" aria-hidden="true">{E(on[0])}</span>'
    return f'''<article class="melos" data-melos>
  <div class="melos-foto" style="--k:{k['xroma']}">{foto}</div>
  <h3 class="melos-onoma">{E(on)}</h3>
  <p class="melos-rolos">{E(L(c, k, 'rolos'))} · {E(L(c, k, 'eidikotita'))}</p>
  <a class="{'btn' if megalo else 'syndesmos'}" href="{u(c, '/kratisi/?k=' + k['id'])}" aria-label="{t(c, 'Ραντεβού', 'Book')} {E(to_kommoti(c, k))}"><span class="m-pl">{t(c, 'Ραντεβού', 'Book')} {E(to_kommoti(c, k))}</span>{'<span class="m-sy" aria-hidden="true">' + t(c, 'Κλείσε', 'Book') + '</span>' if megalo else ' ›'}</a>
</article>'''

def meli(c, megalo=False):
    """οι κομμωτές με όνομα και, τελευταίο, το πλακίδιο «όποιος είναι ελεύθερος»"""
    any_ = f'''<article class="melos melos-any" data-melos>
  <div class="melos-foto">{spira_svg('spira-melos', grammes=False, gid='xg-any')}</div>
  <h3 class="melos-onoma">{t(c, 'Όποιος είναι<br class="m"> ελεύθερος', 'First<br class="m"> available')}</h3>
  <p class="melos-rolos">{t(c, 'Η πρώτη ελεύθερη ώρα, με όποιον από εμάς', 'The earliest free time, with any of us')}</p>
  <a class="{'btn' if megalo else 'syndesmos'}" href="{u(c, '/kratisi/?k=any')}" aria-label="{t(c, 'Πρώτη ελεύθερη ώρα', 'Earliest time')}"><span class="m-pl">{t(c, 'Πρώτη ελεύθερη ώρα', 'Earliest time')}</span>{'<span class="m-sy" aria-hidden="true">' + t(c, 'Κλείσε', 'Book') + '</span>' if megalo else ' ›'}</a>
</article>'''
    return ''.join(melos(c, k, megalo) for k in c.omada if not k.get('prosorino')) + any_

def selida_omadas_ypiresion(c, g):
    r = c.r
    path = f"/ypiresies/{g['slug']}/"
    anart = [a for a in c.anartiseis if c.ymap.get(a['ypiresia'], (None,))[0] is g]
    pm = next((a for a in anart if a.get('prin')), None)
    titl = L(c, g, 'titlos_plires')
    lista = ''.join(f'''<li class="yp-grammi" data-reveal><span class="yp-on">{E(L(c, s, 'onoma'))}</span>
      <span class="yp-di">{t(c, 'με αίτημα', 'on request') if s['online'] == 'aitima' else ''}</span>
      <span class="yp-ti">{(t(c, 'από ', 'from ') + E(str(s['timi'])) + ' €') if s.get('timi') else ''}</span>
      <a class="syndesmos" href="{u(c, '/kratisi/?y=' + s['id'])}">{t(c, 'Κλείσε ›', 'Book ›')}</a></li>''' for s in g['ypiresies'])
    vimata = ''.join(f'<li class="vima" data-vima><span class="vima-ar">{i + 1}</span><span class="vima-t">{E(v)}</span></li>'
                     for i, v in enumerate(L(c, g, 'vimata')))
    faq = ''.join(f'<details class="faq" data-reveal><summary>{E(f["q"])}</summary><p>{E(f["a"])}</p></details>' for f in L(c, g, 'faq'))
    soma = f'''<div class="topiki-bara" data-topiki><div class="wrap topiki-in"><span class="topiki-on">{E(titl)}</span>
  <nav aria-label="{t(c, 'Ενότητες σελίδας', 'On this page')}"><a href="#ti">{t(c, 'Τι είναι', 'Overview')}</a><a href="#pos">{t(c, 'Πώς γίνεται', 'How it works')}</a><a href="#times">{t(c, 'Υπηρεσίες', 'Services')}</a><a href="#syxnes">{t(c, 'Ερωτήσεις', 'Questions')}</a></nav>
  <a class="btn btn-mikro" href="{u(c, '/kratisi/?omada=' + g['id'])}">{t(c, 'Κλείσε', 'Book')}</a></div></div>
<section class="yp-hero" data-sxima="skoteino" style="--yc:{g['xroma']}">
  <canvas class="toufes toufes-mikro" data-toufes data-mikro aria-hidden="true"></canvas>
  <div class="wrap yp-hero-plegma">
    <div class="yp-hero-keim" id="ti">
      <p class="etiketa xoro">{E(L(c, g, 'titlos'))}</p>
      <h1 class="titlos-sel xoro">{E(titl)}</h1>
      <p class="hero-lead xoro">{E(L(c, g, 'lead'))}</p>
      <div class="xoro">{energeies(c, '/kratisi/?omada=' + g['id'])}</div>
    </div>
    <div class="yp-hero-foto">{eikona(c, g['foto'], titl, 'yp-hero-img', lazy=False, vt='yp-' + g['id'])}</div>
  </div>
</section>
<section class="enotita vimata-en" id="pos" data-sxima="skoteino">
  <div class="wrap">{etiketa(t(c, 'Πώς γίνεται', 'How it works'))}<h2 class="titlos" data-reveal>{t(c, 'Τι γίνεται στο ραντεβού.', 'What happens at your appointment.')}</h2>
  <ol class="vimata" data-vimata>{vimata}</ol>
  <ul class="tsips" data-reveal>{''.join(f'<li>{E(x)}</li>' for x in L(c, g, 'texnikes'))}</ul></div>
</section>
{f'<section class="enotita" data-sxima="skoteino"><div class="wrap pm-mono">{etiketa(t(c, "Πριν και μετά", "Before and after"))}<h2 class="titlos" data-reveal>{E(L(c, pm, "titlos"))}</h2>{sygkrisi(c, pm)}</div></section>' if pm else ''}
<section class="enotita" id="times" data-sxima="fotino">
  <div class="wrap">{etiketa(t(c, 'Υπηρεσίες', 'Services'))}<h2 class="titlos" data-reveal>{t(c, 'Διάλεξε και κλείσε.', 'Choose and book.')}</h2>
  <ul class="yp-lista">{lista}</ul></div>
</section>
{f'<section class="enotita" data-sxima="skoteino"><div class="wrap">{etiketa(t(c, "Δουλειές μας", "Our work"))}<div class="douleies-plegma">{"".join(kartela_anartisis(c, a) for a in anart)}</div></div></section>' if [a for a in anart if not a.get('prosorini')] else ''}
<section class="enotita" id="syxnes" data-sxima="fotino">
  <div class="wrap dyo-st"><div>{etiketa(t(c, 'Φροντίδα στο σπίτι', 'Home care'))}<p class="ypotitlos" data-reveal>{E(L(c, g, 'frontida'))}</p></div>
  <div>{etiketa(t(c, 'Συχνές ερωτήσεις', 'Frequently asked'))}{faq}</div></div>
</section>
{kleisimo(c)}'''
    ld = [{'@context': 'https://schema.org', '@type': 'Service', 'name': titl, 'serviceType': titl,
           'provider': {'@id': c.tomeas + '/#salon'}, 'areaServed': t(c, 'Πολίχνη, Θεσσαλονίκη', 'Polichni, Thessaloniki'), 'description': L(c, g, 'lead')},
          {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
              {'@type': 'Question', 'name': f['q'], 'acceptedAnswer': {'@type': 'Answer', 'text': f['a']}} for f in L(c, g, 'faq')]}]
    return path, kelyfos(c, path, t(c, f"{titl} στην Πολίχνη | {r['onoma']}", f"{titl} in Polichni, Thessaloniki | Giannis Hair Salon"), L(c, g, 'lead'), soma, 'ypiresies', ld,
                         scripts=('toufes-mixani.js', 'toufes.js', 'skines.js', 'epomeno.js'), og_eikona=g['foto'],
                         psixoula=[(t(c, 'Αρχική', 'Home'), '/'), (t(c, 'Υπηρεσίες', 'Services'), '/ypiresies/'), (titl, path)])

def selida_ypiresies(c):
    r = c.r
    kartes = ''.join(f'''<a class="yp-karta" href="{u(c, '/ypiresies/' + g['slug'] + '/')}" data-reveal>
    {eikona(c, g['foto'], L(c, g, 'titlos_plires'), 'yp-karta-img', sizes='(max-width: 734px) 92vw, 46vw', vt='yp-' + g['id'], ratio=(4, 3))}
    <span class="yp-karta-keim"><span class="ror-ar">0{i + 1}</span><span class="yp-karta-t">{E(L(c, g, 'titlos_plires'))}</span>
    <span class="yp-karta-l">{E(L(c, g, 'lead'))}</span><span class="syndesmos">{t(c, 'Δες την υπηρεσία ›', 'See the service ›')}</span></span></a>''' for i, g in enumerate(c.yp['omades']))
    def grammi(s):
        return (f'<li class="yp-grammi"><span class="yp-on">{E(L(c, s, "onoma"))}</span><span class="yp-di">{t(c, "με αίτημα", "on request") if s["online"] == "aitima" else ""}</span>'
                f'<span class="yp-ti">{(t(c, "από ", "from ") + E(str(s["timi"])) + " €") if s.get("timi") else ""}</span>'
                f'<a class="syndesmos" href="{u(c, "/kratisi/?y=" + s["id"])}">{t(c, "Κλείσε ›", "Book ›")}</a></li>')
    oles = ''.join(f'<div class="ol-omada" data-reveal><h3 class="ypotitlos">{E(L(c, g, "titlos_plires"))}</h3><ul class="yp-lista">' + ''.join(grammi(s) for s in g['ypiresies']) + '</ul></div>'
                   for g in c.yp['omades'])
    nyf = (f'<div class="ol-omada" data-reveal><h3 class="ypotitlos">{t(c, "Νυφικό", "Bridal")}</h3><ul class="yp-lista"><li class="yp-grammi"><span class="yp-on">{E(L(c, c.yp["nyfiko"], "onoma"))}</span>'
           f'<span class="yp-di">{t(c, "με αίτημα", "on request")}</span><span class="yp-ti"></span><a class="syndesmos" href="{u(c, "/nyfiko-xtenisma/")}">{t(c, "Δες ›", "See ›")}</a></li></ul></div>')
    soma = sel_hero(c, t(c, 'Υπηρεσίες', 'Services'), t(c, 'Ό,τι χρειάζονται<br class="d"> τα μαλλιά σου.', 'Everything<br class="d"> your hair needs.'),
                    t(c, 'Κουρέματα, βαφές και τεχνικές, χτενίσματα και θεραπείες, για άνδρες, γυναίκες και παιδιά.', 'Cuts, colour and techniques, styling and treatments, for men, women and children.')) + f'''
<section class="enotita" data-sxima="fotino"><div class="wrap yp-kartes">{kartes}</div></section>
<section class="enotita" data-sxima="fotino"><div class="wrap">{etiketa(t(c, 'Όλες οι υπηρεσίες', 'All services'))}<h2 class="titlos" data-reveal>{t(c, 'Με μια ματιά.', 'At a glance.')}</h2>{oles}{nyf}</div></section>
{kleisimo(c)}'''
    return kelyfos(c, '/ypiresies/', t(c, f"Υπηρεσίες κομμωτηρίου στην Πολίχνη | {r['onoma']}", 'Hair salon services in Polichni, Thessaloniki | Giannis Hair Salon'),
                   t(c, 'Κουρέματα, fade, βαφές, balayage, ombré, χτενίσματα, νυφικό, κερατίνη και Olaplex στην Πολίχνη Θεσσαλονίκης.',
                     'Cuts, fades, colour, balayage, ombré, styling, bridal hair, keratin and Olaplex in Polichni, Thessaloniki.'),
                   soma, 'ypiresies', scripts=('toufes-mixani.js', 'toufes.js', 'skines.js', 'epomeno.js'),
                   psixoula=[(t(c, 'Αρχική', 'Home'), '/'), (t(c, 'Υπηρεσίες', 'Services'), '/ypiresies/')])

def selida_nyfiko(c):
    r = c.r
    vimata = t(c, ['Γνωριμία και ιδέες, με φωτογραφίες από το φόρεμα', 'Δοκιμή χτενίσματος 2–4 εβδομάδες πριν', 'Τελικές λεπτομέρειες: αξεσουάρ, πέπλο, λουλούδια', 'Η μέρα του γάμου, στον χώρο μας ή κατόπιν συνεννόησης'],
                  ['Meeting and ideas, with photos of the dress', 'Hair trial 2–4 weeks before', 'Final details: accessories, veil, flowers', 'The wedding day, at the salon or by arrangement'])
    soma = f'''<section class="yp-hero" data-sxima="skoteino" style="--yc:#2c2430"><canvas class="toufes toufes-mikro" data-toufes data-mikro aria-hidden="true"></canvas>
<div class="wrap yp-hero-plegma"><div class="yp-hero-keim"><p class="etiketa xoro">{t(c, 'Νυφικό', 'Bridal')}</p><h1 class="titlos-sel xoro">{t(c, 'Νυφικό χτένισμα, με δοκιμή.', 'Bridal hair, with a trial.')}</h1>
<p class="hero-lead xoro">{t(c, 'Χτένισμα που ταιριάζει στο φόρεμα, στο πέπλο και στη μέρα, και κρατά από την τελετή ως τον τελευταίο χορό.', 'A style that suits the dress, the veil and the day, and lasts from the ceremony to the last dance.')}</p>
<div class="xoro">{energeies(c, '/kratisi/?y=nyfiko', t(c, 'Στείλε αίτημα ημερομηνίας', 'Request a date'))}</div></div>
<div class="yp-hero-foto">{eikona(c, 'yp-xtenisma', t(c, 'Νυφικό χτένισμα', 'Bridal hair'), 'yp-hero-img', lazy=False)}</div></div></section>
<section class="enotita vimata-en" data-sxima="skoteino"><div class="wrap">{etiketa(t(c, 'Πώς δουλεύουμε', 'How we work'))}<h2 class="titlos" data-reveal>{t(c, 'Τέσσερα βήματα ως τη μέρα σου.', 'Four steps to your day.')}</h2>
<ol class="vimata" data-vimata>{''.join(f'<li class="vima" data-vima><span class="vima-ar">{i + 1}</span><span class="vima-t">{E(v)}</span></li>' for i, v in enumerate(vimata))}</ol></div></section>
<section class="enotita" data-sxima="fotino"><div class="wrap dyo-st"><div>{etiketa(t(c, 'Πώς κλείνεις', 'How to book'))}<h2 class="titlos" data-reveal>{t(c, 'Αίτημα, όχι αυτόματη κράτηση.', 'A request, not an instant booking.')}</h2></div>
<div><p data-reveal>{t(c, 'Το νυφικό χτένισμα θέλει συνεννόηση. Στέλνεις αίτημα με την ημερομηνία που θέλεις και σε καλούμε για να κανονίσουμε τη δοκιμή και τη μέρα.', 'Bridal hair needs a conversation. Send a request with your date and we will call you to arrange the trial and the day.')}</p>
<p data-reveal>{t(c, 'Για καλοκαιρινούς γάμους, καλό είναι να επικοινωνήσεις αρκετούς μήνες νωρίτερα.', 'For summer weddings, get in touch several months ahead.')}</p></div></div></section>
{kleisimo(c, t(c, 'Πες μας την ημερομηνία σου.', 'Tell us your date.'))}'''
    return kelyfos(c, '/nyfiko-xtenisma/', t(c, f"Νυφικό χτένισμα στη Θεσσαλονίκη (Πολίχνη) | {r['onoma']}", 'Bridal hair in Thessaloniki (Polichni) | Giannis Hair Salon'),
                   t(c, 'Νυφικό χτένισμα με δοκιμή στην Πολίχνη Θεσσαλονίκης. Στείλε αίτημα ημερομηνίας online.', 'Bridal hair with a trial in Polichni, Thessaloniki. Request your date online.'), soma, 'ypiresies',
                   [{'@context': 'https://schema.org', '@type': 'Service', 'name': t(c, 'Νυφικό χτένισμα', 'Bridal hair'), 'provider': {'@id': c.tomeas + '/#salon'}}],
                   scripts=('toufes-mixani.js', 'toufes.js', 'skines.js', 'epomeno.js'), og_eikona='yp-xtenisma',
                   psixoula=[(t(c, 'Αρχική', 'Home'), '/'), (t(c, 'Υπηρεσίες', 'Services'), '/ypiresies/'), (t(c, 'Νυφικό χτένισμα', 'Bridal hair'), '/nyfiko-xtenisma/')])

def selida_douleies(c):
    r = c.r
    filtra = f'<button type="button" aria-pressed="true" data-filtro="ola">{t(c, "Όλες", "All")}</button>' + ''.join(
        f'<button type="button" aria-pressed="false" data-filtro="{g["id"]}">{E(L(c, g, "titlos"))}</button>' for g in c.yp['omades'])
    soma = sel_hero(c, t(c, 'Δουλειές μας', 'Our work'), t(c, 'Η δουλειά μας,<br class="d"> πριν και μετά.', 'Our work,<br class="d"> before and after.'),
                    t(c, 'Κουρέματα, χρώματα και χτενίσματα από το κομμωτήριο. Πάτησε μια δουλειά για να τη δεις από κοντά.', 'Cuts, colour and styles from the salon. Tap any piece to see it up close.')) + f'''
<section class="enotita" data-sxima="skoteino"><div class="wrap"><div class="filtra" role="group" aria-label="{t(c, 'Φίλτρο κατηγορίας', 'Filter by category')}" data-filtra>{filtra}</div>
<div class="douleies-plegma" data-filtro-plegma>{''.join(kartela_anartisis(c, a) for a in c.anartiseis)}</div></div></section>
{kleisimo(c)}'''
    return kelyfos(c, '/douleies/', t(c, f"Δουλειές μας: κουρέματα, βαφές, χτενίσματα | {r['onoma']}", 'Our work: cuts, colour, styling | Giannis Hair Salon'),
                   t(c, 'Πριν και μετά από το κομμωτήριο στην Πολίχνη: balayage, fade, χάλκινα χρώματα, βραδινά χτενίσματα.', 'Before and after from our salon in Polichni: balayage, fades, copper shades, evening styles.'), soma, 'douleies',
                   scripts=('toufes-mixani.js', 'toufes.js', 'skines.js', 'epomeno.js'), psixoula=[(t(c, 'Αρχική', 'Home'), '/'), (t(c, 'Δουλειές μας', 'Our work'), '/douleies/')])

def selida_anartisi(c, a):
    r = c.r
    g, s = c.ymap[a['ypiresia']]
    k = next((k for k in c.omada if k['id'] == a.get('kommotis')), None)
    tl = L(c, a, 'titlos')
    kyria = sygkrisi(c, a, lazy=False) if a.get('prin') else eikona(c, a['fotografies'][0], tl, 'an-img', lazy=False, vt=f"an-{a['slug']}")
    alles = ''.join(f'<figure class="an-foto" data-reveal>{eikona(c, f, tl, "an-img")}</figure>' for f in a.get('fotografies', [])[(0 if a.get('prin') else 1):])
    kr = f"/kratisi/?y={s['id']}" + (f"&k={k['id']}" if k else '')
    soma = f'''<section class="an-hero" data-sxima="skoteino"><div class="wrap an-plegma">
<div class="an-keim"><p class="etiketa xoro">{E(L(c, s, 'onoma'))}</p><h1 class="titlos-sel xoro">{E(tl)}</h1>
<p class="hero-lead xoro">{E(L(c, a, 'keimeno') or '')}</p>
{('<p class="an-meta xoro">' + E(L(c, k, 'onoma')) + '</p>') if k else ''}
<div class="xoro">{energeies(c, kr, t(c, 'Κλείσε το ίδιο', 'Book the same'))}</div></div>
<div class="an-kyria">{kyria}</div></div>
{f'<div class="wrap an-alles">{alles}</div>' if alles else ''}</section>
{kleisimo(c)}'''
    return kelyfos(c, a['url'], f"{tl} | {t(c, r['onoma'], 'Giannis Hair Salon')}", L(c, a, 'keimeno') or tl, soma, 'douleies',
                   [{'@context': 'https://schema.org', '@type': 'ImageGallery', 'name': tl, 'datePublished': a['imerominia']}],
                   scripts=('skines.js', 'epomeno.js'), og_eikona=a.get('meta') or a['fotografies'][0],
                   psixoula=[(t(c, 'Αρχική', 'Home'), '/'), (t(c, 'Δουλειές μας', 'Our work'), '/douleies/'), (tl, a['url'])])

def selida_omada(c):
    r = c.r
    soma = sel_hero(c, t(c, 'Η ομάδα', 'The team'), t(c, 'Γνώρισε<br class="d"> τους κομμωτές μας.', 'Meet<br class="d"> our stylists.'),
                    t(c, 'Στην online κράτηση διαλέγεις με ποιον θέλεις να κλείσεις, ή αφήνεις το σύστημα να βρει τον πρώτο διαθέσιμο.', 'When you book online, choose your stylist or let the system find the first one available.')) + f'''
<section class="enotita omada-en" data-sxima="fotino"><div class="wrap"><div class="omada-plegma">{meli(c)}</div></div></section>
{kleisimo(c)}'''
    return kelyfos(c, '/omada/', t(c, f"Η ομάδα μας | {r['onoma']}", 'Our team | Giannis Hair Salon'),
                   t(c, 'Οι κομμωτές του Κομμωτηρίου Γιάννης στην Πολίχνη. Κλείσε ραντεβού με όποιον θέλεις.', 'The stylists of Giannis Hair Salon in Polichni. Book with the one you like.'),
                   soma, 'omada', scripts=('toufes-mixani.js', 'toufes.js', 'skines.js', 'epomeno.js'), psixoula=[(t(c, 'Αρχική', 'Home'), '/'), (t(c, 'Ομάδα', 'Team'), '/omada/')])

def katalogos(c):
    r = c.r
    def yp(s):
        return {'id': s['id'], 'onoma': L(c, s, 'onoma'), 'tmimata': s['tmimata'], 'timi': s.get('timi'), 'online': s['online']}
    return {'omades': [{'id': g['id'], 'titlos': L(c, g, 'titlos_plires'), 'ypiresies': [yp(s) for s in g['ypiresies']]} for g in c.yp['omades']]
                      + [{'id': 'nyfiko', 'titlos': t(c, 'Νυφικό', 'Bridal'), 'ypiresies': [yp(c.yp['nyfiko'])]}],
            'kommotes': [{'id': k['id'], 'onoma': L(c, k, 'onoma'), 'eidikotita': L(c, k, 'eidikotita'), 'xroma': k['xroma'], 'online': k['online'],
                          'me': to_kommoti(c, k)} for k in c.omada],
            'orario': r['orario'], 'kanones': r['kanones']}

def selida_kratisi(c):
    r = c.r
    soma = f'''<section class="kr-sel" data-sxima="fotino">
<div class="wrap kr-plegma">
  <div class="kr-kefali"><p class="etiketa">{t(c, 'Online κράτηση', 'Online booking')}</p><h1 class="titlos">{t(c, 'Κλείσε το ραντεβού σου.', 'Book your appointment.')}</h1>
  <p class="kr-lead">{t(c, 'Τέσσερα βήματα, ένα λεπτό. Παίρνεις αμέσως email επιβεβαίωσης με σύνδεσμο για αλλαγή ή ακύρωση.', 'Four steps, one minute. You get a confirmation email right away, with a link to change or cancel.')}</p></div>
  <div class="kr-app" data-kratisi aria-live="polite">
    <noscript><p>{t(c, 'Για online κράτηση χρειάζεται JavaScript. Κάλεσέ μας στο', 'Online booking needs JavaScript. Call us on')} <a href="tel:{r['tilefono_e164']}">{E(r['tilefono'])}</a>.</p></noscript>
    <p class="kr-fortosi">{t(c, 'Φόρτωση…', 'Loading…')}</p>
  </div>
  <aside class="kr-synopsi" data-kr-synopsi aria-label="{t(c, 'Σύνοψη κράτησης', 'Booking summary')}"></aside>
</div>
<script type="application/json" id="kr-katalogos">{json.dumps(katalogos(c), ensure_ascii=False)}</script>
</section>'''
    return kelyfos(c, '/kratisi/', t(c, f"Online κράτηση ραντεβού | {r['onoma']}", 'Book an appointment online | Giannis Hair Salon'),
                   t(c, 'Κλείσε online ραντεβού στο Κομμωτήριο Γιάννης στην Πολίχνη: υπηρεσία, κομμωτής, ημέρα και ώρα σε ένα λεπτό.',
                     'Book online at Giannis Hair Salon in Polichni: service, stylist, day and time in one minute.'),
                   soma, 'kratisi', sxima='fotino', scripts=('diathesimotita.js', 'kratisi-api.js', 'kratisi.js'),
                   psixoula=[(t(c, 'Αρχική', 'Home'), '/'), (t(c, 'Κράτηση', 'Booking'), '/kratisi/')])

def selida_allagi(c):
    r = c.r
    soma = f'''<section class="kr-sel" data-sxima="fotino"><div class="wrap steno">
<p class="etiketa">{t(c, 'Η κράτησή μου', 'My booking')}</p><h1 class="titlos">{t(c, 'Αλλαγή ή ακύρωση', 'Change or cancel')}</h1>
<div class="kr-app" data-allagi aria-live="polite"><p class="kr-fortosi">{t(c, 'Φόρτωση…', 'Loading…')}</p></div>
<script type="application/json" id="kr-katalogos">{json.dumps(katalogos(c), ensure_ascii=False)}</script>
<p class="simeiosi">{t(c, f"Αλλαγή ή ακύρωση online γίνεται έως {r['kanones']['akyrosi_ores']} ώρες πριν από το ραντεβού. Αργότερα, κάλεσέ μας στο", f"You can change or cancel online up to {r['kanones']['akyrosi_ores']} hours before your appointment. After that, call us on")} <a href="tel:{r['tilefono_e164']}">{E(r['tilefono'])}</a>.</p>
</div></section>'''
    return kelyfos(c, '/kratisi/allagi/', t(c, f"Αλλαγή ή ακύρωση κράτησης | {r['onoma']}", 'Change or cancel a booking | Giannis Hair Salon'),
                   t(c, 'Αλλαγή ή ακύρωση online κράτησης.', 'Change or cancel an online booking.'), soma,
                   'kratisi', sxima='fotino', scripts=('diathesimotita.js', 'kratisi-api.js', 'kratisi.js'))

def selida_epikoinonia(c):
    r = c.r
    soma = sel_hero(c, t(c, 'Επικοινωνία', 'Contact'), t(c, 'Μαυρομιχάλη 15,<br class="d"> Πολίχνη.', '15 Mavromichali St.,<br class="d"> Polichni.'),
                    t(c, 'Στη γωνία με την Ευκλείδη, στον Άγιο Παντελεήμονα. Τηλέφωνο', 'On the corner of Efkleidou St., in Agios Panteleimonas. Phone') +
                    f' <a href="tel:{r["tilefono_e164"]}">{E(r["tilefono"])}</a>.') + f'''
<section class="enotita" data-sxima="fotino"><div class="wrap dyo-st">
<div>{etiketa(t(c, 'Πρόσβαση', 'Access'))}<p data-reveal>{E(L(c, r, 'prosvasi_simeiosi'))}</p>{etiketa(t(c, 'Πληρωμές', 'Payment'))}<p data-reveal>{E(L(c, r, 'pliromes'))}.</p></div>
<div>{etiketa(t(c, 'Παροχές', 'Amenities'))}<ul class="paroxes">{''.join(f'<li data-reveal>{E(p)}</li>' for p in L(c, r, 'paroxes'))}</ul></div></div></section>'''
    soma = soma.replace('<section class="enotita" data-sxima="fotino">', epafi(c, etik=t(c, 'Μήνυμα και χάρτης', 'Message and map')) + '\n<section class="enotita" data-sxima="fotino">', 1)
    return kelyfos(c, '/epikoinonia/', t(c, f"Επικοινωνία, ωράριο, χάρτης | {r['onoma']}", 'Contact, opening hours, map | Giannis Hair Salon'),
                   t(c, f"Κομμωτήριο Γιάννης, {r['odos']}, {r['perioxi']}. Τηλέφωνο {r['tilefono']}. Τρίτη–Παρασκευή 09:00–21:00, Σάββατο 09:00–17:00.",
                     f"Giannis Hair Salon, {r['odos_en']}, {r['perioxi_en']}. Phone {r['tilefono']}. Tuesday–Friday 09:00–21:00, Saturday 09:00–17:00."),
                   soma, 'epikoinonia', scripts=('toufes-mixani.js', 'toufes.js', 'skines.js', 'epomeno.js', 'forma.js'),
                   psixoula=[(t(c, 'Αρχική', 'Home'), '/'), (t(c, 'Επικοινωνία', 'Contact'), '/epikoinonia/')])

def selida_keimenou(c, path, titlos, perigrafi, enotites):
    r = c.r
    s = ''.join(f'<h2 class="ypotitlos">{E(h)}</h2>' + ''.join(f'<p>{p}</p>' for p in ps) for h, ps in enotites)
    soma = f'''<section class="enotita keimeno-sel" data-sxima="fotino"><div class="wrap steno"><p class="etiketa">{E(t(c, r['onoma'], 'Giannis Hair Salon'))}</p>
<h1 class="titlos">{E(titlos)}</h1>{s}<p class="simeiosi">{t(c, 'Τελευταία ενημέρωση', 'Last updated')}: {date.today().strftime('%d/%m/%Y')}</p></div></section>'''
    return kelyfos(c, path, f"{titlos} | {t(c, r['onoma'], 'Giannis Hair Salon')}", perigrafi, soma, sxima='fotino',
                   psixoula=[(t(c, 'Αρχική', 'Home'), '/'), (titlos, path)])

def selides_nomikes(c):
    r = c.r; k = r['kanones']
    tel = f'<a href="tel:{r["tilefono_e164"]}">{E(r["tilefono"])}</a>'
    mail = f'<a href="mailto:{r["email"]}">{E(r["email"])}</a>'
    nom = f'<span lang="el">{E(r["nomiko"])}</span>'
    oroi = t(c, [
        ('Κράτηση', [f'Η online κράτηση επιβεβαιώνεται αμέσως με email. Το νυφικό, το βραδινό χτένισμα και οι υπηρεσίες άνω των {k["aitima_pano_apo_lepta"] // 60} ωρών είναι αίτημα που επιβεβαιώνει το κομμωτήριο.',
                     f'Κάθε κινητό μπορεί να έχει έως {k["energes_ana_kinito"]} ενεργές κρατήσεις. Online κλείνεις έως {k["orizontas_imeres"]} ημέρες μπροστά και τουλάχιστον {k["proeidopoiisi_lepta"] // 60} ώρες πριν.']),
        ('Αλλαγή και ακύρωση', [f'Αλλαγή ή ακύρωση από τον σύνδεσμο του email, έως {k["akyrosi_ores"]} ώρες πριν. Αργότερα, τηλεφωνικά στο {tel}.']),
        ('Τιμή', ['Η τελική τιμή εξαρτάται από το μήκος, την πυκνότητα και την κατάσταση των μαλλιών και συζητιέται πριν ξεκινήσει η εργασία.']),
        ('Μη εμφάνιση', ['Αν δεν μπορείς να έρθεις, ακύρωσε ώστε να δοθεί η ώρα σε άλλον. Μετά από δύο μη εμφανίσεις, οι νέες κρατήσεις γίνονται αίτημα.']),
    ], [
        ('Booking', [f'Online bookings are confirmed by email straight away. Bridal hair, evening styles and services longer than {k["aitima_pano_apo_lepta"] // 60} hours are requests that the salon confirms.',
                     f'Each mobile number can hold up to {k["energes_ana_kinito"]} active bookings. You can book online up to {k["orizontas_imeres"]} days ahead and at least {k["proeidopoiisi_lepta"] // 60} hours before.']),
        ('Changes and cancellations', [f'Use the link in your email to change or cancel, up to {k["akyrosi_ores"]} hours before. After that, please call {tel}.']),
        ('Price', ['The final price depends on the length, density and condition of the hair and is agreed before we start.']),
        ('No-shows', ['If you cannot make it, please cancel so the slot can go to someone else. After two no-shows, new bookings become requests.']),
    ])
    aporrito = t(c, [
        ('Υπεύθυνος επεξεργασίας', [f'{E(r["onoma"])} ({nom}), {dieythynsi(c, False)}. Επικοινωνία: {tel}, {mail}.']),
        ('Τι συλλέγουμε και γιατί', ['Για την κράτηση: ονοματεπώνυμο, κινητό, email, την υπηρεσία, την ώρα και ό,τι γράψεις στη σημείωση. Τα χρησιμοποιούμε μόνο για να κλείσουμε, να επιβεβαιώσουμε, να υπενθυμίσουμε ή να αλλάξουμε το ραντεβού σου.',
                                     'Μηνύματα για προσφορές στέλνουμε μόνο αν το επιλέξεις χωριστά, και ανακαλείς όποτε θέλεις.']),
        ('Πού φυλάσσονται και για πόσο', ['Στον λογαριασμό Google του κομμωτηρίου (Google Drive, Google Calendar). Διατηρούνται 24 μήνες από την τελευταία επίσκεψη και μετά διαγράφονται.']),
        ('Τα δικαιώματά σου', [f'Πρόσβαση, διόρθωση, διαγραφή, περιορισμός, φορητότητα και εναντίωση: στείλε μας στο {mail}. Μπορείς επίσης να απευθυνθείς στην Αρχή Προστασίας Δεδομένων Προσωπικού Χαρακτήρα (dpa.gr).']),
        ('Cookies', ['Ο ιστότοπος δεν χρησιμοποιεί cookies παρακολούθησης. Ο χάρτης Google φορτώνει μόνο αν τον ανοίξεις εσύ.']),
    ], [
        ('Data controller', [f'Giannis Hair Salon ({nom}), {dieythynsi(c, False)}. Contact: {tel}, {mail}.']),
        ('What we collect and why', ['For a booking: name, mobile number, email, the service, the time and anything you write in the note. We use them only to book, confirm, remind you of or change your appointment.',
                                     'We only send offers if you opt in separately, and you can withdraw at any time.']),
        ('Where it is kept and for how long', ["In the salon's Google account (Google Drive, Google Calendar). It is kept for 24 months after your last visit and then deleted."]),
        ('Your rights', [f'Access, rectification, erasure, restriction, portability and objection: write to {mail}. You can also contact the Hellenic Data Protection Authority (dpa.gr).']),
        ('Cookies', ['This website uses no tracking cookies. The Google map only loads if you open it.']),
    ])
    prosv = t(c, [
        ('Δέσμευση', ['Επιδιώκουμε συμμόρφωση με το πρότυπο WCAG 2.1 επιπέδου ΑΑ: αντίθεση χρωμάτων, πλοήγηση με πληκτρολόγιο, εναλλακτικά κείμενα, σεβασμό της ρύθμισης «λιγότερη κίνηση».']),
        ('Κίνηση', ['Με το κουμπί «Παύση κινήσεων» στο κάτω μέρος κάθε σελίδας σταματούν όλες οι κινήσεις. Αν η συσκευή σου έχει ενεργή τη ρύθμιση «λιγότερη κίνηση», το περιεχόμενο εμφανίζεται εξαρχής στατικά.']),
        ('Επικοινωνία', [f'Αν κάτι δεν λειτουργεί για σένα, πες μας στο {tel} ή στο {mail} και θα το διορθώσουμε.']),
    ], [
        ('Commitment', ['We aim to meet WCAG 2.1 level AA: colour contrast, keyboard navigation, text alternatives and respect for the “reduce motion” setting.']),
        ('Motion', ['The “Pause animations” button at the bottom of every page stops all motion. If your device has “reduce motion” turned on, content is static from the start.']),
        ('Contact', [f'If something does not work for you, tell us on {tel} or at {mail} and we will fix it.']),
    ])
    return [
        ('/oroi-kratiseon/', selida_keimenou(c, '/oroi-kratiseon/', t(c, 'Όροι κρατήσεων', 'Booking terms'), t(c, 'Όροι online κρατήσεων, αλλαγών και ακυρώσεων.', 'Terms for online bookings, changes and cancellations.'), oroi)),
        ('/aporrito/', selida_keimenou(c, '/aporrito/', t(c, 'Απόρρητο και cookies', 'Privacy and cookies'), t(c, 'Πώς χρησιμοποιούμε τα στοιχεία της κράτησής σου.', 'How we use your booking details.'), aporrito)),
        ('/prosvasimotita/', selida_keimenou(c, '/prosvasimotita/', t(c, 'Δήλωση προσβασιμότητας', 'Accessibility statement'), t(c, 'Δήλωση προσβασιμότητας του ιστότοπου.', 'Accessibility statement for this website.'), prosv)),
    ]

def selida_404(c):
    soma = sel_hero(c, '404', t(c, 'Αυτή η σελίδα<br class="d"> πήγε για κούρεμα.', 'This page<br class="d"> went for a haircut.'),
                    t(c, 'Δεν τη βρήκαμε. Δοκίμασε την αρχική ή κλείσε απευθείας ραντεβού.', 'We could not find it. Try the home page or book directly.'),
                    f'<div class="energeies"><a class="btn" href="{u(c, "/kratisi/")}">{t(c, "Κλείσε ραντεβού", "Book now")}</a><a class="syndesmos" href="{u(c, "/")}">{t(c, "Αρχική ›", "Home ›")}</a></div>')
    return kelyfos(c, '/404.html', t(c, 'Η σελίδα δεν βρέθηκε | Κομμωτήριο Γιάννης', 'Page not found | Giannis Hair Salon'), t(c, 'Η σελίδα δεν βρέθηκε.', 'Page not found.'), soma, scripts=('toufes-mixani.js', 'toufes.js'))

# ───────────────────────── κύρια ροή ─────────────────────────

def selides_glossas(c):
    sel = [('/', selida_arxiki(c)), ('/ypiresies/', selida_ypiresies(c)), ('/nyfiko-xtenisma/', selida_nyfiko(c)),
           ('/douleies/', selida_douleies(c)), ('/omada/', selida_omada(c)), ('/kratisi/', selida_kratisi(c)),
           ('/kratisi/allagi/', selida_allagi(c)), ('/epikoinonia/', selida_epikoinonia(c))]
    sel += [selida_omadas_ypiresion(c, g) for g in c.yp['omades']]
    sel += [(x['url'], selida_anartisi(c, x)) for x in c.anartiseis]
    sel += selides_nomikes(c)
    return sel

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=str(RIZA / '_site'))
    ap.add_argument('--base', default='')
    ap.add_argument('--tomeas', default='')
    ap.add_argument('--dedomena', default='')
    ap.add_argument('--meson', default='')
    a = ap.parse_args()
    pigi = Path(a.dedomena) if a.dedomena else RIZA / 'periexomeno'
    def fortose(f):
        p = pigi / f
        if not p.exists():
            p = RIZA / 'periexomeno' / f
        return json.loads(p.read_text(encoding='utf-8'))
    c = Ctx()
    c.r = fortose('rythmiseis.json')
    c.yp = fortose('ypiresies.json')
    c.omada = fortose('omada.json')
    c.kritikes = [k for k in fortose('kritikes.json') if k.get('emfanisi', True)]
    c.base = a.base.rstrip('/')
    c.tomeas = (a.tomeas or (('https://' + c.r['tomeas']) if c.r.get('tomeas') else 'http://localhost:8000')).rstrip('/')
    if c.tomeas.startswith('http://') and 'localhost' not in c.tomeas: c.tomeas = 'https://' + c.tomeas[7:]   # το Pages δίνει http· σερβίρει https
    # έκδοση αρχείων = αποτύπωμα περιεχομένου: κάθε αλλαγή σε CSS/JS παίρνει νέα διεύθυνση, άρα όχι παλιό CSS από την κρυφή μνήμη
    import hashlib
    hs = hashlib.sha1()
    for f in sorted((RIZA / 'static').rglob('*')):
        if f.is_file() and f.suffix in ('.css', '.js', '.json', '.svg'): hs.update(f.read_bytes())
    c.ekdosi = hs.hexdigest()[:10]
    c.ymap = ypiresia_by_id(c)
    pr = RIZA / 'meson' / 'eikones' / 'prosorines.json'
    c.prosorines = json.loads(pr.read_text()) if pr.exists() else []
    an = [x for x in fortose('anartiseis.json') if x.get('katastasi', 'Δημοσιευμένη') == 'Δημοσιευμένη' and x.get('synainesi', True)]
    an.sort(key=lambda x: x['imerominia'], reverse=True)
    for x in an:
        x['slug'] = x.get('slug') or slugify(x.get('titlos_en') or x['titlos'])
        x['url'] = f"/douleies/{x['imerominia'][:4]}/{x['slug']}/"
        if x['ypiresia'] not in c.ymap:
            sys.exit(f"Ανάρτηση «{x['titlos']}»: άγνωστη υπηρεσία {x['ypiresia']}")
    c.anartiseis = an

    out = Path(a.out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    oles = {}
    for lang in ('el', 'en'):
        c.lang = lang
        sel = selides_glossas(c)
        oles[lang] = [p for p, _ in sel]
        riza = out / 'en' if lang == 'en' else out
        for p, h in sel:
            d = riza / p.strip('/') if p != '/' else riza
            d.mkdir(parents=True, exist_ok=True)
            (d / 'index.html').write_text(h, encoding='utf-8')
        if lang == 'el':
            (out / '404.html').write_text(selida_404(c), encoding='utf-8')
    shutil.copytree(RIZA / 'static', out / 'static')
    for lang in ('el', 'en'):
        c.lang = lang
        (out / 'static' / f"katalogos{'-en' if lang == 'en' else ''}.json").write_text(json.dumps(katalogos(c), ensure_ascii=False), encoding='utf-8')
    shutil.copytree(RIZA / 'meson', out / 'meson')
    if a.meson and Path(a.meson).exists():
        shutil.copytree(a.meson, out / 'meson', dirs_exist_ok=True)
    # Πίνακας διαχείρισης ως σελίδα του ιστότοπου (/diaxeirisi/): το ίδιο Index.html με το Apps Script.
    # Με api_url μιλά με το web app· χωρίς, τρέχει σε δοκιμαστική λειτουργία με δεδομένα στον περιηγητή.
    c.lang = 'el'
    pin = (RIZA / 'diaxeirisi' / 'Index.html').read_text(encoding='utf-8').replace('<base target="_top">\n', '')
    pcfg = json.dumps({'base': c.base, 'v': c.ekdosi, 'api': c.r.get('api_url', ''), 'kleidi': c.r.get('api_kleidi', ''), 'tomeas': c.tomeas,
                       'anartiseis': [{k: a.get(k) for k in ('id', 'imerominia', 'titlos', 'keimeno', 'titlos_en', 'keimeno_en', 'ypiresia', 'kommotis', 'katastasi')} for a in c.anartiseis]}, ensure_ascii=False)
    pin = pin.replace('<div id="app"></div>', f'<div id="app"></div>\n<script>window.PINAKAS={pcfg}</script>\n'
                      f'<script src="{c.base}/static/diathesimotita.js?v={c.ekdosi}"></script>\n<script src="{c.base}/static/pinakas-epideixi.js?v={c.ekdosi}"></script>', 1)
    pin = pin.replace('<head>', f'<head>\n<link rel="icon" href="{c.base}/static/favicon.svg" type="image/svg+xml">', 1)
    (out / 'diaxeirisi').mkdir(parents=True, exist_ok=True)
    (out / 'diaxeirisi' / 'index.html').write_text(pin, encoding='utf-8')
    simera = date.today().isoformat()
    xml = ''
    for p in oles['el']:
        if p.startswith('/kratisi/allagi'):
            continue
        alt = f'<xhtml:link rel="alternate" hreflang="el" href="{c.tomeas}{p}"/><xhtml:link rel="alternate" hreflang="en" href="{c.tomeas}/en{p}"/>'
        xml += f'<url><loc>{c.tomeas}{p}</loc><lastmod>{simera}</lastmod>{alt}</url><url><loc>{c.tomeas}/en{p}</loc><lastmod>{simera}</lastmod>{alt}</url>'
    (out / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                                     f'xmlns:xhtml="http://www.w3.org/1999/xhtml">{xml}</urlset>', encoding='utf-8')
    robots = 'User-agent: *\nDisallow: /\n' if c.r.get('dokimastiko') else \
        f'User-agent: *\nAllow: /\nDisallow: /kratisi/allagi/\nDisallow: /en/kratisi/allagi/\nDisallow: /diaxeirisi/\n\nSitemap: {c.tomeas}/sitemap.xml\n'
    (out / 'robots.txt').write_text(robots, encoding='utf-8')
    if c.r.get('tomeas'):
        (out / 'CNAME').write_text(c.r['tomeas'] + '\n', encoding='utf-8')
    (out / '.nojekyll').write_text('', encoding='utf-8')
    print(f"Σελίδες: {len(oles['el'])} × 2 γλώσσες + 404 · αναρτήσεις: {len(an)} · έξοδος: {out}")
    prosorina = [x['titlos'] for x in an if x.get('prosorini')] + [k['onoma'] for k in c.omada if k.get('prosorino')]
    if prosorina:
        print('ΠΡΟΣΟΧΗ: προσωρινό περιεχόμενο, αντικαθίσταται πριν από τη δημόσια έκδοση:', ', '.join(prosorina))

if __name__ == '__main__':
    main()

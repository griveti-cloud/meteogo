#!/usr/bin/env python3
"""
smoke_test_prod.py — Vérification du site EN PRODUCTION après déploiement.

Complément de check_deploy.py (qui teste les fichiers locaux avant deploy).
Ce script teste les URLs réelles servies par Cloudflare : il attrape les
problèmes qui n'apparaissent qu'en prod (config worker, redirections,
propagation cache, headers).

Tourne dans le job smoke-test de la CI (après deploy), ou à la main :
    python3 smoke_test_prod.py                      # production (lib/sites.py)
    python3 smoke_test_prod.py https://…workers.dev # site de test
Sur le site de test, robots.txt et l'en-tête X-Robots-Tag doivent au
contraire interdire l'indexation. Les adresses des langues non publiées
(lib/sites.py) sont ignorées.

Exit 0 si tout OK, exit 1 si au moins une erreur (alerte CI).
"""
import sys
import re
import urllib.request
import urllib.error

from lib.sites import site_url, is_active

CANON = site_url()                      # domaine des adresses canoniques
BASE = (sys.argv[1] if len(sys.argv) > 1 else CANON).rstrip('/')
TEST = BASE != CANON                    # site de test (adresse provisoire)
_PREFIX_LANG = {'/en/': 'en', '/us/': 'en-us', '/es/': 'es', '/de/': 'de'}


def publiee(url):
    """Faux pour une adresse d'une langue non publiée (lib/sites.py)."""
    path = url.replace(BASE, '')
    return all(is_active(l) for p, l in _PREFIX_LANG.items() if path.startswith(p))

ERRORS = []
WARNINGS = []
OKS = 0

def err(msg):  ERRORS.append(f"❌ {msg}")
def warn(msg): WARNINGS.append(f"⚠️  {msg}")
def ok(msg):
    global OKS
    OKS += 1
    print(f"  ✅ {msg}")

def fetch(url, follow=True, timeout=15):
    """Retourne (status_code, final_url, body) ; suit ou non les redirects."""
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):
            return None
    opener = urllib.request.build_opener() if follow else \
             urllib.request.build_opener(NoRedirect)
    req = urllib.request.Request(url, headers={
        'User-Agent': 'Mozilla/5.0 (smoke-test MeteoGo CI)',
        'Accept-Encoding': 'identity',
    })
    try:
        r = opener.open(req, timeout=timeout)
        body = r.read().decode('utf-8', errors='replace')
        return r.status, r.geturl(), body
    except urllib.error.HTTPError as e:
        return e.code, url, ''
    except Exception as e:
        return None, url, str(e)

def internal_html_links(html):
    return [m for m in re.findall(r'href="([^"]+)"', html)
            if m.endswith('.html') and '://' not in m]

print("\n=== smoke_test_prod.py — Vérification production ===\n")

# ── 1. Pages clés répondent 200 (servies directement, pas de redirect) ───────
print("1. URLs clés servies en 200")
DIRECT_200 = [
    f'{BASE}/',
    f'{BASE}/meilleure-periode-paris',
    f'{BASE}/paris-meteo-juillet',
    f'{BASE}/en/best-time-to-visit-paris',
    f'{BASE}/de/beste-reisezeit-bali',
    f'{BASE}/es/mejor-epoca-paris',
    f'{BASE}/ou-partir-en-mai',
    f'{BASE}/meilleures-destinations-meteo',
    f'{BASE}/a-propos',
    f'{BASE}/methodologie',
    f'{BASE}/app',
    f'{BASE}/destinations',
]
DIRECT_200 = [u for u in DIRECT_200 if publiee(u)]
for url in DIRECT_200:
    status, final, _ = fetch(url, follow=False)
    if status == 200:
        ok(f"200: {url.replace(BASE,'') or '/'}")
    elif status in (301, 302, 307, 308):
        err(f"{url.replace(BASE,'')}: redirige {status} → {final} "
            f"(devrait servir 200 directement)")
    else:
        err(f"{url.replace(BASE,'')}: HTTP {status}")

# ── 2. Canonical == URL servie (sans .html, pas de redirect) ─────────────────
print("\n2. Canonical cohérent (sans .html)")
CANON_CHECK = [
    (f'{BASE}/meilleure-periode-paris', f'{CANON}/meilleure-periode-paris'),
    (f'{BASE}/paris-meteo-juillet', f'{CANON}/paris-meteo-juillet'),
    (f'{BASE}/ou-partir-en-mai', f'{CANON}/ou-partir-en-mai'),
    (f'{BASE}/a-propos', f'{CANON}/a-propos'),
    (f'{BASE}/', f'{CANON}/'),
    (f'{BASE}/app', f'{CANON}/app'),
    (f'{BASE}/destinations', f'{CANON}/destinations'),
]
for url, expected in CANON_CHECK:
    status, _, body = fetch(url)
    if status != 200:
        err(f"{url.replace(BASE,'')}: HTTP {status} (canonical non vérifiable)")
        continue
    m = re.search(r'rel="canonical" href="([^"]+)"', body)
    if not m:
        err(f"{url.replace(BASE,'')}: canonical absent")
    elif '.html' in m.group(1):
        err(f"{url.replace(BASE,'')}: canonical .html ({m.group(1)})")
    elif m.group(1) != expected:
        warn(f"{url.replace(BASE,'')}: canonical {m.group(1)} (attendu {expected})")
    else:
        ok(f"canonical OK: {url.replace(BASE,'')}")

# ── 3. Format V6 présent sur les fiches annuelles ────────────────────────────
print("\n3. Format V6 en prod (anti-régression)")
V6_MARKERS = ['decider-grid', 'verdict-note', 'method-mini']
V6_URLS = [
    f'{BASE}/meilleure-periode-paris',
    f'{BASE}/en/best-time-to-visit-paris',
    f'{BASE}/de/beste-reisezeit-bali',
]
V6_URLS = [u for u in V6_URLS if publiee(u)]
for url in V6_URLS:
    status, _, body = fetch(url)
    if status != 200:
        err(f"{url.replace(BASE,'')}: HTTP {status}")
        continue
    # fiches françaises à la charte MeteoGo (lib/fiche_page.py) : autres repères
    fr = '/meilleure-periode-' in url
    markers = ['fi-verdict', 'fi-tableau', 'id="planifier"'] if fr else V6_MARKERS
    missing = [m for m in markers if m not in body]
    if missing:
        err(f"{url.replace(BASE,'')}: RÉGRESSION — repères absents {missing}")
    else:
        ok(f"V6 OK: {url.replace(BASE,'')}")

# ── 4. Liens .html internes = 0 (anti redirect en masse) ─────────────────────
print("\n4. Liens .html internes = 0")
LINK_URLS = [
    f'{BASE}/meilleure-periode-paris',
    f'{BASE}/ou-partir-en-mai',
    f'{BASE}/',
    f'{BASE}/destinations',
]
for url in LINK_URLS:
    status, _, body = fetch(url)
    if status != 200:
        continue
    links = internal_html_links(body)
    if links:
        err(f"{url.replace(BASE,'')}: {len(links)} liens .html internes "
            f"(ex: {links[0]}) → 307")
    else:
        ok(f"0 lien .html: {url.replace(BASE,'')}")

# ── 5. Sitemaps : index OK, pas de vieux sitemap-{lang}.xml ──────────────────
print("\n5. Sitemaps")
status, _, body = fetch(f'{BASE}/sitemap-index.xml')
if status == 200 and '<sitemapindex' in body:
    n = body.count('<sitemap>')
    ok(f"sitemap-index.xml: {n} sitemaps")
else:
    err(f"sitemap-index.xml: HTTP {status}")
# Vieux sitemap doit être 404
status, _, _ = fetch(f'{BASE}/sitemap-fr.xml', follow=False)
if status == 404:
    ok("sitemap-fr.xml → 404 (vieux sitemap supprimé)")
else:
    warn(f"sitemap-fr.xml → HTTP {status} (devrait être 404 : doublon résiduel)")

# ── 6. robots.txt autorise Googlebot ─────────────────────────────────────────
print("\n6. robots.txt")
status, _, body = fetch(f'{BASE}/robots.txt')
if TEST:
    # Site de test : rien ne doit être indexé
    if status == 200 and re.search(r'^Disallow:\s*/\s*$', body, re.MULTILINE):
        ok("robots.txt (test) : exploration interdite")
    else:
        err(f"robots.txt (test) : HTTP {status}, l'exploration devrait être interdite")
    try:
        h = urllib.request.urlopen(urllib.request.Request(f'{BASE}/', headers={'User-Agent': 'Mozilla/5.0 (smoke-test MeteoGo CI)'}), timeout=15).headers
        if 'noindex' in (h.get('X-Robots-Tag') or ''):
            ok("X-Robots-Tag (test) : noindex")
        else:
            err("X-Robots-Tag (test) : noindex absent")
    except Exception as e:
        err(f"X-Robots-Tag (test) : {e}")
elif status == 200:
    # Googlebot ne doit PAS être bloqué globalement
    if re.search(r'User-agent:\s*Googlebot\s*\nDisallow:\s*/\s*$', body, re.MULTILINE):
        err("robots.txt: Googlebot bloqué (Disallow: /) !")
    elif 'Sitemap:' in body:
        ok("robots.txt: Googlebot autorisé + Sitemap déclaré")
    else:
        warn("robots.txt: pas de directive Sitemap")
else:
    err(f"robots.txt: HTTP {status}")

# ── 6 bis. Accueil MeteoGo : phrase-moteur et données du moteur ─────────────
print("\n6 bis. Accueil")
status, _, body = fetch(f'{BASE}/')
if status == 200 and 'id="mg-form-ou"' in body and 'id="mg-donnees"' in body:
    m = re.search(r'src="(/js/accueil\.js[^"]*)"', body)
    js_status = fetch(f'{BASE}{m.group(1)}')[0] if m else None
    if js_status == 200:
        ok("accueil : formulaire, données et script présents")
    else:
        err(f"accueil : script accueil.js HTTP {js_status}")
else:
    err(f"accueil : HTTP {status} ou formulaire absent")

# ── 7. Sécurité : libellés des conseils du Canada (source unique depuis le 14/12/2026) ──
print("\n7. Cohérence sécurité (classement)")
status, _, body = fetch(f'{BASE}/ou-partir-en-mai')
if status == 200:
    m = re.search(r'src="(/js/date-engine\.js[^"]*)"', body)
    js_status, _, js = fetch(f'{BASE}{m.group(1)}') if m else (0, None, '')
    n_rows = body.count('class="mo-ligne"')
    anciens = [t for t in ('Vigilance renforcée', 'Formellement déconseillé', 'Avertissement sur certaines zones') if t in body]
    if js_status == 200 and n_rows >= 10 and not anciens:
        ok(f"classement (moteur par dates): script chargé, {n_rows} lignes, libellés à jour")
    else:
        err(f"classement (moteur par dates): script {js_status}, {n_rows} lignes, anciens libellés {anciens}")
else:
    warn(f"ou-partir-en-mai: HTTP {status}")

# ── 8. Version en ligne (version.json) ───────────────────────────────────────
print("\n8. Version en ligne")
import os as _os, json as _json
status, _, body = fetch(f'{BASE}/version.json')
if status == 200:
    try:
        _v = _json.loads(body)
        attendu = _os.environ.get('COMMIT_ATTENDU', '')
        if attendu and _v.get('commit') != attendu:
            err(f"version.json : commit en ligne {_v.get('commit', '')[:8]}, attendu {attendu[:8]}")
        else:
            ok(f"version.json : commit {_v.get('commit', '')[:8]}, données {_v.get('donnees')}, moteur {_v.get('moteur')}")
    except ValueError:
        err("version.json illisible")
else:
    err(f"version.json : HTTP {status}")

# ── 9. Carte et widgets intégrables ailleurs (CSP : frame-ancestors *) ──────
print("\n9. Pages intégrables")
import urllib.request as _ur
for _chemin in ('/carte', '/widget/paris-large'):
    try:
        _r = _ur.urlopen(_ur.Request(f'{BASE}{_chemin}', headers={'User-Agent': 'Mozilla/5.0 (smoke-test MeteoGo CI)'}), timeout=15)
        _csp = _r.headers.get('Content-Security-Policy', '')
        _xfo = _r.headers.get('X-Frame-Options', '')
        if 'frame-ancestors *' in _csp and 'default-src' in _csp and not _xfo:
            ok(f"{_chemin} : intégrable, CSP complète")
        else:
            err(f"{_chemin} : CSP « {_csp[:40]}… », X-Frame-Options « {_xfo} »")
    except Exception as _e:
        err(f"{_chemin} : {_e}")

# ── Résumé ────────────────────────────────────────────────────────────────────
print(f"\n{'='*55}")
print(f"{OKS} checks OK")
if WARNINGS:
    for w in WARNINGS:
        print(w)
if ERRORS:
    for e in ERRORS:
        print(e)
    print(f"\n❌ {len(ERRORS)} erreur(s) en production !")
    sys.exit(1)
elif WARNINGS:
    print(f"\n⚠️  {len(WARNINGS)} avertissement(s) — site fonctionnel")
    sys.exit(0)
else:
    print("\n✅ Production saine — tous les checks passent")
    sys.exit(0)

#!/usr/bin/env python3
"""
check_deploy.py — Vérification post-déploiement de cohérence cross-surfaces.

Lance après chaque modification de scoring, emoji ou logique d'affichage.
Usage : python3 check_deploy.py
"""
import csv, json, re, sys, os, importlib
from lib.sites import url as _s_url, origin_regex as _s_origin_re, is_active as _s_is_active
sys.path.insert(0, os.path.dirname(__file__))

ERRORS = []
WARNINGS = []

def err(msg):  ERRORS.append(f"❌ {msg}")
def warn(msg): WARNINGS.append(f"⚠️  {msg}")
def ok(msg):   print(f"  ✅ {msg}")

# ── Helpers ──────────────────────────────────────────────────────────────────

def get_score_in_page(filepath, slug=None):
    """Extrait le premier score /10 d'une page HTML."""
    try:
        content = open(filepath, encoding='utf-8').read()
        # fiche mensuelle à la charte MeteoGo : note en tête de page, écrite à la française
        m = re.search(r'class="mg-note fm-note">(\d+),(\d)', content)
        if m:
            return float(f'{m.group(1)}.{m.group(2)}')
        m = re.search(r'(\d\.\d)/10', content)
        return float(m.group(1)) if m else None
    except FileNotFoundError:
        return None

def get_emoji_in_table(filepath):
    """Extrait les emojis de la première colonne du tableau climatique."""
    try:
        content = open(filepath, encoding='utf-8').read()
        rows = re.findall(r'<tr class="[^"]+"[^>]*><td>([^<]+)</td>', content)
        return [r.split()[0] for r in rows[:12] if r]
    except FileNotFoundError:
        return []

def get_csv_score(climate_rows, slug, mois):
    for r in climate_rows:
        if r['slug'] == slug and r['mois'] == mois:
            return float(r['score'])
    return None

# ── Charger les données de référence ────────────────────────────────────────

print("\n=== check_deploy.py — Vérification cohérence cross-surfaces ===\n")

climate = list(csv.DictReader(open('data/climate.csv', encoding='utf-8-sig')))
dests   = list(csv.DictReader(open('data/destinations.csv', encoding='utf-8-sig')))

# ── 1. SCORING : cohérence CSV → pages statiques ────────────────────────────
print("1. Scoring CSV → pages statiques")

test_cases = [
    ('tokyo',    'Juillet', 'tokyo-meteo-juillet.html',       'en/tokyo-weather-july.html'),
    ('bangkok',  'Juillet', 'bangkok-meteo-juillet.html',     'en/bangkok-weather-july.html'),
    ('paris',    'Juillet', 'paris-meteo-juillet.html',       'en/paris-weather-july.html'),
    ('dubai',    'Juillet', 'dubai-meteo-juillet.html',       'en/dubai-weather-july.html'),
    ('guyane',   'Juin',    'guyane-meteo-juin.html',         'en/french-guiana-weather-june.html'),
]

for slug, mois, fr_page, en_page in test_cases:
    csv_score = get_csv_score(climate, slug, mois)
    if csv_score is None:
        warn(f"{slug}/{mois}: absent de climate.csv")
        continue
    # FR page
    fr_score = get_score_in_page(fr_page)
    if fr_score is None:
        warn(f"{fr_page}: introuvable ou pas de score")
    elif abs(fr_score - csv_score) > 0.05:
        err(f"{slug}/{mois}: CSV={csv_score} ≠ FR page={fr_score}")
    else:
        ok(f"{slug}/{mois}: CSV={csv_score} == FR={fr_score}")
    # EN page
    en_score = get_score_in_page(en_page)
    if en_score and abs(en_score - csv_score) > 0.05:
        err(f"{slug}/{mois}: CSV={csv_score} ≠ EN page={en_score}")

# ── 2. SCORING : 5 langues cohérentes entre elles ───────────────────────────
print("\n2. Cohérence scores entre langues")

lang_files = {
    'FR': 'tokyo-meteo-juillet.html',
    'EN': 'en/tokyo-weather-july.html',
    'ES': 'es/tokio-clima-julio.html',
    'DE': 'de/tokyo-wetter-juli.html',
    'US': 'us/tokyo-weather-july.html',
}
scores_by_lang = {}
for lang, f in lang_files.items():
    s = get_score_in_page(f)
    if s: scores_by_lang[lang] = s

if len(set(scores_by_lang.values())) == 1:
    ok(f"Tokyo juillet: {list(scores_by_lang.values())[0]} identique sur {list(scores_by_lang.keys())}")
elif scores_by_lang:
    err(f"Tokyo juillet scores divergent : {scores_by_lang}")

# ── 3. EMOJIS : cohérence Python (static) vs logique attendue ────────────────
print("\n3. Emojis — pages statiques")

from lib.common import weather_emoji, _classify_rain_pattern

emoji_cases = [
    # Guyane : climat convectif. Avec sun_h >= 9.0 → averses tropicales (🌦️),
    # journée exploitable malgré rain_pct élevé. Logique affinée juin 2026.
    ('Guyane avril',  28, 95,  9.1, 17.2, '🌦️'),  # sun 9.1 ≥ 9 → tropical_showers
    ('Guyane juin',   28, 98,  9.7, 18.5, '🌦️'),  # sun 9.7 ≥ 9 → tropical_showers
    ('Guyane juil',   29, 91, 11.1, 10.7, '🌦️'),  # sun 11.1 ≥ 9 → tropical_showers
    ('Guyane sept',   30, 46, 11.4,  2.5, '🌤️'),  # peu de pluie → beau temps
    ('Bali août',     27, 65, 11.5,  4.5, None),  # ne doit PAS être ⛈️
    ('Paris juil',    25, 31, 12.8,  1.9, None),  # ne doit PAS être ⛈️/🌧️
    ('Marrakech juil',39,  1, 12.8,  0.0, '🥵'),
]

for label, tmax, rain, sun, mm, expected in emoji_cases:
    got = weather_emoji(tmax, rain, sun, mm)
    if expected is None:
        if got in ('⛈️', '🌧️'):
            err(f"{label}: emoji inattendu {got} (destination agréable sur-pénalisée)")
        else:
            ok(f"{label}: {got} (pas de sur-pénalisation)")
    elif got != expected:
        err(f"{label}: attendu {expected}, obtenu {got}")
    else:
        ok(f"{label}: {got}")

# ── 4. EMOJIS : pages HTML annuelles cohérentes avec lib/common.py ───────────
print("\n4. Emojis — cohérence pages annuelles FR/EN")

guyane_emojis_fr = get_emoji_in_table('meilleure-periode-guyane.html')
expected_guyane = {'Avril': '⛈️', 'Mai': '⛈️', 'Juin': '⛈️', 'Juillet': '🌧️'}
months_fr = ['Janvier','Février','Mars','Avril','Mai','Juin','Juillet','Août','Septembre','Octobre','Novembre','Décembre']

for i, emoji in enumerate(guyane_emojis_fr[:12]):
    m = months_fr[i]
    if m in expected_guyane and emoji != expected_guyane[m]:
        err(f"Guyane FR annuelle — {m}: attendu {expected_guyane[m]}, obtenu {emoji}")
    elif m in expected_guyane:
        ok(f"Guyane FR annuelle — {m}: {emoji}")

# ── 5. SCORING : pages annuelles présentes pour les 5 langues ─────────────────
print("\n5. Pages annuelles — 5 langues")

annual_files = {
    'FR': 'meilleure-periode-tokyo.html',
    'EN': 'en/best-time-to-visit-tokyo.html',
    'ES': 'es/mejor-epoca-tokio.html',
    'DE': 'de/beste-reisezeit-tokyo.html',
    'US': 'us/best-time-to-visit-tokyo.html',
}
# MeteoGo : seules les langues publiées (lib/sites.py) sont exigées
_LANG_CODE = {'FR': 'fr', 'EN': 'en', 'ES': 'es', 'DE': 'de', 'US': 'en-us'}
for lang, f in annual_files.items():
    if not _s_is_active(_LANG_CODE[lang]):
        continue
    if os.path.exists(f):
        ok(f"{lang}: {f}")
    else:
        err(f"{lang}: {f} ABSENT")

# ── 6. JS : version core.min.js cohérente dans toutes les index ───────────────
print("\n6. Version core.min.js — cohérence entre index pages")

index_files = {
    'FR':    'app.html',
    'EN app': 'en/app.html',
    'ES app': 'es/app.html',
    'DE app': 'de/app.html',
    'US app': 'us/app.html',
}
versions = {}
for lang, f in index_files.items():
    try:
        content = open(f, encoding='utf-8').read()
        m = re.search(r'core\.min\.js\?v=(\d+)', content)
        if m: versions[lang] = m.group(1)
    except: pass

if len(set(versions.values())) == 1:
    ok(f"core.min.js v{list(versions.values())[0]} identique sur {list(versions.keys())}")
else:
    err(f"core.min.js versions divergent : {versions}")

# Check app.css version too
css_versions = {}
for lang, f in index_files.items():
    try:
        content2 = open(f, encoding='utf-8').read()
        m = re.search(r'app\.css\?v=(\d+)', content2)
        if m: css_versions[lang] = m.group(1)
    except: pass
if len(set(css_versions.values())) == 1:
    ok(f"app.css v{list(css_versions.values())[0]} identique sur {list(css_versions.keys())}")
elif css_versions:
    err(f"app.css versions divergent : {css_versions}")

# ── 7. dew_point : couverture climate.csv ────────────────────────────────────
print("\n7. dew_point_mean — couverture climate.csv")

total = len(climate)
filled = sum(1 for r in climate if r.get('dew_point_mean','').strip() and True)
pct = filled / total * 100
if pct >= 99:
    ok(f"dew_point: {filled}/{total} ({pct:.1f}%)")
elif pct >= 90:
    # Dette de données connue (non-bloquante pour le déploiement SEO).
    # dew_point sert au ressenti thermique tropical, pas à la structure des pages.
    warn(f"dew_point: {filled}/{total} ({pct:.1f}%) — {total-filled} dest à recalculer (non-bloquant)")
else:
    err(f"dew_point: seulement {filled}/{total} ({pct:.1f}%) — recalcul requis")

# ── 8. monthly.json : dewPoint présent ───────────────────────────────────────
print("\n8. dewPoint dans monthly.json")

monthly = json.load(open('data/monthly.json'))
has_dew = sum(1 for v in monthly.values() if any('dewPoint' in m for m in v.get('monthly', [])))
if has_dew > 400:
    ok(f"monthly.json: dewPoint présent sur {has_dew} destinations")
else:
    err(f"monthly.json: dewPoint absent ou incomplet ({has_dew} dest)")

# ── Validation JS inline (pages piliers) ─────────────────────────────────────
import subprocess, re as _re

PILIER_CHECKS = [
    'ou-partir-en-avril.html',
    'ou-partir-en-janvier.html',
    'meilleures-destinations-meteo.html',
    'us/where-to-go-in-november.html',      # moteur en °F et miles
    'es/donde-ir-en-diciembre.html',
    'de/wohin-im-mai.html',
    'us/best-weather-destinations.html',
]
DEAD_ELEMENTS = ['mode-tabs', 'reg-tabs', 'secu-tabs', 'budget-tabs']

# Script et données du moteur par dates
if os.path.exists('js/date-engine.js'):
    _r = subprocess.run(['node', '--check', 'js/date-engine.js'], capture_output=True, text=True)
    if _r.returncode != 0:
        err(f"js/date-engine.js : syntaxe invalide — {_r.stderr.strip()[:120]}")
    else:
        ok("js/date-engine.js : syntaxe OK")
    if os.path.exists('js/annual-engine.js'):
        _r = subprocess.run(['node', '--check', 'js/annual-engine.js'], capture_output=True, text=True)
        if _r.returncode != 0:
            err(f"js/annual-engine.js : syntaxe invalide — {_r.stderr.strip()[:120]}")
        else:
            ok("js/annual-engine.js : syntaxe OK")
    if not os.path.exists('engine/data-v1.json'):
        err("engine/data-v1.json absent (lancer generate_moteur_mois.py)")

for page in PILIER_CHECKS:
    if not os.path.exists(page):
        warn(f"JS check: {page} introuvable")
        continue
    content = open(page).read()
    if 'window.BDW_ANNUAL=' in content:
        # Page « toute l'année » du moteur (generate_moteur_mois.py)
        try:
            _cfg = json.loads(content.split('window.BDW_ANNUAL=', 1)[1].split(';</script>', 1)[0])
            assert _cfg.get('state') and _cfg.get('i18n') and _cfg.get('data')
        except Exception as _e:
            err(f"Page annuelle {page}: configuration illisible ({_e})")
            continue
        if '/js/annual-engine.js' not in content:
            err(f"Page annuelle {page}: script js/annual-engine.js absent")
        _n_rows = content.count('class="mo-ligne"')
        if _n_rows < 10:
            err(f"Page annuelle {page}: classement absent du HTML ({_n_rows} lignes)")
        else:
            ok(f"Page annuelle {page}: {_n_rows} lignes écrites dans le HTML, configuration valide")
        continue
    if 'window.BDW_ENGINE=' in content:
        # Page « Où partir en [mois] » du moteur par dates (generate_moteur_mois.py)
        try:
            _cfg = json.loads(content.split('window.BDW_ENGINE=', 1)[1].split(';</script>', 1)[0])
            assert _cfg.get('state') and _cfg.get('i18n') and _cfg.get('data')
        except Exception as _e:
            err(f"Moteur {page}: configuration illisible ({_e})")
            continue
        if '/js/date-engine.js' not in content:
            err(f"Moteur {page}: script js/date-engine.js absent")
        _n_rows = content.count('class="mo-ligne"')
        if _n_rows < 10:
            err(f"Moteur {page}: classement par défaut absent du HTML ({_n_rows} lignes)")
        else:
            ok(f"Moteur {page}: {_n_rows} lignes écrites dans le HTML, configuration valide")
        continue
    start = content.find('<script>(function()')
    end = content.find('})();', start)
    if start < 0 or end < 0:
        err(f"JS {page}: IIFE introuvable (closing missing)")
        continue
    js = content[start+8:end+5]
    # Syntaxe
    r = subprocess.run(['node', '--check', '--input-type=module'],
                       input=js, capture_output=True, text=True)
    if r.returncode != 0:
        err(f"JS {page}: syntaxe invalide — {r.stderr.strip()[:120]}")
    else:
        ok(f"JS syntaxe OK: {page}")
    # render() présent
    if 'render(' not in js:
        err(f"JS {page}: render() absent — table vide au chargement")
    # Listeners sur éléments supprimés
    for dead in DEAD_ELEMENTS:
        if f'getElementById("{dead}")' in js:
            err(f"JS {page}: listener mort sur #{dead}")

# ══════════════════════════════════════════════════════════════════════════════
# CHECKS SEO STRUCTURELS (ajoutés juin 2026 après les bugs de la session)
# Ces checks attrapent les régressions qui nous ont coûté cher :
#   - liens .html internes (bug "Page avec redirection", millions de 307)
#   - régression V5→V6 silencieuse
#   - canonical pointant vers une URL qui redirige
#   - sitemap pollué (doublons, noindex, .html)
#   - contradiction sécurité classement vs fiche
# ══════════════════════════════════════════════════════════════════════════════

import glob

def _internal_html_links(html):
    """Retourne les href internes qui finissent en .html (hors externes)."""
    return [m for m in re.findall(r'href="([^"]+)"', html)
            if m.endswith('.html') and '://' not in m]

# ── 9. LIENS .html INTERNES = 0 (le bug majeur de la session) ────────────────
print("\n9. Liens .html internes (doit être 0 partout)")
SEO_SAMPLE = [
    'meilleure-periode-paris.html', 'paris-meteo-juillet.html',
    'ou-partir-en-mai.html', 'meilleures-destinations-meteo.html',
    'index.html', 'app.html', 'destinations.html', 'a-propos.html', 'methodologie.html',
    'en/best-time-to-visit-paris.html', 'en/app.html',
    'de/beste-reisezeit-bali.html', 'es/mejor-epoca-paris.html',
    'us/app.html',
]
html_link_pages = 0
checked = 0
for page in SEO_SAMPLE:
    if not os.path.exists(page):
        warn(f"SEO check: {page} introuvable")
        continue
    checked += 1
    links = _internal_html_links(open(page, encoding='utf-8').read())
    if links:
        html_link_pages += 1
        err(f"Liens .html internes dans {page}: {len(links)} (ex: {links[0]}) → redirige 307")
if html_link_pages == 0 and checked > 0:
    ok(f"0 lien .html interne sur {checked} pages échantillon")

# ── 10. MARKERS V6 présents (anti-régression V5→V6) ──────────────────────────
print("\n10. Format V6 sur les pages annuelles (anti-régression)")
V6_MARKERS = ['decider-grid', 'verdict-note', 'method-mini']
V6_SAMPLE = [
    'meilleure-periode-paris.html', 'meilleure-periode-bali.html',
    'en/best-time-to-visit-paris.html', 'de/beste-reisezeit-bali.html',
    'es/mejor-epoca-paris.html',
]
v5_regressions = 0
for page in V6_SAMPLE:
    if not os.path.exists(page):
        continue
    content = open(page, encoding='utf-8').read()
    # Fiches françaises à la charte MeteoGo (lib/fiche_page.py, 8/12/2026) : autres repères
    markers = ['fi-verdict', 'fi-tableau', 'id="planifier"'] if '/' not in page else V6_MARKERS
    missing = [m for m in markers if m not in content]
    if missing:
        v5_regressions += 1
        err(f"RÉGRESSION V5→V6 sur {page}: markers absents {missing} "
            f"(régénérer avec --v6 !)")
if v5_regressions == 0:
    ok(f"Markers V6 présents sur {len([p for p in V6_SAMPLE if os.path.exists(p)])} pages annuelles")

# ── 11. CANONICAL sans .html + cohérent (anti-redirect canonical) ────────────
print("\n11. Canonical sans .html (anti 'canonical → redirect')")
CANON_SAMPLE = [
    ('meilleure-periode-paris.html', _s_url('fr', 'meilleure-periode-paris')),
    ('paris-meteo-juillet.html', _s_url('fr', 'paris-meteo-juillet')),
    ('ou-partir-en-mai.html', _s_url('fr', 'ou-partir-en-mai')),
    ('a-propos.html', _s_url('fr', 'a-propos')),
] + [(page, _s_url(lang, 'app')) for page, lang in (('en/app.html', 'en'), ('us/app.html', 'en-us'))
     if _s_is_active(lang)]
canon_issues = 0
for page, expected in CANON_SAMPLE:
    if not os.path.exists(page):
        continue
    content = open(page, encoding='utf-8').read()
    m = re.search(r'rel="canonical" href="([^"]+)"', content)
    if not m:
        canon_issues += 1
        err(f"Canonical absent sur {page}")
    elif '.html' in m.group(1):
        canon_issues += 1
        err(f"Canonical .html sur {page}: {m.group(1)} → redirige 307")
    elif m.group(1) != expected:
        warn(f"Canonical inattendu sur {page}: {m.group(1)} (attendu {expected})")
if canon_issues == 0:
    ok("Canonical sans .html sur l'échantillon")

# ── 12. SITEMAP : 0 .html, 0 noindex, 0 doublon ──────────────────────────────
print("\n12. Intégrité des sitemaps")
# 12a. Pas de vieux sitemap-{lang}.xml (doublons fantômes)
legacy_sitemaps = [f for f in glob.glob('sitemap-??.xml')
                   if re.match(r'sitemap-(fr|en|es|de|us)\.xml$', f)]
if legacy_sitemaps:
    err(f"Vieux sitemaps présents (doublons): {legacy_sitemaps} → git rm")
else:
    ok("Pas de vieux sitemap-{lang}.xml (anti-doublon)")

# 12b. Aucune URL .html dans les sitemaps actifs
sitemap_html = 0
sitemap_files = glob.glob('sitemap-pages-*.xml')
for sm in sitemap_files:
    content = open(sm, encoding='utf-8').read()
    n = content.count('.html</loc>')
    if n:
        sitemap_html += n
        err(f"{sm}: {n} URLs .html (doivent être sans extension)")
if sitemap_html == 0 and sitemap_files:
    ok(f"0 URL .html dans {len(sitemap_files)} sitemaps")

# 12c. Aucune URL noindex (prototype/v6) dans les sitemaps
sitemap_noindex = 0
for sm in sitemap_files:
    content = open(sm, encoding='utf-8').read()
    n = len(re.findall(r'(prototype-|-v6</loc>|-v6\.html)', content))
    if n:
        sitemap_noindex += n
        err(f"{sm}: {n} URLs prototype/v6 (noindex, hors sitemap)")
if sitemap_noindex == 0 and sitemap_files:
    ok("0 URL noindex (prototype/v6) dans les sitemaps")

# 12d. Plan B : sitemaps = exactement l'ensemble indexable, et chaque page
#      HTML conforme à la politique d'indexation (lib/indexation.py)
try:
    from lib.indexation import indexable_paths
    _idx = indexable_paths()
    _locs = set()
    for sm in sitemap_files:
        for u in re.findall(r'<loc>([^<]+)</loc>', open(sm, encoding='utf-8').read()):
            _locs.add(_s_origin_re().sub('', u).rstrip('/'))
    _missing = _idx - _locs
    _extra = _locs - _idx
    if _missing or _extra:
        err(f"Sitemaps ≠ politique d'indexation : {len(_missing)} manquante(s) "
            f"(ex. {sorted(_missing)[:3]}), {len(_extra)} en trop (ex. {sorted(_extra)[:3]}) "
            f"→ python3 generate_sitemaps.py")
    else:
        ok(f"Sitemaps = politique d'indexation ({len(_idx)} URL)")
    import subprocess
    _r = subprocess.run([sys.executable, 'apply_indexation.py', '--check'],
                        capture_output=True, text=True)
    if _r.returncode != 0:
        err("Balises robots/hreflang non conformes à la politique : "
            + _r.stdout.strip().splitlines()[-2] if _r.stdout.strip() else 'voir apply_indexation.py --check')
    else:
        ok("Balises robots/hreflang conformes à la politique d'indexation")
except Exception as _e:
    err(f"Contrôle de la politique d'indexation impossible : {_e}")

# 12e. Plan B : aucune date de fraîcheur artificielle
try:
    from lib.page_config import date_modified_for as _dmf
    # (page, slug_fr, suffixe) : annuelle avec « Semaine par semaine », mensuelle, annuelle sans données hebdo
    _sample = [('meilleure-periode-paris.html', 'paris', ''), ('en/best-time-to-visit-paris.html', 'paris', ''),
               ('paris-meteo-juillet.html', 'paris', '6'), ('meilleure-periode-ndjamena.html', 'ndjamena', '')]
    for _pg, _sl, _sx in _sample:
        if os.path.exists(_pg):
            _c = open(_pg, encoding='utf-8').read()
            _dm = re.findall(r'"dateModified":\s*"([0-9-]+)"', _c)
            _want = _dmf(_sl, _sx)
            if _dm and any(d != _want for d in _dm):
                err(f"{_pg}: dateModified {_dm} ≠ date réelle attendue ({_want}, data/data_version.json)")
    ok("dateModified alignée sur data/data_version.json (par type de page)")
except Exception as _e:
    warn(f"Contrôle dateModified impossible : {_e}")

# 12f. _redirects : une seule règle par chemin source (sinon wrangler refuse
#      le déploiement : « Duplicate rule for path », incident du 8 oct. 2026)
try:
    _src = {}
    for _n, _l in enumerate(open('_redirects', encoding='utf-8').read().split('\n'), 1):
        _l = _l.strip()
        if not _l or _l.startswith('#'):
            continue
        _p = _l.split()[0]
        _src.setdefault(_p, []).append(_n)
    _dups = {k: v for k, v in _src.items() if len(v) > 1}
    if _dups:
        err(f"_redirects : règles en double {list(_dups.items())[:5]}")
    else:
        ok(f"_redirects : {len(_src)} règles, aucune en double")
except FileNotFoundError:
    pass

# ── 13. SÉCURITÉ : cohérence classement vs fiche (anti-contradiction) ─────────
print("\n12 quater. Scripts servis avec un cache d'un an : adresse versionnée (?v=)")
import glob as _glob, re as _re2
_sans_v = {}
for _p in _glob.glob('*.html') + _glob.glob('*/*.html'):
    try:
        _t = open(_p, encoding='utf-8').read()
    except OSError:
        continue
    for _src in _re2.findall(r'src="(/js/[^"?]+\.js)"', _t):
        if _src != '/js/sw-register.js':
            _sans_v.setdefault(_src, _p)
if _sans_v:
    err(f"Scripts sans ?v= (cache d'un an, une mise à jour ne serait pas vue) : {sorted(_sans_v)[:5]}")
else:
    ok("Scripts : tous versionnés (?v=)")

print("\n12 ter. CSP des pages intégrables (widgets, cartes)")
try:
    import re as _re
    _h = open('_headers', encoding='utf-8').read()
    _csps = _re.findall(r'^  Content-Security-Policy: (.+)$', _h, _re.M)
    _gen = [c for c in _csps if "frame-ancestors 'self'" in c]
    _emb = [c for c in _csps if 'frame-ancestors *' in c]
    if len(_gen) != 1:
        err(f"CSP : {len(_gen)} CSP générale(s) trouvée(s) dans _headers (1 attendue)")
    elif any(c != _gen[0].replace("frame-ancestors 'self'", 'frame-ancestors *') for c in _emb):
        err("CSP : une page intégrable n'a pas la CSP générale (seul frame-ancestors doit changer)")
    else:
        ok(f"CSP : {len(_emb)} pages intégrables avec la CSP générale, frame-ancestors * seulement")
except FileNotFoundError:
    warn("_headers absent")

print("\n13. Sécurité (Royaume-Uni et Canada)")
# Depuis le 15/12/2026 : le plus sévère de l'avis britannique (FCDO) et de l'avis canadien quand il
# déconseille les voyages (lib/securite.py).
secu_issues = 0
try:
    import datetime as _dt
    _ci = json.load(open('data/country_info.json', encoding='utf-8'))
    _autres = [p for p, v in _ci.items() if isinstance(v, dict) and v.get('risk_source') != 'Royaume-Uni (FCDO) et Canada']
    if _autres:
        secu_issues += 1
        err(f"Sécurité : {len(_autres)} pays sans le niveau combiné ({', '.join(_autres[:5])})")
    for _f, _nom in (('data/securite_ca.json', 'canadien'), ('data/securite_uk.json', 'britannique')):
        _sa = json.load(open(_f, encoding='utf-8'))
        _maj = max(_sa.get('_genere', ''), _sa.get('_derniere_modification', ''))
        _age = (_dt.date.today() - _dt.date.fromisoformat(_maj)).days if _maj else 999
        if _age > 21:
            warn(f"Sécurité : fichier {_nom} daté d'il y a {_age} jours ({_f}) : vérifier le relevé quotidien")
except FileNotFoundError as _e:
    secu_issues += 1
    err(f"Sécurité : fichier absent ({_e.filename})")
try:
    sys.path.insert(0, '.')
    from lib.securite import zones as _zones, fiche_uk_a_jour as _a_jour
    _perimes = sorted(v['pays'] for cc, v in _zones().get('pays', {}).items() if not _a_jour(cc))
    if _perimes:
        warn(f"Sécurité : fiche britannique modifiée depuis la vérification par destination pour {', '.join(_perimes)} : "
             "leurs destinations affichent le niveau du pays ; revérifier data/securite_destinations.json")
except Exception as _e:
    warn(f"Sécurité : vérification par destination illisible ({_e})")
if secu_issues == 0:
    ok("Sécurité : avis britannique et canadien appliqués à tous les pays")

# ── 14. MONÉTISATION : formats de liens suivis (audit du 9 oct. 2026) ─────────
print("\n14. Liens de monétisation (Expedia, Kiwi, GetYourGuide)")
# Formats NON suivis repérés le 9 oct. 2026 : ils ne rapportent rien.
_AFF_BAD = {
    'Kiwi direct (affilid = marqueur Travelpayouts, ville en clair → accueil Kiwi)': 'kiwi.com/deep?affilid=',
    'Expedia direct (camref en paramètre, sans /affiliate → aucun suivi)': 'Hotel-Search?destination=',
    'Widget GetYourGuide par nom (mauvais lieu : Santiago → Cap-Vert)': 'data-gyg-q=',
    'Nom échappé deux fois (affiché « d&#x27; »)': '&amp;#x27;',
}
_aff_pages = ['meilleure-periode-paris.html', 'meilleure-periode-cortina-dampezzo.html', 'paris-meteo-juillet.html',
              'en/best-time-to-visit-santiago.html', 'us/la-paz-weather-july.html', 'es/mejor-epoca-dolomites.html',
              'de/beste-reisezeit-paris.html']
_aff_bad = 0
for _pg in _aff_pages:
    if not os.path.exists(_pg):
        warn(f"Monétisation : {_pg} introuvable")
        continue
    _c = open(_pg, encoding='utf-8').read()
    _sec = _c[_c.find('<section id="planifier"'):]
    _sec = _sec[:_sec.find('</section>')]
    for _lbl, _pat in _AFF_BAD.items():
        if _pat in _sec:
            _aff_bad += 1
            err(f"{_pg} : {_lbl}")
    if 'expedia.com/affiliate?siteid=' not in _sec or 'camref=' not in _sec:
        _aff_bad += 1
        err(f"{_pg} : lien Expedia absent ou hors format /affiliate")
    if 'c111.travelpayouts.com/click?shmarker=' not in _sec or 'promo_id=3791' not in _sec:
        _aff_bad += 1
        err(f"{_pg} : lien Kiwi absent ou hors lien de clic Travelpayouts")
for _js in ('js/core.js', 'js/core.min.js'):
    _c = open(_js, encoding='utf-8').read()
    if 'expedia.com/affiliate?siteid=' not in _c or 'c111.travelpayouts.com/click' not in _c or 'partner_id=2MQKL00' not in _c:
        _aff_bad += 1
        err(f"{_js} : formats de liens de l'application non conformes")
if _aff_bad == 0:
    ok(f"Monétisation : formats suivis sur {len(_aff_pages)} pages témoins et dans l'application")

# ── Résumé ────────────────────────────────────────────────────────────────────
print(f"\n{'='*55}")
if not ERRORS and not WARNINGS:
    print("✅ Tout OK — déploiement cohérent sur toutes les surfaces")
else:
    for w in WARNINGS: print(w)
    for e in ERRORS:   print(e)
    if ERRORS:
        print(f"\n{len(ERRORS)} erreur(s) à corriger avant deploy !")
        sys.exit(1)
    else:
        print(f"\n{len(WARNINGS)} avertissement(s) — vérifier avant deploy")

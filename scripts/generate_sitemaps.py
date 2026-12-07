#!/usr/bin/env python3
"""
Génère sitemap-fr.xml et sitemap-en.xml à partir des fichiers HTML réels.

Source de vérité : les fichiers .html présents sur le disque.
Mapping FR↔EN : lu depuis data/destinations.csv pour les hreflang.
Pages statiques : définies dans STATIC_PAGES.

Usage:
    python scripts/generate_sitemaps.py          # génère les deux sitemaps
    python scripts/generate_sitemaps.py --dry-run # affiche sans écrire
"""

import csv
import glob
import os
import sys
from datetime import date
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent.parent))
from lib.sites import site_url as _s_site, url as _s_url, asset_url as _s_asset, base_url as _s_base, origin as _s_origin, home_url as _s_home, site_host as _s_host, origin_regex as _s_origin_re

DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE_URL = _s_site()
TODAY = date.today().isoformat()

# ── Pages statiques avec leur mapping FR↔EN ──────────────────────────────
STATIC_PAGES_FR = {
    'index.html':            ('index.html', 'en/app.html', 1.0),
    'methodologie.html':     ('methodologie.html', 'en/methodology.html', 0.5),
    'a-propos.html':         ('a-propos.html', 'en/about.html', 0.5),
    'faq.html':              ('faq.html', 'en/faq.html', 0.5),
    'mentions-legales.html': ('mentions-legales.html', 'en/legal.html', 0.3),
    'confidentialite.html':  ('confidentialite.html', 'en/privacy.html', 0.3),
    'contact.html':          ('contact.html', 'en/contact.html', 0.3),
}

STATIC_PAGES_EN = {
    'en/app.html':          ('en/app.html', 'index.html', 0.9),
    'en/methodology.html':  ('en/methodology.html', 'methodologie.html', 0.5),
    'en/about.html':        ('en/about.html', 'a-propos.html', 0.5),
    'en/faq.html':          ('en/faq.html', 'faq.html', 0.5),
    'en/legal.html':        ('en/legal.html', 'mentions-legales.html', 0.3),
    'en/privacy.html':      ('en/privacy.html', 'confidentialite.html', 0.3),
    'en/contact.html':      ('en/contact.html', 'contact.html', 0.3),
}

MONTHS_FR = ['janvier','fevrier','mars','avril','mai','juin',
             'juillet','aout','septembre','octobre','novembre','decembre']
MONTHS_EN = ['january','february','march','april','may','june',
             'july','august','september','october','november','december']


def load_slug_mapping():
    """Charge le mapping slug_fr → slug_en depuis destinations.csv."""
    mapping = {}
    csv_path = os.path.join(DIR, 'data', 'destinations.csv')
    with open(csv_path, encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            mapping[row['slug_fr'].strip()] = row['slug_en'].strip()
    return mapping


def _is_redirect(filepath):
    """Check if a page is just a redirect (meta refresh)."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            head = f.read(500)
        return 'meta http-equiv="refresh"' in head
    except:
        return False


def find_fr_pages():
    """Trouve toutes les pages FR destination (annual + monthly), hors redirects."""
    pages = []
    for f in sorted(glob.glob(os.path.join(DIR, 'meilleure-periode-*.html'))):
        if not _is_redirect(f):
            pages.append(os.path.basename(f))
    for f in sorted(glob.glob(os.path.join(DIR, '*-meteo-*.html'))):
        basename = os.path.basename(f)
        if basename.startswith('classement-') or _is_redirect(f):
            continue
        pages.append(basename)
    return pages


def find_en_pages():
    """Trouve toutes les pages EN destination (annual + monthly), hors redirects."""
    pages = []
    for f in sorted(glob.glob(os.path.join(DIR, 'en', 'best-time-to-visit-*.html'))):
        if not _is_redirect(f):
            pages.append('en/' + os.path.basename(f))
    for f in sorted(glob.glob(os.path.join(DIR, 'en', '*-weather-*.html'))):
        basename = os.path.basename(f)
        # Exclude ranking pages (handled separately)
        if basename.startswith('best-') and not basename.startswith('best-time-to-visit-'):
            continue
        if not _is_redirect(f):
            pages.append('en/' + basename)
    return pages


def find_ranking_pages():
    """Trouve les pages classement/ranking FR et EN."""
    fr = sorted(glob.glob(os.path.join(DIR, 'classement-*.html')))
    # EN rankings: best-*-ranking-*.html + best-destinations-*-weather-*.html
    en_set = set()
    for pattern in ['best-*-ranking-*.html', 'best-destinations-*-weather-*.html', 'best-caribbean-weather-*.html']:
        for f in glob.glob(os.path.join(DIR, 'en', pattern)):
            en_set.add('en/' + os.path.basename(f))
    # Exclude destination pages (best-time-to-visit-*)
    en = sorted(p for p in en_set if 'best-time-to-visit' not in p)
    return [os.path.basename(f) for f in fr], en


def find_comparison_pages():
    """Trouve les pages comparatif/comparison FR et EN."""
    fr = sorted(glob.glob(os.path.join(DIR, '*-ou-*-climat.html')))
    en = sorted(glob.glob(os.path.join(DIR, 'en', '*-vs-*-weather.html')))
    return [os.path.basename(f) for f in fr], ['en/' + os.path.basename(f) for f in en]


def find_pillar_pages():
    """Trouve les pages pilier/pillar FR et EN."""
    fr = sorted(glob.glob(os.path.join(DIR, 'ou-partir-*.html')))
    en = sorted(glob.glob(os.path.join(DIR, 'en', 'where-to-go-*.html')))
    return [os.path.basename(f) for f in fr], ['en/' + os.path.basename(f) for f in en]


def get_en_counterpart(fr_file, slug_map):
    """Trouve la page EN correspondant à une page FR destination."""
    basename = fr_file

    # Annual page: meilleure-periode-{slug_fr}.html → en/best-time-to-visit-{slug_en}.html
    if basename.startswith('meilleure-periode-'):
        slug_fr = basename.replace('meilleure-periode-', '').replace('.html', '')
        slug_en = slug_map.get(slug_fr)
        if slug_en:
            en_file = f'en/best-time-to-visit-{slug_en}.html'
            if os.path.exists(os.path.join(DIR, en_file)):
                return en_file
        return None

    # Monthly page: {slug_fr}-meteo-{mois_fr}.html → en/{slug_en}-weather-{month_en}.html
    for i, mois in enumerate(MONTHS_FR):
        suffix = f'-meteo-{mois}.html'
        if basename.endswith(suffix):
            slug_fr = basename.replace(suffix, '')
            slug_en = slug_map.get(slug_fr)
            if slug_en:
                en_file = f'en/{slug_en}-weather-{MONTHS_EN[i]}.html'
                if os.path.exists(os.path.join(DIR, en_file)):
                    return en_file
            return None

    return None


def get_fr_counterpart(en_file, slug_map):
    """Trouve la page FR correspondant à une page EN destination."""
    basename = en_file.replace('en/', '')
    reverse_map = {v: k for k, v in slug_map.items()}

    # Annual
    if basename.startswith('best-time-to-visit-'):
        slug_en = basename.replace('best-time-to-visit-', '').replace('.html', '')
        slug_fr = reverse_map.get(slug_en)
        if slug_fr:
            fr_file = f'meilleure-periode-{slug_fr}.html'
            if os.path.exists(os.path.join(DIR, fr_file)):
                return fr_file
        return None

    # Monthly
    for i, month in enumerate(MONTHS_EN):
        suffix = f'-weather-{month}.html'
        if basename.endswith(suffix):
            slug_en = basename.replace(suffix, '')
            slug_fr = reverse_map.get(slug_en)
            if slug_fr:
                fr_file = f'{slug_fr}-meteo-{MONTHS_FR[i]}.html'
                if os.path.exists(os.path.join(DIR, fr_file)):
                    return fr_file
            return None

    return None


def make_url_entry(loc, priority=0.8, changefreq='monthly', lastmod=None, **_kwargs):
    """Génère un bloc <url> XML (sans xhtml:link — hreflang géré par les balises HTML)."""
    lm = lastmod or TODAY
    lines = ['  <url>']
    lines.append(f'    <loc>{BASE_URL}/{loc}</loc>')
    lines.append(f'    <lastmod>{lm}</lastmod>')
    lines.append(f'    <changefreq>{changefreq}</changefreq>')
    lines.append(f'    <priority>{priority}</priority>')
    lines.append('  </url>')
    return '\n'.join(lines)


def generate_sitemap(lang, dry_run=False):
    """Génère le sitemap pour la langue donnée."""
    slug_map = load_slug_mapping()

    entries = []

    # 1. Pages statiques
    static = STATIC_PAGES_FR if lang == 'fr' else STATIC_PAGES_EN
    for loc, (href_self, href_other, prio) in static.items():
        if os.path.exists(os.path.join(DIR, loc)):
            if lang == 'fr':
                entries.append(make_url_entry(loc, hreflang_fr=href_self,
                                              hreflang_en=href_other, priority=prio))
            else:
                entries.append(make_url_entry(loc, hreflang_en=href_self,
                                              hreflang_fr=href_other, priority=prio))

    # 2. Pages destination
    if lang == 'fr':
        for page in find_fr_pages():
            en_page = get_en_counterpart(page, slug_map)
            is_annual = page.startswith('meilleure-periode-')
            prio = 0.8 if is_annual else 0.6
            entries.append(make_url_entry(page, hreflang_fr=page,
                                          hreflang_en=en_page, priority=prio))
    else:
        for page in find_en_pages():
            fr_page = get_fr_counterpart(page, slug_map)
            is_annual = 'best-time-to-visit' in page
            prio = 0.8 if is_annual else 0.6
            entries.append(make_url_entry(page, hreflang_en=page,
                                          hreflang_fr=fr_page, priority=prio))

    # 3. Pages classement/ranking
    rankings_fr, rankings_en = find_ranking_pages()
    pages_list = rankings_fr if lang == 'fr' else rankings_en
    for page in pages_list:
        entries.append(make_url_entry(page, priority=0.7))

    # 4. Pages comparatif/comparison
    comparisons_fr, comparisons_en = find_comparison_pages()
    pages_list = comparisons_fr if lang == 'fr' else comparisons_en
    for page in pages_list:
        entries.append(make_url_entry(page, priority=0.6))

    # 5. Pages pilier/pillar
    pillars_fr, pillars_en = find_pillar_pages()
    pages_list = pillars_fr if lang == 'fr' else pillars_en
    for page in pages_list:
        entries.append(make_url_entry(page, priority=0.7))

    # Assemble XML
    xml = ['<?xml version="1.0" encoding="UTF-8"?>']
    xml.append('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">')
    xml.extend(entries)
    xml.append('</urlset>')
    content = '\n'.join(xml) + '\n'

    filename = f'sitemap-{lang}.xml'
    filepath = os.path.join(DIR, filename)

    if dry_run:
        print(f'[DRY-RUN] {filename}: {len(entries)} URLs')
    else:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f'{filename}: {len(entries)} URLs')

    return len(entries)


def find_es_pages():
    """Retourne les pages ES destination (annual + monthly)."""
    annual, monthly = [], []
    for f in sorted(glob.glob(os.path.join(DIR, 'es', 'mejor-epoca-*.html'))):
        if not _is_redirect(f):
            annual.append('es/' + os.path.basename(f))
    for f in sorted(glob.glob(os.path.join(DIR, 'es', '*-clima-*.html'))):
        bn = os.path.basename(f)
        # Exclude ranking pages (mejor-clima-*) — handled by find_es_ranking_pages
        if not _is_redirect(f) and not bn.startswith('mejor-clima-'):
            monthly.append('es/' + bn)
    return annual + monthly

def find_us_pages():
    """Retourne les pages US destination (annual + monthly)."""
    annual, monthly = [], []
    for f in sorted(glob.glob(os.path.join(DIR, 'us', 'best-time-to-visit-*.html'))):
        if not _is_redirect(f):
            annual.append('us/' + os.path.basename(f))
    for f in sorted(glob.glob(os.path.join(DIR, 'us', '*-weather-*.html'))):
        bn = os.path.basename(f)
        # Exclude ranking pages — handled by find_us_ranking_pages
        if not _is_redirect(f) and 'best-time-to-visit' not in bn and not bn.startswith('best-caribbean-'):
            monthly.append('us/' + bn)
    return annual + monthly

def find_es_comparison_pages():
    """Retourne les pages comparatif ES (*-vs-*-clima.html)."""
    return ['es/' + os.path.basename(f)
            for f in sorted(glob.glob(os.path.join(DIR, 'es', '*-vs-*-clima.html')))
            if not _is_redirect(f)]

def find_us_comparison_pages():
    """Retourne les pages comparatif US (*-vs-*-weather.html)."""
    return ['us/' + os.path.basename(f)
            for f in sorted(glob.glob(os.path.join(DIR, 'us', '*-vs-*-weather.html')))
            if not _is_redirect(f)]

def find_es_pillar_pages():
    return ['es/' + os.path.basename(f)
            for f in sorted(glob.glob(os.path.join(DIR, 'es', 'donde-ir-en-*.html')))
            if not _is_redirect(f)]

def find_us_pillar_pages():
    return ['us/' + os.path.basename(f)
            for f in sorted(glob.glob(os.path.join(DIR, 'us', 'where-to-go-in-*.html')))
            if not _is_redirect(f)]

def find_es_ranking_pages():
    patterns = ['mejores-destinos-*.html', 'mejor-clima-*.html']
    pages = []
    for pat in patterns:
        for f in glob.glob(os.path.join(DIR, 'es', pat)):
            if not _is_redirect(f):
                pages.append('es/' + os.path.basename(f))
    return sorted(pages)

def find_us_ranking_pages():
    patterns = ['best-*-ranking-*.html', 'best-destinations-*-weather-*.html', 'best-caribbean-weather-*.html']
    pages = []
    for pat in patterns:
        for f in glob.glob(os.path.join(DIR, 'us', pat)):
            if not _is_redirect(f):
                pages.append('us/' + os.path.basename(f))
    return sorted(pages)

STATIC_PAGES_ES = {
    'es/app.html':         0.9,
    'es/metodologia.html': 0.5,
    'es/sobre-nosotros.html': 0.5,
    'es/faq.html':         0.5,
    'es/aviso-legal.html': 0.3,
    'es/privacidad.html':  0.3,
    'es/contacto.html':    0.3,
}

STATIC_PAGES_US = {
    'us/app.html':        0.9,
    'us/about.html':      0.5,
    'us/faq.html':        0.5,
    'us/methodology.html':0.5,
    'us/legal.html':      0.3,
    'us/privacy.html':    0.3,
    'us/contact.html':    0.3,
}

def generate_sitemap_es(dry_run=False):
    entries = []
    for loc, prio in STATIC_PAGES_ES.items():
        if os.path.exists(os.path.join(DIR, loc)):
            entries.append(make_url_entry(loc, priority=prio))
    for page in find_es_pages():
        prio = 0.8 if 'mejor-epoca-' in page else 0.6
        entries.append(make_url_entry(page, priority=prio))
    for page in find_es_ranking_pages():
        entries.append(make_url_entry(page, priority=0.7))
    for page in find_es_pillar_pages():
        entries.append(make_url_entry(page, priority=0.7))
    for page in find_es_comparison_pages():
        entries.append(make_url_entry(page, priority=0.7))
    _write_sitemap('sitemap-es.xml', entries, dry_run)
    return len(entries)

def find_de_pages():
    """Retourne les pages DE destination (annual + monthly)."""
    annual, monthly = [], []
    for f in sorted(glob.glob(os.path.join(DIR, 'de', 'beste-reisezeit-*.html'))):
        if not _is_redirect(f):
            annual.append('de/' + os.path.basename(f))
    for f in sorted(glob.glob(os.path.join(DIR, 'de', '*-wetter-*.html'))):
        bn = os.path.basename(f)
        # Exclure classements (beste-reiseziele-*) et comparatifs (*-vs-*)
        if not _is_redirect(f) and not bn.startswith('beste-reiseziele') and 'vs' not in bn:
            monthly.append('de/' + bn)
    return annual + monthly

def find_de_comparison_pages():
    """Retourne les pages comparatif DE (*-vs-*-wetter.html)."""
    return ['de/' + os.path.basename(f)
            for f in sorted(glob.glob(os.path.join(DIR, 'de', '*-vs-*-wetter.html')))
            if not _is_redirect(f)]

def find_de_pillar_pages():
    return ['de/' + os.path.basename(f)
            for f in sorted(glob.glob(os.path.join(DIR, 'de', 'wohin-im-*.html')))
            if not _is_redirect(f)]

def find_de_ranking_pages():
    pages = []
    for f in glob.glob(os.path.join(DIR, 'de', 'beste-*-wetter-*.html')):
        if not _is_redirect(f):
            pages.append('de/' + os.path.basename(f))
    return sorted(pages)

STATIC_PAGES_DE = {
    'de/app.html':        0.9,
    'de/methodik.html':   0.5,
    'de/ueber-uns.html':  0.5,
    'de/faq.html':        0.5,
    'de/impressum.html':  0.3,
    'de/datenschutz.html':0.3,
    'de/kontakt.html':    0.3,
}

def generate_sitemap_de(dry_run=False):
    entries = []
    for loc, prio in STATIC_PAGES_DE.items():
        if os.path.exists(os.path.join(DIR, loc)):
            entries.append(make_url_entry(loc, priority=prio))
    for page in find_de_pages():
        prio = 0.8 if 'beste-reisezeit-' in page else 0.6
        entries.append(make_url_entry(page, priority=prio))
    for page in find_de_ranking_pages():
        entries.append(make_url_entry(page, priority=0.7))
    for page in find_de_pillar_pages():
        entries.append(make_url_entry(page, priority=0.7))
    for page in find_de_comparison_pages():
        entries.append(make_url_entry(page, priority=0.7))
    _write_sitemap('sitemap-de.xml', entries, dry_run)
    return len(entries)

def generate_sitemap_us(dry_run=False):
    entries = []
    for loc, prio in STATIC_PAGES_US.items():
        if os.path.exists(os.path.join(DIR, loc)):
            entries.append(make_url_entry(loc, priority=prio))
    for page in find_us_pages():
        prio = 0.8 if 'best-time-to-visit-' in page else 0.6
        entries.append(make_url_entry(page, priority=prio))
    for page in find_us_ranking_pages():
        entries.append(make_url_entry(page, priority=0.7))
    for page in find_us_pillar_pages():
        entries.append(make_url_entry(page, priority=0.7))
    for page in find_us_comparison_pages():
        entries.append(make_url_entry(page, priority=0.7))
    _write_sitemap('sitemap-us.xml', entries, dry_run)
    return len(entries)

def _write_sitemap(filename, entries, dry_run):
    xml = ['<?xml version="1.0" encoding="UTF-8"?>']
    xml.append('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">')
    xml.extend(entries)
    xml.append('</urlset>')
    content = '\n'.join(xml) + '\n'
    filepath = os.path.join(DIR, filename)
    if dry_run:
        print(f'[DRY-RUN] {filename}: {len(entries)} URLs')
    else:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f'{filename}: {len(entries)} URLs')


if __name__ == '__main__':
    dry_run = '--dry-run' in sys.argv
    n_fr = generate_sitemap('fr', dry_run)
    n_en = generate_sitemap('en', dry_run)
    n_es = generate_sitemap_es(dry_run)
    n_us = generate_sitemap_us(dry_run)
    n_de = generate_sitemap_de(dry_run)
    print(f'\nTotal: {n_fr} FR + {n_en} EN + {n_es} ES + {n_us} US + {n_de} DE = {n_fr + n_en + n_es + n_us + n_de} URLs')

    # Update sitemap-index.xml
    if not dry_run:
        index_xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <sitemap>
    <loc>{BASE_URL}/sitemap-fr.xml</loc>
    <lastmod>{TODAY}</lastmod>
  </sitemap>
  <sitemap>
    <loc>{BASE_URL}/sitemap-en.xml</loc>
    <lastmod>{TODAY}</lastmod>
  </sitemap>
  <sitemap>
    <loc>{BASE_URL}/sitemap-es.xml</loc>
    <lastmod>{TODAY}</lastmod>
  </sitemap>
  <sitemap>
    <loc>{BASE_URL}/sitemap-us.xml</loc>
    <lastmod>{TODAY}</lastmod>
  </sitemap>
  <sitemap>
    <loc>{BASE_URL}/sitemap-de.xml</loc>
    <lastmod>{TODAY}</lastmod>
  </sitemap>
</sitemapindex>'''
        with open(os.path.join(DIR, 'sitemap-index.xml'), 'w', encoding='utf-8') as f:
            f.write(index_xml)
        print(f'sitemap-index.xml: lastmod={TODAY}')

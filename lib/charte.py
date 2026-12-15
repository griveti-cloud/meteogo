"""Charte MeteoGo commune à toutes les pages refondues (accueil, Destinations, moteur…).

- Feuille de style commune : templates/commun/meteogo.css, publiée en
  /css/meteogo.css (écrite par ecrire_css(), adresse versionnée ?v=).
- Gabarits communs : templates/commun/tete.html (balises <head>),
  entete.html (logo et navigation), pied.html (liens et sources).
- Petits outils de présentation des notes (dixièmes, pastilles, tons des
  bandes de 12 mois) et des liens internes.

Les couleurs et polices sont celles du logo : bleu marine #011A48, jaune
#FFC400, Baloo 2 (titres, penchés) et Inter (texte), hébergées dans fonts/.
"""
import datetime as dt
import hashlib
import html
import json
import re
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from lib.engine_render import js_round
from lib.page_config import load_locale
from lib.sites import BRAND_NAME, site_url

ROOT = Path(__file__).resolve().parent.parent
TPL = ROOT / 'templates' / 'commun'
LANG = 'fr'
from lib import seuils as _SEUILS  # noqa: E402
BON = round(_SEUILS.BON * 10)  # « bon mois » : 7,6 sur 10 ou plus (lib/seuils.py) (niveau « Très bien » de la carte, lib/annual_engine.GOOD)
esc = html.escape

_cache = {}


def loc():
    if 'loc' not in _cache:
        _cache['loc'] = load_locale(LANG)
    return _cache['loc']


def mois_vedette(today=None):
    """Mois mis en avant (indice 0 à 11) : le mois qui suit la génération."""
    return (today or dt.date.today()).month % 12


# ── Notes ───────────────────────────────────────────────────────────────────

def dixiemes(x):
    """Note en dixièmes, arrondie comme le moteur (R.f1)."""
    return js_round(x * 10 + 1e-9)


def note(t):
    """Dixièmes → « 9,8 »."""
    return f'{t // 10},{t % 10}'


def note10(t):
    """Note avec son échelle, pour les pastilles : « 9,8/10 »."""
    return f'{note(t)}<span class="mg-sur10">/10</span>'


def ton(t):
    """Classe de couleur d'une note en dixièmes : bon (7,6 et plus), moyen (5 à 7,5), défavorable."""
    return 'n-bon' if t >= BON else ('n-moyen' if t >= 50 else 'n-faible')


def liste_fr(mots):
    return mots[0] if len(mots) == 1 else ', '.join(mots[:-1]) + ' et ' + mots[-1]


def maj(s):
    return s[:1].upper() + s[1:]


# ── Gabarits ────────────────────────────────────────────────────────────────

def version(*chemins):
    h = hashlib.sha256()
    for c in chemins:
        h.update(Path(c).read_bytes())
    return h.hexdigest()[:8]


def remplir(gabarit, valeurs):
    for k, v in valeurs.items():
        gabarit = gabarit.replace('{{' + k + '}}', v)
    reste = set(re.findall(r'\{\{[A-Z_]+\}\}', gabarit))
    if reste:
        raise SystemExit(f'Marqueurs non remplis : {sorted(reste)}')
    return gabarit


def lire(chemin):
    return Path(chemin).read_text(encoding='utf-8')


def versions():
    """Versions des fichiers communs (adresses ?v=), calculées une fois."""
    if 'vers' not in _cache:
        font = version(*sorted((ROOT / 'fonts').glob('*.woff2')))
        css = remplir(lire(TPL / 'meteogo.css'), {'FONT_V': font})
        _cache['css'] = css
        _cache['vers'] = {
            'font': font,
            'logo': version(ROOT / 'img' / 'meteogo-logo.svg', ROOT / 'img' / 'meteogo-logo-blanc.svg'),
            'apercu': version(ROOT / 'img' / 'carte-apercu.webp'),
            'destmap': version(ROOT / 'js' / 'dest-map.js'),
            'css': hashlib.sha256(css.encode()).hexdigest()[:8],
        }
    return _cache['vers']


def ecrire_css():
    """Écrit css/meteogo.css (fichier généré, non versionné) ; renvoie sa version."""
    v = versions()
    (ROOT / 'css').mkdir(exist_ok=True)
    cible = ROOT / 'css' / 'meteogo.css'
    if not cible.exists() or cible.read_text(encoding='utf-8') != _cache['css']:
        cible.write_text(_cache['css'], encoding='utf-8')
    return v['css']


# ── Liens internes ──────────────────────────────────────────────────────────

def pilier(mi):
    return f"/ou-partir-en-{loc()['month_url'][mi]}"


def sans_mois():
    """Destinations sans pages mensuelles (monthly=False dans destinations.csv)."""
    if 'sans_mois' not in _cache:
        import csv
        with open(ROOT / 'data' / 'destinations.csv', encoding='utf-8') as f:
            _cache['sans_mois'] = {r['slug_fr'] for r in csv.DictReader(f)
                                   if str(r.get('monthly', 'True')).strip().lower() not in ('true', '1', 'yes', '')}
    return _cache['sans_mois']


def avertissement_donnees(slug):
    """Avertissement pour une destination en quarantaine (data/quarantaine.json), sinon ''."""
    if 'quarantaine' not in _cache:
        _cache['quarantaine'] = set(json.loads((ROOT / 'data' / 'quarantaine.json').read_text(encoding='utf-8'))['precipitations'])
    if slug not in _cache['quarantaine']:
        return ''
    return ('<p class="fi-note-tableau fi-verif"><strong>Données en cours de vérification :</strong> les quantités de pluie '
            'de cette destination sont incohérentes avec l’historique jour par jour. Les jours de pluie, '
            'les températures et le soleil ne sont pas concernés.</p>')


def fiche_mois(slug, mi):
    """Fiche mensuelle ; fiche annuelle pour une destination sans pages mensuelles (évite les liens morts)."""
    if slug in sans_mois():
        return fiche_annuelle(slug)
    return f"/{slug}{loc()['url']['monthly_sep']}{loc()['month_url'][mi]}"


def fiche_annuelle(slug):
    return f'/meilleure-periode-{slug}'


# ── Photos ──────────────────────────────────────────────────────────────────

def photo(slug, w, h):
    """Adresse de la photo (Unsplash recadrée à la taille d'affichage) et crédit, ou None."""
    if 'photos' not in _cache:
        from lib.photos import photo_db
        _cache['photos'] = photo_db()
    r = _cache['photos'].get(slug)
    u = (r or {}).get('photo_url', '').strip()
    if not u:
        return None
    p = urlsplit(u)
    if p.netloc == 'images.unsplash.com':
        q = {k: v for k, v in parse_qsl(p.query) if k in ('ixid', 'ixlib')}
        q.update({'w': str(w), 'h': str(h), 'fit': 'crop', 'crop': 'entropy', 'q': '70', 'auto': 'format'})
        u = urlunsplit((p.scheme, p.netloc, p.path, urlencode(q), ''))
    nom = re.sub(r'\s+via Unsplash$', '', r.get('photo_credit_name', '').strip())
    return u, nom, r.get('photo_page_url', '').strip() or r.get('photo_credit_url', '').strip()


# ── Parties communes des pages ──────────────────────────────────────────────

MOIS_FR = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août',
           'septembre', 'octobre', 'novembre', 'décembre']


def carte(mi=None, slug=None):
    """Adresse de la carte du climat ; mi (0 à 11) la règle sur un mois, slug la centre sur une destination."""
    q = [f'd={slug}'] if slug else []
    if mi is not None:
        q.append(f'm={mi + 1}')
    return '/' + loc()['map']['map_filename'][:-5] + ('?' + '&'.join(q) if q else '')


def nb_destinations():
    """(destinations, pays entiers) publiés : sans doublons ni stations en double, comme le moteur."""
    if 'nb' not in _cache:
        import csv
        from lib.date_engine import SKI_DUPES
        dup = set(json.loads((ROOT / 'data' / 'duplicate_destinations.json').read_text(encoding='utf-8'))) | SKI_DUPES
        with open(ROOT / 'data' / 'destinations.csv', encoding='utf-8') as f:
            rows = [r for r in csv.DictReader(f) if r['slug_fr'] not in dup]
        pays = sum(1 for r in rows if r.get('precision') == 'country')
        _cache['nb'] = (len(rows) - pays, pays)
    return _cache['nb']


def encart_carte(mi, ident='titre-carte', style=''):
    """Encart « Carte du climat » (accueil, pages des mois) : aperçu, légende, bouton réglé sur le mois mi."""
    puces = ''.join(f'<a href="{carte(i)}">{maj(m)}</a>' for i, m in enumerate(MOIS_FR))
    v = versions()['apercu']
    return f"""<section class="mg-section" aria-labelledby="{ident}"{style}>
<div class="mg-conteneur">
<a class="cp" href="{carte(mi)}">
<span class="cp-img"><img src="/img/carte-apercu.webp?v={v}" alt="Aperçu de la carte du climat : en jaune, les destinations où il fait beau" width="1100" height="560" loading="lazy" decoding="async"></span>
<span class="cp-texte"><span class="mg-surtitre">Carte du climat</span>
<h2 id="{ident}">Le beau temps, vu du ciel</h2>
<span class="cp-p">{nb_destinations()[0]} destinations sur une seule carte, colorées selon leur note du mois choisi. En jaune, là où il fait beau.</span>
<span class="cp-legende"><span><i style="background:#FFC400"></i>Excellent</span><span><i style="background:#FFE58A"></i>Très bon</span><span><i style="background:#C3CBDA"></i>Moyen</span><span><i style="background:#7A859C"></i>Défavorable</span></span>
<span class="cp-btn">Voir la carte {"d’" if MOIS_FR[mi][0] in "aeiouo" else "de "}{MOIS_FR[mi]} →</span></span>
</a>
<nav class="cp-mois" aria-label="Ouvrir la carte sur un autre mois">{puces}</nav>
</div>
</section>
"""


def bande_carte(nom, slug, mi=None):
    """Bandeau des fiches : la destination et ses voisines sur la carte (réglée sur le mois mi s'il est donné)."""
    quand = f'en {MOIS_FR[mi]}' if mi is not None else 'mois par mois'
    v = versions()['apercu']
    return (f'<a class="cb" href="{carte(mi, slug)}"><img src="/img/carte-apercu.webp?v={v}" alt="" width="150" height="84" loading="lazy" decoding="async">'
            f'<span><strong>{esc(nom)} et ses voisines sur la carte du climat</strong>'
            f'<span>Comparez d’un coup d’œil la météo {quand} des destinations proches.</span></span>'
            f'<em>Voir sur la carte →</em></a>')


def nav_liens(fm, courant=''):
    """Navigation principale ; courant : 'destinations', 'ou-partir'… (aria-current)."""
    liens = [('Où partir ?', pilier(fm), 'ou-partir'), ('Quand partir ?', '/#quand', ''),
             ('Destinations', '/destinations', 'destinations'), ('Carte du climat', carte(), 'carte'),
             ('Calendrier climatique', '/#calendrier', ''),
             ('Méthode', '/methodologie', 'methode')]
    return '\n'.join(f'<a href="{h}"' + (' aria-current="page"' if c and c == courant else '') + f'>{esc(t)}</a>'
                     for t, h, c in liens)


def tete(titre, desc, canonical, og_titre, jsonld, css_page, robots=''):
    """Balises <head> : css_page est la feuille propre à la page (insérée après la feuille commune)."""
    v = versions()
    return remplir(lire(TPL / 'tete.html'), {
        'TITLE': esc(titre), 'DESC': esc(desc), 'CANONICAL': esc(canonical), 'HREFLANG': robots,
        'FONT_V': v['font'], 'CSS_V': v['css'], 'CSS': css_page, 'BRAND_NAME': esc(BRAND_NAME),
        'OG_TITLE': esc(og_titre), 'SITE_URL': site_url(),
        'JSONLD': '\n'.join('<script type="application/ld+json">'
                            + json.dumps(j, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
                            + '</script>' for j in jsonld),
    })


def entete(fm, courant=''):
    return remplir(lire(TPL / 'entete.html'), {'BRAND_NAME': esc(BRAND_NAME), 'LOGO_V': versions()['logo'],
                                               'NAV_LIENS': nav_liens(fm, courant)})


def pied(credits=()):
    """Pied de page ; credits : (adresse, nom, page) des photos affichées."""
    lo = loc()
    liens = [('Toutes les destinations', '/destinations'),
             ('Classements', '/' + lo['classement_pages']['mondial']['fr_file'][:-5]),
             ('Carte du climat', '/' + lo['map']['map_filename'][:-5]),
             ('Méthode', '/methodologie'), ('À propos', '/a-propos'), ('FAQ', '/faq'), ('Contact', '/contact'),
             ('Mentions légales', '/mentions-legales'), ('Confidentialité', '/confidentialite')]
    vus, noms = set(), []
    for _, nom, page in credits:
        if nom and nom not in vus:
            vus.add(nom)
            noms.append(f'<a href="{esc(page)}" rel="noopener">{esc(nom)}</a>' if page else esc(nom))
    sources = ('Climat observé de 2016 à 2025 : réanalyse ERA5 de l’ECMWF, données '
               '<a href="https://open-meteo.com/" rel="noopener">Open-Meteo.com</a> (licence CC BY 4.0). '
               'Temps de vol : durée estimée d’un vol direct, à titre indicatif.')
    if noms:
        sources += ' Photos Unsplash : ' + ', '.join(noms) + '.'
    return remplir(lire(TPL / 'pied.html'), {
        'BRAND_NAME': esc(BRAND_NAME), 'LOGO_V': versions()['logo'],
        'PIED_LIENS': '\n'.join(f'<a href="{h}">{esc(t)}</a>' for t, h in liens),
        'PIED_SOURCES': sources,
    })

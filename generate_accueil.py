#!/usr/bin/env python3
"""Page d'accueil MeteoGo et page « Toutes les destinations ».

Direction D, validée par Gilles le 8/12/2026 (canevas de maquettes) :
- haut de page jaune : accroche en titre, onglets « Où partir ? » et
  « Quand partir ? », phrase-moteur en formulaire (mois, envie, ville de
  départ), filtres repliés, réponse immédiate ;
- « Où partir en [mois prochain] ? », « À chacun son voyage », calendrier
  climatique, liens mois par mois, méthode.

Sorties : index.html (accueil) et destinations.html (toutes les fiches,
carrefour repris de generate_index_hub.build_hub).
Gabarits : templates/accueil/ ; script : js/accueil.js.

Toutes les notes viennent du moteur des pages « Où partir en [mois] »
(lib/date_engine.compute_view), avec ses réglages par défaut : zones
déconseillées exclues, régions parentes masquées quand leurs villes sont
classées, classement climatique pur ; le temps de vol est seulement affiché.
Le mois mis en avant est le mois qui suit la génération ; le formulaire
mène aux pages « Où partir en [mois] », qui lisent ses réglages dans
l'adresse (js/date-engine.js, fromQuery).

    python3 generate_accueil.py              # mois mis en avant : le mois prochain
    python3 generate_accueil.py --mois 7     # forcer un mois (1 à 12), pour les essais
"""
import argparse
import datetime as dt
import hashlib
import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import generate_index_hub as HUB  # noqa: E402  (build_hub, JS_TEMPLATE, load_locale)
from generate_piliers import load_climate, load_country_info, load_destinations  # noqa: E402
from lib import date_engine as E  # noqa: E402
from lib.engine_render import R, js_round  # noqa: E402
from lib.photos import photo_db  # noqa: E402
from lib.page_config import strip_html_from_internal_links as strip_links  # noqa: E402
from lib.sites import BRAND_NAME, asset_url, base_url, site_url, url as s_url  # noqa: E402

LANG = 'fr'
TPL = ROOT / 'templates' / 'accueil'
BON = 76  # « bon mois » : 7,6 sur 10 ou plus (niveau « Très bien » de la carte, lib/annual_engine.GOOD)
ENVIES = [  # paramètre d'adresse, usage du moteur, dans la phrase, titre
    ('soleil', 'gen', 'le soleil', 'Soleil et chaleur'),
    ('plage', 'plage', 'la plage', 'Plage et baignade'),
    ('rando', 'rando', 'la randonnée', 'Nature et randonnée'),
    ('ski', 'ski', 'le ski', 'Ski et neige'),
]
# Calendrier climatique et onglet « Quand partir ? » : les douze destinations de la maquette validée
POPULAIRES = ['canaries', 'marrakech', 'lisbonne', 'seville', 'barcelone', 'athenes',
              'crete', 'new-york', 'kyoto', 'cancun', 'martinique', 'le-cap']
QUAND_DEFAUT = 'lisbonne'
# Envies dont la photo d'exemple vient d'une liste choisie à l'œil (8/12/2026) :
# la première destination classée peut avoir une photo hors sujet (rue de
# San Miguel de Allende pour la randonnée). On prend la mieux notée de la
# liste si elle atteint un bon mois, sinon la règle générale.
PHOTOS_ENVIE = {
    'rando': ['bariloche', 'lake-louise', 'dolomites', 'isle-of-skye', 'lake-district', 'mammoth-mountain',
              'lake-tahoe', 'jackson-hole', 'darjeeling', 'chapada-diamantina', 'interlaken', 'chamonix'],
}
# Page « Destinations » : une photo par grande région (choisies à l'œil, 8/12/2026)
REGIONS = {  # identifiant de generate_index_hub.MEGAS : (nom affiché, destination de la photo)
    'europe': ('Europe', 'santorin'), 'af-nord': ('Afrique du Nord', 'marrakech'),
    'atl': ('Îles atlantiques', 'canaries'), 'af-sub': ('Afrique et océan Indien', 'zanzibar'),
    'me': ('Moyen-Orient et Asie centrale', 'petra'), 'asie': ('Asie', 'kyoto'),
    'ameriques-n': ('Amérique du Nord', 'lake-louise'), 'caraïbes': ('Caraïbes', 'martinique'),
    'ameriques-s': ('Amérique du Sud', 'bariloche'), 'oceanie': ('Océanie', 'fidji'),
}
BANDES_MOBILE = 8
VOLS = [('', 'Indifférent'), ('3', 'Moins de 3 h'), ('4', 'Moins de 4 h'), ('6', 'Moins de 6 h'), ('9', 'Moins de 9 h')]
CHEVRON = ('<svg viewBox="0 0 24 24" fill="none" stroke="#011A48" stroke-width="3" stroke-linecap="round" '
           'aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>')
INITIALES = ['J', 'F', 'M', 'A', 'M', 'J', 'J', 'A', 'S', 'O', 'N', 'D']
EMOJI = re.compile('[\U0001F000-\U0001FFFF☀-➿️]\\s*')

esc = html.escape
L = E.I18N[LANG]
RR = R(LANG, '/meilleure-periode-{s}')
MOIS = L['months']          # janvier…
MOIS_COURT = L['ms']        # janv.…


# ── Petits outils ────────────────────────────────────────────────────────────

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
    return 'n-bon' if t >= BON else ('n-moyen' if t >= 50 else 'n-faible')


def liste_fr(mots):
    return mots[0] if len(mots) == 1 else ', '.join(mots[:-1]) + ' et ' + mots[-1]


def maj(s):
    return s[:1].upper() + s[1:]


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


def lire(nom):
    return (TPL / nom).read_text(encoding='utf-8')


def pilier(mi):
    return f"/ou-partir-en-{LOC['month_url'][mi]}"


def fiche_mois(slug, mi):
    return f"/{slug}{LOC['url']['monthly_sep']}{LOC['month_url'][mi]}"


def fiche_annuelle(slug):
    return f'/meilleure-periode-{slug}'


def options(paires, choisi=None):
    return ''.join(f'<option value="{esc(str(v))}"' + (' selected' if str(v) == str(choisi) else '')
                   + f'>{esc(l)}</option>' for v, l in paires)


def photo(slug, w, h):
    """Adresse de la photo (Unsplash recadrée à la taille d'affichage) et crédit, ou None."""
    r = PHOTOS.get(slug)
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


# ── Données du moteur ───────────────────────────────────────────────────────

def vue(ds, mi, uc, **reglages):
    st = E.default_state(mi, LANG)
    st['uc'] = uc
    st.update(reglages)
    return E.compute_view(ds, st, LANG)['rows']


def donnees(ds, fm):
    tops, infos, mois_top = {}, {}, []
    for _, uc, _, _ in ENVIES:
        tops[uc] = []
        for mi in range(12):
            rows = vue(ds, mi, uc)
            tops[uc].append([[x['d']['s'], dixiemes(x['score']), js_round(x['tmax'])] for x in rows[:3]])
            for x in rows[:3]:
                d = x['d']
                infos[d['s']] = [d['n'][0], d['p'][0], d['la'], d['lo']]
            if uc == 'gen':
                mois_top.append(rows[0])
    par_slug = {d['s']: d for d in ds}
    manquantes = [s for s in POPULAIRES if s not in par_slug]
    if manquantes:
        raise SystemExit(f'Destinations du calendrier absentes du moteur : {manquantes}')
    cal = [[s, par_slug[s]['n'][0], [dixiemes(v) if v is not None else 0 for v in par_slug[s]['M']['s']]]
           for s in POPULAIRES]
    monde = vue(ds, fm, 'gen')[:5]
    proche = vue(ds, fm, 'gen', fly=4)[:5]
    themes = []
    for env, uc, _, titre in ENVIES:
        rows = vue(ds, fm, uc)
        choix = [r for r in rows if r['d']['s'] in PHOTOS_ENVIE.get(uc, ()) and dixiemes(r['score']) >= BON]
        x = choix[0] if choix else next((r for r in rows if photo(r['d']['s'], 10, 10)), rows[0])
        themes.append((env, uc, titre, x))
    return tops, infos, mois_top, cal, monde, proche, themes


# ── Blocs HTML ──────────────────────────────────────────────────────────────

def vol(x):
    return RR.fmt_h(x['h'])


def items_top(rangs, infos, mi, dep):
    out = []
    for i, (slug, t, tmax) in enumerate(rangs):
        nom, pays, la, lo = infos[slug]
        h = E.flight_h(E._hav(dep[1], dep[2], la, lo))
        out.append(f'<li><span class="mg-top-rang">{i + 1}</span><span class="mg-top-nom">'
                   f'<a href="{fiche_mois(slug, mi)}">{esc(nom)}</a>'
                   f'<span class="mg-top-sous">{esc(pays)} · {tmax} °C · ≈ {esc(RR.fmt_h(h))} de vol</span></span>'
                   f'<span class="mg-note">{note10(t)}</span></li>')
    return ''.join(out)


def cartes(rows, mi, credits, eager=False):
    out = []
    for x in rows:
        d = x['d']
        ph = photo(d['s'], 480, 300)
        img = ''
        if ph:
            credits.append(ph)
            img = (f'<img src="{esc(ph[0])}" alt="" width="480" height="300"'
                   + ('' if eager else ' loading="lazy"') + ' decoding="async">')
        out.append(
            f'<li><a class="mg-carte" href="{fiche_mois(d["s"], mi)}">'
            f'<div class="mg-carte-photo">{img}<span class="mg-note">{note10(dixiemes(x["score"]))}</span></div>'
            f'<div class="mg-carte-texte"><div class="mg-carte-nom">{esc(d["n"][0])}</div>'
            f'<div class="mg-carte-pays">{esc(d["p"][0])}</div>'
            f'<dl class="mg-chiffres"><div><dt>max.</dt><dd>{RR.t0(x["tmax"])} °C</dd></div>'
            f'<div><dt>jours de pluie</dt><dd>{RR.r0(x["share"] * 100)} %</dd></div>'
            f'<div><dt>de vol</dt><dd>{esc(vol(x))}</dd></div></dl></div></a></li>')
    return ''.join(out)


def bande(vals, nom=None):
    out = []
    for i, t in enumerate(vals):
        titre = (f'{nom}, ' if nom else '') + f'{MOIS[i]} : {note(t)}'
        out.append(f'<span class="{ton(t)}" title="{esc(titre)}" aria-label="{esc(titre)}">{INITIALES[i]}</span>')
    return ''.join(out)


def quand_textes(vals):
    meilleur = max(vals)
    mois = [MOIS[i] for i, t in enumerate(vals) if t == meilleur]
    tete = 'Meilleur mois : ' if len(mois) == 1 else 'Meilleurs mois : '
    bons = sum(1 for t in vals if t >= BON)
    txt_bons = ('Aucun mois à 7,6 ou plus' if bons == 0 else
                f'{bons} bon mois sur 12' if bons == 1 else f'{bons} bons mois sur 12')
    return tete + liste_fr(mois) + f' ({note(meilleur)})', txt_bons


def calendrier(cal, mi):
    rangees = sorted(cal, key=lambda r: (-r[2][mi], r[1]))
    entetes = ''.join(f'<th scope="col"><button type="button" data-mois="{i}" aria-pressed="{"true" if i == mi else "false"}"'
                      f' aria-label="Classer par {MOIS[i]}">{esc(MOIS_COURT[i])}</button></th>' for i in range(12))
    puces = ''.join(f'<button type="button" class="mg-mois-bouton" data-mois="{i}" aria-pressed="{"true" if i == mi else "false"}">'
                    f'{esc(MOIS_COURT[i])}</button>' for i in range(12))
    lignes = ''.join(
        f'<tr><th scope="row"><a href="{fiche_annuelle(s)}">{esc(n)}</a></th>'
        + ''.join(f'<td class="{ton(t)}" title="{esc(n)}, {MOIS[i]} : {note(t)}">{note(t)}</td>' for i, t in enumerate(v))
        + '</tr>' for s, n, v in rangees)
    bandes = ''.join(
        f'<li><a href="{fiche_annuelle(s)}"><span class="mg-bandes-tete">{esc(n)}'
        f'<span>{esc(MOIS[mi])} : <strong>{note(v[mi])}</strong></span></span>'
        f'<span class="mg-bande">{bande(v, n)}</span></a></li>' for s, n, v in rangees[:BANDES_MOBILE])
    return entetes, puces, lignes, bandes


def nav_liens(fm, courant=''):
    liens = [('Où partir ?', pilier(fm), ''), ('Quand partir ?', '/#quand', ''),
             ('Destinations', '/destinations', 'destinations'), ('Calendrier climatique', '/#calendrier', ''),
             ('Méthode', '/methodologie', '')]
    return '\n'.join(f'<a href="{h}"' + (' aria-current="page"' if c and c == courant else '') + f'>{esc(t)}</a>'
                     for t, h, c in liens)


def pied(credits, logo_v):
    liens = [('Toutes les destinations', '/destinations'),
             ('Classements', '/' + LOC['classement_pages']['mondial']['fr_file'][:-5]),
             ('Carte du climat', '/' + LOC['map']['map_filename'][:-5]), ('La météo à une date', '/app'),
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
    return remplir(lire('pied.html'), {
        'BRAND_NAME': esc(BRAND_NAME), 'LOGO_V': logo_v,
        'PIED_LIENS': '\n'.join(f'<a href="{h}">{esc(t)}</a>' for t, h in liens),
        'PIED_SOURCES': sources,
    })


def tete(titre, desc, canonical, og_titre, jsonld, css, font_v):
    return remplir(lire('tete.html'), {
        'TITLE': esc(titre), 'DESC': esc(desc), 'CANONICAL': esc(canonical), 'HREFLANG': '',
        'FONT_V': font_v, 'CSS': css, 'BRAND_NAME': esc(BRAND_NAME), 'OG_TITLE': esc(og_titre),
        'SITE_URL': site_url(),
        'JSONLD': '\n'.join('<script type="application/ld+json">' + json.dumps(j, ensure_ascii=False, separators=(',', ':'))
                            + '</script>' for j in jsonld),
    })


def entete(fm, logo_v, courant=''):
    return remplir(lire('entete.html'), {'BRAND_NAME': esc(BRAND_NAME), 'LOGO_V': logo_v,
                                         'NAV_LIENS': nav_liens(fm, courant)})


# ── Pages ───────────────────────────────────────────────────────────────────

def page_accueil(ds, fm, css, vers):
    tops, infos, mois_top, cal, monde, proche, themes = donnees(ds, fm)
    deps = L['deps']
    credits = []

    # Formulaire « Où partir ? »
    opt_vac = [('', 'Indifférent')]
    vac_mois = {}
    for m, hs in sorted(L['holidays'].items(), key=lambda kv: int(kv[0])):
        for h in hs:
            if 'zones' in h:
                for z in sorted(h['zones']):
                    v = f"{h['id']}-{z.lower()}"
                    opt_vac.append((v, f"{h['chip']} (zone {z})"))
                    vac_mois[v] = int(m)
            else:
                opt_vac.append((h['id'], h['chip']))
                vac_mois[h['id']] = int(m)
    secu = [('', 'Hors zones déconseillées'), ('1', 'Vigilance normale seulement'), ('4', 'Toutes, y compris zones déconseillées')]
    budget = []
    for v, l in L['budget_opts']:   # « Jusqu’à 💛 Abordable » → « Jusqu’à abordable »
        l = re.sub(r'(Jusqu’à )(\w)', lambda m: m.group(1) + m.group(2).lower(), EMOJI.sub('', l).strip())
        budget.append(('' if v == 5 else str(v), l))
    temp = [('' if v == -99 else str(v), l) for v, l in L['heat_opts']]
    aujourd_hui = dt.date.today()

    # Réponse immédiate (mois mis en avant, soleil, Paris)
    rangs = tops['gen'][fm]
    hors_saison = not rangs or rangs[0][1] < BON

    # Onglet « Quand partir ? »
    q = next(r for r in cal if r[0] == QUAND_DEFAUT)
    q_meilleur, q_bons = quand_textes(q[2])

    entetes, puces, lignes, bandes = calendrier(cal, fm)
    mois_liens = ''.join(
        f'<a href="{pilier(i)}"><div class="mg-mois-nom">{esc(maj(MOIS[i]))}</div>'
        f'<div class="mg-mois-dest">{esc(x["d"]["n"][0])}, {esc(x["d"]["p"][0])}</div>'
        f'<div class="mg-mois-note">{note(dixiemes(x["score"]))}/10<span class="mg-ordi"> · voir le classement</span></div></a>'
        for i, x in enumerate(mois_top))

    html_themes = []
    for env, uc, titre, x in themes:
        ph = photo(x['d']['s'], 560, 480)
        img = ''
        if ph:
            credits.append(ph)
            img = f'<img src="{esc(ph[0])}" alt="" width="560" height="480" loading="lazy" decoding="async">'
        html_themes.append(
            f'<a class="mg-theme" href="{pilier(fm)}?envie={env}" data-envie="{env}">{img}'
            f'<span class="mg-theme-texte"><span class="mg-theme-nom">{esc(titre)}</span>'
            f'<span class="mg-theme-ex">{esc(x["d"]["n"][0])}, {MOIS[fm]} : {note(dixiemes(x["score"]))}/10</span></span></a>')

    cartes_monde = cartes(monde, fm, credits, eager=False)
    cartes_proche = cartes(proche, fm, credits)

    # Données du script js/accueil.js (notes en dixièmes)
    data = {
        'm': fm, 'mois': MOIS, 'url': LOC['month_url'], 'bon': BON,
        'env': [[e, uc, titre] for e, uc, _, titre in ENVIES],   # paramètre d'adresse, usage, titre
        'deps': deps, 'top': tops, 'd': infos, 'cal': cal, 'vac': vac_mois,
    }

    nb = len(ds)
    titre = 'Où et quand partir ? Le bon endroit au bon moment | ' + BRAND_NAME
    desc = (f'Un mois, une envie (soleil, plage, randonnée, ski) : {BRAND_NAME} classe {nb} destinations '
            'd’après dix ans de climat observé, et vous dit quand partir.')
    jsonld = [
        {'@context': 'https://schema.org', '@type': 'WebSite', '@id': site_url() + '/#website', 'name': BRAND_NAME,
         'url': base_url(LANG), 'inLanguage': 'fr', 'publisher': {'@id': site_url() + '/#organization'}},
        {'@context': 'https://schema.org', '@type': 'Organization', '@id': site_url() + '/#organization',
         'name': BRAND_NAME, 'url': base_url(LANG), 'logo': asset_url('icon-512.png')},
    ]
    corps = remplir(lire('accueil.html'), {
        'TETE': tete(titre, desc, base_url(LANG), f'{BRAND_NAME} : le bon endroit, au bon moment', jsonld, css, vers['font']),
        'ENTETE': entete(fm, vers['logo']),
        'FORM_ACTION': pilier(fm), 'CHEVRON': CHEVRON,
        'OPT_MOIS': options([(i, m) for i, m in enumerate(MOIS)], fm),
        'OPT_ENVIES': options([('' if e == 'soleil' else e, p) for e, _, p, _ in ENVIES], ''),
        'OPT_DEPARTS': options([('' if i == 0 else d[0].lower(), d[0]) for i, d in enumerate(deps)], ''),
        'DATE_MIN': aujourd_hui.isoformat(), 'DATE_MAX': (aujourd_hui + dt.timedelta(days=730)).isoformat(),
        'OPT_VACANCES': options(opt_vac), 'OPT_REGIONS': options([('', 'Monde entier')] + list(L['regions'].items())),
        'OPT_VOL': options(VOLS), 'OPT_TEMP': options(temp), 'OPT_BUDGET': options(budget), 'OPT_SECU': options(secu),
        'REPONSE_TETE': f'Réponse immédiate · {MOIS[fm]} · {ENVIES[0][3].lower()}',
        'REPONSE_TOP': items_top(rangs, infos, fm, deps[0]),
        'HORS_SAISON_HIDDEN': '' if hors_saison else ' hidden', 'DEPART_NOM': esc(deps[0][0]),
        'OPT_DESTS': options([(s, n) for s, n, _ in sorted(cal, key=lambda r: r[1])] + [('autre', 'une autre destination…')], QUAND_DEFAUT),
        'QUAND_HREF': fiche_annuelle(QUAND_DEFAUT), 'QUAND_NOM': esc(q[1]),
        'QUAND_MEILLEUR': esc(q_meilleur), 'QUAND_BONS': esc(q_bons), 'QUAND_BANDE': bande(q[2], q[1]),
        'NB_DEST': str(nb), 'MOIS_VEDETTE': MOIS[fm], 'PILIER_HREF': pilier(fm),
        'CARTES_MONDE': cartes_monde, 'CARTES_PROCHE': cartes_proche, 'THEMES': ''.join(html_themes),
        'CAL_PUCES': puces, 'CAL_BANDES': bandes, 'CAL_NB': str(len(cal)), 'CAL_ENTETES': entetes, 'CAL_LIGNES': lignes,
        'MOIS_LIENS': mois_liens,
        'PIED': pied(credits, vers['logo']),
        'DONNEES': json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/'),
        'JS_V': vers['js'],
    })
    return corps, nb


def page_destinations(fm, css, vers):
    loc = HUB.load_locale(LANG)
    dests = _dests_csv()
    hub = HUB.build_hub(dests, loc)
    nb = len(re.findall(r'class="dh-card"', hub))

    # Grandes régions : ancre, nom en toutes lettres (sans le globe répété), carte avec photo
    ids = {labels['fr'].replace('🌐', '').strip(): mega for mega, _, labels in HUB.MEGAS}
    comptes, credits = {}, []

    def region(m):
        mega = ids[m.group(2).strip()]
        comptes[mega] = int(m.group(3))
        return (f'<div class="dh-acc" id="region-{mega}">' + m.group(1)
                + f'<span class="dh-acc-label">{esc(REGIONS[mega][0])}</span>' + m.group(4))
    hub = re.sub(r'<div class="dh-acc">(\s*<button class="dh-acc-head"[^>]*>\s*)<span class="dh-acc-label">🌐([^<]+)</span>'
                 r'(?=(?:(?!dh-acc-count).)*dh-acc-count">(\d+))((?:\s|.)*?(?=<span class="dh-acc-meta">))',
                 region, hub, flags=re.S)
    cartes_regions = []
    for mega, _, _ in HUB.MEGAS:
        if mega not in comptes:
            continue
        nom, slug = REGIONS[mega]
        ph = photo(slug, 480, 320)
        img = ''
        if ph:
            credits.append(ph)
            img = f'<img src="{esc(ph[0])}" alt="" width="480" height="320" loading="lazy" decoding="async">'
        cartes_regions.append(f'<a class="mg-region" href="#region-{mega}" data-region="{mega}">{img}'
                              f'<span class="mg-region-texte"><span class="mg-region-nom">{esc(nom)}</span>'
                              f'<span class="mg-region-nb">{comptes[mega]} destinations</span></span></a>')
    js = HUB.JS_TEMPLATE.replace("'COUNT_PLURAL':'COUNT_SINGULAR'",
                                 f"'{loc['hub']['count_plural']}':'{loc['hub']['count_singular']}'")
    # États d'ouverture lisibles par les lecteurs d'écran
    js += ("document.querySelectorAll('.dh-acc-head,.dh-sub-head').forEach(function(h){"
           "h.setAttribute('aria-expanded','false');h.setAttribute('type','button');"
           "h.addEventListener('click',function(){h.setAttribute('aria-expanded',h.parentElement.classList.contains('open')?'true':'false')})});"
           # Carte de région : ouvre la région et y descend
           "document.querySelectorAll('.mg-region').forEach(function(a){a.addEventListener('click',function(e){"
           "var r=document.getElementById('region-'+a.dataset.region);if(!r)return;e.preventDefault();"
           "if(!r.classList.contains('open'))r.querySelector('.dh-acc-head').click();"
           "r.scrollIntoView({behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'start'})})});")
    titre = f'Toutes les destinations : quand partir ? | {BRAND_NAME}'
    desc = (f'{nb} destinations, du week-end en Europe au long-courrier : choisissez la vôtre et voyez '
            'son meilleur moment, mois par mois, d’après dix ans de climat observé.')
    canon = s_url(LANG, 'destinations')
    jsonld = [{'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': BRAND_NAME, 'item': base_url(LANG)},
        {'@type': 'ListItem', 'position': 2, 'name': 'Toutes les destinations', 'item': canon}]}]
    corps = remplir(lire('destinations.html'), {
        'TETE': tete(titre, desc, canon, f'Toutes les destinations | {BRAND_NAME}', jsonld, css, vers['font']),
        'ENTETE': entete(fm, vers['logo'], 'destinations'),
        'INTRO': esc(f'{nb} destinations classées par région et par pays. Choisissez la vôtre pour voir '
                     'sa meilleure période, mois par mois.'),
        'REGIONS': ''.join(cartes_regions), 'HUB': hub, 'PILIER_HREF': pilier(fm), 'MOIS_VEDETTE': MOIS[fm],
        'PIED': pied(credits, vers['logo']), 'HUB_JS': js,
    })
    return corps, nb


def _dests_csv():
    import csv
    with open(ROOT / 'data' / 'destinations.csv', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--mois', type=int, choices=range(1, 13), help='mois mis en avant (1 à 12) ; défaut : le mois prochain')
    a = ap.parse_args()
    fm = (a.mois - 1) if a.mois else dt.date.today().month % 12

    global LOC, PHOTOS
    LOC = HUB.load_locale(LANG)
    PHOTOS = photo_db()
    ds = E.build_dataset(load_destinations(), load_climate(), load_country_info())
    vers = {
        'font': version(*sorted((ROOT / 'fonts').glob('*.woff2'))),
        'logo': version(ROOT / 'img' / 'meteogo-logo.svg', ROOT / 'img' / 'meteogo-logo-blanc.svg'),
        'js': version(ROOT / 'js' / 'accueil.js'),
    }
    css = remplir(lire('accueil.css'), {'FONT_V': vers['font']}).strip()

    accueil, nb = page_accueil(ds, fm, css, vers)
    (ROOT / 'index.html').write_text(strip_links(accueil), encoding='utf-8')
    print(f'✅ index.html : accueil, {nb} destinations dans le moteur, mois mis en avant : {MOIS[fm]}')
    dest, n = page_destinations(fm, css, vers)
    (ROOT / 'destinations.html').write_text(strip_links(dest), encoding='utf-8')
    print(f'✅ destinations.html : {n} destinations')


LOC, PHOTOS = {}, {}

if __name__ == '__main__':
    main()

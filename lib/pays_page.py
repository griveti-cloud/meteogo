"""Pages pays : « Quand partir au Japon ? » (/pays/<slug>).

Une page par pays qui compte au moins 3 destinations : la meilleure période dans
l'ensemble du pays, puis une ligne par destination avec la note de chaque mois
(lien vers la fiche mensuelle) et sa meilleure période. Notes : climate.csv (M4).
"""
import csv
import json
import re
import unicodedata

from lib.charte import BON, entete, fiche_annuelle, fiche_mois, lire, pied, tete
from lib.engine_render import esc
from lib.fiche_page import INI, MOIS, ROOT, f1, plages, texte_plages, ton
from lib.moteur_page import css_page
from lib.sites import site_url

MIN_DEST = 3
# Préposition devant le nom du pays (« au Japon », « en Italie », « aux États-Unis », « à Cuba »)
PREP = {
    'au': ['Japon', 'Mexique', 'Viêt Nam', 'Canada', 'Maroc', 'Portugal', 'Brésil', 'Royaume-Uni', 'Chili',
           'Cambodge', 'Kenya', 'Sri Lanka', 'Laos', 'Costa Rica', 'Monténégro', 'Pérou', 'Sénégal', 'Danemark',
           'Népal', 'Vanuatu', 'Panama', 'Guatemala', 'Bhoutan', 'Liban', 'Mozambique', 'Botswana', 'Zimbabwe',
           'Kirghizistan', 'Kazakhstan', 'Venezuela', 'Nicaragua', 'Honduras', 'Belize', 'Paraguay', 'Myanmar'],
    'aux': ['États-Unis', 'Philippines', 'Émirats Arabes Unis', 'Pays-Bas', 'Maldives', 'Seychelles', 'Bahamas'],
    'à': ['Cuba', 'Chypre', 'Oman', 'Malte', 'Madagascar', 'Singapour', 'Maurice', 'Monaco', 'Bahreïn', 'Taïwan',
          'Hong Kong', 'Macao', 'Porto Rico', 'Sainte-Lucie', 'Aruba', 'Curaçao', 'Grenade', 'Antigua-et-Barbuda'],
}
PREP_DE = {p: k for k, v in PREP.items() for p in v}


def prep(pays):
    return PREP_DE.get(pays, 'en')


def slug_pays(pays):
    s = unicodedata.normalize('NFKD', pays).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


def url(pays):
    return f'/pays/{slug_pays(pays)}'


def _donnees():
    dup = set(json.load(open(ROOT / 'data' / 'duplicate_destinations.json', encoding='utf-8')))
    dests = [r for r in csv.DictReader(open(ROOT / 'data' / 'destinations.csv', encoding='utf-8-sig'))
             if r['slug_fr'] not in dup]
    notes = {}
    for r in csv.DictReader(open(ROOT / 'data' / 'climate.csv', encoding='utf-8')):
        notes.setdefault(r['slug'], [None] * 12)[int(r['mois_num']) - 1] = float(r['score'])
    par = {}
    for d in dests:
        if d['slug_fr'] in notes and None not in notes[d['slug_fr']]:
            par.setdefault(d['pays'], []).append(d)
    return {p: ds for p, ds in par.items() if len(ds) >= MIN_DEST}, notes


_cache = {}


def pays_avec_page():
    if 'p' not in _cache:
        _cache['p'] = set(_donnees()[0])
    return _cache['p']


def page(pays, dests, notes):
    pr = prep(pays)
    gen = [d for d in dests if str(d.get('mountain')).lower() != 'true'] or dests
    part = [sum(notes[d['slug_fr']][m] >= BON / 10 for d in gen) / len(gen) for m in range(12)]
    top = sorted(range(12), key=lambda m: (-part[m], m))
    bons = [m for m in range(12) if part[m] >= 0.5]
    if bons:
        v1 = f'Meilleure période dans l’ensemble du pays : {texte_plages(plages(bons))}.'
    else:
        v1 = f'Aucun mois n’est bon partout : les plus favorables sont {texte_plages(plages(sorted(top[:3])))}.'
    v2 = (f'En {MOIS[top[0]]}, {round(part[top[0]] * len(gen))} destination(s) sur {len(gen)} dépassent 7,6/10.')
    dests = sorted(dests, key=lambda d: d['nom_fr'])

    def cellule(d, m):
        v = notes[d['slug_fr']][m]
        mono = str(d.get('monthly', 'True')).strip().lower() in ('true', '1', 'yes', '')
        lien = fiche_mois(d['slug_fr'], m) if mono else fiche_annuelle(d['slug_fr'])
        return (f'<td class="fi-n"><a class="py-c {ton(v)}" href="{lien}" '
                f'title="{esc(d["nom_fr"])}, {MOIS[m]} : {f1(v)}/10">{f1(v)}</a></td>')

    lignes = ''
    for d in dests:
        n = notes[d['slug_fr']]
        ok = [m for m in range(12) if n[m] >= BON / 10]
        meil = texte_plages(plages(ok)) if ok else f'au mieux {MOIS[max(range(12), key=lambda m: n[m])]}'
        station = ' <small>(montagne)</small>' if str(d.get('mountain')).lower() == 'true' else ''
        lignes += (f'<tr><th scope="row"><a href="{fiche_annuelle(d["slug_fr"])}">{esc(d["nom_fr"])}</a>{station}</th>'
                   + ''.join(cellule(d, m) for m in range(12)) + f'<td class="py-p">{esc(meil)}</td></tr>')
    titre = f'Quand partir {pr} {pays} ? Météo par région et par mois'
    desc = (f'Quand partir {pr} {pays} : {v1[0].lower() + v1[1:]} Notes mois par mois de {len(dests)} destinations, '
            f'climat observé de 2016 à 2025.')
    canonical = site_url() + url(pays)
    jsonld = [{'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': 'Destinations', 'item': site_url() + '/destinations'},
        {'@type': 'ListItem', 'position': 2, 'name': pays, 'item': canonical}]}]
    css = css_page() + '\n' + lire(ROOT / 'templates' / 'fiche' / 'fiche.css') + '''
.py-tab td,.py-tab th{padding:6px 4px}
.py-c{display:inline-block;min-width:2.6em;padding:4px 0;border-radius:8px;font-weight:700;font-size:13px;text-align:center;text-decoration:none}
.py-c.n-bon{background:var(--jaune,#FFC400);color:var(--marine,#0B1B3F)}
.py-c.n-moyen{background:#A9B2C6;color:#0B1B3F}
.py-c.n-faible{background:var(--marine,#0B1B3F);color:#fff}
.py-p{font-size:13px;min-width:12em}
'''
    corps = f"""<body>
<div class="mg-haut">
<div class="mg-conteneur">
{entete(0, 'destinations')}
<main id="contenu">
<p class="fi-fil"><a href="/destinations">Destinations</a> › {esc(pays)}</p>
<h1 class="mg-titre mg-penche fi-titre">Quand partir {pr} {esc(pays)} ?</h1>
<div class="fi-verdict"><p><strong>{esc(v1)}</strong></p><p>{esc(v2)}</p>
<div class="fi-legende"><span><i class="n-bon"></i>bon mois (7,6 et plus)</span><span><i class="n-moyen"></i>moyen</span><span><i class="n-faible"></i>défavorable</span><span>Touchez une note pour la fiche du mois</span></div>
</div>
</main>
</div>
</div>

<section class="mg-section" aria-labelledby="t-dest">
<div class="mg-conteneur">
<h2 class="mg-titre mg-penche" id="t-dest">{len(dests)} destinations mois par mois</h2>
<div class="fi-tableau-cadre"><table class="fi-tableau py-tab">
<thead><tr><th>Destination</th>{''.join(f'<th class="fi-n">{INI[m]}</th>' for m in range(12))}<th>Meilleure période</th></tr></thead>
<tbody>{lignes}</tbody></table></div>
<p class="fi-note-tableau">Note MeteoGo sur 10 de la météo générale (confort, pluie, soleil), moyennes 2016 à 2025. En montagne, la fiche donne aussi les notes de ski et de randonnée.</p>
</div>
</section>
{pied()}
</body>
</html>"""
    return tete(titre, desc, canonical, titre, jsonld, css) + corps


def ecrire():
    par, notes = _donnees()
    (ROOT / 'pays').mkdir(exist_ok=True)
    for pays, dests in par.items():
        (ROOT / 'pays' / f'{slug_pays(pays)}.html').write_text(page(pays, dests, notes), encoding='utf-8')
    print(f'{len(par)} pages pays')

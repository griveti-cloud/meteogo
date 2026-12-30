"""
Page « Où partir au soleil toute l'année ? » à la charte MeteoGo (8/12/2026).

Même présentation que les pages « Où partir en [mois] » (lib/moteur_page.py),
à l'échelle de l'année : note moyenne des 12 mois, nombre de bons mois et frise
des 12 mois. Le calcul reste celui de lib/annual_engine.py ; js/annual-engine.js
réécrit les mêmes blocs, avec le même balisage, quand le visiteur change ses critères.
"""
import json

from lib.seuils import ton as _ton  # noqa: E402
from lib import annual_engine as AE
from lib.date_engine import I18N, PAGE, UC_MTN
from lib.charte import BON, entete, fiche_annuelle, maj, photo, pied, pilier, tete, loc
from lib.engine_render import R, esc, fmt
from lib.moteur_page import CHEVRON, ENVIES, EUROS, PROJETS, REGIONS_PHRASE, SECU_TXT, choix_regions, panneau_regions, VOLS, choix, css_page, options, sans_emoji

INI = ['J', 'F', 'M', 'A', 'M', 'J', 'J', 'A', 'S', 'O', 'N', 'D']
BONS = [(0, 'Peu importe'), (6, '6 mois et plus'), (9, '9 mois et plus'), (12, 'Les 12 mois')]
TRIS = [('score', 'Note sur l’année'), ('regular', 'Le plus de bons mois'), ('near', 'Les plus proches'), ('cheap', 'Les moins chères sur place')]

# Textes partagés avec js/annual-engine.js
TXA = {
    'list_0': 'Aucune destination ne correspond',
    'list_1': 'Une seule destination possible',
    'list_all': 'Les {k} destinations possibles',
    'list_n': 'Les {n} meilleures sur {k} destinations possibles',
    'count': '{n} destinations analysées : note moyenne des 12 mois, climat observé de 2016 à 2025.',
    'count_m': '{n} destinations analysées : note du meilleur mois, climat observé de 2016 à 2025.',
    'temps': '<b>{a} à {b} °C</b> max.', 'good': '<b>{g} bons mois</b> sur 12', 'flight': '≈ {h} de vol',
    'budget_t': 'Coût de la vie sur place : {b}', 'photo_t': 'Photo : {n}', 'cell': '{m} : {s}/10',
    'mini': '{g}/12 bons mois', 'see_all': 'Tout voir', 'see': 'Voir', 'none': 'Aucune destination avec ces critères',
    'empty': 'Aucune destination ne correspond. Allongez le temps de vol, élargissez la région ou baissez le nombre de bons mois demandé.',
}


def ton(v):
    return _ton(v)


class RenduA:
    """Mise en forme des blocs dynamiques (miroir des fonctions de rendu de js/annual-engine.js)."""

    def __init__(self):
        self.r = AE.RA('fr', '/meilleure-periode-{s}')
        self.L = self.r.L

    def frise(self, x):
        L, r = self.L, self.r
        return '<span class="mo-frise">' + ''.join(
            f'<i class="{ton(v)}" title="{esc(fmt(TXA["cell"], m=L["months"][i], s=r.f1(v)))}">{INI[i]}</i>' for i, v in enumerate(x['vals'])) + '</span>'

    def ligne(self, x, i):
        r, d, L = self.r, x['d'], self.L
        nom = d['n'][0]
        ph = d.get('ph')
        img = (f'<img class="mo-img" src="{esc(ph[0])}" alt="" width="72" height="72" loading="lazy" decoding="async" title="{esc(fmt(TXA["photo_t"], n=ph[1]))}">'
               if ph else f'<span class="mo-img mo-sans" aria-hidden="true">{esc(nom[:1])}</span>')
        alerte = f' · <span class="mo-alerte">{esc(sans_emoji(L["secu"][str(x["rl"])]))}</span>' if x['rl'] >= 2 else ''
        bi = max(1, min(5, d['bi']))
        return (f'<li class="mo-ligne"><a class="mo-lien" href="{fiche_annuelle(d["s"])}">'
                f'<span class="mo-rang">{i + 1}</span>{img}'
                f'<span class="mo-nom"><strong>{esc(nom)}</strong><span>{esc(d["p"][0])} · {esc(r.trajet(x) if x.get("proche") else fmt(TXA["flight"], h=r.fmt_h(x["h"])))}</span></span>'
                f'<span class="mo-infos"><span>{fmt(TXA["temps"], a=r.t0(x["t1"]), b=r.t0(x["t2"]))}</span>'
                f'<span>{fmt(TXA["good"], g=x["good"])} {self.frise(x)}</span>'
                f'<span title="{esc(fmt(TXA["budget_t"], b=sans_emoji(L["budget"][str(bi)])))}">{EUROS[bi]}{alerte}</span></span>'
                f'<span class="mg-note">{r.f1(x["score"])}<span class="mg-sur10">/10</span></span></a></li>')

    def mini(self, x):
        return (f'<li><span><a href="{fiche_annuelle(x["d"]["s"])}">{esc(x["d"]["n"][0])}</a></span>'
                f'<span>{esc(fmt(TXA["mini"], g=x["good"]))} · <b>{self.r.f1(x["score"])}</b></span></li>')

    def mini_mois(self, x, m):
        return (f'<li><span><a href="{fiche_annuelle(x["d"]["s"])}">{esc(x["d"]["n"][0])}</a></span>'
                f'<span><b>{self.r.f1(x["vals"][m])}</b></span></li>')

    def carte(self, f, st):
        return (f'<a class="mo-fait" href="{fiche_annuelle(f["x"]["d"]["s"])}">'
                f'<span class="mo-fait-cle">{esc(self.r.TA[f["k"]])}</span><span class="mo-fait-nom">{esc(f["x"]["d"]["n"][0])}</span>'
                f'<span class="mo-fait-txt">{esc(self.r.fact_text(f, st))}</span></a>')

    def titre_liste(self, n, k):
        if k == 0:
            return TXA['list_0']
        if k == 1:
            return TXA['list_1']
        return fmt(TXA['list_all'], k=k) if n >= k else fmt(TXA['list_n'], n=n, k=k)

    def bloc(self, titre, lien, lis):
        return (f'<div class="mo-bloc"><div class="mo-bloc-tete"><h3>{titre}</h3>{lien}</div>'
                f'<ul class="mo-mini">{lis}</ul></div>')

    def projets(self, view):
        return ''.join(self.bloc(esc(PROJETS[k]), f'<a href="?envie={k}" data-uc="{k}">{esc(TXA["see_all"])}</a>',
                                 ''.join(self.mini(x) for x in view['projects'][k]) or f'<li><span>{esc(TXA["none"])}</span></li>')
                       for k in ('plage', 'rando', 'ski'))

    def regions(self, view):
        return ''.join(self.bloc(esc(self.L['regions'][k]), f'<a href="?region={k}" data-reg="{k}">{esc(TXA["see"])}</a>',
                                 ''.join(self.mini(x) for x in view['regions'][k]))
                       for k in self.L['regions'] if k in view['regions'])

    def mois(self, view):
        L = self.L
        return ''.join(self.bloc(f'<a href="{pilier(m)}">{esc(maj(L["months"][m]))}</a>', f'<a href="{pilier(m)}">Classement</a>',
                                 ''.join(self.mini_mois(x, m) for x in view['months'][m])) for m in range(12))


def page(view, st, tete_args, config_js, js_src):
    rd = RenduA()
    L = rd.L
    lo = loc()
    rows = view['rows']
    credits = [p for p in (photo(x['d']['s'], 160, 160) for x in rows[:st['shown']]) if p]
    mois_choix = ''.join(f'<option value="{pilier(i)}">en {esc(L["months"][i])}</option>' for i in range(12)) \
        + f'<option value="/{lo["pilier"]["all_year_url"][:-5]}" selected>n’importe quand</option>'
    dep_opts = options([(i, d[0]) for i, d in enumerate(L['deps'])], st['dep']) + f'<option value="other">{esc(L["t"]["other_city"])}</option>'
    count = fmt(TXA['count_m' if st['uc'] in UC_MTN else 'count'], n=view['n_uc'])
    autres = (f'<a href="/{lo["classement_pages"]["mondial"]["fr_file"][:-5]}">Classement mondial</a>'
              f'<a href="/{lo["map"]["map_filename"][:-5]}">Carte du climat</a><a href="/destinations">Toutes les destinations</a>')
    corps = f"""<body>
<div class="mg-haut">
<div class="mg-conteneur">
{entete(0, 'ou-partir')}
<main id="contenu">
<h1 class="mg-titre mg-penche mo-titre">Où partir au soleil toute l’année ?</h1>
<form class="mo-outil" id="me-tool" action="" method="get" aria-label="Critères">
<p class="mo-phrase mg-penche">Pour {choix('envie', 'Envie', options(ENVIES, st['uc']), 'me-uc')}, <span class="mg-choix"><select id="me-mois" aria-label="Période">{mois_choix}</select>{CHEVRON}</span>, depuis {choix('depart', 'Ville de départ', dep_opts, 'me-dep')}, {choix_regions(st)}.</p>
{panneau_regions(L, st)}
<div class="mo-ville" id="me-city" hidden><input type="search" id="me-city-q" autocomplete="off" placeholder="{esc(L['t']['city_ph'])}" aria-label="{esc(L['t']['city_ph'])}"><div class="mo-ville-sug" id="me-city-sug" role="listbox"></div></div>
<div class="mo-reglages">
<details><summary>Filtres</summary><div class="mo-panneau">
<label>Éloignement<select id="me-fly">{options(VOLS, st['fly'])}</select></label>
<label>Bons mois dans l’année<select id="me-good">{options(BONS, st['good'])}</select></label>
<label>Budget sur place<select id="me-budget">{options([(v, sans_emoji(t)) for v, t in L['budget_opts']], st['budget'])}</select></label>
<label>Sécurité<select id="me-secu">{options([(v, SECU_TXT[v]) for v, _ in L['secu_opts']], st['rl'])}</select></label>
</div></details>
</div>
</form>
</main>
</div>
</div>

<section class="mg-section mo-resultats" id="me-classement" aria-labelledby="me-rank-title">
<div class="mg-conteneur">
<div class="mo-tete"><div><h2 id="me-rank-title">{esc(rd.titre_liste(min(st['shown'], len(rows)), len(rows)))}</h2>
<p id="me-count">{esc(count)}</p></div>
<label class="mo-tri"><span>Trier par</span> <select id="me-sort">{options(TRIS, st['sort'])}</select></label></div>
<ol class="mo-liste" id="me-list">{''.join(rd.ligne(x, i) for i, x in enumerate(rows[:st['shown']]))}</ol>
<button type="button" class="mo-plus" id="me-more"{'' if len(rows) > st['shown'] else ' hidden'}>Afficher 25 de plus</button>
<div class="mo-legende"><span>Une case par mois :</span><span><i class="n-bon"></i>bon mois (7,6 et plus)</span><span><i class="n-moyen"></i>moyen (5 à 7,5)</span><span><i class="n-faible"></i>défavorable</span><span>€ à €€€€€ : coût de la vie sur place</span></div>
<h3 class="mo-sous-titre">Autres façons de choisir</h3>
<div class="mo-faits" id="me-facts">{''.join(rd.carte(f, st) for f in view['facts'])}</div>
</div>
</section>

<section class="mg-section mg-fond-gris" aria-labelledby="t-mois">
<div class="mg-conteneur">
<h2 class="mg-titre mg-penche" id="t-mois">Vous avez un mois en tête ?</h2>
<p class="mo-chapo">Les 3 meilleures destinations de chaque mois ; chaque mois a son classement complet, au jour près.</p>
<div class="mo-blocs mo-quatre" id="me-bymonth">{rd.mois(view)}</div>
</div>
</section>

<section class="mg-section" aria-labelledby="t-envies">
<div class="mg-conteneur">
<h2 class="mg-titre mg-penche" id="t-envies">Selon votre envie</h2>
<p class="mo-chapo">Ski et randonnée : note du meilleur mois.</p>
<div class="mo-blocs" id="me-projects">{rd.projets(view)}</div>
</div>
</section>

<section class="mg-section mg-fond-gris" aria-labelledby="t-regions">
<div class="mg-conteneur">
<h2 class="mg-titre mg-penche" id="t-regions">Par région, toute l’année</h2>
<div class="mo-blocs mo-quatre" id="me-regions">{rd.regions(view)}</div>
<div class="mo-autres">{autres}</div>
</div>
</section>

<section class="mg-section" aria-labelledby="t-methode">
<div class="mg-conteneur mo-methode">
<div><h3 id="t-methode">Comment ce classement est calculé</h3><ul>
<li>Note sur l’année : moyenne des notes MeteoGo des 12 mois (ski et randonnée : note du meilleur mois).</li>
<li>Bon mois : note de 7,6 sur 10 et plus.</li>
<li>Températures : la plus basse et la plus haute des maximales mensuelles.</li>
<li>Données : réanalyse ERA5 2016 à 2025, jours de pluie et ensoleillement recalés sur les stations météo.</li></ul></div>
<div><h3>Ce qu’il faut savoir</h3><ul>
<li>Une note annuelle lisse les saisons : regardez la frise des 12 mois avant de choisir vos dates.</li>
<li>Temps de vol estimé d’après la distance (45 min plus la distance à 850 km/h), pour un vol direct.</li>
<li>Pays où le Royaume-Uni ou le Canada déconseillent les voyages (tous, ou non essentiels) exclus par défaut ; les pays dont seules certaines zones sont déconseillées restent affichés, avec la mention.</li></ul></div>
</div>
</section>
{pied(credits)}
<script>window.BDW_ANNUAL={config_js};</script>
<script src="{js_src}" defer></script>
</body>
</html>"""
    titre, desc, canonical, jsonld, hreflang = tete_args
    return tete(titre, desc, canonical, titre, jsonld, css_page(), hreflang) + corps


def config_client(st, data_url):
    L = I18N['fr']
    keep = {k: L[k] for k in ('months', 'ms', 'uc', 'uc_t', 'regions', 'secu', 'budget', 'deps', 'nf', 't')}
    return json.dumps({'lang': 'fr', 'state': st, 'data': data_url, 'annual': '/meilleure-periode-{s}', 'page': PAGE, 'i18n': keep,
                       't': AE.A18N['fr']['t'], 'tx': TXA, 'proj': PROJETS, 'ini': INI, 'bon': BON / 10, 'mois_url': [pilier(i) for i in range(12)], 'regp': REGIONS_PHRASE},
                      ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')

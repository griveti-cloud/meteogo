"""Page « Questions fréquentes » (faq.html), à la charte MeteoGo.

Les réponses s'appuient sur le code : pondération de la note (scoring.profile_score),
seuil du bon mois (lib.charte.BON), période des données (2016 à 2025), nombre de
destinations. À relire si l'un de ces éléments change."""
import html
import re

from lib.charte import MOIS_FR, nb_destinations, ROOT, carte, entete, mois_vedette, pied, pilier, tete
from lib.sites import site_url

# ── FAQ ──
FAQ = [
    ('Comprendre la note', [
        ('Comment la note sur 10 est-elle calculée ?',
         '<p>La note générale combine trois mesures du climat observé : la température maximale (40&nbsp;% de la note), '
         'la pluie (35&nbsp;%) et l’ensoleillement (25&nbsp;%). Elle est ensuite réduite quand l’air est lourd et humide, '
         'ou au contraire très sec.</p><p>Les notes de la plage, du ski et de la randonnée suivent leurs propres '
         'critères : température de la mer pour la plage, altitude, glacier et saison d’ouverture pour le ski.</p>'),
        ('Qu’est-ce qu’un bon mois ?',
         '<p>Un mois qui obtient <strong>7,6 sur 10 ou plus</strong>. Entre 5 et 7,5, il est moyen ; '
         'en dessous de 5, la météo est défavorable.</p>'),
        ('Pourquoi une destination tropicale a-t-elle une note basse en été ?',
         '<p>Sous les tropiques, l’été est souvent la saison des pluies. La note tient compte des averses '
         'et de la forte humidité, même quand il fait chaud.</p>'),
    ]),
    ('Les données', [
        ('D’où viennent les données ?',
         '<p>Du climat observé de 2016 à 2025 : la réanalyse ERA5 du centre européen ECMWF, fournie par '
         '<a href="https://open-meteo.com/" rel="noopener">Open-Meteo.com</a> (licence CC BY 4.0), '
         'recalée en partie sur les normales des stations météo.</p>'),
        ('Est-ce une prévision ?',
         '<p>Non. MeteoGo décrit ce qui s’est réellement passé ces dix dernières années à la période choisie. '
         'C’est une probabilité, pas une garantie : une année peut s’écarter de la moyenne.</p>'),
        ('Combien de destinations sont couvertes ?',
         '<p>{nd} destinations et {np} pays. Votre destination manque ? '
         '<a href="/contact">Écrivez-nous</a>, la liste s’agrandit régulièrement.</p>'),
    ]),
    ('Utiliser le site', [
        ('Comment trouver où partir à une date donnée ?',
         '<p>Ouvrez la page <a href="{pilier}">Où partir en {fmn}</a> (ou un autre mois) : '
         'les destinations y sont classées selon la météo, et vous pouvez filtrer par envie, durée de vol et budget.</p>'),
        ('À quoi sert la carte du climat ?',
         '<p>La <a href="{carte}">carte du climat</a> montre les {nd} destinations sur une seule carte, colorées selon '
         'leur note du mois choisi. Pratique pour repérer une région où il fait beau, puis ouvrir la fiche '
         'd’une destination.</p>'),
        ('Comment savoir quand partir dans une destination précise ?',
         '<p>Cherchez-la dans <a href="/destinations">Toutes les destinations</a> : sa fiche donne la note de '
         'chaque mois, les meilleures périodes et le détail mois par mois.</p>'),
    ]),
    ('Le site', [
        ('MeteoGo est-il gratuit ?',
         '<p>Oui, sans abonnement ni compte. Le site se finance par des liens partenaires (vols, hébergement, '
         'activités) : si vous réservez par ces liens, MeteoGo peut percevoir une commission.</p>'),
        ('Qui est derrière MeteoGo ?',
         '<p>Un projet indépendant français, édité par MeteoGo EI micro, à Chatou (Yvelines). '
         'Plus de détails sur la page <a href="/a-propos">À propos</a>.</p>'),
        ('Quelles données sur moi sont collectées ?',
         '<p>Aucun compte n’est nécessaire. Le site mesure sa fréquentation avec Google Analytics. '
         'Détails dans la <a href="/confidentialite">politique de confidentialité</a>.</p>'),
    ]),
]

CSS_FAQ = """
.fi-fil{margin:4px 0 0;font-size:13px;font-weight:700}
.fi-fil a{text-decoration:none;color:#011A48}
.cl-titre{font-size:34px;line-height:1.1;margin:8px 0 0}
@media(min-width:760px){.cl-titre{font-size:52px}}
.fq-intro{max-width:720px;font-size:18px;line-height:1.5;color:#011A48;margin:10px 0 0}
.fq-groupe:first-child{margin-top:0}
.fq-groupe{margin-top:36px}
.fq-groupe h2{margin-bottom:12px}
.fq{border:1px solid #E3E7EF;border-radius:14px;background:#fff;margin-bottom:10px;overflow:hidden}
.fq summary{list-style:none;cursor:pointer;display:flex;align-items:center;justify-content:space-between;gap:16px;
  padding:16px 18px;font-size:17px;font-weight:800;color:#011A48}
.fq summary::-webkit-details-marker{display:none}
.fq summary::after{content:"";flex-shrink:0;width:30px;height:30px;border-radius:50%;background:#FFC400 url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M6 9l6 6 6-6' fill='none' stroke='%23011A48' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E") center/16px no-repeat;transition:transform .2s}
.fq[open] summary::after{transform:rotate(180deg)}
.fq-r{padding:0 18px 16px;font-size:16px;line-height:1.6;color:#22304F}
.fq-r p{margin:0 0 8px}
.fq-r a{color:#011A48;font-weight:700}
.fq-fin{margin-top:36px;padding:22px;border-radius:16px;background:#F4F6FA}
.fq-fin p{margin:0;font-size:16px}
"""


def ecrire():
    """Écrit faq.html à la racine (page non versionnée)."""
    fm = mois_vedette()
    adresse_mois = pilier(fm)
    nd, npays = nb_destinations()
    corps, ld = [], []
    for gi, (titre, items) in enumerate(FAQ):
        blocs = []
        for q, r in items:
            r = r.replace('{pilier}', adresse_mois).replace('{carte}', carte()).replace('{fmn}', MOIS_FR[fm]).replace('{nd}', str(nd)).replace('{np}', str(npays))
            blocs.append(f'<details class="fq"{" open" if gi == 0 and not blocs else ""}><summary>{html.escape(q)}</summary>'
                         f'<div class="fq-r">{r}</div></details>')
            ld.append({'@type': 'Question', 'name': q,
                       'acceptedAnswer': {'@type': 'Answer', 'text': re.sub(r'<[^>]+>', '', r)}})
        corps.append(f'<div class="fq-groupe"><h2 class="mg-titre mg-penche">{html.escape(titre)}</h2>{"".join(blocs)}</div>')
    jsonld = [{'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': ld}]
    h = tete('Questions fréquentes sur MeteoGo', 'La note météo sur 10, les données, la carte du climat : '
             'les réponses aux questions les plus courantes.', site_url() + '/faq', 'Questions fréquentes', jsonld,
             CSS_FAQ)
    s = f"""{h}
<body>
<div class="mg-haut">
<div class="mg-conteneur">
{entete(fm)}
<main id="contenu">
<p class="fi-fil"><a href="/">Accueil</a> › Questions fréquentes</p>
<h1 class="mg-titre mg-penche cl-titre">Questions fréquentes</h1>
<p class="fq-intro">La note sur 10, l’origine des données, la carte du climat : l’essentiel en douze réponses.</p>
</main>
</div>
</div>
<section class="mg-section"><div class="mg-conteneur" style="max-width:860px">
{''.join(corps)}
<div class="fq-fin"><p><strong>Vous ne trouvez pas votre réponse ?</strong> <a href="/contact">Écrivez-nous</a>, ou lisez <a href="/methodologie">notre méthode</a> en détail.</p></div>
</div></section>
{pied()}
</body>
</html>"""
    (ROOT / 'faq.html').write_text(s, encoding='utf-8')



#!/usr/bin/env python3
"""Maquettes, site de test seulement (jamais en production) :
- mise en avant de la carte du climat sur l'accueil, une fiche annuelle, une fiche mensuelle
  et une page « Où partir en mai », plus une entrée « Carte » dans la navigation ;
- nouvelle page FAQ à la charte.
À lancer APRÈS la construction du site : part des pages générées et écrit dans /maquettes/."""
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lib.charte import tete, entete, pied, mois_vedette  # noqa: E402

OUT = ROOT / 'maquettes'
NOINDEX = '<meta name="robots" content="noindex,nofollow"/>'
MOIS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août',
        'septembre', 'octobre', 'novembre', 'décembre']

CSS = """
.cp{display:grid;grid-template-columns:1.35fr 1fr;align-items:center;gap:0;border-radius:20px;overflow:hidden;
  background:#011A48;color:#fff;text-decoration:none;box-shadow:0 10px 30px rgba(1,26,72,.18)}
.cp-img{display:block;position:relative;height:100%;min-height:260px;background:#D6E4F2}
.cp-img img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:35% 40%}
.cp-texte{padding:28px 30px}
.cp-texte .mg-surtitre{color:#FFC400}
.cp-texte h2{font-family:"Baloo 2",system-ui,sans-serif;font-weight:800;font-size:30px;line-height:1.1;margin:6px 0 10px;transform:skewX(-8deg);transform-origin:left bottom}
.cp-texte p{color:#D5DCEA;font-size:16px;line-height:1.5;margin:0}
.cp-legende{display:flex;flex-wrap:wrap;gap:6px 14px;margin:14px 0 0;font-size:13px;color:#D5DCEA}
.cp-legende i{display:inline-block;width:11px;height:11px;border-radius:50%;border:1.5px solid #011A48;margin-right:5px;vertical-align:-1px;box-shadow:0 0 0 1px #fff}
.cp-btn{display:inline-flex;align-items:center;gap:8px;margin-top:18px;min-height:48px;padding:0 22px;border-radius:999px;background:#FFC400;color:#011A48;font-weight:800;font-size:16px}
.cp:hover .cp-btn{background:#FFD23F}
.cp-mois{display:flex;flex-wrap:wrap;gap:6px;margin-top:14px}
.cp-mois a{display:inline-flex;align-items:center;min-height:34px;padding:0 12px;border-radius:999px;border:2px solid #011A48;color:#011A48;font-weight:700;font-size:13px;text-decoration:none;background:#fff}
.cp-mois a:hover{background:#FFC400}
.cb{display:flex;align-items:center;gap:16px;margin-top:16px;padding:12px;border:2px solid #011A48;border-radius:16px;background:#fff;color:#011A48;text-decoration:none}
.cb img{width:150px;height:84px;object-fit:cover;object-position:46% 38%;border-radius:10px;flex-shrink:0;background:#D6E4F2}
.cb strong{display:block;font-size:17px;font-weight:800;color:#011A48}
.cb span{display:block;font-size:14px;color:#4A5670;margin-top:2px}
.cb em{margin-left:auto;flex-shrink:0;font-style:normal;font-weight:800;background:#FFC400;border-radius:999px;padding:10px 16px;white-space:nowrap}
.cb:hover em{background:#FFD23F}
.mq-bandeau{position:sticky;top:0;z-index:50;background:#B91C1C;color:#fff;font:700 13px Inter,system-ui,sans-serif;text-align:center;padding:6px 10px}
.mq-bandeau a{color:#fff}
@media(max-width:760px){
  .cp{grid-template-columns:1fr}
  .cp-img{min-height:180px}
  .cp-texte{padding:22px}
  .cp-texte h2{font-size:25px}
  .cb{flex-wrap:wrap}
  .cb img{width:100%;height:120px}
  .cb em{margin-left:0;width:100%;text-align:center}
}
"""


def bandeau(titre):
    liens = ' · '.join(f'<a href="/maquettes/{f}">{t}</a>' for t, f in [
        ('Accueil', 'accueil.html'), ('Fiche annuelle', 'fiche-lisbonne.html'),
        ('Fiche mensuelle', 'fiche-lisbonne-mai.html'), ('Où partir en mai', 'ou-partir-en-mai.html'),
        ('FAQ', 'faq.html')])
    return f'<div class="mq-bandeau">Maquette : {html.escape(titre)} · {liens}</div>'


def nav_carte(s):
    """Entrée « Carte du climat » dans la navigation principale, après « Destinations »."""
    return re.sub(r'(<a href="/destinations"(?: aria-current="page")?>Destinations</a>)',
                  r'\1\n<a href="/carte">Carte du climat</a>', s)


def preparer(s, titre):
    s = s.replace('</head>', f'{NOINDEX}\n<style>{CSS}</style>\n</head>', 1)
    s = re.sub(r'<meta name="robots"[^>]*index,follow[^>]*/?>', '', s)
    s = re.sub(r'(<body[^>]*>)', lambda m: m.group(1) + bandeau(titre), s, count=1)
    return nav_carte(s)


def encart_accueil(mi):
    puces = ''.join(f'<a href="/carte?m={i + 1}">{m.capitalize()}</a>' for i, m in enumerate(MOIS))
    return f"""<section class="mg-section" aria-labelledby="titre-carte" style="padding-top:0">
<div class="mg-conteneur">
<a class="cp" href="/carte?m={mi + 1}">
<span class="cp-img"><img src="/img/carte-apercu.webp" alt="Aperçu de la carte du climat : les destinations en jaune ont une bonne météo" width="1100" height="560" loading="lazy"></span>
<span class="cp-texte"><p class="mg-surtitre">Carte du climat</p>
<h2 id="titre-carte">Le beau temps, vu du ciel</h2>
<p>686 destinations sur une seule carte, colorées selon leur note du mois choisi. En jaune, là où il fait beau.</p>
<span class="cp-legende"><span><i style="background:#FFC400"></i>Excellent</span><span><i style="background:#FFE58A"></i>Très bon</span><span><i style="background:#C3CBDA"></i>Moyen</span><span><i style="background:#7A859C"></i>Défavorable</span></span>
<span class="cp-btn">Voir la carte de {MOIS[mi]} →</span></span>
</a>
<nav class="cp-mois" aria-label="Ouvrir la carte sur un mois">{puces}</nav>
</div>
</section>
"""


def bande_fiche(nom, slug, mi=None):
    q = f'?d={slug}' + (f'&m={mi + 1}' if mi is not None else '')
    quand = f'en {MOIS[mi]}' if mi is not None else 'mois par mois'
    return (f'<a class="cb" href="/carte{q}"><img src="/img/carte-apercu.webp" alt="" width="150" height="84" loading="lazy">'
            f'<span><strong>{html.escape(nom)} et ses voisines sur la carte du climat</strong>'
            f'<span>Comparez d’un coup d’œil la météo {quand} des destinations proches.</span></span>'
            f'<em>Voir sur la carte →</em></a>')


def maquette_page(src, dst, titre, transfo):
    s = (ROOT / src).read_text(encoding='utf-8')
    s2 = transfo(s)
    if s2 == s:
        raise SystemExit(f'{src} : point d’insertion introuvable')
    (OUT / dst).write_text(preparer(s2, titre), encoding='utf-8')


# ── FAQ ──
FAQ = [
    ('Comprendre la note', [
        ('Comment la note sur 10 est-elle calculée ?',
         '<p>La note générale combine trois mesures du climat observé : la température maximale (40 % de la note), '
         'la pluie (35 %) et l’ensoleillement (25 %). Elle est ensuite réduite quand l’air est lourd et humide, '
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
         '<p>686 destinations et 45 pays. Votre destination manque ? '
         '<a href="/contact">Écrivez-nous</a>, la liste s’agrandit régulièrement.</p>'),
    ]),
    ('Utiliser le site', [
        ('Comment trouver où partir à une date donnée ?',
         '<p>Ouvrez la page <a href="/ou-partir-en-{fm}">Où partir en {fmn}</a> (ou un autre mois) : '
         'les destinations y sont classées selon la météo, et vous pouvez filtrer par envie, durée de vol et budget.</p>'),
        ('À quoi sert la carte du climat ?',
         '<p>La <a href="/carte">carte du climat</a> montre les 686 destinations sur une seule carte, colorées selon '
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


def page_faq():
    fm = mois_vedette()
    slug_m = ['janvier', 'fevrier', 'mars', 'avril', 'mai', 'juin', 'juillet', 'aout', 'septembre',
              'octobre', 'novembre', 'decembre'][fm]
    corps, ld = [], []
    for gi, (titre, items) in enumerate(FAQ):
        blocs = []
        for q, r in items:
            r = r.replace('{fm}', slug_m).replace('{fmn}', MOIS[fm])
            blocs.append(f'<details class="fq"{" open" if gi == 0 and not blocs else ""}><summary>{html.escape(q)}</summary>'
                         f'<div class="fq-r">{r}</div></details>')
            ld.append({'@type': 'Question', 'name': q,
                       'acceptedAnswer': {'@type': 'Answer', 'text': re.sub(r'<[^>]+>', '', r)}})
        corps.append(f'<div class="fq-groupe"><h2 class="mg-titre mg-penche">{html.escape(titre)}</h2>{"".join(blocs)}</div>')
    jsonld = [{'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': ld}]
    h = tete('Questions fréquentes sur MeteoGo', 'La note météo sur 10, les données, la carte du climat : '
             'les réponses aux questions les plus courantes.', '/faq', 'Questions fréquentes', jsonld,
             CSS + CSS_FAQ, robots=NOINDEX)
    s = f"""{h}
<body>
{bandeau('nouvelle FAQ')}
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
    (OUT / 'faq.html').write_text(nav_carte(s), encoding='utf-8')


def main():
    OUT.mkdir(exist_ok=True)

    mi = mois_vedette()
    maquette_page('index.html', 'accueil.html', 'carte sur l’accueil', lambda s: s.replace(
        '<section class="mg-section mg-fond-marine" id="calendrier"',
        encart_accueil(mi) + '\n<section class="mg-section mg-fond-marine" id="calendrier"', 1))
    cartes = '<div id="carte-monde" class="fi-carte"></div><div id="carte-region" class="fi-carte"></div></div>'
    maquette_page('meilleure-periode-lisbonne.html', 'fiche-lisbonne.html', 'carte sur la fiche annuelle',
                  lambda s: s.replace(cartes, cartes + bande_fiche('Lisbonne', 'lisbonne'), 1))
    maquette_page('lisbonne-meteo-mai.html', 'fiche-lisbonne-mai.html', 'carte sur la fiche mensuelle',
                  lambda s: s.replace(cartes, cartes + bande_fiche('Lisbonne', 'lisbonne', 4), 1))
    maquette_page('ou-partir-en-mai.html', 'ou-partir-en-mai.html', 'carte sur la page du mois',
                  lambda s: s.replace('<section class="mg-section mg-fond-gris" aria-labelledby="t-mois">',
                                        encart_accueil(4).replace('style="padding-top:0"', '')
                                        + '<section class="mg-section mg-fond-gris" aria-labelledby="t-mois">', 1))
    page_faq()
    print('Maquettes écrites dans', OUT.relative_to(ROOT))


if __name__ == '__main__':
    main()

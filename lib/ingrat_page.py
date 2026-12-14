"""Page « Grandes destinations, climat ingrat : quand y aller quand même » (maquette, 14/12/2026).

Liste calculée : parmi les 150 destinations les plus consultées sur Wikivoyage (français et anglais,
data/interet_touristique.json), hors villes peu touristiques et hors montagne, celles qui ont au plus
deux « bons mois » (7,6 ou plus), classées par note moyenne. Les phrases sont écrites à la main
(PHRASES) ; une destination sans phrase n'est pas affichée. Destinations aux données douteuses
écartées tant qu'elles ne sont pas corrigées (DOUTEUSES).
"""
import csv
import json
import statistics as st

from lib.charte import BON, entete, fiche_annuelle, fiche_mois, lire, pied, tete
from lib.engine_render import esc
from lib.fiche_page import INI, MOIS, ROOT, f1, ton
from lib.moteur_page import css_page
from lib.sites import site_url

URL = '/climat-ingrat'
TOP = 150
# point de rosée ou ensoleillement invraisemblables (vérification du 14/12/2026) : à corriger avant
DOUTEUSES = {'tokyo', 'venise', 'toulouse', 'corse', 'reunion', 'florence', 'kandy', 'rishikesh',
             'lake-district', 'wild-atlantic-way'}

PHRASES = {
    'bergen': 'La ville la plus pluvieuse d’Europe ou presque. Les fjords valent largement le K-way.',
    'reykjavik': 'On y vient pour les aurores et les geysers, pas pour la terrasse. En juillet, le vent se calme un peu.',
    'edimbourg': 'Le château a l’habitude des nuages. Le festival d’août s’en accommode depuis 1947.',
    'dublin': 'La pluie y est fine mais fidèle. Les pubs ont été inventés pour ça.',
    'helsinki': 'Six mois d’hiver, mais des nuits blanches en juin qui font tout pardonner.',
    'hambourg': 'Il y pleut un jour sur deux : le port est plus beau sous un ciel bas, paraît-il.',
    'oslo': 'Les musées sont chauffés et l’été, court, est lumineux.',
    'munich': 'Les orages d’été arrosent les Biergärten, mais la bière n’a jamais souffert de la pluie.',
    'amsterdam': 'Vent, averses, éclaircies : la météo change plus vite que les vélos ne passent.',
    'copenhague': 'Le Danois a un mot pour le confort à l’abri du gris : hygge.',
    'londres': 'Sa réputation pluvieuse est exagérée : il pleut moins qu’à Nice en volume, mais plus souvent.',
    'bruxelles': 'Grise mais gourmande : les gaufres se mangent aussi sous le crachin.',
    'singapour': 'Trente degrés et l’air d’un hammam toute l’année, mais tout est climatisé, même les jardins.',
    'chongqing': 'Surnommée la ville du brouillard : 2,7 heures de soleil par jour en moyenne. Le piment réchauffe.',
}


def _donnees():
    dest = {r['slug_fr']: r for r in csv.DictReader(open(ROOT / 'data' / 'destinations.csv', encoding='utf-8-sig'))}
    clim = {}
    for r in csv.DictReader(open(ROOT / 'data' / 'climate.csv', encoding='utf-8')):
        clim.setdefault(r['slug'], {})[int(r['mois_num'])] = r
    vues = json.loads((ROOT / 'data' / 'interet_touristique.json').read_text(encoding='utf-8'))
    peu = set(json.loads((ROOT / 'data' / 'interet_touristique_politique.json').read_text(encoding='utf-8'))['peu_touristiques'])
    return dest, clim, vues, peu


def selection():
    dest, clim, vues, peu = _donnees()
    cands = []
    for s, v in vues.items():
        if s not in clim or s in peu or str(dest[s].get('mountain')) == 'True':
            continue
        cands.append(((v.get('vues_voy_fr') or 0) + (v.get('vues_voy_en') or 0), s))
    top = [s for _, s in sorted(cands, reverse=True)[:TOP]]
    out = []
    for s in top:
        n = [float(clim[s][m]['score']) for m in range(1, 13)]
        if sum(x >= BON / 10 for x in n) <= 2 and s in PHRASES and s not in DOUTEUSES:
            out.append((round(st.mean(n), 1), s, n))
    return sorted(out), dest, clim


def coince(ms):
    """Les deux défauts climatiques les plus marqués de l'année, en mots simples."""
    tx = st.mean(float(r['tmax']) for r in ms)
    pl = st.mean(float(r['rain_pct']) for r in ms)
    so = st.mean(float(r['sun_h']) for r in ms)
    ro = st.mean(float(r['dew_point_mean']) for r in ms)
    d = []
    if ro >= 21:
        d.append((3, 'chaleur moite toute l’année'))
    if pl >= 45:
        d.append((pl / 15, f'pluie un jour sur deux ({round(pl)} % des jours)'))
    elif pl >= 30:
        d.append((pl / 20, f'pluie fréquente ({round(pl)} % des jours)'))
    if so <= 4.5:
        d.append((5 - so, f'peu de soleil ({f1(so)} h par jour en moyenne)'))
    if tx <= 13:
        d.append((14 - tx, f'fraîcheur ({round(tx)} °C l’après-midi en moyenne sur l’année)'))
    return [t for _, t in sorted(d, reverse=True)[:2]]


def page():
    sel, dest, clim = selection()
    cartes = ''
    for rang, (moy, s, n) in enumerate(sel, 1):
        d = dest[s]
        ms = [clim[s][m] for m in range(1, 13)]
        b = max(range(12), key=lambda m: (n[m], -m))
        r = ms[b]
        bande = ''.join(f'<a href="{fiche_mois(s, m)}" class="{ton(n[m])}" title="{MOIS[m].capitalize()} : {f1(n[m])}/10">'
                        f'{INI[m]}<small>{f1(n[m])}</small></a>' for m in range(12))
        cartes += f"""<article class="ci-carte">
<p class="ci-rang">{rang}</p>
<div class="ci-corps">
<h3><a href="{fiche_annuelle(s)}">{esc(d['nom_fr'])}</a> <small>{esc(d['pays'])}</small></h3>
<p class="ci-phrase">{esc(PHRASES[s])}</p>
<p class="ci-coince"><b>Ce qui coince :</b> {esc(' ; '.join(coince(ms)))}.</p>
<p class="ci-mieux"><b>Le moins pire :</b> <a href="{fiche_mois(s, b)}">{MOIS[b]}</a>, {f1(n[b])}/10 ({round(float(r['tmax']))} °C, {f1(float(r['sun_h']))} h de soleil, pluie {round(float(r['rain_pct']))} % des jours)</p>
<div class="mg-bande fi-bande ci-bande" aria-label="Note de chaque mois">{bande}</div>
</div>
<p class="ci-moy"><span class="mg-note">{f1(moy)}</span><small>moyenne sur l’année</small></p>
</article>
"""
    titre = 'Grandes destinations, climat ingrat : quand y aller quand même'
    desc = ('Bergen, Dublin, Amsterdam, Singapour… Les destinations les plus visitées dont la météo ne brille pas, '
            'et le mois où elle fait le moins de dégâts. Climat observé de 2016 à 2025.')
    canonical = site_url() + URL
    css = css_page() + '\n' + lire(ROOT / 'templates' / 'fiche' / 'fiche.css') + '''
.ci-liste{display:grid;gap:16px}
.ci-carte{display:grid;grid-template-columns:auto 1fr auto;gap:14px;align-items:start;background:#fff;border-radius:20px;padding:18px 18px 16px;border:2px solid var(--marine,#011A48)}
.ci-rang{font:800 34px/1 var(--titre,inherit);color:var(--marine,#011A48);margin:0;min-width:1.2em}
.ci-corps h3{margin:0 0 6px;font-size:22px}.ci-corps h3 a{color:inherit}.ci-corps h3 small{font-weight:500;font-size:14px;color:#5b6478}
.ci-phrase{margin:0 0 8px;font-style:italic}
.ci-coince,.ci-mieux{margin:0 0 6px;font-size:15px}
.ci-bande{margin-top:10px}
.ci-moy{margin:0;text-align:center}.ci-moy small{display:block;font-size:11px;color:#5b6478;max-width:6em}
@media (max-width:640px){.ci-carte{grid-template-columns:auto 1fr}.ci-moy{grid-column:2;text-align:left}.ci-moy small{display:inline;margin-left:6px}}
'''
    corps = f"""<body>
<div class="mg-haut">
<div class="mg-conteneur">
{entete(0, 'destinations')}
<main id="contenu">
<h1 class="mg-titre mg-penche fi-titre">Grandes destinations, climat ingrat</h1>
<div class="fi-verdict"><p><strong>Elles attirent des millions de visiteurs, mais leur météo ne décroche presque jamais un bon mois.</strong></p>
<p>On y va pour autre chose. Voici quand y aller quand même : le mois où le climat fait le moins de dégâts.</p></div>
</main>
</div>
</div>
<section class="mg-section" aria-labelledby="t-liste">
<div class="mg-conteneur">
<h2 class="mg-titre mg-penche" id="t-liste">{len(sel)} destinations courageuses</h2>
<div class="ci-liste">
{cartes}</div>
<p class="fi-note-tableau">Sélection : parmi les 150 destinations les plus consultées sur Wikivoyage (français et anglais), celles qui ont au plus deux mois à 7,6/10 ou plus, de la moins bien notée à la mieux notée. Notes MeteoGo de la météo générale (confort, pluie, soleil), climat observé de 2016 à 2025. La note est pensée pour le confort au soleil : une ville fraîche peut rester très agréable à visiter.</p>
</div>
</section>
{pied()}
</body>
</html>"""
    return tete(titre, desc, canonical, titre, [], css, robots='<meta name="robots" content="noindex, follow">') + corps


def ecrire():
    (ROOT / 'climat-ingrat.html').write_text(page(), encoding='utf-8')

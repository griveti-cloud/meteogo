#!/usr/bin/env python3
"""Pages pratiques à la charte : méthode, à propos, contact, mentions légales,
confidentialité. Écrites à la racine (pages non versionnées).

Les chiffres de la méthode viennent du code et des données (scoring.py,
data/climate.csv) au moment de la génération : à relire si le calcul change."""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lib.charte import carte, entete, mois_vedette, nb_destinations, pied, tete  # noqa: E402
from lib.date_engine import SKI_DUPES  # noqa: E402
from lib.sites import CONTACT_EMAIL, site_url  # noqa: E402

PAGES = [('Méthode', 'methodologie'), ('À propos', 'a-propos'), ('Contact', 'contact'),
         ('Mentions légales', 'mentions-legales'), ('Confidentialité', 'confidentialite')]

CSS = """
.fi-fil{margin:4px 0 0;font-size:13px;font-weight:700}
.fi-fil a{text-decoration:none;color:#011A48}
.cl-titre{font-size:34px;line-height:1.1;margin:8px 0 0}
@media(min-width:760px){.cl-titre{font-size:52px}}
.pr-chapo{max-width:760px;font-size:18px;line-height:1.5;color:#011A48;margin:10px 0 0}
.pr-maj{font-size:13px;font-weight:700;margin:12px 0 0;color:#011A48;opacity:.8}
.pr{max-width:820px}
.pr h2{margin:40px 0 12px}
.pr h2:first-child{margin-top:0}
.pr h3{font-size:18px;font-weight:800;margin:24px 0 6px;color:#011A48}
.pr p,.pr li{font-size:17px;line-height:1.65;color:#22304F}
.pr p{margin:0 0 12px}
.pr ul{margin:0 0 14px;padding-left:22px}
.pr li{margin-bottom:6px}
.pr a{color:#011A48;font-weight:700}
.pr-sommaire{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 8px;padding:0;list-style:none}
.pr-sommaire a{display:inline-flex;align-items:center;min-height:36px;padding:0 14px;border:2px solid #011A48;border-radius:999px;font-size:14px;font-weight:700;text-decoration:none;color:#011A48;background:#fff}
.pr-sommaire a:hover{background:#FFC400}
.pr-chiffres{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:18px 0 8px}
.pr-chiffres div{border:1px solid #E3E7EF;border-radius:14px;padding:16px;background:#fff}
.pr-chiffres strong{display:block;font-family:"Baloo 2",system-ui,sans-serif;font-size:32px;line-height:1;color:#011A48}
.pr-chiffres span{display:block;font-size:14px;color:#4A5670;margin-top:6px}
.pr-cadre{border-radius:16px;background:#F4F6FA;padding:18px 20px;margin:16px 0}
.pr-cadre p:last-child{margin:0}
.pr-tableau{width:100%;border-collapse:collapse;margin:12px 0 18px;font-size:15px}
.pr-tableau th,.pr-tableau td{text-align:left;padding:10px 12px;border-bottom:1px solid #E3E7EF;vertical-align:top}
.pr-tableau th{font-weight:800;color:#011A48;background:#F4F6FA}
.pr-tableau i{display:inline-block;width:12px;height:12px;border-radius:50%;margin-right:6px;vertical-align:-1px;border:1.5px solid #011A48}
.pr-dl{display:grid;grid-template-columns:max-content 1fr;gap:6px 18px;margin:0 0 14px;font-size:16px}
.pr-dl dt{font-weight:800;color:#011A48}
.pr-dl dd{margin:0;color:#22304F}
.pr-contact{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px;margin:18px 0}
.pr-contact div{border:1px solid #E3E7EF;border-radius:14px;padding:18px;background:#fff}
.pr-contact strong{display:block;font-size:17px;color:#011A48;margin-bottom:4px}
.pr-contact span{display:block;font-size:15px;color:#4A5670;line-height:1.5}
.pr-courriel{display:inline-flex;align-items:center;gap:10px;margin-top:14px;min-height:52px;padding:0 24px;border-radius:999px;background:#011A48;color:#fff!important;font-size:18px;font-weight:800;text-decoration:none}
@media(max-width:600px){.pr-dl{grid-template-columns:1fr}.pr-dl dd{margin-bottom:8px}.pr-tableau{font-size:14px;display:block;overflow-x:auto}}
"""


def stats_sources():
    dup = set(json.loads((ROOT / 'data' / 'duplicate_destinations.json').read_text(encoding='utf-8'))) | SKI_DUPES
    with open(ROOT / 'data' / 'destinations.csv', encoding='utf-8') as f:
        pub = {r['slug_fr'] for r in csv.DictReader(f) if r['slug_fr'] not in dup and r.get('precision') != 'country'}
    pluie, soleil, temp = set(), set(), set()
    with open(ROOT / 'data' / 'climate.csv', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if r['slug'] in pub:
                if r.get('tmax_era5') and r['tmax_era5'] != r['tmax']:
                    temp.add(r['slug'])
                if r.get('rain_source') == 'observed':
                    pluie.add(r['slug'])
                if r.get('sun_source') == 'observed':
                    soleil.add(r['slug'])
    return len(pluie), len(soleil), len(temp)


def page(titre, fichier, chapo, corps, maj=''):
    fm = mois_vedette()
    h = tete(f'{titre} · MeteoGo', chapo, f'{site_url()}/{fichier}', titre, [], CSS)
    s = f"""{h}
<body>
<div class="mg-haut">
<div class="mg-conteneur">
{entete(fm)}
<main id="contenu">
<p class="fi-fil"><a href="/">Accueil</a> › {titre}</p>
<h1 class="mg-titre mg-penche cl-titre">{titre}</h1>
<p class="pr-chapo">{chapo}</p>
{f'<p class="pr-maj">Dernière mise à jour : {maj}</p>' if maj else ''}
</main>
</div>
</div>
<section class="mg-section"><div class="mg-conteneur"><div class="pr">
{corps}
</div></div></section>
{pied()}
</body>
</html>"""
    (ROOT / f'{fichier}.html').write_text(s, encoding='utf-8')


def methode():
    nd, npays = nb_destinations()
    st_pluie, st_soleil, st_temp = stats_sources()
    # Destinations publiées qui ont un historique jour par jour (audit du 15/12/2026 : les nombres affichés
    # par le moteur et l'outil de risque différaient sans explication).
    import csv
    with open(ROOT / 'data' / 'destinations.csv', encoding='utf-8-sig') as f:
        _pub = {r['slug_fr'] for r in csv.DictReader(f)}   # même univers que lib/risque_page.ecrire_donnees
    n_jour = len(_pub & {p.stem for p in (ROOT / 'data' / 'weekly').glob('*.json')})
    cal_pluie = json.loads((ROOT / 'data' / 'rain_calibration.json').read_text(encoding='utf-8'))
    cal_soleil = json.loads((ROOT / 'data' / 'sun_calibration.json').read_text(encoding='utf-8'))
    p_modele = f"{cal_pluie['cv_mae_pts']:.1f}".replace('.', ',')
    p_era5 = f"{cal_pluie['era5_mae_pts']:.1f}".replace('.', ',')
    s_modele = f"{cal_soleil['cv_erreur_part'] * 100:.0f}"
    s_era5 = f"{cal_soleil['era5_erreur_part'] * 100:.0f}"
    s_n = cal_soleil['n_destinations']
    corps = f"""
<ul class="pr-sommaire">
<li><a href="#principe">Le principe</a></li><li><a href="#donnees">Les données</a></li>
<li><a href="#dix-ans">Pourquoi dix ans</a></li><li><a href="#note">La note sur 10</a></li>
<li><a href="#choix">Pourquoi ces choix</a></li><li><a href="#controle">Comment la note est contrôlée</a></li>
<li><a href="#lire">Lire une note</a></li><li><a href="#sejour">Séjours et dates</a></li>
<li><a href="#ou-partir">Le classement « Où partir »</a></li><li><a href="#securite">La sécurité</a></li>
<li><a href="#activites">Plage, ski, randonnée</a></li><li><a href="#non-compte">Ce que la note ne compte pas</a></li>
<li><a href="#limites">Les limites</a></li><li><a href="#versions">Versions</a></li>
</ul>

<h2 class="mg-titre mg-penche" id="principe">Le principe</h2>
<p>MeteoGo ne prévoit pas la météo. Pour chaque destination et chaque mois, il résume ce qui s’est réellement passé ces dix dernières années : la chaleur, la pluie, le soleil, l’humidité, la qualité de l’air. Ce résumé devient une note sur 10, comparable d’une destination à l’autre.</p>
<p>Trois règles guident tous les choix décrits ici :</p>
<ul>
<li><strong>Une seule échelle.</strong> Le même calcul s’applique à toutes les destinations et à tous les mois : un 8 à Lisbonne vaut un 8 à Bangkok.</li>
<li><strong>Pas de saut.</strong> Un mois un peu plus chaud ou un peu plus pluvieux perd un peu de note, jamais plusieurs points d’un coup.</li>
<li><strong>Tout est recalculable.</strong> La note d’un mois ne dépend que des données de ce mois. Ajouter une destination ne change aucune autre note, et chaque note publiée est recalculée et vérifiée à chaque mise à jour du site.</li>
</ul>
<p>La note est calculée à partir des seules données météo. Aucun partenaire commercial ni aucune destination n’a d’influence sur elle.</p>
<div class="pr-chiffres">
<div><strong>{nd}</strong><span>destinations, et {npays} pays notés dans leur ensemble</span></div>
<div><strong>2016 à 2025</strong><span>dix ans de climat observé</span></div>
<div><strong>12</strong><span>notes par destination, une par mois</span></div>
</div>

<h2 class="mg-titre mg-penche" id="donnees">Les données</h2>
<h3>D’où vient chaque mesure</h3>
<table class="pr-tableau">
<thead><tr><th scope="col">Mesure</th><th scope="col">Source</th><th scope="col">Période</th></tr></thead>
<tbody>
<tr><td>Température maximale, humidité (point de rosée), quantité de pluie</td><td>Réanalyse ERA5 (centre européen ECMWF), via <a href="https://open-meteo.com/" rel="noopener">Open-Meteo.com</a> (licence CC BY 4.0) ; températures recalées sur les stations quand l’écart le justifie</td><td>2016-2025</td></tr>
<tr><td>Part des jours de pluie</td><td>ERA5, corrigée par les normales des stations météo</td><td>2016-2025 et normales 1991-2020</td></tr>
<tr><td>Ensoleillement</td><td>ERA5, corrigé par les normales des stations météo</td><td>2016-2025 et normales 1991-2020</td></tr>
<tr><td>Qualité de l’air</td><td>Indice européen (EAQI) calculé par Open-Meteo à partir du service européen Copernicus (CAMS)</td><td>moyenne 2023-2025</td></tr>
<tr><td>Température de la mer</td><td>Open-Meteo, données marines</td><td>2018-2023</td></tr>
<tr><td>Hauteur de la houle</td><td>Open-Meteo, données marines (moyennes mensuelles)</td><td>selon les destinations</td></tr>
<tr><td>Pluie jour par jour (séjours, semaines)</td><td>ERA5 via Open-Meteo</td><td>2016-2025</td></tr>
<tr><td>Température jour par jour (séjours)</td><td>NASA POWER (réanalyse MERRA-2), recalée mois par mois sur la température publiée</td><td>2016-2025</td></tr>
<tr><td>Sécurité</td><td>Conseils aux voyageurs du ministère britannique des Affaires étrangères et du gouvernement du Canada (données ouvertes)</td><td>relevés chaque matin</td></tr>
</tbody>
</table>
<p>Une réanalyse reconstitue le temps qu’il a fait, heure par heure, sur une grille d’environ 30 km, à partir de toutes les observations disponibles : satellites, ballons-sondes, stations au sol. C’est la seule source qui couvre toutes nos destinations de la même façon. Elle a deux défauts connus, que nous corrigeons avec les stations météo.</p>
<h3>Correction des jours de pluie</h3>
<p>Un jour de pluie, c’est un jour avec au moins 1 mm d’eau, la définition des services météo. Brute, une réanalyse en compte beaucoup trop dans les climats à averses brèves : à Tahiti en septembre, 78 % des jours contre 17 % à la station de Papeete (normales 1981-2010). Nous la corrigeons ainsi :</p>
<ul>
<li>quand une station se trouve à moins de 120 km et publie ses normales (Météo-France, AEMET, NOAA et autres services nationaux, relevées dans les tableaux climatiques de Wikipédia qui les citent), sa valeur est utilisée telle quelle. Pour quelques destinations sans normale publiée, les jours de pluie sont comptés directement sur les relevés quotidiens d’une station de la NOAA située à moins de 15 km. En tout, {st_pluie} destinations ;</li>
<li>ailleurs, un modèle ajusté sur ces stations corrige la valeur d’ERA5 selon sa fréquence, la quantité de pluie, la latitude et le climat tropical ou non. Testé sur des villes qu’il n’avait pas vues, il se trompe en moyenne de {p_modele} points de pourcentage, contre {p_era5} pour ERA5 brut.</li>
</ul>
<h3>Correction de l’ensoleillement</h3>
<p>Sous les nuages tropicaux, ERA5 surestime le soleil. Nous utilisons la station quand elle existe ({st_soleil} destinations), un modèle ajusté sur ces stations ailleurs. Pour le modèle actuel, contrôlé sur {s_n} destinations à station, l’erreur moyenne sur la part ensoleillée de la journée passe de {s_era5} % avec ERA5 brut à {s_modele} %.</p>
<h3>Correction des températures</h3>
<p>Sur l’ensemble des stations situées à moins de 30 km, ERA5 est un peu plus frais (0,75 °C en moyenne). Cet écart commun est gardé, car toute la note est réglée sur l’échelle d’ERA5. Mais quand, pour un lieu précis, ERA5 s’écarte de sa station d’un degré et demi de plus que cet écart commun (relief, côte, île trop petite pour la grille), les températures du lieu sont recalées mois par mois sur la station : {st_temp} destinations sont concernées. Pour neuf îles dont le point de grille tombait en altitude ou en mer (Sicile, Sardaigne, Crète, Lefkada, Ischia, Maui, Hawaï, Nusa Penida, Palawan), les données sont prises sur la côte habitée.</p>

<h2 class="mg-titre mg-penche" id="dix-ans">Pourquoi dix ans et pas trente</h2>
<p>Les normales officielles portent sur trente ans (aujourd’hui 1991-2020). L’Organisation météorologique mondiale les met à jour tous les dix ans, justement parce que le climat change. Mais une moyenne sur trente ans retarde : elle inclut les années 1990, plus fraîches. La NOAA, pour ses prévisions saisonnières, utilise ce qu’elle appelle des « normales optimales » : les dix dernières années pour la température, les quinze dernières pour les précipitations.</p>
<p>Nous avons vérifié ce choix sur nos propres destinations. Avec 45 ans de données NASA (1981-2025), pour chaque année de 2011 à 2025, nous avons « prévu » chaque mois avec les seules années précédentes, de plusieurs façons, puis mesuré l’erreur de chacune :</p>
<table class="pr-tableau">
<thead><tr><th scope="col">Erreur moyenne de prévision</th><th scope="col">Moyenne sur 10 ans</th><th scope="col">Sur 15 ans</th><th scope="col">Sur 30 ans</th><th scope="col">Tendance de 30 ans prolongée à moitié</th></tr></thead>
<tbody>
<tr><td>Température maximale</td><td><strong>1,08 °C</strong></td><td>1,09 °C</td><td>1,14 °C</td><td>1,09 °C</td></tr>
<tr><td>Jours de pluie (points de %)</td><td>10,77</td><td>10,73</td><td>10,85</td><td><strong>10,69</strong></td></tr>
<tr><td>Quantité de pluie (mm par mois)</td><td>37,0</td><td>36,7</td><td>36,7</td><td><strong>36,6</strong></td></tr>
</tbody>
</table>
<ul>
<li><strong>Pour la température, dix ans est le meilleur choix</strong>, et trente ans le moins bon : il retarde d’environ 0,3 °C par décennie de réchauffement.</li>
<li><strong>Pour la pluie, une période plus longue gagne moins de 1 %.</strong> Passer les jours de pluie à quinze ans changerait près de 5 000 notes, de 0,15 point en moyenne, sans les rendre mesurablement plus justes. Nous gardons donc la même période pour toutes les mesures.</li>
<li><strong>Les années varient bien plus que les méthodes.</strong> Quelle que soit la période, l’erreur reste d’environ 1 °C et 11 points de jours de pluie, bien plus que l’écart entre dix et trente ans : aucune moyenne ne prédit une année précise.</li>
</ul>
<p>Dix ans ont un défaut : c’est court pour les phénomènes rares, comme les cyclones ou les canicules exceptionnelles. Les outils de séjour montrent donc les années une par une, pour que l’on voie la variabilité au lieu de la cacher dans une moyenne.</p>

<h2 class="mg-titre mg-penche" id="note">La note sur 10</h2>
<h3>1. Un indice de 0 à 1</h3>
<p>Indice = 0,40 × confort thermique + 0,35 × (1 − part des jours de pluie corrigée) + 0,25 × soleil (heures par jour, divisé par 15), moins les retenues de l’étape 2.</p>
<p><strong>Confort thermique</strong>, selon la température maximale moyenne :</p>
<table class="pr-tableau">
<thead><tr><th scope="col">Maximale</th><th scope="col">5 °C</th><th scope="col">14 °C</th><th scope="col">22 °C</th><th scope="col">28 °C</th><th scope="col">31 °C</th><th scope="col">34 °C</th><th scope="col">37 °C</th><th scope="col">40 °C</th><th scope="col">42 °C</th></tr></thead>
<tbody><tr><td>Confort</td><td>0</td><td>0,30</td><td>0,80</td><td><strong>1</strong></td><td>0,90</td><td>0,60</td><td>0,25</td><td>0,05</td><td>0</td></tr></tbody>
</table>
<p>Entre deux valeurs, la courbe est une ligne droite.</p>
<p><strong>Pluie corrigée par l’intensité.</strong> La part des jours de pluie est multipliée selon la quantité moyenne tombée par jour : une bruine gêne moins qu’un orage tropical.</p>
<table class="pr-tableau">
<thead><tr><th scope="col">Pluie moyenne par jour</th><th scope="col">0 mm</th><th scope="col">2 mm</th><th scope="col">5 à 10 mm</th><th scope="col">20 mm</th><th scope="col">40 mm et plus</th></tr></thead>
<tbody><tr><td>Coefficient</td><td>× 0,60</td><td>× 0,85</td><td>× 1</td><td>× 1,15</td><td>× 1,25</td></tr></tbody>
</table>
<h3>2. Des retenues pour l’inconfort</h3>
<table class="pr-tableau">
<thead><tr><th scope="col">Retenue</th><th scope="col">Quand</th><th scope="col">Au plus</th></tr></thead>
<tbody>
<tr><td>Forte chaleur</td><td>maximale au-delà de 33 °C, croissante jusqu’à 38 °C</td><td>0,20 d’indice</td></tr>
<tr><td>Chaleur humide</td><td>point de rosée au-delà de 20 °C et maximale au-delà de 26 °C, avec une mise en route progressive de 26 à 30 °C</td><td>0,10 d’indice (rosée de 24 °C)</td></tr>
<tr><td>Air très sec et chaud</td><td>humidité relative sous 30 % au-delà de 25 °C, mise en route de 25 à 29 °C</td><td>0,10 d’indice</td></tr>
<tr><td>Pluies diluviennes</td><td>plus de 15 mm par jour en moyenne (0,10 à 25 mm, 0,25 à 40 mm)</td><td>0,35 d’indice (80 mm et plus)</td></tr>
</tbody>
</table>
<h3>3. Une courbe commune vers la note sur 10</h3>
<p>L’indice est converti en note par une seule courbe, la même pour tous les mois de toutes les destinations, faite de segments droits :</p>
<table class="pr-tableau">
<thead><tr><th scope="col">Indice</th><th scope="col">0</th><th scope="col">0,10</th><th scope="col">0,35</th><th scope="col">0,55</th><th scope="col">0,75</th><th scope="col">0,95 et plus</th></tr></thead>
<tbody><tr><td>Note</td><td>0</td><td>0,5</td><td>3,5</td><td>5,4</td><td>8,4</td><td>10</td></tr></tbody>
</table>
<h3>4. Deux ajustements finaux</h3>
<ul>
<li><strong>Qualité de l’air.</strong> Quand l’indice européen dépasse 60 en moyenne sur le mois (niveau « médiocre » de l’échelle européenne), la note perd jusqu’à 0,8 point, atteint à 120.</li>
<li><strong>Plafond de froid.</strong> La note ne dépasse pas 1 + 0,6 × la maximale : 1 à 0 °C ou moins, 4 à 5 °C, 7 à 10 °C ; à partir de 15 °C, ce plafond ne joue plus.</li>
</ul>

<h2 class="mg-titre mg-penche" id="choix">Pourquoi ces choix</h2>
<h3>Le poids de chaque mesure : 40 %, 35 %, 25 %</h3>
<p>Les indices de climat touristique publiés donnent tous le premier rôle au confort thermique. Le plus ancien, celui de Mieczkowski (1985), lui accorde la moitié du poids, ce que les études récentes jugent excessif. L’indice qui l’a remplacé dans la recherche, le Holiday Climate Index urbain (Scott, Rutty, Amelung et Tang, 2016), construit à partir d’enquêtes auprès de touristes, lui donne 40 %, et répartit le reste entre la pluie, le ciel et le vent. Nous reprenons ces 40 % et partageons les 60 % restants entre la pluie (35 %) et le soleil (25 %), parce qu’une journée de pluie gâche davantage un voyage qu’une journée nuageuse.</p>
<p>Ces pourcentages sont des poids de départ, pas l’influence finale de chaque mesure : les retenues de chaleur passent aussi par la température. Sur l’ensemble des mois notés, un degré de plus ou de moins déplace la note de 0,3 point en moyenne, une heure de soleil de 0,2 point, dix jours de pluie sur cent de 0,3 point.</p>
<h3>Le confort au plus haut à 28 °C</h3>
<p>Les enquêtes auprès des voyageurs ne donnent pas une température idéale unique. Pour une visite de ville en Europe, Rutty et Scott (2010) trouvent un idéal de 20 à 26 °C, et une chaleur jugée inacceptable à partir de 31 °C ; Scott, Gössling et de Freitas (2008) relèvent des idéals de 22 à 23 °C chez les Néo-Zélandais et les Suédois, de 27,5 °C chez les Canadiens ; les vacanciers de plage, eux, préfèrent nettement plus chaud. Notre courbe reste donc large : le confort vaut au moins 80 % de son maximum de 22 à 31 °C, et culmine à 28 °C, entre la ville et la plage. C’est un choix, pas une mesure : la carte propose des profils « frais » et « chaud » pour qui s’en écarte.</p>
<h3>Le soleil divisé par 15 heures</h3>
<p>Aucun mois n’atteint 15 heures de soleil par jour (le maximum observé est 13,6 heures, la médiane 6,6 heures). Ce diviseur ne crée donc pas de plafond : il fixe la valeur d’une heure de soleil. Nous avons testé 12 et 10 heures, qui valorisent davantage le soleil : les notes montent toutes, sans mieux classer les mois (voir le contrôle plus bas : 42 puis 41 attentes respectées sur 44, contre 43). Nous avons gardé 15 heures.</p>
<h3>Les seuils des retenues</h3>
<ul>
<li><strong>33 °C</strong> : c’est là que notre courbe de confort passe sous 70 % de son maximum ; au-delà, la chaleur est retenue une seconde fois, parce qu’elle limite les activités et fatigue.</li>
<li><strong>Point de rosée de 20 °C</strong> : à 28 °C, cela correspond à environ 60 % d’humidité ; l’air devient moite et la transpiration s’évapore mal. Une seule retenue d’humidité existe : nous avons supprimé en décembre 2026 une seconde retenue, qui commençait dès 16 °C de rosée et comptait l’humidité deux fois.</li>
<li><strong>15 mm de pluie par jour</strong> : au-delà, la part des jours de pluie ne suffit plus à décrire le mois (un mois où il pleut tous les jours peut recevoir 8 mm ou 80 mm par jour).</li>
<li><strong>Qualité de l’air au-delà de 60</strong> : c’est la limite entre les niveaux « modéré » et « médiocre » de l’indice européen.</li>
<li><strong>Le plafond de froid</strong> : un mois glacial, sec et ensoleillé obtenait auparavant une note moyenne, ce qui n’a pas de sens pour un voyage d’agrément (Mongolie en février : 4,5 avant, 1,0 après).</li>
</ul>
<h3>Des rampes plutôt que des seuils</h3>
<p>Chaque retenue se met en route progressivement. Une version antérieure appliquait certaines retenues d’un coup : un mois à 26 °C pouvait perdre 1,5 point par rapport au même mois à 25,9 °C. Les tests du site parcourent chaque mesure par pas de 0,01 et bloquent la publication si la note, avant arrondi, bouge de plus de 0,05 point pour un si petit pas.</p>
<h3>La forme de la courbe</h3>
<p>La courbe commune a été réglée en décembre 2026 pour rester au plus près des notes publiées jusque-là, sous trois contraintes : une seule courbe pour tout le catalogue, aucune note qui baisse quand le temps s’améliore, aucun saut. Elle est volontairement plus pentue entre 0,55 et 0,75 d’indice, là où se joue la différence entre un mois moyen et un bon mois.</p>

<h2 class="mg-titre mg-penche" id="controle">Comment la note est contrôlée</h2>
<ul>
<li><strong>Reproductibilité</strong> : avant chaque mise en ligne, toutes les notes sont recalculées à partir des données ; un seul écart bloque la publication.</li>
<li><strong>Propriétés</strong> : plus de pluie ou plus de chaleur au-delà de l’idéal ne fait jamais monter la note, et aucun seuil ne crée de saut.</li>
<li><strong>Vraisemblance</strong> : les valeurs hors de l’ordinaire (température, pluie, soleil) sont comparées à ERA5 et aux stations ; chacune doit être confirmée ou justifiée.</li>
<li><strong>Bon sens touristique</strong> : 44 attentes, écrites avant de regarder les notes (« janvier doit battre avril à Ouagadougou », « août à Dubaï ne peut pas dépasser 3,5 »…). Aujourd’hui, 43 sont respectées. L’exception : La Paz, à 3 600 m, dont le meilleur mois atteint 6,8 alors que nous attendions 6,5 au plus. Ces attentes sont les nôtres : elles repèrent des incohérences, elles ne prouvent pas que la note est juste.</li>
</ul>

<h2 class="mg-titre mg-penche" id="lire">Lire une note</h2>
<table class="pr-tableau">
<thead><tr><th scope="col">Note</th><th scope="col">Ce qu’elle veut dire</th></tr></thead>
<tbody>
<tr><td><i style="background:#FFC400"></i>8,6 et plus</td><td>Excellent : le meilleur moment de l’année, et parmi les meilleurs du monde ce mois-là.</td></tr>
<tr><td><i style="background:#FFE58A"></i>7,6 à 8,5</td><td>Très bon. À partir de 7,6, MeteoGo compte le mois comme un <strong>bon mois</strong>.</td></tr>
<tr><td><i style="background:#C3CBDA"></i>5 à 7,5</td><td>Moyen : le voyage reste possible, avec des compromis (chaleur, averses, fraîcheur).</td></tr>
<tr><td><i style="background:#7A859C"></i>Moins de 5</td><td>Défavorable pour la plupart des voyageurs.</td></tr>
</tbody>
</table>
<p>Quelques repères, calculés avec la formule ci-dessus (maximale, jours de pluie, soleil) :</p>
<ul>
<li>26 °C, 20 % de jours de pluie, 8 heures de soleil : <strong>8,7</strong> ;</li>
<li>22 °C, 20 % de jours de pluie, 8 heures de soleil : <strong>8,2</strong> ;</li>
<li>30 °C et air moite, 30 % de jours de pluie, 9 heures de soleil : <strong>7,9</strong> ;</li>
<li>28 °C et air moite, 50 % de jours de pluie, 6 heures de soleil : <strong>6,9</strong> ;</li>
<li>18 °C, 25 % de jours de pluie, 7 heures de soleil : <strong>6,2</strong>.</li>
</ul>
<p>Le seuil de 7,6 retient un peu plus d’un mois sur trois dans notre catalogue : un bon mois est un mois sans compromis marqué, pas un mois simplement acceptable. Sur chaque fiche, la rubrique « Ce qui retient la note » indique les facteurs qui coûtent le plus de points ; elle compare le soleil à 10 heures, le niveau des 5 % de mois les plus ensoleillés, pour ne pas le citer comme un défaut presque partout.</p>

<h2 class="mg-titre mg-penche" id="sejour">Séjours et dates</h2>
<p>Les fiches, le moteur « Où partir à mes dates », l’<a href="/risque-meteo-sejour">outil de risque météo</a> et le <a href="/comparer-destinations-meteo">comparateur</a> regardent aussi les dix années une par une, jour par jour. Cet historique quotidien existe pour {n_jour} destinations, celles que propose l’outil de risque ; pour les autres, le moteur se contente des moyennes du mois.</p>
<ul>
<li><strong>Jour de pluie</strong> : la pluie quotidienne d’ERA5 compte trop de petits jours de pluie, comme sa moyenne. Le seuil d’un jour de pluie est donc relevé mois par mois (au moins 1 mm) jusqu’à retrouver la fréquence corrigée par les stations. Plus rarement, quand la station est plus pluvieuse qu’ERA5, il descend sous 1 mm, sans passer sous 0,1 mm.</li>
<li><strong>Semaine ou séjour « plutôt sec »</strong> : au plus 2 jours de pluie sur 7 (pour une autre durée, la même proportion, arrondie, et au moins 1). Une ou deux averses n’empêchent pas de profiter d’une semaine ; avec un seul jour toléré, à peine plus d’une semaine sur deux de notre historique passerait le critère (55 %, contre 71 % avec deux jours).</li>
<li><strong>Journée agréable</strong> : sans pluie, et entre 20 et 31 °C l’après-midi, la plage où notre confort thermique vaut au moins les deux tiers de son maximum.</li>
<li><strong>Séjour favorable</strong> : au moins 70 % de journées agréables (5 sur 7).</li>
<li><strong>Forte chaleur</strong> : 33 °C ou plus, le début de la retenue « chaleur » de la note.</li>
<li><strong>Forte pluie</strong> : 10 mm ou plus en une journée.</li>
</ul>
<p>Le calcul refait dans votre navigateur quand vous changez de dates et celui écrit dans les pages donnent le même résultat : des tests comparent les deux avant chaque mise en ligne.</p>

<h2 class="mg-titre mg-penche" id="ou-partir">Le classement « Où partir »</h2>
<p>Le moteur « Où partir » classe les destinations par note météo. Une cinquantaine de villes peu tournées vers le tourisme (capitales administratives, grandes villes industrielles) y sont placées après les autres, quelle que soit leur note : un beau temps à Karachi en janvier ne fait pas une destination de vacances. Ce choix est éditorial, il ne touche pas la note météo, qui reste affichée telle quelle. Le tri « Note météo seule » remet toutes les destinations au même rang.</p>

<h2 class="mg-titre mg-penche" id="securite">La sécurité</h2>
<p>Le niveau affiché combine deux avis officiels, relevés chaque matin et publiés en données ouvertes : celui du ministère britannique des Affaires étrangères (FCDO) et celui du gouvernement du Canada. Nous retenons le plus sévère des deux, avec une exception expliquée plus bas. La date du relevé est indiquée sur chaque fiche.</p>
<table class="pr-tableau">
<thead><tr><th scope="col">Niveau affiché</th><th scope="col">Quand</th></tr></thead>
<tbody>
<tr><td><strong>Aucun avis défavorable</strong></td><td>aucun des deux pays ne déconseille de s’y rendre</td></tr>
<tr><td><strong>Certaines zones déconseillées</strong></td><td>le Royaume-Uni déconseille une partie du pays (une région frontalière, par exemple), et la destination est un pays ou une grande région qui inclut ces zones</td></tr>
<tr><td><strong>Voyages non essentiels déconseillés</strong></td><td>l’un des deux déconseille tout le pays, sauf raison impérative</td></tr>
<tr><td><strong>Tout voyage déconseillé</strong></td><td>l’un des deux déconseille tout voyage dans le pays</td></tr>
</tbody>
</table>
<p>Les deux derniers niveaux sont exclus par défaut du moteur « Où partir » (modifiable dans les filtres).</p>
<p><strong>Destination par destination.</strong> Quand le Royaume-Uni ne déconseille que certaines zones d’un pays, nous avons lu son avis et situé chaque destination, en mesurant sa distance aux frontières quand la zone en dépend. Djerba, par exemple, est hors des zones déconseillées en Tunisie (régions frontalières de la Libye et de l’Algérie) : sa fiche indique « Aucun avis défavorable pour cette destination » et cite les zones concernées. À l’inverse, Gulmarg, au Cachemire indien, est dans une zone où tout voyage est déconseillé. Si le Royaume-Uni modifie l’avis d’un pays, ses destinations reviennent au niveau du pays jusqu’à une nouvelle vérification.</p>
<p><strong>Pourquoi ces deux sources.</strong> Ces deux services publient leurs avis en données ouvertes, pays par pays : nous pouvons les relire automatiquement chaque jour, sans interprétation. Le Royaume-Uni raisonne comme la France : il ne signale que les pays ou les zones où il déconseille de se rendre. Le Canada déconseille parfois un pays entier quand le Royaume-Uni ne vise que certaines zones (Liban, Ukraine) : c’est pourquoi nous gardons le plus sévère.</p>
<p><strong>L’exception.</strong> Le Canada a un niveau intermédiaire, « grande prudence », qu’il applique à une grande partie du monde, dont la France, l’Espagne et l’Allemagne, à cause du risque terroriste. Il ne distingue plus rien : nous ne le retenons pas.</p>
<p><strong>Ce que nous avons écarté.</strong> France Diplomatie ne publie pas ses niveaux en données ouvertes ; sa carte par zones est une image, que nous ne savons pas relire de façon fiable. Jusqu’en décembre 2026, MeteoGo déduisait le niveau de ses textes par recherche de mots : la méthode classait à tort le Japon en vigilance renforcée et les Émirats en « formellement déconseillé ». Chaque fiche renvoie donc à la page France Diplomatie du pays : c’est elle qui fait foi pour un voyageur français, et les avis peuvent différer.</p>

<h2 class="mg-titre mg-penche" id="activites">Plage, ski, randonnée</h2>
<p>Pour ces envies, la note change de critères. Ces notes sont l’indice multiplié par 10, sans la courbe commune : elles se comparent entre elles (une plage avec une autre plage), pas avec la note MeteoGo.</p>
<table class="pr-tableau">
<thead><tr><th scope="col">Note</th><th scope="col">Ce qui compte</th><th scope="col">Idéal</th></tr></thead>
<tbody>
<tr><td>Plage (destinations côtières)</td><td>air 30 %, mer 30 %, pluie corrigée 20 %, soleil 20 % ; quand la houle est connue : air 25 %, mer 25 %, houle 20 %, pluie 15 %, soleil 15 %</td><td>air vers 30 °C, mer à 26 °C ou plus, houle sous 0,5 m</td></tr>
<tr><td>Ski (stations et cinq villes proches d’un domaine)</td><td>enneigement 40 %, température sur les pistes 40 %, soleil 20 % ; hors saison d’ouverture, note multipliée par 0,35 (0,70 le mois qui précède ou suit)</td><td>entre −5 et 5 °C sur les pistes</td></tr>
<tr><td>Randonnée (montagne)</td><td>température 40 %, pluie corrigée 40 %, soleil 20 %, sans retenue d’humidité</td><td>de 14 à 22 °C</td></tr>
</tbody>
</table>
<ul>
<li><strong>Température sur les pistes</strong> : la température de la vallée, abaissée de 6,5 °C par 1 000 m (atmosphère standard) jusqu’à l’altitude moyenne skiée, prise aux 60 % entre le village et le sommet du domaine.</li>
<li><strong>Enneigement</strong> : il dépend de cette température et des précipitations ; un glacier garantit un minimum tant qu’il fait moins de 4 à 6 °C sur les pistes.</li>
<li><strong>Pas de note de ski sans station</strong> : une destination de montagne sans domaine skiable n’a qu’une note de randonnée.</li>
</ul>
<p>Sur la <a href="{carte()}">carte du climat</a>, vous pouvez aussi choisir un profil : frais (confort au plus haut à 18 °C), chaud (à 32 °C) ou sensible à l’humidité (gêne dès 14 °C de point de rosée et 22 °C). Ces profils sont calculés de façon simplifiée, sans la courbe commune ni les retenues de chaleur et de froid : leurs notes servent à comparer les destinations entre elles, pas à les comparer à la note MeteoGo.</p>

<h2 class="mg-titre mg-penche" id="non-compte">Ce que la note ne compte pas</h2>
<ul>
<li><strong>Le vent</strong> : une moyenne mensuelle décrit mal les rafales qui gênent vraiment, et elle varie beaucoup sur quelques kilomètres de côte.</li>
<li><strong>Les nuits</strong> : seule la température de l’après-midi compte, comme dans les indices de climat touristique récents ; la minimale est affichée sur les fiches.</li>
<li><strong>Les UV et la durée du jour</strong> : affichés quand ils sont utiles, mais sans effet sur la note.</li>
<li><strong>La mer</strong> : elle ne compte que dans la note plage.</li>
<li><strong>La foule, les prix, les fêtes</strong> : la note ne parle que du temps.</li>
</ul>

<h2 class="mg-titre mg-penche" id="limites">Les limites</h2>
<ul>
<li>Une note décrit une moyenne, pas une année précise : un mois habituellement sec peut être pluvieux.</li>
<li>Une réanalyse voit le climat sur une grille d’une trentaine de kilomètres. En montagne ou sur une côte découpée, le temps peut varier d’une vallée à l’autre.</li>
<li>Là où aucune station n’est proche, les jours de pluie et le soleil viennent d’un modèle, juste à environ {p_modele} points près en moyenne.</li>
<li>La qualité de l’air vient d’un modèle (CAMS), imprécis pour les tempêtes de poussière des déserts.</li>
<li>Dix ans, c’est court pour les phénomènes rares (cyclones, canicules exceptionnelles).</li>
<li>Les seuils de confort reflètent des préférences moyennes : chacun supporte la chaleur ou la pluie à sa façon.</li>
</ul>

<h2 class="mg-titre mg-penche" id="versions">Versions</h2>
<p>La version du calcul, la date des données et celle du site sont publiées dans un fichier lisible par tous (<a href="/version.json">version.json</a>). Principales évolutions :</p>
<ul>
<li><strong>13 décembre 2026</strong> : note actuelle (une seule courbe pour tout le catalogue, retenues de chaleur progressives).</li>
<li><strong>14 décembre 2026</strong> : plafond de froid ; une seule retenue d’humidité ; qualité de l’air moyennée sur 2023-2025 au lieu d’une année ; notes de ski et de plage sans saut ; températures recalées sur les stations et sur la côte des îles.</li>
<li><strong>15 décembre 2026</strong> : jours de pluie comptés sur les stations de la NOAA pour six destinations du Pacifique et d’Amérique du Nord ; niveau de sécurité tiré des avis britannique et canadien.</li>
</ul>
<div class="pr-cadre"><p>Une erreur, une donnée qui vous semble fausse, un choix qui vous paraît discutable ? <a href="/contact">Écrivez-nous</a> : chaque signalement est vérifié.</p></div>
"""
    page('Méthode', 'methodologie', 'D’où viennent les données, comment la note sur 10 est calculée, pourquoi, et ce qu’elle ne dit pas.', corps)


def a_propos():
    nd, _ = nb_destinations()
    corps = f"""
<h2 class="mg-titre mg-penche">Le projet</h2>
<p>MeteoGo répond à une question simple : <strong>où et quand partir pour avoir beau temps ?</strong> Le site compare {nd} destinations, mois par mois, à partir du climat réellement observé ces dix dernières années.</p>
<p>Ce n’est ni un service de prévision météo ni une agence de voyage : MeteoGo vous donne l’information climatique, les choix du voyage restent les vôtres.</p>

<h2 class="mg-titre mg-penche">Comment les pages sont faites</h2>
<ul>
<li>Les chiffres (températures, pluie, soleil, notes) sont calculés automatiquement à partir des données, puis contrôlés avant chaque mise en ligne.</li>
<li>Les textes des fiches sont rédigés à partir de ces chiffres, avec des modèles de phrases écrits à la main. Ce ne sont pas des récits de voyage.</li>
<li>Le détail du calcul est expliqué sur la page <a href="/methodologie">Méthode</a>.</li>
</ul>

<h2 class="mg-titre mg-penche">Comment le site se finance</h2>
<p>MeteoGo est gratuit, sans abonnement ni publicité. Il se finance par des liens partenaires (vols, hébergement, activités) : si vous réservez par ces liens, MeteoGo peut percevoir une commission. Ces liens n’ont aucun effet sur les notes ni sur les classements.</p>

<h2 class="mg-titre mg-penche">Qui est derrière MeteoGo</h2>
<p>MeteoGo est un projet indépendant créé par Gilles, à Chatou (Yvelines), et édité par une entreprise individuelle (voir les <a href="/mentions-legales">mentions légales</a>). Il n’a ni investisseur ni actionnaire extérieur.</p>
<p>Les données météo viennent d’<a href="https://open-meteo.com/" rel="noopener">Open-Meteo.com</a> (licence CC BY 4.0), les photos d’<a href="https://unsplash.com/" rel="noopener">Unsplash</a>. Le site est hébergé par Cloudflare.</p>
<div class="pr-cadre"><p>Une idée, une destination à ajouter, une erreur ? <a href="/contact">Écrivez-nous</a>.</p></div>
"""
    page('À propos', 'a-propos', 'Un projet indépendant pour savoir où et quand partir au soleil, à partir du climat réellement observé.', corps)


def contact():
    corps = f"""
<p>Le plus simple est d’écrire à :</p>
<a class="pr-courriel" href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a>
<div class="pr-contact">
<div><strong>Une destination manque</strong><span>Donnez son nom et son pays : les demandes guident les prochains ajouts.</span></div>
<div><strong>Une erreur sur le site</strong><span>Une donnée qui semble fausse, un lien cassé : indiquez l’adresse de la page et ce qui ne va pas.</span></div>
<div><strong>Partenariat ou presse</strong><span>Précisez « Partenariat » ou « Presse » dans l’objet du message.</span></div>
</div>
<p>Avant d’écrire, la <a href="/faq">foire aux questions</a> répond peut-être déjà à votre question.</p>
<p>Votre adresse ne sert qu’à vous répondre ; elle n’est ni conservée dans un fichier, ni transmise. Voir la <a href="/confidentialite">politique de confidentialité</a>.</p>
"""
    page('Contact', 'contact', 'Une question, une erreur, une destination à ajouter : écrivez-nous.', corps)


def mentions():
    corps = f"""
<h2 class="mg-titre mg-penche">Éditeur</h2>
<dl class="pr-dl">
<dt>Site</dt><dd>MeteoGo ({site_url().split('//')[-1]})</dd>
<dt>Statut</dt><dd>Entreprise individuelle</dd>
<dt>Activité</dt><dd>Édition de services numériques</dd>
<dt>Immatriculation</dt><dd>101 550 291 R.C.S. Versailles</dd>
<dt>Ville</dt><dd>Chatou (78400), France</dd>
<dt>Courriel</dt><dd><a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a></dd>
</dl>

<h2 class="mg-titre mg-penche">Hébergement</h2>
<p>Cloudflare, Inc., 101 Townsend St, San Francisco, CA 94107, États-Unis ; <a href="https://www.cloudflare.com/" rel="noopener">cloudflare.com</a>.</p>

<h2 class="mg-titre mg-penche">Propriété intellectuelle</h2>
<p>Les textes, tableaux, notes et la présentation du site appartiennent à MeteoGo, sauf mention contraire. Leur reproduction demande une autorisation écrite.</p>
<p>Les données climatiques viennent d’<a href="https://open-meteo.com/" rel="noopener">Open-Meteo.com</a> (licence CC BY 4.0). Les photos viennent d’<a href="https://unsplash.com/" rel="noopener">Unsplash</a> ; leurs auteurs sont cités en bas de chaque page.</p>

<h2 class="mg-titre mg-penche">Liens partenaires</h2>
<p>Certains liens mènent vers des sites partenaires : Expedia (hébergement), Kiwi.com par l’intermédiaire de Travelpayouts (vols), GetYourGuide (activités). Si vous réservez par ces liens, MeteoGo peut percevoir une commission. Ces liens n’influencent ni les notes ni les classements, et sont signalés par la mention « Lien partenaire ».</p>

<h2 class="mg-titre mg-penche">Responsabilité</h2>
<p>Les informations climatiques décrivent les dix dernières années et ne sont pas des prévisions. MeteoGo ne peut être tenu responsable du temps qu’il fera pendant votre voyage. Les temps de vol sont des estimations d’un vol direct.</p>

<h2 class="mg-titre mg-penche">Données personnelles</h2>
<p>Prestataires : Google (mesure d’audience, Google Analytics) et Brevo SAS, 55 rue d’Amsterdam, 75008 Paris (envoi des alertes par courriel). Voir la <a href="/confidentialite">politique de confidentialité</a>.</p>

<h2 class="mg-titre mg-penche">Droit applicable</h2>
<p>Le site est soumis au droit français.</p>
"""
    page('Mentions légales', 'mentions-legales', 'Qui édite et héberge MeteoGo.', corps, maj='décembre 2026')


def confidentialite():
    corps = f"""
<div class="pr-cadre"><p><strong>En bref :</strong> MeteoGo n’a pas de compte utilisateur et n’affiche pas de publicité. La fréquentation est mesurée avec Google Analytics, qui dépose des cookies. Votre adresse électronique n’est demandée que si vous voulez recevoir des alertes sur vos destinations favorites.</p></div>

<h2 class="mg-titre mg-penche">Responsable du traitement</h2>
<p>L’éditeur de MeteoGo, entreprise individuelle, Chatou (78400). Contact : <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a>.</p>

<h2 class="mg-titre mg-penche">Ce qui est collecté</h2>
<h3>La mesure de fréquentation</h3>
<p>MeteoGo utilise Google Analytics 4 pour savoir quelles pages sont lues et comment les visiteurs arrivent sur le site. Le service est chargé après votre première action sur la page (clic, défilement, touche) ou au bout de quatre secondes.</p>
<ul>
<li>Données recueillies : pages vues, durée de visite, site de provenance, pays et ville approximative, type d’appareil et de navigateur.</li>
<li>Cookies déposés : <code>_ga</code> et <code>_ga_NTCJTDPSJL</code>, qui distinguent les visiteurs d’une visite à l’autre.</li>
<li>Conservation : 14 mois au plus dans Google Analytics.</li>
<li>Ces données sont traitées par Google et peuvent être transférées aux États-Unis.</li>
</ul>
<p>Pour refuser cette mesure, vous pouvez bloquer les cookies de MeteoGo dans votre navigateur ou installer le <a href="https://tools.google.com/dlpage/gaoptout" rel="noopener">module de désactivation de Google Analytics</a>.</p>
<h3>Les alertes sur vos favoris</h3>
<p>Dans l’application « La météo à une date », vous pouvez laisser votre adresse électronique pour recevoir des nouvelles de vos destinations favorites. C’est facultatif. L’adresse est confiée à Brevo SAS (55 rue d’Amsterdam, 75008 Paris), qui gère les envois ; elle est conservée jusqu’à votre désinscription, possible à tout moment par le lien présent dans chaque message.</p>
<h3>Vos messages</h3>
<p>Si vous nous écrivez, votre message n’est utilisé que pour vous répondre et est supprimé sur simple demande.</p>
<h3>Ce qui reste sur votre appareil</h3>
<p>Votre ville de départ et vos destinations favorites sont enregistrées dans votre navigateur, pas chez nous. Vous pouvez les effacer en vidant les données du site dans votre navigateur.</p>

<h2 class="mg-titre mg-penche">Les sites partenaires</h2>
<p>Quand vous suivez un lien partenaire vers Expedia, Kiwi.com ou GetYourGuide, ce site applique sa propre politique de confidentialité et peut déposer ses propres cookies.</p>

<h2 class="mg-titre mg-penche">Vos droits</h2>
<p>Vous pouvez demander l’accès à vos données, leur rectification ou leur effacement, et vous opposer à leur utilisation, en écrivant à <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a>. Si la réponse ne vous satisfait pas, vous pouvez saisir la <a href="https://www.cnil.fr/" rel="noopener">CNIL</a>.</p>
"""
    page('Confidentialité', 'confidentialite', 'Quelles données MeteoGo utilise, et ce que vous pouvez en faire.', corps, maj='décembre 2026')


def ecrire():
    methode()
    a_propos()
    contact()
    mentions()
    confidentialite()
    print('✅ Pages pratiques :', ', '.join(f + '.html' for _, f in PAGES))


if __name__ == '__main__':
    ecrire()

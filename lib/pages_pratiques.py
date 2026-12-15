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
@media(max-width:600px){.pr-dl{grid-template-columns:1fr}.pr-dl dd{margin-bottom:8px}.pr-tableau{font-size:14px}}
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
    corps = f"""
<ul class="pr-sommaire">
<li><a href="#principe">Le principe</a></li><li><a href="#donnees">Les données</a></li>
<li><a href="#note">La note sur 10</a></li><li><a href="#lire">Lire une note</a></li>
<li><a href="#ou-partir">Le classement « Où partir »</a></li><li><a href="#securite">La sécurité</a></li><li><a href="#activites">Plage, ski, randonnée</a></li><li><a href="#limites">Les limites</a></li>
</ul>

<h2 class="mg-titre mg-penche" id="principe">Le principe</h2>
<p>MeteoGo ne prévoit pas la météo. Pour chaque destination et chaque mois, il résume ce qui s’est réellement passé ces dix dernières années : la chaleur, la pluie, le soleil, l’humidité. Ce résumé devient une note sur 10, comparable d’une destination à l’autre.</p>
<div class="pr-chiffres">
<div><strong>{nd}</strong><span>destinations, et {npays} pays notés dans leur ensemble</span></div>
<div><strong>2016 à 2025</strong><span>dix ans de climat observé</span></div>
<div><strong>12</strong><span>notes par destination, une par mois</span></div>
</div>

<h2 class="mg-titre mg-penche" id="donnees">Les données</h2>
<h3>La réanalyse ERA5</h3>
<p>Les températures, la pluie, l’ensoleillement et l’humidité viennent de la réanalyse ERA5 du centre européen ECMWF, fournie par <a href="https://open-meteo.com/" rel="noopener">Open-Meteo.com</a> (licence CC BY 4.0). Une réanalyse reconstitue le temps qu’il a fait, heure par heure, à partir de toutes les observations disponibles : satellites, ballons-sondes, stations au sol.</p>
<p>La période retenue va de 2016 à 2025. Les normales officielles portent sur trente ans, mais dix ans collent mieux au climat actuel, qui se réchauffe.</p>
<h3>La correction par les stations météo</h3>
<p>Une réanalyse lisse le relief et compte trop de petites averses. Brute, elle surestime le nombre de jours de pluie et, sous les nuages, l’ensoleillement. Ces deux mesures sont donc recalées sur les normales 1991-2020 des stations météo, telles que les publient les services nationaux (Météo-France, AEMET, NOAA…) :</p>
<ul>
<li>quand une station se trouve à moins de 120 km, ses relevés sont utilisés directement (pour quelques destinations sans normale publiée, les jours de pluie sont comptés sur les relevés quotidiens d’une station NOAA proche) : c’est le cas pour {st_pluie} destinations pour la pluie et {st_soleil} pour le soleil ;</li>
<li>ailleurs, un modèle ajusté sur l’ensemble de ces stations corrige les valeurs d’ERA5.</li>
</ul>
<p>Les températures sont aussi comparées aux stations situées à moins de 30 km. Sur l’ensemble, ERA5 est un peu plus frais que les stations (moins d’un degré) ; cet écart commun est gardé, car la note est réglée sur l’échelle d’ERA5. Mais quand, pour un lieu précis, ERA5 s’écarte de sa station d’un degré et demi de plus que cet écart commun (relief, côte, île trop petite pour le modèle), les températures du lieu sont recalées mois par mois sur la station : c’est le cas pour {st_temp} destinations.</p>

<h2 class="mg-titre mg-penche" id="note">La note sur 10</h2>
<h3>1. Trois mesures pondérées</h3>
<ul>
<li><strong>La température maximale, pondération de base 40 %.</strong> Le confort atteint son maximum à 28 °C ; à 22 °C, il en vaut déjà 80 %. Il baisse ensuite en dessous de 22 °C, doucement de 28 à 31 °C, puis plus vite.</li>
<li><strong>La pluie, 35 %.</strong> On compte les jours de pluie, corrigés par l’intensité : une bruine gêne moins qu’un orage tropical.</li>
<li><strong>L’ensoleillement, 25 %.</strong> En heures de soleil par jour.</li>
</ul>
<p>Ces pourcentages sont des pondérations de départ, pas le poids final de chaque critère : les retenues de l’étape suivante (chaleur, air lourd, froid) passent aussi par la température. Résultat, sur l’ensemble des mois notés, c’est la température qui fait le plus varier la note : un degré de plus ou de moins la déplace de 0,3 point en moyenne, contre 0,2 point pour une heure de soleil et 0,3 point pour dix jours de pluie sur cent.</p>
<h3>2. Des retenues pour l’inconfort</h3>
<ul>
<li>la forte chaleur : retenue progressive au-delà de 33 °C de maximale moyenne ;</li>
<li>l’air lourd : quand il fait plus de 26 °C et que le point de rosée dépasse 20 °C (l’air devient moite) ;</li>
<li>l’air très sec et chaud, au-delà de 25 °C ;</li>
<li>les pluies diluviennes, au-delà de 15 mm par jour en moyenne ;</li>
<li>la pollution de l’air, quand l’indice européen de qualité de l’air dépasse 60 en moyenne sur le mois (jusqu’à 0,8 point retiré) ;</li>
<li>le froid : un mois sec et ensoleillé ne fait pas oublier le gel. La note ne peut pas dépasser 1 quand la maximale moyenne est de 0 °C ou moins, 4 à 5 °C, 7 à 10 °C ; au-delà de 15 °C, cette limite ne joue plus.</li>
</ul>
<h3>3. Une échelle commune à toutes les destinations</h3>
<p>Le résultat est converti en note sur 10 par une seule courbe, la même pour tous les mois de toutes les destinations. Un 8 à Lisbonne vaut donc un 8 à Bangkok. La note d’un mois ne dépend que de ses propres données : ajouter une destination ne change aucune autre note, et chaque note peut être recalculée à l’identique.</p>
<p>Il n’y a pas de palier : un mois un peu plus chaud ou un peu plus pluvieux perd un peu de note, jamais plusieurs points d’un coup.</p>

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

<h2 class="mg-titre mg-penche" id="ou-partir">Le classement « Où partir »</h2>
<p>Le moteur « Où partir » classe les destinations par note météo. Une cinquantaine de villes peu tournées vers le tourisme (capitales administratives, grandes villes industrielles) y sont placées après les autres, quelle que soit leur note : un beau temps à Karachi en janvier ne fait pas une destination de vacances. Ce choix est éditorial, il ne touche pas la note météo, qui reste affichée telle quelle. Le tri « Note météo seule » remet toutes les destinations au même rang.</p>

<h2 class="mg-titre mg-penche" id="securite">La sécurité</h2>
<p>Le niveau affiché vient des conseils aux voyageurs du gouvernement du Canada, publiés en données ouvertes et relevés chaque matin : la date est indiquée sur chaque fiche. Nous reprenons ses quatre niveaux, avec ses mots :</p>
<ul>
<li><strong>Mesures de sécurité normales</strong> ;</li>
<li><strong>Grande prudence</strong> : c’est le cas de nombreux pays, dont la France et l’Espagne, à cause du risque terroriste ;</li>
<li><strong>Éviter tout voyage non essentiel</strong> ;</li>
<li><strong>Éviter tout voyage</strong>.</li>
</ul>
<p>Les deux derniers niveaux sont exclus par défaut du moteur « Où partir ». Quand le Canada classe en plus certaines zones d’un pays plus sévèrement, la fiche l’indique (« avec avertissements régionaux »).</p>
<p>Le ministère français publie ses propres conseils, sur une carte par zones que nous ne savons pas relire de façon fiable, et sans données ouvertes. Chaque fiche renvoie donc aussi à la page France Diplomatie du pays : c’est elle qui fait foi pour un voyageur français, et les deux avis peuvent différer.</p>

<h2 class="mg-titre mg-penche" id="activites">Plage, ski, randonnée</h2>
<p>Pour ces envies, la note change de critères :</p>
<ul>
<li><strong>Plage</strong> : la température de la mer compte, en plus de l’air, de la pluie et du soleil. Seules les destinations côtières sont notées.</li>
<li><strong>Ski</strong> : l’altitude de la station, la présence d’un glacier et la saison d’ouverture des remontées. Hors saison, la note de ski chute.</li>
<li><strong>Randonnée</strong> : une plage de températures idéales propre à la marche ; la pluie compte pour 40 %, le soleil pour 20 %, sans retenue pour l’humidité.</li>
</ul>
<p>Sur la <a href="{carte()}">carte du climat</a>, vous pouvez aussi choisir votre profil : frais, équilibré, chaud, ou sensible à l’humidité.</p>

<h2 class="mg-titre mg-penche" id="limites">Les limites</h2>
<ul>
<li>Une note décrit une moyenne, pas une année précise : un mois habituellement sec peut être pluvieux.</li>
<li>Une réanalyse voit le climat à l’échelle d’une trentaine de kilomètres. En montagne ou sur une côte découpée, le temps peut varier d’une vallée à l’autre.</li>
<li>Dix ans, c’est court pour les phénomènes rares (cyclones, canicules exceptionnelles).</li>
</ul>
<div class="pr-cadre"><p>Une erreur, une donnée qui vous semble fausse ? <a href="/contact">Écrivez-nous</a> : chaque signalement est vérifié.</p></div>
"""
    page('Méthode', 'methodologie', 'D’où viennent les données, comment la note sur 10 est calculée, et ce qu’elle ne dit pas.', corps)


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

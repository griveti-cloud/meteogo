#!/usr/bin/env python3
"""
Export du jeu de données ouvert « Climat de voyage : 12 mois × destinations ».

Publié par Gilles (data.gouv.fr, Kaggle, GitHub) sous licence CC BY 4.0 :
toute réutilisation doit citer BestDateWeather avec un lien. C'est la manière
propre d'obtenir des citations (et des liens) : on donne une ressource utile.

Exclut les destinations dont le point de référence est en altitude alors que
la destination est vécue sur la côte (ex. La Réunion à 1 615 m, Corse à
1 240 m) tant que leurs coordonnées n'ont pas été corrigées.

Usage : python3 scripts/export_open_data.py <dossier_sortie>
"""
import csv
import json
import os
import sys
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent.parent))
from lib.sites import site_url as _s_site, url as _s_url, site_host as _s_host, CONTACT_EMAIL, BRAND_NAME

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
EXCLUS = {'reunion': 'La Réunion (point de référence à 1 615 m, au centre de l\'île)',
          'corse': 'la Corse (point de référence à 1 240 m, au centre de l\'île)'}


def main(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    dests = {r['slug_fr']: r for r in csv.DictReader(open(os.path.join(ROOT, 'data', 'destinations.csv'), encoding='utf-8-sig'))}
    dup = set(json.load(open(os.path.join(ROOT, 'data', 'duplicate_destinations.json'))).keys())
    dv = json.load(open(os.path.join(ROOT, 'data', 'data_version.json'), encoding='utf-8'))
    rows = list(csv.DictReader(open(os.path.join(ROOT, 'data', 'climate.csv'), encoding='utf-8')))
    out = os.path.join(out_dir, 'bestdateweather-climat-voyage.csv')
    n_dest = set()
    with open(out, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['destination', 'pays', 'latitude', 'longitude', 'precision_point', 'mois_num', 'mois',
                    'temp_max_c', 'temp_min_c', 'jours_pluie_pct', 'source_pluie', 'precip_mm_jour', 'soleil_h_jour',
                    'source_soleil', 'temp_mer_c', 'score_sur_10', 'url'])
        for r in rows:
            s = r['slug']
            d = dests.get(s)
            if not d or s in dup or s in EXCLUS:
                continue
            n_dest.add(s)
            w.writerow([d['nom_fr'], d['pays'], d['lat'], d['lon'], d.get('precision', ''), r['mois_num'], r['mois'],
                        r['tmax'], r['tmin'], r['rain_pct'], r.get('rain_source', ''), r['precip_mm'], r['sun_h'],
                        r.get('sun_source', ''), r.get('sea_temp', ''), r['score'],
                        _s_url('fr', f'meilleure-periode-{s}')])
    readme = f"""# Climat de voyage : 12 mois pour {len(n_dest)} destinations ({BRAND_NAME})

Normales climatiques mensuelles et score de voyage sur 10, par destination.

## Contenu
Un fichier CSV (UTF-8), une ligne par destination et par mois :
température maximale et minimale moyennes (°C), part des jours avec au moins
1 mm de pluie (%), précipitations moyennes (mm/jour), ensoleillement (h/jour),
température de la mer (°C, destinations côtières), score de voyage sur 10.
Séparateur : virgule. Décimales : point. Valeur absente : champ vide.

## Colonnes
| Colonne | Contenu |
|---|---|
| destination | Nom de la destination (français) |
| pays | Pays |
| latitude, longitude | Coordonnées du point de référence (degrés décimaux) |
| precision_point | `city` (ville), `region` (région représentée par un point), `country` (pays représenté par un point) |
| mois_num, mois | Numéro (1 à 12) et nom du mois |
| temp_max_c, temp_min_c | Température maximale et minimale moyennes (°C) |
| jours_pluie_pct | Part des jours du mois avec au moins 1 mm de pluie (%) |
| source_pluie | `observed` (normale de station) ou `calibrated` (ERA5 recalibré sur les stations) |
| precip_mm_jour | Précipitations moyennes (mm par jour) |
| soleil_h_jour | Ensoleillement moyen (heures par jour) |
| source_soleil | `observed` ou `calibrated`, comme pour la pluie |
| temp_mer_c | Température moyenne de la mer (°C) ; vide pour les destinations non côtières |
| score_sur_10 | Score de voyage {BRAND_NAME} (0 à 10) |
| url | Fiche détaillée de la destination |

## Sources et méthode
- Réanalyse ERA5 (Copernicus / ECMWF) via Open-Meteo, données quotidiennes {dv.get('periode_donnees', '2016-2025')}.
- Ensoleillement et jours de pluie : normales de stations publiées quand
  elles existent (`observed`), sinon valeur ERA5 recalibrée sur ces stations
  (`calibrated`). Jours de pluie : modèle ajusté sur 318 stations, erreur
  moyenne 5,7 points contre 12,8 pour ERA5 brut (validation croisée par ville).
- Score : combinaison pondérée température, pluie, ensoleillement ; méthode
  décrite sur {_s_url('fr', 'methodologie')}
- Dernière mise à jour des données : {dv.get('donnees_mises_a_jour')}.

## Limites connues
- Les réanalyses lissent les reliefs : une destination « région » est
  représentée par un seul point (colonne `precision_point`).
- Températures : réanalyse ERA5 non recalibrée ; sur les petites îles, elle
  peut être inférieure de 1 à 2 °C aux stations côtières.
- Exclues de cette version : {' et '.join(EXCLUS.values())}, en attendant
  la correction de leurs coordonnées.

## Licence
CC BY 4.0. Réutilisation libre, y compris commerciale, à condition de citer :
« Source : {BRAND_NAME} ({_s_host()}), d'après ERA5 / Copernicus et Open-Meteo »
avec un lien vers {_s_site()}

Page du jeu de données : https://www.data.gouv.fr/datasets/climat-de-voyage-normales-mensuelles-et-score-pour-730-destinations-dans-le-monde

Contact : {CONTACT_EMAIL}
"""
    open(os.path.join(out_dir, 'LISEZMOI.md'), 'w', encoding='utf-8').write(readme)
    print(f'{out} : {len(n_dest)} destinations')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'open-data-export')

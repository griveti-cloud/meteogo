#!/usr/bin/env python3
"""
Jours de pluie (>= 1 mm) comptés sur les relevés quotidiens d'une station NOAA (GHCN-Daily).

Pour les destinations sans normale publiée exploitable (data/station_normals.json) mais avec
une station NOAA proche, fiable et contrôlée à la main. Écrit data/jours_pluie_stations_noaa.json,
que scripts/calibrate_rain_days.py utilise comme une normale de station (rain_source « observed »).

Règles de calcul :
- PRCP en dixièmes de mm ; jour de pluie si >= 1,0 mm ;
- valeurs rejetées par le contrôle qualité NOAA (2e champ de PRCP_ATTRIBUTES) exclues ;
- un mois-année compte s'il a au moins 80 % de jours renseignés ;
- période 2016-2025 (celle du site), au moins 7 années par mois.

Usage :
    python3 scripts/jours_pluie_stations_noaa.py slug=STATION [slug=STATION ...]
        # télécharge les relevés, calcule et ajoute ou remplace les entrées
"""
import csv
import io
import json
import os
import sys
import urllib.request
from collections import defaultdict

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUT = os.path.join(ROOT, 'data', 'jours_pluie_stations_noaa.json')
URL = 'https://www.ncei.noaa.gov/data/global-historical-climatology-network-daily/access/{}.csv'
DIM = [31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
DEBUT, FIN, MIN_ANNEES, MIN_COUVERTURE = 2016, 2025, 7, 0.8


def compter(texte):
    tot = defaultdict(lambda: [0, 0])
    nom = ''
    for r in csv.DictReader(io.StringIO(texte)):
        nom = r.get('NAME', nom)
        v = (r.get('PRCP') or '').strip()
        if not v:
            continue
        a, m = int(r['DATE'][:4]), int(r['DATE'][5:7])
        if not DEBUT <= a <= FIN:
            continue
        att = (r.get('PRCP_ATTRIBUTES') or ',,').split(',')
        if len(att) > 1 and att[1].strip():
            continue
        t = tot[(a, m)]
        t[0] += 1
        t[1] += float(v) / 10 >= 1.0
    jours, annees = [], []
    for m in range(1, 13):
        fr = [t[1] / t[0] for (a, mm), t in tot.items() if mm == m and t[0] >= MIN_COUVERTURE * DIM[m - 1]]
        if len(fr) < MIN_ANNEES:
            raise SystemExit(f'mois {m} : {len(fr)} années complètes seulement')
        jours.append(round(sum(fr) / len(fr) * DIM[m - 1], 1))
        annees.append(len(fr))
    return nom.strip(), jours, annees


def main():
    paires = [a.split('=', 1) for a in sys.argv[1:] if '=' in a]
    if not paires:
        raise SystemExit(__doc__)
    data = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
    for slug, station in paires:
        texte = urllib.request.urlopen(URL.format(station), timeout=180).read().decode('utf-8')
        nom, jours, annees = compter(texte)
        data[slug] = {'station': station, 'nom': nom, 'periode': f'{DEBUT}-{FIN}', 'seuil_mm': 1.0,
                      'rain_days': jours, 'annees_par_mois': annees, 'source': 'NOAA GHCN-Daily'}
        print(f'{slug:16s} {station} {nom} : {[round(j / d * 100) for j, d in zip(jours, DIM)]} %')
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(dict(sorted(data.items())), f, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()

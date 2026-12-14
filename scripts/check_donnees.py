#!/usr/bin/env python3
"""Contrôle bloquant des valeurs climatiques impossibles dans data/climate.csv.

Une destination hors de la liste de quarantaine (data/quarantaine.json) dont une valeur
sort des bornes physiques fait échouer la publication.
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
Q = set(json.loads((ROOT / 'data/quarantaine.json').read_text())['precipitations'])

# Bornes larges : moyennes mensuelles de 2016 à 2025, pas des records
BORNES = {'tmax': (-40, 50), 'tmin': (-60, 40), 'rain_pct': (0, 100),
          'precip_mm': (0, 40), 'sun_h': (0, 16), 'score': (0, 10)}

erreurs, vus = [], set()
for r in csv.DictReader(open(ROOT / 'data/climate.csv', encoding='utf-8')):
    for col, (lo, hi) in BORNES.items():
        v = (r.get(col) or '').strip()
        if not v:
            continue
        x = float(v)
        if lo <= x <= hi:
            continue
        if col == 'precip_mm' and r['slug'] in Q:
            vus.add(r['slug'])
            continue
        erreurs.append(f"{r['slug']} {r['mois']} : {col} = {x} hors de [{lo}, {hi}]")
    # Intensité par jour de pluie : au-delà de 60 mm en moyenne sur un mois, l'unité est presque sûrement fausse
    # (mm par mois stockés comme des mm par jour ; Santa Fe : 181 mm, alors que 24,4 mm/j restait sous la borne de 40)
    if r.get('precip_mm') and r['slug'] not in Q:
        jours = max(float(r.get('rain_pct_era5') or r['rain_pct'] or 0) / 100, 0.02)
        if float(r['precip_mm']) / jours > 60:
            erreurs.append(f"{r['slug']} {r['mois']} : {float(r['precip_mm']) / jours:.0f} mm par jour de pluie, unité suspecte")
    if r.get('tmin') and r.get('tmax') and float(r['tmin']) > float(r['tmax']):
        erreurs.append(f"{r['slug']} {r['mois']} : tmin > tmax")

if erreurs:
    print(f'ÉCHEC : {len(erreurs)} valeur(s) impossible(s)')
    print('\n'.join(erreurs[:50]))
    sys.exit(1)
print(f'Données climatiques : aucune valeur impossible hors quarantaine ({len(vus)} destination(s) en quarantaine).')

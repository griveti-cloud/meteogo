#!/usr/bin/env python3
"""Remplace aqi_mean de data/climate.csv (année 2024 seule) par la moyenne 2023-2025 de
data/aqi_pluriannuel.json (scripts/fetch_aqi_pluriannuel.py). Décision de Gilles du 14/12/2026.

    python3 scripts/appliquer_aqi_pluriannuel.py           # montre ce qui changerait
    python3 scripts/appliquer_aqi_pluriannuel.py --apply   # écrit climate.csv

Puis : recompute_scores_m4.py --apply, recompute_beach.py --apply, build_fiche_scores.py.
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLIMAT = ROOT / 'data' / 'climate.csv'


def main():
    A = json.loads((ROOT / 'data' / 'aqi_pluriannuel.json').read_text(encoding='utf-8'))['destinations']
    with open(CLIMAT, encoding='utf-8', newline='') as f:
        lecteur = csv.DictReader(f)
        champs, lignes = lecteur.fieldnames, list(lecteur)
    n = manquants = 0
    for r in lignes:
        a = A.get(r['slug'], {}).get(r['mois_num'])
        if not a:
            manquants += 1
            continue
        v = f"{round(a['moyenne'], 1)}"
        if r['aqi_mean'] != v:
            n += 1
            r['aqi_mean'] = v
    print(f'{n} valeurs de qualité de l’air changées sur {len(lignes)} ; {manquants} sans moyenne (inchangées)')
    if '--apply' in sys.argv:
        with open(CLIMAT, 'w', encoding='utf-8', newline='') as f:
            w = csv.DictWriter(f, fieldnames=champs, lineterminator='\r\n')
            w.writeheader()
            w.writerows(lignes)
        print('climate.csv écrit')


if __name__ == '__main__':
    main()

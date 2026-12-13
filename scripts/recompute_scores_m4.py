#!/usr/bin/env python3
"""Recalcule note (score) et classe de tous les mois de data/climate.csv avec le MeteoScore M4.

Chaque note ne dépend que des données de son mois : le résultat est reproductible
et ne change pas quand on ajoute des destinations.
Destinations en quarantaine (data/quarantaine.json) : l'intensité des pluies
(precip_mm) n'est pas utilisée, la valeur stockée n'étant pas fiable.

    python3 scripts/recompute_scores_m4.py          # contrôle : notes à jour ?
    python3 scripts/recompute_scores_m4.py --apply  # écrit climate.csv
"""
import csv
import json
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, ROOT)
import scoring  # noqa: E402

PATH = os.path.join(ROOT, 'data', 'climate.csv')
QUARANTAINE = set(json.load(open(os.path.join(ROOT, 'data', 'quarantaine.json'), encoding='utf-8'))['precipitations'])


def f(v):
    return float(v) if v not in ('', None) else None


def note(r):
    mm = None if r['slug'] in QUARANTAINE else f(r.get('precip_mm'))
    return scoring.meteoscore_m4(float(r['tmax']), float(r['rain_pct']), float(r['sun_h']), mm,
                                 f(r.get('dew_point_mean')), f(r.get('aqi_mean')))


def main():
    with open(PATH, encoding='utf-8') as fh:
        rd = csv.DictReader(fh)
        champs, rows = rd.fieldnames, list(rd)
    ecarts = 0
    for r in rows:
        n = note(r)
        nouv = (f'{n:.1f}', scoring.classe_m4(n))
        if (r['score'], r['classe']) != nouv:
            ecarts += 1
            r['score'], r['classe'] = nouv
    if '--apply' in sys.argv:
        with open(PATH, 'w', encoding='utf-8', newline='') as fh:
            w = csv.DictWriter(fh, fieldnames=champs, lineterminator="\r\n")
            w.writeheader()
            w.writerows(rows)
        print(f'climate.csv : {ecarts} mois mis à jour sur {len(rows)}.')
        return
    if ecarts:
        print(f'ÉCHEC : {ecarts} mois sur {len(rows)} ne correspondent pas au MeteoScore M4 '
              '(lancer scripts/recompute_scores_m4.py --apply).')
        sys.exit(1)
    print(f'MeteoScore M4 : les {len(rows)} notes de climate.csv sont reproductibles.')


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Corrige le point de rosée ou l'ensoleillement de destinations jugées fausses par
scripts/verifier_vraisemblance.py --era5 (décision de Gilles du 14/12/2026).

Valeurs de remplacement : ERA5 2016-2025 (Open-Meteo Archive), même période que le catalogue :
  - point de rosée : moyenne mensuelle de dew_point_2m_mean ;
  - soleil : sunshine_duration corrigé par le modèle d'ensoleillement des stations
    (scripts/integrer_nouvelles_destinations.py), sun_source = calibrated.
Écrit climate.csv (fins de ligne CRLF gardées) et consigne avant/après dans data/vraisemblance.json.
Lancer ensuite recompute_scores_m4.py --apply et recompute_beach.py --apply.

Usage : python3 scripts/corriger_vraisemblance.py --rosee slug,slug --soleil slug,slug
"""
import csv
import io
import json
import os
import statistics as st
import sys
from datetime import date

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from verifier_vraisemblance import SORTIE, get, modele_soleil  # noqa: E402

URL = ('https://archive-api.open-meteo.com/v1/archive?latitude={la}&longitude={lo}'
       '&start_date=2016-01-01&end_date=2025-12-31&timezone=auto'
       '&daily=dew_point_2m_mean,sunshine_duration,daylight_duration')


def arg(nom):
    return [s for s in sys.argv[sys.argv.index(nom) + 1].split(',') if s] if nom in sys.argv else []


def main():
    import numpy as np
    rosee, soleil = arg('--rosee'), arg('--soleil')
    D = {r['slug_fr']: r for r in csv.DictReader(open(os.path.join(ROOT, 'data', 'destinations.csv'), encoding='utf-8-sig'))}
    chemin = os.path.join(ROOT, 'data', 'climate.csv')
    texte = open(chemin, encoding='utf-8').read()
    rows = list(csv.DictReader(io.StringIO(texte)))
    beta, traits = modele_soleil()
    journal = json.load(open(SORTIE)) if os.path.exists(SORTIE) else {}
    journal.setdefault('corrections', {})
    for s in sorted(set(rosee) | set(soleil)):
        d = D[s]
        j = get(URL.format(la=d['lat'], lo=d['lon']))
        if not j:
            raise SystemExit(f'{s} : ERA5 injoignable')
        par = {m: {'dew': [], 'sun': [], 'jour': []} for m in range(1, 13)}
        for t, dw, su, dl in zip(j['daily']['time'], j['daily']['dew_point_2m_mean'], j['daily']['sunshine_duration'], j['daily']['daylight_duration']):
            m = int(t[5:7])
            if dw is not None:
                par[m]['dew'].append(dw)
            if su is not None and dl is not None:
                par[m]['sun'].append(su)
                par[m]['jour'].append(dl)
        trop = str(d.get('tropical')).lower() in ('true', '1')
        trace = {'date': date.today().isoformat(), 'source': 'ERA5 2016-2025, Open-Meteo Archive', 'jours': len(j['daily']['time'])}
        for r in rows:
            if r['slug'] != s:
                continue
            m = int(r['mois_num'])
            if s in rosee:
                v = round(st.mean(par[m]['dew']), 1)
                trace.setdefault('rosee_avant', {})[m], trace.setdefault('rosee_apres', {})[m] = r['dew_point_mean'], v
                r['dew_point_mean'] = f'{v:.1f}'
            if s in soleil:
                jour = st.mean(par[m]['jour'])
                part = min(max(float(np.dot(beta, traits(st.mean(par[m]['sun']), jour, float(d['lat']), trop))), 0.0), 1.0)
                v = round(part * jour / 3600, 1)
                trace.setdefault('soleil_avant', {})[m], trace.setdefault('soleil_apres', {})[m] = r['sun_h'], v
                r['sun_h'], r['sun_source'] = f'{v:.1f}', 'calibrated'
        journal['corrections'][s] = trace
        print(s, {k: [v[m] for m in (1, 7)] for k, v in trace.items() if isinstance(v, dict)})
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0].keys()), lineterminator='\r\n')
    w.writeheader()
    w.writerows(rows)
    open(chemin, 'w', encoding='utf-8', newline='').write(buf.getvalue())
    json.dump(journal, open(SORTIE, 'w'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()

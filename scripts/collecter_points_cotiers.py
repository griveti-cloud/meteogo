#!/usr/bin/env python3
"""Température recollectée sur un point côtier pour les destinations dont le point tombe sur le relief.

Lit data/points_cotiers.json ; pour chaque destination, moyennes mensuelles 2016-2025 (ERA5 via
l'archive Open-Meteo) au point côtier ET au point actuel (pour vérifier que l'écart vient bien du relief) :
maximale, minimale, point de rosée, part des jours avec au moins 1 mm, pluie moyenne par jour,
ensoleillement et durée du jour. Écrit data/points_cotiers_era5.json.

    python3 scripts/collecter_points_cotiers.py              # collecte (lancée par un workflow GitHub :
                                                             # le quota Open-Meteo de l'environnement de
                                                             # travail est épuisé par les autres collectes)
    python3 scripts/collecter_points_cotiers.py --appliquer  # remplace dans climate.csv : tmax, tmin,
                                                             # dew_point_mean, rain_pct_era5, precip_mm,
                                                             # sun_h (sauf soleil « observed » de station)
    Puis : calibrate_rain_days.py --apply (rain_pct depuis rain_pct_era5), recompute_scores_m4.py --apply,
    recompute_beach.py --apply.
"""
import csv
import json
import statistics as st
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONF = ROOT / 'data' / 'points_cotiers.json'
SORTIE = ROOT / 'data' / 'points_cotiers_era5.json'
VARS = ('temperature_2m_max', 'temperature_2m_min', 'dew_point_2m_mean', 'precipitation_sum',
        'sunshine_duration', 'daylight_duration')


def moyennes(lat, lon):
    u = ('https://archive-api.open-meteo.com/v1/archive?latitude=%s&longitude=%s&start_date=2016-01-01'
         '&end_date=2025-12-31&daily=%s&timezone=auto' % (lat, lon, ','.join(VARS)))
    for essai in range(5):
        try:
            d = json.loads(urllib.request.urlopen(u, timeout=120).read())
            break
        except Exception as e:  # noqa: BLE001
            print('  nouvel essai :', e, flush=True)
            time.sleep(30 * (essai + 1))
    else:
        raise SystemExit('Open-Meteo injoignable')
    out = {'altitude_grille_m': d.get('elevation')}
    for v in VARS:
        par = {}
        for t, x in zip(d['daily']['time'], d['daily'][v]):
            if x is not None:
                par.setdefault(int(t[5:7]), []).append(x)
        out[v] = [round(st.mean(par[m]), 1) for m in range(1, 13)]
        if v == 'precipitation_sum':
            out['jours_pluie_pct'] = [round(100 * sum(1 for x in par[m] if x >= 1.0) / len(par[m])) for m in range(1, 13)]
    return out


def collecter():
    conf = json.loads(CONF.read_text(encoding='utf-8'))['points']
    dest = {r['slug_fr']: r for r in csv.DictReader(open(ROOT / 'data' / 'destinations.csv', encoding='utf-8-sig'))}
    res = {}
    for s, p in conf.items():
        print(s, flush=True)
        res[s] = {'cotier': moyennes(p['lat'], p['lon']), 'actuel': moyennes(dest[s]['lat'], dest[s]['lon']),
                  'point': p}
        time.sleep(5)
    SORTIE.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
    print('écrit', SORTIE)


def appliquer():
    sys.path.insert(0, str(ROOT / 'scripts'))
    import numpy as np
    from verifier_vraisemblance import modele_soleil
    beta, traits = modele_soleil()
    res = json.loads(SORTIE.read_text(encoding='utf-8'))
    dest = {r['slug_fr']: r for r in csv.DictReader(open(ROOT / 'data' / 'destinations.csv', encoding='utf-8-sig'))}
    with open(ROOT / 'data' / 'climate.csv', encoding='utf-8', newline='') as f:
        lec = csv.DictReader(f)
        champs, lignes = lec.fieldnames, list(lec)
    n = 0
    for r in lignes:
        c = res.get(r['slug'], {}).get('cotier')
        if not c:
            continue
        m = int(r['mois_num']) - 1
        r['tmax'] = str(round(c['temperature_2m_max'][m]))
        r['tmin'] = str(round(c['temperature_2m_min'][m]))
        r['dew_point_mean'] = str(c['dew_point_2m_mean'][m])
        if 'precipitation_sum' in c:
            r['rain_pct_era5'] = str(c['jours_pluie_pct'][m])
            r['rain_pct'] = r['rain_pct_era5']          # recalibré ensuite par calibrate_rain_days.py
            r['precip_mm'] = str(c['precipitation_sum'][m])
            if r.get('sun_source') != 'observed':       # le soleil mesuré par une station reste
                d = dest[r['slug']]
                trop = str(d.get('tropical')).lower() in ('true', '1')
                jour = c['daylight_duration'][m]
                part = min(max(float(np.dot(beta, traits(c['sunshine_duration'][m], jour, float(d['lat']), trop))), 0.0), 1.0)
                r['sun_h'], r['sun_source'] = f'{part * jour / 3600:.1f}', 'calibrated'
        n += 1
    with open(ROOT / 'data' / 'climate.csv', 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=champs, lineterminator='\r\n')
        w.writeheader()
        w.writerows(lignes)
    print(f'{n} mois mis à jour')

if __name__ == '__main__':
    appliquer() if '--appliquer' in sys.argv else collecter()

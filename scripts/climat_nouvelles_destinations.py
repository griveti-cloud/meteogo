#!/usr/bin/env python3
"""Climat mensuel 2016-2025 des destinations de data/destinations.csv absentes de climate.csv.

Source : réanalyse ERA5 par Open-Meteo (archive), comme le reste du catalogue.
- Températures, précipitations (mm par jour), ensoleillement : moyennes quotidiennes 2016-2025.
- Jours de pluie : part des jours à 1 mm ou plus, recalibrée avec le modèle des stations
  (data/rain_calibration.json, même calcul que scripts/calibrate_rain_days.py).
- Point de rosée : moyenne des valeurs horaires.
- Note : MeteoScore M4 (scoring.meteoscore_m4).

    python3 scripts/climat_nouvelles_destinations.py --controle 15   # ensoleillement ERA5 comparé aux stations
    python3 scripts/climat_nouvelles_destinations.py                 # ajoute les lignes à climate.csv
"""
import argparse
import csv
import json
import math
import os
import statistics
import sys
import time
import urllib.request
from collections import defaultdict

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, ROOT)
import scoring  # noqa: E402

MOIS = ['Janvier', 'Février', 'Mars', 'Avril', 'Mai', 'Juin', 'Juillet', 'Août',
        'Septembre', 'Octobre', 'Novembre', 'Décembre']
URL = ('https://archive-api.open-meteo.com/v1/archive?latitude={la}&longitude={lo}'
       '&start_date=2016-01-01&end_date=2025-12-31&timezone=auto&daily={d}{h}')


def get(url):
    for essai in range(5):
        try:
            return json.load(urllib.request.urlopen(url, timeout=120))
        except Exception as e:
            print(f'  essai {essai + 1} : {e}')
            time.sleep(30 * (essai + 1))
    raise RuntimeError('Open-Meteo indisponible')


def par_mois(times, values):
    m = defaultdict(list)
    for t, v in zip(times, values):
        if v is not None:
            m[int(t[5:7])].append(v)
    return m


def logit(p):
    p = min(max(p, 0.005), 0.995)
    return math.log(p / (1 - p))


def jours_de_pluie(era5_pct, mm, lat, tropical):
    cal = json.load(open(os.path.join(ROOT, 'data', 'rain_calibration.json')))
    x = era5_pct / 100
    trop = 1.0 if tropical else 0.0
    f = [1.0, logit(x), math.log(mm + 0.1), trop, abs(lat) / 90.0, logit(x) * trop]
    z = sum(b * f[c] for b, c in zip(cal['coefficients'], cal['columns']))
    return 100 / (1 + math.exp(-z))


def controle(n):
    """Ensoleillement : ERA5 (Open-Meteo) contre les normales de stations stockées (sun_source observed)."""
    dests = {r['slug_fr']: r for r in csv.DictReader(open(os.path.join(ROOT, 'data', 'destinations.csv'), encoding='utf-8-sig'))}
    clim = defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(ROOT, 'data', 'climate.csv'), encoding='utf-8')):
        if r['sun_source'] == 'observed':
            clim[r['slug']][int(r['mois_num'])] = float(r['sun_h'])
    slugs = sorted(s for s in clim if len(clim[s]) == 12 and s in dests)[::max(1, len(clim) // n)][:n]
    rap = []
    for s in slugs:
        d = dests[s]
        j = get(URL.format(la=d['lat'], lo=d['lon'], d='sunshine_duration', h=''))
        m = par_mois(j['daily']['time'], j['daily']['sunshine_duration'])
        era = {k: statistics.mean(v) / 3600 for k, v in m.items()}
        r = [clim[s][k] / era[k] for k in range(1, 13) if era[k] > 0.5]
        rap += r
        print(f'{s:22s} lat {float(d["lat"]):6.1f}  station/ERA5 médiane {statistics.median(r):.2f}  '
              f'(min {min(r):.2f}, max {max(r):.2f})')
        time.sleep(2)
    print(f'TOUTES : médiane {statistics.median(rap):.2f}, quartiles {statistics.quantiles(rap, n=4)}')


def ajouter():
    dests = list(csv.DictReader(open(os.path.join(ROOT, 'data', 'destinations.csv'), encoding='utf-8-sig')))
    path = os.path.join(ROOT, 'data', 'climate.csv')
    with open(path, encoding='utf-8') as fh:
        rd = csv.DictReader(fh)
        champs, rows = rd.fieldnames, list(rd)
    deja = {r['slug'] for r in rows}
    nouv = [d for d in dests if d['slug_fr'] not in deja]
    print(f'{len(nouv)} destination(s) sans climat')
    for d in nouv:
        s, la, lo = d['slug_fr'], float(d['lat']), float(d['lon'])
        trop = str(d.get('tropical')).lower() in ('true', '1')
        print(s)
        j = get(URL.format(la=la, lo=lo, d='temperature_2m_max,temperature_2m_min,precipitation_sum,sunshine_duration',
                           h='&hourly=dew_point_2m'))
        dy, hr = j['daily'], j['hourly']
        tx, tn = par_mois(dy['time'], dy['temperature_2m_max']), par_mois(dy['time'], dy['temperature_2m_min'])
        pr, su = par_mois(dy['time'], dy['precipitation_sum']), par_mois(dy['time'], dy['sunshine_duration'])
        dw = par_mois(hr['time'], hr['dew_point_2m'])
        for m in range(1, 13):
            mm = statistics.mean(pr[m])
            era5 = 100 * sum(v >= 1.0 for v in pr[m]) / len(pr[m])
            rain = jours_de_pluie(era5, mm, la, trop)
            r = {k: '' for k in champs}
            r.update(slug=s, mois=MOIS[m - 1], mois_num=str(m), tmin=str(round(statistics.mean(tn[m]))),
                     tmax=str(round(statistics.mean(tx[m]))), rain_pct=str(round(rain)), precip_mm=f'{mm:.1f}',
                     sun_h=f'{statistics.mean(su[m]) / 3600:.1f}', source='open-meteo-archive',
                     dew_point_mean=f'{statistics.mean(dw[m]):.1f}', sun_source='era5',
                     rain_pct_era5=str(round(era5)), rain_source='calibrated')
            note = scoring.meteoscore_m4(float(r['tmax']), float(r['rain_pct']), float(r['sun_h']), mm,
                                         float(r['dew_point_mean']), None)
            r['score'], r['classe'] = f'{note:.1f}', scoring.classe_m4(note)
            rows.append(r)
        time.sleep(5)
    with open(path, 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=champs, lineterminator='\r\n')
        w.writeheader()
        w.writerows(rows)
    print('climate.csv mis à jour')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--controle', type=int, default=0)
    a = ap.parse_args()
    controle(a.controle) if a.controle else ajouter()

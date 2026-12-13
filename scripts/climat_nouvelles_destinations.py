#!/usr/bin/env python3
"""Climat mensuel 2016-2025 des destinations de data/destinations.csv absentes de climate.csv.

Source : réanalyse ERA5 par Open-Meteo (archive), comme le reste du catalogue.
- Températures, précipitations (mm par jour), ensoleillement : moyennes quotidiennes 2016-2025.
- Jours de pluie : part des jours à 1 mm ou plus, recalibrée avec le modèle des stations
  (data/rain_calibration.json, même calcul que scripts/calibrate_rain_days.py).
- Point de rosée : moyenne des valeurs horaires.
- Note : MeteoScore M4 (scoring.meteoscore_m4).

    python3 scripts/climat_nouvelles_destinations.py --reference 150  # soleil ERA5 des destinations à station
    python3 scripts/climat_nouvelles_destinations.py                  # moyennes ERA5 brutes des nouvelles
Les fichiers vont dans data/brut_era5/ ; le calcul de climate.csv se fait ensuite, après ajustement du soleil.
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


BRUT = os.path.join(ROOT, 'data', 'brut_era5')


def _sauver(nom, obj):
    os.makedirs(BRUT, exist_ok=True)
    json.dump(obj, open(os.path.join(BRUT, nom), 'w', encoding='utf-8'), ensure_ascii=False)


def reference_soleil(n):
    """Ensoleillement ERA5 mensuel des destinations dont le soleil vient d'une station (sun_source observed),
    pour ajuster la correction appliquée aux nouvelles destinations. Reprend là où il s'est arrêté."""
    dests = {r['slug_fr']: r for r in csv.DictReader(open(os.path.join(ROOT, 'data', 'destinations.csv'), encoding='utf-8-sig'))}
    obs = defaultdict(int)
    for r in csv.DictReader(open(os.path.join(ROOT, 'data', 'climate.csv'), encoding='utf-8')):
        if r['sun_source'] == 'observed':
            obs[r['slug']] += 1
    slugs = sorted(s for s, k in obs.items() if k == 12 and s in dests)
    slugs = slugs[::max(1, len(slugs) // n)][:n]
    f = os.path.join(BRUT, 'soleil_reference.json')
    ref = json.load(open(f)) if os.path.exists(f) else {}
    for s in slugs:
        if s in ref:
            continue
        d = dests[s]
        try:
            j = get(URL.format(la=d['lat'], lo=d['lon'], d='sunshine_duration,daylight_duration,shortwave_radiation_sum', h=''))
        except RuntimeError:
            break
        dy = j['daily']
        ref[s] = {k: [round(statistics.mean(v), 2) for _, v in sorted(par_mois(dy['time'], dy[k]).items())]
                  for k in ('sunshine_duration', 'daylight_duration', 'shortwave_radiation_sum')}
        _sauver('soleil_reference.json', ref)
        print(s)
        time.sleep(2)
    print(f'{len(ref)} destinations de référence')


def brut_nouvelles():
    """Moyennes mensuelles ERA5 brutes des destinations sans climat (un fichier par destination)."""
    dests = list(csv.DictReader(open(os.path.join(ROOT, 'data', 'destinations.csv'), encoding='utf-8-sig')))
    deja = {r['slug'] for r in csv.DictReader(open(os.path.join(ROOT, 'data', 'climate.csv'), encoding='utf-8'))}
    for d in dests:
        s = d['slug_fr']
        if s in deja or os.path.exists(os.path.join(BRUT, f'{s}.json')):
            continue
        try:
            j = get(URL.format(la=d['lat'], lo=d['lon'],
                               d='temperature_2m_max,temperature_2m_min,precipitation_sum,sunshine_duration,'
                                 'daylight_duration,shortwave_radiation_sum', h='&hourly=dew_point_2m'))
        except RuntimeError:
            break
        dy, hr = j['daily'], j['hourly']
        out = {k: [round(statistics.mean(v), 3) for _, v in sorted(par_mois(dy['time'], dy[k]).items())]
               for k in ('temperature_2m_max', 'temperature_2m_min', 'precipitation_sum', 'sunshine_duration',
                         'daylight_duration', 'shortwave_radiation_sum')}
        pr = par_mois(dy['time'], dy['precipitation_sum'])
        out['era5_jours_pluie_pct'] = [round(100 * sum(v >= 1.0 for v in pr[m]) / len(pr[m]), 1) for m in range(1, 13)]
        out['dew_point_2m'] = [round(statistics.mean(v), 2) for _, v in sorted(par_mois(hr['time'], hr['dew_point_2m']).items())]
        _sauver(f'{s}.json', out)
        print(s)
        time.sleep(5)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--reference', type=int, default=0)
    a = ap.parse_args()
    reference_soleil(a.reference) if a.reference else brut_nouvelles()

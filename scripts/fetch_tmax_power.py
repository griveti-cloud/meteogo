#!/usr/bin/env python3
"""Température maximale jour par jour 2016-2025 (NASA POWER, réanalyse MERRA-2) pour les destinations
qui ont un historique quotidien de pluie (data/weekly/<slug>.json).

Pourquoi NASA POWER et pas ERA5 : l'archive Open-Meteo compte 3 653 jours comme environ 260 appels ;
le quota gratuit (10 000 par jour) est déjà consommé par la collecte de la pluie
(fetch-weekly-history.yml), il faudrait deux semaines. POWER n'a pas cette limite.

Ce qui est stocké : la série brute de POWER (clé « tmax_daily_power », 0,1 °C). L'outil de risque la recale
mois par mois sur la température publiée (climate.csv) : il en garde les variations d'un jour à l'autre,
pas le niveau (MERRA-2, maille d'environ 50 km, n'a pas le même biais qu'ERA5 ni que les stations).

Usage : python3 scripts/fetch_tmax_power.py [slug …]
"""
import json
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEEKLY = ROOT / 'data' / 'weekly'
API = 'https://power.larc.nasa.gov/api/temporal/daily/point'
START, END = date(2016, 1, 1), date(2025, 12, 31)
CLE = 'tmax_daily_power'


def chercher(lat, lon):
    u = (f'{API}?parameters=T2M_MAX&community=RE&longitude={lon}&latitude={lat}'
         f'&start={START:%Y%m%d}&end={END:%Y%m%d}&format=JSON')
    err = None
    for essai in range(5):
        try:
            d = json.loads(urllib.request.urlopen(u, timeout=120).read())
            break
        except Exception as e:  # noqa: BLE001 (coupures, limites : on réessaie)
            err = e
            time.sleep(15 * (essai + 1))
    else:
        raise err
    serie = d['properties']['parameter']['T2M_MAX']
    vals, j = [], START
    while j <= END:
        v = serie.get(f'{j:%Y%m%d}')
        vals.append(None if v is None or v <= -900 else round(v, 1))   # -999 : valeur absente chez POWER
        j += timedelta(days=1)
    return vals


def main():
    voulus = set(sys.argv[1:])
    fichiers = [f for f in sorted(WEEKLY.glob('*.json')) if (not voulus or f.stem in voulus)]
    a_faire = []
    for f in fichiers:
        w = json.loads(f.read_text(encoding='utf-8'))
        if CLE not in w:
            a_faire.append((f, w['lat'], w['lon']))
    print(f'{len(a_faire)} destination(s) à compléter')
    with ThreadPoolExecutor(max_workers=3) as ex:
        futurs = {ex.submit(chercher, lat, lon): f for f, lat, lon in a_faire}
        for i, fu in enumerate(as_completed(futurs)):
            f = futurs[fu]
            try:
                vals = fu.result()
            except Exception as e:  # noqa: BLE001
                print(f'{f.stem} : échec ({e})', file=sys.stderr)
                continue
            w = json.loads(f.read_text(encoding='utf-8'))
            w[CLE] = {'start': START.isoformat(), 'source': 'NASA POWER (MERRA-2), T2M_MAX', 'values': vals}
            f.write_text(json.dumps(w, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
            if i % 25 == 0:
                print(f'{i + 1}/{len(a_faire)}', flush=True)
    print('Terminé')


if __name__ == '__main__':
    main()

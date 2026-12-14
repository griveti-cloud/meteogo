#!/usr/bin/env python3
"""Qualité de l'air : moyennes mensuelles sur plusieurs années (2023-2025) pour toutes les destinations.

Pourquoi : la valeur actuelle de climate.csv (aqi_mean) vient d'une seule année (2024) de l'indice européen
EAQI calculé par Open-Meteo à partir de CAMS (Copernicus). Dans les déserts, les épisodes de poussière font
varier ce chiffre d'un facteur 5 d'une année à l'autre (Riyad décembre : 76 en 2023, 420 en 2024), et la
source a été recalculée depuis la collecte (Riyad décembre 2024 : 590 stocké, 420 aujourd'hui).

Ce script n'écrit QUE data/aqi_pluriannuel.json (rien dans climate.csv) : moyenne et valeur de chaque
année par mois, pour chiffrer l'effet d'un changement avant toute décision.

Usage : python3 scripts/fetch_aqi_pluriannuel.py [--reprendre]
"""
import csv
import json
import statistics as st
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SORTIE = ROOT / 'data' / 'aqi_pluriannuel.json'
API = 'https://air-quality-api.open-meteo.com/v1/air-quality'
ANNEES = (2023, 2024, 2025)


def chercher(lat, lon):
    u = (f'{API}?latitude={lat}&longitude={lon}&start_date={ANNEES[0]}-01-01&end_date={ANNEES[-1]}-12-31'
         '&hourly=european_aqi&timezone=auto')
    for essai in range(5):
        try:
            d = json.loads(urllib.request.urlopen(u, timeout=90).read())['hourly']
            break
        except Exception as e:  # noqa: BLE001 (quotas, coupures : on réessaie)
            time.sleep(10 * (essai + 1))
            err = e
    else:
        raise err
    par = {}
    for t, v in zip(d['time'], d['european_aqi']):
        if v is not None:
            par.setdefault((int(t[:4]), int(t[5:7])), []).append(v)
    mois = {}
    for m in range(1, 13):
        ans = {a: round(st.mean(par[(a, m)]), 1) for a in ANNEES if len(par.get((a, m), [])) >= 24 * 20}
        if ans:
            mois[str(m)] = {'moyenne': round(st.mean(ans.values()), 1), 'annees': {str(a): v for a, v in ans.items()}}
    return mois


def main():
    dest = list(csv.DictReader(open(ROOT / 'data' / 'destinations.csv', encoding='utf-8-sig')))
    out = json.loads(SORTIE.read_text(encoding='utf-8')) if (SORTIE.exists() and '--reprendre' in sys.argv) else {
        '_source': 'Open-Meteo Air Quality API (CAMS), indice européen EAQI horaire, moyennes mensuelles '
                   f'{ANNEES[0]}-{ANNEES[-1]}', '_url': API, 'destinations': {}}
    from concurrent.futures import ThreadPoolExecutor, as_completed
    reste = [r for r in dest if r['slug_fr'] not in out['destinations']]
    with ThreadPoolExecutor(max_workers=4) as ex:   # 4 requêtes à la fois : bien sous les limites d'Open-Meteo
        futurs = {ex.submit(chercher, r['lat'], r['lon']): r['slug_fr'] for r in reste}
        for i, f in enumerate(as_completed(futurs)):
            s = futurs[f]
            try:
                out['destinations'][s] = f.result()
            except Exception as e:  # noqa: BLE001
                print(f'{s} : échec ({e})', file=sys.stderr)
            if i % 25 == 0:
                SORTIE.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
                print(f'{len(out["destinations"])}/{len(dest)}', flush=True)
    SORTIE.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'Terminé : {len(out["destinations"])} destinations')


if __name__ == '__main__':
    main()

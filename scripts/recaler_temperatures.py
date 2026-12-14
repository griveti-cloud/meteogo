#!/usr/bin/env python3
"""Recale les températures ERA5 sur les normales de stations quand l'écart est net.

ERA5 représente une case d'environ 25 km : une ville côtière dont la case déborde
dans les terres (Sousse) ou une île dont la case contient du relief (La Réunion)
reçoit une température qui n'est pas celle du lieu. Pour chaque destination hors
montagne dont une station proche est connue (data/station_normals.json, validée par
coordonnées, à 30 km au plus), on compare la moyenne annuelle des maximales :
- ERA5 est en moyenne plus frais que les stations (écart médian du catalogue, environ
  -0,8 °C : maximum journalier d'un modèle et période différente). Ce biais commun ne
  change pas le classement et le MeteoScore M4 a été réglé sur l'échelle ERA5 : il est
  gardé. Seul l'écart PROPRE à la destination (écart moins l'écart médian) est corrigé ;
- écart propre de moins de 1,5 °C : rien ne change ;
- une station à 0 km est valable (bug corrigé le 14/12/2026 : « dist_km or 999 » l'écartait) ;
- 1,5 °C ou plus : maximales et minimales de chaque mois décalées de l'écart propre DE CE MOIS
  (station du mois − ERA5 du mois − écart médian) : la courbe saisonnière devient celle de la station
  (au Caire, ERA5 est trop chaud l'été mais juste l'hiver).
Les valeurs ERA5 d'origine sont conservées (colonnes tmax_era5, tmin_era5).

    python3 scripts/recaler_temperatures.py           # rapport
    python3 scripts/recaler_temperatures.py --apply   # écrit climate.csv (puis recompute_scores_m4 --apply)
"""
import csv
import json
import os
import statistics
import sys
from collections import defaultdict

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SEUIL, DIST_MAX = 1.5, 30
# Stations écartées : pas représentatives de la destination (décision de Gilles du 14/12/2026)
EXCLUES = {'elba': 'Monte Calamita, station de colline'}
# Distance maximale élargie quand le point de la destination tombe sur le relief et que la station de
# référence est le pôle touristique de l'île (décision de Gilles du 14/12/2026)
DIST_SPECIFIQUE = {'fidji': 70}   # Nadi (aéroport, Denarau), à 62 km du point au centre de Viti Levu (754 m)


def main():
    st = json.load(open(os.path.join(ROOT, 'data', 'station_normals.json')))
    dests = {r['slug_fr']: r for r in csv.DictReader(open(os.path.join(ROOT, 'data', 'destinations.csv'), encoding='utf-8-sig'))}
    path = os.path.join(ROOT, 'data', 'climate.csv')
    with open(path, encoding='utf-8') as fh:
        rd = csv.DictReader(fh)
        champs, rows = list(rd.fieldnames), list(rd)
    for c in ('tmax_era5', 'tmin_era5'):
        if c not in champs:
            champs.append(c)
    par = defaultdict(list)
    for r in rows:
        par[r['slug']].append(r)
    retenues = {}
    for s, ms in par.items():
        d, n = dests.get(s), st.get(s, {})
        if s in EXCLUES or not d or str(d.get('mountain')).lower() == 'true' or n.get('validation') != 'coord' \
                or n.get('dist_km') is None or n['dist_km'] > DIST_SPECIFIQUE.get(s, DIST_MAX) or len(n.get('high_c') or []) != 12 or None in n['high_c']:
            continue
        era5 = {int(r['mois_num']): float(r.get('tmax_era5') or r['tmax']) for r in ms}
        if len(era5) == 12:
            retenues[s] = statistics.mean(n['high_c'][m - 1] - era5[m] for m in range(1, 13))
    commun = statistics.median(retenues.values())
    print(f'Écart médian station − ERA5 sur {len(retenues)} destinations : {commun:+.2f} °C (gardé)')
    rapport = []
    for s, ms in par.items():
        d, n = dests.get(s), st.get(s, {})
        if s in EXCLUES or not d or str(d.get('mountain')).lower() == 'true' or n.get('validation') != 'coord' \
                or n.get('dist_km') is None or n['dist_km'] > DIST_SPECIFIQUE.get(s, DIST_MAX) or len(n.get('high_c') or []) != 12 or None in n['high_c']:
            continue
        if s not in retenues:
            continue
        decalage = retenues[s] - commun
        if abs(decalage) < SEUIL:
            continue
        rapport.append((round(decalage, 1), s, n.get('location', '')[:40], n.get('dist_km')))
        for r in ms:
            r['tmax_era5'] = r.get('tmax_era5') or r['tmax']
            r['tmin_era5'] = r.get('tmin_era5') or r['tmin']
            m = int(r['mois_num'])
            dm = n['high_c'][m - 1] - float(r['tmax_era5']) - commun
            r['tmax'] = str(round(float(r['tmax_era5']) + dm))
            r['tmin'] = str(min(round(float(r['tmin_era5']) + dm), int(r['tmax'])))
    rapport.sort()
    print(f'{len(rapport)} destination(s) recalée(s) (écart propre de {SEUIL} °C ou plus) :')
    for x in rapport:
        print(f'  {x[0]:+5.1f} °C  {x[1]:22s} {x[2]} ({x[3]} km)')
    if '--apply' in sys.argv:
        with open(path, 'w', encoding='utf-8', newline='') as fh:
            w = csv.DictWriter(fh, fieldnames=champs, lineterminator='\r\n')
            w.writeheader()
            w.writerows(rows)
        print('climate.csv mis à jour')


if __name__ == '__main__':
    main()

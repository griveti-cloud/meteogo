#!/usr/bin/env python3
"""Ajoute à climate.csv les destinations dont les moyennes ERA5 brutes sont dans data/brut_era5/.

Ensoleillement : l'ERA5 brut surestime le soleil (station / ERA5 ≈ 0,68 en médiane, contrôle du
13/12/2026). Correction ajustée sur les destinations dont le soleil vient d'une station
(data/brut_era5/soleil_reference.json + climate.csv, sun_source observed), validée par destination.
Jours de pluie : modèle des stations (data/rain_calibration.json). Note : MeteoScore M4.

    python3 scripts/integrer_nouvelles_destinations.py           # rapport (ajustement du soleil)
    python3 scripts/integrer_nouvelles_destinations.py --apply   # écrit climate.csv
"""
import csv
import glob
import json
import math
import os
import random
import statistics
import sys
from collections import defaultdict

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import scoring  # noqa: E402
from climat_nouvelles_destinations import MOIS, jours_de_pluie  # noqa: E402

BRUT = os.path.join(ROOT, 'data', 'brut_era5')


def traits(era5_s, jour_s, lat, trop):
    """Variables du modèle d'ensoleillement : part ERA5 du jour ensoleillée, latitude, tropiques."""
    fr = min(max(era5_s / max(jour_s, 1), 0.0), 1.0)
    return [1.0, fr, fr * fr, abs(lat) / 90, 1.0 if trop else 0.0, fr * (1.0 if trop else 0.0)]


def donnees_reference():
    dests = {r['slug_fr']: r for r in csv.DictReader(open(os.path.join(ROOT, 'data', 'destinations.csv'), encoding='utf-8-sig'))}
    ref = json.load(open(os.path.join(BRUT, 'soleil_reference.json')))
    st = defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(ROOT, 'data', 'climate.csv'), encoding='utf-8')):
        if r['sun_source'] == 'observed':
            st[r['slug']][int(r['mois_num'])] = float(r['sun_h'])
    X, y, g = [], [], []
    for s, v in ref.items():
        d = dests[s]
        trop = str(d.get('tropical')).lower() in ('true', '1')
        for m in range(12):
            jour = v['daylight_duration'][m]
            X.append(traits(v['sunshine_duration'][m], jour, float(d['lat']), trop))
            y.append(st[s][m + 1] * 3600 / max(jour, 1))     # part du jour ensoleillée, station
            g.append(s)
    return np.array(X), np.array(y), g, ref, st, dests


def ajuster(X, y):
    return np.linalg.lstsq(X, y, rcond=None)[0]


def validation(X, y, g, k=10):
    """Erreur en heures de soleil par jour, validation croisée par destination."""
    villes = sorted(set(g)); random.Random(1).shuffle(villes)
    plis = [set(villes[i::k]) for i in range(k)]
    err_m, err_b = [], []
    jours = None
    for p in plis:
        tr = [i for i, s in enumerate(g) if s not in p]; te = [i for i, s in enumerate(g) if s in p]
        b = ajuster(X[tr], y[tr])
        for i in te:
            err_m.append(abs(float(np.dot(b, X[i])) - y[i])); err_b.append(abs(X[i][1] - y[i]))
    return statistics.mean(err_m), statistics.mean(err_b)


def main():
    X, y, g, ref, st, dests = donnees_reference()
    jour_moy = 12.0
    em, eb = validation(X, y, g)
    beta = ajuster(X, y)
    print(f'Référence : {len(set(g))} destinations à station, {len(y)} mois')
    print(f'Erreur sur la part ensoleillée du jour : ERA5 brut {eb:.3f}, corrigé {em:.3f} '
          f'(soit ≈ {eb * jour_moy:.1f} h et {em * jour_moy:.1f} h par jour de 12 h)')
    fichiers = sorted(f for f in glob.glob(os.path.join(BRUT, '*.json')) if not f.endswith('soleil_reference.json'))
    path = os.path.join(ROOT, 'data', 'climate.csv')
    with open(path, encoding='utf-8') as fh:
        rd = csv.DictReader(fh)
        champs, rows = rd.fieldnames, list(rd)
    deja = {r['slug'] for r in rows}
    ajout = 0
    for f in fichiers:
        s = os.path.basename(f)[:-5]
        if s in deja or s not in dests:
            continue
        v, d = json.load(open(f)), dests[s]
        la = float(d['lat']); trop = str(d.get('tropical')).lower() in ('true', '1')
        ligne = []
        for m in range(12):
            jour = v['daylight_duration'][m]
            part = min(max(float(np.dot(beta, traits(v['sunshine_duration'][m], jour, la, trop))), 0.0), 1.0)
            sun = part * jour / 3600
            mm = v['precipitation_sum'][m]
            rain = jours_de_pluie(v['era5_jours_pluie_pct'][m], mm, la, trop)
            tx, tn, dew = v['temperature_2m_max'][m], v['temperature_2m_min'][m], v['dew_point_2m'][m]
            r = {k: '' for k in champs}
            r.update(slug=s, mois=MOIS[m], mois_num=str(m + 1), tmin=str(round(tn)), tmax=str(round(tx)),
                     rain_pct=str(round(rain)), precip_mm=f'{mm:.1f}', sun_h=f'{sun:.1f}', source='open-meteo-archive',
                     dew_point_mean=f'{dew:.1f}', sun_source='calibrated', rain_pct_era5=str(round(v['era5_jours_pluie_pct'][m])),
                     rain_source='calibrated')
            note = scoring.meteoscore_m4(float(r['tmax']), float(r['rain_pct']), float(r['sun_h']),
                                         float(r['precip_mm']), float(r['dew_point_mean']), None)
            r['score'], r['classe'] = f'{note:.1f}', scoring.classe_m4(note)
            ligne.append(r)
        print(f"{s:22s} " + ' '.join(f"{float(r['score']):4.1f}" for r in ligne) +
              f"   soleil {min(float(r['sun_h']) for r in ligne):.1f} à {max(float(r['sun_h']) for r in ligne):.1f} h")
        rows += ligne; ajout += 1
    if '--apply' in sys.argv:
        with open(path, 'w', encoding='utf-8', newline='') as fh:
            w = csv.DictWriter(fh, fieldnames=champs, lineterminator='\r\n')
            w.writeheader(); w.writerows(rows)
        json.dump({'variables': ['const', 'part ERA5', 'part ERA5²', 'abs_lat/90', 'tropical', 'part ERA5*tropical'],
                   'coefficients': [float(b) for b in beta], 'cv_erreur_part': em, 'era5_erreur_part': eb,
                   'n_destinations': len(set(g))},
                  open(os.path.join(ROOT, 'data', 'sun_calibration.json'), 'w'), indent=1)
        print(f'climate.csv : {ajout} destination(s) ajoutée(s)')


if __name__ == '__main__':
    main()

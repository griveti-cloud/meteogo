#!/usr/bin/env python3
"""Vraisemblance des données climatiques (audit GPT du 14/12/2026 ; défaut trouvé en vérifiant Tokyo).

Les contrôles de bornes (check_donnees.py) ne voient pas une valeur fausse mais possible.
Ce script fait deux choses :

1. Repérage (sans réseau) : destinations dont le point de rosée ou l'ensoleillement sort de
   l'ordinaire pour leur climat ou leurs voisines :
   - humidité relative moyenne (point de rosée / température moyenne) < 55 % hors climat aride (Köppen B),
     ou > 97 % ;
   - soleil moyen < 2,5 h par jour sous 60° de latitude, ou > 12 h ;
   - point de rosée à plus de 4 °C de toutes ses voisines du même type (côtière ou non), à 200 km au plus.
2. --era5 : pour chaque destination repérée (ou celles passées en argument), relit ERA5 2021-2025
   (Open-Meteo Archive : point de rosée moyen, durée d'ensoleillement et du jour) et compare :
   - point de rosée : écart moyen sur les 12 mois ;
   - soleil : valeur publiée contre ERA5 corrigé par le modèle d'ensoleillement des stations
     (scripts/integrer_nouvelles_destinations.py), écart moyen en heures par jour.
   Écrit data/vraisemblance.json (provenance, valeurs ERA5 mensuelles, verdict).

3. --controle (bloquant, dans les workflows de publication) : chaque destination repérée doit avoir
   une comparaison ERA5 dans data/vraisemblance.json, et sa valeur publiée doit rester dans les seuils,
   sauf exception justifiée (clé « exceptions », par exemple une station gardée contre ERA5).

Usage : python3 scripts/verifier_vraisemblance.py [--era5 | --controle] [slug …]
"""
import csv
import json
import math
import os
import statistics as st
import sys
import time
import urllib.request
from datetime import date

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from lib import koppen  # noqa: E402

SORTIE = os.path.join(ROOT, 'data', 'vraisemblance.json')
URL = ('https://archive-api.open-meteo.com/v1/archive?latitude={la}&longitude={lo}'
       '&start_date=2021-01-01&end_date=2025-12-31&timezone=auto'
       '&daily=dew_point_2m_mean,sunshine_duration,daylight_duration')
SEUIL_ROSEE, SEUIL_SOLEIL = 2.5, 1.5   # °C et h/jour d'écart moyen au-delà desquels la donnée est fausse


def es(x):
    return 6.112 * math.exp(17.62 * x / (243.12 + x))


def km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (float(a['lat']), float(a['lon']), float(b['lat']), float(b['lon'])))
    return 6371 * 2 * math.asin(math.sqrt(math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2))


def charger():
    D = {r['slug_fr']: r for r in csv.DictReader(open(os.path.join(ROOT, 'data', 'destinations.csv'), encoding='utf-8-sig'))}
    C = {}
    for r in csv.DictReader(open(os.path.join(ROOT, 'data', 'climate.csv'), encoding='utf-8')):
        C.setdefault(r['slug'], {})[int(r['mois_num'])] = r
    return D, C


def reperer(D, C):
    sus = {}
    for s, ms in C.items():
        d, mois = D[s], [ms[m] for m in range(1, 13)]
        k = koppen.classify(mois, d['lat'])[:1]
        h = st.mean(100 * es(float(x['dew_point_mean'])) / es((float(x['tmax']) + float(x['tmin'])) / 2) for x in mois)
        sol = st.mean(float(x['sun_h']) for x in mois)
        lat = abs(float(d['lat']))
        if k != 'B' and h < 55:
            sus.setdefault(s, []).append(f'humidité relative {h:.0f} % hors climat aride')
        if h > 97:
            sus.setdefault(s, []).append(f'humidité relative {h:.0f} %')
        if sol < 2.5 and lat < 60:
            sus.setdefault(s, []).append(f'soleil {sol:.1f} h/j')
        if sol > 12:
            sus.setdefault(s, []).append(f'soleil {sol:.1f} h/j')
    for s, ms in C.items():
        d = D[s]
        if d.get('mountain') == 'True':
            continue
        v = sorted((km(d, D[t]), t) for t in C if t != s and D[t].get('mountain') != 'True' and D[t].get('coastal') == d.get('coastal'))
        v = [t for x, t in v if x <= 200][:3]
        if len(v) < 2:
            continue
        ecs = [st.mean(float(C[s][m]['dew_point_mean']) - float(C[t][m]['dew_point_mean']) for m in range(1, 13)) for t in v]
        if all(e < -4 for e in ecs) or all(e > 4 for e in ecs):
            sus.setdefault(s, []).append(f'point de rosée à {st.mean(ecs):+.1f} °C de ses {len(ecs)} voisines')
    return sus


def modele_soleil():
    import integrer_nouvelles_destinations as I
    X, y, g, ref, stt, dests = I.donnees_reference()
    return I.ajuster(X, y), I.traits


def get(url):
    for essai in range(5):
        try:
            return json.load(urllib.request.urlopen(url, timeout=120))
        except Exception as e:  # noqa: BLE001
            print(f'    essai {essai + 1} : {e}', file=sys.stderr)
            time.sleep(20 * (essai + 1))
    return None


def era5(D, C, slugs):
    import numpy as np
    beta, traits = modele_soleil()
    out = json.load(open(SORTIE)) if os.path.exists(SORTIE) else {}
    out['_doc'] = ('Contrôle de vraisemblance : ERA5 2021-2025 (Open-Meteo Archive) contre climate.csv. '
                   f'Donnée jugée fausse au-delà de {SEUIL_ROSEE} °C (point de rosée) ou {SEUIL_SOLEIL} h/j (soleil) '
                   "d'écart moyen.")
    out.setdefault('destinations', {})
    for i, s in enumerate(slugs):
        d = D[s]
        j = get(URL.format(la=d['lat'], lo=d['lon']))
        if not j:
            print(f'  {s} : ERA5 injoignable')
            continue
        par = {m: {'dew': [], 'sun': [], 'jour': []} for m in range(1, 13)}
        for t, dw, su, dl in zip(j['daily']['time'], j['daily']['dew_point_2m_mean'], j['daily']['sunshine_duration'], j['daily']['daylight_duration']):
            m = int(t[5:7])
            if dw is not None:
                par[m]['dew'].append(dw)
            if su is not None and dl is not None:
                par[m]['sun'].append(su)
                par[m]['jour'].append(dl)
        trop = str(d.get('tropical')).lower() in ('true', '1')
        dew = {m: round(st.mean(par[m]['dew']), 1) for m in range(1, 13)}
        sol = {}
        for m in range(1, 13):
            jour = st.mean(par[m]['jour'])
            part = min(max(float(np.dot(beta, traits(st.mean(par[m]['sun']), jour, float(d['lat']), trop))), 0.0), 1.0)
            sol[m] = round(part * jour / 3600, 1)
        e_dew = st.mean(float(C[s][m]['dew_point_mean']) - dew[m] for m in range(1, 13))
        e_sol = st.mean(float(C[s][m]['sun_h']) - sol[m] for m in range(1, 13))
        out['destinations'][s] = {
            'releve': date.today().isoformat(), 'periode': '2021-2025',
            'rosee_era5': dew, 'soleil_era5_corrige': sol,
            'ecart_rosee': round(e_dew, 1), 'ecart_soleil': round(e_sol, 1),
            'rosee_fausse': abs(e_dew) > SEUIL_ROSEE, 'soleil_faux': abs(e_sol) > SEUIL_SOLEIL}
        print(f'  {i + 1}/{len(slugs)} {s:22} rosée {e_dew:+5.1f} °C   soleil {e_sol:+5.1f} h/j'
              + ('   ← rosée fausse' if abs(e_dew) > SEUIL_ROSEE else '') + ('   ← soleil faux' if abs(e_sol) > SEUIL_SOLEIL else ''))
        json.dump(out, open(SORTIE, 'w'), ensure_ascii=False, indent=1)
        time.sleep(6)
    return out


def controle(D, C, sus):
    j = json.load(open(SORTIE)) if os.path.exists(SORTIE) else {}
    ref, exc = j.get('destinations', {}), j.get('exceptions', {})
    erreurs = []
    for s in sorted(sus):
        if s in exc:
            continue
        e = ref.get(s)
        if not e:
            erreurs.append(f'{s} : à vérifier contre ERA5 ({" ; ".join(sus[s])}) : python3 scripts/verifier_vraisemblance.py --era5 {s}')
            continue
        dr = st.mean(float(C[s][m]['dew_point_mean']) - e['rosee_era5'][str(m)] for m in range(1, 13))
        ds = st.mean(float(C[s][m]['sun_h']) - e['soleil_era5_corrige'][str(m)] for m in range(1, 13))
        if abs(dr) > SEUIL_ROSEE:
            erreurs.append(f'{s} : point de rosée à {dr:+.1f} °C d’ERA5')
        if abs(ds) > SEUIL_SOLEIL:
            erreurs.append(f'{s} : soleil à {ds:+.1f} h/j d’ERA5 corrigé')
    if erreurs:
        print('❌ Vraisemblance des données :')
        for e in erreurs:
            print('   ' + e)
        sys.exit(1)
    print(f'Vraisemblance : {len(sus)} destinations hors de l’ordinaire, toutes confirmées par ERA5 ou justifiées.')


def main():
    D, C = charger()
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    sus = reperer(D, C)
    if '--controle' in sys.argv:
        return controle(D, C, sus)
    if '--era5' not in sys.argv:
        for s, w in sorted(sus.items()):
            print(f'{s:22} {" ; ".join(w)}')
        print(f'{len(sus)} destinations à vérifier (lancer avec --era5)')
        return
    era5(D, C, args or sorted(sus))


if __name__ == '__main__':
    main()

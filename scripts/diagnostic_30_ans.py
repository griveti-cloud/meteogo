#!/usr/bin/env python3
"""Diagnostic « 10 ans ou 30 ans » (décision de Gilles du 15/12/2026). Ne modifie aucune donnée du site.

Question : la moyenne 2016-2025 du site est-elle le meilleur estimateur du climat actuel, ou faut-il
exploiter une période plus longue (tendance sur 30 ans, moyenne plus longue) ?

Source : NASA POWER (réanalyse MERRA-2), même point que chaque destination, 1981-2025, quotidien :
T2M_MAX (maximale) et PRECTOTCORR (pluie). Une seule source pour les deux périodes : on compare des
estimateurs entre eux, pas des niveaux absolus (MERRA-2 a sa propre maille et ses biais).

Deux mesures :
1. Prévision a posteriori (méthode des « normales optimales » de la NOAA) : pour chaque année Y de 2011
   à 2025, on prévoit la valeur de Y avec les années précédentes seulement, de plusieurs façons
   (moyenne des 10, 15, 20, 30 dernières années ; tendance linéaire sur 30 ans prolongée jusqu'à Y), et
   on mesure l'erreur. L'estimateur qui se trompe le moins est le meilleur « climat actuel ».
2. Écart, pour 2025, entre la moyenne 2016-2025 (le site) et la tendance 1996-2025 lue en 2025.

Grandeurs : maximale moyenne du mois (°C), pluie du mois (mm), part des jours avec au moins 1 mm (%).

    python3 scripts/diagnostic_30_ans.py --collecter   # NASA POWER -> docs/diagnostic-30-ans/power_mensuel.json.gz
    python3 scripts/diagnostic_30_ans.py               # analyse -> docs/diagnostic-30-ans/resultats.json
"""
import csv
import gzip
import json
import math
import statistics as st
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOSSIER = ROOT / 'docs' / 'diagnostic-30-ans'
BRUT = DOSSIER / 'power_mensuel.json.gz'
RESULTATS = DOSSIER / 'resultats.json'
DEBUT, FIN = date(1981, 1, 1), date(2025, 12, 31)
API = 'https://power.larc.nasa.gov/api/temporal/daily/point'


def chercher(lat, lon):
    u = (f'{API}?parameters=T2M_MAX,PRECTOTCORR&community=RE&longitude={lon}&latitude={lat}'
         f'&start={DEBUT:%Y%m%d}&end={FIN:%Y%m%d}&format=JSON')
    err = None
    for essai in range(5):
        try:
            d = json.loads(urllib.request.urlopen(u, timeout=180).read())['properties']['parameter']
            break
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(20 * (essai + 1))
    else:
        raise err
    mois = {}
    j = DEBUT
    while j <= FIN:
        k = f'{j:%Y%m%d}'
        t, p = d['T2M_MAX'].get(k), d['PRECTOTCORR'].get(k)
        m = mois.setdefault(f'{j.year}-{j.month:02d}', [0.0, 0, 0.0, 0, 0])   # somme T, n T, pluie, jours >= 1 mm, n P
        if t is not None and t > -900:
            m[0] += t
            m[1] += 1
        if p is not None and p > -900:
            m[2] += p
            m[3] += p >= 1.0
            m[4] += 1
        j += timedelta(days=1)
    return {k: [round(v[0] / v[1], 2) if v[1] else None, round(v[2], 1) if v[4] >= 25 else None,
                round(100 * v[3] / v[4], 1) if v[4] >= 25 else None] for k, v in mois.items()}


def collecter():
    DOSSIER.mkdir(parents=True, exist_ok=True)
    dest = list(csv.DictReader(open(ROOT / 'data' / 'destinations.csv', encoding='utf-8-sig')))
    out = json.loads(gzip.open(BRUT, 'rt', encoding='utf-8').read()) if BRUT.exists() else {}
    reste = [r for r in dest if r['slug_fr'] not in out]
    print(f'{len(reste)} destinations à collecter', flush=True)
    with ThreadPoolExecutor(max_workers=3) as ex:
        fut = {ex.submit(chercher, r['lat'], r['lon']): r['slug_fr'] for r in reste}
        for i, f in enumerate(as_completed(fut)):
            try:
                out[fut[f]] = f.result()
            except Exception as e:  # noqa: BLE001
                print(fut[f], 'échec', e, file=sys.stderr)
            if i % 25 == 0 or i == len(reste) - 1:
                with gzip.open(BRUT, 'wt', encoding='utf-8') as g:
                    json.dump(out, g, separators=(',', ':'))
                print(f'{len(out)}/{len(dest)}', flush=True)


# ── Analyse ───────────────────────────────────────────────────────────────

def droite(xs, ys):
    mx, my = st.mean(xs), st.mean(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx if sxx else 0.0
    return my - b * mx, b


def estimateurs(serie, y):
    """Prévisions de l'année y à partir des années < y. serie : {année: valeur}."""
    passe = {a: v for a, v in serie.items() if a < y and v is not None}
    out = {}
    for n in (10, 15, 20, 30):
        v = [passe[a] for a in range(y - n, y) if a in passe]
        if len(v) >= n * 0.8:
            out[f'moyenne {n} ans'] = st.mean(v)
    a30 = [a for a in range(y - 30, y) if a in passe]
    if len(a30) >= 24:
        a0, b = droite(a30, [passe[a] for a in a30])
        out['tendance 30 ans'] = a0 + b * y
        # tendance « prudente » : moitié de la pente (les tendances prolongées surestiment souvent)
        m = st.mean(passe[a] for a in a30)
        out['tendance 30 ans, pente / 2'] = m + 0.5 * b * (y - st.mean(a30))
    return out


GRANDEURS = (('tmax', 0, '°C'), ('pluie', 1, 'mm'), ('jours_pluie', 2, '%'))


def analyser():
    brut = json.loads(gzip.open(BRUT, 'rt', encoding='utf-8').read())
    dest = {r['slug_fr']: r for r in csv.DictReader(open(ROOT / 'data' / 'destinations.csv', encoding='utf-8-sig'))}
    res = {'_source': 'NASA POWER (MERRA-2), 1981-2025, quotidien ; scripts/diagnostic_30_ans.py',
           'destinations': len(brut), 'prevision_a_posteriori': {}, 'ecart_site_tendance_2025': {}}
    for nom, i, unite in GRANDEURS:
        erreurs = {}
        ecarts, ecarts_rel, bruit10, pentes = [], [], [], []
        par_dest = {}
        for s, mois in brut.items():
            for m in range(1, 13):
                serie = {a: mois.get(f'{a}-{m:02d}', [None] * 3)[i] for a in range(1981, 2026)}
                for y in range(2011, 2026):
                    if serie.get(y) is None:
                        continue
                    for k, v in estimateurs(serie, y).items():
                        erreurs.setdefault(k, []).append(abs(v - serie[y]))
                # 2025 : moyenne 2016-2025 contre tendance 1996-2025 lue en 2025
                a30 = [a for a in range(1996, 2026) if serie.get(a) is not None]
                if len(a30) >= 27:
                    a0, b = droite(a30, [serie[a] for a in a30])
                    t25 = a0 + b * 2025
                    m10 = st.mean(serie[a] for a in range(2016, 2026) if serie.get(a) is not None)
                    sd = st.stdev([serie[a] for a in a30])
                    ecarts.append(m10 - t25)
                    pentes.append(b * 10)
                    bruit10.append(sd / math.sqrt(10))
                    if nom != 'tmax' and t25 > 0.5:
                        ecarts_rel.append((m10 - t25) / t25 * 100)
                    par_dest.setdefault(s, []).append(abs(m10 - t25))
        res['prevision_a_posteriori'][nom] = {k: {'erreur_moyenne': round(st.mean(v), 2), 'n': len(v)}
                                             for k, v in sorted(erreurs.items(), key=lambda kv: st.mean(kv[1]))}
        q = sorted(abs(x) for x in ecarts)
        pire = sorted(((st.mean(v), s) for s, v in par_dest.items()), reverse=True)[:10]
        res['ecart_site_tendance_2025'][nom] = {
            'unite': unite,
            'ecart_absolu_median': round(q[len(q) // 2], 2), 'ecart_absolu_p90': round(q[int(len(q) * 0.9)], 2),
            'ecart_relatif_median_pct': round(sorted(abs(x) for x in ecarts_rel)[len(ecarts_rel) // 2], 1) if ecarts_rel else None,
            'tendance_mediane_par_decennie': round(st.median(pentes), 2),
            'bruit_median_moyenne_10_ans': round(st.median(bruit10), 2),
            'destinations_les_plus_ecartees': [(s, round(v, 2)) for v, s in pire],
        }
    RESULTATS.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
    for nom in res['prevision_a_posteriori']:
        print(f'\n{nom} : erreur moyenne de prévision de l’année suivante (2011-2025)')
        for k, v in res['prevision_a_posteriori'][nom].items():
            print(f'   {k:30s} {v["erreur_moyenne"]}')
        print('   ', res['ecart_site_tendance_2025'][nom])


if __name__ == '__main__':
    collecter() if '--collecter' in sys.argv else analyser()

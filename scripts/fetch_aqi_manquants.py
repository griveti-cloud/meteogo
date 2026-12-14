#!/usr/bin/env python3
"""Qualité de l'air des destinations qui n'en ont pas (audit GPT du 14/12/2026, lot 3).

Même source et même définition que les 697 destinations déjà renseignées (fetch_aqi.py) :
  Open-Meteo Air Quality API (modèle CAMS de Copernicus), indice européen (EAQI, 0 à 100+),
  valeurs horaires de l'année 2024, moyenne par mois.
La comparabilité tient donc à l'identité de la source, de l'indice et de l'année.

Écrit :
  data/aqi_complement.json : provenance et valeurs brutes (nombre d'heures valides par mois)
  data/climate.csv          : colonne aqi_mean des destinations concernées (fins de ligne CRLF gardées)
Puis lancer : python3 scripts/recompute_scores_m4.py --apply

Usage : python3 scripts/fetch_aqi_manquants.py [--dry]
"""
import csv
import io
import json
import sys
import time
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLIMAT = ROOT / 'data' / 'climate.csv'
SORTIE = ROOT / 'data' / 'aqi_complement.json'
BASE = 'https://air-quality-api.open-meteo.com/v1/air-quality'
ANNEE = '2024'


def lire(lat, lon):
    url = (f'{BASE}?latitude={lat}&longitude={lon}&start_date={ANNEE}-01-01&end_date={ANNEE}-12-31'
           f'&hourly=european_aqi&timezone=auto')
    for essai in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return json.loads(r.read())
        except Exception as e:  # noqa: BLE001
            print(f'  essai {essai + 1} : {e}', file=sys.stderr)
            time.sleep(10 * (essai + 1))
    return None


def main():
    texte = CLIMAT.read_text(encoding='utf-8')
    rows = list(csv.DictReader(io.StringIO(texte)))
    champs = list(rows[0].keys())
    manquants = sorted({r['slug'] for r in rows if not r['aqi_mean'].strip()})
    coords = {r['slug_fr']: (r['lat'], r['lon']) for r in csv.DictReader(open(ROOT / 'data' / 'destinations.csv', encoding='utf-8-sig'))}
    print(f'{len(manquants)} destinations sans qualité de l’air')
    out = json.loads(SORTIE.read_text(encoding='utf-8')) if SORTIE.exists() else {}
    out.setdefault('_source', 'Open-Meteo Air Quality API (CAMS), indice européen EAQI, horaire 2024, moyenne mensuelle')
    out.setdefault('_url', BASE)
    out.setdefault('destinations', {})
    for i, s in enumerate(manquants):
        if s in out['destinations']:
            continue
        lat, lon = coords[s]
        d = lire(lat, lon)
        if not d:
            print(f'  {s} : échec')
            continue
        par_mois = {}
        for t, v in zip(d['hourly']['time'], d['hourly']['european_aqi']):
            if v is not None:
                par_mois.setdefault(int(t[5:7]), []).append(v)
        out['destinations'][s] = {
            'lat': lat, 'lon': lon, 'grille': [d.get('latitude'), d.get('longitude')],
            'mois': {m: {'moyenne': round(sum(v) / len(v)), 'heures': len(v)} for m, v in sorted(par_mois.items())},
        }
        print(f'  {i + 1}/{len(manquants)} {s} : {[out["destinations"][s]["mois"][m]["moyenne"] for m in sorted(par_mois)]}')
        time.sleep(1)
        if (i + 1) % 10 == 0:
            SORTIE.write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    out['_releve'] = date.today().isoformat()
    SORTIE.write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    if '--dry' in sys.argv:
        return
    n = 0
    for r in rows:
        e = out['destinations'].get(r['slug'])
        if e and not r['aqi_mean'].strip():
            m = e['mois'].get(int(r['mois_num'])) or e['mois'].get(str(int(r['mois_num'])))
            # au moins 20 jours d'heures valides dans le mois, sinon la case reste vide
            if m and m['heures'] >= 480:
                r['aqi_mean'] = str(m['moyenne'])
                n += 1
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=champs, lineterminator='\r\n')
    w.writeheader()
    w.writerows(rows)
    CLIMAT.write_text(buf.getvalue(), encoding='utf-8', newline='')
    print(f'{n} mois renseignés dans climate.csv')


if __name__ == '__main__':
    main()

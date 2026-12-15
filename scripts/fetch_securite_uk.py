#!/usr/bin/env python3
"""Conseils aux voyageurs du ministère britannique des Affaires étrangères (FCDO), via l'API de contenu
gov.uk (licence Open Government Licence v3.0). Écrit data/securite_uk.json.

Pour chaque pays : details.alert_status, la liste des avertissements en vigueur :
  avoid_all_travel_to_whole_country, avoid_all_but_essential_travel_to_whole_country,
  avoid_all_travel_to_parts, avoid_all_but_essential_travel_to_parts ; vide = aucun avertissement.
Correspondance adresse -> codes ISO2 : data/fcdo_pays.json. Lancé chaque jour par .github/workflows/securite.yml.
"""
import datetime as dt
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = 'https://www.gov.uk/api/content/foreign-travel-advice'
UA = {'User-Agent': 'MeteoGo/1.0 (+https://meteogo.fr)', 'Accept': 'application/json'}


def lire(url):
    for essai in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.load(r)
        except Exception:
            if essai == 2:
                raise
            time.sleep(3)


def main():
    table = json.loads((ROOT / 'data' / 'fcdo_pays.json').read_text(encoding='utf-8'))['pays']
    index = lire(API)
    slugs = [c['details']['country']['slug'] for c in index['links']['children']]
    inconnus = sorted(set(slugs) - set(table))
    pays, echecs = {}, []
    for s in slugs:
        if s not in table:
            continue
        try:
            d = lire(f'{API}/{s}')
        except Exception:
            echecs.append(s)
            continue
        for cc in table[s]:
            pays[cc] = {'fiche': s, 'nom': d['details']['country']['name'],
                        'alertes': sorted(d['details'].get('alert_status') or []),
                        'maj': (d.get('public_updated_at') or '')[:10]}
        time.sleep(0.2)
    if len(pays) < 200:
        sys.exit(f'Seulement {len(pays)} pays lus ({len(echecs)} échecs) : fichier non écrit')
    out = {'_source': 'Foreign, Commonwealth & Development Office (gov.uk), Open Government Licence v3.0',
           '_genere': dt.date.today().isoformat(), 'pays': dict(sorted(pays.items()))}
    p = ROOT / 'data' / 'securite_uk.json'
    ancien = json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}
    if ancien.get('pays') == out['pays']:
        out['_genere'] = ancien.get('_genere', out['_genere'])   # rien n'a changé : pas de commit inutile
    p.write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'FCDO : {len(pays)} pays, {len(echecs)} échec(s) {echecs[:5]}'
          + (f' ; fiches absentes de data/fcdo_pays.json : {inconnus}' if inconnus else ''))


if __name__ == '__main__':
    main()

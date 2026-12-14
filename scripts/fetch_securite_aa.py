#!/usr/bin/env python3
"""Avertissements de voyage du ministère allemand des Affaires étrangères (Auswärtiges Amt).

Source officielle ouverte : https://www.auswaertiges-amt.de/opendata/travelwarning
Conditions de reprise de l'Auswärtiges Amt : information reprise en entier, tenue à jour par
l'interface et clairement attribuée au ministère allemand.

Écrit data/securite_aa.json : un niveau par code pays ISO2.
  1 = aucun avertissement de voyage
  2 = avertissement pour certaines zones (Teilreisewarnung)
  4 = avertissement pour tout le pays (Reisewarnung)
Les drapeaux « situation* » (créés pendant la COVID-19) sont traités comme les deux autres.

Si la réponse paraît incomplète (moins de 150 pays), le fichier n'est pas modifié et le script
échoue : mieux vaut un fichier daté qu'un fichier vide.

Usage : python3 scripts/fetch_securite_aa.py [--depuis fichier.json]
  --depuis : lit une réponse déjà téléchargée (le site de l'Auswärtiges Amt filtre parfois
             les robots) au lieu d'interroger l'adresse.
"""
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'data' / 'securite_aa.json'
URL = 'https://www.auswaertiges-amt.de/opendata/travelwarning'
HEADERS = {'Accept': 'application/json', 'User-Agent': 'MeteoGo/1.0 (avertissements de voyage)'}


def lire():
    err = None
    for essai in range(4):
        try:
            req = urllib.request.Request(URL, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode('utf-8'))
        except Exception as e:  # noqa: BLE001
            err = e
            body = ''
            if hasattr(e, 'read'):
                try:
                    body = e.read()[:300].decode('utf-8', 'replace')
                except Exception:  # noqa: BLE001
                    pass
            print(f'  essai {essai + 1} : {e} {body}', file=sys.stderr)
            time.sleep(5 * (essai + 1))
    raise SystemExit(f'Auswärtiges Amt injoignable : {err}')


def niveau(v):
    if v.get('warning') or v.get('situationWarning'):
        return 4
    if v.get('partialWarning') or v.get('situationPartWarning'):
        return 2
    return 1


def main():
    if '--depuis' in sys.argv:
        data = json.loads(Path(sys.argv[sys.argv.index('--depuis') + 1]).read_text(encoding='utf-8'))
    else:
        data = lire()
    resp = data.get('response') or {}
    pays = {}
    for ident, v in resp.items():
        if not isinstance(v, dict) or not v.get('countryCode'):
            continue
        cc = v['countryCode'].upper()
        maj = v.get('lastModified')
        pays[cc] = {
            'niveau': niveau(v),
            'id': ident,
            'nom_de': v.get('countryName', ''),
            'maj': datetime.fromtimestamp(maj, timezone.utc).strftime('%Y-%m-%d') if maj else '',
        }
    if len(pays) < 150:
        raise SystemExit(f'Réponse incomplète ({len(pays)} pays) : fichier non modifié')
    sortie = {
        '_source': 'Auswärtiges Amt (ministère allemand des Affaires étrangères), données ouvertes',
        '_url': URL,
        '_recupere': datetime.now(timezone.utc).strftime('%Y-%m-%d'),
        '_derniere_modification': max((p['maj'] for p in pays.values()), default=''),
        'pays': dict(sorted(pays.items())),
    }
    ancien = json.loads(OUT.read_text(encoding='utf-8')) if OUT.exists() else {}
    if ancien.get('pays') == sortie['pays']:
        print(f'{len(pays)} pays, aucun changement')
        return
    OUT.write_text(json.dumps(sortie, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    n = {k: sum(1 for p in pays.values() if p['niveau'] == k) for k in (1, 2, 4)}
    print(f'{len(pays)} pays : {n[4]} avertissement total, {n[2]} partiel, {n[1]} aucun')


if __name__ == '__main__':
    main()

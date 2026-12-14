#!/usr/bin/env python3
"""Conseils et avertissements aux voyageurs du gouvernement du Canada (Affaires mondiales Canada).

Source officielle ouverte (licence du gouvernement ouvert du Canada) :
  https://data.international.gc.ca/travel-voyage/index-alpha-fra.json
Choix de Gilles du 14/12/2026 : le site du ministère allemand filtre désormais les robots, la
mise à jour automatique y était impossible.

Écrit data/securite_ca.json : un état par code pays ISO2, avec le texte officiel français.
  0 = Prendre des mesures de sécurité normales
  1 = Faire preuve d'une grande prudence
  2 = Éviter tout voyage non essentiel
  3 = Éviter tout voyage
« regional » : le pays a en plus des avertissements régionaux (zones plus sévères).

Si la réponse paraît incomplète (moins de 200 pays), le fichier n'est pas modifié et le script
échoue : mieux vaut un fichier daté qu'un fichier vide.

Usage : python3 scripts/fetch_securite_ca.py
"""
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'data' / 'securite_ca.json'
URL = 'https://data.international.gc.ca/travel-voyage/index-alpha-fra.json'
HEADERS = {'Accept': 'application/json', 'User-Agent': 'MeteoGo/1.0 (conseils aux voyageurs)'}


def lire():
    err = None
    for essai in range(4):
        try:
            req = urllib.request.Request(URL, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode('utf-8-sig'))
        except Exception as e:  # noqa: BLE001
            err = e
            print(f'  essai {essai + 1} : {e}', file=sys.stderr)
            time.sleep(5 * (essai + 1))
    raise SystemExit(f'Affaires mondiales Canada injoignable : {err}')


def main():
    data = lire()
    pays = {}
    for cc, v in (data.get('data') or {}).items():
        if not isinstance(v, dict) or v.get('advisory-state') is None:
            continue
        fr = v.get('fra') or {}
        pays[cc.upper()] = {
            'etat': int(v['advisory-state']),
            'regional': bool(v.get('has-regional-advisory')),
            'texte': fr.get('advisory-text', ''),
            'nom': fr.get('name', ''),
            'maj': ((v.get('date-published') or {}).get('date') or '')[:10],
        }
    if len(pays) < 200:
        raise SystemExit(f'Réponse incomplète ({len(pays)} pays) : fichier non modifié')
    genere = ((data.get('metadata') or {}).get('generated') or {}).get('date', '')[:10]
    sortie = {
        '_source': 'Gouvernement du Canada, Conseils et avertissements aux voyageurs (données ouvertes)',
        '_url': URL,
        '_genere': genere,
        '_derniere_modification': max((p['maj'] for p in pays.values()), default=''),
        'pays': dict(sorted(pays.items())),
    }
    ancien = json.loads(OUT.read_text(encoding='utf-8')) if OUT.exists() else {}
    if ancien.get('pays') == sortie['pays'] and ancien.get('_genere') == genere:
        print(f'{len(pays)} pays, aucun changement')
        return
    OUT.write_text(json.dumps(sortie, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    n = {k: sum(1 for p in pays.values() if p['etat'] == k) for k in range(4)}
    print(f'{len(pays)} pays (fichier du {genere}) : {n}')


if __name__ == '__main__':
    main()

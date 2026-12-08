#!/usr/bin/env python3
"""Liste des destinations classées sans historique quotidien (data/weekly).

Écrit data/historique_cibles.json, lu par scripts/fetch_weekly_history.py
(MeteoGo, 8/12/2026 : couvrir les 686 destinations du moteur, pas seulement
les 224 à forte demande héritées de bestdateweather). Ordre : les
destinations les plus souvent dans le top 50 d'un mois d'abord, pour que les
classements les plus vus aient leurs cases en premier.

Usage : python3 scripts/cibles_historique.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from generate_piliers import load_climate, load_country_info, load_destinations  # noqa: E402
from lib import date_engine as E  # noqa: E402


def main():
    ds = E.build_dataset(load_destinations(), load_climate(), load_country_info())
    vus = {}
    for mi in range(12):
        for rang, x in enumerate(E.compute_view(ds, E.default_state(mi, 'fr'), 'fr')['rows'][:50]):
            vus[x['d']['s']] = vus.get(x['d']['s'], 0) + 50 - rang
    manquants = [d['s'] for d in ds if not (ROOT / 'data' / 'weekly' / f"{d['s']}.json").exists()]
    manquants.sort(key=lambda s: -vus.get(s, 0))
    out = ROOT / 'data' / 'historique_cibles.json'
    json.dump(manquants, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(f'{len(manquants)} destination(s) sans historique quotidien sur {len(ds)} → {out.relative_to(ROOT)}')


if __name__ == '__main__':
    main()

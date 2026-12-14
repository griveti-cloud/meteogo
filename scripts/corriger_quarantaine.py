#!/usr/bin/env python3
"""Lève la quarantaine des précipitations d'une destination (audit GPT du 14/12/2026, lot 3).

Recalcule precip_mm (mm par jour, moyenne du mois) à partir des précipitations quotidiennes
2016-2025 de data/weekly/<slug>.json (clé precip_daily, Open-Meteo Archive, même source que les
autres destinations), comme pour Loreto et Palm Springs le 13/12/2026. Contrôles avant écriture :
3 650 jours au moins, aucun mois sans données, intensité par jour de pluie < 60 mm.

Écrit data/climate.csv (fins de ligne CRLF gardées) et data/quarantaine.json (destination retirée
de la liste, provenance ajoutée à « corrigees »). Lancer ensuite scripts/recompute_scores_m4.py --apply.

Usage : python3 scripts/corriger_quarantaine.py slug [slug…] [--dry]
"""
import csv
import io
import json
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLIMAT = ROOT / 'data' / 'climate.csv'
QUAR = ROOT / 'data' / 'quarantaine.json'


def moyennes(slug):
    w = json.loads((ROOT / 'data' / 'weekly' / f'{slug}.json').read_text(encoding='utf-8'))
    p = w['precip_daily']
    d0 = date.fromisoformat(p['start'])
    som, n = [0.0] * 13, [0] * 13
    for i, v in enumerate(p['values']):
        if v is None:
            continue
        m = (d0 + timedelta(days=i)).month
        som[m] += v
        n[m] += 1
    if sum(n) < 3650 or min(n[1:]) < 280:
        raise SystemExit(f'{slug} : historique incomplet ({sum(n)} jours)')
    return {m: round(som[m] / n[m], 1) for m in range(1, 13)}, sum(n)


def main():
    slugs = [a for a in sys.argv[1:] if not a.startswith('--')]
    texte = CLIMAT.read_text(encoding='utf-8')
    rows = list(csv.DictReader(io.StringIO(texte)))
    champs = list(rows[0].keys())
    q = json.loads(QUAR.read_text(encoding='utf-8'))
    for s in slugs:
        moy, jours = moyennes(s)
        avant = {int(r['mois_num']): r['precip_mm'] for r in rows if r['slug'] == s}
        for r in rows:
            if r['slug'] == s:
                m = int(r['mois_num'])
                inten = moy[m] / max(0.01, float(r['rain_pct']) / 100)
                if inten >= 60:
                    raise SystemExit(f'{s} mois {m} : {inten:.0f} mm par jour de pluie, invraisemblable')
                r['precip_mm'] = f'{moy[m]:.1f}'
        print(f'{s} : {jours} jours ; avant {[avant[m] for m in range(1, 13)]} ; après {[moy[m] for m in range(1, 13)]}')
        if s in q['precipitations']:
            q['precipitations'].remove(s)
        q['corrigees'][s] = (f'precip_mm recalculé en mm par jour depuis data/weekly/{s}.json '
                             f'(precip_daily 2016-2025, {jours} jours) le {date.today().isoformat()} ; '
                             f'valeurs stockées auparavant : {", ".join(avant[m] for m in range(1, 13))}')
    if '--dry' in sys.argv:
        return
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=champs, lineterminator='\r\n')
    w.writeheader()
    w.writerows(rows)
    CLIMAT.write_text(buf.getvalue(), encoding='utf-8', newline='')
    QUAR.write_text(json.dumps(q, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()

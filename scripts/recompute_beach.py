#!/usr/bin/env python3
"""Note plage : contrôle de reproductibilité et recalcul (décision de Gilles du 14/12/2026).

Formule : round(raw_beach_score(tmax, rain_pct, sun_h, sea_temp, hauteur des vagues, precip_mm) × 10, 1),
la quantité de pluie étant ignorée pour les destinations en quarantaine (même règle que recompute_scores_m4),
vagues comprises quand wave_height_mean est renseignée : c'est la variante la plus proche des valeurs
publiées jusqu'ici (écart moyen 0,23 contre 0,70 sans les vagues ; scripts/fetch_sea_temps_mass.py,
qui ne passe pas les vagues, n'était donc plus l'auteur des valeurs en ligne).
La qualification du 14/12 a montré que 3 436 des 4 020 valeurs ne correspondaient plus aux
données actuelles (calculées avant les recalages du soleil et des températures).

Sans option : vérifie (code 1 si une note plage ne se recalcule pas à l'identique).
--apply      : réécrit beach_score (fins de ligne CRLF gardées).
"""
import csv
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scoring import arrondi_dixieme, raw_beach_score  # noqa: E402

CLIMAT = ROOT / 'data' / 'climate.csv'
QUARANTAINE = set(json.loads((ROOT / 'data' / 'quarantaine.json').read_text(encoding='utf-8'))['precipitations'])


def attendu(r):
    if not r['sea_temp'].strip():
        return ''
    vagues = float(r['wave_height_mean']) if r.get('wave_height_mean', '').strip() else None
    mm = None if (r['slug'] in QUARANTAINE or not r.get('precip_mm', '').strip()) else float(r['precip_mm'])
    return str(arrondi_dixieme(raw_beach_score(float(r['tmax']), float(r['rain_pct']), float(r['sun_h']),
                                               float(r['sea_temp']), vagues, mm) * 10))


def main():
    texte = CLIMAT.read_text(encoding='utf-8')
    rows = list(csv.DictReader(io.StringIO(texte)))
    faux = [(r['slug'], r['mois_num'], r['beach_score'], attendu(r)) for r in rows
            if r['beach_score'].strip() != attendu(r) and not (r['beach_score'].strip() and attendu(r)
                                                                and abs(float(r['beach_score']) - float(attendu(r))) < 1e-9)]
    if '--apply' in sys.argv:
        for r in rows:
            r['beach_score'] = attendu(r)
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=list(rows[0].keys()), lineterminator='\r\n')
        w.writeheader()
        w.writerows(rows)
        CLIMAT.write_text(buf.getvalue(), encoding='utf-8', newline='')
        print(f'climate.csv : {len(faux)} notes plage mises à jour.')
        return
    if faux:
        print(f'❌ Note plage : {len(faux)} valeurs ne se recalculent pas à l’identique, par exemple {faux[:3]}.')
        print('   Lancer : python3 scripts/recompute_beach.py --apply')
        sys.exit(1)
    n = sum(1 for r in rows if r['beach_score'].strip())
    print(f'Note plage : les {n} valeurs de climate.csv sont reproductibles.')


if __name__ == '__main__':
    main()

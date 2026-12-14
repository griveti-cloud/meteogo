"""Explication de la note : la reconstruction de M4 doit redonner exactement la note publiée."""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import scoring as S  # noqa: E402
from lib import explication_m4 as X  # noqa: E402


def _lignes():
    return list(csv.DictReader(open(ROOT / 'data' / 'climate.csv', encoding='utf-8')))


def test_reconstruction_identique_a_m4():
    for r in _lignes():
        x = X.entrees(r)
        attendu = S.note_m4_brute(x['tmax'], x['rain_pct'], x['sun_h'], x['precip_mm'], x['dew'], x['aqi'])
        assert abs(X.note(**x) - attendu) < 1e-12, (r['slug'], r['mois_num'])


def test_neutraliser_ne_baisse_jamais_la_note():
    for r in _lignes()[::7]:
        x = X.entrees(r)
        base = X.note(**x)
        for k in X.FACTEURS:
            assert X.note(**x, sans=(k,)) >= base - 1e-12, (r['slug'], r['mois_num'], k)


def test_exemples():
    par = {(r['slug'], int(r['mois_num'])): r for r in _lignes()}
    cles = [k for k, *_ in X.facteurs(par[('bangkok', 8)])]
    assert 'pluie' in cles and 'soleil' in cles
    cles = [k for k, *_ in X.facteurs(par[('reykjavik', 1)])]
    assert cles[0] == 'temperature'


def test_soleil_cite_seulement_s_il_manque_vraiment():
    lignes = _lignes()
    cite = sum(1 for r in lignes if any(k == 'soleil' for k, *_ in X.facteurs(r)))
    assert cite / len(lignes) < 0.8
    par = {(r['slug'], int(r['mois_num'])): r for r in lignes}
    assert not any(k == 'soleil' for k, *_ in X.facteurs(par[('dubai', 1)]))

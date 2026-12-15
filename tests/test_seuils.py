"""Contrat des seuils publics (lib/seuils.py) : Python et navigateur identiques (audit Excellence, AR2)."""
import re
from pathlib import Path

from lib import seuils as S

ROOT = Path(__file__).resolve().parent.parent


def _js(nom):
    return (ROOT / 'js' / nom).read_text(encoding='utf-8')


def test_moteur_annuel():
    js = _js('annual-engine.js')
    assert f'GOOD = {S.BON}' in js
    m = re.search(r"function cellCls\(v\) \{ return v == null \? 'n' : v >= ([\d.]+) \? 'e' : v >= ([\d.]+) \? 't' : "
                  r"v >= ([\d.]+) \? 'b' : v >= ([\d.]+) \? 'p' : v >= ([\d.]+) \? 'm'", js)
    assert m, 'cellCls introuvable'
    assert [float(x) for x in m.groups()] == [S.EXCELLENT, S.BON, S.CORRECT, S.MOYEN, S.FAIBLE]
    assert "v >= C.bon ? 'n-bon' : (v >= 5 ? 'n-moyen'" in js and S.MOYEN == 5


def test_moteur_dates():
    assert f'meilleur < {S.BON} ?' in _js('date-engine.js')


def test_bon_injecte():
    from lib.charte import BON
    assert BON == round(S.BON * 10)


def test_valeurs_frontieres():
    attendu = {3.9: 'n-faible', 4: 'n-faible', 4.9: 'n-faible', 5: 'n-moyen', 6.9: 'n-moyen', 7: 'n-moyen',
               7.5: 'n-moyen', 7.6: 'n-bon'}
    assert {v: S.ton(v) for v in attendu} == attendu


def test_arrondi_moitie_vers_le_haut():
    from scoring import arrondi_dixieme
    # 6,15 est stocké 6,1499999… : l'ancien round() donnait 6,1
    assert arrondi_dixieme(6.1499999999999995) == 6.2
    assert arrondi_dixieme(7.049999999999999) == 7.1
    assert arrondi_dixieme(1.7499999999999998) == 1.8
    assert arrondi_dixieme(6.14) == 6.1 and arrondi_dixieme(6.16) == 6.2

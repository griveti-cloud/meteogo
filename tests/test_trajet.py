"""Trajet proche (distance) ou lointain (temps de vol), lib/trajet.py (25/12/2026)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lib.date_engine import _hav  # noqa: E402
from lib.trajet import proche  # noqa: E402

V = {'paris': (48.86, 2.35), 'marseille': (43.30, 5.37), 'barcelone': (41.39, 2.17), 'londres': (51.51, -0.13),
     'dublin': (53.35, -6.26), 'ajaccio': (41.93, 8.74), 'palma': (39.57, 2.65), 'alger': (36.75, 3.06),
     'avoriaz': (46.19, 6.77), 'bruxelles': (50.85, 4.35), 'edimbourg': (55.95, -3.19)}


def p(a, b):
    (la1, lo1), (la2, lo2) = V[a], V[b]
    return proche(la1, lo1, la2, lo2, _hav(la1, lo1, la2, lo2))


def test_train_ou_voiture():
    assert p('paris', 'avoriaz') and p('paris', 'bruxelles') and p('marseille', 'avoriaz')
    assert p('paris', 'londres')            # tunnel sous la Manche
    assert p('barcelone', 'avoriaz')        # la ligne droite coupe le golfe du Lion, la route existe
    assert p('londres', 'edimbourg')


def test_traversee_de_mer():
    assert not p('marseille', 'ajaccio') and not p('barcelone', 'palma')    # îles
    assert not p('marseille', 'alger')       # même continent, 335 km de mer
    assert not p('paris', 'dublin')          # canal du Nord coupé sur la carte


def test_au_dela_de_800_km():
    assert not p('paris', 'barcelone')

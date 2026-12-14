"""Notes ski et plage : continuité (décisions de Gilles du 14/12/2026) et note de ski réservée aux stations."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import scoring as S  # noqa: E402
from lib.ski_data import SKI_PROXIMITE, ski_pertinent  # noqa: E402


def _saut_max(f, lo, hi, pas=0.005):
    x, prec, pire = lo, f(lo), 0.0
    while x < hi:
        x += pas
        v = f(x)
        pire = max(pire, abs(v - prec))
        prec = v
    return pire


def test_enneigement_continu():
    for pluie in (0, 20, 40, 70, 100):
        for glacier in (False, True):
            assert _saut_max(lambda t: S._snow_reliability(t, pluie, glacier), -20, 20) < 0.01, (pluie, glacier)


def test_confort_plage_continu():
    assert _saut_max(S.t_beach, 0, 50) < 0.01
    assert S.t_beach(45) == 0.0 and S.t_beach(42) > 0.29


def test_plage_pluie_effective():
    # une bruine pèse moins qu'une averse, à part de jours de pluie égale
    assert S.raw_beach_score(28, 40, 8, 26, None, 1.0) > S.raw_beach_score(28, 40, 8, 26, None, 15.0)
    # sans quantité : comportement d'avant
    assert S.raw_beach_score(28, 40, 8, 26) == S.raw_beach_score(28, 40, 8, 26, None, None)


def test_note_de_ski_reservee_aux_stations():
    assert ski_pertinent('chamonix') and ski_pertinent('val-thorens')
    for s in ('lake-district', 'hakone', 'nikko', 'isle-of-skye'):
        assert not ski_pertinent(s), s
    assert all(ski_pertinent(s) for s in SKI_PROXIMITE)
    mois = [{'tmax': 5.0, 'rain_pct': 40.0, 'sun_h': 3.0, 'precip_mm': 2.0, 'mois_num': m} for m in range(1, 13)]
    assert all(r['ski_score'] is None and r['dominant'] == 'rando' for r in S.compute_mountain_scores(mois, 'lake-district'))

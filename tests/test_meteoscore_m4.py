"""MeteoScore M4 : continuité, monotonie, notes connues."""
import itertools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import scoring as S  # noqa: E402


def _grille():
    for t, r, s, dw, mm in itertools.product([x / 2 for x in range(10, 90, 3)], (5, 38, 40, 60), (4, 10),
                                             (5, 16, 21, 24), (1.0, 18.0)):
        yield t, r, s, mm, min(dw, t)


def test_pas_de_saut():
    saut = 0.0
    for t, r, s, mm, dw in _grille():
        a = S.meteoscore_m4(t, r, s, mm, dw)
        for b in (S.meteoscore_m4(t + 0.1, r, s, mm, dw), S.meteoscore_m4(t, r, s, mm, dw + 0.1),
                  S.meteoscore_m4(t, r + 1, s, mm, dw)):
            saut = max(saut, abs(b - a))
    assert saut <= 0.5


def test_monotone():
    for t, r, s, mm, dw in _grille():
        a = S.meteoscore_m4(t, r, s, mm, dw)
        assert S.meteoscore_m4(t, r + 10, s, mm, dw) <= a + 0.05
        assert S.meteoscore_m4(t, r, s - 2, mm, dw) <= a + 0.05


def test_chaleur_extreme_defavorable():
    # Ouagadougou en mars : 39 °C, air sec
    assert S.meteoscore_m4(39, 0, 9.0, 0.0, 3.0, 90) < 4
    assert S.classe_m4(3.9) == 'avoid' and S.classe_m4(4.0) == 'mid' and S.classe_m4(7.0) == 'rec'


# ── Seuils franchis explicitement (constat SCI-001 / QA-001 du 13/12/2026) ──
# La grille ci-dessus avance par pas de 1,5 °C et ne franchissait jamais 25 ni 26 °C par le bas :
# un saut de 1,0 (air sec, 25 °C) et de 1,5 point (air lourd, 26 °C) était passé inaperçu.
SEUILS_T = (5, 14, 22, 25, 26, 28, 31, 33, 34, 37, 38, 40, 42)


def _ecart(f, x, eps=0.01):
    return abs(f(x - eps) - f(x + eps))


def test_seuils_de_temperature():
    for thr in SEUILS_T:
        for r, s, mm, dw, aqi in itertools.product((5, 38, 60), (5, 11), (0.5, 3, 18), (-5, 5, 16, 20, 24), (None, 90)):
            if dw > thr:
                continue
            assert _ecart(lambda t: S.meteoscore_m4(t, r, s, mm, dw, aqi), thr) <= 0.11, (thr, r, s, mm, dw, aqi)


def test_seuils_de_pluie_rosee_et_air():
    for t, r, s in itertools.product((20, 27, 32, 36), (5, 40), (5, 10)):
        for mm in (2, 5, 10, 15, 20, 25, 40):
            assert _ecart(lambda x: S.meteoscore_m4(t, r, s, x, 10), mm) <= 0.11, (t, r, s, mm)
        for d in (16, 20):
            assert _ecart(lambda x: S.meteoscore_m4(t, r, s, 3, x), d) <= 0.11, (t, r, s, d)
        assert _ecart(lambda a: S.meteoscore_m4(t, r, s, 3, 10, a), 60) <= 0.11, (t, r, s)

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

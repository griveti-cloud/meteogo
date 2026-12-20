"""FAQ des pages mensuelles (audit du 15/12/2026) : typographie française des réponses."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lib.v6_adapter import _typo_fr  # noqa: E402


def test_typo_fr():
    assert _typo_fr('10.4h de soleil') == '10,4\u202fh de soleil'
    assert _typo_fr('avec 17.0% de jours') == 'avec 17\u202f% de jours'
    assert _typo_fr('19.0°C la nuit') == '19\u202f°C la nuit'
    assert _typo_fr("le plus bas, c'est Janvier.") == "le plus bas, c'est janvier."
    assert _typo_fr("C'est Paris qui gagne") == "C'est Paris qui gagne"   # pas un mois : inchangé

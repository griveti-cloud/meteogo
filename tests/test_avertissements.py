"""Avertissements saisonniers hors météo (lib/avertissements.py, 20/12/2026)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lib import avertissements as A  # noqa: E402


def test_saison_des_fumees_fevrier_a_avril():
    for mi in (1, 2, 3):                       # février, mars, avril
        assert 'Saison des fumées' in A.mois('chiang-rai', mi)
    for mi in (0, 4, 10):
        assert A.mois('chiang-mai', mi) == ''
    assert A.mois('bali', 2) == ''
    assert 'Saison des fumées' in A.annee('chiang-mai')


def test_chaque_avertissement_a_des_sources():
    for a in A._donnees().values():
        assert a['sources'] and all(s['url'].startswith('http') for s in a['sources'])

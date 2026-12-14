#!/usr/bin/env python3
"""Génère les pages pratiques à la charte : méthode, à propos, contact,
mentions légales, confidentialité (remplacent celles de templates/static/), et l’outil
« Risque météo de votre séjour » (lib/risque_page.py)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import pages_pratiques, risque_page  # noqa: E402

if __name__ == '__main__':
    pages_pratiques.ecrire()
    risque_page.ecrire()

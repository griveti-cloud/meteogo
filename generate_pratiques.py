#!/usr/bin/env python3
"""Génère les pages pratiques à la charte : méthode, à propos, contact,
mentions légales, confidentialité (remplacent celles de templates/static/)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import pages_pratiques  # noqa: E402

if __name__ == '__main__':
    pages_pratiques.ecrire()

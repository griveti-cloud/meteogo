#!/usr/bin/env python3
"""Génère les pages pays (/pays/<slug>), voir lib/pays_page.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import pays_page  # noqa: E402

if __name__ == '__main__':
    pays_page.ecrire()

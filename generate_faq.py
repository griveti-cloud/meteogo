#!/usr/bin/env python3
"""Génère faq.html à la charte (remplace l'ancienne page de templates/static/)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import faq_page  # noqa: E402

if __name__ == '__main__':
    faq_page.ecrire()
    print('✅ faq.html')

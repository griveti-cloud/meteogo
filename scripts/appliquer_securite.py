#!/usr/bin/env python3
"""Reporte dans data/country_info.json le niveau de sécurité de data/securite_aa.json.

Lancé par scripts/build_site.sh avant les générateurs : toutes les pages lisent risk_level
dans country_info.json. Voir lib/securite.py.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lib.securite import appliquer, donnees  # noqa: E402

p = ROOT / 'data' / 'country_info.json'
info = json.loads(p.read_text(encoding='utf-8'))
avant = {k: v.get('risk_level') for k, v in info.items()}
appliquer(info)
p.write_text(json.dumps(info, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
chg = sorted(k for k, v in info.items() if v['risk_level'] != avant[k])
print(f"Sécurité : données du ministère allemand au {donnees().get('_derniere_modification')} ; "
      f"{len(chg)} pays changent de niveau")

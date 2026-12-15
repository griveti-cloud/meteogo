#!/usr/bin/env python3
"""Reporte dans data/country_info.json le niveau de sécurité (Royaume-Uni + Canada, voir lib/securite.py)
et écrit donnees/securite.json pour le Worker (/api/advisories).

Lancé par scripts/build_site.sh avant les générateurs : toutes les pages lisent risk_level
dans country_info.json.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lib.securite import appliquer, base_worker, date_releve  # noqa: E402

p = ROOT / 'data' / 'country_info.json'
info = json.loads(p.read_text(encoding='utf-8'))
avant = {k: v.get('risk_level') for k, v in info.items()}
appliquer(info)
p.write_text(json.dumps(info, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
(ROOT / 'donnees').mkdir(exist_ok=True)
(ROOT / 'donnees' / 'securite.json').write_text(json.dumps(base_worker(), ensure_ascii=False, separators=(',', ':')),
                                                encoding='utf-8')
chg = sorted(k for k, v in info.items() if v['risk_level'] != avant[k])
print(f"Sécurité : Royaume-Uni et Canada au {date_releve()} ; {len(chg)} pays changent de niveau")

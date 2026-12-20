#!/usr/bin/env python3
"""Écrit version.json à la racine du site : quelle version est en ligne (audit GPT du 14/12/2026, CI-02).

  commit     : commit construit (GITHUB_SHA en CI, sinon git rev-parse HEAD)
  construit  : date et heure UTC de la construction
  donnees    : empreinte de climate.csv, destinations.csv et du fichier de sécurité
  moteur     : « M4 » + empreinte des réglages et du code des fonctions de la note
  securite   : date du fichier de conseils aux voyageurs
Fichier généré (non versionné). smoke_test_prod.py compare le commit en ligne au commit attendu.
"""
import hashlib
import inspect
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import scoring  # noqa: E402


def empreinte(*chemins):
    h = hashlib.sha256()
    for c in chemins:
        h.update((ROOT / c).read_bytes())
    return h.hexdigest()[:12]


def moteur():
    fonctions = (scoring.meteoscore_m4, scoring.note_m4_brute, scoring.plafond_froid_m4, scoring._brut_m4, scoring._courbe_m4, scoring.penalite_chaleur_m4,
                 scoring.t_ideal, scoring.effective_rain_pct, scoring.heavy_precip_penalty,
                 scoring.dry_climate_penalty, scoring.rh_from_dew_tmax,
                 scoring.aqi_penalty, scoring.classe_m4)
    h = hashlib.sha256(json.dumps(scoring.M4, sort_keys=True).encode())
    for f in fonctions:
        h.update(inspect.getsource(f).encode())
    return 'M4-' + h.hexdigest()[:10]


def main():
    commit = os.environ.get('GITHUB_SHA') or subprocess.run(
        ['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    secu = json.loads((ROOT / 'data' / 'securite_ca.json').read_text(encoding='utf-8'))
    # Depuis le 15/12/2026 les avis combinent le Royaume-Uni et le Canada : la date publiée est celle de la plus
    # récente des deux sources (avant, seule la date canadienne était lue : 9/12 alors que le FCDO datait du 19/12).
    secu_uk = json.loads((ROOT / 'data' / 'securite_uk.json').read_text(encoding='utf-8'))
    dv = json.loads((ROOT / 'data' / 'data_version.json').read_text(encoding='utf-8'))
    v = {
        'commit': commit,
        'construit': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'donnees': empreinte('data/climate.csv', 'data/destinations.csv', 'data/securite_ca.json', 'data/securite_uk.json'),
        'donnees_mises_a_jour': dv.get('donnees_mises_a_jour'),
        'periode': dv.get('periode_donnees'),
        'moteur': moteur(),
        'securite': max(secu.get('_genere', ''), secu.get('_derniere_modification', ''), secu_uk.get('_genere', '')),
    }
    (ROOT / 'version.json').write_text(json.dumps(v, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f"version.json : {v['commit'][:8]} · données {v['donnees']} · {v['moteur']}")


if __name__ == '__main__':
    main()

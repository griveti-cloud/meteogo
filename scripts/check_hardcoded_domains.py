#!/usr/bin/env python3
"""Contrôle : aucun domaine du site écrit en dur hors de lib/sites.py.

Domaines recherchés : ceux de la table (all_hosts()) et les anciens domaines
(FORMER_HOSTS), sous forme brute et sous forme d'expression régulière (point
échappé), sans tenir compte de la casse, dans tous les fichiers versionnés.

Exceptions : liste EXCEPTIONS ci-dessous, chacune avec sa raison.
Code de sortie 1 si une occurrence est trouvée.

Usage : python3 scripts/check_hardcoded_domains.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lib.sites import all_hosts, FORMER_HOSTS  # noqa: E402

EXCEPTIONS = {
    'lib/sites.py': 'table centrale',
    'scripts/check_hardcoded_domains.py': 'ce contrôle',
    'README.md': 'documentation',
    'ORIGINE.md': 'historique de la copie depuis bestdateweather',
    'meilleure-periode-chamonix-v6.html': 'page témoin des tests, donnée figée',
    'data/destination_photos.csv': 'deux photos hébergées sur le site, adresse absolue '
                                   '(à remplacer par une lecture commune des photos)',
    'data/photo_choices.json': 'mêmes deux photos',
    'wrangler.toml': 'configuration Cloudflare : la route doit nommer le domaine',
}


def needles() -> list:
    hosts = list(dict.fromkeys([h.lower() for h in all_hosts() + list(FORMER_HOSTS)]))
    out = []
    for h in hosts:
        out += [h, h.replace('.', '\\.')]
    return out


def main() -> int:
    wanted = needles()
    files = subprocess.run(['git', 'ls-files'], cwd=ROOT, capture_output=True,
                           text=True, check=True).stdout.splitlines()
    found = []
    for rel in files:
        if rel in EXCEPTIONS:
            continue
        try:
            text = (ROOT / rel).read_text(encoding='utf-8')
        except (UnicodeDecodeError, IsADirectoryError, FileNotFoundError):
            continue
        for n, line in enumerate(text.splitlines(), 1):
            low = line.lower()
            if any(w in low for w in wanted):
                found.append(f'  {rel}:{n}: {line.strip()[:120]}')
    if found:
        print(f'❌ {len(found)} ligne(s) avec un domaine écrit en dur '
              f'(passer par lib/sites.py) :')
        print('\n'.join(found[:50]))
        return 1
    shown = ', '.join(w for w in wanted if '\\' not in w)
    print(f'✅ Aucun domaine écrit en dur ({shown}) dans {len(files)} fichiers ; '
          f'{len(EXCEPTIONS)} exceptions justifiées')
    return 0


if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
"""Contrôle bloquant des pages produites (à lancer après la construction).

1. Liens internes : chaque lien <a href> vers le site mène à une page qui existe
   (fichier, page .html, ou source de _redirects).
2. Phrases fautives connues : un conseil « Mieux vaut viser » qui répète un mois.
"""
import html as H
import os
import re
import sys
from collections import Counter
from urllib.parse import unquote, urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from lib.sites import site_url  # noqa: E402

DOMAINE = urlsplit(site_url()).netloc
HOTES = {DOMAINE, 'www.' + DOMAINE}
EXCLUS = {'.git', 'node_modules', 'templates', 'design', 'data', 'tests', '__pycache__', 'scripts', 'maquettes', 'lib'}
# Adresses servies par le Worker ou réécrites, sans fichier du même nom
DYNAMIQUES = ('api/', 'cdn-cgi/')
# Page témoin des tests (tests/test_scoring.py), donnée figée
FICHIERS_EXCLUS = {'meilleure-periode-chamonix-v6.html'}
# Adresse construite par un script de la page ('+x+', ${x}) : pas un lien à vérifier
GABARIT = re.compile(r"[$'+{]")

pages = []
for dp, dn, fn in os.walk(ROOT):
    dn[:] = [d for d in dn if d not in EXCLUS]
    pages += [os.path.relpath(os.path.join(dp, f), ROOT) for f in fn
              if f.endswith('.html') and f not in FICHIERS_EXCLUS]
existe = {p[:-5] for p in pages} | set(pages)
redir = set()
if os.path.exists(os.path.join(ROOT, '_redirects')):
    for ligne in open(os.path.join(ROOT, '_redirects'), encoding='utf-8'):
        if ligne.strip() and not ligne.startswith('#'):
            redir.add(ligne.split()[0].lstrip('/'))


def ok(chemin):
    c = chemin[:-5] if chemin.endswith('.html') else chemin
    return (c in existe or c in redir or chemin in redir or os.path.exists(os.path.join(ROOT, chemin))
            or chemin.startswith(DYNAMIQUES))


casses, repetes = Counter(), []
for p in pages:
    s = open(os.path.join(ROOT, p), encoding='utf-8', errors='replace').read()
    for h in re.findall(r'<a [^>]*href="([^"#]+)', s):
        if GABARIT.search(h):
            continue
        u = urlsplit(H.unescape(h))
        if u.scheme in ('mailto', 'tel', 'javascript') or (u.scheme and u.netloc not in HOTES):
            continue
        chemin = unquote(u.path).lstrip('/') or 'index'
        if chemin.endswith('/'):
            chemin += 'index'
        if not ok(chemin):
            casses[(chemin, p)] += 1
    for m in re.finditer(r'Mieux vaut viser ([^.<]+)\.', s):
        mois = re.split(r', | ou ', m.group(1))
        if len(mois) != len(set(mois)):
            repetes.append((p, m.group(0)))

if casses or repetes:
    cibles = Counter(c for c, _ in casses)
    print(f'ÉCHEC : {sum(casses.values())} lien(s) interne(s) cassé(s) vers {len(cibles)} adresse(s), '
          f'{len(repetes)} conseil(s) avec un mois répété')
    for c, n in cibles.most_common(20):
        print(f'  {n:5d}  /{c}  (ex. {next(p for (cc, p) in casses if cc == c)})')
    for p, t in repetes[:10]:
        print(f'  {p} : {t}')
    sys.exit(1)
print(f'Liens internes : {len(pages)} pages, aucun lien cassé ; aucun conseil avec un mois répété.')

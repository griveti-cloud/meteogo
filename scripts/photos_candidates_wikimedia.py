#!/usr/bin/env python3
"""Télécharge les photos candidates d'un lot (data/photos_lot/<lot>.json) et leur licence officielle.

Wikimedia Commons : métadonnées lues par l'API (auteur, licence, lien), image à 1400 px.
Pexels : image à 1400 px, licence Pexels. Résultats : data/photos_lot/<lot>/<slug>-<n>.jpg
et data/photos_lot/<lot>-meta.json. Rien n'est publié : le choix se fait ensuite, à la main.

    python3 scripts/photos_candidates_wikimedia.py lot1
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, ROOT)
from lib.sites import site_url  # noqa: E402

UA = {'User-Agent': f'MeteoGo/1.0 ({site_url()}/contact) photo-licensing-check'}
API = 'https://commons.wikimedia.org/w/api.php'


def get(url, binaire=False):
    for essai in range(5):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60)
            return r.read() if binaire else json.load(r)
        except Exception as e:
            print(f'  essai {essai + 1} : {e}')
            time.sleep(10 * (essai + 1))
    return None


def titre_commons(c):
    for u in (c.get('source_url') or '', c['image_url']):
        m = re.search(r'/wiki/(File:[^?#]+)', u.replace('File%3A', 'File:'))
        if m:
            return urllib.parse.unquote(m.group(1))
        m = re.search(r'upload\.wikimedia\.org/wikipedia/commons/(?:thumb/)?[0-9a-f]/[0-9a-f]{2}/([^/]+)', u)
        if m:
            return 'File:' + urllib.parse.unquote(m.group(1))
    return None


def texte(v):
    return re.sub(r'<[^>]+>', '', (v or {}).get('value', '')).strip()


def main(lot):
    items = json.load(open(os.path.join(ROOT, 'data', 'photos_lot', f'{lot}.json')))
    dossier = os.path.join(ROOT, 'data', 'photos_lot', lot)
    os.makedirs(dossier, exist_ok=True)
    fmeta = os.path.join(ROOT, 'data', 'photos_lot', f'{lot}-meta.json')
    meta = json.load(open(fmeta)) if os.path.exists(fmeta) else {}
    for it in items:
        for n, c in enumerate(it['candidats'], 1):
            cle = f"{it['slug']}-{n}"
            if cle in meta:
                continue
            m = {'slug': it['slug'], 'nom': it['nom'], 'pays': it['pays'], 'url_proposee': c['image_url']}
            t = titre_commons(c)
            if t:
                q = get(API + '?action=query&format=json&prop=imageinfo&iiprop=url|extmetadata|size&iiurlwidth=1400&titles='
                        + urllib.parse.quote(t))
                page = next(iter(((q or {}).get('query') or {}).get('pages', {}).values()), {})
                ii = (page.get('imageinfo') or [{}])[0]
                em = ii.get('extmetadata', {})
                m.update(source='wikimedia', titre=t, page=ii.get('descriptionurl'), url=ii.get('thumburl') or ii.get('url'),
                         auteur=texte(em.get('Artist')), licence=texte(em.get('LicenseShortName')),
                         licence_url=texte(em.get('LicenseUrl')), description=texte(em.get('ImageDescription'))[:300],
                         restrictions=texte(em.get('Restrictions')), largeur=ii.get('width'), hauteur=ii.get('height'))
            elif 'pexels.com' in c['image_url']:
                u = re.sub(r'\?.*$', '', c['image_url']) + '?auto=compress&cs=tinysrgb&w=1400'
                m.update(source='pexels', url=u, licence='Pexels License', licence_url='https://www.pexels.com/license/')
            elif 'unsplash.com' in c['image_url']:
                m.update(source='unsplash', url=c['image_url'], licence='Unsplash License')
            else:
                m.update(source='inconnue', url=c['image_url'])
            img = get(m['url'], binaire=True) if m.get('url') else None
            if img and len(img) > 5000:
                open(os.path.join(dossier, f'{cle}.jpg'), 'wb').write(img)
                m['fichier'] = f'{cle}.jpg'
            meta[cle] = m
            json.dump(meta, open(fmeta, 'w'), ensure_ascii=False, indent=1)
            print(cle, m.get('licence'), 'OK' if m.get('fichier') else 'ÉCHEC')
            time.sleep(1.5)


if __name__ == '__main__':
    main(sys.argv[1])

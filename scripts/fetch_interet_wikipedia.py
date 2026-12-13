#!/usr/bin/env python3
"""Intérêt touristique des destinations : vues des guides Wikivoyage (FR et EN) et des articles Wikipédia sur 12 mois.

Wikivoyage (guides de voyage) mesure l'intérêt de voyageurs qui préparent un séjour ; Wikipédia mesure la
notoriété générale (Karachi y dépasse Hampi), gardée seulement pour information.

Indicateur d'intérêt du public, indépendant du climat : il sert à départager le
classement du moteur « où partir », jamais à modifier la note météo.
Titre : nom de la destination, redirections suivies ; une page d'homonymie est
remplacée par « Nom (Pays) ». Résultat : data/interet_touristique.json (reprenable).

    python3 scripts/fetch_interet_wikipedia.py
"""
import csv
import json
import os
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, ROOT)
from lib.sites import site_url  # noqa: E402

UA = {'User-Agent': f'MeteoGo/1.0 ({site_url()}/contact) interet-touristique'}
OUT = os.path.join(ROOT, 'data', 'interet_touristique.json')
DEBUT, FIN = '2025120100', '2026113000'


def get(url):
    for essai in range(5):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            print(f'  essai {essai + 1} : {e}')
        except Exception as e:
            print(f'  essai {essai + 1} : {e}')
        time.sleep(10 * (essai + 1))
    return None


def resoudre(lang, titres, projet='wikipedia'):
    """{titre demandé: (titre canonique, homonymie?)} par lots de 50."""
    out = {}
    for i in range(0, len(titres), 50):
        lot = titres[i:i + 50]
        q = get(f'https://{lang}.{projet}.org/w/api.php?action=query&format=json&redirects=1&prop=pageprops'
                f'&ppprop=disambiguation&titles=' + urllib.parse.quote('|'.join(lot)))
        if not q:
            continue
        norm = {n['from']: n['to'] for n in q['query'].get('normalized', [])}
        redir = {r['from']: r['to'] for r in q['query'].get('redirects', [])}
        pages = {p['title']: p for p in q['query'].get('pages', {}).values()}
        for t in lot:
            c = redir.get(norm.get(t, t), norm.get(t, t))
            p = pages.get(c)
            if p and 'missing' not in p:
                out[t] = (c, 'disambiguation' in p.get('pageprops', {}))
        time.sleep(1)
    return out


def vues(lang, titre, projet='wikipedia'):
    d = get(f'https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/{lang}.{projet}/all-access/user/'
            + urllib.parse.quote(titre.replace(' ', '_'), safe='') + f'/monthly/{DEBUT}/{FIN}')
    return sum(i['views'] for i in d['items']) if d else None


def main():
    dests = list(csv.DictReader(open(os.path.join(ROOT, 'data', 'destinations.csv'), encoding='utf-8-sig')))
    res = json.load(open(OUT)) if os.path.exists(OUT) else {}
    for projet, lang, nom, pays in (('wikivoyage', 'fr', 'nom_bare', 'pays'), ('wikivoyage', 'en', 'nom_en', 'country_en'),
                                    ('wikipedia', 'fr', 'nom_bare', 'pays'), ('wikipedia', 'en', 'nom_en', 'country_en')):
        cle = ('voy_' if projet == 'wikivoyage' else '') + lang
        titres = sorted({(d.get(nom) or d['nom_fr']).strip() for d in dests})
        r1 = resoudre(lang, titres, projet)
        homon = sorted({f"{(d.get(nom) or d['nom_fr']).strip()} ({d[pays]})" for d in dests
                        if r1.get((d.get(nom) or d['nom_fr']).strip(), ('', True))[1]})
        r2 = resoudre(lang, homon, projet)
        for d in dests:
            s = d['slug_fr']
            e = res.setdefault(s, {})
            if f'vues_{cle}' in e:
                continue
            t = (d.get(nom) or d['nom_fr']).strip()
            c = r1.get(t)
            if c is None or c[1]:
                c = r2.get(f'{t} ({d[pays]})') or c
            if c is None or c[1]:
                e[f'titre_{cle}'], e[f'vues_{cle}'] = None, None
            else:
                e[f'titre_{cle}'], e[f'vues_{cle}'] = c[0], vues(lang, c[0], projet)
                time.sleep(0.2)
            json.dump(res, open(OUT, 'w'), ensure_ascii=False, indent=0)
        print(projet, lang, sum(1 for v in res.values() if v.get(f'vues_{cle}')), 'destinations avec des vues')


if __name__ == '__main__':
    main()

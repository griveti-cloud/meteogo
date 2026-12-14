#!/usr/bin/env python3
"""Cohérence des notes publiées entre toutes les surfaces du site (audit GPT du 14/12/2026, lot 6).

À lancer APRÈS la construction (bash scripts/build_site.sh). Lit les pages et fichiers générés,
les compare à data/climate.csv (note MeteoScore M4 de référence) et écrit
docs/qualification-m4/coherence.json. Ne modifie rien.

Surfaces : fiche mensuelle (note, titre, description, données structurées, bandeau des 12 mois),
fiche annuelle (bandeau et tableau), pages pays, carte (map-data.js), widgets (js/widget-data.js),
moteurs (engine/data-v1.json), couleurs (classe n-bon / n-moyen / n-faible).

Usage : python3 scripts/coherence_notes.py
"""
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lib.charte import loc, ton  # noqa: E402

MU = loc()['month_url']
NOMS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre']


def lire(p):
    try:
        return (ROOT / p).read_text(encoding='utf-8')
    except OSError:
        return None


def nb(x):
    return float(x.replace(',', '.'))


def main():
    ref = defaultdict(dict)
    plage = defaultdict(dict)
    for r in csv.DictReader(open(ROOT / 'data' / 'climate.csv', encoding='utf-8')):
        ref[r['slug']][int(r['mois_num'])] = float(r['score'])
        if r['beach_score'].strip():
            plage[r['slug']][int(r['mois_num'])] = round(float(r['beach_score']), 1)
    dest = {r['slug_fr']: r for r in csv.DictReader(open(ROOT / 'data' / 'destinations.csv', encoding='utf-8-sig'))}
    ecarts = defaultdict(list)
    vus = Counter()

    montagne = {s for s, d in dest.items() if d.get('mountain') == 'True'}
    affichee = defaultdict(dict)   # montagne : note ski ou rando affichée en tête de la fiche mensuelle

    def comparer(surface, s, m, val, reference=None):
        if reference is None:
            # montagne : la fiche affiche la note de l'activité (« note ski », « note rando ») ; on compare à elle
            if s in montagne:
                reference, surface = affichee[s].get(m), surface + ' [montagne : note d’activité]'
                if reference is None:
                    return
            else:
                reference = ref[s][m]
        vus[surface] += 1
        if abs(val - reference) > 1e-6:
            ecarts[surface].append({'dest': s, 'mois': m, 'publie': val, 'reference': reference})

    annees = []
    for s in ref:
        for m in range(1, 13):
            t = lire(f'{s}-meteo-{MU[m - 1]}.html')
            if t is None:
                continue
            x = re.search(r'class="mg-note fm-note">([\d,]+)<', t)
            if x:
                if s in montagne:
                    affichee[s][m] = nb(x.group(1))
                    vus['fiche mensuelle : note [montagne : note d’activité]'] += 1
                else:
                    comparer('fiche mensuelle : note', s, m, nb(x.group(1)))
            x = re.search(r'<title>[^<]*note ([\d,]+)/10</title>', t)
            if x:
                comparer('fiche mensuelle : titre', s, m, nb(x.group(1)))
            x = re.search(r'<meta name="description" content="[^"]*note ([\d,]+)/10', t)
            if x:
                comparer('fiche mensuelle : description', s, m, nb(x.group(1)))
            x = re.search(r'"headline":"[^"]*?(?:score|note) ([\d,]+)/10', t)
            if x:
                comparer('fiche mensuelle : données structurées', s, m, nb(x.group(1)))
            ti = re.search(r'<title>[^<]* (\d{4}) :', t)
            jl = re.search(r'"headline":"[^"]* (\d{4}) :', t)
            if ti and jl:
                annees.append((s, m, ti.group(1), jl.group(1)))
            for mm, v in re.findall(r'href="/' + re.escape(s) + r'-meteo-([a-z]+)"[^>]*title="[^"]*: ([\d,]+)/10"', t):
                if mm in MU:
                    comparer('fiche mensuelle : bandeau 12 mois', s, MU.index(mm) + 1, nb(v))
            for mm, cls, v in re.findall(r'href="/' + re.escape(s) + r'-meteo-([a-z]+)" class="(n-[a-z]+)"[^>]*title="[^"]*: ([\d,]+)/10"', t):
                vus['couleurs'] += 1
                if cls != ton(round(nb(v) * 10)):
                    ecarts['couleurs'].append({'dest': s, 'mois': mm, 'classe': cls, 'note': v})
        t = lire(f'meilleure-periode-{s}.html')
        if t:
            bandes = re.findall(r'href="/' + re.escape(s) + r'-meteo-([a-z]+)"[^>]*title="[^"]*: ([\d,]+)/10"', t)
            for i, (mm, v) in enumerate(bandes):
                if mm not in MU:
                    continue
                m = MU.index(mm) + 1
                if i < 12:
                    comparer('fiche annuelle : bandeau', s, m, nb(v))
                elif i < 24 and plage[s]:
                    comparer('fiche annuelle : bandeau plage', s, m, nb(v), plage[s].get(m, -1))
            lignes = re.findall(r'<td class="fi-n"><span class="mg-note[^"]*">([\d,]+)</span></td>', t)
            if len(lignes) == 12:
                for m, v in enumerate(lignes, 1):
                    comparer('fiche annuelle : tableau', s, m, nb(v))
    # pages pays
    for p in (ROOT / 'pays').glob('*.html'):
        t = p.read_text(encoding='utf-8')
        for s, mm, v in re.findall(r'href="/([a-z0-9-]+)-meteo-([a-z]+)" title="[^"]*: ([\d,]+)/10"', t):
            if s in ref and mm in MU:
                comparer('pages pays', s, MU.index(mm) + 1, nb(v))
    # carte
    t = lire('map-data.js')
    if t:
        for d in json.loads(t[t.index('=') + 1:].rstrip().rstrip(';')):
            s = d[0][0]
            for m, c in enumerate(d[8] or [], 1):
                if c and s in ref:
                    comparer('carte (map-data.js)', s, m, c[0])
    # widgets
    t = lire('js/widget-data.js')
    if t:
        w = json.loads(t[t.index('=') + 1:].strip().rstrip(';'))
        for s, d in w.items():
            for m, v in enumerate(d.get('scores') or [], 1):
                if s in ref:
                    comparer('widgets (widget-data.js)', s, m, v)
    # moteurs
    t = lire('engine/data-v1.json')
    if t:
        for d in json.loads(t)['dests']:
            for m, v in enumerate(d['M']['s'], 1):
                if d['s'] in ref and v is not None:
                    comparer('moteurs (data-v1.json)', d['s'], m, v)

    res = {'surfaces': {}, 'annee_titre_vs_donnees_structurees': {}}
    for k in sorted(vus):
        e = ecarts.get(k, [])
        res['surfaces'][k] = {'comparaisons': vus[k], 'ecarts': len(e),
                              'dont_montagne': sum(1 for x in e if x.get('dest') in montagne),
                              'exemples': e[:5]}
    diff = [a for a in annees if a[2] != a[3]]
    res['annee_titre_vs_donnees_structurees'] = {'pages': len(annees), 'differentes': len(diff),
                                                 'exemples': [{'dest': s, 'mois': m, 'titre': a, 'donnees_structurees': b} for s, m, a, b in diff[:5]]}
    out = ROOT / 'docs' / 'qualification-m4' / 'coherence.json'
    out.write_text(json.dumps(res, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    for k, v in res['surfaces'].items():
        print(f"{k:45} {v['comparaisons']:6} comparaisons, {v['ecarts']:5} écarts (montagne {v['dont_montagne']})")
    print('année titre / données structurées :', res['annee_titre_vs_donnees_structurees']['differentes'], 'pages différentes sur', len(annees))


if __name__ == '__main__':
    main()

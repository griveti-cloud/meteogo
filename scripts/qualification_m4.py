#!/usr/bin/env python3
"""Qualification du MeteoScore M4 (audit GPT du 14/12/2026, lots 2 C/D, 3, 4 et 5).

Reproductible : ne lit que des fichiers du dépôt, ne modifie aucune donnée.
Écrit docs/qualification-m4/resultats.json et docs/qualification-m4/rapport-simulations.md,
plus deux graphiques (PNG) dans le même dossier.

Usage : python3 scripts/qualification_m4.py [--avant COMMIT]
  --avant : commit de référence pour l'analyse des données manquantes (qualité de l'air
            avant et après complément ; par défaut le commit b6de5c0 du 14/12/2026).
"""
import csv
import io
import json
import math
import statistics as st
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import scoring as S  # noqa: E402
from lib import koppen  # noqa: E402
from lib.regions import reg  # noqa: E402

OUT = ROOT / 'docs' / 'qualification-m4'
BON = 7.6
MOIS = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.']


def f(x):
    try:
        return float(x) if x not in ('', None) else None
    except ValueError:
        return None


def lire_climat(texte=None):
    t = texte if texte is not None else (ROOT / 'data' / 'climate.csv').read_text(encoding='utf-8')
    return list(csv.DictReader(io.StringIO(t)))


QUARANTAINE = set(json.loads((ROOT / 'data' / 'quarantaine.json').read_text(encoding='utf-8'))['precipitations'])


def entrees(r):
    # même règle que scripts/recompute_scores_m4.py : quantité de pluie ignorée en quarantaine
    mm = None if r['slug'] in QUARANTAINE else f(r['precip_mm'])
    return dict(tmax=f(r['tmax']), rain=f(r['rain_pct']), sun=f(r['sun_h']), precip=mm,
                dew=f(r['dew_point_mean']), aqi=f(r['aqi_mean']))


def note(e, arrondi=True):
    v = S._brut_m4(e['tmax'], e['rain'], e['sun'], e['precip'], e['dew']) - S.penalite_chaleur_m4(e['tmax'], e['dew'])
    n = max(0.0, S._courbe_m4(v) - S.aqi_penalty(e['aqi']) * 10)
    return round(n, 1) if arrondi else n


def composantes(e):
    """Termes de l'indice brut (unités de l'indice, 0..1) et pénalités."""
    t = e['tmax']
    confort = S.t_ideal(t) if t <= 40 else max(0.0, 0.05 - (t - 40.0) / 2.0 * 0.05)
    eff = S.effective_rain_pct(e['rain'], e['precip'])
    return {
        'confort': 0.40 * confort,
        'pluie': 0.35 * max(0.0, 1 - eff / 100),
        'soleil': 0.25 * min(1.0, e['sun'] / 15),
        'p_rosee': S.dew_point_penalty(t, e['dew']),
        'p_sec': S.dry_climate_penalty(t, e['dew']) * min(1.0, max(0.0, (t - 25.0) / S.M4['rampe'])),
        'p_fortes_pluies': S.heavy_precip_penalty(e['precip']),
        'p_chaleur': S.penalite_chaleur_m4(t, None),
        'p_chaleur_humide': S.penalite_chaleur_m4(t, e['dew']) - S.penalite_chaleur_m4(t, None),
        'p_air_note': S.aqi_penalty(e['aqi']) * 10,
        'effet_quantite_pluie': 0.35 * (e['rain'] - eff) / 100,
    }


def note_sans(e, quoi):
    """Note recalculée en retirant une seule pénalité (effet propre, en points de note)."""
    t, d = e['tmax'], e['dew']
    c = composantes(e)
    v = c['confort'] + c['pluie'] + c['soleil']
    v_sans_pen = v
    pens = {k: c[k] for k in ('p_rosee', 'p_sec', 'p_fortes_pluies')}
    if quoi in pens:
        pens[quoi] = 0.0
    v = max(0.0, v_sans_pen - sum(pens.values()))
    ch = c['p_chaleur'] if quoi != 'p_chaleur' else 0.0
    chh = c['p_chaleur_humide'] if quoi != 'p_chaleur_humide' else 0.0
    v -= ch + chh
    a = c['p_air_note'] if quoi != 'p_air_note' else 0.0
    return max(0.0, S._courbe_m4(v) - a)


def spearman(a, b):
    def rangs(x):
        o = sorted(range(len(x)), key=lambda i: x[i])
        r = [0.0] * len(x)
        i = 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and x[o[j + 1]] == x[o[i]]:
                j += 1
            for k in range(i, j + 1):
                r[o[k]] = (i + j) / 2
            i = j + 1
        return r
    ra, rb = rangs(a), rangs(b)
    ma, mb = st.mean(ra), st.mean(rb)
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = math.sqrt(sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb))
    return num / den if den else 1.0


def pct(n, d):
    return round(100 * n / d, 1) if d else 0.0


def q(v, p):
    v = sorted(v)
    if not v:
        return None
    k = (len(v) - 1) * p
    i = int(k)
    return v[i] if i + 1 >= len(v) else v[i] + (v[i + 1] - v[i]) * (k - i)


def main():
    avant = sys.argv[sys.argv.index('--avant') + 1] if '--avant' in sys.argv else 'b6de5c0'
    rows = lire_climat()
    dest = {r['slug_fr']: r for r in csv.DictReader(open(ROOT / 'data' / 'destinations.csv', encoding='utf-8-sig'))}
    par_dest = defaultdict(dict)
    for r in rows:
        par_dest[r['slug']][int(r['mois_num'])] = r
    res = {'catalogue': {}, 'reproductibilite': {}}
    E = [entrees(r) for r in rows]
    N = [note(e) for e in E]
    res['catalogue'] = {'mois': len(rows), 'destinations': len(par_dest)}
    res['reproductibilite'] = {'notes_identiques': sum(1 for r, n in zip(rows, N) if abs(float(r['score']) - n) < 1e-9)}

    # contexte : région, Köppen, saison
    kop, region, hemi = {}, {}, {}
    for s, ms in par_dest.items():
        d = dest[s]
        mois = [ms[m] for m in range(1, 13)]
        k = koppen.classify(mois, d['lat'])
        kop[s] = 'H (montagne)' if d.get('mountain') == 'True' else (k[:1] or '?')
        region[s] = reg(d.get('pays', ''), s)
        hemi[s] = 'N' if float(d['lat']) >= 0 else 'S'

    def saison(s, m):
        if abs(float(dest[s]['lat'])) < 23.44:
            return 'tropiques'
        idx = {12: 0, 1: 0, 2: 0, 3: 1, 4: 1, 5: 1, 6: 2, 7: 2, 8: 2, 9: 3, 10: 3, 11: 3}[m]
        if hemi[s] == 'S':
            idx = (idx + 2) % 4
        return ['hiver', 'printemps', 'été', 'automne'][idx]

    # ── D. Distributions ──────────────────────────────────────────────────────
    hist = Counter(min(19, int(n * 2)) for n in N)
    res['distribution'] = {
        'histogramme_pas_0_5': {f'{b / 2:.1f}-{b / 2 + 0.5:.1f}': hist.get(b, 0) for b in range(20)},
        'moyenne': round(st.mean(N), 2), 'mediane': round(st.median(N), 2),
        'classes': dict(Counter(S.classe_m4(n) for n in N)),
        'bons_mois_7_6': sum(1 for n in N if n >= BON),
        'saturation': {'note_0': sum(1 for n in N if n == 0), 'note_10': sum(1 for n in N if n >= 10),
                       'soleil_plafonne_15h': sum(1 for e in E if e['sun'] >= 15),
                       'pluie_effective_100': sum(1 for e in E if S.effective_rain_pct(e['rain'], e['precip']) >= 100)},
    }

    def grouper(cle):
        g = defaultdict(list)
        for r, n in zip(rows, N):
            g[cle(r['slug'], int(r['mois_num']))].append(n)
        return {k: {'n': len(v), 'moyenne': round(st.mean(v), 2), 'p10': round(q(v, .1), 1), 'p90': round(q(v, .9), 1),
                    'bons_mois_pct': pct(sum(1 for x in v if x >= BON), len(v))} for k, v in sorted(g.items())}
    res['par_region'] = grouper(lambda s, m: region[s])
    res['par_koppen'] = grouper(lambda s, m: kop[s])
    res['par_saison'] = grouper(saison)

    # ── Décomposition des pénalités ───────────────────────────────────────────
    dec = {}
    for k in ('p_rosee', 'p_sec', 'p_fortes_pluies', 'p_chaleur', 'p_chaleur_humide', 'p_air_note'):
        eff = [note_sans(e, k) - note(e, False) for e in E]
        act = [x for x in eff if x > 1e-9]
        dec[k] = {'mois_concernes': len(act), 'pct': pct(len(act), len(E)),
                  'effet_moyen_si_active': round(st.mean(act), 2) if act else 0, 'effet_max': round(max(act), 2) if act else 0}
    # part des trois termes dans l'indice
    tot = defaultdict(float)
    for e in E:
        c = composantes(e)
        for k in ('confort', 'pluie', 'soleil'):
            tot[k] += c[k]
    dec['_termes_moyens_indice'] = {k: round(v / len(E), 3) for k, v in tot.items()}
    qp = [composantes(e)['effet_quantite_pluie'] for e in E]
    dec['quantite_de_pluie_sur_jours_de_pluie'] = {
        'mois_ou_la_quantite_aggrave': sum(1 for x in qp if x < -1e-9), 'mois_ou_elle_allege': sum(1 for x in qp if x > 1e-9)}
    res['decomposition'] = dec

    # ── Variations entre mois consécutifs et cas atypiques ─────────────────────
    sauts = []
    for s, ms in par_dest.items():
        for m in range(1, 13):
            a, b = float(ms[m]['score']), float(ms[m % 12 + 1]['score'])
            sauts.append((abs(b - a), s, m, a, b))
    sauts.sort(reverse=True)
    res['variations_mensuelles'] = {
        'p50': round(q([x[0] for x in sauts], .5), 2), 'p95': round(q([x[0] for x in sauts], .95), 2),
        'max': sauts[0][0], 'plus_grands': [{'dest': s, 'de': MOIS[m - 1], 'a': MOIS[m % 12], 'notes': [a, b]} for _, s, m, a, b in sauts[:12]]}
    atyp = []
    for r, e, n in zip(rows, E, N):
        if n >= 9 and (e['tmax'] >= 34 or e['tmax'] <= 17 or e['rain'] >= 50):
            atyp.append({'dest': r['slug'], 'mois': int(r['mois_num']), 'note': n, 'tmax': e['tmax'], 'pluie_pct': e['rain'], 'soleil': e['sun']})
        if n <= 3 and 22 <= e['tmax'] <= 30 and e['rain'] <= 30 and e['sun'] >= 8:
            atyp.append({'dest': r['slug'], 'mois': int(r['mois_num']), 'note': n, 'tmax': e['tmax'], 'pluie_pct': e['rain'], 'soleil': e['sun']})
    res['cas_atypiques'] = atyp[:40]
    res['cas_atypiques_total'] = len(atyp)

    # ── Sans chacune des variables : corrélation de rang et premières places ────
    med = {k: st.median([e[k] for e in E if e[k] is not None]) for k in ('tmax', 'rain', 'sun', 'precip', 'dew', 'aqi')}
    neutres = {'tmax': 25.0, 'rain': med['rain'], 'sun': med['sun'], 'precip': None, 'dew': None, 'aqi': None}

    def classement_mois(notes, m):
        return [(n, r['slug']) for r, n in zip(rows, notes) if int(r['mois_num']) == m]

    def comparer(notes2):
        rho, top20, top50 = [], [], []
        for m in range(1, 13):
            a = classement_mois(N, m)
            b = dict((s, n) for n, s in classement_mois(notes2, m))
            xs = [n for n, s in a]
            ys = [b[s] for n, s in a]
            rho.append(spearman(xs, ys))
            ta = {s for n, s in sorted(a, key=lambda x: (-x[0], x[1]))[:20]}
            tb = {s for s, n in sorted(b.items(), key=lambda x: (-x[1], x[0]))[:20]}
            ta5 = {s for n, s in sorted(a, key=lambda x: (-x[0], x[1]))[:50]}
            tb5 = {s for s, n in sorted(b.items(), key=lambda x: (-x[1], x[0]))[:50]}
            top20.append(len(ta & tb) / 20)
            top50.append(len(ta5 & tb5) / 50)
        return round(st.mean(rho), 3), round(st.mean(top20), 2), round(st.mean(top50), 2)

    abl = {}
    for k, v in neutres.items():
        N2 = [note({**e, k: v}) for e in E]
        r, t20, t50 = comparer(N2)
        abl[k] = {'neutralise_a': v if v is None else round(v, 1), 'spearman_moyen': r, 'top20_communs': t20, 'top50_communs': t50,
                  'ecart_moyen_note': round(st.mean(abs(a - b) for a, b in zip(N, N2)), 2)}
    res['sans_chaque_variable'] = abl

    # ── C. Sensibilité ────────────────────────────────────────────────────────
    pert = {'tmax': [-2, -1, 1, 2], 'dew': [-2, -1, 1, 2], 'rain': [-10, -5, 5, 10], 'precip_rel': [-0.2, -0.1, 0.1, 0.2],
            'sun': [-1, -0.5, 0.5, 1], 'aqi': [-20, -10, 10, 20]}
    sens = {}
    for var, deltas in pert.items():
        for dl in deltas:
            N2 = []
            for e in E:
                e2 = dict(e)
                if var == 'precip_rel':
                    e2['precip'] = None if e['precip'] is None else max(0.0, e['precip'] * (1 + dl))
                elif var == 'rain':
                    e2['rain'] = min(100.0, max(0.0, e['rain'] + dl))
                elif var == 'sun':
                    e2['sun'] = max(0.0, e['sun'] + dl)
                elif var == 'aqi':
                    e2['aqi'] = None if e['aqi'] is None else max(0.0, e['aqi'] + dl)
                elif var == 'dew':
                    e2['dew'] = min(e['tmax'], e['dew'] + dl)
                else:
                    e2['tmax'] = e['tmax'] + dl
                    e2['dew'] = min(e2['dew'], e2['tmax'])
                N2.append(note(e2))
            d = [abs(a - b) for a, b in zip(N, N2)]
            r, t20, t50 = comparer(N2)
            sens[f'{var} {dl:+g}'] = {
                'ecart_moyen': round(st.mean(d), 3), 'p95': round(q(d, .95), 2), 'max': round(max(d), 2),
                'classe_change_pct': pct(sum(1 for a, b in zip(N, N2) if S.classe_m4(a) != S.classe_m4(b)), len(N)),
                'bon_mois_change_pct': pct(sum(1 for a, b in zip(N, N2) if (a >= BON) != (b >= BON)), len(N)),
                'top20_communs': t20}
    res['sensibilite'] = sens

    # ── Interactions ──────────────────────────────────────────────────────────
    inter = {}
    both = [(note_sans(e, 'p_rosee') - note(e, False), note_sans(e, 'p_chaleur_humide') - note(e, False), e)
            for e in E if composantes(e)['p_rosee'] > 0 and composantes(e)['p_chaleur_humide'] > 0]
    inter['chaleur_x_humidite'] = {
        'mois_avec_les_deux_penalites': len(both),
        'effet_moyen_rosee': round(st.mean(a for a, b, e in both), 2) if both else 0,
        'effet_moyen_chaleur_humide': round(st.mean(b for a, b, e in both), 2) if both else 0,
        'mois_ou_le_confort_baisse_aussi': sum(1 for a, b, e in both if e['tmax'] > 28)}
    pp = [e for e in E if e['precip'] is not None and e['precip'] >= 15 and S.effective_rain_pct(e['rain'], e['precip']) > e['rain']]
    inter['frequence_x_quantite_pluie'] = {
        'mois_ou_la_quantite_compte_deux_fois': len(pp),
        'effet_moyen_double_compte': round(st.mean(note({**e, 'precip': 7.0}) - note(e) for e in pp), 2) if pp else 0}
    inter['pluie_x_soleil'] = {'spearman_jours_de_pluie_soleil_donnees': round(spearman([e['rain'] for e in E], [e['sun'] for e in E]), 3)}
    chauds = [e for e in E if e['tmax'] >= 35]
    inter['chaleur_x_soleil'] = {
        'mois_a_35_degres_ou_plus': len(chauds),
        'gain_moyen_d_une_heure_de_soleil_en_plus': round(st.mean(note({**e, 'sun': e['sun'] + 1}, False) - note(e, False) for e in chauds), 3) if chauds else 0,
        'gain_moyen_d_une_heure_de_soleil_en_plus_a_25_degres': round(st.mean(
            note({**e, 'sun': e['sun'] + 1}, False) - note(e, False) for e in E if 22 <= e['tmax'] <= 28), 3)}
    pres = []
    for e in E:
        u = note(e, False)
        for s_ in (4.0, 7.0, BON):
            if abs(u - s_ + 0.05) < 0.05 or abs(u - s_) < 0.05:
                pres.append(s_)
    inter['arrondi_x_seuils'] = {'mois_a_moins_de_0_05_d_un_seuil': dict(Counter(pres))}
    res['interactions'] = inter

    # ── Lot 3 : données manquantes (qualité de l'air) ─────────────────────────
    try:
        ancien = subprocess.run(['git', 'show', f'{avant}:data/climate.csv'], cwd=ROOT, capture_output=True, text=True, check=True).stdout
        R0 = lire_climat(ancien)
        manquants = sorted({r['slug'] for r in R0 if not r['aqi_mean'].strip()})
        a0 = {(r['slug'], r['mois_num']): float(r['score']) for r in R0}
        ap = {(r['slug'], r['mois_num']): n for r, n in zip(rows, N)}
        concernes = [k for k in a0 if k[0] in manquants]
        ecarts = [ap[k] - a0[k] for k in concernes if k in ap]
        tous_aqi = [f(r['aqi_mean']) for r in rows if f(r['aqi_mean']) is not None and r['slug'] not in manquants]
        nouveaux = [f(r['aqi_mean']) for r in rows if r['slug'] in manquants and f(r['aqi_mean']) is not None]
        res['qualite_air_manquante'] = {
            'reference': avant, 'destinations_sans_valeur_avant': len(manquants),
            'par_region': dict(Counter(region[s] for s in manquants)),
            'par_region_part_du_catalogue_pct': {g: pct(sum(1 for s in manquants if region[s] == g), sum(1 for s in par_dest if region[s] == g)) for g in sorted(set(region.values()))},
            'par_koppen': dict(Counter(kop[s] for s in manquants)),
            'eaqi_mediane_deja_renseignes': q(tous_aqi, .5), 'eaqi_mediane_nouveaux': q(nouveaux, .5) if nouveaux else None,
            'mois_au_dessus_du_seuil_60_nouveaux': sum(1 for x in nouveaux if x > 60),
            'notes_qui_baissent': sum(1 for x in ecarts if x < -1e-9), 'baisse_max': round(min(ecarts), 1) if ecarts else 0,
            'plus_fortes_baisses': sorted(([round(ap[k] - a0[k], 1), k[0], int(k[1])] for k in concernes if k in ap and ap[k] - a0[k] < 0))[:10],
            'bons_mois_perdus': sum(1 for k in concernes if k in ap and a0[k] >= BON > ap[k])}
    except subprocess.CalledProcessError:
        res['qualite_air_manquante'] = {'erreur': f'commit {avant} introuvable'}

    # ── Lot 4 : ERA5 brut et recalé contre les normales de stations ────────────
    stn = json.loads((ROOT / 'data' / 'station_normals.json').read_text(encoding='utf-8'))
    strates = defaultdict(lambda: {'era5': [], 'publie': []})
    for s, n in stn.items():
        if s not in par_dest or not n.get('high_c') or len(n['high_c']) != 12 or n.get('validation') != 'coord':
            continue
        if n.get('dist_km') is None or n['dist_km'] > 30:
            continue
        d = dest[s]
        lat = abs(float(d['lat']))
        groupes = ['tous']
        groupes.append('montagne' if d.get('mountain') == 'True' else ('côtier' if d.get('coastal') == 'True' else 'intérieur'))
        if lat < 23.44:
            groupes.append('tropical')
        if lat >= 60:
            groupes.append('polaire et subpolaire (≥ 60°)')
        if kop[s] == 'B':
            groupes.append('aride (Köppen B)')
        for m in range(1, 13):
            r = par_dest[s][m]
            era5 = f(r['tmax_era5']) if r.get('tmax_era5') else f(r['tmax'])
            pub = f(r['tmax'])
            for g in groupes:
                strates[g]['era5'].append(era5 - n['high_c'][m - 1])
                strates[g]['publie'].append(pub - n['high_c'][m - 1])
    l4 = {}
    for g, v in strates.items():
        def met(x):
            return {'n_mois': len(x), 'biais': round(st.mean(x), 2), 'mae': round(st.mean(abs(y) for y in x), 2),
                    'rmse': round(math.sqrt(st.mean(y * y for y in x)), 2), 'p95_abs': round(q([abs(y) for y in x], .95), 2)}
        l4[g] = {'era5_brut_moins_station': met(v['era5']), 'publie_moins_station': met(v['publie']),
                 'destinations': len(v['era5']) // 12}
    res['validation_temperature_stations'] = l4
    res['validation_temperature_stations_note'] = (
        'Normales de stations 1991-2020 (encadrés climatiques de Wikipédia), ERA5 2016-2025 : périodes différentes '
        '(réchauffement entre les deux, de l’ordre de 0,5 °C selon les régions). Le « publié » a été recalé sur ces mêmes '
        'stations quand l’écart dépassait 1,5 °C : sa comparaison n’est pas une validation indépendante.')

    # ── Lot 5 : attentes touristiques écrites avant ─────────────────────────────
    att = json.loads((OUT / 'attentes_touristiques.json').read_text(encoding='utf-8'))
    marge = att['marge']
    l5 = []
    for a in att['attentes']:
        s = a['dest']
        if s not in par_dest:
            l5.append({**a, 'resultat': 'absente du catalogue'})
            continue
        n = {m: float(par_dest[s][m]['score']) for m in range(1, 13)}
        t = a['type']
        if t == 'ordre':
            ok = n[a['a']] - n[a['b']] >= marge
            obs = f"{MOIS[a['a'] - 1]} {n[a['a']]} contre {MOIS[a['b'] - 1]} {n[a['b']]}"
        elif t == 'max':
            ok, obs = n[a['mois']] <= a['note'], f"{MOIS[a['mois'] - 1]} {n[a['mois']]}"
        elif t == 'min':
            ok, obs = n[a['mois']] >= a['note'], f"{MOIS[a['mois'] - 1]} {n[a['mois']]}"
        elif t == 'amplitude_max':
            ok, obs = max(n.values()) - min(n.values()) <= a['note'], f"de {min(n.values())} à {max(n.values())}"
        elif t == 'max_annuel':
            ok, obs = max(n.values()) <= a['note'], f"meilleur mois {max(n.values())}"
        elif t == 'min_annuel_min':
            ok, obs = min(n.values()) >= a['note'], f"moins bon mois {min(n.values())}"
        else:
            ok, obs = None, 'type inconnu'
        l5.append({'dest': s, 'type': t, 'attente': {k: v for k, v in a.items() if k in ('a', 'b', 'mois', 'note')},
                   'observe': obs, 'conforme': ok, 'pourquoi': a['pourquoi']})
    res['attentes_touristiques'] = {'conformes': sum(1 for x in l5 if x.get('conforme')),
                                    'non_conformes': sum(1 for x in l5 if x.get('conforme') is False), 'detail': l5}

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'resultats.json').write_text(json.dumps(res, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    graphiques(N, res)
    print(json.dumps({k: res[k] for k in ('catalogue', 'reproductibilite', 'distribution')}, ensure_ascii=False)[:600])
    print('attentes :', res['attentes_touristiques']['conformes'], 'conformes,', res['attentes_touristiques']['non_conformes'], 'non conformes')


def graphiques(N, res):
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
    except ImportError:
        return
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.hist(N, bins=[i / 2 for i in range(21)], color='#011A48', edgecolor='white')
    ax.axvline(BON, color='#FFC400', lw=2, label='bon mois (7,6)')
    ax.set_xlabel('Note MeteoScore M4 (/10)')
    ax.set_ylabel('Mois (destination × mois)')
    ax.set_title(f'Distribution des {len(N)} notes mensuelles')
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT / 'distribution-notes.png', dpi=110)
    plt.close(fig)
    s = res['sensibilite']
    cles = list(s)
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(cles, [s[k]['ecart_moyen'] for k in cles], color='#011A48')
    ax.set_xlabel('Écart moyen de note (points /10)')
    ax.set_title('Sensibilité de M4 aux perturbations des données')
    fig.tight_layout()
    fig.savefig(OUT / 'sensibilite.png', dpi=110)
    plt.close(fig)


if __name__ == '__main__':
    main()

"""Pages « Risque météo de votre séjour » (/risque-meteo-sejour) et « Comparer des destinations
aux mêmes dates » (/comparer-destinations-meteo).

Pour une destination, une date d'arrivée et une durée (2 à 31 jours), montre ce qu'ont donné les
années 2016 à 2025 aux mêmes dates : jours de pluie, fortes pluies, plus longue série pluvieuse,
année par année, et le même calcul en décalant l'arrivée d'une ou deux semaines.

Une logique, deux exécutions : calcul() et rendu() ici écrivent l'exemple de la page (ce que lit
Google) ; js/risque-sejour.js refait le même calcul dans le navigateur.
tests/test_risque_sejour.py compare les deux sorties.

Données : data/weekly/<slug>.json (précipitations quotidiennes ERA5 via Open-Meteo). Jour de pluie :
seuil du mois recalé sur les stations, le même que lib/date_engine.py ; « plutôt sec » : même limite
que le moteur (au plus un jour de pluie par semaine de séjour, arrondi). Écrit donnees/risque/<slug>.json.
"""
import csv
import datetime as dt
import json
import math
from pathlib import Path

from lib.charte import entete, fiche_annuelle, lire, pied, tete, version
from lib.engine_render import esc
from lib.moteur_page import css_page
from lib.sites import site_url

ROOT = Path(__file__).resolve().parent.parent
URL = '/risque-meteo-sejour'
URL_COMP = '/comparer-destinations-meteo'
EXEMPLE_COMP = (('canaries', 'marrakech', 'madere', 'malte'), '02-12', 8)
MAX_COMP = 4
FORTE = 10.0  # mm en une journée
# Journée agréable : sans pluie et entre 20 et 31 °C l'après-midi (le confort de la note MeteoGo y vaut au
# moins les deux tiers de son maximum, voir scoring.t_ideal). Séjour favorable : au moins 70 % de journées
# agréables (5 sur 7). Forte chaleur : 33 °C ou plus (début de la retenue « chaleur » de la note).
AGREABLE = (20, 31)
CHAUD = 33
DUREE_MAX = 31
EXEMPLE = ('lisbonne', '05-08', 7)
MOIS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre',
        'novembre', 'décembre']
JM = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def lien(slug, mois=None, n=7):
    """Adresse de l'outil pour une destination (et un mois : arrivée le 1er)."""
    return f'{URL}?d={slug}' + (f'&a={mois + 1:02d}-01&n={n}' if mois is not None else '')


_DISPO = {}


def disponible(slug):
    """L'outil a-t-il les données de cette destination (mêmes règles que ecrire_donnees) ?"""
    if slug not in _DISPO:
        f = ROOT / 'data' / 'weekly' / f'{slug}.json'
        _DISPO[slug] = f.exists() and donnees_destination(json.loads(f.read_text(encoding='utf-8'))) is not None
    return _DISPO[slug]


def paragraphe(slug, mois=None):
    """Lien des fiches vers l'outil (rien si la destination n'a pas l'historique jour par jour)."""
    if not disponible(slug):
        return ''
    return (f'<p class="fi-cle fi-outil">Vous avez déjà vos dates ? <a href="{esc(lien(slug, mois))}">'
            'Voyez le risque de pluie jour par jour, année par année</a>.</p>')


# ── Calcul (identique à js/risque-sejour.js) ────────────────────────────────

def wilson(k, n, z=1.96):
    """Intervalle de Wilson à 95 % de k succès sur n, en % arrondis (même calcul que js/risque-sejour.js).
    Audit du 15/12/2026 : 6 saisons sur 10 couvrent en réalité de 31 à 83 %."""
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    e = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / (1 + z * z / n)
    return _arr(max(0.0, c - e) * 100), _arr(min(1.0, c + e) * 100)


def _precision(R):
    a, b = wilson(R['secs'], R['n'])
    return (f'<p class="rs-precision">Sur {R["n"]} années seulement, ces proportions restent indicatives : '
            f'« {_annees(R["secs"])} sur {R["n"]} » correspond à une chance de séjour plutôt sec comprise à peu près '
            f'entre {a} et {b} % (intervalle de confiance à 95 %).</p>')


def _arr(x):
    return math.floor(x + 0.5 + 1e-9)


def f1(x):
    v = math.floor(x * 10 + 0.5 + 1e-9) / 10
    return (str(int(v)) if v == int(v) else f'{v:.1f}').replace('.', ',')


def doy(m, j):
    return sum(JM[:m]) + min(j, JM[m]) - 1


def libelle(n):
    n %= 365
    m = 0
    while n >= JM[m]:
        n -= JM[m]
        m += 1
    return f'{n + 1} {MOIS[m]}'


def _annees(n):
    return f'{n} année' + ('s' if n > 1 else '')


def _jours(n):
    return f'{n} jour' + ('s' if n > 1 else '')


def limite(n):
    """« Plutôt sec » : au plus 2 jours de pluie sur 7, la règle du moteur (lib/date_engine.window) et des fiches."""
    return max(1, _arr(2 * n / 7))


def _sejours(D, d, n):
    r = []
    na = len(D['j'])
    for a in range(na):
        s, ok = '', True
        for i in range(n):
            k = d + i
            aa = a + k // 365
            if aa >= na or D['j'][aa][k % 365] == '.':
                ok = False
                break
            s += D['j'][aa][k % 365]
        if ok:
            t = [D['t'][a + (d + i) // 365][(d + i) % 365] for i in range(n)] if 't' in D else None
            r.append({'annee': D['y0'] + a, 'j': s, 't': t})
    return r


def calcul(D, d, n):
    B = []
    for s in _sejours(D, d, n):
        p = f = serie = mx = 0
        for c in s['j']:
            if c != '0':
                p += 1
                serie += 1
                mx = max(mx, serie)
            else:
                serie = 0
            if c == '2':
                f += 1
        if s['t'] is not None:
            s['agr'] = sum(1 for c, t in zip(s['j'], s['t']) if c == '0' and AGREABLE[0] <= t <= AGREABLE[1])
            s['chaud'] = sum(1 for t in s['t'] if t >= CHAUD)
        B.append({**s, 'pluie': p, 'forte': f, 'serie': mx})
    if len(B) < 6:
        return None
    lim = limite(n)
    pire = B[0]
    for b in B:
        if b['serie'] > pire['serie']:
            pire = b
    tx = sum(D['tx'][min(51, ((d + i) % 365) // 7)] for i in range(n)) / n
    P = [b['pluie'] for b in B]
    R = {'B': B, 'n': len(B), 'moy': sum(P) / len(B), 'mn': min(P), 'mx': max(P), 'lim': lim,
         'secs': sum(1 for b in B if b['pluie'] <= lim), 'fortes': sum(1 for b in B if b['forte'] > 0),
         'pire': pire, 'tx': tx, 'temp': B[0]['t'] is not None}
    if R['temp']:
        R['fav_min'] = -(-7 * n // 10)
        R['agr'] = sum(b['agr'] for b in B) / len(B)
        R['fav'] = sum(1 for b in B if b['agr'] >= R['fav_min'])
        R['chaud'] = sum(b['chaud'] for b in B) / len(B)
    return R


def niveau(part):
    if part < 0.15:
        return 'faible', 'rs-faible'
    if part < 0.35:
        return 'modéré', 'rs-modere'
    return 'élevé', 'rs-eleve'


def _an(a, croise):
    return f'{a}-{str(a + 1)[2:]}' if croise else str(a)


def rendu(dest, D, d, n, debut=None):
    """debut : libellé du premier jour quand il diffère du calendrier de 365 jours (29 février, données du 28)."""
    R = calcul(D, d, n)
    if not R:
        return '<p>Pas assez d’années complètes pour ces dates.</p>'
    nv = niveau(R['moy'] / n)
    croise = d + n - 1 >= 365
    h = (f'<div class="rs-verdict {nv[1]}"><p class="rs-niveau">Risque de pluie : <strong>{nv[0]}</strong> '
         f'<small>({_arr(R["moy"] / n * 100)} % des jours)</small></p>'
         f'<p>Du {debut or libelle(d)} au {libelle(d + n - 1)} {esc(dest["a"])} {esc(dest["n"])}, on a compté en moyenne <strong>'
         f'{f1(R["moy"])} jour{"s" if R["moy"] >= 2 else ""} de pluie sur {n}</strong> au cours des {R["n"]} dernières années'
         + ('' if R['mn'] == R['mx'] else f' (de {R["mn"]} à {R["mx"]} selon les années)') + '.</p></div>'
         '<ul class="rs-chiffres">'
         f'<li><strong>{_annees(R["secs"])} sur {R["n"]}</strong> : séjour plutôt sec (au plus {_jours(R["lim"])} de pluie)</li>'
         f'<li><strong>{_annees(R["fortes"])} sur {R["n"]}</strong> : au moins une forte pluie (10 mm ou plus en une journée)</li>'
         f'<li>Plus longue série de jours de pluie : <strong>{_jours(R["pire"]["serie"])}</strong> ({_an(R["pire"]["annee"], croise)})</li>'
         f'<li>Après-midi vers <strong>{_arr(R["tx"])} °C</strong> en moyenne</li>'
         + (f'<li><strong>{f1(R["agr"])} journée{"s" if R["agr"] >= 2 else ""} agréable{"s" if R["agr"] >= 2 else ""} sur {n}</strong> '
            f'en moyenne (sans pluie, entre {AGREABLE[0]} et {AGREABLE[1]} °C l’après-midi)</li>'
            f'<li><strong>{_annees(R["fav"])} sur {R["n"]}</strong> : séjour favorable (au moins {R["fav_min"]} journées agréables sur {n})</li>'
            + (f'<li>Fortes chaleurs ({CHAUD} °C ou plus) : <strong>{f1(R["chaud"])} jour{"s" if R["chaud"] >= 2 else ""}</strong> en moyenne</li>'
               if R['chaud'] > 0 else '') if R['temp'] else '')
         + '</ul>' + _precision(R) +
         '<h2 class="rs-h2">Année par année</h2><div class="rs-grille">')
    for b in R['B']:
        h += f'<div class="rs-ligne"><span class="rs-an">{_an(b["annee"], croise)}</span><span class="rs-cases">'
        for i, c in enumerate(b['j']):
            t = 'forte pluie' if c == '2' else ('pluie' if c == '1' else 'sec')
            tc = f', {b["t"][i]} °C' if b['t'] is not None else ''
            h += f'<i class="rs-c{c}" title="{libelle(d + i)} {b["annee"] + (d + i) // 365} : {t}{tc}"></i>'
        h += f'</span><span class="rs-total">{_jours(b["pluie"])}</span></div>'
    h += ('</div><p class="rs-legende"><i class="rs-c0"></i> sec <i class="rs-c1"></i> pluie <i class="rs-c2"></i> forte pluie (10 mm ou plus)</p>'
          '<h2 class="rs-h2">En décalant le séjour</h2><table class="rs-decalage"><thead><tr><th>Arrivée</th><th>Jours de pluie (moyenne)</th>'
          '<th>Années plutôt sèches</th>' + ('<th>Séjours favorables</th>' if R['temp'] else '') + '</tr></thead><tbody>')
    for o in (-14, -7, 0, 7, 14):
        X = calcul(D, (d + o + 365) % 365, n)
        if not X:
            continue
        nom = 'vos dates' if o == 0 else ('+' if o > 0 else '−') + str(abs(o) // 7) + ' semaine' + ('s' if abs(o) > 7 else '')
        cl = ' class="rs-vous"' if o == 0 else ''
        h += (f'<tr{cl}><td>{libelle(d + o)} <small>({nom})</small></td><td>'
              f'{f1(X["moy"])} sur {n}</td><td>{X["secs"]} sur {X["n"]}</td>'
              + (f'<td>{X["fav"]} sur {X["n"]}</td>' if R['temp'] else '') + '</tr>')
    h += ('</tbody></table>'
          '<p class="rs-note">Ce n’est pas une prévision : c’est ce qu’ont donné les années 2016 à 2025 aux mêmes dates. '
          'Sur dix années, un écart d’une ou deux années entre deux périodes ne veut pas dire grand-chose. '
          'Jour de pluie : même seuil que le reste du site, recalé mois par mois sur les stations météo. '
          + ('Température jour par jour : réanalyse MERRA-2 (NASA POWER), recalée sur les moyennes mensuelles du site. '
             if R['temp'] else '')
          + f'Voir aussi <a href="{esc(dest["u"])}">la fiche complète</a>.</p>')
    return h


def mois_du_jour(i):
    m = 0
    while i >= JM[m]:
        i -= JM[m]
        m += 1
    return m


def note_periode(D, d, n):
    """Note MeteoGo de la période : moyenne des notes du mois de chaque jour (comme le moteur)."""
    return sum(D['s'][mois_du_jour((d + i) % 365)] for i in range(n)) / n


def comparer(dests, Ds, d, n, debut=None):
    """Tableau des destinations aux mêmes dates, de la meilleure note à la moins bonne."""
    L = []
    for x, D in zip(dests, Ds):
        R = calcul(D, d, n)
        if R:
            L.append({'x': x, 'R': R, 'note': note_periode(D, d, n), 'plage': moyenne_periode(D.get('b'), d, n),
                      'mer': moyenne_periode(D.get('m'), d, n)})
    if not L:
        return '<p>Pas assez d’années complètes pour ces dates.</p>'
    L.sort(key=lambda t: (-_r10(t['note']), t['R']['moy'], t['x']['s']))
    croise = d + n - 1 >= 365
    h = (f'<p class="rc-periode">Du {debut or libelle(d)} au {libelle(d + n - 1)}, {n} jours, '
         f'années {"2016-17 à 2024-25" if croise else "2016 à 2025"}.</p>' + verdict(L, n) +
         '<div class="rc-defil"><table class="rc-table"><thead><tr><th>Destination</th><th>Note MeteoGo</th><th>Note plage</th>'
         '<th>Après-midi</th><th>Mer</th><th>Jours de pluie</th><th>Séjours plutôt secs</th><th>Séjours favorables</th><th>Au moins une forte pluie</th>'
         '<th>Vol depuis Paris</th><th><span class="rc-cache">Détail</span></th></tr></thead><tbody>')
    for t in L:
        x, R, note = t['x'], t['R'], t['note']
        nv = niveau(R['moy'] / n)
        h += (f'<tr><th scope="row"><a href="{esc(x["u"])}">{esc(x["n"])}</a></th>'
              f'<td data-l="Note MeteoGo"><span class="rc-note">{f1(note)}</span>/10</td>'
              + (f'<td data-l="Note plage">{f1(t["plage"])}/10</td>' if t['plage'] is not None else '<td data-l="Note plage">–</td>')
              + f'<td data-l="Après-midi">{_arr(R["tx"])} °C</td>'
              + (f'<td data-l="Mer">{_arr(t["mer"])} °C</td>' if t['mer'] is not None else '<td data-l="Mer">–</td>')
              + f'<td data-l="Jours de pluie"><span class="rc-pastille {nv[1]}">{f1(R["moy"])} sur {n}</span></td>'
              f'<td data-l="Séjours plutôt secs"><strong>{R["secs"]} sur {R["n"]}</strong> <small>({_arr(R["secs"] / R["n"] * 100)} %)</small></td>'
              + (f'<td data-l="Séjours favorables">{R["fav"]} sur {R["n"]}</td>' if R['temp']
                 else '<td data-l="Séjours favorables">–</td>')
              + f'<td data-l="Au moins une forte pluie">{R["fortes"]} sur {R["n"]}</td>'
              f'<td data-l="Vol depuis Paris">≈ {esc(x.get("v", "–"))}</td>'
              f'<td class="rc-detail"><a href="{URL}?d={x["s"]}&amp;a={_mmjj(d)}&amp;n={n}">Jour par jour</a></td></tr>')
    h += ('</tbody></table></div>'
          '<p class="rs-note">Note MeteoGo et note plage : moyennes des notes mensuelles sur les jours du séjour, comme dans « Où partir » ; '
          '« – » : donnée absente (pas de mer, par exemple), jamais comptée comme zéro. Vol : direct, estimé depuis Paris. '
          f'Séjour plutôt sec : au plus {_jours(limite(n))} de pluie, la même règle que le moteur. '
          f'Séjour favorable : au moins {-(-7 * n // 10)} journées agréables sur {n} (sans pluie, entre {AGREABLE[0]} et {AGREABLE[1]} °C). '
          'Ce n’est pas une prévision : c’est ce qu’ont donné les années 2016 à 2025 aux mêmes dates ; sur dix années, '
          'un écart d’une ou deux années ne veut pas dire grand-chose.</p>')
    return h


def duree_vol(r):
    """Vol direct estimé depuis Paris (même formule que les fiches et le moteur), texte « 2 h 15 »."""
    from lib.date_engine import _hav, flight_h
    h = flight_h(_hav(48.8566, 2.3522, float(r['lat']), float(r['lon'])))
    t = math.floor(h * 12 + 0.5) * 5
    return f'{t // 60} h {t % 60:02d}'


def moyenne_periode(V, d, n):
    """Moyenne d'une valeur mensuelle sur les jours du séjour ; None si la destination n'a pas cette donnée."""
    if not V:
        return None
    return sum(V[mois_du_jour((d + i) % 365)] for i in range(n)) / n


def _r10(x):
    return math.floor(x * 10 + 0.5 + 1e-9)


def _raisons(a, b, n, plage):
    """Pourquoi a l'emporte sur b : écarts nets de pluie, de mer (plage) et de température de l'après-midi."""
    r = []
    if plage and a['mer'] is not None and b['mer'] is not None and _arr(a['mer']) - _arr(b['mer']) >= 1:
        r.append(f'mer plus chaude ({_arr(a["mer"])} °C contre {_arr(b["mer"])} °C)')
    if b['R']['moy'] - a['R']['moy'] >= 0.5:
        r.append(f'moins de jours de pluie ({f1(a["R"]["moy"])} contre {f1(b["R"]["moy"])} sur {n})')
    if abs(_arr(a['R']['tx']) - _arr(b['R']['tx'])) >= 2:
        r.append(f'après-midi à {_arr(a["R"]["tx"])} °C contre {_arr(b["R"]["tx"])} °C')
    if not r:
        r.append('un meilleur équilibre entre chaleur, pluie et soleil')
    return ', '.join(r)


def _gagnant(L, cle, n, titre, plage):
    P = sorted([t for t in L if t[cle] is not None], key=lambda t: (-_r10(t[cle]), t['R']['moy'], t['x']['s']))
    if len(P) < 2:
        return ''
    a, b = P[0], P[1]
    if _r10(a[cle]) == _r10(b[cle]):
        return (f'<li><strong>{titre} :</strong> égalité entre {esc(a["x"]["n"])} et {esc(b["x"]["n"])} '
                f'({f1(a[cle])}/10).</li>')
    return (f'<li><strong>{titre} : {esc(a["x"]["n"])}</strong> ({f1(a[cle])}/10) devant {esc(b["x"]["n"])} '
            f'({f1(b[cle])}/10) : {_raisons(a, b, n, plage)}.</li>')


def verdict(L, n):
    """« Qui l'emporte ? » : gagnant par usage (météo générale, plage), indépendant de l'ordre de saisie."""
    if len(L) < 2:
        return ''
    g = _gagnant(L, 'note', n, 'Météo générale', False)
    p = _gagnant(L, 'plage', n, 'Plage', True)
    sans = [t['x']['n'] for t in L if t['plage'] is None]
    h = '<div class="rc-verdict"><p class="rc-verdict-titre">Qui l’emporte ?</p><ul>' + g + p + '</ul>'
    PG = sorted([t for t in L if t['note'] is not None], key=lambda t: (-_r10(t['note']), t['R']['moy'], t['x']['s']))
    PP = sorted([t for t in L if t['plage'] is not None], key=lambda t: (-_r10(t['plage']), t['R']['moy'], t['x']['s']))
    if p and len(PP) >= 2 and _r10(PP[0]['plage']) != _r10(PP[1]['plage']) and PG[0]['x']['s'] != PP[0]['x']['s']:
        h += '<p>Le gagnant change selon le projet : la note plage tient compte de la mer et des vagues, la note générale non.</p>'
    if sans and p:
        h += f'<p class="rs-note">Pas de note plage pour {esc(", ".join(sans))} (destination non côtière).</p>'
    return h + '</div>'


def _mmjj(d):
    m = mois_du_jour(d % 365)
    return f'{m + 1:02d}-{d % 365 - sum(JM[:m]) + 1:02d}'


# ── Données ─────────────────────────────────────────────────────────────────

def donnees_destination(w):
    """Résumé publié d'un fichier data/weekly : une chaîne de 365 jours par année complète."""
    p = w.get('precip_daily') or {}
    if not p.get('values'):
        return None
    # seuil vide = aucun jour de pluie à la station ce mois-là (voir lib/date_engine.py)
    seuil = {int(k): (float(v) if v is not None else float('inf')) for k, v in w['rain_threshold_mm'].items()}
    d0 = dt.date.fromisoformat(p['start'])
    annees = {}
    for i, v in enumerate(p['values']):
        d = d0 + dt.timedelta(days=i)
        if d.month == 2 and d.day == 29:
            continue
        c = '.' if v is None else ('2' if v >= FORTE else ('1' if v >= seuil[d.month] else '0'))
        annees.setdefault(d.year, []).append(c)
    annees = {a: ''.join(j) for a, j in annees.items() if len(j) == 365}
    if len(annees) < 8:
        return None
    y0 = min(annees)
    if sorted(annees) != list(range(y0, y0 + len(annees))):
        return None
    tx = [x.get('tmax') for x in w.get('weeks', [])]
    if len(tx) != 52 or any(t is None for t in tx):
        return None
    return {'y0': y0, 'j': [annees[a] for a in sorted(annees)], 'tx': tx}


def temperatures(w, tmax_mois, y0, n_annees):
    """Température de l'après-midi jour par jour (°C entiers), une liste de 365 valeurs par année.

    Série NASA POWER (MERRA-2, clé tmax_daily_power, scripts/fetch_tmax_power.py) recalée mois par mois
    sur la température publiée (tmax_mois[m], climate.csv) : on garde ses variations d'un jour à
    l'autre, pas son niveau. Une valeur absente prend celle de la veille."""
    p = w.get('tmax_daily_power') or {}
    if not p.get('values') or None in tmax_mois:
        return None
    d0 = dt.date.fromisoformat(p['start'])
    jours, somme, nb = [], [0.0] * 12, [0] * 12
    prec = None
    for i, v in enumerate(p['values']):
        d = d0 + dt.timedelta(days=i)
        if d.month == 2 and d.day == 29:
            continue
        v = prec if v is None else v
        prec = v
        if v is None:
            return None
        jours.append((d.year, d.month - 1, v))
        somme[d.month - 1] += v
        nb[d.month - 1] += 1
    if 0 in nb:
        return None
    ecart = [tmax_mois[m] - somme[m] / nb[m] for m in range(12)]
    par = {}
    for a, m, v in jours:
        par.setdefault(a, []).append(math.floor(v + ecart[m] + 0.5))
    if any(len(par.get(a, [])) != 365 for a in range(y0, y0 + n_annees)):
        return None
    return [par[a] for a in range(y0, y0 + n_annees)]


def _destinations():
    return {r['slug_fr']: r for r in csv.DictReader(open(ROOT / 'data' / 'destinations.csv', encoding='utf-8-sig'))}


def ecrire_donnees():
    """Écrit donnees/risque/<slug>.json ; renvoie la liste des destinations (pour la page)."""
    dest = _destinations()
    out = ROOT / 'donnees' / 'risque'
    out.mkdir(parents=True, exist_ok=True)
    for f in out.glob('*.json'):
        f.unlink()
    liste, cache = [], {}
    notes, tmax, plage, mer = {}, {}, {}, {}
    for r in csv.DictReader(open(ROOT / 'data' / 'climate.csv', encoding='utf-8')):
        m = int(r['mois_num']) - 1
        notes.setdefault(r['slug'], [None] * 12)[m] = round(float(r['score']), 1)
        tmax.setdefault(r['slug'], [None] * 12)[m] = float(r['tmax'])
        plage.setdefault(r['slug'], [None] * 12)[m] = float(r['beach_score']) if r.get('beach_score', '').strip() else None
        mer.setdefault(r['slug'], [None] * 12)[m] = float(r['sea_temp']) if r.get('sea_temp', '').strip() else None
    notes = {k: v for k, v in notes.items() if None not in v}
    for f in sorted((ROOT / 'data' / 'weekly').glob('*.json')):
        s = f.stem
        if s not in dest:
            continue
        w = json.loads(f.read_text(encoding='utf-8'))
        D = donnees_destination(w)
        if not D or s not in notes:
            continue
        D['s'] = notes[s]
        if None not in plage[s]:
            D['b'] = plage[s]
        if None not in mer[s]:
            D['m'] = mer[s]
        T = temperatures(w, tmax[s], D['y0'], len(D['j']))
        if T:
            D['t'] = T
        (out / f'{s}.json').write_text(json.dumps(D, separators=(',', ':')), encoding='utf-8')
        r = dest[s]
        nom, pays = r['nom_bare'], r['pays']
        liste.append({'s': s, 'n': nom, 'l': nom if nom == pays else f'{nom} ({pays})',
                      'a': r['prep_fr'] or 'à', 'u': fiche_annuelle(s), 'v': duree_vol(r)})
        cache[s] = D
    liste.sort(key=lambda x: x['l'].lower())
    return liste, cache


# ── Page ───────────────────────────────────────────────────────────────────

CSS = '''
.rs-form{display:grid;grid-template-columns:2fr 1fr 1fr auto;gap:10px;align-items:end;background:#fff;border:2px solid var(--marine,#011A48);border-radius:20px;padding:16px}
.rs-form label{display:block;font-size:13px;font-weight:700;margin-bottom:4px}
.rs-form input,.rs-form select{width:100%;font:inherit;padding:8px 10px;border:1.5px solid #9aa3b5;border-radius:10px;box-sizing:border-box;background:#fff}
.rs-form button{font:inherit;font-weight:700;padding:9px 18px;border:0;border-radius:999px;background:var(--marine,#011A48);color:#fff;cursor:pointer}
#rs-resultat{margin-top:18px}
.rs-precision{font-size:14px;color:var(--gris);margin:4px 0 14px}
.rs-verdict{border-radius:18px;padding:14px 18px;margin-bottom:12px}
.rs-verdict p{margin:0 0 6px}.rs-niveau{font-size:20px}.rs-niveau small{font-size:14px}
.rs-faible{background:#dff5e4}.rs-modere{background:#fff1cc}.rs-eleve{background:#fde0dc}
.rs-chiffres{margin:0 0 16px;padding-left:20px}.rs-chiffres li{margin:4px 0}
.rs-grille{display:grid;gap:4px;margin:8px 0}
.rs-ligne{display:grid;grid-template-columns:4em auto 1fr;gap:8px;align-items:center;font-size:13px}
.rs-cases{display:flex;flex-wrap:wrap;gap:2px}
.rs-cases i,.rs-legende i{display:inline-block;width:16px;height:16px;border-radius:4px}
.rs-c0{background:#f3c94b}.rs-c1{background:#8fb3e0}.rs-c2{background:#1f4f9c}
.rs-legende{font-size:13px}.rs-legende i{vertical-align:-3px;margin:0 3px 0 10px}
.rs-total{color:#5b6478}
.rs-decalage{border-collapse:collapse;width:100%;font-size:14px;margin:6px 0 12px}
.rs-decalage th,.rs-decalage td{text-align:left;padding:6px 8px;border-bottom:1px solid #e2e5ec}
.rs-vous{font-weight:700;background:#f2f5fb}
.rs-note{font-size:13px;color:#5b6478}
.rs-h2{font-size:19px;margin:20px 0 8px}
.rc-form{grid-template-columns:repeat(4,1fr)}
.rc-form .rc-dates{grid-column:1/-1;display:grid;grid-template-columns:1fr 1fr auto;gap:10px;align-items:end}
.rc-periode{font-weight:700;margin:0 0 8px}
.rc-defil{overflow-x:auto;position:relative}
@media (min-width:641px){.rc-table{min-width:980px}.rc-table td{white-space:nowrap}}
.rc-table{border-collapse:collapse;width:100%;font-size:15px}
.rc-table th,.rc-table td{text-align:left;padding:10px 8px;border-bottom:1px solid #e2e5ec;vertical-align:middle}
.rc-table thead th{font-size:13px;color:#5b6478}
.rc-note{font:800 20px/1 var(--titre,inherit)}
.rc-pastille{display:inline-block;border-radius:999px;padding:3px 10px}
.rc-cache{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
.rs-autre{margin:14px 0 0;font-weight:700}
.rc-verdict{background:#f2f5fb;border-radius:18px;padding:12px 18px;margin:0 0 14px}.rc-verdict-titre{font-weight:800;margin:0 0 6px}.rc-verdict ul{margin:0 0 6px;padding-left:20px}.rc-verdict li{margin:4px 0}.rc-verdict p{margin:4px 0}
@media (max-width:640px){.rc-table thead{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
.rc-table,.rc-table tbody,.rc-table tr,.rc-table th,.rc-table td{display:block}
.rc-table tr{border:1.5px solid #e2e5ec;border-radius:16px;padding:10px 12px;margin-bottom:10px}
.rc-table th,.rc-table td{border:0;padding:3px 0}.rc-table th{font-size:18px}
.rc-table td[data-l]{text-align:right}
.rc-table td[data-l]::before{content:attr(data-l);float:left;color:#5b6478;font-size:13px;margin-top:2px}
.rc-form{grid-template-columns:1fr 1fr}.rc-form .rc-dates{grid-template-columns:1fr 1fr}.rc-form .rc-dates button{grid-column:1/-1}}
@media (max-width:640px){.rs-form{grid-template-columns:1fr 1fr}.rs-form .rs-l-dest{grid-column:1/-1}.rs-form button{grid-column:1/-1}.rs-cases i{width:12px;height:12px}}
'''


def _date_exemple(mmdd, aujourdhui=None):
    t = aujourdhui or dt.date.today()
    m, j = int(mmdd[:2]), int(mmdd[3:])
    y = t.year + (1 if (m, j) < (t.month, t.day) else 0)
    return f'{y}-{mmdd}'


def page(liste, cache):
    s, a, n = EXEMPLE
    ex = next(x for x in liste if x['s'] == s)
    resultat = rendu(ex, cache[s], doy(int(a[:2]) - 1, int(a[3:])), n)
    durees = ''.join(f'<option value="{k}"{" selected" if k == n else ""}>{k} jours</option>' for k in range(2, DUREE_MAX + 1))
    options = ''.join(f'<option value="{esc(x["l"])}"></option>' for x in liste)
    titre = 'Risque météo de votre séjour : vos dates, rejouées sur 10 ans'
    desc = ('Combien de jours de pluie à vos dates exactes ? Les années 2016 à 2025 rejouées jour par jour, '
            f'pour {len(liste)} destinations, et l’effet d’un départ une ou deux semaines plus tôt ou plus tard.')
    css = css_page() + '\n' + lire(ROOT / 'templates' / 'fiche' / 'fiche.css') + CSS
    liste_js = json.dumps(liste, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    corps = f"""<body>
<div class="mg-haut">
<div class="mg-conteneur">
{entete(0)}
<main id="contenu">
<h1 class="mg-titre mg-penche fi-titre">Risque météo de votre séjour</h1>
<div class="fi-verdict"><p><strong>Vos dates exactes, rejouées sur les 10 dernières années.</strong></p>
<p>Une moyenne mensuelle ne dit pas si votre semaine sera arrosée. Ici, on regarde ce qu’il s’est vraiment passé aux mêmes dates, année par année.</p></div>
</main>
</div>
</div>
<section class="mg-section">
<div class="mg-conteneur">
<form id="rs-form" class="rs-form">
<div class="rs-l-dest"><label for="rs-dest">Destination</label><input id="rs-dest" list="rs-dests" value="{esc(ex['l'])}" autocomplete="off" required></div>
<div><label for="rs-date">Arrivée</label><input id="rs-date" type="date" value="{_date_exemple(a)}" required></div>
<div><label for="rs-duree">Durée</label><select id="rs-duree">{durees}</select></div>
<button type="submit">Voir</button>
<datalist id="rs-dests">{options}</datalist>
</form>
<div id="rs-resultat" aria-live="polite">{resultat}</div>
<p class="rs-autre"><a id="rs-comparer" href="{URL_COMP}?c={s}&amp;a={a}&amp;n={n}">Comparer avec d’autres destinations aux mêmes dates</a></p>
<p class="fi-note-tableau">{len(liste)} destinations disponibles : celles dont l’historique jour par jour est collecté. L’année de la date d’arrivée n’est pas prise en compte. Précipitations quotidiennes de la réanalyse ERA5 (Copernicus, ECMWF), via Open-Meteo.</p>
</div>
</section>
<script type="application/json" id="rs-liste">{liste_js}</script>
<script src="/js/risque-sejour.js?v={version(ROOT / 'js' / 'risque-sejour.js')}" defer></script>
{pied()}
</body>
</html>"""
    return tete(titre, desc, site_url() + URL, titre, [], css) + corps


def page_comparer(liste, cache):
    slugs, a, n = EXEMPLE_COMP
    par = {x['s']: x for x in liste}
    ex = [par[s] for s in slugs]
    resultat = comparer(ex, [cache[s] for s in slugs], doy(int(a[:2]) - 1, int(a[3:])), n)
    durees = ''.join(f'<option value="{k}"{" selected" if k == n else ""}>{k} jours</option>' for k in range(2, DUREE_MAX + 1))
    options = ''.join(f'<option value="{esc(x["l"])}"></option>' for x in liste)
    champs = ''.join(
        f'<div><label for="rc-d{i}">Destination {i + 1}</label><input id="rc-d{i}" list="rs-dests" '
        f'value="{esc(ex[i]["l"]) if i < len(ex) else ""}" autocomplete="off"{" required" if i < 2 else ""}></div>'
        for i in range(MAX_COMP))
    titre = 'Comparer des destinations aux mêmes dates : pluie et note météo sur 10 ans'
    desc = ('Canaries, Marrakech, Madère ou Malte ? Comparez jusqu’à quatre destinations pour vos dates exactes : '
            'note MeteoGo, température, jours de pluie et séjours plutôt secs de 2016 à 2025.')
    css = css_page() + '\n' + lire(ROOT / 'templates' / 'fiche' / 'fiche.css') + CSS
    liste_js = json.dumps(liste, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    corps = f"""<body>
<div class="mg-haut">
<div class="mg-conteneur">
{entete(0)}
<main id="contenu">
<h1 class="mg-titre mg-penche fi-titre">Comparer des destinations aux mêmes dates</h1>
<div class="fi-verdict"><p><strong>Plusieurs idées pour les mêmes vacances ? Mettez-les côte à côte.</strong></p>
<p>Pour vos dates exactes : la note MeteoGo, la température de l’après-midi et ce qu’ont donné les dix dernières années côté pluie.</p></div>
</main>
</div>
</div>
<section class="mg-section">
<div class="mg-conteneur">
<form id="rc-form" class="rs-form rc-form">
{champs}
<div class="rc-dates"><div><label for="rs-date">Arrivée</label><input id="rs-date" type="date" value="{_date_exemple(a)}" required></div>
<div><label for="rs-duree">Durée</label><select id="rs-duree">{durees}</select></div>
<button type="submit">Comparer</button></div>
<datalist id="rs-dests">{options}</datalist>
</form>
<div id="rs-resultat" aria-live="polite">{resultat}</div>
<p class="fi-note-tableau">{len(liste)} destinations disponibles : celles dont l’historique jour par jour est collecté. L’année de la date d’arrivée n’est pas prise en compte. Précipitations quotidiennes de la réanalyse ERA5 (Copernicus, ECMWF), via Open-Meteo.</p>
</div>
</section>
<script type="application/json" id="rs-liste">{liste_js}</script>
<script src="/js/risque-sejour.js?v={version(ROOT / 'js' / 'risque-sejour.js')}" defer></script>
{pied()}
</body>
</html>"""
    return tete(titre, desc, site_url() + URL_COMP, titre, [], css) + corps


def ecrire():
    liste, cache = ecrire_donnees()
    (ROOT / 'risque-meteo-sejour.html').write_text(page(liste, cache), encoding='utf-8')
    (ROOT / 'comparer-destinations-meteo.html').write_text(page_comparer(liste, cache), encoding='utf-8')
    print(f'✅ Risque météo d’un séjour et comparateur : {len(liste)} destinations')

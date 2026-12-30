"""
Page « Où partir au soleil toute l'année ? » (meilleures-destinations-meteo).

Même données que le moteur par dates (engine/data-v1.json), mais à l'échelle de
l'année : score annuel, nombre de bons mois, frise des 12 mois, vrais chiffres
annuels (et non ceux du meilleur mois, comme l'ancienne page).
Miroir exact de js/annual-engine.js : toute modification doit être faite dans
les deux fichiers.
"""
from lib.date_engine import I18N, PAGE, UC_KEY, UC_MTN, _hav, flight_h, drop_parents
from lib.engine_render import _EMOJI, fmt, R

GOOD = 7.6   # niveau « Très bien » de la légende de la carte

A18N = {
    'fr': {
        'mi': ['J', 'F', 'M', 'A', 'M', 'J', 'J', 'A', 'S', 'O', 'N', 'D'],
        'sorts': {'score': 'Score annuel', 'regular': 'Régularité (bons mois)', 'near': 'Les plus proches', 'cheap': 'Les moins chères sur place'},
        'good_opts': [[0, 'Peu importe'], [6, '6 mois et plus'], [9, '9 mois et plus'], [12, 'Les 12 mois']],
        't': {
            'top': 'Top {n} · {uc}{reg} · toute l’année',
            'count': '{k} destinations sur {n} analysées correspondent à vos critères.',
            'count1': '{k} destination sur {n} analysées correspond à vos critères.',
            'empty': 'Aucune destination ne correspond. Élargissez l’éloignement, élargissez la région ou baissez le nombre de bons mois demandé.',
            'f_regular': 'La plus régulière', 'f_near': 'La plus proche toute l’année', 'f_cheap': 'La moins chère toute l’année',
            'f_europe': 'La meilleure en Europe (îles comprises)', 'f_best': 'Le meilleur score', 'f_near_m': 'La plus proche', 'f_cheap_m': 'La moins chère',
            'fd_regular': '{g} bons mois sur 12, score annuel {s}/10, {h}.',
            'fd_near': '{h} depuis {dep}, {g} bons mois sur 12.',
            'fd_cheap': 'Budget {b}, {g} bons mois sur 12.',
            'fd_europe': '{g} bons mois sur 12, maximales de {t1} à {t2} °C.',
            'fd_best': 'Meilleur mois : {bm} ({s}/10), {h}.',
            'good_line': '<b>{g} bons mois sur 12</b> · meilleurs : {bm}',
            'temps': 'Maximales de {t1} à {t2} °C', 'rain': '≈ {r} % de jours de pluie sur l’année',
            'score_year': '{s}/10', 'score_best': '{s}/10 au meilleur mois',
            'cell': '{m} : {s}/10', 'flight': '≈ {h} de vol', 'card': 'Fiche',
            'lg': ['8,6 et plus', '7,6 à 8,5', '6,3 à 7,5', '5 à 6,2', '3,5 à 4,9', 'moins de 3,5'],
            'lg_lead': 'Score du mois :', 'see_all': 'Tout voir', 'see': 'Voir', 'none': 'Aucune destination avec ces critères',
            'month_more': 'Classement complet', 'fly_any': 'peu importe', 'world': 'Monde entier', 'err_load': 'Impossible de charger les données. Rechargez la page.',
            'other_city': 'Autre ville…', 'city_ph': 'Tapez une ville (ex. Rennes, Bâle, Montréal)', 'city_none': 'Aucune ville trouvée.', 'city_err': 'Recherche indisponible, réessayez.',
            'mini': '{g}/12 bons mois',
        },
    },
    'en': {
        'mi': ['J', 'F', 'M', 'A', 'M', 'J', 'J', 'A', 'S', 'O', 'N', 'D'],
        'sorts': {'score': 'Annual score', 'regular': 'Consistency (good months)', 'near': 'Closest', 'cheap': 'Cheapest on the ground'},
        'good_opts': [[0, 'Any'], [6, '6 months or more'], [9, '9 months or more'], [12, 'All 12 months']],
        't': {
            'top': 'Top {n} · {uc}{reg} · all year',
            'count': '{k} of {n} destinations analysed match your criteria.',
            'count1': '{k} of {n} destinations analysed matches your criteria.',
            'empty': 'No destination matches. Allow a longer flight, widen the region or ask for fewer good months.',
            'f_regular': 'Most consistent', 'f_near': 'Closest all year', 'f_cheap': 'Cheapest all year',
            'f_europe': 'Best in Europe (islands included)', 'f_best': 'Best score', 'f_near_m': 'Closest', 'f_cheap_m': 'Cheapest',
            'fd_regular': '{g} good months out of 12, annual score {s}/10, {h}.',
            'fd_near': '{h} from {dep}, {g} good months out of 12.',
            'fd_cheap': 'Cost of living: {b}, {g} good months out of 12.',
            'fd_europe': '{g} good months out of 12, highs of {t1} to {t2} °C.',
            'fd_best': 'Best month: {bm} ({s}/10), {h}.',
            'good_line': '<b>{g} good months out of 12</b> · best: {bm}',
            'temps': 'Highs of {t1} to {t2} °C', 'rain': '≈ {r}% rainy days over the year',
            'score_year': '{s}/10', 'score_best': '{s}/10 in the best month',
            'cell': '{m}: {s}/10', 'flight': '≈ {h} flight', 'card': 'Guide',
            'lg': ['8.6 and above', '7.6 to 8.5', '6.3 to 7.5', '5 to 6.2', '3.5 to 4.9', 'below 3.5'],
            'lg_lead': 'Monthly score:', 'see_all': 'See all', 'see': 'See', 'none': 'No destination with these criteria',
            'month_more': 'Full ranking', 'fly_any': 'any', 'world': 'Whole world', 'err_load': 'Could not load the data. Please reload the page.',
            'other_city': 'Other city…', 'city_ph': 'Type a city (e.g. Bristol, Zurich, Boston)', 'city_none': 'No city found.', 'city_err': 'Search unavailable, please try again.',
            'mini': '{g}/12 good months',
        },
    },
}

# Espagnol, allemand, anglais américain : lib/engine_langs.py
from lib import engine_langs as _EL  # noqa: E402
A18N['es'] = _EL.A18N_ES
A18N['de'] = _EL.A18N_DE
A18N['en-us'] = _EL.us_a18n(A18N['en'])


def default_state():
    return {'uc': 'gen', 'reg': 'all', 'dep': 0, 'fly': 16, 'good': 0, 'budget': 5, 'rl': 2, 'sort': 'score', 'shown': PAGE}


def cell_cls(v):
    if v is None:
        return 'n'
    if v >= 8.6:
        return 'e'
    if v >= 7.6:
        return 't'
    if v >= 6.3:
        return 'b'
    if v >= 5:
        return 'p'
    if v >= 3.5:
        return 'm'
    return 'x'


def evaluate(rec, uc, dep):
    if uc in UC_MTN and not rec['m']:
        return None
    k = UC_KEY[uc]
    M = rec['M']
    vals = M[k]
    if any(v is None for v in vals) or any(v is None for v in M['tx']):
        return None
    good = sum(1 for v in vals if v >= GOOD)
    tot = rain = 0.0
    for i in range(12):   # addition dans l'ordre, comme en JavaScript (sum() de Python 3.12 compense les arrondis)
        tot += vals[i]
        rain += M['r'][i]
    score = max(vals) if uc in UC_MTN else tot / 12
    order = sorted(range(12), key=lambda i: (-vals[i], i))
    best3 = sorted(order[:3])
    o = {'d': rec, 'uc': uc, 'score': score, 'good': good, 'vals': vals, 'best3': best3, 'best': order[0],
         't1': min(M['tx']), 't2': max(M['tx']), 'rain': rain / 12, 'rl': rec['rl']}
    o['km'] = _hav(dep[1], dep[2], rec['la'], rec['lo'])
    o['h'] = flight_h(o['km'])
    from lib import trajet as TR
    o['proche'] = TR.proche(dep[1], dep[2], rec['la'], rec['lo'], o['km'])
    return o


SORTERS = {
    'score': lambda x: (-x['score'], x['d']['s']),
    'regular': lambda x: (-x['good'], -x['score'], x['d']['s']),
    'near': lambda x: (x['h'], x['d']['s']),
    'cheap': lambda x: (x['d']['bi'], -x['score'], x['d']['s']),
}


def compute_view(dataset, st, lang):
    L = I18N[lang]
    dep = L['deps'][st['dep']]
    ev = {k: [o for o in (evaluate(r, k, dep) for r in dataset) if o] for k in UC_KEY}
    mtn = st['uc'] in UC_MTN

    def ok_base(x): return x['rl'] <= st['rl'] and x['d']['bi'] <= st['budget']
    def ok_fly(x): return st['fly'] >= 16 or x['h'] <= st['fly']
    def ok_good(x): return x['good'] >= st['good']
    regs = set(str(st['reg']).split(',')) if st['reg'] and st['reg'] != 'all' else None   # une ou plusieurs régions (31/12/2026)

    def ok_reg(x): return regs is None or x['d']['reg'] in regs

    rows = drop_parents([x for x in ev[st['uc']] if ok_base(x) and ok_fly(x) and ok_good(x) and ok_reg(x)])
    rows.sort(key=SORTERS[st['sort']])
    facts, used = [], set()

    def pick(arr, key, fn):
        for x in arr:
            if x['d']['s'] not in used:
                used.add(x['d']['s'])
                facts.append({'k': key, 'x': x, 'fn': fn})
                return
    if not mtn:
        pick(sorted(rows, key=SORTERS['regular']), 'f_regular', 'fd_regular')
        cand = [x for x in rows if x['good'] >= 9]
        pick(sorted(cand, key=SORTERS['near']), 'f_near', 'fd_near')
        pick(sorted(cand, key=SORTERS['cheap']), 'f_cheap', 'fd_cheap')
        pick(sorted([x for x in rows if x['d']['reg'] in ('eu', 'atl')], key=SORTERS['regular']), 'f_europe', 'fd_europe')
    else:
        pick(sorted(rows, key=SORTERS['score']), 'f_best', 'fd_best')
        cand = [x for x in rows if x['score'] >= 7]
        pick(sorted(cand, key=SORTERS['near']), 'f_near_m', 'fd_best')
        pick(sorted(cand, key=SORTERS['cheap']), 'f_cheap_m', 'fd_best')
    projects = {k: sorted(drop_parents([x for x in ev[k] if ok_base(x) and ok_fly(x)]), key=SORTERS['score'])[:5] for k in ('plage', 'ski', 'rando')}
    g = drop_parents([x for x in ev['gen'] if ok_base(x)])
    regions = {}
    for r in L['regions']:
        if r == 'other':
            continue
        top = sorted([x for x in g if x['d']['reg'] == r], key=SORTERS['score'])[:4]
        if top:
            regions[r] = top
    months = []
    for m in range(12):
        months.append(sorted(g, key=lambda x: (-x['vals'][m], x['d']['s']))[:3])
    return {'rows': rows, 'n_uc': len(ev[st['uc']]), 'facts': facts, 'projects': projects, 'regions': regions, 'months': months}


# ── rendu ────────────────────────────────────────────────────────────────────

class RA(R):
    def __init__(self, lang, annual_tpl):
        super().__init__(lang, annual_tpl)
        self.A, self.TA = A18N[lang], A18N[lang]['t']

    def best_months(self, x):
        return ', '.join(self.L['ms'][i] for i in x['best3'])

    def fact_text(self, f, st):
        x, L = f['x'], self.L
        return fmt(self.TA[f['fn']], g=x['good'], s=self.f1(x['score']), h=self.trajet(x), dep=L['deps'][st['dep']][0],
                   b=_EMOJI.sub('', L['budget'][str(x['d']['bi'])]).strip().lower(), t1=self.t0(x['t1']), t2=self.t0(x['t2']),
                   bm=L['months'][x['best']])

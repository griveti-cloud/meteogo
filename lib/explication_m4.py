"""Explication de la note MeteoGo (M4) d'un mois : ce qui la retient.

Ne modifie pas M4 : reconstruit note_m4_brute à partir des fonctions de scoring.py, puis la
recalcule en neutralisant un facteur à la fois (« sans la pluie, la note serait de … »).
tests/test_explication_m4.py vérifie que la reconstruction sans neutralisation redonne exactement
note_m4_brute sur les 9 492 mois de climate.csv : si M4 change, le test le signale.

Les gains ne s'additionnent pas (courbe non linéaire, plafond de froid) : chaque facteur est
présenté seul, avec la note qu'aurait le mois sans lui.
"""
import json
from pathlib import Path

import scoring as S

_QUARANTAINE = set(json.loads((Path(__file__).resolve().parent.parent / 'data' / 'quarantaine.json')
                              .read_text(encoding='utf-8'))['precipitations'])

FACTEURS = ('temperature', 'pluie', 'intensite', 'soleil', 'lourd', 'sec', 'air')
SEUIL = 0.3   # gain minimal (en points) pour citer un facteur
# Le soleil n'est compté en entier qu'à 15 h par jour, ce qu'aucun mois du catalogue n'atteint (12 h ou plus :
# 0,4 % des mois). Le comparer à 15 h le ferait citer partout (94 % des mois) ; on le compare à 10 h,
# le niveau des mois les plus ensoleillés (95e centile), ce qui garde un « sans cela » atteignable.
SOLEIL_REF = 10.0
MAX_CITES = 3


def note(tmax, rain_pct, sun_h, precip_mm=None, dew=None, aqi=None, sans=(), plein_soleil=15.0):
    """note_m4_brute, avec les facteurs de `sans` neutralisés (plein_soleil : pour les études de variante seulement)."""
    M = S.M4
    eff = 0.0 if 'pluie' in sans else S.effective_rain_pct(rain_pct, precip_mm)
    if 'temperature' in sans:
        confort = 1.0
    else:
        confort = S.t_ideal(tmax) if tmax <= 40 else max(0.0, 0.05 - (tmax - 40.0) / 2.0 * 0.05)
    soleil = 1.0 if 'soleil' in sans else min(1.0, sun_h / plein_soleil)
    base = 0.40 * confort + 0.35 * max(0.0, 1.0 - eff / 100.0) + 0.25 * soleil
    sec = 0.0 if 'sec' in sans else S.dry_climate_penalty(tmax, dew) * min(1.0, max(0.0, (tmax - 25.0) / M['rampe']))
    fortes = 0.0 if 'intensite' in sans else S.heavy_precip_penalty(precip_mm)
    brut = max(0.0, base - sec - fortes)
    chaleur = 0.0
    if tmax > M['chaleur_t'] and 'temperature' not in sans:
        chaleur += min(M['chaleur_max'], (tmax - M['chaleur_t']) / M['chaleur_ecart'] * M['chaleur_max'])
    if dew is not None and tmax > M['humide_t'] and dew > M['humide_rosee'] and 'lourd' not in sans:
        rampe = min(1.0, (tmax - M['humide_t']) / M['rampe'])
        chaleur += rampe * min(M['humide_max'], (dew - M['humide_rosee']) / M['humide_ecart'] * M['humide_max'])
    n = max(0.0, S._courbe_m4(brut - chaleur) - (0.0 if 'air' in sans else S.aqi_penalty(aqi) * 10))
    return n if 'temperature' in sans else min(n, S.plafond_froid_m4(tmax))


def _f(v):
    try:
        return float(v) if v not in (None, '') else None
    except ValueError:
        return None


def entrees(c):
    """Arguments de note() à partir d'une ligne de climate.csv (mêmes champs que recompute_scores_m4)."""
    mm = None if c.get('slug') in _QUARANTAINE else _f(c.get('precip_mm'))
    return dict(tmax=_f(c['tmax']), rain_pct=_f(c['rain_pct']), sun_h=_f(c['sun_h']), precip_mm=mm,
                dew=_f(c.get('dew_point_mean')), aqi=_f(c.get('aqi_mean')))


def libelle(k, x):
    t = round(x['tmax'])
    if k == 'temperature':
        if x['tmax'] > 31:
            return f'la chaleur, {t} °C l’après-midi'
        if x['tmax'] > 28:
            return f'une température un peu au-dessus de l’idéal, {t} °C l’après-midi'
        if x['tmax'] >= 18:
            return f'une température un peu en dessous de l’idéal, {t} °C l’après-midi'
        if x['tmax'] >= 10:
            return f'la fraîcheur, {t} °C l’après-midi'
        return f'le froid, {t} °C l’après-midi'
    return {
        'pluie': f'la pluie, {round(x["rain_pct"])} % des jours',
        'intensite': 'des pluies abondantes quand il pleut',
        'soleil': f'l’ensoleillement, {x["sun_h"]:.1f} h par jour'.replace('.', ','),
        'lourd': 'l’air lourd (chaleur humide)',
        'sec': 'l’air très sec',
        'air': 'la qualité de l’air',
    }[k]


def facteurs(c):
    """[(clé, libellé, note sans ce facteur, gain, condition)] des facteurs qui retiennent la note, du plus au
    moins pesant ; condition : « sans cela », ou « avec 10 h de soleil par jour » pour l'ensoleillement."""
    x = entrees(c)
    base = note(**x)
    out = []
    for k in FACTEURS:
        if k == 'soleil':
            n = note(**{**x, 'sun_h': max(x['sun_h'], SOLEIL_REF)})
            cond = f'avec {int(SOLEIL_REF)} h de soleil par jour'
        else:
            n = note(**x, sans=(k,))
            cond = 'sans cela'
        if n - base >= SEUIL:
            out.append((k, libelle(k, x), n, n - base, cond))
    out.sort(key=lambda t: (-t[3], FACTEURS.index(t[0])))
    return out[:MAX_CITES]

_CLIMAT = {}


def facteurs_mois(slug, mi):
    """facteurs() du mois mi (0 à 11) de la destination, lus dans data/climate.csv (la source de la note)."""
    if not _CLIMAT:
        import csv
        with open(Path(__file__).resolve().parent.parent / 'data' / 'climate.csv', encoding='utf-8') as f:
            for r in csv.DictReader(f):
                _CLIMAT[(r['slug'], int(r['mois_num']) - 1)] = r
    r = _CLIMAT.get((slug, mi))
    return facteurs(r) if r else []

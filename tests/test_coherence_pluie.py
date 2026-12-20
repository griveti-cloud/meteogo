"""Cohérence de la pluie : fréquence mensuelle des fiches contre historique jour par jour.

Audit indépendant du 15/12/2026 : 15 couples destination-mois avaient plus de 5 points d'écart, parce
qu'un seuil journalier vide (mois sans jour de pluie à la station) était relu comme 1 mm. Ce test
recompte, pour chaque destination qui a un historique quotidien et chaque mois, la part de jours de pluie
avec la même règle que lib/date_engine.py, et la compare à rain_pct de data/climate.csv.

Les exceptions connues sont listées une par une, avec leur cause : ERA5 compte moins de jours de pluie
que la station même au seuil plancher de 0,1 mm, on ne peut pas les recréer. Toute autre exception
fait échouer le test.
"""
import csv
import datetime as dt
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ECART_MAX = 5.0   # points de pourcentage

# (slug, mois) : ERA5 plus sec que la station même à 0,1 mm (relevé du 20/12/2026)
EXCEPTIONS = {
    ('tanzanie', 5), ('tanzanie', 6), ('tanzanie', 7), ('tanzanie', 8),
    ('boukhara', 11), ('ras-al-khaimah', 8),
}


def _frequences():
    cible = {(r['slug'], int(r['mois_num'])): float(r['rain_pct'])
             for r in csv.DictReader(open(ROOT / 'data' / 'climate.csv', encoding='utf-8'))}
    for f in sorted((ROOT / 'data' / 'weekly').glob('*.json')):
        w = json.loads(f.read_text(encoding='utf-8'))
        seuil = {int(k): (float(v) if v is not None else float('inf')) for k, v in w['rain_threshold_mm'].items()}
        t0 = dt.date.fromisoformat(w['precip_daily']['start'])
        n, k = [0] * 13, [0] * 13
        for i, v in enumerate(w['precip_daily']['values']):
            if v is None:
                continue
            m = (t0 + dt.timedelta(days=i)).month
            n[m] += 1
            k[m] += v >= seuil[m]
        for m in range(1, 13):
            if n[m] and (w['slug'], m) in cible:
                yield w['slug'], m, 100 * k[m] / n[m], cible[(w['slug'], m)]


def test_frequence_mensuelle_et_jour_par_jour():
    ecarts = [(s, m, round(q, 1), c) for s, m, q, c in _frequences() if abs(q - c) > ECART_MAX]
    nouveaux = [e for e in ecarts if (e[0], e[1]) not in EXCEPTIONS]
    assert not nouveaux, f'{len(nouveaux)} écart(s) de plus de {ECART_MAX} points : {nouveaux[:10]}'


def test_mois_sans_pluie_a_la_station():
    """Tenerife en juin et Asmara en février : 0 % sur la fiche, donc 0 % jour par jour."""
    vus = {(s, m): q for s, m, q, c in _frequences() if (s, m) in {('tenerife', 6), ('asmara', 2)}}
    assert vus == {('tenerife', 6): 0.0, ('asmara', 2): 0.0}

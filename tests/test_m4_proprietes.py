"""Propriétés mathématiques du MeteoScore M4 (audit GPT du 14/12/2026, lot 2 B).

Les propriétés attendues sont écrites ici AVANT tout ajustement : si un test échoue, c'est un
constat à présenter à Gilles, pas une attente à corriger. Les propriétés que le code ne respecte
pas sont marquées xfail avec le constat chiffré (voir docs/qualification-m4/).

Domaine de validité testé : tmax −30..50 °C, jours de pluie 0..100 %, soleil 0..16 h/j,
précipitations 0..60 mm/j, point de rosée −25..30 °C (et ≤ tmax), qualité de l'air 0..200 (EAQI).
"""
import csv
import itertools
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import scoring as S  # noqa: E402

M4 = S.meteoscore_m4
EPS = 1e-9


def brute(tmax, rain, sun, precip=None, dew=None, aqi=None):
    """Note M4 avant arrondi (pour tester la forme de la fonction, pas l'arrondi)."""
    return S.note_m4_brute(tmax, rain, sun, precip, dew, aqi)


def grille(n=400, graine=1):
    """Points aléatoires reproductibles couvrant le domaine (dew ≤ tmax)."""
    r = random.Random(graine)
    for _ in range(n):
        t = r.uniform(-30, 50)
        yield dict(tmax=t, rain=r.uniform(0, 100), sun=r.uniform(0, 16), precip=r.uniform(0, 60),
                   dew=min(t, r.uniform(-25, 30)), aqi=r.uniform(0, 200))


def balayage(base, var, a, b, pas):
    x = a
    out = []
    while x <= b + EPS:
        p = dict(base)
        p[var] = x
        if var == 'tmax':
            p['dew'] = min(p['dew'], x)
        out.append((x, brute(p['tmax'], p['rain'], p['sun'], p['precip'], p['dew'], p['aqi'])))
        x += pas
    return out


# ── Bornes et valeurs extrêmes ────────────────────────────────────────────────

def test_bornes_0_10_et_pas_d_erreur_aux_extremes():
    vals = [(-60, 0, 0, 0, -60, 0), (60, 100, 24, 500, 35, 500), (50, 0, 16, 0, -20, 0), (0, 100, 0, 0, 0, None)]
    for t, r, s, p, d, a in vals:
        n = M4(t, r, s, p, d, a)
        assert 0.0 <= n <= 10.0
    for g in grille():
        assert 0.0 <= M4(**{'tmax': g['tmax'], 'rain_pct': g['rain'], 'sun_h': g['sun'], 'precip_mm': g['precip'],
                            'dew_point': g['dew'], 'aqi_mean': g['aqi']}) <= 10.0


# ── Continuité : aucun saut (avant arrondi) ──────────────────────────────────

SAUT_MAX = 0.05  # note /10 pour un pas de 0,01 unité : au-delà, c'est une marche


@pytest.mark.parametrize('var,a,b', [('tmax', -30, 50), ('rain', 0, 100), ('sun', 0, 16),
                                     ('precip', 0, 60), ('dew', -25, 30), ('aqi', 0, 200)])
def test_continuite(var, a, b):
    pire = 0.0
    for g in itertools.islice(grille(60, graine=2), 60):
        pts = balayage(g, var, a, b, 0.01 if var not in ('rain', 'aqi') else 0.05)
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            pire = max(pire, abs(y1 - y0))
    assert pire <= SAUT_MAX, f'{var} : saut de {pire:.3f} point pour un petit pas'


# ── Monotonie, toutes choses égales par ailleurs ─────────────────────────────

def _monotone(var, a, b, sens, n=120, graine=3, pas=0.05):
    viol = []
    for g in grille(n, graine):
        pts = balayage(g, var, a, b, pas)
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            if sens * (y1 - y0) < -1e-9:
                viol.append((round(x0, 2), round(y0 - y1, 4), {k: round(v, 1) for k, v in g.items()}))
    return viol


def test_plus_de_jours_de_pluie_ne_monte_jamais_la_note():
    assert not _monotone('rain', 0, 100, -1, pas=0.5)[:3]


def test_plus_de_soleil_ne_baisse_jamais_la_note():
    assert not _monotone('sun', 0, 16, +1)[:3]


def test_plus_de_precipitations_ne_monte_jamais_la_note():
    assert not _monotone('precip', 0, 60, -1)[:3]


def test_air_plus_pollue_ne_monte_jamais_la_note():
    assert not _monotone('aqi', 0, 200, -1, pas=1)[:3]


def test_chaleur_au_dela_de_33_degres_ne_monte_jamais_la_note():
    assert not _monotone('tmax', 33, 50, -1)[:3]


def test_froid_en_dessous_de_22_degres_ne_monte_jamais_la_note():
    # en dessous de 22 °C, un degré de plus ne doit jamais faire baisser la note
    assert not _monotone('tmax', -30, 22, +1)[:3]


@pytest.mark.xfail(reason='Comportement accepté par Gilles le 14/12/2026 : entre 26 et 28 °C, avec un '
                          'point de rosée très élevé, la pénalité « chaleur humide » croît plus vite que le '
                          'confort ; l\'optimum thermique descend sous 28 °C par air lourd.',
                   strict=True)
def test_optimum_thermique_22_28_croissant_quel_que_soit_l_air():
    assert not _monotone('tmax', 22, 28, +1)[:3]


# ── Indépendance du catalogue ─────────────────────────────────────────────────

def test_independance_du_catalogue():
    """La note d'un mois ne dépend que de ses données : même résultat seul, dans le catalogue
    complet, ou dans un catalogue mélangé et réduit de moitié."""
    rows = list(csv.DictReader(open(ROOT / 'data' / 'climate.csv', encoding='utf-8')))
    f = lambda x: float(x) if x not in ('', None) else None  # noqa: E731

    def note(r):
        return M4(f(r['tmax']), f(r['rain_pct']), f(r['sun_h']), f(r['precip_mm']), f(r['dew_point_mean']), f(r['aqi_mean']))
    seuls = {(r['slug'], r['mois_num']): note(r) for r in rows[:300]}
    r2 = rows[:]
    random.Random(4).shuffle(r2)
    melange = {(r['slug'], r['mois_num']): note(r) for r in r2[: len(r2) // 2]}
    for k, v in seuls.items():
        if k in melange:
            assert melange[k] == v


# ── Arrondi et classes ────────────────────────────────────────────────────────

def test_classe_coherente_avec_la_note_arrondie():
    for n10 in range(0, 101):
        n = n10 / 10
        c = S.classe_m4(n)
        assert c == ('rec' if n >= 7 else 'mid' if n >= 4 else 'avoid')


def test_catalogue_classes_et_notes_coherentes():
    rows = list(csv.DictReader(open(ROOT / 'data' / 'climate.csv', encoding='utf-8')))
    faux = [(r['slug'], r['mois_num']) for r in rows if S.classe_m4(float(r['score'])) != r['classe']]
    assert not faux[:5], f'{len(faux)} mois avec une classe incohérente'


def test_arrondi_une_decimale():
    for g in grille(200, graine=5):
        n = M4(g['tmax'], g['rain'], g['sun'], g['precip'], g['dew'], g['aqi'])
        assert round(n, 1) == n


# ── Valeurs absentes ──────────────────────────────────────────────────────────

def test_precipitations_absentes_neutres():
    """Quantité absente = quantité « normale » (5 à 10 mm/j : ni bruine ni forte pluie)."""
    for g in grille(200, graine=6):
        a = M4(g['tmax'], g['rain'], g['sun'], None, g['dew'], g['aqi'])
        b = M4(g['tmax'], g['rain'], g['sun'], 7.0, g['dew'], g['aqi'])
        assert a == b


def test_catalogue_sans_variable_obligatoire_absente():
    rows = list(csv.DictReader(open(ROOT / 'data' / 'climate.csv', encoding='utf-8')))
    for col in ('tmax', 'tmin', 'rain_pct', 'sun_h', 'precip_mm', 'dew_point_mean', 'score', 'classe'):
        vides = [r['slug'] for r in rows if not r[col].strip()]
        assert not vides, f'{col} absent pour {len(vides)} mois ({sorted(set(vides))[:3]})'


def test_catalogue_qualite_de_l_air_renseignee():
    """Une qualité de l'air absente annule la pénalité pollution : elle doit être renseignée."""
    rows = list(csv.DictReader(open(ROOT / 'data' / 'climate.csv', encoding='utf-8')))
    vides = sorted({r['slug'] for r in rows if not r['aqi_mean'].strip()})
    assert not vides, f'qualité de l\'air absente pour {len(vides)} destinations ({vides[:3]})'


def test_catalogue_complet_douze_mois_sans_doublon():
    rows = list(csv.DictReader(open(ROOT / 'data' / 'climate.csv', encoding='utf-8')))
    cles = [(r['slug'], int(r['mois_num'])) for r in rows]
    assert len(cles) == len(set(cles))
    par = {}
    for s, m in cles:
        par.setdefault(s, set()).add(m)
    assert all(v == set(range(1, 13)) for v in par.values())
    dest = {r['slug_fr'] for r in csv.DictReader(open(ROOT / 'data' / 'destinations.csv', encoding='utf-8-sig'))}
    assert dest == set(par)


# ── Plafond de froid (décision du 14/12/2026) ────────────────────────────────

def test_un_mois_glacial_ne_depasse_jamais_1_sur_10():
    for g in grille(300, graine=7):
        t = min(g['tmax'], 0.0)
        assert M4(t, g['rain'], g['sun'], g['precip'], min(g['dew'], t), g['aqi']) <= 1.0


def test_le_plafond_de_froid_ne_touche_pas_les_mois_doux():
    for g in grille(300, graine=8):
        t = max(g['tmax'], 15.0)
        p = dict(tmax=t, rain_pct=g['rain'], sun_h=g['sun'], precip_mm=g['precip'], dew_point=min(g['dew'], t), aqi_mean=g['aqi'])
        v = S._brut_m4(t, g['rain'], g['sun'], g['precip'], p['dew_point']) - S.penalite_chaleur_m4(t, p['dew_point'])
        assert M4(**p) == round(max(0.0, S._courbe_m4(v) - S.aqi_penalty(g['aqi']) * 10), 1)

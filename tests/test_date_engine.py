"""Moteur « Où partir à mes dates » : règles de calcul de base (lib/date_engine.py).

La cohérence avec js/date-engine.js se vérifie dans un navigateur
(window.BDW_ENGINE_TEST.compute) : voir la procédure dans docs/plan_b.md.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lib import date_engine as E  # noqa: E402


def test_fenetre_simple():
    w = E.window('2026-12-01', '2026-12-31')
    # « plutôt sec » : au plus 2 jours de pluie sur 7 (décision du 14/12/2026) → 31 jours : 9
    assert w['n'] == 31 and not w['cross'] and w['limit'] == 9
    assert w['days'][0] == (334, 0) and w['days'][-1] == (364, 0)


def test_fenetre_a_cheval_sur_deux_annees():
    w = E.window('2026-12-19', '2027-01-03')
    assert w['n'] == 16 and w['cross'] and w['limit'] == 5
    assert w['days'][-1] == (2, 1)


def test_fenetre_erreurs():
    assert E.window('2027-01-10', '2027-01-01')['error'] == 'err_order'
    assert E.window('2027-01-01', '2027-04-30')['error'] == 'err_long'
    assert E.window('', '2027-01-01')['error'] == 'err_missing'


def test_bits_aller_retour():
    line = ''.join('1' if i % 3 == 0 else '0' for i in range(365))
    b = E._bits_b64(line)
    assert all(E._bit(b, i) == (1 if i % 3 == 0 else 0) for i in range(365))


def _rec(slug, score, rain=10.0, ch=None, m=0):
    M = {k: [None] * 12 for k in ('s', 'b', 'k', 'hk', 'r', 'tx', 'tn', 'sun', 'sea')}
    for i in range(12):
        M['s'][i], M['r'][i], M['tx'][i], M['tn'][i], M['sun'][i] = score, rain, 25.0, 15.0, 8.0
    r = {'s': slug, 'e': slug, 'n': [slug, slug], 'p': ['X', 'X'], 'reg': 'eu', 'rl': 1, 'bi': 2, 'm': m, 'cc': 'XX',
         'la': 40.0, 'lo': 0.0, 'M': M}
    if ch:
        r['ch'] = ch
    return r


def test_classement_et_parent_retire():
    ds = [_rec('a', 8.0), _rec('b', 9.0), _rec('iles', 9.5, ch=['b'])]
    v = E.compute_view(ds, E.default_state(11, 'fr'), 'fr')
    assert [x['d']['s'] for x in v['rows']] == ['b', 'a']   # le parent disparaît, tri par score


def test_filtre_securite_par_defaut():
    ds = [_rec('a', 8.0), dict(_rec('z', 9.9), rl=4)]
    v = E.compute_view(ds, E.default_state(11, 'fr'), 'fr')
    assert [x['d']['s'] for x in v['rows']] == ['a']


def test_ski_seulement_montagne():
    ds = [_rec('a', 8.0), _rec('m', 5.0, m=1)]
    ds[1]['M']['k'] = [7.0] * 12
    st = dict(E.default_state(11, 'fr'), uc='ski')
    v = E.compute_view(ds, st, 'fr')
    assert [x['d']['s'] for x in v['rows']] == ['m']


def test_plus_sure_parmi_les_bonnes_destinations():
    # la moins pluvieuse (rain=0) a un score de 4 : elle ne doit pas être « la plus sûre »
    ds = [_rec('sec-mais-froid', 4.0, rain=0.0), _rec('bonne', 8.5, rain=5.0)]
    v = E.compute_view(ds, E.default_state(11, 'fr'), 'fr')
    assert [f['x']['d']['s'] for f in v['facts'] if f['k'] == 'f_safe'] == ['bonne']


def test_formats_par_langue():
    from lib.engine_render import R
    us, es, de, fr = R('en-us', ''), R('es', ''), R('de', ''), R('fr', '')
    assert us.t1(25.0) == '77' and us.t0(-10.0) == '14' and us.U == ' °F'
    assert us.fmt_km(1609.344) == '1,000 mi' and fr.fmt_km(1500) == '1 500 km' and de.fmt_km(1500) == '1.500 km'
    assert es.f1(7.25) == '7,3' and us.f1(7.25) == '7.3' and fr.t1(21.04) == '21,0'
    assert de.fmt_h(4.5) == '4:30 Std.' and es.fmt_h(4.5) == '4 h 30' and us.fmt_h(4.5) == '4h30'
    assert us.long_date('2026-11-26') == 'Thursday, November 26, 2026'
    assert es.long_date('2027-03-28') == 'domingo 28 de marzo de 2027'
    assert de.long_date('2027-05-17') == 'Montag, 17. Mai 2027'
    assert fr.long_date('2026-12-01') == 'mardi 1er décembre 2026'


def test_raccourcis_de_dates_valides():
    import datetime as dt
    for lang in E.LANGS:
        for mi, hs in E.I18N[lang]['holidays'].items():
            for h in hs:
                assert h['id'].isalpha() and h['id'].islower()          # liens #id du script client
                ranges = h['zones'].values() if h.get('zones') else [(h['a'], h['b'])]
                for a, b in ranges:
                    assert 'error' not in E.window(a, b), (lang, h['id'])
                    assert dt.date.fromisoformat(a).month == int(mi) + 1, (lang, h['id'])   # rangé sous son mois de départ


def test_textes_complets_dans_chaque_langue():
    ref = E.I18N['fr']
    for lang in E.LANGS:
        L = E.I18N[lang]
        assert set(L['t']) == set(ref['t']), (lang, set(ref['t']) ^ set(L['t']))
        assert len(L['months']) == len(L['ms']) == 12 and len(L['wd']) == 7
        assert set(L['regions']) == set(ref['regions']) and set(L['uc']) == set(ref['uc'])


# ── 29 février : mêmes résultats dans lib/date_engine.py et js/date-engine.js ──
CAS_29 = [('2028-02-29', '2028-02-29'), ('2028-02-29', '2028-03-05'), ('2028-02-20', '2028-02-29'),
          ('2027-12-30', '2028-02-29'), ('2028-02-28', '2028-02-29'), ('2028-02-28', '2028-03-01'),
          ('2027-12-20', '2028-01-10'), ('2027-01-01', '2027-03-03'), ('2027-02-30', '2027-03-05'),
          ('2027-01-01', '2027-03-04')]


def test_29_fevrier_ne_traverse_pas_l_annee():
    w = E.window('2028-02-29', '2028-02-29')
    assert w['n'] == 1 and not w['cross']
    assert not E.window('2028-02-29', '2028-03-05')['cross']


def test_29_fevrier_identique_en_javascript():
    import json
    import re
    import shutil
    import subprocess
    if not shutil.which('node'):
        import pytest
        pytest.skip('node absent')
    js = (Path(__file__).resolve().parent.parent / 'js/date-engine.js').read_text(encoding='utf-8')
    morceaux = [re.search(r'  var CUM = .*?;\n', js), re.search(r'  function pad\(.*?\n', js),
                re.search(r'  function D\(.*?\n', js), re.search(r'  function valide\(.*?\n', js),
                re.search(r'  function doy\(.*?\n', js),
                re.search(r'  function windowOf\(\) \{.*?\n  \}\n', js, re.S)]
    assert all(morceaux), 'fonctions introuvables dans js/date-engine.js'
    code = ''.join(m.group(0) for m in morceaux) + (
        'var st = {}; var out = ' + json.dumps(CAS_29) + '.map(function (c) { st.from = c[0]; st.to = c[1]; '
        'var w = windowOf(); return w.error ? [w.error] : [w.n, w.cross, w.days[0], w.days[w.days.length - 1]]; });'
        'console.log(JSON.stringify(out));')
    res = json.loads(subprocess.run(['node', '-e', code], capture_output=True, text=True, check=True).stdout)
    for (a, b), r in zip(CAS_29, res):
        w = E.window(a, b)
        attendu = [w['error']] if 'error' in w else [w['n'], w['cross'], list(w['days'][0]), list(w['days'][-1])]
        assert attendu == r, (a, b, attendu, r)


def test_fenetres_civiles():
    # Audit Excellence du 15/12/2026, TO2
    assert E.window('2028-02-28', '2028-03-01')['n'] == 3
    assert E.window('2027-02-30', '2027-03-05')['error'] == 'err_invalid'
    assert E.window('2027-01-01', '2027-03-03')['n'] == 62
    assert E.window('2027-01-01', '2027-03-04')['error'] == 'err_long'
    w = E.window('2027-12-30', '2028-01-02')
    assert w['cross'] and w['n'] == 4 and w['days'][0] == (363, 0) and w['days'][-1] == (1, 1)


def test_plutot_sec_deux_jours_sur_sept():
    import datetime as dt
    for n, attendu in ((2, 1), (3, 1), (7, 2), (10, 3), (14, 4), (21, 6)):
        fin = (dt.date(2027, 3, 1) + dt.timedelta(days=n - 1)).isoformat()
        assert E.window('2027-03-01', fin)['limit'] == attendu, n


def test_mon_climat():
    """« Mon climat » (30/12/2026, remplace les préférences chaleur et air moite du lot 2) : sans critère,
    classement inchangé ; chaque critère exclut ce qui est hors plage et le compte dans n_pref."""
    from generate_piliers import load_climate, load_country_info, load_destinations
    ds = E.build_dataset(load_destinations(), load_climate(), load_country_info())
    st = E.default_state(6, 'fr')
    base = E.compute_view(ds, st, 'fr')
    assert base['n_pref'] == 0
    v = E.compute_view(ds, dict(st, chaud=30), 'fr')
    assert v['rows'] and all(x['tmax'] <= 30 for x in v['rows']) and v['n_pref'] > 0
    v = E.compute_view(ds, dict(st, nmin=10, nmax=20), 'fr')
    assert v['rows'] and all(10 <= x['tmin'] <= 20 for x in v['rows']) and v['n_pref'] > 0
    v = E.compute_view(ds, dict(st, rosee=18), 'fr')
    assert v['rows'] and not any(x['dew'] is not None and x['dew'] > 18 for x in v['rows']) and v['n_pref'] > 0
    v = E.compute_view(ds, dict(st, pluie=15, soleil=8), 'fr')
    assert v['rows'] and all(x['share'] * 100 <= 15 and x['sun'] >= 8 for x in v['rows'])
    v = E.compute_view(ds, dict(st, uc='plage', eau=24), 'fr')
    assert v['rows'] and all(x['sea'] is not None and x['sea'] >= 24 for x in v['rows'])
    # Bretagne en juillet passe « Fuir la chaleur », Marseille non
    v = E.compute_view(ds, dict(st, heat=15, chaud=25, nmin=10, nmax=20), 'fr')
    slugs = {x['d']['s'] for x in v['rows']}
    assert 'bretagne' in slugs and 'marseille' not in slugs


def test_mon_climat_comptes():
    """Écartées par « Mon climat » (31/12/2026) : le minimum d'après-midi compte avec Mon climat, pas avec les
    autres critères ; chaque critère actif a son propre décompte ; aucun critère, aucune écartée."""
    from generate_piliers import load_climate, load_country_info, load_destinations
    ds = E.build_dataset(load_destinations(), load_climate(), load_country_info())
    st = E.default_state(11, "fr")
    base = E.compute_view(ds, st, 'fr')
    assert base['n_pref'] == 0 and not any(base['ecarts'].values())
    v = E.compute_view(ds, dict(st, heat=25), 'fr')
    assert v['n_pref'] == v['ecarts']['jour'] > 0 and v['n_autres'] == base['n_autres']
    v = E.compute_view(ds, dict(st, heat=20, chaud=30, nmax=20, pluie=29), 'fr')
    e = v['ecarts']
    assert max(e['jour'], e['nuit'], e['pluie']) <= v['n_pref'] <= e['jour'] + e['nuit'] + e['pluie']


def test_regions_multiples():
    """Régions (31/12/2026) : plus de destination « Autres pays » ; choix de plusieurs régions = union des régions."""
    from generate_piliers import load_climate, load_country_info, load_destinations
    from lib.moteur_page import reg_texte
    ds = E.build_dataset(load_destinations(), load_climate(), load_country_info())
    assert not [d['s'] for d in ds if d['reg'] == 'other']
    assert {d['s'] for d in ds if d['reg'] == 'pac'} >= {'tahiti', 'bora-bora', 'samoa'}
    st = E.default_state(6, 'fr')
    n = lambda r: {x['d']['s'] for x in E.compute_view(ds, dict(st, reg=r), 'fr')['rows']}
    af, ams = n('af'), n('am-s')
    assert af and ams and n('af,am-s') == af | ams
    assert n('all') == n(','.join(E.I18N['fr']['regions']))
    assert reg_texte('all') == 'vers le monde entier'
    assert reg_texte('af,am-s') == 'vers l’Afrique et l’océan Indien ou l’Amérique du Sud'
    assert reg_texte(','.join(k for k in E.I18N['fr']['regions'] if k not in ('eu', 'oc'))) == 'partout sauf l’Europe et sauf l’Australie et la Nouvelle-Zélande'
    assert reg_texte(','.join(k for k in E.I18N['fr']['regions'] if k not in ('eu', 'as'))) == 'partout sauf l’Europe et l’Asie'
    assert reg_texte('eu,as,me') == 'vers 3 régions'

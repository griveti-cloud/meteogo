"""Risque météo d'un séjour : règles de calcul et identité Python / navigateur.

lib/risque_page.py écrit l'exemple de la page, js/risque-sejour.js refait le calcul chez le
visiteur : les deux rendus doivent être identiques au caractère près (exécuté avec Node).
"""
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lib import date_engine as E  # noqa: E402
from lib import risque_page as R  # noqa: E402


def _D(annees, tx=20.0):
    return {'y0': 2016, 'j': annees, 'tx': [tx] * 52}


def test_comptage_simple():
    j = [('1' * 3 + '0' * 4 + '0' * 358) if a % 2 else ('2' + '0' * 364) for a in range(10)]
    r = R.calcul(_D(j), 0, 7)
    assert r['n'] == 10
    assert [b['pluie'] for b in r['B']] == [1, 3] * 5
    assert r['fortes'] == 5 and r['secs'] == 5 and r['pire']['serie'] == 3 and r['pire']['annee'] == 2017


def test_sejour_a_cheval_sur_deux_annees():
    j = ['0' * 364 + '1'] * 10
    r = R.calcul(_D(j), 360, 10)   # 27 décembre au 5 janvier : 9 saisons
    assert r['n'] == 9 and all(b['pluie'] == 1 for b in r['B'])


def test_annee_incomplete_ignoree():
    j = ['0' * 365] * 9 + ['.' + '0' * 364]
    assert R.calcul(_D(j), 0, 7)['n'] == 9
    assert R.calcul(_D(['.' * 365] * 5 + ['0' * 365] * 5), 0, 7) is None   # moins de 6 années


def test_limite_presque_sec_comme_le_moteur():
    for n in range(2, 32):
        w = E.window('2027-03-01', (E._D('2027-03-01') + dt.timedelta(days=n - 1)).isoformat())
        assert R.limite(n) == w['limit'], n


def test_seuil_jour_de_pluie_comme_le_moteur():
    w = json.loads((ROOT / 'data' / 'weekly' / 'lisbonne.json').read_text(encoding='utf-8'))
    D = R.donnees_destination(w)
    moteur = E._daily('lisbonne')['r']
    for a, b64 in enumerate(moteur[:len(D['j'])]):
        if b64 is None:
            continue
        assert ''.join(str(E._bit(b64, i)) for i in range(365)) == ''.join('0' if c == '0' else '1' for c in D['j'][a])


def test_dates_et_libelles():
    assert R.doy(0, 1) == 0 and R.doy(11, 31) == 364 and R.doy(1, 29) == R.doy(1, 28)
    assert R.libelle(364) == '31 décembre' and R.libelle(365) == '1 janvier' and R.libelle(-1) == '31 décembre'
    assert R.f1(2.0) == '2' and R.f1(2.25) == '2,3' and R.f1(0.05) == '0,1'


@pytest.mark.skipif(shutil.which('node') is None, reason='Node absent')
def test_rendu_identique_python_et_navigateur(tmp_path):
    dest = {'s': 'x', 'n': 'Côte d\'Essai', 'a': 'sur la', 'u': '/meilleure-periode-x'}
    cas = []
    for slug in ('lisbonne', 'bangkok', 'reykjavik', 'canaries'):
        f = ROOT / 'data' / 'weekly' / f'{slug}.json'
        if not f.exists():
            continue
        D = R.donnees_destination(json.loads(f.read_text(encoding='utf-8')))
        for d, n in ((0, 7), (127, 7), (200, 14), (358, 10), (364, 31), (50, 2), (300, 21)):
            cas.append((D, d, n))
    _, cache = R.ecrire_donnees()   # avec la température jour par jour
    for slug in ('lisbonne', 'bangkok'):
        assert 't' in cache[slug]
        for d, n in ((127, 7), (358, 10), (200, 31)):
            cas.append((cache[slug], d, n))
    assert cas
    (tmp_path / 'cas.json').write_text(
        json.dumps({'dest': dest, 'cas': [{'D': D, 'd': d, 'n': n} for D, d, n in cas]}), encoding='utf-8')
    script = ("const R=require(process.argv[1]);const c=require(process.argv[2]);"
              "process.stdout.write(JSON.stringify(c.cas.map(x=>R.rendu(c.dest,x.D,x.d,x.n))));")
    out = subprocess.run(['node', '-e', script, str(ROOT / 'js' / 'risque-sejour.js'), str(tmp_path / 'cas.json')],
                         capture_output=True, text=True, check=True).stdout
    js = json.loads(out)
    for (D, d, n), h in zip(cas, js):
        assert R.rendu(dest, D, d, n) == h, (d, n)


def test_note_periode_comme_le_moteur():
    liste, cache = R.ecrire_donnees()
    ds = {x['s']: x for x in E.build_dataset(*_moteur_entrees())}
    w = E.window('2027-02-12', '2027-02-19')
    communs = [s for s in ('canaries', 'marrakech', 'madere', 'malte', 'lisbonne', 'bangkok', 'tenerife') if s in ds]
    assert len(communs) >= 5
    for s in communs:
        attendu = E.evaluate(ds[s], w, 'gen', ['Paris', 48.86, 2.35])['score']
        assert abs(R.note_periode(cache[s], R.doy(1, 12), 8) - attendu) < 1e-9, s


def _moteur_entrees():
    from generate_piliers import load_climate, load_country_info, load_destinations
    return load_destinations(), load_climate(), load_country_info()


@pytest.mark.skipif(shutil.which('node') is None, reason='Node absent')
def test_comparateur_identique_python_et_navigateur(tmp_path):
    liste, cache = R.ecrire_donnees()
    par = {x['s']: x for x in liste}
    jeux = [('canaries', 'marrakech', 'madere', 'malte'), ('lisbonne', 'bangkok'), ('reykjavik', 'bali', 'tenerife'),
            ('bali', 'phuket'), ('phuket', 'bali'), ('marrakech', 'phuket')]
    cas = []
    for jeu in jeux:
        jeu = [s for s in jeu if s in par]
        for d, n in ((42, 8), (358, 10), (180, 31), (0, 2)):
            cas.append({'x': [par[s] for s in jeu], 'D': [cache[s] for s in jeu], 'd': d, 'n': n})
    (tmp_path / 'cas.json').write_text(json.dumps(cas), encoding='utf-8')
    script = ("const R=require(process.argv[1]);const c=require(process.argv[2]);"
              "process.stdout.write(JSON.stringify(c.map(x=>R.comparer(x.x,x.D,x.d,x.n))));")
    out = subprocess.run(['node', '-e', script, str(ROOT / 'js' / 'risque-sejour.js'), str(tmp_path / 'cas.json')],
                         capture_output=True, text=True, check=True).stdout
    for c, h in zip(cas, json.loads(out)):
        assert R.comparer(c['x'], c['D'], c['d'], c['n']) == h, (c['d'], c['n'])


def test_temperatures_recalees_sur_la_moyenne_publiee():
    import csv
    import statistics as st
    _, cache = R.ecrire_donnees()
    tx = {int(r['mois_num']) - 1: float(r['tmax']) for r in csv.DictReader(open(ROOT / 'data' / 'climate.csv', encoding='utf-8'))
          if r['slug'] == 'lisbonne'}
    D = cache['lisbonne']
    for m in range(12):
        debut = R.doy(m, 1)
        vals = [a[i] for a in D['t'] for i in range(debut, debut + R.JM[m])]
        assert abs(st.mean(vals) - tx[m]) < 0.6, m   # arrondi au degré de chaque jour


def test_comparer_bali_phuket_juillet():
    """Audit Excellence, ST2 : Bali gagne en météo générale, Phuket en plage ; l'ordre de saisie ne change rien."""
    liste, cache = R.ecrire_donnees()
    par = {x['s']: x for x in liste}
    if not {'bali', 'phuket'} <= set(par):
        pytest.skip('historique quotidien absent')
    d = R.doy(6, 1)
    h1 = R.comparer([par['bali'], par['phuket']], [cache['bali'], cache['phuket']], d, 31)
    h2 = R.comparer([par['phuket'], par['bali']], [cache['phuket'], cache['bali']], d, 31)
    assert h1 == h2
    assert '<strong>Météo générale : Bali</strong>' in h1
    assert '<strong>Plage : Phuket</strong>' in h1
    assert 'Le gagnant change selon le projet' in h1


def test_donnee_absente_jamais_zero():
    liste, cache = R.ecrire_donnees()
    par = {x['s']: x for x in liste}
    sans_mer = next((x for x in liste if 'b' not in cache[x['s']] and 'm' not in cache[x['s']]), None)
    if not sans_mer or 'phuket' not in par:
        pytest.skip('cas absent')
    h = R.comparer([sans_mer, par['phuket']], [cache[sans_mer['s']], cache['phuket']], R.doy(6, 1), 7)
    assert '<td data-l="Note plage">–</td>' in h and '<td data-l="Mer">–</td>' in h
    assert '<td data-l="Mer">0 °C</td>' not in h


def test_29_fevrier_lien_et_libelle():
    """Audit du 15/12/2026 : un lien avec a=02-29 ne doit plus retomber sur l'exemple (Lisbonne en mai), et un
    séjour qui commence le 29 février s'affiche « Du 29 février » (données du 28)."""
    import shutil
    if not shutil.which('node'):
        pytest.skip('node absent')
    js = (ROOT / 'js' / 'risque-sejour.js').read_text(encoding='utf-8')
    corps = re.search(r'  function dateIso\(mmdd\) \{.*?\n  \}\n', js, re.S).group(0)
    prog = corps + ("var r = dateIso('02-29'); var y = +r.slice(0, 4);"
                    "console.log(JSON.stringify([r.slice(5), (y % 4 === 0 && y % 100 !== 0) || y % 400 === 0]));")
    out = subprocess.run(['node', '-e', prog], capture_output=True, text=True, check=True).stdout
    assert json.loads(out) == ['02-29', True]
    liste, cache = R.ecrire_donnees()
    par = {x['s']: x for x in liste}
    h = R.rendu(par['bali'], cache['bali'], R.doy(1, 29), 7, '29 février')
    assert 'Du 29 février au 6 mars' in h

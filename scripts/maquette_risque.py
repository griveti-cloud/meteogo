#!/usr/bin/env python3
"""Maquette « risque météo d'un séjour » (site de test seulement, noindex).

Pour une destination, une date d'arrivée et une durée, montre ce qu'ont donné les 10 dernières
années (2016-2025) aux mêmes dates : jours de pluie, fortes pluies, plus longue série pluvieuse,
et le même calcul en décalant le séjour d'une ou deux semaines.

Données : data/weekly/<slug>.json (précipitations quotidiennes ERA5 via Open-Meteo, seuil de jour
de pluie recalé par mois sur les stations, le même que lib/date_engine.py et le moteur).

Écrit maquettes/risque-sejour.html, maquettes/risque.js et maquettes/risque/<slug>.json.
Lancé par deploy-staging.yml seulement ; maquettes/ n'est pas versionné.
"""
import csv
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lib.charte import entete, fiche_annuelle, lire, pied, tete  # noqa: E402
from lib.engine_render import esc  # noqa: E402
from lib.moteur_page import css_page  # noqa: E402
from lib.sites import site_url  # noqa: E402

FORTE = 10.0  # mm en une journée
SORTIE = ROOT / 'maquettes'


def donnees():
    dest = {r['slug_fr']: r for r in csv.DictReader(open(ROOT / 'data' / 'destinations.csv', encoding='utf-8-sig'))}
    (SORTIE / 'risque').mkdir(parents=True, exist_ok=True)
    liste = []
    for f in sorted((ROOT / 'data' / 'weekly').glob('*.json')):
        w = json.loads(f.read_text(encoding='utf-8'))
        s = w.get('slug') or f.stem
        p = w.get('precip_daily')
        if s not in dest or not p or not p.get('values'):
            continue
        seuil = {int(k): (float(v) if v is not None else 1.0) for k, v in w['rain_threshold_mm'].items()}
        d0 = dt.date.fromisoformat(p['start'])
        annees = {}
        for i, v in enumerate(p['values']):
            d = d0 + dt.timedelta(days=i)
            if d.month == 2 and d.day == 29:
                continue
            if v is None:
                c = '.'
            elif v >= FORTE:
                c = '2'
            elif v >= seuil[d.month]:
                c = '1'
            else:
                c = '0'
            annees.setdefault(d.year, []).append(c)
        annees = {a: ''.join(j) for a, j in annees.items() if len(j) == 365}
        if len(annees) < 8:
            continue
        y0 = min(annees)
        if sorted(annees) != list(range(y0, y0 + len(annees))):
            continue
        tx = [wk.get('tmax') for wk in w.get('weeks', [])]
        (SORTIE / 'risque' / f'{s}.json').write_text(json.dumps(
            {'y0': y0, 'j': [annees[a] for a in sorted(annees)], 'tx': tx}, separators=(',', ':')), encoding='utf-8')
        liste.append({'s': s, 'n': dest[s]['nom_fr'], 'p': dest[s].get('pays', ''), 'u': fiche_annuelle(s)})
    liste.sort(key=lambda x: x['n'])
    return liste


JS = r"""(function () {
'use strict';
var L = JSON.parse(document.getElementById('rs-liste').textContent);
var parNom = {};
L.forEach(function (d) { parNom[(d.n + ' (' + d.p + ')').toLowerCase()] = d; parNom[d.n.toLowerCase()] = parNom[d.n.toLowerCase()] || d; });
var MOIS = ['janvier','février','mars','avril','mai','juin','juillet','août','septembre','octobre','novembre','décembre'];
var JM = [31,28,31,30,31,30,31,31,30,31,30,31];
var $ = function (id) { return document.getElementById(id); };
var cache = {};

function doy(m, j) { var n = 0; for (var i = 0; i < m; i++) n += JM[i]; return n + Math.min(j, JM[m]) - 1; }
function libelle(n) { var m = 0; n = ((n % 365) + 365) % 365; while (n >= JM[m]) { n -= JM[m]; m++; } return (n + 1) + ' ' + MOIS[m]; }
function pluriel(n, s) { return n + ' ' + s + (n > 1 ? 's' : ''); }

// Un séjour de N jours à partir du jour d (0-364) pour chaque année disponible.
function sejours(D, d, N) {
  var r = [];
  for (var a = 0; a < D.j.length; a++) {
    var jours = '', ok = true;
    for (var i = 0; i < N; i++) {
      var k = d + i, aa = a + Math.floor(k / 365);
      if (aa >= D.j.length) { ok = false; break; }
      jours += D.j[aa].charAt(k % 365);
    }
    if (ok && jours.indexOf('.') < 0) r.push({ annee: D.y0 + a, j: jours });
  }
  return r;
}
function bilan(S) {
  return S.map(function (s) {
    var p = 0, f = 0, serie = 0, max = 0;
    for (var i = 0; i < s.j.length; i++) {
      var c = s.j.charAt(i);
      if (c !== '0') { p++; serie++; if (serie > max) max = serie; } else serie = 0;
      if (c === '2') f++;
    }
    return { annee: s.annee, j: s.j, pluie: p, forte: f, serie: max };
  });
}
function moyenne(v) { return v.reduce(function (a, b) { return a + b; }, 0) / v.length; }
function f1(x) { return (Math.round(x * 10) / 10).toString().replace('.', ','); }

function niveau(part) {
  if (part < 0.15) return ['faible', 'rs-faible'];
  if (part < 0.35) return ['modéré', 'rs-modere'];
  return ['élevé', 'rs-eleve'];
}

function afficher(dest, D) {
  var dv = $('rs-date').value.split('-'), N = +$('rs-duree').value;
  if (dv.length < 3) return;
  var d = doy(+dv[1] - 1, +dv[2]);
  var B = bilan(sejours(D, d, N));
  if (!B.length) { $('rs-resultat').innerHTML = '<p>Pas assez de données pour ces dates.</p>'; return; }
  var n = B.length, P = B.map(function (b) { return b.pluie; });
  var moy = moyenne(P), mn = Math.min.apply(null, P), mx = Math.max.apply(null, P);
  var tolere = Math.max(1, Math.floor(N / 7));
  var secs = B.filter(function (b) { return b.pluie <= tolere; }).length;
  var fortes = B.filter(function (b) { return b.forte > 0; }).length;
  var pire = B.reduce(function (a, b) { return b.serie > a.serie ? b : a; });
  var nv = niveau(moy / N);
  var semaines = []; for (var i = 0; i < N; i += 7) semaines.push(Math.floor(((d + i) % 365) / 7));
  var tx = semaines.map(function (w) { return D.tx[Math.min(w, D.tx.length - 1)]; }).filter(function (t) { return t != null; });

  var h = '<div class="rs-verdict ' + nv[1] + '"><p class="rs-niveau">Risque de pluie : <strong>' + nv[0] + '</strong></p>'
    + '<p>Du ' + libelle(d) + ' au ' + libelle(d + N - 1) + ' à ' + dest.n + ', les ' + n + ' dernières années ont compté <strong>'
    + f1(moy) + ' ' + (moy >= 2 ? 'jours' : 'jour') + ' de pluie sur ' + N + '</strong> en moyenne'
    + (mn === mx ? '' : ' (de ' + mn + ' à ' + mx + ' selon les années)') + '.</p></div>'
    + '<ul class="rs-chiffres">'
    + '<li><strong>' + secs + ' années sur ' + n + '</strong> : séjour presque sec (au plus ' + pluriel(tolere, 'jour') + ' de pluie)</li>'
    + '<li><strong>' + fortes + ' années sur ' + n + '</strong> : au moins une forte pluie (10 mm ou plus en une journée)</li>'
    + '<li>Plus longue série de jours de pluie : <strong>' + pluriel(pire.serie, 'jour') + '</strong> (' + pire.annee + ')</li>'
    + (tx.length ? '<li>Après-midi vers <strong>' + Math.round(moyenne(tx)) + ' °C</strong> en moyenne</li>' : '')
    + '</ul>';

  // Grille : une ligne par année, une case par jour.
  h += '<h3>Année par année</h3><div class="rs-grille" role="table" aria-label="Pluie jour par jour, année par année">';
  B.forEach(function (b) {
    h += '<div class="rs-ligne" role="row"><span class="rs-an" role="rowheader">' + b.annee + '</span><span class="rs-cases">';
    for (var i = 0; i < b.j.length; i++) {
      var c = b.j.charAt(i), t = c === '2' ? 'forte pluie' : c === '1' ? 'pluie' : 'sec';
      h += '<i class="rs-c' + c + '" title="' + libelle(d + i) + ' ' + b.annee + ' : ' + t + '"></i>';
    }
    h += '</span><span class="rs-total">' + pluriel(b.pluie, 'jour') + '</span></div>';
  });
  h += '</div><p class="rs-legende"><i class="rs-c0"></i> sec <i class="rs-c1"></i> pluie <i class="rs-c2"></i> forte pluie (10 mm ou plus)</p>';

  // Décaler le séjour.
  var dec = [-14, -7, 0, 7, 14].map(function (o) {
    var BB = bilan(sejours(D, (d + o + 365) % 365, N));
    return BB.length ? { o: o, m: moyenne(BB.map(function (b) { return b.pluie; })), s: BB.filter(function (b) { return b.pluie <= tolere; }).length, n: BB.length } : null;
  }).filter(Boolean);
  h += '<h3>En décalant le séjour</h3><table class="rs-decalage"><thead><tr><th>Arrivée</th><th>Jours de pluie (moyenne)</th><th>Années presque sèches</th></tr></thead><tbody>';
  dec.forEach(function (x) {
    var nom = x.o === 0 ? 'vos dates' : (x.o > 0 ? '+' : '−') + Math.abs(x.o / 7) + ' semaine' + (Math.abs(x.o) > 7 ? 's' : '');
    h += '<tr' + (x.o === 0 ? ' class="rs-vous"' : '') + '><td>' + libelle(d + x.o) + ' <small>(' + nom + ')</small></td><td>' + f1(x.m) + ' sur ' + N + '</td><td>' + x.s + ' sur ' + x.n + '</td></tr>';
  });
  h += '</tbody></table>'
    + '<p class="rs-note">Ce n\'est pas une prévision : c\'est ce qu\'ont donné les années 2016 à 2025 aux mêmes dates. Sur dix années, un écart d\'une ou deux années entre deux périodes ne veut pas dire grand-chose. Jour de pluie : même seuil que le reste du site, recalé mois par mois sur les stations météo. Données ERA5 (Copernicus, ECMWF) via Open-Meteo. Voir aussi la <a href="' + dest.u + '">fiche de ' + dest.n + '</a>.</p>';
  $('rs-resultat').innerHTML = h;
}

function lancer(e) {
  if (e) e.preventDefault();
  var dest = parNom[$('rs-dest').value.trim().toLowerCase()];
  if (!dest) { $('rs-resultat').innerHTML = '<p>Choisissez une destination dans la liste.</p>'; return; }
  if (cache[dest.s]) return afficher(dest, cache[dest.s]);
  $('rs-resultat').innerHTML = '<p>Calcul…</p>';
  fetch('/maquettes/risque/' + dest.s + '.json').then(function (r) { return r.json(); })
    .then(function (D) { cache[dest.s] = D; afficher(dest, D); })
    .catch(function () { $('rs-resultat').innerHTML = '<p>Données introuvables pour cette destination.</p>'; });
}
$('rs-form').addEventListener('submit', lancer);
lancer();
})();
"""

CSS = '''
.rs-form{display:grid;grid-template-columns:2fr 1fr 1fr auto;gap:10px;align-items:end;background:#fff;border:2px solid var(--marine,#011A48);border-radius:20px;padding:16px}
.rs-form label{display:block;font-size:13px;font-weight:700;margin-bottom:4px}
.rs-form input,.rs-form select{width:100%;font:inherit;padding:8px 10px;border:1.5px solid #9aa3b5;border-radius:10px;box-sizing:border-box}
.rs-form button{font:inherit;font-weight:700;padding:9px 18px;border:0;border-radius:999px;background:var(--marine,#011A48);color:#fff;cursor:pointer}
#rs-resultat{margin-top:18px}
.rs-verdict{border-radius:18px;padding:14px 18px;margin-bottom:12px}
.rs-verdict p{margin:0 0 6px}.rs-niveau{font-size:20px}
.rs-faible{background:#dff5e4}.rs-modere{background:#fff1cc}.rs-eleve{background:#fde0dc}
.rs-chiffres{margin:0 0 16px;padding-left:20px}.rs-chiffres li{margin:4px 0}
.rs-grille{display:grid;gap:4px;margin:8px 0}
.rs-ligne{display:grid;grid-template-columns:3.2em auto 1fr;gap:8px;align-items:center;font-size:13px}
.rs-cases{display:flex;flex-wrap:wrap;gap:2px}
.rs-cases i,.rs-legende i{display:inline-block;width:16px;height:16px;border-radius:4px}
.rs-c0{background:#f3c94b}.rs-c1{background:#8fb3e0}.rs-c2{background:#1f4f9c}
.rs-legende{font-size:13px}.rs-legende i{vertical-align:-3px;margin:0 3px 0 10px}
.rs-total{color:#5b6478}
.rs-decalage{border-collapse:collapse;width:100%;font-size:14px;margin:6px 0 12px}
.rs-decalage th,.rs-decalage td{text-align:left;padding:6px 8px;border-bottom:1px solid #e2e5ec}
.rs-vous{font-weight:700;background:#f2f5fb}
.rs-note{font-size:13px;color:#5b6478}
.rs-maquette{display:inline-block;font-size:12px;font-weight:700;background:#011A48;color:#fff;border-radius:999px;padding:3px 10px;margin-bottom:8px}
@media (max-width:640px){.rs-form{grid-template-columns:1fr 1fr}.rs-form .rs-l-dest{grid-column:1/-1}.rs-form button{grid-column:1/-1}.rs-cases i{width:12px;height:12px}}
'''


def page(liste):
    durees = ''.join(f'<option value="{n}"{" selected" if n == 7 else ""}>{n} jours</option>' for n in range(2, 22))
    options = ''.join(f'<option value="{esc(d["n"])} ({esc(d["p"])})"></option>' for d in liste)
    titre = 'Risque météo d’un séjour : vos dates, les 10 dernières années'
    desc = 'Combien de jours de pluie sur vos dates exactes ? Ce qu’ont donné les années 2016 à 2025, jour par jour.'
    css = css_page() + '\n' + lire(ROOT / 'templates' / 'fiche' / 'fiche.css') + CSS
    corps = f"""<body>
<div class="mg-haut">
<div class="mg-conteneur">
{entete(0)}
<main id="contenu">
<p class="rs-maquette">Maquette</p>
<h1 class="mg-titre mg-penche fi-titre">Risque météo de votre séjour</h1>
<div class="fi-verdict"><p><strong>Vos dates exactes, rejouées sur les 10 dernières années.</strong></p>
<p>Une moyenne mensuelle ne dit pas si votre semaine sera arrosée. Ici, on regarde ce qu’il s’est vraiment passé aux mêmes dates, année par année.</p></div>
</main>
</div>
</div>
<section class="mg-section">
<div class="mg-conteneur">
<form id="rs-form" class="rs-form">
<div class="rs-l-dest"><label for="rs-dest">Destination</label><input id="rs-dest" list="rs-dests" value="Lisbonne (Portugal)" autocomplete="off" required></div>
<div><label for="rs-date">Arrivée</label><input id="rs-date" type="date" value="2027-05-08" required></div>
<div><label for="rs-duree">Durée</label><select id="rs-duree">{durees}</select></div>
<button type="submit">Voir</button>
<datalist id="rs-dests">{options}</datalist>
</form>
<div id="rs-resultat" aria-live="polite"></div>
<p class="fi-note-tableau">{len(liste)} destinations disponibles (celles dont l’historique jour par jour est collecté). L’année de la date d’arrivée n’est pas prise en compte.</p>
</div>
</section>
<script type="application/json" id="rs-liste">{json.dumps(liste, ensure_ascii=False).replace('</', '<\\/')}</script>
<script src="/maquettes/risque.js" defer></script>
{pied()}
</body>
</html>"""
    return tete(titre, desc, site_url() + '/maquettes/risque-sejour', titre, [], css,
                robots='<meta name="robots" content="noindex, nofollow">') + corps


def main():
    liste = donnees()
    (SORTIE / 'risque.js').write_text(JS, encoding='utf-8')
    (SORTIE / 'risque-sejour.html').write_text(page(liste), encoding='utf-8')
    print(f'Maquette risque météo : {len(liste)} destinations, maquettes/risque-sejour.html')


if __name__ == '__main__':
    main()

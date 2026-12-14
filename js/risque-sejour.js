/* Risque météo d'un séjour (/risque-meteo-sejour).
 * Calcul et rendu identiques à lib/risque_page.py (calcul() et rendu()) : la page est
 * écrite par Python avec un exemple, ce script refait le calcul quand le visiteur change
 * de destination ou de dates. tests/test_risque_sejour.py compare les deux sorties.
 * Données : /donnees/risque/<slug>.json, une chaîne de 365 jours par année
 * (0 sec, 1 pluie selon le seuil du mois recalé sur les stations, 2 forte pluie 10 mm ou plus,
 * . donnée absente) et la température de l'après-midi par semaine. */
(function () {
  'use strict';
  var MOIS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'];
  var JM = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];

  function esc(s) { return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'); }
  function arr(x) { return Math.floor(x + 0.5 + 1e-9); }
  function f1(x) { var v = Math.floor(x * 10 + 0.5 + 1e-9) / 10; return (v === Math.floor(v) ? String(v) : v.toFixed(1)).replace('.', ','); }
  function doy(m, j) { var n = 0; for (var i = 0; i < m; i++) n += JM[i]; return n + Math.min(j, JM[m]) - 1; }
  function libelle(n) { var m = 0; n = ((n % 365) + 365) % 365; while (n >= JM[m]) { n -= JM[m]; m++; } return (n + 1) + ' ' + MOIS[m]; }
  function annees(n) { return n + (n > 1 ? ' années' : ' année'); }
  function jours(n) { return n + ' jour' + (n > 1 ? 's' : ''); }
  function limite(N) { return Math.max(1, arr(N / 7)); }  // même règle que le moteur (lib/date_engine.window)

  function sejours(D, d, N) {
    var r = [], nA = D.j.length;
    for (var a = 0; a < nA; a++) {
      var s = '', ok = true;
      for (var i = 0; i < N; i++) {
        var k = d + i, aa = a + Math.floor(k / 365);
        if (aa >= nA) { ok = false; break; }
        var c = D.j[aa].charAt(k % 365);
        if (c === '.') { ok = false; break; }
        s += c;
      }
      if (ok) r.push({ annee: D.y0 + a, j: s });
    }
    return r;
  }

  function calcul(D, d, N) {
    var B = sejours(D, d, N).map(function (s) {
      var p = 0, f = 0, serie = 0, max = 0;
      for (var i = 0; i < s.j.length; i++) {
        var c = s.j.charAt(i);
        if (c !== '0') { p++; serie++; if (serie > max) max = serie; } else serie = 0;
        if (c === '2') f++;
      }
      return { annee: s.annee, j: s.j, pluie: p, forte: f, serie: max };
    });
    if (B.length < 6) return null;
    var tot = 0, mn = N, mx = 0, lim = limite(N), secs = 0, fortes = 0, pire = B[0];
    B.forEach(function (b) {
      tot += b.pluie; mn = Math.min(mn, b.pluie); mx = Math.max(mx, b.pluie);
      if (b.pluie <= lim) secs++;
      if (b.forte > 0) fortes++;
      if (b.serie > pire.serie) pire = b;
    });
    var tx = 0;
    for (var i = 0; i < N; i++) tx += D.tx[Math.min(51, Math.floor(((d + i) % 365) / 7))];
    return { B: B, n: B.length, moy: tot / B.length, mn: mn, mx: mx, lim: lim, secs: secs, fortes: fortes, pire: pire, tx: tx / N };
  }

  function niveau(part) {
    if (part < 0.15) return ['faible', 'rs-faible'];
    if (part < 0.35) return ['modéré', 'rs-modere'];
    return ['élevé', 'rs-eleve'];
  }

  function rendu(dest, D, d, N) {
    var R = calcul(D, d, N);
    if (!R) return '<p>Pas assez d’années complètes pour ces dates.</p>';
    var nv = niveau(R.moy / N), croise = d + N - 1 >= 365;
    var h = '<div class="rs-verdict ' + nv[1] + '"><p class="rs-niveau">Risque de pluie : <strong>' + nv[0] + '</strong> <small>(' + arr(R.moy / N * 100) + ' % des jours)</small></p>'
      + '<p>Du ' + libelle(d) + ' au ' + libelle(d + N - 1) + ' ' + esc(dest.a) + ' ' + esc(dest.n) + ', on a compté en moyenne <strong>'
      + f1(R.moy) + ' jour' + (R.moy >= 2 ? 's' : '') + ' de pluie sur ' + N + '</strong> au cours des ' + R.n + ' dernières années'
      + (R.mn === R.mx ? '' : ' (de ' + R.mn + ' à ' + R.mx + ' selon les années)') + '.</p></div>'
      + '<ul class="rs-chiffres">'
      + '<li><strong>' + annees(R.secs) + ' sur ' + R.n + '</strong> : séjour presque sec (au plus ' + jours(R.lim) + ' de pluie)</li>'
      + '<li><strong>' + annees(R.fortes) + ' sur ' + R.n + '</strong> : au moins une forte pluie (10 mm ou plus en une journée)</li>'
      + '<li>Plus longue série de jours de pluie : <strong>' + jours(R.pire.serie) + '</strong> (' + an(R.pire.annee, croise) + ')</li>'
      + '<li>Après-midi vers <strong>' + arr(R.tx) + ' °C</strong> en moyenne</li>'
      + '</ul>'
      + '<h3>Année par année</h3><div class="rs-grille">';
    R.B.forEach(function (b) {
      h += '<div class="rs-ligne"><span class="rs-an">' + an(b.annee, croise) + '</span><span class="rs-cases">';
      for (var i = 0; i < b.j.length; i++) {
        var c = b.j.charAt(i), t = c === '2' ? 'forte pluie' : (c === '1' ? 'pluie' : 'sec');
        h += '<i class="rs-c' + c + '" title="' + libelle(d + i) + ' ' + (b.annee + Math.floor((d + i) / 365)) + ' : ' + t + '"></i>';
      }
      h += '</span><span class="rs-total">' + jours(b.pluie) + '</span></div>';
    });
    h += '</div><p class="rs-legende"><i class="rs-c0"></i> sec <i class="rs-c1"></i> pluie <i class="rs-c2"></i> forte pluie (10 mm ou plus)</p>'
      + '<h3>En décalant le séjour</h3><table class="rs-decalage"><thead><tr><th>Arrivée</th><th>Jours de pluie (moyenne)</th><th>Années presque sèches</th></tr></thead><tbody>';
    [-14, -7, 0, 7, 14].forEach(function (o) {
      var X = calcul(D, (d + o + 365) % 365, N);
      if (!X) return;
      var nom = o === 0 ? 'vos dates' : (o > 0 ? '+' : '−') + Math.abs(o / 7) + ' semaine' + (Math.abs(o) > 7 ? 's' : '');
      h += '<tr' + (o === 0 ? ' class="rs-vous"' : '') + '><td>' + libelle(d + o) + ' <small>(' + nom + ')</small></td><td>'
        + f1(X.moy) + ' sur ' + N + '</td><td>' + X.secs + ' sur ' + X.n + '</td></tr>';
    });
    h += '</tbody></table>'
      + '<p class="rs-note">Ce n’est pas une prévision : c’est ce qu’ont donné les années 2016 à 2025 aux mêmes dates. Sur dix années, un écart d’une ou deux années entre deux périodes ne veut pas dire grand-chose. '
      + 'Jour de pluie : même seuil que le reste du site, recalé mois par mois sur les stations météo. Voir aussi <a href="' + esc(dest.u) + '">la fiche complète</a>.</p>';
    return h;
  }
  function an(a, croise) { return croise ? a + '-' + String(a + 1).slice(2) : String(a); }

  if (typeof module === 'object' && module.exports) { module.exports = { rendu: rendu, doy: doy }; return; }

  // ── Page ──
  var $ = function (id) { return document.getElementById(id); };
  var L = JSON.parse($('rs-liste').textContent), parCle = {}, parSlug = {}, cache = {};
  L.forEach(function (x) { parCle[x.l.toLowerCase()] = x; parCle[x.n.toLowerCase()] = parCle[x.n.toLowerCase()] || x; parSlug[x.s] = x; });

  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function dateIso(mmdd) {  // prochaine occurrence de ce jour
    var t = new Date(), m = +mmdd.slice(0, 2), j = +mmdd.slice(3, 5), y = t.getFullYear();
    if (m - 1 < t.getMonth() || (m - 1 === t.getMonth() && j < t.getDate())) y++;
    return y + '-' + mmdd;
  }
  function lancer(compter) {
    var dest = parCle[$('rs-dest').value.trim().toLowerCase()];
    var dv = $('rs-date').value.split('-'), N = +$('rs-duree').value;
    if (!dest) { $('rs-resultat').innerHTML = '<p>Choisissez une destination dans la liste.</p>'; return; }
    if (dv.length < 3) return;
    var d = doy(+dv[1] - 1, +dv[2]);
    try { history.replaceState(null, '', '?d=' + dest.s + '&a=' + dv[1] + '-' + dv[2] + '&n=' + N); } catch (e) { /* adresse inchangée */ }
    if (compter && navigator.sendBeacon) navigator.sendBeacon('/api/clic?p=risque&d=' + encodeURIComponent(dest.s) + '&t=' + N);
    function montrer(D) { $('rs-resultat').innerHTML = rendu(dest, D, d, N); }
    if (cache[dest.s]) return montrer(cache[dest.s]);
    $('rs-resultat').innerHTML = '<p>Calcul…</p>';
    fetch('/donnees/risque/' + dest.s + '.json').then(function (r) { if (!r.ok) throw r; return r.json(); })
      .then(function (D) { cache[dest.s] = D; montrer(D); })
      .catch(function () { $('rs-resultat').innerHTML = '<p>Données introuvables pour cette destination.</p>'; });
  }
  $('rs-form').addEventListener('submit', function (e) { e.preventDefault(); lancer(true); });

  // Destination et dates passées dans l'adresse (liens des fiches et du moteur).
  var q = new URLSearchParams(location.search), qd = parSlug[q.get('d')], qa = q.get('a'), qn = +q.get('n');
  if (qd) $('rs-dest').value = qd.l;
  if (qa && /^\d\d-\d\d$/.test(qa)) $('rs-date').value = dateIso(qa);
  if (qn >= 2 && qn <= 31) $('rs-duree').value = String(qn);
  if (qd || qa || qn) lancer(false);
})();

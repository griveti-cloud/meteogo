/* Risque météo d'un séjour (/risque-meteo-sejour) et comparateur (/comparer-destinations-meteo).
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
  var AGR = [20, 31], CHAUD = 33;   // mêmes valeurs que lib/risque_page.py (AGREABLE, CHAUD)

  function esc(s) { return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'); }
  function arr(x) { return Math.floor(x + 0.5 + 1e-9); }
  function wilson(k, n) {  // comme lib/risque_page.wilson
    var z = 1.96, p = k / n, c = (p + z * z / (2 * n)) / (1 + z * z / n),
      e = z * Math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n);
    return [arr(Math.max(0, c - e) * 100), arr(Math.min(1, c + e) * 100)];
  }
  function f1(x) { var v = Math.floor(x * 10 + 0.5 + 1e-9) / 10; return (v === Math.floor(v) ? String(v) : v.toFixed(1)).replace('.', ','); }
  function doy(m, j) { var n = 0; for (var i = 0; i < m; i++) n += JM[i]; return n + Math.min(j, JM[m]) - 1; }
  function libelle(n) { var m = 0; n = ((n % 365) + 365) % 365; while (n >= JM[m]) { n -= JM[m]; m++; } return (n + 1) + ' ' + MOIS[m]; }
  function annees(n) { return n + (n > 1 ? ' années' : ' année'); }
  function jours(n) { return n + ' jour' + (n > 1 ? 's' : ''); }
  function limite(N) { return Math.max(1, arr(2 * N / 7)); }  // même règle que le moteur (lib/date_engine.window)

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
      if (ok) {
        var t = null;
        if (D.t) { t = []; for (var q = 0; q < N; q++) t.push(D.t[a + Math.floor((d + q) / 365)][(d + q) % 365]); }
        r.push({ annee: D.y0 + a, j: s, t: t });
      }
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
      var o = { annee: s.annee, j: s.j, t: s.t, pluie: p, forte: f, serie: max };
      if (s.t) {
        o.agr = 0; o.chaud = 0;
        for (var k = 0; k < s.j.length; k++) {
          if (s.j.charAt(k) === '0' && s.t[k] >= AGR[0] && s.t[k] <= AGR[1]) o.agr++;
          if (s.t[k] >= CHAUD) o.chaud++;
        }
      }
      return o;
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
    var R = { B: B, n: B.length, moy: tot / B.length, mn: mn, mx: mx, lim: lim, secs: secs, fortes: fortes, pire: pire, tx: tx / N, temp: B[0].t !== null };
    if (R.temp) {
      R.favMin = Math.ceil(7 * N / 10);
      var ag = 0, ch = 0, fv = 0;
      B.forEach(function (b) { ag += b.agr; ch += b.chaud; if (b.agr >= R.favMin) fv++; });
      R.agr = ag / B.length; R.chaud = ch / B.length; R.fav = fv;
    }
    return R;
  }

  function niveau(part) {
    if (part < 0.15) return ['faible', 'rs-faible'];
    if (part < 0.35) return ['modéré', 'rs-modere'];
    return ['élevé', 'rs-eleve'];
  }

  function rendu(dest, D, d, N, debut) {
    var R = calcul(D, d, N);
    if (!R) return '<p>Pas assez d’années complètes pour ces dates.</p>';
    var nv = niveau(R.moy / N), croise = d + N - 1 >= 365;
    var h = '<div class="rs-verdict ' + nv[1] + '"><p class="rs-niveau">Risque de pluie : <strong>' + nv[0] + '</strong> <small>(' + arr(R.moy / N * 100) + ' % des jours)</small></p>'
      + '<p>Du ' + (debut || libelle(d)) + ' au ' + libelle(d + N - 1) + ' ' + esc(dest.a) + ' ' + esc(dest.n) + ', on a compté en moyenne <strong>'
      + f1(R.moy) + ' jour' + (R.moy >= 2 ? 's' : '') + ' de pluie sur ' + N + '</strong> au cours des ' + R.n + ' dernières années'
      + (R.mn === R.mx ? '' : ' (de ' + R.mn + ' à ' + R.mx + ' selon les années)') + '.</p></div>'
      + '<ul class="rs-chiffres">'
      + '<li><strong>' + annees(R.secs) + ' sur ' + R.n + '</strong> : séjour plutôt sec (au plus ' + jours(R.lim) + ' de pluie)</li>'
      + '<li><strong>' + annees(R.fortes) + ' sur ' + R.n + '</strong> : au moins une forte pluie (10 mm ou plus en une journée)</li>'
      + '<li>Plus longue série de jours de pluie : <strong>' + jours(R.pire.serie) + '</strong> (' + an(R.pire.annee, croise) + ')</li>'
      + '<li>Après-midi vers <strong>' + arr(R.tx) + ' °C</strong> en moyenne</li>'
      + (R.temp ? '<li><strong>' + f1(R.agr) + ' journée' + (R.agr >= 2 ? 's' : '') + ' agréable' + (R.agr >= 2 ? 's' : '') + ' sur ' + N + '</strong> '
          + 'en moyenne (sans pluie, entre ' + AGR[0] + ' et ' + AGR[1] + ' °C l’après-midi)</li>'
          + '<li><strong>' + annees(R.fav) + ' sur ' + R.n + '</strong> : séjour favorable (au moins ' + R.favMin + ' journées agréables sur ' + N + ')</li>'
          + (R.chaud > 0 ? '<li>Fortes chaleurs (' + CHAUD + ' °C ou plus) : <strong>' + f1(R.chaud) + ' jour' + (R.chaud >= 2 ? 's' : '') + '</strong> en moyenne</li>' : '') : '')
      + '</ul>' + (function (w) {
        return '<p class="rs-precision">Sur ' + R.n + ' années seulement, ces proportions restent indicatives : « ' + annees(R.secs) + ' sur ' + R.n
          + ' » correspond à une chance de séjour plutôt sec comprise à peu près entre ' + w[0] + ' et ' + w[1] + ' % (intervalle de confiance à 95 %).</p>';
      })(wilson(R.secs, R.n))
      + '<h2 class="rs-h2">Année par année</h2><div class="rs-grille">';
    R.B.forEach(function (b) {
      h += '<div class="rs-ligne"><span class="rs-an">' + an(b.annee, croise) + '</span><span class="rs-cases">';
      for (var i = 0; i < b.j.length; i++) {
        var c = b.j.charAt(i), t = c === '2' ? 'forte pluie' : (c === '1' ? 'pluie' : 'sec');
        h += '<i class="rs-c' + c + '" title="' + libelle(d + i) + ' ' + (b.annee + Math.floor((d + i) / 365)) + ' : ' + t + (b.t ? ', ' + b.t[i] + ' °C' : '') + '"></i>';
      }
      h += '</span><span class="rs-total">' + jours(b.pluie) + '</span></div>';
    });
    h += '</div><p class="rs-legende"><i class="rs-c0"></i> sec <i class="rs-c1"></i> pluie <i class="rs-c2"></i> forte pluie (10 mm ou plus)</p>'
      + '<h2 class="rs-h2">En décalant le séjour</h2><table class="rs-decalage"><thead><tr><th>Arrivée</th><th>Jours de pluie (moyenne)</th><th>Années plutôt sèches</th>' + (R.temp ? '<th>Séjours favorables</th>' : '') + '</tr></thead><tbody>';
    [-14, -7, 0, 7, 14].forEach(function (o) {
      var X = calcul(D, (d + o + 365) % 365, N);
      if (!X) return;
      var nom = o === 0 ? 'vos dates' : (o > 0 ? '+' : '−') + Math.abs(o / 7) + ' semaine' + (Math.abs(o) > 7 ? 's' : '');
      h += '<tr' + (o === 0 ? ' class="rs-vous"' : '') + '><td>' + libelle(d + o) + ' <small>(' + nom + ')</small></td><td>'
        + f1(X.moy) + ' sur ' + N + '</td><td>' + X.secs + ' sur ' + X.n + '</td>' + (R.temp ? '<td>' + X.fav + ' sur ' + X.n + '</td>' : '') + '</tr>';
    });
    h += '</tbody></table>'
      + '<p class="rs-note">Ce n’est pas une prévision : c’est ce qu’ont donné les années 2016 à 2025 aux mêmes dates. Sur dix années, un écart d’une ou deux années entre deux périodes ne veut pas dire grand-chose. '
      + 'Jour de pluie : même seuil que le reste du site, recalé mois par mois sur les stations météo. '
      + (R.temp ? 'Température jour par jour : réanalyse MERRA-2 (NASA POWER), recalée sur les moyennes mensuelles du site. ' : '')
      + 'Voir aussi <a href="' + esc(dest.u) + '">la fiche complète</a>.</p>';
    return h;
  }
  function moisDuJour(i) { var m = 0; while (i >= JM[m]) { i -= JM[m]; m++; } return m; }
  function notePeriode(D, d, N) { var s = 0; for (var i = 0; i < N; i++) s += D.s[moisDuJour((d + i) % 365)]; return s / N; }
  function mmjj(d) { d = d % 365; var m = moisDuJour(d), c = 0; for (var i = 0; i < m; i++) c += JM[i]; return (m < 9 ? '0' : '') + (m + 1) + '-' + (d - c + 1 < 10 ? '0' : '') + (d - c + 1); }
  function cmp(a, b) { for (var i = 0; i < a.length; i++) { if (a[i] < b[i]) return -1; if (a[i] > b[i]) return 1; } return 0; }

  // Comparaison par usage (audit Excellence, ST2) : même logique que lib/risque_page.verdict
  function moyPeriode(V, d, N) { if (!V) return null; var s = 0; for (var i = 0; i < N; i++) s += V[moisDuJour((d + i) % 365)]; return s / N; }
  function r10(x) { return Math.floor(x * 10 + 0.5 + 1e-9); }
  function trier(L, cle) {
    return L.filter(function (t) { return t[cle] !== null; }).sort(function (p, q) { return cmp([-r10(p[cle]), p.R.moy, p.x.s], [-r10(q[cle]), q.R.moy, q.x.s]); });
  }
  function raisons(a, b, N, plage) {
    var r = [];
    if (plage && a.mer !== null && b.mer !== null && arr(a.mer) - arr(b.mer) >= 1) r.push('mer plus chaude (' + arr(a.mer) + ' °C contre ' + arr(b.mer) + ' °C)');
    if (b.R.moy - a.R.moy >= 0.5) r.push('moins de jours de pluie (' + f1(a.R.moy) + ' contre ' + f1(b.R.moy) + ' sur ' + N + ')');
    if (Math.abs(arr(a.R.tx) - arr(b.R.tx)) >= 2) r.push('après-midi à ' + arr(a.R.tx) + ' °C contre ' + arr(b.R.tx) + ' °C');
    if (!r.length) r.push('un meilleur équilibre entre chaleur, pluie et soleil');
    return r.join(', ');
  }
  function gagnant(L, cle, N, titre, plage) {
    var P = trier(L, cle);
    if (P.length < 2) return '';
    var a = P[0], b = P[1];
    if (r10(a[cle]) === r10(b[cle])) return '<li><strong>' + titre + ' :</strong> égalité entre ' + esc(a.x.n) + ' et ' + esc(b.x.n) + ' (' + f1(a[cle]) + '/10).</li>';
    return '<li><strong>' + titre + ' : ' + esc(a.x.n) + '</strong> (' + f1(a[cle]) + '/10) devant ' + esc(b.x.n) + ' (' + f1(b[cle]) + '/10) : ' + raisons(a, b, N, plage) + '.</li>';
  }
  function verdict(L, N) {
    if (L.length < 2) return '';
    var g = gagnant(L, 'note', N, 'Météo générale', false), p = gagnant(L, 'plage', N, 'Plage', true);
    var sans = L.filter(function (t) { return t.plage === null; }).map(function (t) { return t.x.n; });
    var h = '<div class="rc-verdict"><p class="rc-verdict-titre">Qui l’emporte ?</p><ul>' + g + p + '</ul>';
    var PG = trier(L, 'note'), PP = trier(L, 'plage');
    if (p && PP.length >= 2 && r10(PP[0].plage) !== r10(PP[1].plage) && PG[0].x.s !== PP[0].x.s)
      h += '<p>Le gagnant change selon le projet : la note plage tient compte de la mer et des vagues, la note générale non.</p>';
    if (sans.length && p) h += '<p class="rs-note">Pas de note plage pour ' + esc(sans.join(', ')) + ' (destination non côtière).</p>';
    return h + '</div>';
  }

  function comparer(dests, Ds, d, N, debut) {
    var L = [];
    dests.forEach(function (x, k) { var R = calcul(Ds[k], d, N); if (R) L.push({ x: x, R: R, note: notePeriode(Ds[k], d, N), plage: moyPeriode(Ds[k].b, d, N), mer: moyPeriode(Ds[k].m, d, N) }); });
    if (!L.length) return '<p>Pas assez d’années complètes pour ces dates.</p>';
    L.sort(function (p, q) { return cmp([-r10(p.note), p.R.moy, p.x.s], [-r10(q.note), q.R.moy, q.x.s]); });
    var croise = d + N - 1 >= 365;
    var h = '<p class="rc-periode">Du ' + (debut || libelle(d)) + ' au ' + libelle(d + N - 1) + ', ' + N + ' jours, années ' + (croise ? '2016-17 à 2024-25' : '2016 à 2025') + '.</p>' + verdict(L, N)
      + '<div class="rc-defil"><table class="rc-table"><thead><tr><th>Destination</th><th>Note MeteoGo</th><th>Note plage</th>'
      + '<th>Après-midi</th><th>Mer</th><th>Jours de pluie</th><th>Séjours plutôt secs</th><th>Séjours favorables</th><th>Au moins une forte pluie</th>'
      + '<th>Vol depuis Paris</th><th><span class="rc-cache">Détail</span></th></tr></thead><tbody>';
    L.forEach(function (t) {
      var x = t.x, R = t.R, nv = niveau(R.moy / N);
      h += '<tr><th scope="row"><a href="' + esc(x.u) + '">' + esc(x.n) + '</a></th>'
        + '<td data-l="Note MeteoGo"><span class="rc-note">' + f1(t.note) + '</span>/10</td>'
        + (t.plage !== null ? '<td data-l="Note plage">' + f1(t.plage) + '/10</td>' : '<td data-l="Note plage">–</td>')
        + '<td data-l="Après-midi">' + arr(R.tx) + ' °C</td>'
        + (t.mer !== null ? '<td data-l="Mer">' + arr(t.mer) + ' °C</td>' : '<td data-l="Mer">–</td>')
        + '<td data-l="Jours de pluie"><span class="rc-pastille ' + nv[1] + '">' + f1(R.moy) + ' sur ' + N + '</span></td>'
        + '<td data-l="Séjours plutôt secs"><strong>' + R.secs + ' sur ' + R.n + '</strong> <small>(' + arr(R.secs / R.n * 100) + ' %)</small></td>'
        + (R.temp ? '<td data-l="Séjours favorables">' + R.fav + ' sur ' + R.n + '</td>' : '<td data-l="Séjours favorables">–</td>')
        + '<td data-l="Au moins une forte pluie">' + R.fortes + ' sur ' + R.n + '</td>'
        + '<td data-l="Vol depuis Paris">≈ ' + esc(x.v || '–') + '</td>'
        + '<td class="rc-detail"><a href="/risque-meteo-sejour?d=' + x.s + '&amp;a=' + mmjj(d) + '&amp;n=' + N + '">Jour par jour</a></td></tr>';
    });
    h += '</tbody></table></div>'
      + '<p class="rs-note">Note MeteoGo et note plage : moyennes des notes mensuelles sur les jours du séjour, comme dans « Où partir » ; '
      + '« – » : donnée absente (pas de mer, par exemple), jamais comptée comme zéro. Vol : direct, estimé depuis Paris. '
      + 'Séjour plutôt sec : au plus ' + jours(limite(N)) + ' de pluie, la même règle que le moteur. '
      + 'Séjour favorable : au moins ' + Math.ceil(7 * N / 10) + ' journées agréables sur ' + N + ' (sans pluie, entre ' + AGR[0] + ' et ' + AGR[1] + ' °C). '
      + 'Ce n’est pas une prévision : c’est ce qu’ont donné les années 2016 à 2025 aux mêmes dates ; sur dix années, '
      + 'un écart d’une ou deux années ne veut pas dire grand-chose.</p>';
    return h;
  }
  function an(a, croise) { return croise ? a + '-' + String(a + 1).slice(2) : String(a); }

  if (typeof module === 'object' && module.exports) { module.exports = { rendu: rendu, comparer: comparer, doy: doy }; return; }

  // ── Page ──
  var $ = function (id) { return document.getElementById(id); };
  var L = JSON.parse($('rs-liste').textContent), parCle = {}, parSlug = {}, cache = {};
  L.forEach(function (x) { parCle[x.l.toLowerCase()] = x; parCle[x.n.toLowerCase()] = parCle[x.n.toLowerCase()] || x; parSlug[x.s] = x; });

  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function dateIso(mmdd) {  // prochaine occurrence de ce jour qui existe (29 février : prochaine année bissextile)
    var t = new Date(), m = +mmdd.slice(0, 2), j = +mmdd.slice(3, 5), y = t.getFullYear();
    if (m - 1 < t.getMonth() || (m - 1 === t.getMonth() && j < t.getDate())) y++;
    for (var k = 0; k < 8; k++, y++) { var x = new Date(Date.UTC(y, m - 1, j)); if (x.getUTCMonth() === m - 1 && x.getUTCDate() === j) return y + '-' + mmdd; }
    return '';
  }
  function charger(slug) {
    if (cache[slug]) return Promise.resolve(cache[slug]);
    return fetch('/donnees/risque/' + slug + '.json').then(function (r) { if (!r.ok) throw r; return r.json(); })
      .then(function (D) { cache[slug] = D; return D; });
  }
  function dates() {
    var dv = $('rs-date').value.split('-');
    // 29 février : données du 28 (calendrier climatique de 365 jours), mais le séjour affiché commence bien le 29
    return dv.length < 3 ? null : { d: doy(+dv[1] - 1, +dv[2]), a: dv[1] + '-' + dv[2], n: +$('rs-duree').value,
      debut: (+dv[1] === 2 && +dv[2] === 29) ? '29 février' : null };
  }
  function adresse(q) { try { history.replaceState(null, '', q); } catch (e) { /* adresse inchangée */ } }
  var COMP = !!$('rc-form');

  function lancer(compter) {
    var t = dates();
    if (!t) {   // date absente ou impossible : on n'affiche plus l'ancien résultat (audit du 15/12/2026)
      $('rs-resultat').innerHTML = '<p role="alert">Date d’arrivée manquante ou impossible : choisissez une date valide.</p>';
      $('rs-date').setAttribute('aria-invalid', 'true');
      $('rs-date').focus();
      return;
    }
    $('rs-date').removeAttribute('aria-invalid');
    if (COMP) {
      var ds = [], vus = {};
      for (var i = 0; i < 4; i++) {
        var v = $('rc-d' + i).value.trim();
        if (!v) continue;
        var x = parCle[v.toLowerCase()];
        if (!x) { $('rs-resultat').innerHTML = '<p>« ' + esc(v) + ' » : choisissez une destination dans la liste.</p>'; return; }
        if (!vus[x.s]) { vus[x.s] = 1; ds.push(x); }
      }
      if (ds.length < 2) { $('rs-resultat').innerHTML = '<p>Choisissez au moins deux destinations.</p>'; return; }
      adresse('?c=' + ds.map(function (x) { return x.s; }).join(',') + '&a=' + t.a + '&n=' + t.n);
      if (compter && navigator.sendBeacon) navigator.sendBeacon('/api/clic?p=comparer&d=' + encodeURIComponent(ds.map(function (x) { return x.s; }).join('_')) + '&t=' + t.n);
      $('rs-resultat').innerHTML = '<p>Calcul…</p>';
      Promise.all(ds.map(function (x) { return charger(x.s); }))
        .then(function (Ds) { $('rs-resultat').innerHTML = comparer(ds, Ds, t.d, t.n, t.debut); })
        .catch(function () { $('rs-resultat').innerHTML = '<p>Données introuvables pour une des destinations.</p>'; });
      return;
    }
    var dest = parCle[$('rs-dest').value.trim().toLowerCase()];
    if (!dest) { $('rs-resultat').innerHTML = '<p>Choisissez une destination dans la liste.</p>'; return; }
    adresse('?d=' + dest.s + '&a=' + t.a + '&n=' + t.n);
    $('rs-comparer').setAttribute('href', '/comparer-destinations-meteo?c=' + dest.s + '&a=' + t.a + '&n=' + t.n);
    if (compter && navigator.sendBeacon) navigator.sendBeacon('/api/clic?p=risque&d=' + encodeURIComponent(dest.s) + '&t=' + t.n);
    $('rs-resultat').innerHTML = '<p>Calcul…</p>';
    charger(dest.s).then(function (D) { $('rs-resultat').innerHTML = rendu(dest, D, t.d, t.n, t.debut); })
      .catch(function () { $('rs-resultat').innerHTML = '<p>Données introuvables pour cette destination.</p>'; });
  }
  $(COMP ? 'rc-form' : 'rs-form').addEventListener('submit', function (e) { e.preventDefault(); lancer(true); });

  // Destinations et dates passées dans l'adresse (liens des fiches, du moteur et de l'outil).
  var q = new URLSearchParams(location.search), qa = q.get('a'), qn = +q.get('n'), change = false;
  if (COMP && q.get('c')) {
    var cs = q.get('c').split(',').filter(function (s) { return parSlug[s]; }).slice(0, 4);
    for (var k = 0; k < 4; k++) $('rc-d' + k).value = cs[k] ? parSlug[cs[k]].l : '';
    change = cs.length > 0;
    if (cs.length === 1) {   // venu de l'outil de risque : une destination, le visiteur ajoute les autres
      if (qa && /^\d\d-\d\d$/.test(qa)) $('rs-date').value = dateIso(qa);
      if (qn >= 2 && qn <= 31) $('rs-duree').value = String(qn);
      $('rs-resultat').innerHTML = '<p>Ajoutez une à trois destinations à comparer avec ' + esc(parSlug[cs[0]].n) + ', puis « Comparer ».</p>';
      $('rc-d1').focus();
      change = false; qa = null; qn = 0;
    }
  }
  if (!COMP && parSlug[q.get('d')]) { $('rs-dest').value = parSlug[q.get('d')].l; change = true; }
  if (qa && /^\d\d-\d\d$/.test(qa)) { $('rs-date').value = dateIso(qa); change = true; }
  if (qn >= 2 && qn <= 31) { $('rs-duree').value = String(qn); change = true; }
  if (change) lancer(false);
})();

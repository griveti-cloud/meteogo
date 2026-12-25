/* Accueil MeteoGo (generate_accueil.py) : phrase-moteur, réponse immédiate,
 * onglet « Quand partir ? », cartes du mois, envies, calendrier climatique.
 * Le HTML écrit par le générateur est l'état par défaut ; ce script ne fait
 * que le recalculer après une action du visiteur, avec les données du moteur
 * insérées dans la page (#mg-donnees, notes en dixièmes). */
(function () {
  'use strict';
  var el = document.getElementById('mg-donnees');
  if (!el) return;
  var D = JSON.parse(el.textContent);
  var INI = ['J', 'F', 'M', 'A', 'M', 'J', 'J', 'A', 'S', 'O', 'N', 'D'];
  function $(id) { return document.getElementById(id); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function note(t) { return Math.floor(t / 10) + ',' + (t % 10); }
  function note10(t) { return note(t) + '<span class="mg-sur10">/10</span>'; }
  function ton(t) { return t >= D.bon ? 'n-bon' : (t >= 50 ? 'n-moyen' : 'n-faible'); }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function hav(a, b, c, d) { var r = Math.PI / 180, p1 = a * r, p2 = c * r, dp = p2 - p1, dl = (d - b) * r; return 2 * 6371 * Math.asin(Math.sqrt(Math.pow(Math.sin(dp / 2), 2) + Math.cos(p1) * Math.cos(p2) * Math.pow(Math.sin(dl / 2), 2))); }
  function vol(dep, la, lo) { var t = Math.floor((0.75 + hav(dep[1], dep[2], la, lo) / 850) * 12 + 0.5) * 5; return Math.floor(t / 60) + ' h ' + pad(t % 60); }
  function liste(m) { return m.length === 1 ? m[0] : m.slice(0, -1).join(', ') + ' et ' + m[m.length - 1]; }
  var lent = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function pilier(mi) { return mi === 12 ? D.annee : '/ou-partir-en-' + D.url[mi]; }

  // ── Menus de la phrase : largeur ajustée au texte (navigateurs sans field-sizing) ──
  var ajuste = !(window.CSS && CSS.supports && CSS.supports('field-sizing', 'content'));
  function largeur(s) {
    if (!ajuste || !s.offsetParent) return;
    var m = document.createElement('span'), cs = getComputedStyle(s);
    m.style.cssText = 'position:absolute;visibility:hidden;white-space:pre;font:' + cs.font + ';letter-spacing:' + cs.letterSpacing;
    m.textContent = s.options[s.selectedIndex] ? s.options[s.selectedIndex].text : '';
    document.body.appendChild(m);
    s.style.width = Math.ceil(m.getBoundingClientRect().width + parseFloat(cs.paddingLeft) + parseFloat(cs.paddingRight) + 2) + 'px';
    m.remove();
  }
  function ajusteTout() { Array.prototype.forEach.call(document.querySelectorAll('.mg-choix select'), largeur); }

  // ── Onglets ──
  var onglets = [$('onglet-ou'), $('onglet-quand')];
  function montre(i, focus) {
    onglets.forEach(function (o, k) {
      var on = k === i;
      o.setAttribute('aria-selected', on ? 'true' : 'false');
      o.tabIndex = on ? 0 : -1;
      $(o.getAttribute('aria-controls')).hidden = !on;
    });
    if (focus) onglets[i].focus();
    ajusteTout();
  }
  onglets.forEach(function (o, k) {
    o.addEventListener('click', function () { montre(k); });
    o.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') { e.preventDefault(); montre(1 - k, true); }
    });
  });
  function depuisAncre() {
    if (location.hash === '#quand' || location.hash === '#ou') {
      montre(location.hash === '#quand' ? 1 : 0);
      var h = document.querySelector('.mg-onglets');
      if (h && h.scrollIntoView) h.scrollIntoView({ block: 'center', behavior: lent ? 'auto' : 'smooth' });
    }
  }
  window.addEventListener('hashchange', depuisAncre);

  // ── « Où partir ? » : réponse immédiate ──
  var fMois = $('mg-mois'), fEnvie = $('mg-envie'), fDep = $('mg-depart'), form = $('mg-form-ou');
  function envie() { var v = fEnvie.value || 'soleil'; for (var i = 0; i < D.env.length; i++) if (D.env[i][0] === v) return D.env[i]; return D.env[0]; }
  function depart() { var v = fDep.value; for (var i = 0; i < D.deps.length; i++) if ((i === 0 ? '' : D.deps[i][0].toLowerCase()) === v) return D.deps[i]; return D.deps[0]; }
  function reponse() {
    var mi = Number(fMois.value), e = envie(), dep = depart(), rangs = (D.top[e[1]] || [])[mi] || [];
    $('mg-reponse-tete').textContent = 'Réponse immédiate · ' + D.mois[mi] + ' · ' + e[2].toLowerCase() + ' · climat 2016-2025, pas une prévision';
    // rang à égalité de note affichée (1, 1, 3), comme generate_accueil.rang_egal
    var egal = false;
    $('mg-top').innerHTML = rangs.map(function (r, i) {
      var d = D.d[r[0]], rg = 1, n = 0;
      rangs.forEach(function (x) { if (x[1] > r[1]) rg++; if (x[1] === r[1]) n++; });
      if (n > 1) egal = true;
      return '<li><span class="mg-top-rang"' + (n > 1 ? ' title="ex æquo"' : '') + '>' + rg + '</span><span class="mg-top-nom"><a href="' + (mi === 12 || d[4] ? '/meilleure-periode-' + r[0] : '/' + r[0] + '-meteo-' + D.url[mi] + (e[1] === 'plage' ? '?envie=plage' : '')) + '">' + esc(d[0]) +
        '</a><span class="mg-top-sous">' + esc(d[1]) + ' · ' + r[2] + ' °C · ≈ ' + vol(dep, d[2], d[3]) + ' de vol</span></span><span class="mg-note">' + note10(r[1]) + '</span></li>';
    }).join('');
    $('mg-hors-saison').hidden = !(rangs.length === 0 || rangs[0][1] < D.bon);
    $('mg-egalite').hidden = !egal;
    $('mg-depart-nom').textContent = dep[0];
    form.action = pilier(mi);
  }
  [fMois, fEnvie, fDep].forEach(function (s) { s.addEventListener('change', function () { largeur(s); reponse(); }); });
  fDep.addEventListener('change', function () {
    var i = D.deps.indexOf(depart());
    try { localStorage.setItem('bdw_dep_fr', JSON.stringify({ i: i })); } catch (e) {}
  });
  // Mois par défaut : le mois en cours au moment de l'ouverture (la page est générée à la publication,
  // son mois peut donc être périmé). Demande de Gilles du 25/12/2026.
  var moisCourant = new Date().getMonth();
  if (Number(fMois.value) !== moisCourant && fMois.querySelector('option[value="' + moisCourant + '"]')) {
    fMois.value = moisCourant; largeur(fMois); reponse();
  }

  // ville de départ déjà choisie sur une page « Où partir en [mois] »
  var choisie = false;
  try {
    var sd = JSON.parse(localStorage.getItem('bdw_dep_fr') || 'null');
    if (sd && sd.i >= 0 && D.deps[sd.i]) { choisie = true; if (sd.i > 0) { fDep.value = D.deps[sd.i][0].toLowerCase(); reponse(); } }
  } catch (e) {}

  // Sinon, ville de départ la plus proche du visiteur, d'après la position approximative que Cloudflare
  // déduit de l'adresse IP (/api/geo, worker-assets.js) : aucune demande d'autorisation, rien n'est enregistré.
  // Au-delà de 300 km de toute ville de la liste (visiteur à l'étranger), Paris reste le départ.
  if (!choisie && window.fetch) {
    fetch('/api/geo').then(function (r) { return r.ok ? r.json() : null; }).then(function (g) {
      if (!g || typeof g.lat !== 'number' || typeof g.lon !== 'number') return;
      var best = 0, dmin = Infinity;
      D.deps.forEach(function (d, i) { var k = hav(g.lat, g.lon, d[1], d[2]); if (k < dmin) { dmin = k; best = i; } });
      if (dmin > 300 || best === 0) return;
      fDep.value = D.deps[best][0].toLowerCase(); largeur(fDep); reponse();
    }).catch(function () {});
  }

  // Envoi : page du mois (ou des dates, ou des vacances), réglages non par défaut dans l'adresse
  form.addEventListener('submit', function (ev) {
    ev.preventDefault();
    var mi = Number(fMois.value), q = [], hash = '';
    Array.prototype.forEach.call(form.elements, function (c) {
      if (!c.name || !c.value || c.name === 'vacances') return;
      if ((c.name === 'du' || c.name === 'au') && !(form.elements.du.value && form.elements.au.value)) return;
      q.push(encodeURIComponent(c.name) + '=' + encodeURIComponent(c.value));
    });
    var du = form.elements.du.value, vac = form.elements.vacances.value;
    if (vac && D.vac[vac] != null) { mi = D.vac[vac]; hash = '#' + vac; q = q.filter(function (p) { return !/^(du|au)=/.test(p); }); }
    else if (du && form.elements.au.value) mi = Number(du.slice(5, 7)) - 1;
    location.href = pilier(mi) + (q.length ? '?' + q.join('&') : '') + hash;
  });

  // ── « Quand partir ? » ──
  var fDest = $('mg-dest');
  function quand() {
    var s = fDest.value;
    if (s === 'autre') { location.href = '/destinations'; return; }
    var r = null;
    for (var i = 0; i < D.cal.length; i++) if (D.cal[i][0] === s) r = D.cal[i];
    if (!r) return;
    var v = r[2], best = Math.max.apply(null, v), mois = [], bons = 0;
    v.forEach(function (t, k) { if (t === best) mois.push(D.mois[k]); if (t >= D.bon) bons++; });
    $('mg-quand-nom').textContent = r[1];
    $('mg-quand-meilleur').textContent = (mois.length === 1 ? 'Meilleur mois : ' : 'Meilleurs mois : ') + liste(mois) + ' (' + note(best) + ')';
    $('mg-quand-bons').textContent = bons === 0 ? 'Aucun mois à 7,6 ou plus' : bons + (bons === 1 ? ' bon mois sur 12' : ' bons mois sur 12');
    $('mg-quand-bande').innerHTML = bande(v, r[1]);
    $('mg-quand-lien').href = '/meilleure-periode-' + s;
  }
  function bande(v, nom) {
    return v.map(function (t, k) { var ti = esc((nom ? nom + ', ' : '') + D.mois[k] + ' : ' + note(t)); return '<span class="' + ton(t) + '" title="' + ti + '" aria-label="' + ti + '">' + INI[k] + '</span>'; }).join('');
  }
  fDest.addEventListener('change', function () { largeur(fDest); quand(); });

  // ── Cartes du mois : partout / à moins de 4 h ──
  Array.prototype.forEach.call(document.querySelectorAll('.mg-pastille'), function (b, _, all) {
    b.addEventListener('click', function () {
      Array.prototype.forEach.call(all, function (x) { var on = x === b; x.setAttribute('aria-pressed', on ? 'true' : 'false'); $(x.getAttribute('aria-controls')).hidden = !on; });
    });
  });

  // ── Envies : règlent la phrase du haut ──
  Array.prototype.forEach.call(document.querySelectorAll('.mg-theme[data-envie]'), function (a) {
    a.addEventListener('click', function (ev) {
      ev.preventDefault();
      montre(0);
      fMois.value = String(D.m);
      fEnvie.value = a.dataset.envie === 'soleil' ? '' : a.dataset.envie;
      largeur(fMois); largeur(fEnvie); reponse();
      var h = document.querySelector('.mg-onglets');
      if (h && h.scrollIntoView) h.scrollIntoView({ block: 'start', behavior: lent ? 'auto' : 'smooth' });
      fEnvie.focus({ preventScroll: true });
    });
  });

  // ── Calendrier climatique : classement par mois ──
  function classe(mi) {
    var rows = D.cal.slice().sort(function (a, b) { return (b[2][mi] - a[2][mi]) || a[1].localeCompare(b[1], 'fr'); });
    $('mg-cal-corps').innerHTML = rows.map(function (r) {
      return '<tr><th scope="row"><a href="/meilleure-periode-' + r[0] + '">' + esc(r[1]) + '</a></th>' + r[2].map(function (t, k) {
        return '<td class="' + ton(t) + '" title="' + esc(r[1] + ', ' + D.mois[k] + ' : ' + note(t)) + '">' + note(t) + '</td>';
      }).join('') + '</tr>';
    }).join('');
    $('mg-cal-bandes').innerHTML = rows.slice(0, 8).map(function (r) {
      return '<li><a href="/meilleure-periode-' + r[0] + '"><span class="mg-bandes-tete">' + esc(r[1]) + '<span>' + D.mois[mi] + ' : <strong>' + note(r[2][mi]) +
        '</strong></span></span><span class="mg-bande">' + bande(r[2], r[1]) + '</span></a></li>';
    }).join('');
    Array.prototype.forEach.call(document.querySelectorAll('[data-mois]'), function (b) { b.setAttribute('aria-pressed', Number(b.dataset.mois) === mi ? 'true' : 'false'); });
  }
  Array.prototype.forEach.call(document.querySelectorAll('button[data-mois]'), function (b) {
    b.addEventListener('click', function () { classe(Number(b.dataset.mois)); });
  });

  // Menu mobile : se referme après un choix (ancres de la même page)
  var menu = document.querySelector('.mg-menu');
  if (menu) menu.addEventListener('click', function (e) { if (e.target.closest('a')) menu.open = false; });

  depuisAncre();
  ajusteTout();
  window.addEventListener('load', ajusteTout);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(ajusteTout);
})();

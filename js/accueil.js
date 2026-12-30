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
  var fMois = $('mg-mois'), fEnvie = $('mg-envie'), form = $('mg-form-ou');
  // Lieu de départ (demande de Gilles du 25/12/2026) : la phrase montre le lieu réel (« depuis Dijon »), sans menu ;
  // il se change dans les filtres, où l'on peut chercher n'importe quel lieu du monde. Ordre de priorité :
  // choix fait pendant la visite (sessionStorage bdw_dep_fr, partagé avec le moteur), sinon position
  // approximative (/api/geo), sinon Paris. Le choix ne survit pas à la fermeture de l'application : à chaque
  // ouverture, le départ redevient la position du moment (demande de Gilles du 30/12/2026).
  var dep = { n: D.deps[0][0], la: D.deps[0][1], lo: D.deps[0][2], i: 0 }, geo = null;
  function envie() { var v = fEnvie.value || 'soleil'; for (var i = 0; i < D.env.length; i++) if (D.env[i][0] === v) return D.env[i]; return D.env[0]; }
  function depart() { return [dep.n, dep.la, dep.lo]; }
  // Trajet proche (distance en km) ou lointain (temps de vol) : même règle que lib/trajet.py.
  // Moins de 800 km, même terre ferme que le départ (carte terre et mer de 0,25°) et pas plus de 150 km
  // de mer en ligne droite. Hors de la carte, seul le seuil de 800 km compte.
  var TERRE = null, TERRE_COMP = {};
  function terreCharger(t) { if (!t || TERRE) return; var b = atob(t.bits), u = new Uint8Array(b.length); for (var k = 0; k < b.length; k++) u[k] = b.charCodeAt(k); TERRE = { lon0: t.lon0, lat0: t.lat0, pas: t.pas, w: t.largeur, h: t.hauteur, u: u }; }
  function tCase(la, lo) { return [Math.floor((la - TERRE.lat0) / TERRE.pas), Math.floor((lo - TERRE.lon0) / TERRE.pas)]; }
  function tDedans(j, i) { return j >= 0 && j < TERRE.h && i >= 0 && i < TERRE.w; }
  function tTerreC(j, i) { var k = j * TERRE.w + i; return !!(TERRE.u[k >> 3] & (0x80 >> (k & 7))); }
  function tTerre(la, lo) { var c = tCase(la, lo); return !tDedans(c[0], c[1]) || tTerreC(c[0], c[1]); }
  function tCaseTerre(la, lo) {
    var c = tCase(la, lo);
    if (!tDedans(c[0], c[1])) return null;
    for (var r = 0; r < 3; r++) for (var dj = -r; dj <= r; dj++) for (var di = -r; di <= r; di++) {
      var j = c[0] + dj, i = c[1] + di;
      if (Math.max(Math.abs(dj), Math.abs(di)) === r && tDedans(j, i) && tTerreC(j, i)) return j * TERRE.w + i;
    }
    return null;
  }
  function tComposante(k0) {
    if (TERRE_COMP[k0]) return TERRE_COMP[k0];
    var vu = {}, pile = [k0]; vu[k0] = true;
    while (pile.length) {
      var k = pile.pop(), j = Math.floor(k / TERRE.w), i = k % TERRE.w;
      for (var dj = -1; dj <= 1; dj++) for (var di = -1; di <= 1; di++) {
        var a = j + dj, b = i + di;
        if (tDedans(a, b) && tTerreC(a, b)) { var n = a * TERRE.w + b; if (!vu[n]) { vu[n] = true; pile.push(n); } }
      }
    }
    Object.keys(vu).forEach(function (k) { TERRE_COMP[k] = vu; });
    return vu;
  }
  function tMerDroite(la1, lo1, la2, lo2, km) {
    var n = Math.max(1, Math.ceil(km / 5)), pas = km / n, eau = 0, pire = 0;
    for (var s = 0; s <= n; s++) { var t = s / n; if (tTerre(la1 + (la2 - la1) * t, lo1 + (lo2 - lo1) * t)) eau = 0; else { eau += pas; if (eau > pire) pire = eau; } }
    return pire;
  }
  function trajetProche(la1, lo1, la2, lo2, km) {
    if (km >= 800) return false;
    if (!TERRE) return true;
    var a = tCaseTerre(la1, lo1), b = tCaseTerre(la2, lo2);
    if (a === null || b === null) return true;
    if (!tComposante(a)[b]) return false;
    return tMerDroite(la1, lo1, la2, lo2, km) <= 150;
  }
  terreCharger(D.terre);
  function trajet(d, la, lo) { var km = hav(d[1], d[2], la, lo); return trajetProche(d[1], d[2], la, lo, km) ? '≈ ' + Math.round(km).toLocaleString('fr-FR') + ' km' : '≈ ' + vol(d, la, lo) + ' de vol'; }
  function drapeau(cc) { cc = String(cc || '').toUpperCase(); return /^[A-Z]{2}$/.test(cc) ? String.fromCodePoint(0x1F1E6 + cc.charCodeAt(0) - 65, 0x1F1E6 + cc.charCodeAt(1) - 65) + ' ' : ''; }
  function reponse() {
    var mi = Number(fMois.value), e = envie(), d0 = depart(), rangs = (D.top[e[1]] || [])[mi] || [];
    $('mg-reponse-tete').textContent = 'Réponse immédiate · ' + D.mois[mi] + ' · ' + e[2].toLowerCase() + ' · climat 2016-2025, pas une prévision';
    // rang à égalité de note affichée (1, 1, 3), comme generate_accueil.rang_egal
    var egal = false;
    $('mg-top').innerHTML = rangs.map(function (r, i) {
      var d = D.d[r[0]], rg = 1, n = 0;
      rangs.forEach(function (x) { if (x[1] > r[1]) rg++; if (x[1] === r[1]) n++; });
      if (n > 1) egal = true;
      return '<li><span class="mg-top-rang"' + (n > 1 ? ' title="ex æquo"' : '') + '>' + rg + '</span><span class="mg-top-nom"><a href="' + (mi === 12 || d[4] ? '/meilleure-periode-' + r[0] : '/' + r[0] + '-meteo-' + D.url[mi] + (e[1] === 'plage' ? '?envie=plage' : '')) + '">' + esc(d[0]) +
        '</a><span class="mg-top-sous">' + esc(d[1]) + ' · ' + r[2] + ' °C · ' + trajet(d0, d[2], d[3]) + '</span></span><span class="mg-note">' + note10(r[1]) + '</span></li>';
    }).join('');
    $('mg-hors-saison').hidden = !(rangs.length === 0 || rangs[0][1] < D.bon);
    $('mg-egalite').hidden = !egal;
    form.action = pilier(mi);
  }
  function majDepart() {
    ['mg-lieu', 'mg-lieu-nom', 'mg-depart-nom'].forEach(function (id) { $(id).textContent = dep.n; });
    var libre = dep.i < 0;
    $('mg-depart').value = libre ? dep.n : (dep.i === 0 ? '' : dep.n.toLowerCase());
    $('mg-dlat').disabled = $('mg-dlon').disabled = !libre;
    $('mg-dlat').value = libre ? dep.la.toFixed(3) : ''; $('mg-dlon').value = libre ? dep.lo.toFixed(3) : '';
    $('mg-lieu-pos').hidden = !(geo && !dep.geo);
    reponse();
  }
  function choisir(n, la, lo, enregistrer) {
    var i = -1;
    D.deps.forEach(function (d, k) { if (d[0] === n && Math.abs(d[1] - la) < 0.2 && Math.abs(d[2] - lo) < 0.2) i = k; });
    dep = { n: n, la: la, lo: lo, i: i, geo: !enregistrer };
    if (enregistrer) { try { sessionStorage.setItem('bdw_dep_fr', JSON.stringify(i >= 0 ? { i: i } : { n: n, la: la, lo: lo })); } catch (e) {} }
    majDepart();
  }
  var moisTouche = false;
  [fMois, fEnvie].forEach(function (s) { s.addEventListener('change', function () { if (s === fMois) moisTouche = true; largeur(s); reponse(); }); });

  // Mois par défaut : le mois en cours au moment de l'ouverture (la page est générée à la publication,
  // son mois peut donc être périmé). Demande de Gilles du 25/12/2026.
  function moisDuJour() {
    var m = new Date().getMonth();
    if (!moisTouche && Number(fMois.value) !== m && fMois.querySelector('option[value="' + m + '"]')) { fMois.value = m; largeur(fMois); reponse(); }
  }
  moisDuJour();

  // Ancien choix durable (versions du 25/12) : effacé, le départ suit désormais la position à chaque ouverture
  try { localStorage.removeItem('bdw_dep_fr'); } catch (e) {}
  // 1. choix fait pendant cette visite (ici ou dans le moteur)
  var choisie = false;
  try {
    var sd = JSON.parse(sessionStorage.getItem('bdw_dep_fr') || 'null');
    if (sd && sd.i >= 0 && D.deps[sd.i]) { choisie = true; choisir(D.deps[sd.i][0], D.deps[sd.i][1], D.deps[sd.i][2], false); dep.geo = false; }
    else if (sd && sd.n && typeof sd.la === 'number' && typeof sd.lo === 'number') { choisie = true; choisir(String(sd.n), sd.la, sd.lo, false); dep.geo = false; }
  } catch (e) {}
  // 2. position approximative déduite de l'adresse IP par Cloudflare : aucune demande d'autorisation,
  //    rien n'est enregistré. Sans ville connue : Paris.
  function position() {
    if (!window.fetch) return;
    fetch('/api/geo', { cache: 'no-store' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (g) {
      if (!g || !g.city || typeof g.lat !== 'number' || typeof g.lon !== 'number') return;
      geo = { n: g.city, la: g.lat, lo: g.lon };
      if (!choisie) choisir(geo.n, geo.la, geo.lo, false); else majDepart();
    }).catch(function () {});
  }
  position();
  majDepart();
  // Application rouverte depuis l'arrière-plan : le téléphone reprend la page sans la recharger. On recalcule
  // alors le mois et la position (retour de page en cache, ou page restée cachée plus de 5 minutes).
  function reprise() { moisDuJour(); if (!choisie) position(); }
  window.addEventListener('pageshow', function (e) { if (e.persisted) { moisTouche = false; reprise(); } });
  var cacheeDepuis = 0;
  document.addEventListener('visibilitychange', function () {
    if (document.hidden) { cacheeDepuis = Date.now(); return; }
    if (cacheeDepuis && Date.now() - cacheeDepuis > 5 * 60 * 1000) { moisTouche = false; reprise(); }
  });

  // « Mon climat » : mêmes mots, plages et raccourcis que le moteur (js/date-engine.js) ; envoyé au moteur
  // par des champs cachés. Les choix enregistrés sur l'appareil (mg_climat) sont repris.
  var CDEF = { heat: -99, chaud: 99, nmin: -99, nmax: 99, rosee: 99, pluie: 100, soleil: 0, eau: -99, air: 0 }, cl = {}, clR = null;
  Object.keys(CDEF).forEach(function (k) { cl[k] = CDEF[k]; });
  try { var sc = JSON.parse(localStorage.getItem('mg_climat') || 'null'); if (sc) Object.keys(CDEF).forEach(function (k) { if (typeof sc[k] === 'number') cl[k] = sc[k]; }); } catch (e) {}
  function plageTexte(lo, hi) { if (lo <= -99 && hi >= 99) return 'Peu importe'; if (lo <= -99) return hi + ' °C au plus'; if (hi >= 99) return lo + ' °C et plus'; return 'Entre ' + lo + ' et ' + hi + ' °C'; }
  function majClimat() {
    [['jour', 'heat', 'chaud', D.jb, 'mg-jmin', 'mg-jmax'], ['nuit', 'nmin', 'nmax', D.nb, 'mg-nmin', 'mg-nmax']].forEach(function (g) {
      var lo = cl[g[1]], hi = cl[g[2]], tout = lo <= -99 && hi >= 99;
      document.querySelectorAll('#mg-climat .mc-puce[data-k="' + g[0] + '"]').forEach(function (b) { var bd = g[3][Number(b.dataset.i)]; b.setAttribute('aria-pressed', String(!tout && bd[1] >= lo && bd[2] <= hi)); });
      $('mg-' + g[0] + '-txt').textContent = plageTexte(lo, hi);
      $(g[4]).value = lo <= -99 ? '' : lo; $(g[5]).value = hi >= 99 ? '' : hi;
    });
    [['mg-air', 'rosee'], ['mg-pluie', 'pluie'], ['mg-soleil', 'soleil'], ['mg-eau', 'eau'], ['mg-pollution', 'air']].forEach(function (f) { $(f[0]).value = cl[f[1]] === CDEF[f[1]] ? '' : String(cl[f[1]]); });
    $('mg-eau-row').hidden = envie()[1] !== 'plage';
    document.querySelectorAll('#mg-climat .mc-raccourci').forEach(function (b) { b.setAttribute('aria-pressed', String(clR === b.dataset.r)); });
  }
  document.querySelectorAll('#mg-climat .mc-puce').forEach(function (b) {
    b.addEventListener('click', function () {
      var jour = b.dataset.k === 'jour', bandes = jour ? D.jb : D.nb, kLo = jour ? 'heat' : 'nmin', kHi = jour ? 'chaud' : 'nmax';
      var lo = cl[kLo], hi = cl[kHi], tout = lo <= -99 && hi >= 99, sel = [], i = Number(b.dataset.i);
      bandes.forEach(function (bd, k) { if (!tout && bd[1] >= lo && bd[2] <= hi) sel.push(k); });
      var p = sel.indexOf(i); if (p >= 0) sel.splice(p, 1); else sel.push(i);
      if (!sel.length) { cl[kLo] = -99; cl[kHi] = 99; }
      else { cl[kLo] = bandes[Math.min.apply(null, sel)][1]; cl[kHi] = bandes[Math.max.apply(null, sel)][2]; }
      clR = null; majClimat();
    });
  });
  document.querySelectorAll('#mg-climat .mc-raccourci').forEach(function (b) {
    b.addEventListener('click', function () {
      var r = D.rac.filter(function (x) { return x[0] === b.dataset.r; })[0]; if (!r) return;
      Object.keys(CDEF).forEach(function (k) { cl[k] = CDEF[k]; });
      if (clR === r[0]) clR = null;
      else { clR = r[0]; Object.keys(r[2]).forEach(function (k) { if (k === 'uc') { fEnvie.value = 'plage'; largeur(fEnvie); reponse(); } else cl[k] = r[2][k]; }); }
      majClimat();
    });
  });
  [['mg-air', 'rosee'], ['mg-pluie', 'pluie'], ['mg-soleil', 'soleil'], ['mg-eau', 'eau'], ['mg-pollution', 'air']].forEach(function (f) {
    $(f[0]).addEventListener('change', function (e) { cl[f[1]] = e.target.value === '' ? CDEF[f[1]] : Number(e.target.value); clR = null; majClimat(); });
  });
  fEnvie.addEventListener('change', majClimat);
  majClimat();

  // Dans la phrase, le lieu ouvre les filtres sur la recherche de lieu
  $('mg-lieu').addEventListener('click', function () {
    var det = document.querySelector('.mg-filtres'); if (det) det.open = true;
    $('mg-lieu-q').focus();
  });
  $('mg-lieu-pos').addEventListener('click', function () {
    try { sessionStorage.removeItem('bdw_dep_fr'); } catch (e) {}
    choisie = false;
    if (geo) choisir(geo.n, geo.la, geo.lo, false);
  });
  // Recherche de n'importe quel lieu : service de recherche de lieux d'Open-Meteo (déjà utilisé par le moteur)
  var lieuMinuteur = null, lieuReq = 0, sug = $('mg-lieu-sug');
  $('mg-lieu-q').addEventListener('input', function (e) {
    var q = e.target.value.trim();
    clearTimeout(lieuMinuteur);
    if (q.length < 2) { sug.innerHTML = ''; return; }
    lieuMinuteur = setTimeout(function () {
      var id = ++lieuReq;
      fetch('https://geocoding-api.open-meteo.com/v1/search?count=8&language=fr&name=' + encodeURIComponent(q)).then(function (r) { return r.json(); }).then(function (d) {
        if (id !== lieuReq) return;
        var res = (d && d.results) || [];
        sug.__res = res;
        sug.innerHTML = res.length ? res.map(function (x, i) {
          return '<button type="button" role="option" data-i="' + i + '"><span class="mg-lieu-drapeau" aria-hidden="true">' + drapeau(x.country_code) + '</span>' +
            '<strong>' + esc(x.name) + '</strong> <span>' + esc([x.admin1, x.country].filter(Boolean).join(', ')) + '</span></button>';
        }).join('') : '<p>Aucun lieu trouvé.</p>';
      }).catch(function () { if (id === lieuReq) sug.innerHTML = '<p>Recherche indisponible pour le moment.</p>'; });
    }, 300);
  });
  sug.addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (!b || !sug.__res) return;
    var x = sug.__res[Number(b.dataset.i)];
    choisie = true; choisir(x.name, x.latitude, x.longitude, true);
    sug.innerHTML = ''; $('mg-lieu-q').value = '';
  });

  // Régions : une ou plusieurs (31/12/2026), envoyées au moteur sous la forme region=eu,as
  var regPuces = document.querySelectorAll('#mg-regions .mr-puce');
  Array.prototype.forEach.call(regPuces, function (b) {
    b.addEventListener('click', function () {
      b.setAttribute('aria-pressed', String(b.getAttribute('aria-pressed') !== 'true'));
      var rs = Array.prototype.filter.call(regPuces, function (x) { return x.getAttribute('aria-pressed') === 'true'; }).map(function (x) { return x.dataset.r; });
      $('mg-region').value = rs.length && rs.length < regPuces.length ? rs.join(',') : '';
      $('mg-regions-txt').textContent = !rs.length || rs.length === regPuces.length ? '(monde entier)' : '(' + rs.length + ' sur ' + regPuces.length + ')';
    });
  });

  // Envoi : page du mois (ou des dates, ou des vacances), réglages non par défaut dans l'adresse
  form.addEventListener('submit', function (ev) {
    ev.preventDefault();
    var mi = Number(fMois.value), q = [], hash = '';
    Array.prototype.forEach.call(form.elements, function (c) {
      if (!c.name || !c.value || c.disabled || c.name === 'vacances') return;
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

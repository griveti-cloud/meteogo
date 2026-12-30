/* Page « Où partir au soleil toute l'année ? » : miroir exact de lib/annual_engine.py.
 * Le HTML écrit par le générateur est l'état par défaut ; ce script ne recalcule
 * qu'après une action du visiteur. Données : engine/data-v1.json. */
(function () {
  'use strict';
  var C = window.BDW_ANNUAL;
  if (!C) return;
  var L = C.i18n, T = C.t, A = C.a, LANG = C.lang, NF = L.nf, NI = NF.ni, IMP = !!NF.imp, GOOD = 7.6;
  var UC_KEY = { gen: 's', plage: 'b', ski: 'k', rando: 'hk' };
  var st = JSON.parse(JSON.stringify(C.state));
  var DATA = null, pending = null, ADV = null;

  function $(id) { return document.getElementById(id); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function fmt(s, o) { return s.replace(/\{(\w+)\}/g, function (m, k) { return Object.prototype.hasOwnProperty.call(o, k) ? o[k] : m; }); }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function f1(x) { var s = (Math.round(x * 10 + 1e-9) / 10).toFixed(1); return NF.dec === ',' ? s.replace('.', ',') : s; }
  function r0(x) { return String(Math.round(x)); }
  function tc(x) { return IMP ? x * 9 / 5 + 32 : x; }          // données en °C → unité de la langue
  function t1(x) { return IMP ? r0(tc(x)) : f1(x); }
  function t0(x) { return r0(tc(x)); }
  function fmtH(h) { var t = Math.round(h * 12) * 5; return fmt(NF.h, { h: Math.floor(t / 60), mm: pad(t % 60) }); }
  function fmtKm(km) { var n = String(Math.round(IMP ? km / 1.609344 : km)), sep = NF.th, out = ''; while (n.length > 3) { out = sep + n.slice(-3) + out; n = n.slice(0, -3); } return n + out + (IMP ? ' mi' : ' km'); }
  function hav(a, b, c, d) { var r = Math.PI / 180, p1 = a * r, p2 = c * r, dp = p2 - p1, dl = (d - b) * r; return 2 * 6371 * Math.asin(Math.sqrt(Math.pow(Math.sin(dp / 2), 2) + Math.cos(p1) * Math.cos(p2) * Math.pow(Math.sin(dl / 2), 2))); }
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
  var VOL_PROCHE = 1.7;
  function trajet(x, tpl) { return x.proche ? '≈ ' + fmtKm(x.km) : fmt(tpl || T.flight, { h: fmtH(x.h) }); }
  function depOf() { return st.dep >= 0 ? L.deps[st.dep] : [st.depName, st.depLat, st.depLon]; }
  function cellCls(v) { return v == null ? 'n' : v >= 8.6 ? 'e' : v >= 7.6 ? 't' : v >= 6.3 ? 'b' : v >= 5 ? 'p' : v >= 3.5 ? 'm' : 'x'; }

  function evaluate(d, uc, dep) {
    var mtn = uc === 'ski' || uc === 'rando';
    if (mtn && !d.m) return null;
    var M = d.M, vals = M[UC_KEY[uc]], i;
    for (i = 0; i < 12; i++) if (vals[i] == null || M.tx[i] == null) return null;
    var good = 0, sum = 0, mx = -1, t1 = Infinity, t2 = -Infinity, rain = 0;
    for (i = 0; i < 12; i++) { if (vals[i] >= GOOD) good++; sum += vals[i]; if (vals[i] > mx) mx = vals[i]; t1 = Math.min(t1, M.tx[i]); t2 = Math.max(t2, M.tx[i]); rain += M.r[i]; }
    var order = []; for (i = 0; i < 12; i++) order.push(i);
    order.sort(function (a, b) { return (vals[b] - vals[a]) || (a - b); });
    var rl = d.rl; if (ADV && d.cc && ADV[d.cc] != null && (!d.rz || ADV[d.cc] >= 3)) rl = ADV[d.cc];
    var o = { d: d, uc: uc, score: mtn ? mx : sum / 12, good: good, vals: vals, best3: order.slice(0, 3).sort(function (a, b) { return a - b; }), best: order[0], t1: t1, t2: t2, rain: rain / 12, rl: rl };
    o.km = hav(dep[1], dep[2], d.la, d.lo); o.h = 0.75 + o.km / 850; o.proche = trajetProche(dep[1], dep[2], d.la, d.lo, o.km);
    return o;
  }
  function cmpKeys(ka, kb) { for (var i = 0; i < ka.length; i++) { if (ka[i] < kb[i]) return -1; if (ka[i] > kb[i]) return 1; } return 0; }
  var KEYS = {
    score: function (x) { return [-x.score, x.d.s]; },
    regular: function (x) { return [-x.good, -x.score, x.d.s]; },
    near: function (x) { return [x.h, x.d.s]; },
    cheap: function (x) { return [x.d.bi, -x.score, x.d.s]; }
  };
  function sortBy(arr, key) { var f = KEYS[key]; return arr.slice().sort(function (a, b) { return cmpKeys(f(a), f(b)); }); }
  function dropParents(rows) { var p = {}; rows.forEach(function (x) { p[x.d.s] = 1; }); return rows.filter(function (x) { return !(x.d.ch || []).some(function (c) { return p[c]; }); }); }

  function computeView() {
    var dep = depOf(), ev = {}, mtn = st.uc === 'ski' || st.uc === 'rando';
    Object.keys(UC_KEY).forEach(function (k) { ev[k] = DATA.dests.map(function (d) { return evaluate(d, k, dep); }).filter(Boolean); });
    function okBase(x) { return x.rl <= st.rl && x.d.bi <= st.budget; }
    function okFly(x) { return st.fly >= 16 || x.h <= st.fly; }
    function okGood(x) { return x.good >= st.good; }
    var regs = regsDe(st.reg);
    function okReg(x) { return !regs.length || regs.indexOf(x.d.reg) >= 0; }
    var rows = sortBy(dropParents(ev[st.uc].filter(function (x) { return okBase(x) && okFly(x) && okGood(x) && okReg(x); })), st.sort);
    var facts = [], used = {};
    function pick(arr, key, fn) { for (var i = 0; i < arr.length; i++) { if (!used[arr[i].d.s]) { used[arr[i].d.s] = 1; facts.push({ k: key, x: arr[i], fn: fn }); return; } } }
    if (!mtn) {
      pick(sortBy(rows, 'regular'), 'f_regular', 'fd_regular');
      var cand = rows.filter(function (x) { return x.good >= 9; });
      pick(sortBy(cand, 'near'), 'f_near', 'fd_near');
      pick(sortBy(cand, 'cheap'), 'f_cheap', 'fd_cheap');
      pick(sortBy(rows.filter(function (x) { return x.d.reg === 'eu' || x.d.reg === 'atl'; }), 'regular'), 'f_europe', 'fd_europe');
    } else {
      pick(sortBy(rows, 'score'), 'f_best', 'fd_best');
      var c2 = rows.filter(function (x) { return x.score >= 7; });
      pick(sortBy(c2, 'near'), 'f_near_m', 'fd_best');
      pick(sortBy(c2, 'cheap'), 'f_cheap_m', 'fd_best');
    }
    var projects = {};
    ['plage', 'ski', 'rando'].forEach(function (k) { projects[k] = sortBy(dropParents(ev[k].filter(function (x) { return okBase(x) && okFly(x); })), 'score').slice(0, 5); });
    var g = dropParents(ev.gen.filter(okBase)), regions = {};
    Object.keys(L.regions).forEach(function (r) { if (r === 'other') return; var top = sortBy(g.filter(function (x) { return x.d.reg === r; }), 'score').slice(0, 4); if (top.length) regions[r] = top; });
    var months = [];
    for (var m = 0; m < 12; m++) months.push(g.slice().sort((function (mm) { return function (a, b) { return cmpKeys([-a.vals[mm], a.d.s], [-b.vals[mm], b.d.s]); }; })(m)).slice(0, 3));
    return { rows: rows, n_uc: ev[st.uc].length, facts: facts, projects: projects, regions: regions, months: months };
  }

  // ── rendu (miroir de lib/annee_page.py) ──
  var X = C.tx, EMO = /[\u{1F000}-\u{1FAFF}\u{2600}-\u{27BF}]️?\s?/gu, EUROS = ['', '€', '€€', '€€€', '€€€€', '€€€€€'];
  function sansEmoji(s) { return s.replace(EMO, '').trim(); }
  function nm(x) { return esc(x.d.n[NI]); }
  function href(x) { return fmt(C.annual, { s: x.d.s }); }
  function factText(f) { var x = f.x; return fmt(T[f.fn], { g: x.good, s: f1(x.score), h: trajet(x), dep: depOf()[0], b: sansEmoji(L.budget[String(x.d.bi)]).toLowerCase(), t1: t0(x.t1), t2: t0(x.t2), bm: L.months[x.best] }); }
  function ton(v) { return v >= C.bon ? 'n-bon' : (v >= 5 ? 'n-moyen' : 'n-faible'); }
  function frise(x) { return '<span class="mo-frise">' + x.vals.map(function (v, i) { return '<i class="' + ton(v) + '" title="' + esc(fmt(X.cell, { m: L.months[i], s: f1(v) })) + '">' + C.ini[i] + '</i>'; }).join('') + '</span>'; }
  function ligne(x, i) {
    var d = x.d, nom = d.n[NI], ph = d.ph;
    var img = ph ? '<img class="mo-img" src="' + esc(ph[0]) + '" alt="" width="72" height="72" loading="lazy" decoding="async" title="' + esc(fmt(X.photo_t, { n: ph[1] })) + '">'
      : '<span class="mo-img mo-sans" aria-hidden="true">' + esc(nom.charAt(0)) + '</span>';
    var alerte = x.rl >= 2 ? ' · <span class="mo-alerte">' + esc(sansEmoji(L.secu[String(x.rl)])) + '</span>' : '';
    var bi = Math.max(1, Math.min(5, d.bi));
    return '<li class="mo-ligne"><a class="mo-lien" href="' + href(x) + '"><span class="mo-rang">' + (i + 1) + '</span>' + img +
      '<span class="mo-nom"><strong>' + esc(nom) + '</strong><span>' + esc(d.p[NI]) + ' · ' + esc(trajet(x, X.flight)) + '</span></span>' +
      '<span class="mo-infos"><span>' + fmt(X.temps, { a: t0(x.t1), b: t0(x.t2) }) + '</span><span>' + fmt(X.good, { g: x.good }) + ' ' + frise(x) + '</span>' +
      '<span title="' + esc(fmt(X.budget_t, { b: sansEmoji(L.budget[String(bi)]) })) + '">' + EUROS[bi] + alerte + '</span></span>' +
      '<span class="mg-note">' + f1(x.score) + '<span class="mg-sur10">/10</span></span></a></li>';
  }
  function mini(x) { return '<li><span><a href="' + href(x) + '">' + nm(x) + '</a></span><span>' + esc(fmt(X.mini, { g: x.good })) + ' · <b>' + f1(x.score) + '</b></span></li>'; }
  function miniMois(x, m) { return '<li><span><a href="' + href(x) + '">' + nm(x) + '</a></span><span><b>' + f1(x.vals[m]) + '</b></span></li>'; }
  function carte(f) { return '<a class="mo-fait" href="' + href(f.x) + '"><span class="mo-fait-cle">' + esc(T[f.k]) + '</span><span class="mo-fait-nom">' + nm(f.x) + '</span><span class="mo-fait-txt">' + esc(factText(f)) + '</span></a>'; }
  function bloc(titre, lien, lis) { return '<div class="mo-bloc"><div class="mo-bloc-tete"><h3>' + titre + '</h3>' + lien + '</div><ul class="mo-mini">' + lis + '</ul></div>'; }
  function titreListe(n, k) { return k === 0 ? X.list_0 : (k === 1 ? X.list_1 : (n >= k ? fmt(X.list_all, { k: k }) : fmt(X.list_n, { n: n, k: k }))); }
  function setSelect(id, v, label) {
    var sel = $(id), has = Array.prototype.some.call(sel.options, function (o) { return o.value === String(v); });
    if (!has && label) { var o = document.createElement('option'); o.value = String(v); o.textContent = label; sel.appendChild(o); }
    sel.value = String(v);
  }
  function renderControls() {
    $('me-uc').value = st.uc;
    setSelect('me-fly', st.fly, st.fly >= 16 ? '' : st.fly === VOL_PROCHE ? 'Moins de 800 km' : 'Moins de ' + (st.fly % 1 === 0 ? fmt(NF.h0, { h: st.fly }) : fmtH(st.fly)) + ' de vol');
    setSelect('me-good', st.good); setSelect('me-budget', st.budget); setSelect('me-secu', st.rl);
    majRegions(); $('me-sort').value = st.sort;
    var sel = $('me-dep'), cust = sel.querySelector('option[value="custom"]');
    if (st.dep < 0) { if (!cust) { cust = document.createElement('option'); cust.value = 'custom'; sel.insertBefore(cust, sel.querySelector('option[value="other"]')); } cust.textContent = st.depName; sel.value = 'custom'; }
    else { if (cust) cust.remove(); sel.value = String(st.dep); }
  }
  function renderView(v) {
    var mtn = st.uc === 'ski' || st.uc === 'rando';
    $('me-rank-title').textContent = titreListe(Math.min(st.shown, v.rows.length), v.rows.length);
    $('me-count').textContent = fmt(mtn ? X.count_m : X.count, { n: v.n_uc });
    $('me-list').innerHTML = v.rows.length ? v.rows.slice(0, st.shown).map(ligne).join('') : '<li class="mo-vide">' + esc(X.empty) + '</li>';
    $('me-more').hidden = v.rows.length <= st.shown;
    $('me-facts').innerHTML = v.facts.map(carte).join('');
    $('me-projects').innerHTML = ['plage', 'rando', 'ski'].map(function (k) {
      var top = v.projects[k];
      return bloc(esc(C.proj[k]), '<a href="?envie=' + k + '" data-uc="' + k + '">' + esc(X.see_all) + '</a>', top.length ? top.map(mini).join('') : '<li><span>' + esc(X.none) + '</span></li>');
    }).join('');
    $('me-regions').innerHTML = Object.keys(L.regions).filter(function (r) { return v.regions[r]; }).map(function (r) {
      return bloc(esc(L.regions[r]), '<a href="?region=' + r + '" data-reg="' + r + '">' + esc(X.see) + '</a>', v.regions[r].map(mini).join(''));
    }).join('');
    Array.prototype.forEach.call($('me-bymonth').querySelectorAll('.mo-mini'), function (ul, m) { ul.innerHTML = v.months[m].map(function (x) { return miniMois(x, m); }).join(''); });
  }
  function render() { renderControls(); if (DATA) renderView(computeView()); }
  function fail() { $('me-count').textContent = T.err_load; }
  function ensureData() {
    if (DATA) return Promise.resolve(DATA);
    if (!pending) {
      pending = fetch(C.data).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(function (d) { DATA = d; terreCharger(d.terre); return d; });
      fetch('/api/advisories').then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }).then(function (a) { if (a && !a.error) { ADV = a; if (DATA && C.touched) render(); } });
    }
    return pending;
  }
  // Régions : une ou plusieurs (demande de Gilles du 31/12/2026). Miroir de lib/moteur_page.reg_texte.
  var REGP = C.regp || {}, REG_ORDRE = Object.keys(REGP).filter(function (k) { return k !== 'all'; });
  function regsDe(r) { if (!r || r === 'all') return []; var s = String(r).split(','); return REG_ORDRE.filter(function (k) { return s.indexOf(k) >= 0; }); }
  function regTexte(r) {
    var rs = regsDe(r);
    if (!rs.length || rs.length === REG_ORDRE.length) return 'vers ' + REGP.all;
    if (rs.length === 1) return 'vers ' + REGP[rs[0]];
    if (rs.length === 2) return 'vers ' + REGP[rs[0]] + ' ou ' + REGP[rs[1]];
    var ex = REG_ORDRE.filter(function (k) { return rs.indexOf(k) < 0; });
    if (ex.length === 1) return 'partout sauf ' + REGP[ex[0]];
    if (ex.length === 2) return 'partout sauf ' + REGP[ex[0]] + (/ et /.test(REGP[ex[0]] + REGP[ex[1]]) ? ' et sauf ' : ' et ') + REGP[ex[1]];
    return 'vers ' + rs.length + ' régions';
  }
  function majRegions() {
    var rs = regsDe(st.reg); $('me-reg-txt').textContent = regTexte(st.reg);
    document.querySelectorAll('.mr-puce').forEach(function (b) { b.setAttribute('aria-pressed', String(rs.indexOf(b.dataset.r) >= 0)); });
  }
  function regPanneau(ouvrir) { $('me-reg-pan').hidden = !ouvrir; $('me-reg').setAttribute('aria-expanded', String(ouvrir)); }
  // tout coché reste une liste (« partout sauf… » en décochant ensuite) ; rien de coché = le monde entier
  function regLire(v) { var rs = regsDe(v); return rs.length ? rs.join(',') : 'all'; }
  function act(fn) { return function (e) { C.touched = true; var r = fn(e); if (r === false) return; render(); ensureData().then(render, fail); }; }
  function onSelect(id, key, numeric) { $(id).addEventListener('change', act(function (e) { st[key] = numeric ? Number(e.target.value) : e.target.value; st.shown = C.page; })); }
  function goList() { var el = $('me-classement'); if (el && el.scrollIntoView) el.scrollIntoView({ behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' }); }
  onSelect('me-uc', 'uc', false); onSelect('me-good', 'good', true); onSelect('me-budget', 'budget', true); onSelect('me-secu', 'rl', true); onSelect('me-fly', 'fly', true);
  $('me-mois').addEventListener('change', function (e) { location.href = e.target.value; });
  $('me-reg').addEventListener('click', function () { regPanneau($('me-reg-pan').hidden); });
  $('me-reg').addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); regPanneau($('me-reg-pan').hidden); } });
  $('me-reg-ok').addEventListener('click', function () { regPanneau(false); $('me-reg').focus(); });
  $('me-reg-tout').addEventListener('click', act(function () { st.reg = REG_ORDRE.join(','); st.shown = C.page; }));
  $('me-reg-rien').addEventListener('click', act(function () { st.reg = 'all'; st.shown = C.page; }));
  document.querySelectorAll('.mr-puce').forEach(function (b) {
    b.addEventListener('click', act(function () {
      var rs = regsDe(st.reg), i = rs.indexOf(b.dataset.r);
      if (i >= 0) rs.splice(i, 1); else rs.push(b.dataset.r);
      st.reg = regLire(rs.join(',')); st.shown = C.page;
    }));
  });
  $('me-sort').addEventListener('change', act(function (e) { st.sort = e.target.value; }));
  $('me-more').addEventListener('click', act(function () { st.shown += C.page; }));
  $('me-projects').addEventListener('click', function (e) { var b = e.target.closest('[data-uc]'); if (!b) return; e.preventDefault(); C.touched = true; st.uc = b.dataset.uc; st.shown = C.page; render(); ensureData().then(function () { render(); goList(); }, fail); });
  $('me-regions').addEventListener('click', function (e) { var b = e.target.closest('[data-reg]'); if (!b) return; e.preventDefault(); C.touched = true; st.reg = b.dataset.reg; st.uc = 'gen'; st.shown = C.page; render(); ensureData().then(function () { render(); goList(); }, fail); });
  $('me-tool').addEventListener('submit', function (e) { e.preventDefault(); });
  // ville de départ (mêmes règles et même mémorisation que les pages mensuelles)
  function saveDep() { try { sessionStorage.setItem('bdw_dep_' + LANG, JSON.stringify(st.dep >= 0 ? { i: st.dep } : { n: st.depName, la: st.depLat, lo: st.depLon })); } catch (e) {} }
  $('me-dep').addEventListener('change', function (e) {
    var v = e.target.value;
    if (v === 'other') { $('me-city').hidden = false; $('me-city-q').value = ''; $('me-city-sug').innerHTML = ''; $('me-city-q').focus(); return; }
    $('me-city').hidden = true;
    if (v === 'custom') return;
    C.touched = true; st.dep = Number(v); saveDep(); render(); ensureData().then(render, fail);
  });
  var cityTimer = null, cityReq = 0;
  $('me-city-q').addEventListener('input', function (e) {
    var q = e.target.value.trim(), box = $('me-city-sug');
    clearTimeout(cityTimer);
    if (q.length < 2) { box.innerHTML = ''; return; }
    cityTimer = setTimeout(function () {
      var id = ++cityReq;
      fetch('https://geocoding-api.open-meteo.com/v1/search?count=6&language=' + LANG.slice(0, 2) + '&name=' + encodeURIComponent(q)).then(function (r) { return r.json(); }).then(function (d) {
        if (id !== cityReq) return;
        var res = (d && d.results) || [];
        box.innerHTML = res.length ? res.map(function (x, i) { return '<button type="button" role="option" data-i="' + i + '">' + esc(x.name + ' (' + [x.admin1, x.country].filter(Boolean).join(', ') + ')') + '</button>'; }).join('') : '<p>' + esc(T.city_none) + '</p>';
        box.__res = res;
      }).catch(function () { if (id === cityReq) box.innerHTML = '<p>' + esc(T.city_err) + '</p>'; });
    }, 300);
  });
  $('me-city-sug').addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (!b) return;
    var x = this.__res[Number(b.dataset.i)];
    st.dep = -1; st.depName = x.name; st.depLat = x.latitude; st.depLon = x.longitude; saveDep();
    $('me-city').hidden = true; C.touched = true; render(); ensureData().then(render, fail);
  });
  var fromStore = false;
  // départ choisi pendant la visite seulement (sessionStorage) ; l'ancien choix durable est effacé (30/12/2026)
  var depStore = false;
  try { localStorage.removeItem('bdw_dep_' + LANG); } catch (e) {}
  try { var sd = JSON.parse(sessionStorage.getItem('bdw_dep_' + LANG) || 'null'); if (sd) { if (sd.i != null && sd.i !== st.dep && L.deps[sd.i]) { st.dep = sd.i; fromStore = depStore = true; } else if (sd.n && typeof sd.la === 'number') { st.dep = -1; st.depName = sd.n; st.depLat = sd.la; st.depLon = sd.lo; fromStore = depStore = true; } } } catch (e) {}
  // paramètres d'adresse envoyés par l'accueil (« n'importe quand ») : ?envie=plage&depart=lyon&region=eu&vol=4&budget=3&securite=1
  function fromQuery() {
    var q = {}, any = false;
    (location.search || '').slice(1).split('&').forEach(function (kv) { if (!kv) return; var p = kv.split('='); try { q[decodeURIComponent(p[0])] = decodeURIComponent((p[1] || '').replace(/\+/g, ' ')); } catch (e) {} });
    function norm(x) { return String(x).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z]+/g, '-'); }
    function vals(id) { return Array.prototype.map.call($(id).options, function (o) { return o.value; }); }
    var uc = { soleil: 'gen', gen: 'gen', plage: 'plage', rando: 'rando', randonnee: 'rando', ski: 'ski' }[q.envie];
    if (uc) { st.uc = uc; any = true; }
    if (q.depart) { for (var i = 0; i < L.deps.length; i++) if (norm(L.deps[i][0]) === norm(q.depart)) { st.dep = i; saveDep(); any = true; } }
    if (q.region && regsDe(q.region).length) { st.reg = regLire(q.region); any = true; }
    var v = Number(q.vol); if (q.vol && v >= 1 && v <= 16) { st.fly = Math.round(v * 2) / 2; any = true; }
    [['budget', 'budget', 'me-budget'], ['securite', 'rl', 'me-secu'], ['bons', 'good', 'me-good']].forEach(function (f) { if (q[f[0]] && vals(f[2]).indexOf(q[f[0]]) >= 0) { st[f[1]] = Number(q[f[0]]); any = true; } });
    return any;
  }
  if (fromQuery() || fromStore) { C.touched = true; render(); ensureData().then(render, fail); }
  var idle = window.requestIdleCallback || function (f) { return setTimeout(f, 1500); };
  idle(function () { ensureData().catch(function () {}); });
  window.BDW_ANNUAL_TEST = { compute: function (s) { st = JSON.parse(JSON.stringify(s)); return ensureData().then(function () { var v = computeView(); return { rows: v.rows.map(function (x) { return [x.d.s, f1(x.score), x.good]; }), facts: v.facts.map(function (f) { return [f.k, f.x.d.s]; }), months: v.months.map(function (a) { return a.map(function (x) { return x.d.s; }); }) }; }); } };
})();

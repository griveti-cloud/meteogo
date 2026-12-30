/* Moteur « Où partir à mes dates » : pages « Où partir en [mois] ».
 * Miroir exact de lib/date_engine.py + lib/moteur_page.py : le HTML écrit par
 * le générateur est l'état par défaut ; ce script ne recalcule qu'après une
 * action du visiteur. Données : engine/data-v1.json (chargées à la demande). */
(function () {
  'use strict';
  var C = window.BDW_ENGINE;
  if (!C) return;
  var L = C.i18n, T = L.t, LANG = C.lang, NF = L.nf, IMP = !!NF.imp, U = IMP ? ' °F' : ' °C';
  var CUM = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334];
  var UC_KEY = { gen: 's', plage: 'b', ski: 'k', rando: 'hk' };
  var st = JSON.parse(JSON.stringify(C.state));
  var DATA = null, pending = null, ADV = null;
  function depOf() { return st.dep >= 0 ? L.deps[st.dep] : [st.depName, st.depLat, st.depLon]; }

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
  // « ≈ 560 km » pour un trajet proche (train ou voiture), sinon « ≈ 5 h 35 de vol » : lib/engine_render.trajet
  var VOL_PROCHE = 1.7;
  function trajet(x, tpl) { return x.proche ? '≈ ' + fmtKm(x.km) : fmt(tpl || T.flight, { h: fmtH(x.h) }); }
  function fmtKm(km) { var n = String(Math.round(IMP ? km / 1.609344 : km)), sep = NF.th, out = ''; while (n.length > 3) { out = sep + n.slice(-3) + out; n = n.slice(0, -3); } return n + out + (IMP ? ' mi' : ' km'); }
  function D(iso) { var p = iso.split('-'); return new Date(Date.UTC(+p[0], +p[1] - 1, +p[2])); }
  function valide(iso) { var p = String(iso).split('-'), d = D(iso); return p.length === 3 && d.getUTCFullYear() === +p[0] && d.getUTCMonth() === +p[1] - 1 && d.getUTCDate() === +p[2]; }
  function doy(mmdd) { var p = mmdd.split('-'); return CUM[+p[0] - 1] + (+p[1]) - 1; }
  function monthOf(i) { var m = 11; while (CUM[m] > i) m--; return m; }
  function dayNum(d) { return (NF.first && d === 1) ? NF.first : String(d); }
  function longDate(iso) { var d = D(iso); return fmt(NF.date, { wd: L.wd[d.getUTCDay()], d: dayNum(d.getUTCDate()), m: L.months[d.getUTCMonth()], y: d.getUTCFullYear() }); }
  function shortRange() {
    var a = D(st.from), b = D(st.to), ma = a.getUTCMonth(), mb = b.getUTCMonth(), da = dayNum(a.getUTCDate()), db = dayNum(b.getUTCDate());
    return ma === mb ? fmt(NF.rs, { a: da, b: db, m: L.months[mb] }) : fmt(NF.rd, { a: da, ma: L.months[ma], b: db, mb: L.months[mb] });
  }
  function hav(a, b, c, d) { var r = Math.PI / 180, p1 = a * r, p2 = c * r, dp = p2 - p1, dl = (d - b) * r; return 2 * 6371 * Math.asin(Math.sqrt(Math.pow(Math.sin(dp / 2), 2) + Math.cos(p1) * Math.cos(p2) * Math.pow(Math.sin(dl / 2), 2))); }
  function holidays() { return L.holidays[String(st.month)] || []; }
  function holiday() { var hs = holidays(); for (var i = 0; i < hs.length; i++) if (hs[i].id === st.preset) return hs[i]; return null; }
  function rangeOf(h) { return h.zones ? h.zones[st.zone] : [h.a, h.b]; }
  function monthRange() { var m = st.month, y = m >= 9 ? 2026 : 2027, len = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m]; return [y + '-' + pad(m + 1) + '-01', y + '-' + pad(m + 1) + '-' + pad(len)]; }

  // ── calcul (miroir de lib/date_engine.py) ──
  function windowOf() {
    if (!st.from || !st.to) return { error: 'err_missing' };
    if (!valide(st.from) || !valide(st.to)) return { error: 'err_invalid' };
    var d0 = D(st.from), span = Math.round((D(st.to) - d0) / 864e5) + 1;
    if (span < 1) return { error: 'err_order' };
    if (span > 62) return { error: 'err_long' };
    // un élément par jour civil, rattaché au calendrier climatique (29 février = 28) et à l'année : voir lib/date_engine.window
    var days = [], k, j, mm, dd;
    for (k = 0; k < span; k++) {
      j = new Date(d0.getTime() + k * 864e5); mm = pad(j.getUTCMonth() + 1); dd = pad(j.getUTCDate());
      days.push([doy(mm + '-' + dd === '02-29' ? '02-28' : mm + '-' + dd), j.getUTCFullYear() - d0.getUTCFullYear()]);
    }
    var cross = days[days.length - 1][1] > 0;
    return { days: days, cross: cross, n: days.length, limit: Math.max(1, Math.round(2 * days.length / 7)) };  // « plutôt sec » : 2 jours de pluie sur 7 (lib/date_engine.window)
  }
  var BYTES = {};
  function bit(b64, i) { var by = BYTES[b64]; if (!by) { var s = atob(b64); by = BYTES[b64] = []; for (var j = 0; j < s.length; j++) by.push(s.charCodeAt(j)); } return (by[i >> 3] >> (7 - (i & 7))) & 1; }
  function rl(d) { var v = d.rl; if (ADV && d.cc && ADV[d.cc] != null && (!d.rz || ADV[d.cc] >= 3)) v = ADV[d.cc]; return v; } // avis du pays relu en direct ; une destination vérifiée (rz) garde son niveau sauf si le pays entier est déconseillé
  function evaluate(d, w, uc, dep) {
    if ((uc === 'ski' || uc === 'rando') && !d.m) return null;
    var k = UC_KEY[uc], M = d.M, sc = 0, tx = 0, tn = 0, sun = 0, rr = 0, sea = 0, seaOk = true, dw = 0, dwOk = true, aq = 0, aqOk = true;
    for (var j = 0; j < w.days.length; j++) {
      var i = w.days[j][0], m = monthOf(i), v = M[k][m];
      if (v == null || M.tx[m] == null) return null;
      sc += v; tx += d.tw ? d.tw[Math.min(51, Math.floor(i / 7))] : M.tx[m]; tn += M.tn[m]; sun += M.sun[m]; rr += M.r[m] / 100;
      if (M.sea[m] == null) seaOk = false; else sea += M.sea[m];
      if (!M.dw || M.dw[m] == null) dwOk = false; else dw += M.dw[m];
      if (!M.aq || M.aq[m] == null) aqOk = false; else aq += M.aq[m];
    }
    var n = w.n, o = { d: d, uc: uc, score: sc / n, tmax: tx / n, tmin: tn / n, sun: sun / n, sea: seaOk ? sea / n : null, dew: dwOk ? dw / n : null, aq: aqOk ? aq / n : null, mean: rr, share: rr / n, daily: false };
    if (d.r) {
      var Y = DATA.years, nS = w.cross ? Y.length - 1 : Y.length, seasons = [];
      for (var kk = 0; kk < nS; kk++) {
        var ok = true, rd = 0;
        for (var q = 0; q < w.days.length; q++) { var b = d.r[kk + w.days[q][1]]; if (b == null) { ok = false; break; } rd += bit(b, w.days[q][0]); }
        if (ok) seasons.push({ y: Y[kk], rd: rd });
      }
      if (seasons.length >= 6) {
        var tot = 0; seasons.forEach(function (x) { tot += x.rd; });
        o.daily = true; o.seasons = seasons; o.mean = tot / seasons.length; o.share = o.mean / n;
        o.dry = seasons.filter(function (x) { return x.rd <= w.limit; }).length; o.ns = seasons.length;
      }
    }
    o.km = hav(dep[1], dep[2], d.la, d.lo); o.h = 0.75 + o.km / 850; o.proche = trajetProche(dep[1], dep[2], d.la, d.lo, o.km);
    var best = -1, bi = 0; M.s.forEach(function (x, ix) { if (x != null && x > best) { best = x; bi = ix; } });
    o.bestSc = best; o.best = bi; o.rl = rl(d);
    return o;
  }
  function cmpKeys(ka, kb) { for (var i = 0; i < ka.length; i++) { if (ka[i] < kb[i]) return -1; if (ka[i] > kb[i]) return 1; } return 0; }
  var KEYS = {
    // miroir de lib/date_engine.SORTERS : peu touristiques (pt) après les autres, sauf « meteo »
    score: function (x) { return [x.d.pt || 0, -x.score, x.d.s]; },
    meteo: function (x) { return [-x.score, x.d.s]; },
    dry: function (x) { return [x.d.pt || 0, x.share, -((x.dry || 0) / (x.ns || 1)), -x.score, x.d.s]; },
    hot: function (x) { return [x.d.pt || 0, -x.tmax, x.d.s]; },
    cool: function (x) { return [x.d.pt || 0, x.tmax, x.d.s]; },
    near: function (x) { return [x.d.pt || 0, x.h, x.d.s]; },
    cheap: function (x) { return [x.d.pt || 0, x.d.bi, -x.score, x.d.s]; }
  };
  function sortBy(arr, key) { var f = KEYS[key]; return arr.slice().sort(function (a, b) { return cmpKeys(f(a), f(b)); }); }
  function dropParents(rows) { var p = {}; rows.forEach(function (x) { p[x.d.s] = 1; }); return rows.filter(function (x) { return !(x.d.ch || []).some(function (c) { return p[c]; }); }); }

  function computeView() {
    var w = windowOf();
    if (w.error) return { error: w.error };
    var dep = depOf(), ev = {}, mtn = st.uc === 'ski' || st.uc === 'rando';
    Object.keys(UC_KEY).forEach(function (k) { ev[k] = DATA.dests.map(function (d) { return evaluate(d, w, k, dep); }).filter(Boolean); });
    function okBase(x) { return x.rl <= st.rl && x.d.bi <= st.budget; }
    function okFly(x) { return st.fly >= 16 || x.h <= st.fly; }
    var regs = regsDe(st.reg);
    function okReg(x) { return !regs.length || regs.indexOf(x.d.reg) >= 0; }
    // « Mon climat » : mêmes règles que lib/date_engine.compute_view.ok_pref (bornes incluses ; montagne : ignoré)
    function okPref(x) {
      if (mtn) return true;
      if (x.tmax < st.heat || x.tmax > cv('chaud', 99)) return false;
      if (x.tmin < cv('nmin', -99) || x.tmin > cv('nmax', 99)) return false;
      if (cv('rosee', 99) < 99 && x.dew !== null && x.dew > st.rosee) return false;
      if (x.share * 100 > cv('pluie', 100)) return false;
      if (x.sun < cv('soleil', 0)) return false;
      if (cv('eau', -99) > -99 && st.uc === 'plage' && (x.sea === null || x.sea < st.eau)) return false;
      return !(st.air && x.aq !== null && x.aq > 60);
    }
    // le minimum d'après-midi (heat) fait partie de « Mon climat » et est compté avec lui (31/12/2026)
    var pre = ev[st.uc].filter(function (x) { return okBase(x) && okFly(x) && okReg(x) && okPref(x); });
    var rows = sortBy(dropParents(pre), st.sort);
    // Ce qui explique l'écart entre « analysées » et « compatibles » (même calcul que lib/date_engine.py)
    var n_secu = ev[st.uc].filter(function (x) { return x.rl > st.rl && x.d.bi <= st.budget && okFly(x) && okReg(x) && okPref(x); }).length;
    var autres = ev[st.uc].filter(function (x) { return okBase(x) && okFly(x) && okReg(x); });
    var n_pref = autres.filter(function (x) { return !okPref(x); }).length;
    // écartées par chaque critère, parmi celles qui passent les autres filtres (lib/date_engine.ecarts_climat)
    var T_EC = {
      jour: function (x) { return x.tmax < st.heat || x.tmax > cv('chaud', 99); },
      nuit: function (x) { return x.tmin < cv('nmin', -99) || x.tmin > cv('nmax', 99); },
      rosee: function (x) { return cv('rosee', 99) < 99 && x.dew !== null && x.dew > st.rosee; },
      pluie: function (x) { return x.share * 100 > cv('pluie', 100); },
      soleil: function (x) { return x.sun < cv('soleil', 0); },
      eau: function (x) { return cv('eau', -99) > -99 && st.uc === 'plage' && (x.sea === null || x.sea < st.eau); },
      air: function (x) { return !!st.air && x.aq !== null && x.aq > 60; }
    }, ecarts = {};
    Object.keys(T_EC).forEach(function (k) { ecarts[k] = mtn ? 0 : autres.filter(T_EC[k]).length; });
    var n_par = pre.length - rows.length;
    var facts = [], used = {};
    function pick(arr, key, fn, cls) { for (var i = 0; i < arr.length; i++) { if (!used[arr[i].d.s]) { used[arr[i].d.s] = 1; facts.push({ k: key, x: arr[i], cls: cls || '', fn: fn }); return; } } }
    if (!mtn) {
      var good = rows.filter(function (x) { return x.score >= 7; });
      pick(sortBy(good.length ? good : rows, 'dry'), 'f_safe', 'fd_safe');
      var cand = rows.filter(function (x) { return x.share <= 0.10 && x.score >= 7; });
      pick(sortBy(cand, 'near'), 'f_near', 'fd_near');
      pick(sortBy(cand, 'cheap'), 'f_cheap', 'fd_cheap');
      var ww = function (arr) { return arr.filter(function (x) { return x.bestSc >= 7.5 && x.tmax >= Math.max(st.heat, 20) && x.share >= 0.35; }).sort(function (a, b) { return cmpKeys([-a.tmax, a.d.s], [-b.tmax, b.d.s]); }); };
      var near = ww(ev[st.uc].filter(function (x) { return okBase(x) && okFly(x); }));
      if (near.length) pick(near, 'f_trap', 'fd_trap', 'warn'); else pick(ww(ev[st.uc].filter(okBase)), 'f_trap_far', 'fd_trap', 'warn');
    } else {
      pick(sortBy(rows, 'score'), st.uc === 'ski' ? 'f_best_ski' : 'f_best_rando', 'fd_best_m');
      var c2 = rows.filter(function (x) { return x.score >= 7; });
      pick(sortBy(c2, 'near'), 'f_near_m', 'fd_near_m');
      pick(sortBy(c2, 'cheap'), 'f_cheap_m', 'fd_cheap_m');
    }
    var projects = {};
    ['plage', 'ski', 'rando'].forEach(function (k) { projects[k] = sortBy(dropParents(ev[k].filter(function (x) { return okBase(x) && okFly(x); })), 'score').slice(0, 5); });
    var g = dropParents(ev.gen.filter(okBase)), regions = {};
    Object.keys(L.regions).forEach(function (r) { if (r === 'other') return; var top = sortBy(g.filter(function (x) { return x.d.reg === r; }), 'score').slice(0, 4); if (top.length) regions[r] = top; });
    var avoid = dropParents(ev.gen.filter(function (x) { return !x.d.m; })).sort(function (a, b) { return cmpKeys([a.score, a.d.s], [b.score, b.d.s]); }).slice(0, 8);
    return { w: w, rows: rows, n_uc: ev[st.uc].length, n_gen: ev.gen.length, n_secu: n_secu, n_par: n_par, n_pref: n_pref, n_autres: autres.length, ecarts: ecarts, facts: facts, projects: projects, regions: regions, avoid: avoid };
  }

  // ── rendu (miroir de lib/moteur_page.py et lib/engine_render.py) ──
  var NI = NF.ni, X = C.tx;
  var EMO = /[\u{1F000}-\u{1FAFF}\u{2600}-\u{27BF}]️?\s?/gu;
  var EUROS = ['', '€', '€€', '€€€', '€€€€', '€€€€€'];
  function sansEmoji(s) { return s.replace(EMO, '').trim(); }
  function nm(x) { return esc(x.d.n[NI]); }
  function href(x) { return x.d.nm ? fmt(C.fa, { s: x.d.s }) : fmt(C.fm, { s: x.d.s, m: C.mu[D(st.from).getUTCMonth()] }) + (st.uc === 'plage' ? '?envie=plage' : ''); }
  function where() { var h = holiday(); return st.preset === 'month' ? L.months[st.month] : (h ? (h.wh || h.chip.charAt(0).toLowerCase() + h.chip.slice(1)) : T.your_dates_where); }
  function dryTxt(x, w) { return x.daily ? fmt(T.dry_years, { k: x.dry, n: x.ns }) : (x.mean < 0.5 ? fmt(T.lt1, { n: w.n }) : fmt(T.approx_days, { x: f1(x.mean), n: w.n })); }
  function cap(s) { return s.charAt(0).toUpperCase() + s.slice(1); }
  function factText(f, w) {
    var x = f.x, o = { t: t0(x.tmax), h: trajet(x), dep: depOf()[0], b: sansEmoji(L.budget[String(x.d.bi)]).toLowerCase(), dry: dryTxt(x, w), bm: L.months[x.best], bs: f1(x.bestSc), x: f1(x.mean), n: w.n, s: f1(x.score), tn: t0(x.tmin), tx: t0(x.tmax) };
    var s = fmt(T[f.fn], o);
    return f.fn === 'fd_safe' ? cap(s) : s;
  }
  function dateCourte(a, b) {
    var A = D(a), B = D(b), ma = A.getUTCMonth(), mb = B.getUTCMonth(), ya = A.getUTCFullYear(), yb = B.getUTCFullYear();
    var da = dayNum(A.getUTCDate()), db = dayNum(B.getUTCDate()) + ' ' + L.months[mb] + ' ' + yb;
    if (ma === mb && ya === yb) return fmt(X.dates, { a: da, b: db });
    return fmt(X.dates, { a: da + ' ' + L.months[ma] + (ya === yb ? '' : ' ' + ya), b: db });
  }
  function renderHero(w) {
    var h = holiday();
    $('me-h1').innerHTML = st.preset === 'month' ? 'Où partir en ' + esc(L.months[st.month]) + ' ?' : fmt(T.h1_other, { x: h ? esc(h.em) : (w.error ? esc(T.your_dates) : esc(shortRange())) });
    $('me-dates-lbl').textContent = w.error ? cap(T.your_dates) : dateCourte(st.from, st.to);
  }
  function opt(v, l, cur) { return '<option value="' + esc(String(v)) + '"' + (String(v) === String(cur) ? ' selected' : '') + '>' + esc(l) + '</option>'; }
  // « Mon climat » : valeur d'un critère, ou sa valeur « peu importe »
  function cv(k, def) { return st[k] == null ? def : st[k]; }
  function plageTexte(lo, hi) { if (lo <= -99 && hi >= 99) return 'Peu importe'; if (lo <= -99) return hi + ' °C au plus'; if (hi >= 99) return lo + ' °C et plus'; return 'Entre ' + lo + ' et ' + hi + ' °C'; }
  var CLIMAT = ['heat', 'chaud', 'nmin', 'nmax', 'rosee', 'pluie', 'soleil', 'eau', 'air'];
  var CLIMAT_DEF = { heat: -99, chaud: 99, nmin: -99, nmax: 99, rosee: 99, pluie: 100, soleil: 0, eau: -99, air: 0 };
  function nClimat() { return CLIMAT.filter(function (k) { return cv(k, CLIMAT_DEF[k]) !== CLIMAT_DEF[k]; }).length; }
  function majClimat(mtn) {
    if (!$('me-climat')) return;
    [['jour', 'heat', 'chaud', L.jour_bandes], ['nuit', 'nmin', 'nmax', L.nuit_bandes]].forEach(function (g) {
      var lo = cv(g[1], -99), hi = cv(g[2], 99), tout = lo <= -99 && hi >= 99;
      document.querySelectorAll('.mc-puce[data-k="' + g[0] + '"]').forEach(function (b) {
        var bd = g[3][Number(b.dataset.i)]; b.setAttribute('aria-pressed', String(!tout && bd[1] >= lo && bd[2] <= hi));
      });
      $('mc-' + g[0] + '-txt').textContent = plageTexte(lo, hi);
    });
    [['mc-jmin', 'heat', -99], ['mc-jmax', 'chaud', 99], ['mc-nmin', 'nmin', -99], ['mc-nmax', 'nmax', 99]].forEach(function (f) {
      var v = cv(f[1], f[2]), el = $(f[0]); if (document.activeElement !== el) el.value = Math.abs(v) >= 99 ? '' : v;
    });
    setSelect('me-rosee', cv('rosee', 99)); setSelect('me-pluie', cv('pluie', 100)); setSelect('me-soleil', cv('soleil', 0));
    setSelect('me-eau', cv('eau', -99)); setSelect('me-air', cv('air', 0));
    $('me-eau-row').hidden = st.uc !== 'plage';
    var n = nClimat(); $('me-climat-lbl').textContent = mtn ? 'Mon climat (sans effet en montagne)' : n ? 'Mon climat (' + n + ')' : 'Mon climat';
    document.querySelectorAll('.mc-raccourci').forEach(function (b) { b.setAttribute('aria-pressed', String(st.climatR === b.dataset.r)); });
  }
  // Combien chaque critère écarte, et le total (demande de Gilles du 30/12/2026)
  var CRIT_ACTIF = {
    jour: function () { return cv('heat', -99) > -99 || cv('chaud', 99) < 99; },
    nuit: function () { return cv('nmin', -99) > -99 || cv('nmax', 99) < 99; },
    rosee: function () { return cv('rosee', 99) < 99; }, pluie: function () { return cv('pluie', 100) < 100; },
    soleil: function () { return cv('soleil', 0) > 0; }, eau: function () { return cv('eau', -99) > -99 && st.uc === 'plage'; },
    air: function () { return !!cv('air', 0); }
  };
  function nb(n) { return n === 1 ? '1 destination' : n + ' destinations'; }
  function majEcarts(v) {
    if (!$('me-climat') || !v.ecarts) return;
    var mtn = st.uc === 'ski' || st.uc === 'rando', n = nClimat();
    Object.keys(CRIT_ACTIF).forEach(function (k) {
      var el = $('mc-e-' + k); if (!el) return;
      var on = !mtn && CRIT_ACTIF[k](); el.hidden = !on;
      el.textContent = on ? (v.ecarts[k] ? 'écarte ' + nb(v.ecarts[k]) : 'n’écarte rien') : '';
    });
    var bilan = $('mc-bilan'); bilan.hidden = mtn || !n;
    $('mc-bilan-txt').textContent = !n || mtn ? '' : v.n_pref
      ? '« Mon climat » écarte ' + nb(v.n_pref) + ' sur les ' + v.n_autres + ' qui répondent à vos autres critères.' + (n > 1 ? ' Une destination peut être écartée par plusieurs critères.' : '')
      : '« Mon climat » n’écarte aucune destination.';
    if (!mtn && n) $('me-climat-lbl').textContent = 'Mon climat (' + n + ')' + (v.n_pref ? ' · ' + v.n_pref + ' écartée' + (v.n_pref > 1 ? 's' : '') : '');
  }
  function setSelect(id, v, label) {
    var sel = $(id); if (!sel) return;
    var has = Array.prototype.some.call(sel.options, function (o) { return o.value === String(v); });
    if (!has && label) { var o = document.createElement('option'); o.value = String(v); o.textContent = label; sel.appendChild(o); }
    sel.value = String(v);
  }
  function renderPresets() {
    var hs = holidays(), h = holiday(), cur = st.preset || 'custom';
    $('me-presets').innerHTML = opt('month', fmt(T.all_month, { m: L.months[st.month] }), cur) + hs.map(function (x) { return opt(x.id, x.chip, cur); }).join('') + (st.preset ? '' : opt('custom', cap(T.your_dates), cur));
    $('me-zone-row').hidden = !(h && h.zones);
    $('me-zone').value = st.zone;
  }
  function renderControls() {
    $('me-from').value = st.from; $('me-to').value = st.to;
    $('me-uc').value = st.uc;
    var mtn = st.uc === 'ski' || st.uc === 'rando';
    majClimat(mtn);
    setSelect('me-fly', st.fly, st.fly >= 16 ? '' : st.fly === VOL_PROCHE ? 'Moins de 800 km' : 'Moins de ' + (st.fly % 1 === 0 ? fmt(NF.h0, { h: st.fly }) : fmtH(st.fly)) + ' de vol');
    setSelect('me-budget', st.budget); setSelect('me-secu', st.rl);
    var allowed = mtn ? ['score', 'meteo', 'near', 'cheap'] : ['score', 'meteo', 'dry', 'hot', 'cool', 'near', 'cheap'];
    if (allowed.indexOf(st.sort) < 0) st.sort = 'score';
    $('me-sort').innerHTML = allowed.map(function (k) { return opt(k, L.sorts[k], st.sort); }).join('');
    majRegions();
    var sel = $('me-dep'), cust = sel.querySelector('option[value="custom"]');
    if (st.dep < 0) { if (!cust) { cust = document.createElement('option'); cust.value = 'custom'; sel.insertBefore(cust, sel.querySelector('option[value="other"]')); } cust.textContent = st.depName; sel.value = 'custom'; }
    else { if (cust) cust.remove(); sel.value = String(st.dep); }
  }
  function pluie(x, w) {
    if (x.uc === 'ski') return esc(fmt(T.ski_line, { s: f1(x.sun), tn: t0(x.tmin) }));
    if (x.daily) {
      var cases = x.seasons.map(function (s) {
        var c = s.rd <= w.limit ? 'a-sec' : (s.rd <= 2 * w.limit ? 'a-moyen' : 'a-humide');
        var y = w.cross ? s.y + '-' + String(s.y + 1).slice(2) : String(s.y);
        return '<i class="' + c + '" title="' + esc(fmt(T.season_title, { y: y, r: s.rd, p: s.rd > 1 ? 's' : '' })) + '"></i>';
      }).join('');
      return fmt(X.dry, { k: x.dry, u: w.cross ? 'saisons' : 'ans', n: x.ns }) + ' <span class="mo-annees" aria-hidden="true">' + cases + '</span>';
    }
    return x.mean < 0.5 ? fmt(X.lt1, { n: w.n }) : fmt(X.approx, { x: f1(x.mean), n: w.n });
  }
  function ligne(x, i, w) {
    var d = x.d, nom = d.n[NI], ph = d.ph;
    var img = ph ? '<img class="mo-img" src="' + esc(ph[0]) + '" alt="" width="72" height="72" loading="lazy" decoding="async" title="' + esc(fmt(X.photo_t, { n: ph[1] })) + '">'
      : '<span class="mo-img mo-sans" aria-hidden="true">' + esc(nom.charAt(0)) + '</span>';
    var temp = x.uc === 'ski' ? fmt(X.temp_ski, { a: t0(x.tmin), b: t0(x.tmax) }) : fmt(X.temp, { t: t0(x.tmax), n: t0(x.tmin) });
    var mer = x.sea != null && x.uc !== 'ski' ? fmt(X.sea, { t: t0(x.sea) }) : '';
    var alerte = x.rl >= 2 ? ' · <span class="mo-alerte">' + esc(sansEmoji(L.secu[String(x.rl)])) + '</span>' : '';
    var bi = Math.max(1, Math.min(5, d.bi));
    return '<li class="mo-ligne"><a class="mo-lien" href="' + href(x) + '"><span class="mo-rang">' + (i + 1) + '</span>' + img +
      '<span class="mo-nom"><strong>' + esc(nom) + '</strong><span>' + esc(d.p[NI]) + ' · ' + esc(trajet(x, X.flight)) + '</span></span>' +
      '<span class="mo-infos"><span>' + temp + mer + '</span><span>' + pluie(x, w) + '</span>' +
      '<span title="' + esc(fmt(X.budget_t, { b: sansEmoji(L.budget[String(bi)]) })) + '">' + EUROS[bi] + alerte + '</span></span>' +
      '<span class="mg-note">' + f1(x.score) + '<span class="mg-sur10">/10</span></span></a></li>';
  }
  function mini(x, pays) {
    var t = x.uc === 'ski' ? t0(x.tmin) + '/' + t0(x.tmax) + U : fmt(T.mini_rain, { t: t0(x.tmax), r: r0(x.share * 100) });
    return '<li><span><a href="' + href(x) + '">' + nm(x) + '</a>' + (pays ? ' <span>(' + esc(x.d.p[NI]) + ')</span>' : '') + '</span><span>' + esc(t) + ' · <b>' + f1(x.score) + '</b></span></li>';
  }
  function carte(f, w) {
    return '<a class="mo-fait' + (f.cls === 'warn' ? ' alerte' : '') + '" href="' + href(f.x) + '"><span class="mo-fait-cle">' + esc(T[f.k]) + '</span><span class="mo-fait-nom">' + nm(f.x) + '</span><span class="mo-fait-txt">' + esc(factText(f, w)) + '</span></a>';
  }
  function bloc(titre, lien, lis) { return '<div class="mo-bloc"><div class="mo-bloc-tete"><h3>' + esc(titre) + '</h3>' + lien + '</div><ul class="mo-mini">' + lis + '</ul></div>'; }
  function titreListe(n, k) { return k === 0 ? X.list_0 : (k === 1 ? X.list_1 : (n >= k ? fmt(X.list_all, { k: k }) : fmt(X.list_n, { n: n, k: k }))); }
  function titreOu(cle) { return st.preset === 'month' ? fmt(X[cle + '_m'], { m: L.months[st.month] }) : fmt(X[cle + '_o'], { w: where() }); }
  function legende(w) {
    if (st.uc === 'ski' || st.uc === 'rando') return '';
    var l = w.limit;
    return '<span><i class="a-sec"></i>' + esc(fmt(X.lg_dry, { u: w.cross ? 'saison' : 'année', l: l })) + '</span><span><i class="a-moyen"></i>' + esc(fmt(X.lg_mid, { a: l + 1, b: 2 * l })) +
      '</span><span><i class="a-humide"></i>' + esc(fmt(X.lg_wet, { b: 2 * l })) + '</span><span>' + esc(X.lg_approx) + '</span><span>' + esc(X.lg_budget) + '</span>';
  }
  // Outil « Risque météo de votre séjour » aux dates choisies (même adresse que lib/moteur_page.lien_outil).
  function lienOutil(w) { return w.error ? '/risque-meteo-sejour' : '/risque-meteo-sejour?a=' + st.from.slice(5) + '&n=' + Math.min(31, w.n); }
  function renderView(v) {
    var w = v.w;
    if (v.error) {
      $('me-list').innerHTML = '<li class="mo-vide">' + esc(T[v.error]) + '</li>';
      ['me-facts', 'me-piege', 'me-projects', 'me-regions', 'me-avoid', 'me-legend'].forEach(function (id) { $(id).innerHTML = ''; });
      $('me-rank-title').textContent = X.list_0; $('me-more').hidden = true;
      var o = $('me-outil'); if (o) o.setAttribute('href', lienOutil(w));
      var oc = $('me-comparer'); if (oc) oc.setAttribute('href', lienOutil(w).replace('/risque-meteo-sejour', '/comparer-destinations-meteo')); return;
    }
    $('me-rank-title').textContent = titreListe(Math.min(st.shown, v.rows.length), v.rows.length);
    var meilleur = v.rows.reduce(function (m, r) { return Math.max(m, r.score); }, 0);
    var cpt = fmt(X.count, { n: v.n_uc });
    if (v.n_secu) cpt += v.n_secu === 1 ? X.count_secu1 : fmt(X.count_secu, { s: v.n_secu });
    if (v.n_pref) cpt += v.n_pref === 1 ? X.count_pref1 : fmt(X.count_pref, { q: v.n_pref });
    if (v.n_par) cpt += v.n_par === 1 ? X.count_par1 : fmt(X.count_par, { p: v.n_par });
    var nf = v.n_uc - v.rows.length - v.n_secu - v.n_par - v.n_pref;
    if (nf > 0) cpt += nf === 1 ? X.count_autres1 : fmt(X.count_autres, { f: nf });
    $('me-count').textContent = cpt + (v.rows.length && meilleur < 7.6 ? X.hors_saison : '');
    majEcarts(v);
    $('me-list').innerHTML = v.rows.length ? v.rows.slice(0, st.shown).map(function (x, i) { return ligne(x, i, w); }).join('') : '<li class="mo-vide">' + esc(T.empty) + '</li>';
    $('me-more').hidden = v.rows.length <= st.shown;
    $('me-legend').innerHTML = legende(w);
    var outil = $('me-outil'); if (outil) outil.setAttribute('href', lienOutil(w));
    var comp = $('me-comparer'); if (comp) comp.setAttribute('href', lienOutil(w).replace('/risque-meteo-sejour', '/comparer-destinations-meteo'));
    $('me-facts').innerHTML = v.facts.filter(function (f) { return f.cls !== 'warn'; }).map(function (f) { return carte(f, w); }).join('');
    $('me-piege').innerHTML = v.facts.filter(function (f) { return f.cls === 'warn'; }).map(function (f) { return carte(f, w); }).join('');
    $('me-projects').innerHTML = ['plage', 'rando', 'ski'].map(function (k) {
      var top = v.projects[k];
      return bloc(C.proj[k], '<a href="?envie=' + k + '" data-uc="' + k + '">' + esc(X.see_all) + '</a>', top.length ? top.map(function (x) { return mini(x, false); }).join('') : '<li><span>' + esc(X.none) + '</span></li>');
    }).join('');
    $('me-reg-title').textContent = titreOu('reg');
    $('me-regions').innerHTML = Object.keys(L.regions).filter(function (r) { return v.regions[r]; }).map(function (r) {
      return bloc(L.regions[r], '<a href="?region=' + r + '" data-reg="' + r + '">' + esc(X.see) + '</a>', v.regions[r].map(function (x) { return mini(x, false); }).join(''));
    }).join('');
    $('me-avoid-title').textContent = titreOu('avoid');
    $('me-avoid-lead').textContent = fmt(X.avoid_lead, { n: v.n_gen });
    $('me-avoid').innerHTML = v.avoid.map(function (x) { return mini(x, true); }).join('');
  }

  // ── cycle de vie ──
  function render() { var w = windowOf(); renderHero(w); renderPresets(); renderControls(); if (DATA) renderView(computeView()); }
  function ensureData() {
    if (DATA) return Promise.resolve(DATA);
    if (!pending) {
      pending = fetch(C.data).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(function (d) { DATA = d; terreCharger(d.terre); return d; });
      fetch('/api/advisories').then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }).then(function (a) { if (a && !a.error) { ADV = a; if (DATA && C.touched) render(); } });
    }
    return pending;
  }
  function fail() { $('me-count').textContent = T.err_load; }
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
  function matchDates() {
    var mr = monthRange();
    if (mr[0] === st.from && mr[1] === st.to) { st.preset = 'month'; return; }
    var hs = holidays();
    for (var i = 0; i < hs.length; i++) {
      var h = hs[i];
      if (h.zones) { for (var z in h.zones) if (h.zones[z][0] === st.from && h.zones[z][1] === st.to) { st.preset = h.id; st.zone = z; return; } }
      else if (h.a === st.from && h.b === st.to) { st.preset = h.id; return; }
    }
    st.preset = null;
  }
  onSelect('me-uc', 'uc', false);
  // « Mon climat » gardé sur cet appareil seulement (jamais envoyé) : c'est un goût, pas une position
  function savePref() {
    try {
      var o = {}; CLIMAT.forEach(function (k) { if (cv(k, CLIMAT_DEF[k]) !== CLIMAT_DEF[k]) o[k] = st[k]; });
      if (Object.keys(o).length) localStorage.setItem('mg_climat', JSON.stringify(o)); else localStorage.removeItem('mg_climat');
      localStorage.removeItem('mg_pref');
    } catch (e) {}
  }
  function climatAct(fn) { return act(function (e) { var r = fn(e); if (r === false) return false; st.climatR = st.climatR && r === 'raccourci' ? st.climatR : null; st.shown = C.page; savePref(); }); }
  // mots : un clic ajoute ou retire une plage ; on garde toujours une fourchette continue (Doux + Très chaud = 20 °C et plus)
  document.querySelectorAll('.mc-puce').forEach(function (b) {
    b.addEventListener('click', climatAct(function () {
      var jour = b.dataset.k === 'jour', bandes = jour ? L.jour_bandes : L.nuit_bandes, kLo = jour ? 'heat' : 'nmin', kHi = jour ? 'chaud' : 'nmax';
      var lo = cv(kLo, -99), hi = cv(kHi, 99), tout = lo <= -99 && hi >= 99, sel = [];
      bandes.forEach(function (bd, i) { if (!tout && bd[1] >= lo && bd[2] <= hi) sel.push(i); });
      var i = Number(b.dataset.i), p = sel.indexOf(i);
      if (p >= 0) sel.splice(p, 1); else sel.push(i);
      if (!sel.length) { st[kLo] = -99; st[kHi] = 99; return; }
      var a = Math.min.apply(null, sel), z = Math.max.apply(null, sel);
      st[kLo] = bandes[a][1]; st[kHi] = bandes[z][2];
    }));
  });
  if ($('mc-effacer')) $('mc-effacer').addEventListener('click', climatAct(function () { CLIMAT.forEach(function (k) { st[k] = CLIMAT_DEF[k]; }); return 'retire'; }));
  document.querySelectorAll('.mc-raccourci').forEach(function (b) {
    b.addEventListener('click', climatAct(function () {
      var r = L.climat_raccourcis.filter(function (x) { return x[0] === b.dataset.r; })[0];
      if (!r) return false;
      if (st.climatR === r[0]) { CLIMAT.forEach(function (k) { st[k] = CLIMAT_DEF[k]; }); st.climatR = null; return 'retire'; }
      CLIMAT.forEach(function (k) { st[k] = CLIMAT_DEF[k]; });
      Object.keys(r[2]).forEach(function (k) { st[k] = r[2][k]; });
      st.climatR = r[0];
      return 'raccourci';
    }));
  });
  [['mc-jmin', 'heat', -99], ['mc-jmax', 'chaud', 99], ['mc-nmin', 'nmin', -99], ['mc-nmax', 'nmax', 99]].forEach(function (f) {
    $(f[0]).addEventListener('change', climatAct(function (e) { var v = e.target.value.trim(); st[f[1]] = v === '' || isNaN(Number(v)) ? f[2] : Math.round(Number(v)); }));
  });
  [['me-rosee', 'rosee'], ['me-pluie', 'pluie'], ['me-soleil', 'soleil'], ['me-eau', 'eau'], ['me-air', 'air']].forEach(function (f) {
    $(f[0]).addEventListener('change', climatAct(function (e) { st[f[1]] = Number(e.target.value); }));
  });
  onSelect('me-budget', 'budget', true); onSelect('me-secu', 'rl', true); onSelect('me-fly', 'fly', true);
  $('me-mois').addEventListener('change', function (e) { location.href = e.target.value; });
  // Remise à zéro des filtres (audit Excellence, ST3) : valeurs par défaut de la page, classement de référence
  if ($('me-reinit')) $('me-reinit').addEventListener('click', act(function () { st.fly = 16; CLIMAT.forEach(function (k) { st[k] = CLIMAT_DEF[k]; }); st.climatR = null; st.budget = 5; st.rl = 2; st.reg = 'all'; st.shown = C.page; savePref(); }));
  $('me-presets').addEventListener('change', act(function (e) {
    var p = e.target.value;
    if (p === 'month') { st.preset = 'month'; var r = monthRange(); st.from = r[0]; st.to = r[1]; }
    else { var hs = holidays(); for (var i = 0; i < hs.length; i++) if (hs[i].id === p) { st.preset = hs[i].id; var rr = rangeOf(hs[i]); st.from = rr[0]; st.to = rr[1]; } }
    st.shown = C.page;
  }));
  $('me-zone').addEventListener('change', act(function (e) { st.zone = e.target.value; var h = holiday(); if (h) { var r = rangeOf(h); st.from = r[0]; st.to = r[1]; } st.shown = C.page; }));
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
  // ville de départ : liste courte + recherche libre (géocodage Open-Meteo, déjà utilisé par l'application)
  function saveDep() { try { sessionStorage.setItem('bdw_dep_' + LANG, JSON.stringify(st.dep >= 0 ? { i: st.dep } : { n: st.depName, la: st.depLat, lo: st.depLon })); } catch (e) {} }
  $('me-dep').addEventListener('change', function (e) {
    var v = e.target.value;
    if (v === 'other') { $('me-city').hidden = false; $('me-city-q').value = ''; $('me-city-sug').innerHTML = ''; $('me-city-q').focus(); return; }
    $('me-city').hidden = true;
    if (v === 'custom') return;
    C.touched = true; st.dep = Number(v); saveDep(); render(); ensureData().then(render, fail);
  });
  // drapeau du pays à partir du code ISO à deux lettres (lettres régionales Unicode)
  function drapeau(cc) { cc = String(cc || '').toUpperCase(); return /^[A-Z]{2}$/.test(cc) ? String.fromCodePoint(0x1F1E6 + cc.charCodeAt(0) - 65, 0x1F1E6 + cc.charCodeAt(1) - 65) + ' ' : ''; }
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
        box.innerHTML = res.length ? res.map(function (x, i) { var lab = x.name + ' (' + [x.admin1, x.country].filter(Boolean).join(', ') + ')'; return '<button type="button" role="option" data-i="' + i + '">' + drapeau(x.country_code) + esc(lab) + '</button>'; }).join('') : '<p>' + esc(T.city_none) + '</p>';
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
  $('me-sort').addEventListener('change', act(function (e) { st.sort = e.target.value; }));
  var onDate = act(function () { st.from = $('me-from').value; st.to = $('me-to').value; if (st.from && st.to) { if (st.to < st.from) st.to = st.from; matchDates(); } st.shown = C.page; });
  $('me-from').addEventListener('change', onDate); $('me-to').addEventListener('change', onDate);
  $('me-more').addEventListener('click', act(function () { st.shown += C.page; }));
  $('me-projects').addEventListener('click', function (e) { var b = e.target.closest('[data-uc]'); if (!b) return; e.preventDefault(); C.touched = true; st.uc = b.dataset.uc; st.shown = C.page; render(); ensureData().then(function () { render(); goList(); }, fail); });
  $('me-regions').addEventListener('click', function (e) { var b = e.target.closest('[data-reg]'); if (!b) return; e.preventDefault(); C.touched = true; st.reg = b.dataset.reg; st.uc = 'gen'; st.shown = C.page; render(); ensureData().then(function () { render(); goList(); }, fail); });
  $('me-tool').addEventListener('submit', function (e) { e.preventDefault(); });
  // liens profonds : #noel, #christmas, #semanasanta, #hiver-c…
  function fromHash() {
    var m = (location.hash || '').slice(1).match(/^([a-z]+)(?:-([abc]))?$/), hs = holidays();
    if (!m) return false;
    for (var i = 0; i < hs.length; i++) if (hs[i].id === m[1]) { st.preset = hs[i].id; if (m[2]) st.zone = m[2].toUpperCase(); var r = rangeOf(hs[i]); st.from = r[0]; st.to = r[1]; st.shown = C.page; return true; }
    return false;
  }
  window.addEventListener('hashchange', function () { if (fromHash()) { C.touched = true; render(); ensureData().then(function () { render(); goList(); }, fail); } });
  var fromStore = false;
  try {
    var sc = JSON.parse(localStorage.getItem('mg_climat') || 'null'), sp = JSON.parse(localStorage.getItem('mg_pref') || 'null');
    if (!sc && sp) { sc = {}; if (sp.c && sp.c < 99) sc.chaud = Number(sp.c); if (sp.m) sc.rosee = 18; }   // anciennes préférences (lot 2)
    if (sc) CLIMAT.forEach(function (k) { if (typeof sc[k] === 'number' && isFinite(sc[k])) { st[k] = sc[k]; fromStore = true; } });
  } catch (e) {}
  // départ choisi pendant la visite seulement (sessionStorage) ; l'ancien choix durable est effacé (30/12/2026)
  var depStore = false;
  try { localStorage.removeItem('bdw_dep_' + LANG); } catch (e) {}
  try { var sd = JSON.parse(sessionStorage.getItem('bdw_dep_' + LANG) || 'null'); if (sd) { if (sd.i != null && sd.i !== st.dep && L.deps[sd.i]) { st.dep = sd.i; fromStore = depStore = true; } else if (sd.n && typeof sd.la === 'number') { st.dep = -1; st.depName = sd.n; st.depLat = sd.la; st.depLon = sd.lo; fromStore = depStore = true; } } } catch (e) {}
  // paramètres d'adresse envoyés par le formulaire de l'accueil (generate_accueil.py) :
  // ?envie=plage&depart=lyon&du=2027-02-06&au=2027-02-21&region=eu&vol=4&temp=20&budget=3&securite=1&vacances=hiver-c
  function fromQuery() {
    var q = {}, any = false;
    (location.search || '').slice(1).split('&').forEach(function (kv) { if (!kv) return; var p = kv.split('='); try { q[decodeURIComponent(p[0])] = decodeURIComponent((p[1] || '').replace(/\+/g, ' ')); } catch (e) {} });
    function norm(x) { return String(x).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z]+/g, '-'); }
    function chipVals(id) { return Array.prototype.map.call($(id).options, function (o) { return o.value; }); }
    var uc = { soleil: 'gen', gen: 'gen', plage: 'plage', rando: 'rando', randonnee: 'rando', ski: 'ski' }[q.envie];
    if (uc) { st.uc = uc; any = true; }
    if (q.depart) { for (var i = 0; i < L.deps.length; i++) if (norm(L.deps[i][0]) === norm(q.depart)) { st.dep = i; saveDep(); any = true; depUrl = true; } }
    // lieu quelconque transmis par l'accueil : ?depart=Dijon&dlat=47.32&dlon=5.04 (non enregistré : position du moment)
    var la = Number(q.dlat), lo = Number(q.dlon);
    if (!depUrl && q.depart && q.dlat && q.dlon && isFinite(la) && isFinite(lo) && Math.abs(la) <= 90 && Math.abs(lo) <= 180) {
      st.dep = -1; st.depName = String(q.depart).slice(0, 60); st.depLat = la; st.depLon = lo; any = true; depUrl = true;
    }
    var iso = /^\d{4}-\d{2}-\d{2}$/;
    if (iso.test(q.du || '') && iso.test(q.au || '') && !isNaN(D(q.du)) && !isNaN(D(q.au))) { st.from = q.du; st.to = q.au < q.du ? q.du : q.au; matchDates(); any = true; }
    if (q.region && regsDe(q.region).length) { st.reg = regLire(q.region); any = true; }
    var v = Number(q.vol); if (q.vol && v >= 1 && v <= 16) { st.fly = v === VOL_PROCHE ? v : Math.round(v * 2) / 2; any = true; }
    [['budget', 'budget', 'me-budget'], ['securite', 'rl', 'me-secu'], ['air', 'rosee', 'me-rosee'], ['pluie', 'pluie', 'me-pluie'], ['soleil', 'soleil', 'me-soleil'], ['eau', 'eau', 'me-eau'], ['pollution', 'air', 'me-air']].forEach(function (f) { if (q[f[0]] && chipVals(f[2]).indexOf(q[f[0]]) >= 0) { st[f[1]] = Number(q[f[0]]); any = true; } });
    // températures en clair (« Mon climat ») ; anciens paramètres temp, plafond et moite encore compris
    [['jmin', 'heat'], ['temp', 'heat'], ['jmax', 'chaud'], ['plafond', 'chaud'], ['nmin', 'nmin'], ['nmax', 'nmax']].forEach(function (f) {
      var v = Number(q[f[0]]); if (q[f[0]] && isFinite(v) && v >= -30 && v <= 50) { st[f[1]] = Math.round(v); any = true; }
    });
    if (q.moite === '1' && !q.air) { st.rosee = 18; any = true; }
    if (q.vacances) { var m = q.vacances.match(/^([a-z]+)(?:-([abc]))?$/), hs = holidays(); if (m) for (var k = 0; k < hs.length; k++) if (hs[k].id === m[1]) { st.preset = hs[k].id; if (m[2]) st.zone = m[2].toUpperCase(); var r = rangeOf(hs[k]); st.from = r[0]; st.to = r[1]; any = true; } }
    if (any) st.shown = C.page;
    return any;
  }
  var depUrl = false, fromAddr = fromQuery();
  if (fromHash() || fromAddr || fromStore) { C.touched = true; render(); ensureData().then(render, fail); }
  // Sans départ choisi ni transmis : position approximative du visiteur (/api/geo, adresse IP via Cloudflare,
  // aucune demande d'autorisation, rien n'est enregistré). Demande de Gilles du 25/12/2026.
  function position() {
    if (depStore || depUrl || !window.fetch) return;
    fetch('/api/geo', { cache: 'no-store' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (g) {
      if (!g || !g.city || typeof g.lat !== 'number' || typeof g.lon !== 'number') return;
      if (sessionStorage.getItem('bdw_dep_' + LANG)) return;   // choix fait entre-temps
      st.dep = -1; st.depName = g.city; st.depLat = g.lat; st.depLon = g.lon;
      C.touched = true; render(); ensureData().then(render, fail);
    }).catch(function () {});
  }
  position();
  // Application rouverte depuis l'arrière-plan : position recalculée (comme js/accueil.js)
  window.addEventListener('pageshow', function (e) { if (e.persisted) position(); });
  var cacheeDepuis = 0;
  document.addEventListener('visibilitychange', function () {
    if (document.hidden) { cacheeDepuis = Date.now(); return; }
    if (cacheeDepuis && Date.now() - cacheeDepuis > 5 * 60 * 1000) position();
  });
  // préchargement discret pour que la première action soit instantanée
  var idle = window.requestIdleCallback || function (f) { return setTimeout(f, 1500); };
  idle(function () { ensureData().catch(function () {}); });
  window.BDW_ENGINE_TEST = { compute: function (s) { st = JSON.parse(JSON.stringify(s)); return ensureData().then(function () { var v = computeView(); return v.error ? v : { rows: v.rows.map(function (x) { return [x.d.s, f1(x.score), x.daily ? x.dry : null]; }), facts: v.facts.map(function (f) { return [f.k, f.x.d.s]; }), avoid: v.avoid.map(function (x) { return x.d.s; }), n_pref: v.n_pref, n_autres: v.n_autres, ecarts: v.ecarts }; }); } };
})();

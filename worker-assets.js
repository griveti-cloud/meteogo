const FR_MONTHS = 'janvier|fevrier|mars|avril|mai|juin|juillet|aout|septembre|octobre|novembre|decembre';
const EN_MONTHS = 'january|february|march|april|may|june|july|august|september|october|november|december';
const PATTERN_FR = new RegExp(`^/meilleure-periode-(.+)-en-(${FR_MONTHS})\\.html$`);
const PATTERN_EN = new RegExp(`^/en/best-time-to-visit-(.+)-in-(${EN_MONTHS})\\.html$`);
// Old annual pages at root → /en/
const PATTERN_ANNUAL_ROOT = /^\/best-time-to-visit-(.+)\.html$/;
// Old monthly pages with English months in FR slugs
const EN_TO_FR_MONTH = {january:'janvier',february:'fevrier',march:'mars',april:'avril',may:'mai',june:'juin',july:'juillet',august:'aout',september:'septembre',october:'octobre',november:'novembre',december:'decembre'};
const PATTERN_FR_EN_MONTH = new RegExp(`^/([a-z0-9-]+)-meteo-(january|february|march|april|may|june|july|august|september|october|november|december)\.html$`);
// Old /us/best-time-to-visit-X-in-MONTH.html (without subdirectory check already handled for en)
const PATTERN_US = new RegExp(`^/us/best-time-to-visit-(.+)-in-(${EN_MONTHS})\\.html$`);

async function handleSubscribe(request, env) {
  // Domaine du site appelant : un même Worker sert plusieurs domaines (lib/sites.py)
  const siteOrigin = new URL(request.url).origin;
  const headers = {
    'Access-Control-Allow-Origin': siteOrigin,
    'Content-Type': 'application/json'
  };
  if (request.method === 'OPTIONS') {
    return new Response(null, { status: 200, headers: {
      'Access-Control-Allow-Origin': siteOrigin,
      'Access-Control-Allow-Methods': 'POST, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type'
    }});
  }
  if (request.method !== 'POST') return new Response('Method Not Allowed', { status: 405 });
  let email, source;
  try {
    const body = await request.json();
    email = body.email; source = body.source || 'favori';
  } catch(e) {
    return new Response(JSON.stringify({ error: 'Invalid JSON' }), { status: 400, headers });
  }
  if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    return new Response(JSON.stringify({ error: 'Email invalide' }), { status: 400, headers });
  }
  const BREVO_API_KEY = env.BREVO_API_KEY;
  if (!BREVO_API_KEY) {
    return new Response(JSON.stringify({ error: 'Config manquante' }), { status: 500, headers });
  }
  try {
    const resp = await fetch('https://api.brevo.com/v3/contacts', {
      method: 'POST',
      headers: { 'api-key': BREVO_API_KEY, 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, attributes: { SOURCE: source }, listIds: [2], updateEnabled: false })
    });
    const data = await resp.json();
    if (resp.ok) return new Response(JSON.stringify({ success: true }), { status: 200, headers });
    if (data.code === 'duplicate_parameter') return new Response(JSON.stringify({ success: true, existing: true }), { status: 200, headers });
    return new Response(JSON.stringify({ error: 'Brevo error' }), { status: 502, headers });
  } catch(e) {
    return new Response(JSON.stringify({ error: 'Network error' }), { status: 500, headers });
  }
}

// ── Travel advisories cache (in-memory, per worker instance) ──
let _advisoryCache = null;
let _advisoryCacheAt = 0;
const ADVISORY_TTL = 6 * 3600 * 1000; // 6h

// Niveau MeteoGo 1-4 = le plus sévère de l'avis britannique (FCDO) et de l'avis canadien, ce dernier
// seulement quand il déconseille les voyages (états 2 et 3). Même règle que lib/securite.py.
// donnees/securite.json (écrit à la construction) donne, par code ISO2, le niveau britannique et le niveau
// canadien retenu ce jour-là ; le Canada, relu ici en direct, peut seulement durcir ou lever son propre avis.
function combine(base, caLive) {
  const result = { _updated: new Date().toISOString().slice(0,10), _source: 'Royaume-Uni (FCDO) et Canada' };
  for (const cc of Object.keys(base)) {
    if (cc.startsWith('_')) continue;
    const b = base[cc];
    const src = caLive && (caLive[cc] || (b.souv && caLive[b.souv]));
    let ca = b.ca;
    if (src && src['advisory-state'] != null) {
      const etat = Number(src['advisory-state']);
      ca = etat >= 2 ? etat + 1 : 1;
    }
    result[cc] = Math.max(b.uk || 1, ca || 1);
  }
  return result;
}

async function handleAdvisories(request, env) {
  const headers = {
    'Access-Control-Allow-Origin': '*',
    'Content-Type': 'application/json',
    'Cache-Control': 'public, max-age=21600',
  };
  const now = Date.now();
  if (_advisoryCache && (now - _advisoryCacheAt) < ADVISORY_TTL) {
    return new Response(JSON.stringify(_advisoryCache), { headers });
  }
  try {
    const rb = await env.ASSETS.fetch(new Request(new URL('/donnees/securite.json', request.url)));
    if (!rb.ok) throw new Error('base ' + rb.status);
    const base = await rb.json();
    let caLive = null;
    try {
      const r = await fetch('https://data.international.gc.ca/travel-voyage/index-alpha-fra.json', {
        headers: { 'User-Agent': 'MeteoGo/1.0', 'Accept': 'application/json' },
        cf: { cacheTtl: 21600, cacheEverything: true },
      });
      if (r.ok) { const j = await r.json(); caLive = {}; for (const k of Object.keys(j.data || {})) caLive[k.toUpperCase()] = j.data[k]; }
    } catch (e) { /* Canada indisponible : niveaux de la construction */ }
    _advisoryCache = combine(base, caLive);
    _advisoryCacheAt = now;
    return new Response(JSON.stringify(_advisoryCache), { headers });
  } catch(e) {
    if (_advisoryCache) return new Response(JSON.stringify(_advisoryCache), { headers });
    return new Response(JSON.stringify({ error: e.message }), { status: 502, headers });
  }
}

// ── Site de test : adresse Cloudflare provisoire (*.workers.dev) ──
// Publié depuis la branche preprod (deploy-staging.yml). Il ne doit jamais
// être indexé : il dupliquerait le site de production.
function isTestSite(url) { return url.hostname.endsWith('.workers.dev'); }

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (!isTestSite(url)) return handle(request, env);
    if (url.pathname === '/robots.txt') {
      return new Response('User-agent: *\nDisallow: /\n', { headers: { 'Content-Type': 'text/plain', 'Cache-Control': 'no-store', 'X-Robots-Tag': 'noindex, nofollow' } });
    }
    const resp = await handle(request, env);
    const r = new Response(resp.body, resp);
    r.headers.set('X-Robots-Tag', 'noindex, nofollow');
    return r;
  }
};

async function handle(request, env) {
  {
    const url = new URL(request.url);
    const path = url.pathname;

    // www.<domaine> → <domaine> (une seule adresse par page pour Google)
    if (url.hostname.startsWith('www.')) {
      return Response.redirect(`${url.protocol}//${url.hostname.slice(4)}${path}${url.search}`, 301);
    }

    // ── Comptage des clics vers les partenaires (Workers Analytics Engine) ──
    // La page envoie un signal (navigator.sendBeacon) au clic ; le lien partenaire,
    // lui, reste direct. Aucun cookie, aucune adresse IP enregistrée.
    if (path === '/api/clic') {
      if (request.method === 'POST' && env.CLICS) {
        const q = url.searchParams;
        const court = (v, n) => (v || '').slice(0, n).replace(/[^a-z0-9/_-]/gi, '');
        const partenaire = court(q.get('p'), 20);
        if (partenaire) {
          env.CLICS.writeDataPoint({
            blobs: [partenaire, court(q.get('d'), 60), court(q.get('t'), 20), request.cf?.country || ''],
            doubles: [1],
            indexes: [partenaire],
          });
        }
      }
      return new Response(null, { status: 204, headers: { 'Cache-Control': 'no-store' } });
    }

    // ══════════════════════════════════════════════════════════════════
    // .html → URL sans extension, en 301 PERMANENT
    // ══════════════════════════════════════════════════════════════════
    // Par défaut, Cloudflare Assets (html_handling="auto-trailing-slash")
    // fait déjà cette redirection, mais en 307 TEMPORAIRE. Pour Google, un
    // 307 signifie « garde l'ancienne URL indexée, ne transfère pas les
    // signaux » : lors de la migration .html → sans extension, l'historique
    // des anciennes URLs n'a donc jamais été consolidé vers les nouvelles
    // (3 793 pages bloquées en « Page avec redirection » dans la GSC).
    //
    // run_worker_first = ["/*.html"] (wrangler.toml) fait passer le worker
    // AVANT la couche Assets pour ces chemins, ce qui permet d'émettre un
    // 301 permanent à la place.
    //
    // Ne JAMAIS réintroduire une règle inverse (sans extension → .html) :
    // combinée à celle-ci, elle créerait une boucle de redirection infinie.
    // .html ayant une cible SPÉCIFIQUE plus bas dans ce worker (renommages,
    // équivalents localisés) : on les laisse à leurs règles dédiées.
    const HTML_SPECIAL = new Set([
      '/en/index.html', '/impressum.html', '/index.html',
      '/legal.html', '/methodik.html', '/methodology.html', '/note_modele.html',
      '/privacy.html', '/ueber-uns.html',
    ]);
    if (path.endsWith('.html') && !HTML_SPECIAL.has(path)) {
      let clean = path.slice(0, -5);                 // retire « .html »
      if (clean.endsWith('/index')) clean = clean.slice(0, -6) || '/';
      if (clean === '') clean = '/';
      return Response.redirect(`${url.origin}${clean}${url.search}`, 301);
    }

    // ── Servir notre robots.txt (override CF managed) ──
    // Seule source de robots.txt : pas de fichier statique, pour que la ligne
    // Sitemap désigne le domaine demandé (un Worker, plusieurs domaines).
    if (path === '/robots.txt') {
      const body = `User-agent: *
Allow: /
Disallow: /en/app?
Disallow: /es/app?
Disallow: /us/app?
Disallow: /de/app?
Disallow: /app?
Disallow: /*?profile=
Disallow: /data/
Disallow: /widget/

Sitemap: ${url.origin}/sitemap-index.xml`;
      return new Response(body, { headers: { 'Content-Type': 'text/plain', 'Cache-Control': 'public, max-age=86400' } });
    }

    // ── Travel advisories endpoint ──
    if (path === '/api/advisories') return handleAdvisories(request, env);


    // ── Geo IP endpoint — retourne ville+coords depuis Cloudflare sans permission ──
    if (path === '/api/geo') {
      const cf = request.cf || {};
      const city    = cf.city || '';
      const lat     = cf.latitude  ? parseFloat(cf.latitude)  : null;
      const lon     = cf.longitude ? parseFloat(cf.longitude) : null;
      const country = cf.country   || '';
      const tz      = cf.timezone  || '';
      const data    = { city, lat, lon, country, tz, approx: true };
      return new Response(JSON.stringify(data), {
        headers: {
          'Content-Type': 'application/json',
          'Access-Control-Allow-Origin': '*',
          'Cache-Control': 'no-store',
        }
      });
    }

    // ── Subscribe endpoint ──
    if (path === '/subscribe') return handleSubscribe(request, env);

    // ── Regex redirects ──
    const mFR = path.match(PATTERN_FR);
    if (mFR) return Response.redirect(`${url.origin}/${mFR[1]}-meteo-${mFR[2]}`, 301);

    const mEN = path.match(PATTERN_EN);
    if (mEN) return Response.redirect(`${url.origin}/en/${mEN[1]}-weather-${mEN[2]}`, 301);

    // Old annual root pages → /en/
    const mAnnRoot = path.match(PATTERN_ANNUAL_ROOT);
    if (mAnnRoot) return Response.redirect(`${url.origin}/en/best-time-to-visit-${mAnnRoot[1]}`, 301);

    // FR slug with English month → correct FR month
    const mFREnMonth = path.match(PATTERN_FR_EN_MONTH);
    if (mFREnMonth) return Response.redirect(`${url.origin}/${mFREnMonth[1]}-meteo-${EN_TO_FR_MONTH[mFREnMonth[2]]}`, 301);

    // /us/best-time-to-visit-X-in-MONTH → /us/X-weather-MONTH
    const mUS = path.match(PATTERN_US);
    if (mUS) return Response.redirect(`${url.origin}/us/${mUS[1]}-weather-${mUS[2]}`, 301);

    // ── Double subdirectory language prefixes (couvre ~100+ 404 GSC) ──
    // /us/us/X → /us/X  (déjà existait)
    // /en/en/X → /en/X
    // /us/en/X → /en/X  (mauvaise concaténation de préfixe)
    // /us/es/X → /es/X
    // /us/de/X → /de/X
    if (path.startsWith('/us/us/')) return Response.redirect(`${url.origin}${path.replace('/us/us/', '/us/')}`, 301);
    if (path.startsWith('/en/en/')) return Response.redirect(`${url.origin}${path.replace('/en/en/', '/en/')}`, 301);
    if (path.startsWith('/us/en/')) return Response.redirect(`${url.origin}${path.replace('/us/en/', '/en/')}`, 301);
    if (path.startsWith('/us/es/')) return Response.redirect(`${url.origin}${path.replace('/us/es/', '/es/')}`, 301);
    if (path.startsWith('/us/de/')) return Response.redirect(`${url.origin}${path.replace('/us/de/', '/de/')}`, 301);
    if (path.startsWith('/us/fr/')) return Response.redirect(`${url.origin}${path.replace('/us/fr/', '/')}`, 301);

    // ── Slugs renommés (couvre ~200+ 404 GSC sur destinations renamed) ──
    // Maps par langue car certains slugs diffèrent entre FR/EN/ES/DE
    const RENAMES_FR = {
      'la-paz-bolivie': 'la-paz',
      'val-disere': 'val-d-isere',
      'cartagena': 'cartagena-col',
      'menorque': 'minorque',
      'göteborg': 'goteborg',
      'koweït': 'koweit',
      // Variantes vers le slug FR réel (s'applique seulement aux adresses
      // introuvables : run_worker_first ne couvre que /*.html)
      'cuzco': 'cusco',
      'cusco-ville': 'cusco',
      'barcelona': 'barcelone',
      'venice': 'venise',
      'lapland': 'laponie',
    };
    const RENAMES_EN = {
      'la-paz-bolivia': 'la-paz',
      'val-disere': 'val-d-isere',
      'cartagena': 'cartagena-colombia',
      'majorca': 'mallorca',
      'shahdag': 'shahdag', // inchangé mais pour éviter match futur
    };
    const RENAMES_ES = {
      'la-paz-bolivia': 'la-paz',
      'val-disere': 'val-d-isere',
      'cartagena': 'cartagena-colombia',
    };
    const RENAMES_DE = {
      'la-paz-bolivia': 'la-paz',
      'val-disere': 'val-d-isere',
      'cartagena': 'cartagena-colombia',
    };

    // Extraire langue + slug depuis path
    // Patterns: /meilleure-periode-X(-en-M)?.html, /X-meteo-M.html (FR)
    //           /en|us/best-time-to-visit-X(-in-M)?.html, /en|us/X-weather-M.html (EN)
    //           /es/mejor-epoca-X.html, /es/X-clima-M.html (ES)
    //           /de/beste-reisezeit-X.html, /de/X-wetter-M.html (DE)
    const slugExtractRe = /^(\/(?:en|us|es|de)\/(?:best-time-to-visit-|beste-reisezeit-|mejor-epoca-)?|\/meilleure-periode-|\/)([a-zà-üß0-9-]+?)(-in-[a-z]+|-en-[a-zéûà]+|-weather-[a-z]+|-meteo-[a-zéûà]+|-wetter-[a-zä]+|-clima-[a-z]+|)(\.html)?$/i;
    const m_ren = path.match(slugExtractRe);
    if (m_ren) {
      const pathLang = path.startsWith('/en/') || path.startsWith('/us/') ? 'en'
                    : path.startsWith('/es/') ? 'es'
                    : path.startsWith('/de/') ? 'de' : 'fr';
      const renameMap = pathLang === 'en' ? RENAMES_EN
                     : pathLang === 'es' ? RENAMES_ES
                     : pathLang === 'de' ? RENAMES_DE
                     : RENAMES_FR;
      const slug = m_ren[2].toLowerCase();
      if (renameMap[slug] && renameMap[slug] !== slug) {
        const newSlug = renameMap[slug];
        const newPath = (m_ren[1] || '/') + newSlug + (m_ren[3] || '') + (m_ren[4] || '');
        return Response.redirect(`${url.origin}${newPath}`, 301);
      }
    }

    // ── Comparatifs « X ou Y » supprimés le 8/12/2026 : vers la liste des destinations ──
    // Ancienne adresse accentuée de Douchanbé (« douchanbé-… », encodée par le navigateur) vers « douchanbe-… »
    if (/^\/(?:[a-z-]*-)?douchanb%C3%A9/i.test(path)) return Response.redirect(`${url.origin}${path.replace(/douchanb%C3%A9/i, 'douchanbe')}${url.search}`, 301);
    if (/^\/[a-z0-9-]+-ou-[a-z0-9-]+-climat(\.html)?$/.test(path)) return Response.redirect(`${url.origin}/destinations`, 301);

    // ── loreto-baja supprimé : redirect vers homepage ──
    if (path.includes('loreto-baja')) return Response.redirect(`${url.origin}/`, 301);

    // Mariage/wedding pages → homepage
    if (path.includes('mariage') || path.includes('wedding')) return Response.redirect(`${url.origin}/`, 301);

    // /en/index.html → /en/app.html
    if (path === '/en/index.html') return Response.redirect(`${url.origin}/en/app`, 301);

    // Old pages renamed
    if (path === '/methodology.html') return Response.redirect(`${url.origin}/methodologie`, 301);
    if (path === '/privacy.html') return Response.redirect(`${url.origin}/confidentialite`, 301);
    if (path === '/legal.html') return Response.redirect(`${url.origin}/mentions-legales`, 301);
    if (path === '/methodik.html') return Response.redirect(`${url.origin}/de/app`, 301);
    if (path === '/ueber-uns.html') return Response.redirect(`${url.origin}/de/app`, 301);
    if (path === '/impressum.html') return Response.redirect(`${url.origin}/de/app`, 301);
    if (path === '/note_modele.html') return Response.redirect(`${url.origin}/`, 301);

    // ── Pages FAQ/Contact/Privacy dans sous-dossier langue → page racine ──
    // ex: /us/faq.html existe, mais /us/en/faq.html, /en/us/faq.html cassés
    // déjà couverts par les règles de préfixes dupliqués plus haut

    // amalfi-coast slugs → amalfi-coast EN page (not in FR)
    if (path.startsWith('/amalfi-coast-meteo-')) {
      const m = path.match(/^\/amalfi-coast-meteo-([a-z]+)\.html$/);
      if (m) { const fr = EN_TO_FR_MONTH[m[1]] || m[1]; return Response.redirect(`${url.origin}/amalfi-meteo-${fr}`, 301); }
    }

    // ── /data/monthly.json : copie publiée dans donnees/ par scripts/build_site.sh ──
    // (data/ n'est pas publié ; autrefois lu dans le dépôt public de bestdateweather)
    if (path === '/data/monthly.json') {
      const r = await env.ASSETS.fetch(new Request(new URL('/donnees/monthly.json', url), request));
      if (!r.ok) return new Response('{}', { status: 200, headers: { 'Content-Type': 'application/json', 'Cache-Control': 'public, max-age=86400' } });
      const body = await r.text();
      return new Response(body, { status: 200, headers: { 'Content-Type': 'application/json', 'Cache-Control': 'public, max-age=86400', 'Access-Control-Allow-Origin': '*' } });
    }

    // ── /data/suggestions.json : copie publiée dans donnees/ par scripts/build_site.sh ──
    // (data/ n'est pas publié ; autrefois lu dans le dépôt public de bestdateweather)
    if (path === '/data/suggestions.json') {
      const r = await env.ASSETS.fetch(new Request(new URL('/donnees/suggestions.json', url), request));
      if (!r.ok) return new Response('{}', { status: 200, headers: { 'Content-Type': 'application/json', 'Cache-Control': 'public, max-age=86400' } });
      const body = await r.text();
      return new Response(body, { status: 200, headers: { 'Content-Type': 'application/json', 'Cache-Control': 'public, max-age=86400', 'Access-Control-Allow-Origin': '*' } });
    }


    // ── Pas de redirection selon la langue supposée du visiteur ──
    // (règle d'architecture MeteoGo, 7/12/2026). L'ancienne redirection de « / »
    // par pays ou par cookie bdw_lang vers /en/app, /us/app, /es/app, /de/app est
    // supprimée : le site ne publie que le français, et Google explorant
    // depuis les États-Unis était renvoyé vers /us/app.

    // ── Force no-cache on SW cleanup script (override CF Workers Assets immutable) ──
    if (path === '/js/sw-register.js') {
      const r = await env.ASSETS.fetch(request);
      const h = new Headers(r.headers);
      h.set('Cache-Control', 'no-cache, no-store, must-revalidate');
      h.delete('ETag');
      return new Response(r.body, { status: r.status, headers: h });
    }

    // ── Static assets ──
    // Wrap the response: on 404 HTML, inject Clear-Site-Data header to purge
    // any orphaned Service Worker + cache on the client (fixes ghost pages
    // like old /en/best-time-to-visit-pogo.html served from stale SW cache).
    const resp = await env.ASSETS.fetch(request);
    if (resp.status === 404 && path.endsWith('.html')) {
      const h = new Headers(resp.headers);
      h.set('Clear-Site-Data', '"cache", "storage"');
      h.set('Cache-Control', 'no-cache, no-store, must-revalidate');
      return new Response(resp.body, { status: 404, headers: h });
    }
    return resp;
  }
}

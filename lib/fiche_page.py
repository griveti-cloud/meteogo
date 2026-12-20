"""
Fiche destination « Quand partir à X ? » à la charte MeteoGo (maquette validée le 8/12/2026).

Appelée par lib/v6_adapter.gen_annual_v6 pour le français : titre, description,
adresse canonique, données structurées et questions viennent de la fiche V6
(référencement inchangé) ; le corps de page est celui de la charte.
"""
from lib import avertissements
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

from lib import affiliates as AFF  # noqa: E402
from lib.risque_page import paragraphe as paragraphe_risque  # noqa: E402
from lib import date_engine as E  # noqa: E402
from lib.securite import niveau_destination  # noqa: E402
from lib import seuils as _S  # noqa: E402
from lib.seuils import ton as _ton  # noqa: E402
from lib.charte import (BON, avertissement_donnees, bande_carte, entete, fiche_annuelle, fiche_mois, lire, maj, photo, pied, pilier, tete, versions)  # noqa: E402
from lib.engine_render import _EMOJI, R, esc  # noqa: E402
from lib.koppen import climate_label  # noqa: E402
from lib.moteur_page import css_page  # noqa: E402
from lib.common import _ski_kwargs  # noqa: E402
from scoring import compute_hiking_score, compute_ski_score  # noqa: E402
from lib.ski_data import SKI_PROXIMITE, ski_pertinent  # noqa: E402

L = E.I18N['fr']
MOIS, MS = L['months'], L['ms']
INI = ['J', 'F', 'M', 'A', 'M', 'J', 'J', 'A', 'S', 'O', 'N', 'D']
RR = R('fr', '/meilleure-periode-{s}')


def f1(x):
    return RR.f1(x)


def ton(v):
    return _ton(v)


def plages(mois_ok):
    """Mois (indices) → suites circulaires : [(début, fin), …]."""
    if len(mois_ok) == 12:
        return [(0, 11)]
    s = set(mois_ok)
    out = []
    for m in range(12):
        if m in s and (m - 1) % 12 not in s:
            fin = m
            while (fin + 1) % 12 in s:
                fin = (fin + 1) % 12
            out.append((m, fin))
    return out


def texte_plages(pl):
    def un(a, b):
        de = 'd’' if MOIS[a][0] in 'aeiouéâ' else 'de '
        return f'en {MOIS[a]}' if a == b else f'{de}{MOIS[a]} à {MOIS[b]}'
    t = [un(a, b) for a, b in pl]
    return t[0] if len(t) == 1 else ', '.join(t[:-1]) + ' et ' + t[-1]


def hav(a, b, c, d):
    return E._hav(a, b, c, d)


def _f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def record(dest, clim, ci):
    """Notes et chiffres mensuels d'une destination (mêmes règles que lib/date_engine.build_dataset)."""
    mtn = str(dest.get('mountain', '')).strip().lower() in ('true', '1', 'yes')
    coastal = str(dest.get('coastal', '')).strip().lower() in ('true', '1', 'yes')
    slug = dest['slug_fr']
    M = {k: [None] * 12 for k in ('s', 'b', 'k', 'hk', 'tx', 'tn')}
    for i, c in enumerate(clim):
        M['s'][i] = round(_f(c['score']), 1)
        if coastal and _f(c.get('beach_score')) is not None:
            M['b'][i] = round(_f(c['beach_score']), 1)
        if mtn:
            if ski_pertinent(slug):
                M['k'][i] = round(compute_ski_score(_f(c['tmax']), _f(c['rain_pct']), _f(c['sun_h']), **_ski_kwargs(slug, month=i + 1)), 1)
            M['hk'][i] = round(compute_hiking_score(_f(c['tmax']), _f(c['rain_pct']), _f(c['sun_h']), _f(c.get('precip_mm', c.get('precip')))), 1)
        M['tx'][i], M['tn'][i] = _f(c['tmax']), _f(c['tmin'])
    return {'s': slug, 'M': M, 'm': mtn, 'la': float(dest['lat']), 'lo': float(dest['lon']),
            'rl': niveau_destination(slug, dest.get('pays', ''))[0], 'bi': int(ci.get('budget_index') or 3)}


_DS = {}


def _dataset():
    """Destinations du moteur (pour « À proximité » et « Au climat proche »), calculées une fois."""
    if 'ds' not in _DS:
        from generate_piliers import load_climate, load_country_info, load_destinations
        _DS['ds'] = E.build_dataset(load_destinations(), load_climate(), load_country_info())
    return _DS['ds']


def _ligne_secu(pays, niveau, slug=''):
    """Ligne « Sécurité » : avis britannique et canadien (le plus sévère, lib/securite.py), précisé pour la
    destination quand le Royaume-Uni ne déconseille que certaines zones du pays ; date ; fiche France Diplomatie."""
    from lib.securite import libelle, source, lien_france_diplomatie, niveau_destination, zones_pays, motif_destination
    niveau, precis = niveau_destination(slug, pays) if slug else (niveau, False)
    txt = libelle(niveau)
    if precis and niveau == 1:
        txt = 'Aucun avis défavorable pour cette destination'
    if precis and niveau == 1 and zones_pays(pays):
        txt += f'. Zones déconseillées ailleurs dans le pays : {zones_pays(pays)}'
    elif niveau == 2 and zones_pays(pays):
        txt += f' : {zones_pays(pays)}'
    elif precis and niveau >= 3:
        txt += f' : {motif_destination(slug)}'
    return (f'<div><dt>Sécurité</dt><dd>{esc(txt)}'
            f'<small class="fi-secu-src">{esc(source())} · '
            f'<a href="{lien_france_diplomatie(pays)}" rel="noopener" target="_blank">avis de France Diplomatie</a></small></dd></div>')


def reserver(dest, rec, kind):
    """Liens partenaires (vols, hébergement, activités) et temps de vol depuis Paris."""
    nom, prep = dest['nom_fr'], dest.get('prep_fr') or 'à'
    dep = L['deps'][0]
    h = E.flight_h(hav(dep[1], dep[2], rec['la'], rec['lo']))
    kiwi, gyg = AFF.kiwi_url('fr', dest, kind), AFF.gyg('fr', dest, kind)
    cartes = []
    if kiwi:
        cartes.append(f'<a href="{esc(kiwi)}" rel="sponsored nofollow noopener" target="_blank" data-clic="kiwi" data-d="{dest['slug_fr']}" data-t="{kind}"><small class="fi-lp">Lien partenaire</small><strong>Vols</strong><span>≈ {RR.fmt_h(h)} de vol direct depuis Paris</span><em>Comparer sur Kiwi.com →</em></a>')
    cartes.append(f'<a href="{esc(AFF.expedia_url("fr", dest))}" rel="sponsored nofollow noopener" target="_blank" data-clic="expedia" data-d="{dest['slug_fr']}" data-t="{kind}"><small class="fi-lp">Lien partenaire</small><strong>Hébergement</strong><span>Hôtels et locations {prep} {esc(nom)}</span><em>Voir sur Expedia →</em></a>')
    if gyg:
        cartes.append(f'<a href="{esc(gyg["url"])}" rel="sponsored nofollow noopener" target="_blank" data-clic="getyourguide" data-d="{dest['slug_fr']}" data-t="{kind}"><small class="fi-lp">Lien partenaire</small><strong>Activités</strong><span>Visites, excursions, billets</span><em>Voir sur GetYourGuide →</em></a>')
    return cartes, h


# Comptage des clics partenaires : signal envoyé au Worker (/api/clic), le lien reste direct
_CLIC = ("<script>document.querySelector('.fi-reserver').addEventListener('click',function(e){var a=e.target.closest('a[data-clic]');if(a&&navigator.sendBeacon)navigator.sendBeacon('/api/clic?p='+a.dataset.clic+'&d='+encodeURIComponent(a.dataset.d)+'&t='+a.dataset.t);});</script>")


def section_reserver(cartes):
    return f"""<section id="planifier" class="mg-section" aria-labelledby="t-reserver">
<div class="mg-conteneur">
<h2 class="mg-titre mg-penche" id="t-reserver">Préparer le voyage</h2>
<div class="fi-reserver">{''.join(cartes)}</div>
</div>
{_CLIC}
</section>"""


def bon_a_savoir(dest, clim, ci, rec, h):
    """(type de climat, blocs « Bon à savoir »)."""
    pays = dest['pays']

    def ligne(k, v):
        return f'<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>' if v else ''
    mois_c = [{'tmin': r['tmin'], 'tmax': r['tmax'], 'precip_mm': r.get('precip_mm', r.get('precip'))} for r in clim]
    climat = climate_label(mois_c, rec['la'], 'fr', bool(rec['m']))
    climat = climat[7:] if climat.lower().startswith('climat ') else climat
    chaud = max(range(12), key=lambda m: float(clim[m]['tmax']))
    frais = min(range(12), key=lambda m: float(clim[m]['tmax']))
    pluvieux = max(range(12), key=lambda m: float(clim[m]['rain_pct']))
    seas = [(m, float(clim[m]['sea_temp'])) for m in range(12) if clim[m].get('sea_temp')]
    langues = ', '.join(ci.get('languages', [])[:2])
    savoir = (f'<div class="fi-boite"><h3>{esc(pays)}</h3><dl>{ligne("Langue", langues)}{ligne("Monnaie", ci.get("currency_name", ""))}'
              f'{ligne("Conduite", "à droite" if ci.get("drive") == "right" else ("à gauche" if ci.get("drive") == "left" else ""))}</dl></div>'
              f'<div class="fi-boite"><h3>Sur place</h3><dl>{_ligne_secu(pays, rec["rl"], rec["s"])}'
              f'{ligne("Coût de la vie", _EMOJI.sub("", L["budget"][str(rec["bi"])]).strip())}{ligne("Vol depuis Paris", "≈ " + RR.fmt_h(h) + " (direct)")}</dl></div>'
              f'<div class="fi-boite"><h3>Climat</h3><dl>{ligne("Type", climat)}{ligne("Mois le plus chaud", f"{MOIS[chaud]} ({round(float(clim[chaud]["tmax"]))} °C)")}'
              f'{ligne("Mois le plus frais", f"{MOIS[frais]} ({round(float(clim[frais]["tmax"]))} °C)")}'
              f'{ligne("Mois le plus pluvieux", f"{MOIS[pluvieux]} ({round(float(clim[pluvieux]["rain_pct"]))} % de jours de pluie)")}'
              + (ligne('Mer la plus chaude', f'{MOIS[max(seas, key=lambda s: s[1])[0]]} ({round(max(s[1] for s in seas))} °C)') if seas else '')
              + '</dl></div>')
    return climat, savoir


def section_carte(nom, rec, fond='', slug=None, mi=None):
    return f"""<section class="mg-section{fond}" aria-labelledby="t-carte">
<div class="mg-conteneur">
<h2 class="mg-titre mg-penche" id="t-carte">Où se trouve {esc(nom)} ?</h2>
<div class="fi-cartes" data-dest-map="1" data-lat="{rec['la']:.4f}" data-lon="{rec['lo']:.4f}" data-macro-zoom="5" data-world-id="carte-monde" data-macro-id="carte-region">
<div id="carte-monde" class="fi-carte"></div><div id="carte-region" class="fi-carte"></div></div>
{bande_carte(nom, slug, mi) if slug else ''}
</div>
</section>"""


def lien_pays(pays):
    """Fil d'Ariane : le pays mène à sa page quand il en a une (au moins 3 destinations)."""
    from lib.pays_page import pays_avec_page, url
    return f'<a href="{url(pays)}">{esc(pays)}</a>' if pays in pays_avec_page() else esc(pays)


def page(dest, clim, ci, head, faq_items=None):
    """Page complète. dest : ligne de destinations.csv ; clim : 12 mois (climate.csv) ;
    ci : informations du pays ; head : (titre, description, canonique, données structurées, balises en plus)."""
    slug = dest['slug_fr']
    ds = _dataset()
    rec = record(dest, clim, ci)
    monthly = str(dest.get('monthly', 'True')).strip().lower() in ('true', '1', 'yes', '')
    nom, pays, prep = dest['nom_fr'], dest['pays'], dest.get('prep_fr') or 'à'
    sc = rec['M']['s']

    def lien_mois(m):
        return fiche_mois(slug, m) if monthly else fiche_annuelle(slug)

    # ── Verdict ──
    bons = [m for m in range(12) if sc[m] >= BON / 10]
    mauvais = [m for m in range(12) if sc[m] < 5]
    best = max(range(12), key=lambda m: (sc[m], -m))
    if bons:
        v1 = f'<strong>Meilleure période : {texte_plages(plages(bons))}.</strong>'
    else:
        top3 = sorted(range(12), key=lambda m: -sc[m])[:3]
        v1 = f'<strong>Pas de mois idéal. Les plus favorables : {texte_plages(plages(top3))}.</strong>'
    v2 = f'Meilleur mois : {MOIS[best]} ({f1(sc[best])}/10, {round(rec["M"]["tx"][best])} °C l’après-midi).'
    v3 = (f'À éviter : {texte_plages(plages(mauvais))}.' if mauvais else 'Aucun mois vraiment défavorable.')
    def ligne_bande(vals):
        return ''.join(f'<a href="{lien_mois(m)}" class="{ton(vals[m])}" title="{esc(maj(MOIS[m]))} : {f1(vals[m])}/10">'
                       f'{INI[m]}<small>{f1(vals[m])}</small></a>' for m in range(12))
    usages = [('s', 'Météo générale')]
    if dest.get('coastal') == 'True' and all(v is not None for v in rec['M']['b']):
        usages.append(('b', 'Plage'))
    if rec['m']:
        usages += [('k', 'Ski à proximité' if slug in SKI_PROXIMITE else 'Ski'), ('hk', 'Randonnée')]
    bande = ''
    for k, lib in usages:
        vals = rec['M'][k]
        if any(v is None for v in vals):
            continue
        tete_b = f'<p class="fi-usage">{esc(lib)}</p>' if len(usages) > 1 else ''
        bande += f'{tete_b}<div class="mg-bande fi-bande" aria-label="{esc(lib)} : note de chaque mois">{ligne_bande(vals)}</div>'
        if k != 's':
            b2 = max(range(12), key=lambda m: (vals[m], -m))
            ok = [m for m in range(12) if vals[m] >= BON / 10]
            v3 += (f' {lib} : {texte_plages(plages(ok))}.' if ok else f' {lib} : meilleur mois {MOIS[b2]} ({f1(vals[b2])}/10).')
    if rec['m']:
        # station de montagne : la réponse porte sur le ski et la randonnée, pas sur la météo générale
        parts = []
        for k, lib in (('k', 'Ski à proximité' if slug in SKI_PROXIMITE else 'Ski'), ('hk', 'Randonnée')):
            vals = rec['M'][k]
            if any(v is None for v in vals):   # pas de note de ski sans station
                continue
            ok = [m for m in range(12) if vals[m] >= 7]   # mois bons et presque bons (validé le 8/12/2026)
            if ok:
                parts.append(f'{lib} {texte_plages(plages(ok))}')
        if parts:
            v1 = '<strong>' + '. '.join(parts) + '.</strong>'
            v2 = f'Météo générale : {MOIS[best]} est le meilleur mois ({f1(sc[best])}/10, {round(rec["M"]["tx"][best])} °C l’après-midi).'
            v3 = ''
    ph = photo(slug, 900, 675)
    credits = [ph] if ph else []
    photo_html = (f'<figure class="fi-photo"><img src="{esc(ph[0])}" alt="{esc(nom)}" width="900" height="675" fetchpriority="high">'
                  f'<figcaption>Photo : {esc(ph[1])}</figcaption></figure>') if ph else ''

    # ── Mois par mois ──
    extra = [(k, lib) for k, lib in usages if k != 's' and all(v is not None for v in rec['M'][k])]

    def pastille(v):
        return f'<span class="mg-note {"" if v >= _S.BON else ("fi-moyen" if v >= _S.MOYEN else "fi-faible")}">{f1(v)}</span>'
    a_mer = any(r.get('sea_temp') for r in clim)
    lignes = ''
    for m, r in enumerate(clim):
        sea = r.get('sea_temp')
        lignes += (f'<tr class="{"fi-bon" if sc[m] >= BON / 10 and not extra else ""}"><td><a href="{lien_mois(m)}">{esc(maj(MOIS[m]))}</a></td>'
                   f'<td class="fi-n">{pastille(sc[m])}</td>' + ''.join(f'<td class="fi-n">{pastille(rec["M"][k][m])}</td>' for k, _ in extra) +
                   f'<td class="{"fi-ordi" if extra else ""}">{round(float(r["tmax"]))} °C</td><td class="fi-ordi">{round(float(r["tmin"]))} °C</td>'
                   f'<td>{round(float(r["rain_pct"]))} %</td><td class="fi-ordi">{f1(float(r["sun_h"]))} h</td>'
                   + (f'<td class="fi-ordi">{(str(round(float(sea))) + " °C") if sea else "–"}</td>' if a_mer else '') + '</tr>')

    # ── Semaine par semaine ──
    wk = ROOT / 'data' / 'weekly' / f'{slug}.json'
    semaines_html = ''
    if wk.exists():
        w = json.load(open(wk, encoding='utf-8'))['weeks']
        par_mois = {m: [] for m in range(12)}
        for x in w:
            par_mois[int(x['from'][:2]) - 1].append(x)
        grille = ''
        for m in range(12):
            grille += f'<span class="fi-m">{MS[m]}</span>'
            cases = par_mois[m]
            for x in cases:
                j = int(x['from'][3:])
                t = 'n-bon' if x['dry_weeks'] >= 8 else ('n-moyen' if x['dry_weeks'] >= 5 else 'n-faible')
                grille += (f'<span class="{t}" title="Semaine du {j} {MS[m]} : sèche {x["dry_weeks"]} années sur 10, {round(x["tmax"])} °C">'
                           f'<small>{j} {MS[m]}</small><b>{x["dry_weeks"]}/10</b></span>')
            grille += '<span></span>' * (5 - len(cases))
        sure = max(w, key=lambda x: (x['dry_weeks'], -x['rain_days']))
        expo = min(w, key=lambda x: (x['dry_weeks'], -x['rain_days']))

        def sem(x):
            a, b = x['from'].split('-'), x['to'].split('-')
            return f'du {int(a[1])} {MS[int(a[0]) - 1]} au {int(b[1])} {MS[int(b[0]) - 1]}'
        semaines_html = f"""<section class="mg-section mg-fond-gris" aria-labelledby="t-semaines">
<div class="mg-conteneur">
<h2 class="mg-titre mg-penche" id="t-semaines">Semaine par semaine</h2>
<p class="fi-cle"><b>La plus sûre : {sem(sure)}</b>, sèche {sure['dry_weeks']} années sur 10. La plus exposée à la pluie : {sem(expo)} ({expo['dry_weeks']} sur 10).</p>
<div class="fi-semaines">{grille}</div>
<p class="fi-note-tableau">Nombre d’années, de 2016 à 2025, où la semaine a compté au plus 2 jours de pluie (réanalyse ERA5).</p>
{paragraphe_risque(slug)}
</div>
</section>"""

    cartes, h = reserver(dest, rec, 'annual')
    climat, savoir = bon_a_savoir(dest, clim, ci, rec, h)
    chaud = max(range(12), key=lambda m: float(clim[m]['tmax']))
    pluvieux = max(range(12), key=lambda m: float(clim[m]['rain_pct']))

    # ── Destinations proches et au climat similaire ──
    autres = [d for d in ds if d['s'] != slug and not d.get('ch')]
    proches = sorted(autres, key=lambda d: hav(rec['la'], rec['lo'], d['la'], d['lo']))[:5]
    loin = [d for d in autres if hav(rec['la'], rec['lo'], d['la'], d['lo']) > 400 and d['M']['s'][0] is not None]
    sim = sorted(loin, key=lambda d: math.sqrt(sum((d['M']['s'][m] - sc[m]) ** 2 for m in range(12) if d['M']['s'][m] is not None)))[:5]

    def mini(d, txt):
        b = max(range(12), key=lambda m: (d['M']['s'][m] or 0, -m))
        return (f'<li><span><a href="{fiche_annuelle(d["s"])}">{esc(d["n"][0])}</a> <span>({esc(txt)})</span></span>'
                f'<span>meilleur mois : {MS[b]} · <b>{f1(d["M"]["s"][b])}</b></span></li>')
    blocs = (f'<div class="mo-bloc"><div class="mo-bloc-tete"><h3>À proximité</h3></div><ul class="mo-mini">'
             + ''.join(mini(d, f'{round(hav(rec["la"], rec["lo"], d["la"], d["lo"]))} km') for d in proches) + '</ul></div>'
             f'<div class="mo-bloc"><div class="mo-bloc-tete"><h3>Au climat proche</h3></div><ul class="mo-mini">'
             + ''.join(mini(d, d['p'][0]) for d in sim) + '</ul></div>'
             f'<div class="mo-bloc"><div class="mo-bloc-tete"><h3>Classements</h3></div><ul class="mo-mini">'
             + ''.join(f'<li><span><a href="{pilier(m)}">Où partir en {MOIS[m]} ?</a></span><span></span></li>' for m in sorted(set([best, (best + 6) % 12])))
             + '<li><span><a href="/meilleures-destinations-meteo">Où partir toute l’année ?</a></span><span></span></li>'
             + '<li><span><a href="/destinations">Toutes les destinations</a></span><span></span></li></ul></div>')

    # ── Questions ──
    hiver = [11, 0, 1]
    moy_h = sum(sc[m] for m in hiver) / 3
    faq = [
        (f'Quelle est la meilleure période pour partir {prep} {nom} ?',
         f'{v1.replace("<strong>", "").replace("</strong>", "")} {v2}'),
        (f'Quel est le mois le plus chaud {prep} {nom} ?',
         f'{maj(MOIS[chaud])}, avec {round(float(clim[chaud]["tmax"]))} °C l’après-midi et {round(float(clim[chaud]["tmin"]))} °C la nuit en moyenne.'),
        (f'Quel est le mois le plus pluvieux {prep} {nom} ?',
         f'{maj(MOIS[pluvieux])} : il pleut environ {round(float(clim[pluvieux]["rain_pct"]))} % des jours.'),
        (f'Fait-il beau {prep} {nom} en hiver ?',
         f'De décembre à février, la note moyenne est de {f1(moy_h)}/10, avec {round(sum(float(clim[m]["tmax"]) for m in hiver) / 3)} °C l’après-midi.'),
    ]
    faq_html = ''.join(f'<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in faq)
    if faq_items:   # questions de la fiche V6 (gabarits du site, HTML de confiance), identiques aux données structurées
        faq_html = ''.join(f'<details><summary>{x["q"]}</summary><p>{x["a"]}</p></details>' for x in faq_items)

    corps = f"""<body>
<div class="mg-haut">
<div class="mg-conteneur">
{entete(0, 'destinations')}
<main id="contenu">
<p class="fi-fil"><a href="/destinations">Destinations</a> › {lien_pays(pays)}</p>
<div class="fi-hero">
<div>
<h1 class="mg-titre mg-penche fi-titre">Quand partir {prep} {esc(nom)} ?</h1>
<p class="fi-lieu">{esc(pays)} · climat {esc(climat.lower())}</p>
<div class="fi-verdict"><p>{v1}</p><p>{v2} {v3}</p>{avertissements.annee(slug)}
{bande}
<div class="fi-legende"><span><i class="n-bon"></i>bon mois (7,6 et plus)</span><span><i class="n-moyen"></i>moyen</span><span><i class="n-faible"></i>défavorable</span><span>Touchez un mois pour sa fiche détaillée</span></div>
</div>
</div>
{photo_html}
</div>
</main>
</div>
</div>

<section class="mg-section" aria-labelledby="t-mois">
<div class="mg-conteneur">
<h2 class="mg-titre mg-penche" id="t-mois">Mois par mois</h2>
<div class="fi-tableau-cadre"><table class="fi-tableau">
<thead><tr><th>Mois</th><th class="fi-n">{"Météo générale" if extra else "Note"}</th>{"".join(f'<th class="fi-n">{lib}</th>' for _, lib in extra)}<th class="{'fi-ordi' if extra else ''}">Après-midi</th><th class="fi-ordi">Nuit</th><th>Jours de pluie</th><th class="fi-ordi">Soleil par jour</th>{'<th class="fi-ordi">Mer</th>' if a_mer else ''}</tr></thead>
<tbody>{lignes}</tbody></table></div>
<p class="fi-note-tableau">Moyennes 2016 à 2025 (réanalyse ERA5, jours de pluie recalés sur les stations météo). Note MeteoGo sur 10 : confort, pluie et soleil du mois.</p>{avertissement_donnees(slug)}
</div>
</section>

{semaines_html}

{section_reserver(cartes)}

<section class="mg-section mg-fond-gris" aria-labelledby="t-savoir">
<div class="mg-conteneur">
<h2 class="mg-titre mg-penche" id="t-savoir">Bon à savoir</h2>
<div class="fi-savoir">{savoir}</div>
</div>
</section>

{section_carte(nom, rec, slug=slug)}

<section class="mg-section mg-fond-gris" aria-labelledby="t-autres">
<div class="mg-conteneur">
<h2 class="mg-titre mg-penche" id="t-autres">Autres idées</h2>
<div class="mo-blocs">{blocs}</div>
</div>
</section>

<section class="mg-section" aria-labelledby="t-faq">
<div class="mg-conteneur">
<h2 class="mg-titre mg-penche" id="t-faq">Questions fréquentes</h2>
<div class="fi-faq">{faq_html}</div>
</div>
</section>
{pied(credits)}
<script src="/js/dest-map.js?v={versions()['destmap']}" defer></script>
</body>
</html>"""
    titre, desc, canonical, jsonld, extra_head = head
    return tete(titre, desc, canonical, titre, jsonld, css_page() + '\n' + lire(ROOT / 'templates' / 'fiche' / 'fiche.css'),
                extra_head) + corps

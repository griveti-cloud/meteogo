"""
Fiche mensuelle « X en [mois] : partir ou pas ? » à la charte MeteoGo (8/12/2026).

Appelée par lib/v6_adapter.gen_monthly_v6 pour le français : titre, description,
adresse canonique, données structurées et questions viennent de la fiche V6 ;
le corps de page reprend les blocs de la fiche annuelle (lib/fiche_page.py).
"""
import json
import math

from lib import date_engine as E
from lib import seuils as _S  # noqa: E402
from lib.charte import BON, avertissement_donnees, entete, fiche_annuelle, fiche_mois, lire, maj, photo, pied, pilier, tete, versions
from lib.engine_render import esc
from lib.explication_m4 import facteurs_mois as facteurs_m4
from lib.ski_data import SKI_PROXIMITE
from lib.risque_page import paragraphe as paragraphe_risque
from lib import avertissements
from lib.fiche_page import (INI, MOIS, MS, ROOT, _dataset, _f, bon_a_savoir, f1, hav, record, reserver,
                            section_carte, section_reserver, ton)
from lib.moteur_page import css_page

_TOP = {}
USAGES = {'s': 'Météo générale', 'b': 'Plage', 'k': 'Ski', 'hk': 'Randonnée'}


def verdict(v):
    if v >= _S.EXCELLENT:
        return 'Excellent mois'
    if v >= _S.BON:
        return 'Très bon mois'
    if v >= _S.CORRECT:
        return 'Mois correct'
    if v >= _S.MOYEN:
        return 'Mois moyen'
    return 'Mois défavorable'


def rang_txt(vals, mi):
    r = 1 + sum(1 for m in range(12) if vals[m] > vals[mi])
    if r == 1:
        return 'le meilleur mois de l’année'
    if r == 12:
        return 'le moins bon mois de l’année'
    return f'le {r}e meilleur mois sur 12'


def duree_jour(lat, mi):
    """Durée du jour au 15 du mois (heures), formule astronomique simple."""
    n = [15, 46, 74, 105, 135, 166, 196, 227, 258, 288, 319, 349][mi]
    decl = math.radians(23.44) * math.sin(2 * math.pi * (284 + n) / 365)
    x = -math.tan(math.radians(lat)) * math.tan(decl)
    if x <= -1:
        return 24.0
    if x >= 1:
        return 0.0
    return 24 / math.pi * math.acos(x)


def uv_txt(uv):
    return 'extrême' if uv >= 11 else ('très fort' if uv >= 8 else ('fort' if uv >= 6 else ('modéré' if uv >= 3 else 'faible')))


def humid_txt(dew):
    return 'étouffante' if dew >= 22 else ('humide' if dew >= 18 else ('agréable' if dew >= 13 else 'sèche'))


def air_txt(aqi):
    return 'bonne' if aqi <= 50 else ('moyenne' if aqi <= 100 else 'médiocre')


def note_principale(dest, clim, mi, ci):
    """Note affichée en tête de la fiche (ski ou randonnée pour la montagne, sinon météo générale)."""
    rec = record(dest, clim, ci)
    if not rec['m']:
        return rec['M']['s'][mi]
    return max(rec['M']['k'][mi], rec['M']['hk'][mi])


def neige_possible(dest, clim, mi, ci):
    """Station de montagne, ou après-midi à 3 °C ou moins : une partie des précipitations tombe en neige."""
    return bool(record(dest, clim, ci)['m']) or (_f(clim[mi]['tmax']) or 99) <= 3


def libelle_note(dest, clim, mi, ci):
    """(note, libellé) : « note ski » ou « note rando » quand la note affichée n'est pas la note générale."""
    rec = record(dest, clim, ci)
    if not rec['m']:
        return rec['M']['s'][mi], 'note'
    k, hk = rec['M']['k'][mi], rec['M']['hk'][mi]
    if k is not None and (hk is None or k >= hk):
        return k, 'note ski'
    return hk, 'note rando'


def lien_pays(pays):
    """Fil d'Ariane : le pays mène à sa page quand il en a une (au moins 3 destinations)."""
    from lib.pays_page import pays_avec_page, url
    return f'<a href="{url(pays)}">{esc(pays)}</a>' if pays in pays_avec_page() else esc(pays)


def page(dest, clim, mi, ci, head, faq_items=None):
    slug = dest['slug_fr']
    rec = record(dest, clim, ci)
    nom, pays, prep = dest['nom_fr'], dest['pays'], dest.get('prep_fr') or 'à'
    c = clim[mi]
    m_nom = MOIS[mi]
    usages = [k for k in ('s', 'b', 'k', 'hk') if all(v is not None for v in rec['M'][k])]
    principal = max((k for k in usages if k in ('k', 'hk')), key=lambda k: rec['M'][k][mi]) if rec['m'] else 's'
    vals = rec['M'][principal]
    note = vals[mi]
    pour = '' if principal == 's' else f' pour {"le ski" if principal == "k" else "la randonnée"}'

    # ── Haut de page ──
    prec, suiv = (mi + 11) % 12, (mi + 1) % 12
    usages_nom = {**USAGES, 'k': 'Ski à proximité'} if slug in SKI_PROXIMITE else USAGES
    nom_ski = 'Note de ski à proximité' if slug in SKI_PROXIMITE else 'Note de ski'
    autres_notes = ''.join(f'<span>{esc(usages_nom[k])} : <b>{f1(rec["M"][k][mi])}</b></span>' for k in usages if k != principal)
    tx, tn, pluie, soleil = round(_f(c['tmax'])), round(_f(c['tmin'])), round(_f(c['rain_pct'])), _f(c['sun_h'])
    jours = round(_f(c['rain_pct']) / 100 * [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][mi])
    mer = _f(c.get('sea_temp'))
    # Par temps froid, une partie des précipitations tombe en neige
    neige = bool(rec['m']) or tx <= 3
    precip = 'de jours de précipitations' if neige else 'de jours de pluie'
    puces = (f'<span><b>{tx} °C</b> l’après-midi</span><span><b>{tn} °C</b> la nuit</span>'
             f'<span><b>{pluie} %</b> {precip}</span><span><b>{f1(soleil)} h</b> de soleil</span>'
             + (f'<span>mer à <b>{round(mer)} °C</b></span>' if mer else ''))
    # Ce qui retient la note générale (MeteoScore M4), facteur par facteur (lib/explication_m4.py)
    pourquoi = ''
    if principal == 's':
        fs = facteurs_m4(slug, mi)
        pourquoi = ('<p class="fm-pourquoi"><b>Ce qui retient la note :</b> '
                    + ' ; '.join(f'{esc(lib)} <span>({cond} : {f1(n)})</span>' for _, lib, n, _, cond in fs)
                    + '. <a href="/methodologie">Comment la note est calculée</a></p>') if fs else \
                   '<p class="fm-pourquoi"><b>Rien ne retient vraiment la note ce mois-ci.</b></p>'
    bande = ''.join(f'<a href="{fiche_mois(slug, m)}" class="{ton(vals[m])}"' + (' aria-current="page"' if m == mi else '')
                    + f' title="{esc(maj(MOIS[m]))} : {f1(vals[m])}/10">{INI[m]}<small>{f1(vals[m])}</small></a>' for m in range(12))
    meilleurs = sorted(sorted(range(12), key=lambda m: (-vals[m], m))[:3])   # 3 meilleurs, dans l'ordre de l'année
    conseil = ('' if mi in meilleurs or note >= BON / 10 else
               f' Mieux vaut viser {", ".join(MOIS[m] for m in meilleurs[:-1])} ou {MOIS[meilleurs[-1]]}.')
    # Vue « plage » (audit Excellence, UX1) : quand le visiteur arrive d'une recherche plage (?envie=plage),
    # la note de plage passe devant la note générale ; le lien de chaque mois garde l'envie choisie.
    vue_plage = ''
    if principal == 's' and 'b' in usages:
        vb = rec['M']['b']
        bande_b = ''.join(f'<a href="{fiche_mois(slug, m)}?envie=plage" class="{ton(vb[m])}"' + (' aria-current="page"' if m == mi else '')
                          + f' title="{esc(maj(MOIS[m]))} : {f1(vb[m])}/10">{INI[m]}<small>{f1(vb[m])}</small></a>' for m in range(12))
        vue_plage = (f'<div data-usage="b" hidden>'
                     f'<div class="fm-tete"><span class="mg-note fm-note">{f1(vb[mi])}<span class="mg-sur10">/10</span></span>'
                     f'<p><strong>{verdict(vb[mi])} pour la plage.</strong> {maj(m_nom)} est {rang_txt(vb, mi)} pour la plage.</p></div>'
                     f'<p class="fm-autres"><span>Note plage, vous venez d’une recherche plage</span>'
                     f'<span>Météo générale : <b>{f1(note)}</b></span></p>'
                     f'<p class="fm-puces">{puces}</p>'
                     f'<p class="fm-bande-titre">Note plage, mois par mois</p><div class="mg-bande fi-bande" aria-label="Note plage de chaque mois">{bande_b}</div></div>'
                     '<script>(function(){try{if(new URLSearchParams(location.search).get("envie")!=="plage")return;'
                     'var s=document.querySelector("[data-usage=s]"),b=document.querySelector("[data-usage=b]");if(!s||!b)return;'
                     's.hidden=true;b.hidden=false;document.querySelectorAll(".fm-nav a").forEach(function(a){a.href+="?envie=plage";});}catch(e){}})();</script>')
    ph = photo(slug, 900, 675)
    credits = [ph] if ph else []
    photo_html = (f'<figure class="fi-photo"><img src="{esc(ph[0])}" alt="{esc(nom)}" width="900" height="675" fetchpriority="high">'
                  f'<figcaption>Photo : {esc(ph[1])}</figcaption></figure>') if ph else ''

    # ── En détail ──
    cp = clim[prec]
    dt_, dp_, ds_ = _f(c['tmax']) - _f(cp['tmax']), _f(c['rain_pct']) - _f(cp['rain_pct']), _f(c['sun_h']) - _f(cp['sun_h'])

    def signe(x, u, dec=False):
        v = f1(abs(x)) if dec else str(round(abs(x)))
        return ('+' if x > 0 else ('−' if x < 0 else '±')) + v + u
    compare = (f'Par rapport à {MOIS[prec]} : {signe(dt_, " °C")} l’après-midi, {signe(dp_, " point" if round(abs(dp_)) <= 1 else " points")} de jours de pluie, '
               f'{signe(ds_, " h", True)} de soleil par jour.')
    chiffres = [('Après-midi', f'{tx} °C', 'moyenne des maximales'), ('Nuit', f'{tn} °C', 'moyenne des minimales'),
                ('Précipitations' if neige else 'Pluie', f'≈ {jours} j sur {[31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][mi]}', f'{pluie} % des jours'),
                ('Soleil', f'{f1(soleil)} h par jour', f'jour de {f1(duree_jour(rec["la"], mi))} h')]
    if mer:
        chiffres.append(('Mer', f'{round(mer)} °C', 'température de surface'))
    if _f(c.get('uv_index')):
        chiffres.append(('Indice UV', f1(_f(c['uv_index'])), uv_txt(_f(c['uv_index']))))
    if _f(c.get('dew_point')) is not None:
        chiffres.append(('Humidité', humid_txt(_f(c['dew_point'])), f'point de rosée {round(_f(c["dew_point"]))} °C'))
    if _f(c.get('aqi')):
        chiffres.append(('Qualité de l’air', air_txt(_f(c['aqi'])), f'indice {round(_f(c["aqi"]))}'))
    chiffres_html = ''.join(f'<div><span>{esc(k)}</span><strong>{esc(v)}</strong><small>{esc(s)}</small></div>' for k, v, s in chiffres)

    # ── Semaines du mois ──
    semaines_html = ''
    wk = ROOT / 'data' / 'weekly' / f'{slug}.json'
    if wk.exists():
        w = [x for x in json.load(open(wk, encoding='utf-8'))['weeks'] if int(x['from'][:2]) - 1 == mi]
        if w:
            cases = ''.join(
                f'<div class="{"n-bon" if x["dry_weeks"] >= 8 else ("n-moyen" if x["dry_weeks"] >= 5 else "n-faible")}">'
                f'<span>du {int(x["from"][3:])}{"" if x["from"][:2] == x["to"][:2] else " " + MS[int(x["from"][:2]) - 1]} au {int(x["to"][3:])} {MS[int(x["to"][:2]) - 1]}</span>'
                f'<strong>{x["dry_weeks"]}/10</strong><small>années sèches · {round(x["tmax"])} °C</small></div>' for x in w)
            semaines_html = f"""<section class="mg-section mg-fond-gris" aria-labelledby="t-semaines">
<div class="mg-conteneur">
<h2 class="mg-titre mg-penche" id="t-semaines">Semaine par semaine</h2>
<p class="fi-cle">Nombre d’années, de 2016 à 2025, où la semaine a compté au plus 2 jours de pluie.</p>
<div class="fm-semaines">{cases}</div>
{paragraphe_risque(slug, mi)}
</div>
</section>"""

    # ── Ailleurs ce mois-ci ──
    ds = _dataset()
    autres = [d for d in ds if d['s'] != slug and not d.get('ch') and d['M']['s'][mi] is not None]
    proches = sorted(autres, key=lambda d: hav(rec['la'], rec['lo'], d['la'], d['lo']))[:5]
    if mi not in _TOP:
        _TOP[mi] = E.compute_view(ds, E.default_state(mi, 'fr'), 'fr')['rows'][:5]
    top = _TOP[mi]

    def mini(d, txt, v):
        return (f'<li><span><a href="{fiche_mois(d["s"], mi)}">{esc(d["n"][0])}</a> <span>({esc(txt)})</span></span>'
                f'<span><b>{f1(v)}</b></span></li>')
    blocs = (f'<div class="mo-bloc"><div class="mo-bloc-tete"><h3>À proximité</h3></div><ul class="mo-mini">'
             + ''.join(mini(d, f'{round(hav(rec["la"], rec["lo"], d["la"], d["lo"]))} km', d['M']['s'][mi]) for d in proches) + '</ul></div>'
             f'<div class="mo-bloc"><div class="mo-bloc-tete"><h3>Les meilleures en {m_nom}</h3><a href="{pilier(mi)}">Tout voir</a></div><ul class="mo-mini">'
             + ''.join(mini(x['d'], x['d']['p'][0], x['score']) for x in top) + '</ul></div>'
             f'<div class="mo-bloc"><div class="mo-bloc-tete"><h3>{esc(nom)}, les autres mois</h3></div><ul class="mo-mini">'
             f'<li><span><a href="{fiche_annuelle(slug)}">Quand partir {prep} {esc(nom)} ?</a></span><span></span></li>'
             f'<li><span><a href="{fiche_mois(slug, prec)}">{esc(maj(MOIS[prec]))}</a></span><span><b>{f1(vals[prec])}</b></span></li>'
             f'<li><span><a href="{fiche_mois(slug, suiv)}">{esc(maj(MOIS[suiv]))}</a></span><span><b>{f1(vals[suiv])}</b></span></li>'
             f'<li><span><a href="{pilier(mi)}">Où partir en {m_nom} ?</a></span><span></span></li></ul></div>')

    cartes, h = reserver(dest, rec, 'monthly')
    _, savoir = bon_a_savoir(dest, clim, ci, rec, h)
    faq_html = ''.join(f'<details><summary>{x["q"]}</summary><p>{x["a"]}</p></details>' for x in (faq_items or []))

    corps = f"""<body>
<div class="mg-haut">
<div class="mg-conteneur">
{entete(mi, 'destinations')}
<main id="contenu">
<p class="fi-fil"><a href="/destinations">Destinations</a> › {lien_pays(pays)} › <a href="{fiche_annuelle(slug)}">{esc(nom)}</a></p>
<div class="fi-hero">
<div>
<h1 class="mg-titre mg-penche fi-titre">{esc(nom)} en {m_nom} : partir ou pas ?</h1>
<nav class="fm-nav" aria-label="Mois voisins"><a href="{fiche_mois(slug, prec)}">‹ {esc(maj(MOIS[prec]))}</a><a href="{fiche_mois(slug, suiv)}">{esc(maj(MOIS[suiv]))} ›</a></nav>
{avertissements.mois(slug, mi)}<div class="fi-verdict">
<div data-usage="s">
<div class="fm-tete"><span class="mg-note fm-note">{f1(note)}<span class="mg-sur10">/10</span></span>
<p><strong>{verdict(note)}{pour}.</strong> {maj(m_nom)} est {rang_txt(vals, mi)}{pour}.{conseil}</p></div>
{f'<p class="fm-autres">{autres_notes}</p>' if autres_notes else ''}
<p class="fm-puces">{puces}</p>
{pourquoi}
{('<p class="fm-bande-titre">' + (nom_ski if principal == 'k' else 'Note de randonnée') + ', mois par mois</p>') if principal != 's' else ''}<div class="mg-bande fi-bande" aria-label="{'Note de chaque mois' if principal == 's' else (nom_ski if principal == 'k' else 'Note de randonnée') + ' de chaque mois'}">{bande}</div>
</div>
{vue_plage}
<p class="fm-periode">Statistiques des années 2016 à 2025, pas une prévision : chaque année diffère de la moyenne.</p>
</div>
</div>
{photo_html}
</div>
</main>
</div>
</div>

<section class="mg-section" aria-labelledby="t-detail">
<div class="mg-conteneur">
<h2 class="mg-titre mg-penche" id="t-detail">{maj(m_nom)} en détail</h2>
<p class="fi-cle">{esc(compare)}</p>
<div class="fm-chiffres">{chiffres_html}</div>
<p class="fi-note-tableau">Moyennes 2016 à 2025 (réanalyse ERA5, jours de pluie recalés sur les stations météo).</p>{avertissement_donnees(slug)}
</div>
</section>

{semaines_html}

{section_reserver(cartes)}

<section class="mg-section mg-fond-gris" aria-labelledby="t-autres">
<div class="mg-conteneur">
<h2 class="mg-titre mg-penche" id="t-autres">Ailleurs en {m_nom}</h2>
<div class="mo-blocs">{blocs}</div>
</div>
</section>

<section class="mg-section" aria-labelledby="t-savoir">
<div class="mg-conteneur">
<h2 class="mg-titre mg-penche" id="t-savoir">Bon à savoir</h2>
<div class="fi-savoir">{savoir}</div>
</div>
</section>

{section_carte(nom, rec, ' mg-fond-gris', slug=slug, mi=mi)}

{f'''<section class="mg-section" aria-labelledby="t-faq">
<div class="mg-conteneur">
<h2 class="mg-titre mg-penche" id="t-faq">Questions fréquentes</h2>
<div class="fi-faq">{faq_html}</div>
</div>
</section>''' if faq_html else ''}
{pied(credits)}
<script src="/js/dest-map.js?v={versions()['destmap']}" defer></script>
</body>
</html>"""
    titre, desc, canonical, jsonld, extra_head = head
    return tete(titre, desc, canonical, titre, jsonld, css_page() + '\n' + lire(ROOT / 'templates' / 'fiche' / 'fiche.css'),
                extra_head) + corps

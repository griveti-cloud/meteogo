"""Maquette de la page « Où partir en [mois] » à la charte MeteoGo (8/12/2026).

Page statique avec les vraies données du moteur (lib/date_engine), publiée
seulement sur le site de test (deploy-staging.yml), en /maquettes/ : elle sert
à valider la refonte avant de modifier le générateur et js/date-engine.js.
Les réglages (menus, filtres, tri) sont affichés mais ne recalculent rien.

    python3 scripts/maquette_moteur.py            # janvier
    python3 scripts/maquette_moteur.py --mois 2   # février (vacances par zones)
"""
import re
import argparse
import html
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from generate_piliers import load_climate, load_country_info, load_destinations  # noqa: E402
from lib import date_engine as E  # noqa: E402
from lib.charte import (dixiemes, ecrire_css, entete, fiche_mois, lire, maj, note, note10, photo, pied,  # noqa: E402
                        pilier, tete)
from lib.engine_render import R, fmt  # noqa: E402
from lib.sites import url as s_url  # noqa: E402

esc = html.escape
L = E.I18N['fr']
T = L['t']
RR = R('fr', '/meilleure-periode-{s}')
CHEVRON = ('<svg viewBox="0 0 24 24" fill="none" stroke="#011A48" stroke-width="3" stroke-linecap="round" '
           'aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>')
ENVIES = [('gen', 'le soleil'), ('plage', 'la plage'), ('rando', 'la randonnée'), ('ski', 'le ski')]
EUROS = {1: '€', 2: '€€', 3: '€€€', 4: '€€€€', 5: '€€€€€'}


def options(paires, choisi=None):
    return ''.join(f'<option value="{esc(str(v))}"' + (' selected' if str(v) == str(choisi) else '') + f'>{esc(l)}</option>'
                   for v, l in paires)


def pluie(x, w):
    if x['uc'] == 'ski':
        return esc(fmt(T['ski_line'], s=RR.f1(x['sun']), tn=RR.t0(x['tmin'])))
    if x['daily']:
        cases = ''.join(f'<i class="{"a-sec" if s["rd"] <= w["limit"] else ("a-moyen" if s["rd"] <= 2 * w["limit"] else "a-humide")}" '
                        f'title="{s["y"]} : {s["rd"]} j de pluie"></i>' for s in x['seasons'])
        return f'Presque sec <b>{x["dry"]} ans sur {x["ns"]}</b> <span class="mo-annees" aria-hidden="true">{cases}</span>'
    if x['mean'] < 0.5:
        return f'<b>Moins d’un jour</b> de pluie sur {w["n"]}'
    return f'<b>≈ {RR.f1(x["mean"])} j</b> de pluie sur {w["n"]}'


def ligne(x, i, w, mi, credits):
    d = x['d']
    ph = photo(d['s'], 160, 160)
    img = f'<img class="mo-img" src="{esc(ph[0])}" alt="" width="72" height="72" loading="lazy" decoding="async">' if ph else f'<span class="mo-img mo-sans" aria-hidden="true">{esc(d["n"][0][:1])}</span>'
    if ph:
        credits.append(ph)
    temp = (f'<b>{RR.t0(x["tmin"])} / {RR.t0(x["tmax"])} °C</b>' if x['uc'] == 'ski' else f'<b>{RR.t0(x["tmax"])} °C</b> max.')
    mer = f' · mer {RR.t0(x["sea"])} °C' if (x['sea'] is not None and x['uc'] != 'ski') else ''
    alerte = ' · <span class="mo-alerte">Vigilance renforcée</span>' if x['rl'] >= 2 else ''
    bi = max(1, min(5, d['bi']))
    return (f'<li class="mo-ligne"><a class="mo-lien" href="{fiche_mois(d["s"], mi)}">'
            f'<span class="mo-rang">{i + 1}</span>{img}'
            f'<span class="mo-nom"><strong>{esc(d["n"][0])}</strong><span>{esc(d["p"][0])} · ≈ {esc(RR.fmt_h(x["h"]))} de vol</span></span>'
            f'<span class="mo-infos"><span>{temp}{mer}</span><span>{pluie(x, w)}</span>'
            f'<span title="Coût de la vie sur place : {esc(L["budget"][str(bi)][2:])}">{EUROS[bi]}{alerte}</span></span>'
            f'<span class="mg-note">{note10(dixiemes(x["score"]))}</span></a></li>')


def propre(t):
    # maquette : pas d'emoji ni de « ,0 » dans les faits (à reporter dans engine_render et date-engine.js)
    t = re.sub(r'[\U0001F300-\U0001FAFF\u2600-\u27BF]\ufe0f?\s*', '', t)
    return re.sub(r'(\d),0 °C', r'\1 °C', t)


def mini(x, pays=False):
    p = f' <span>({esc(x["d"]["p"][0])})</span>' if pays else ''
    t = f'{RR.t0(x["tmin"])}/{RR.t0(x["tmax"])} °C' if x['uc'] == 'ski' else f'{RR.t0(x["tmax"])} °C · {RR.r0(x["share"] * 100)} % pluie'
    return (f'<li><span><a href="{fiche_mois(x["d"]["s"], MI)}">{esc(x["d"]["n"][0])}</a>{p}</span>'
            f'<span>{t} · <b>{note(dixiemes(x["score"]))}</b></span></li>')


def main():
    global MI
    ap = argparse.ArgumentParser()
    ap.add_argument('--mois', type=int, default=1, choices=range(1, 13))
    mi = ap.parse_args().mois - 1
    MI = mi
    ds = E.build_dataset(load_destinations(), load_climate(), load_country_info())
    st = E.default_state(mi, 'fr')
    v = E.compute_view(ds, st, 'fr')
    w, rows = v['w'], v['rows']
    credits = []
    ecrire_css()

    def carte(f):
        return (f'<a class="mo-fait{" alerte" if f["cls"] == "warn" else ""}" href="{fiche_mois(f["x"]["d"]["s"], mi)}">'
                f'<span class="mo-fait-cle">{esc(T[f["k"]])}</span><span class="mo-fait-nom">{esc(f["x"]["d"]["n"][0])}</span>'
                f'<span class="mo-fait-txt">{esc(propre(RR.fact_text(f, w, st)))}</span></a>')
    # « À retenir » descend sous le classement (choix de Gilles, 8/12/2026) ; le piège de dates passe dans « À éviter »
    faits = ''.join(carte(f) for f in v['facts'] if f['cls'] != 'warn')
    piege = ''.join(carte(f) for f in v['facts'] if f['cls'] == 'warn')
    liste = ''.join(ligne(x, i, w, mi, credits) for i, x in enumerate(rows[:25]))
    envies = ''
    for k, titre in (('plage', 'Plage et baignade'), ('rando', 'Nature et randonnée'), ('ski', 'Ski et neige')):
        envies += (f'<div class="mo-bloc"><div class="mo-bloc-tete"><h3>{titre}</h3><a href="?envie={k}">Tout voir</a></div>'
                   f'<ul class="mo-mini">{"".join(mini(x) for x in v["projects"][k])}</ul></div>')
    regions = ''.join(f'<div class="mo-bloc"><div class="mo-bloc-tete"><h3>{esc(L["regions"][k])}</h3><a href="?region={k}">Voir</a></div>'
                      f'<ul class="mo-mini">{"".join(mini(x) for x in v["regions"][k])}</ul></div>'
                      for k in L['regions'] if k in v['regions'])
    eviter = ''.join(mini(x, True) for x in v['avoid'])
    mois_liens = ''
    for i in range(12):
        top = E.compute_view(ds, E.default_state(i, 'fr'), 'fr')['rows'][0]
        mois_liens += (f'<a href="{pilier(i)}"{" aria-current=page" if i == mi else ""}><div class="mg-mois-nom">{esc(maj(L["months"][i]))}</div>'
                       f'<div class="mg-mois-dest">{esc(top["d"]["n"][0])}, {esc(top["d"]["p"][0])}</div>'
                       f'<div class="mg-mois-note">{note(dixiemes(top["score"]))}/10</div></a>')
    m = L['months'][mi]
    quand = fmt(T['when'], a=RR.long_date(st['from']), b=RR.long_date(st['to']), n=w['n'])
    import datetime as dt
    d1, d2 = dt.date.fromisoformat(st['from']), dt.date.fromisoformat(st['to'])
    dates_court = f"{RR.day_num(d1.day)} au {RR.day_num(d2.day)} {L['months'][d2.month - 1]} {d2.year}" if d1.month == d2.month else f"{RR.long_date(st['from'])} au {RR.long_date(st['to'])}"
    mois_choix = ''.join(f'<option value="{pilier(i)}"' + (' selected' if i == mi else '') + f'>{esc(L["months"][i])}</option>' for i in range(12))
    mois_nav = ''.join(f'<a href="{pilier(i)}"' + (' aria-current="page"' if i == mi else '') + f'>{esc(L["ms"][i])}</a>' for i in range(12))
    vac = [('', 'Tout le mois')] + [(h['id'], h['chip']) for h in L['holidays'].get(str(mi), [])]
    # règles de la phrase de l'accueil réutilisées (menus .mg-choix) et des liens mois par mois
    acc = lire(ROOT / 'templates' / 'accueil' / 'accueil.css')
    reprises = [l for l in acc.split('\n') if l.startswith(('.mg-choix', '.mg-mois-liens', '.mg-mois-nom', '.mg-mois-dest', '.mg-mois-note'))
                or l.startswith((' .mg-mois-liens', ' .mg-mois-nom', ' .mg-mois-dest', ' .mg-mois-note'))]
    css_page = lire(ROOT / 'templates' / 'moteur' / 'moteur.css') + '\n' + '\n'.join(l for l in reprises if not l.startswith(' ')) \
        + '\n@media (min-width:720px){\n' + '\n'.join(l for l in reprises if l.startswith(' ')) + '\n}'
    corps = f"""<body>
<div class="mg-haut">
<div class="mg-conteneur">
{entete(mi, 'ou-partir')}
<main id="contenu">
<h1 class="mg-titre mg-penche mo-titre">Où partir en {m} ?</h1>
<form class="mo-outil" action="" method="get">
<p class="mo-phrase mg-penche">Pour <span class="mg-choix"><select name="envie" aria-label="Envie">{options(ENVIES, 'gen')}</select>{CHEVRON}</span>, en <span class="mg-choix"><select aria-label="Mois" onchange="location.href=this.value">{mois_choix}</select>{CHEVRON}</span>, depuis <span class="mg-choix"><select name="depart" aria-label="Ville de départ">{options([(i, d[0]) for i, d in enumerate(L['deps'])], 0)}</select>{CHEVRON}</span>, <span class="mg-choix"><select name="region" aria-label="Région">{options([('', 'monde entier')] + [(k, x) for k, x in L['regions'].items()])}</select>{CHEVRON}</span>.</p>
<div class="mo-reglages">
<details><summary>Du {dates_court}</summary><div class="mo-panneau">
<label>Du<input type="date" value="{st['from']}"></label><label>Au<input type="date" value="{st['to']}"></label>
<label>Raccourci<select>{options(vac)}</select></label></div></details>
<details><summary>Filtres</summary><div class="mo-panneau">
<label>Temps de vol<select>{options([('', 'Indifférent'), (3, 'Moins de 3 h'), (4, 'Moins de 4 h'), (6, 'Moins de 6 h'), (9, 'Moins de 9 h')])}</select></label>
<label>Chaleur l’après-midi<select>{options([('', 'Peu importe'), (16, '16 °C et plus'), (20, '20 °C et plus'), (24, '24 °C et plus')])}</select></label>
<label>Budget sur place<select>{options([('', 'Tous budgets'), (2, 'Jusqu’à abordable'), (3, 'Jusqu’à modéré'), (4, 'Jusqu’à coûteux')])}</select></label>
<label>Sécurité<select>{options([('', 'Hors zones déconseillées'), (1, 'Vigilance normale seulement'), (4, 'Toutes, y compris déconseillées')])}</select></label>
</div></details>
</div>
</form>
</main>
</div>
</div>

<section class="mg-section mo-resultats" aria-labelledby="t-classement">
<div class="mg-conteneur">
<div class="mo-tete"><div><h2 id="t-classement">Les 25 meilleures sur {len(rows)} destinations possibles</h2>
<p>{v['n_uc']} destinations analysées, climat observé de 2016 à 2025.</p></div>
<label class="mo-tri">Trier par <select>{options([(k, L['sorts'][k]) for k in ('score', 'dry', 'hot', 'near', 'cheap')], 'score')}</select></label></div>
<ol class="mo-liste">{liste}</ol>
<button type="button" class="mo-plus">Afficher 25 de plus</button>
<div class="mo-legende"><span><i class="a-sec"></i>Une case par année : presque sec (au plus {w['limit']} j de pluie)</span><span><i class="a-moyen"></i>{w['limit'] + 1} à {2 * w['limit']} j</span><span><i class="a-humide"></i>plus de {2 * w['limit']} j</span><span>Sans cases : moyenne du mois (historique jour par jour en cours de collecte)</span><span>€ à €€€€€ : coût de la vie sur place</span></div>
<h3 class="mo-sous-titre">Autres façons de choisir</h3>
<div class="mo-faits mo-trois">{faits}</div>
</div>
</section>

<section class="mg-section mg-fond-gris" aria-labelledby="t-envies">
<div class="mg-conteneur">
<h2 class="mg-titre mg-penche" id="t-envies">Selon votre envie</h2>
<div class="mo-blocs">{envies}</div>
</div>
</section>

<section class="mg-section" aria-labelledby="t-regions">
<div class="mg-conteneur">
<h2 class="mg-titre mg-penche" id="t-regions">Par région en {m}</h2>
<div class="mo-blocs mo-quatre">{regions}</div>
<h2 class="mg-titre mg-penche" style="margin-top:36px">À éviter en {m}</h2>
<p style="color:var(--gris);margin:6px 0 0">Les moins favorables sur les {v['n_gen']} destinations analysées (stations de montagne à part).</p>
<ul class="mo-mini mo-eviter mo-blocs mo-quatre" style="display:grid">{eviter}</ul>
{f'<div class="mo-piege">{piege}</div>' if piege else ''}
</div>
</section>

<section class="mg-section mg-fond-gris" aria-labelledby="t-mois">
<div class="mg-conteneur">
<h2 class="mg-titre mg-penche" id="t-mois">Où partir, mois par mois</h2>
<div class="mg-mois-liens">{mois_liens}</div>
<div class="mo-autres"><a href="/meilleures-destinations-meteo">Toute l’année</a><a href="/classement-destinations-meteo-2026">Classement mondial</a><a href="/carte">Carte du climat</a><a href="/destinations">Toutes les destinations</a></div>
</div>
</section>

<section class="mg-section" aria-labelledby="t-methode">
<div class="mg-conteneur mo-methode">
<div><h3 id="t-methode">Comment ce classement est calculé</h3><ul>
<li>MeteoScore (général, plage, randonnée ou ski) du mois, pondéré par le nombre de jours de votre séjour dans chaque mois.</li>
<li>Pluie : quand l’historique quotidien existe, vos dates sont rejouées sur chacune des années 2016 à 2025 ; sinon, part de jours de pluie du mois.</li>
<li>« Presque sec » : au plus un jour de pluie par semaine de séjour, en moyenne.</li></ul></div>
<div><h3>Ce qu’il faut savoir</h3><ul>
<li>Dix saisons, c’est un historique court : « 8 ans sur 10 » veut dire « le plus souvent », pas « garanti ».</li>
<li>Temps de vol estimé d’après la distance, pour un vol direct.</li>
<li>Zones déconseillées exclues par défaut (France Diplomatie et ministère allemand des Affaires étrangères).</li></ul></div>
</div>
</section>
{pied(credits)}
</body>
</html>"""
    titre = f'Où partir en {m} ? Les 25 meilleures destinations selon la météo | MeteoGo'
    page = tete(titre, f'Maquette du classement de {m}.', s_url('fr', f'ou-partir-en-{L["months"][mi]}'),
                titre, [], css_page, '<meta name="robots" content="noindex, nofollow"/>') + corps
    out = ROOT / 'maquettes' / f'ou-partir-en-{pilier(mi).split("-en-")[1]}.html'
    out.parent.mkdir(exist_ok=True)
    out.write_text(page, encoding='utf-8')
    print(f'✅ {out.relative_to(ROOT)} ({len(rows)} destinations classées)')


MI = 0

if __name__ == '__main__':
    main()

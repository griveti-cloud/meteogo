"""
Page « Où partir en [mois] » à la charte MeteoGo (maquette validée le 8/12/2026).

Le HTML écrit ici est l'état par défaut (le mois entier, depuis Paris) ;
js/date-engine.js recalcule et réécrit les mêmes blocs, avec le même balisage,
quand le visiteur change ses critères. Toute modification du rendu d'une ligne,
d'une carte ou d'une liste courte doit être faite des deux côtés.
"""
import datetime as dt
import json
import re
from lib import seuils as _S  # noqa: E402
from urllib.parse import urlsplit

from lib import date_engine as E
from lib.charte import encart_carte, entete, fiche_mois, lire, maj, photo, pied, pilier, tete, ROOT, loc
from lib.engine_render import R, esc, fmt
from lib.sites import site_url

PAGE_TPL = ROOT / 'templates' / 'moteur'
CHEVRON = ('<svg viewBox="0 0 24 24" fill="none" stroke="#011A48" stroke-width="3" stroke-linecap="round" '
           'aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>')
ENVIES = [('gen', 'le soleil'), ('plage', 'la plage'), ('rando', 'la randonnée'), ('ski', 'le ski')]
EUROS = ['', '€', '€€', '€€€', '€€€€', '€€€€€']
PROJETS = {'plage': 'Plage et baignade', 'rando': 'Nature et randonnée', 'ski': 'Ski et neige'}
VOLS = [(16, 'Indifférent'), (1.7, 'Moins de 800 km'), (3, 'Moins de 3 h de vol'), (4, 'Moins de 4 h de vol'), (6, 'Moins de 6 h de vol'), (9, 'Moins de 9 h de vol'), (12, 'Moins de 12 h de vol')]
SECU_TXT = {4: 'Toutes, y compris déconseillées', 2: 'Sauf voyages à éviter', 1: 'Mesures normales seulement'}
_EMOJI = re.compile('[\U0001F000-\U0001FAFF☀-➿]️?\\s?')

# Textes partagés avec js/date-engine.js (passés dans la configuration du client)
TX = {
    'list_0': 'Aucune destination ne correspond',
    'list_1': 'Une seule destination possible',
    'list_all': 'Les {k} destinations compatibles avec vos critères',
    'list_n': 'Les {n} meilleures sur {k} destinations compatibles avec vos critères',
    'count': '{n} destinations analysées, climat observé de 2016 à 2025.',
    'count_secu': ' {s} écartées pour la sécurité (modifiable dans Filtres).',
    'count_secu1': ' Une écartée pour la sécurité (modifiable dans Filtres).',
    'count_par': ' {p} régions regroupées avec leurs villes.',
    'count_par1': ' Une région regroupée avec ses villes.',
    'count_pref': ' {q} écartées par « Mon climat ».',
    'count_pref1': ' Une écartée par « Mon climat ».',
    'count_autres': ' {f} hors de vos autres critères.',
    'count_autres1': ' Une hors de vos autres critères.',
    'hors_saison': ' Hors saison : aucune n’atteint 7,6 sur 10 avec ces critères.',
    'dry': 'Plutôt sec <b>{k} {u} sur {n}</b>', 'lt1': '<b>Moins d’un jour</b> de pluie sur {n}',
    'approx': '<b>≈ {x} j</b> de pluie sur {n}', 'temp': '<b>{t} °C</b> max. · nuit {n} °C', 'temp_ski': '<b>{a} / {b} °C</b>',
    'sea': ' · mer {t} °C', 'flight': '≈ {h} de vol direct (estimé)', 'budget_t': 'Coût de la vie sur place : {b}',
    'photo_t': 'Photo : {n}',
    'lg_dry': 'Une case par {u} : plutôt sec (au plus {l} j de pluie)', 'lg_mid': '{a} à {b} j', 'lg_wet': 'plus de {b} j',
    'lg_approx': 'Sans cases : moyenne du mois (historique jour par jour en cours de collecte)',
    'lg_budget': '€ à €€€€€ : coût de la vie sur place',
    'reg_m': 'Par région en {m}', 'reg_o': 'Par région · {w}', 'avoid_m': 'À éviter en {m}', 'avoid_o': 'À éviter · {w}',
    'avoid_lead': 'Les moins favorables sur les {n} destinations analysées (stations de montagne à part).',
    'see_all': 'Tout voir', 'see': 'Voir', 'none': 'Aucune destination avec ces critères',
    'dates': 'Du {a} au {b}',
}



# Régions telles qu'elles se lisent dans la phrase « …, depuis Paris, vers l'Europe. »
REGIONS_PHRASE = {'all': 'le monde entier', 'eu': 'l’Europe', 'af-nord': 'l’Afrique du Nord',
                  'af': 'l’Afrique et l’océan Indien', 'atl': 'les îles atlantiques',
                  'am-n': 'l’Amérique du Nord', 'car': 'les Caraïbes', 'am-s': 'l’Amérique du Sud',
                  'as': 'l’Asie', 'me': 'le Moyen-Orient', 'oc': 'l’Australie et la Nouvelle-Zélande',
                  'pac': 'les îles du Pacifique'}
REG_ORDRE = [k for k in REGIONS_PHRASE if k != 'all']


def regs_de(reg):
    """« eu,as » → ['eu', 'as'] dans l'ordre des régions ; « all » ou vide → [] (choix multiple, 31/12/2026)."""
    if not reg or reg == 'all':
        return []
    s = set(str(reg).split(','))
    return [k for k in REG_ORDRE if k in s]


def reg_texte(reg):
    """Texte du bouton de la phrase (miroir de regTexte dans js/date-engine.js et js/annual-engine.js)."""
    rs, P = regs_de(reg), REGIONS_PHRASE
    if not rs or len(rs) == len(REG_ORDRE):
        return 'vers ' + P['all']
    if len(rs) == 1:
        return 'vers ' + P[rs[0]]
    if len(rs) == 2:
        return f'vers {P[rs[0]]} ou {P[rs[1]]}'
    ex = [k for k in REG_ORDRE if k not in rs]
    if len(ex) == 1:
        return 'partout sauf ' + P[ex[0]]
    if len(ex) == 2:
        lien = ' et sauf ' if ' et ' in P[ex[0]] + P[ex[1]] else ' et '   # « sauf l’Europe et sauf l’Afrique et l’océan Indien »
        return f'partout sauf {P[ex[0]]}{lien}{P[ex[1]]}'
    return f'vers {len(rs)} régions'


def choix_regions(st):
    # élément en ligne (et non <button>) pour que le texte, parfois long, revienne à la ligne dans la phrase
    return (f'<span class="mr-btn" id="me-reg" role="button" tabindex="0" aria-expanded="false" aria-controls="me-reg-pan">'
            f'<span id="me-reg-txt">{esc(reg_texte(st["reg"]))}</span>{CHEVRON}</span>')


def panneau_regions(L, st):
    """Régions à cocher (une ou plusieurs) ; comportement dans js/date-engine.js et js/annual-engine.js."""
    rs = set(regs_de(st['reg']))
    puces = ''.join(f'<button type="button" class="mr-puce" data-r="{k}" aria-pressed="{"true" if k in rs else "false"}">'
                    f'{esc(L["regions"][k])}</button>' for k in REG_ORDRE)
    return (f'<div class="mr" id="me-reg-pan" role="group" aria-labelledby="me-reg-titre" hidden>'
            f'<p class="mr-titre" id="me-reg-titre">Où aller ? Une ou plusieurs régions.</p>'
            f'<div class="mr-puces">{puces}</div>'
            f'<p class="mr-aide">Rien de coché : le monde entier. Pour exclure une région, cochez tout puis décochez-la.</p>'
            f'<div class="mr-actions"><button type="button" class="mr-tout" id="me-reg-tout">Tout cocher</button>'
            f'<button type="button" class="mr-tout" id="me-reg-rien">Tout décocher</button>'
            f'<button type="button" class="mr-ok" id="me-reg-ok">Valider</button></div></div>')


def compte(view):
    """« 723 destinations analysées… », puis ce qui explique l'écart avec les compatibles (miroir de js/date-engine.js)."""
    t = fmt(TX['count'], n=view['n_uc'])
    s, p, q = view.get('n_secu', 0), view.get('n_par', 0), view.get('n_pref', 0)
    if s:
        t += TX['count_secu1'] if s == 1 else fmt(TX['count_secu'], s=s)
    if q:
        t += TX['count_pref1'] if q == 1 else fmt(TX['count_pref'], q=q)
    if p:
        t += TX['count_par1'] if p == 1 else fmt(TX['count_par'], p=p)
    f = view['n_uc'] - len(view['rows']) - s - p - q
    if f > 0:
        t += TX['count_autres1'] if f == 1 else fmt(TX['count_autres'], f=f)
    return t

def sans_emoji(s):
    return _EMOJI.sub('', s).strip()


def plage_texte(lo, hi):
    """« Entre 20 et 30 °C », « 20 °C et plus », « 30 °C au plus », « Peu importe » (js/date-engine.js plageTexte)."""
    if lo <= -99 and hi >= 99:
        return 'Peu importe'
    if lo <= -99:
        return f'{hi} °C au plus'
    if hi >= 99:
        return f'{lo} °C et plus'
    return f'Entre {lo} et {hi} °C'


def plage_courte(lo, hi):
    """Texte sous chaque mot : « 15 à 20 °C », « moins de 10 °C », « plus de 30 °C »."""
    if lo <= -99:
        return f'moins de {hi} °C'
    if hi >= 99:
        return f'plus de {lo} °C'
    return f'{lo} à {hi} °C'


def puces(bandes, lo, hi, cle):
    """Boutons en mots ; un bouton est enfoncé quand sa plage est dans la fourchette choisie."""
    tout = lo <= -99 and hi >= 99
    return ''.join(f'<button type="button" class="mc-puce" data-k="{cle}" data-i="{i}" aria-pressed="'
                   f'{"true" if not tout and b[1] >= lo and b[2] <= hi else "false"}">{esc(b[0])}'
                   f'<small>{esc(plage_courte(b[1], b[2]))}</small></button>' for i, b in enumerate(bandes))


def panneau_climat(L, st):
    """Panneau « Mon climat » (demande de Gilles du 30/12/2026) : des mots, des plages, un réglage fin facultatif.
    Filtres seulement, la note ne change pas. Comportement dans js/date-engine.js (section « Mon climat »)."""
    rac = ''.join(f'<button type="button" class="mc-raccourci" data-r="{esc(r[0])}">{esc(r[1])}</button>' for r in L['climat_raccourcis'])
    j_lo, j_hi, n_lo, n_hi = st['heat'], st['chaud'], st['nmin'], st['nmax']
    def ec(k):
        return f'<small class="mc-ecart" id="mc-e-{k}" hidden></small>'
    return (f'<div class="mc" id="me-climat">'
            f'<p class="mc-bilan" id="mc-bilan" aria-live="polite" hidden><span id="mc-bilan-txt"></span> '
            f'<button type="button" class="mc-effacer" id="mc-effacer">Tout effacer</button></p>'
            f'<div class="mc-raccourcis" role="group" aria-label="Raccourcis">{rac}</div>'
            f'<div class="mc-ligne"><span class="mc-lib" id="mc-jour-lib">L’après-midi</span>'
            f'<div class="mc-puces" role="group" aria-labelledby="mc-jour-lib">{puces(L["jour_bandes"], j_lo, j_hi, "jour")}</div>'
            f'<p class="mc-plage"><span id="mc-jour-txt">{esc(plage_texte(j_lo, j_hi))}</span> {ec("jour")}</p></div>'
            f'<div class="mc-ligne"><span class="mc-lib" id="mc-nuit-lib">La nuit</span>'
            f'<div class="mc-puces" role="group" aria-labelledby="mc-nuit-lib">{puces(L["nuit_bandes"], n_lo, n_hi, "nuit")}</div>'
            f'<p class="mc-plage"><span id="mc-nuit-txt">{esc(plage_texte(n_lo, n_hi))}</span> {ec("nuit")}</p></div>'
            f'<details class="mc-affiner"><summary>Affiner les températures</summary><div class="mc-fin">'
            f'<label>Après-midi, au moins<input type="number" id="mc-jmin" min="-10" max="45" step="1" inputmode="numeric" value="{"" if j_lo <= -99 else j_lo}" placeholder="peu importe"></label>'
            f'<label>au plus<input type="number" id="mc-jmax" min="-10" max="45" step="1" inputmode="numeric" value="{"" if j_hi >= 99 else j_hi}" placeholder="peu importe"></label>'
            f'<label>Nuit, au moins<input type="number" id="mc-nmin" min="-20" max="35" step="1" inputmode="numeric" value="{"" if n_lo <= -99 else n_lo}" placeholder="peu importe"></label>'
            f'<label>au plus<input type="number" id="mc-nmax" min="-20" max="35" step="1" inputmode="numeric" value="{"" if n_hi >= 99 else n_hi}" placeholder="peu importe"></label>'
            f'</div></details>'
            f'<label><span>L’air {ec("rosee")}</span><select id="me-rosee">{options(L["air_opts"], st["rosee"])}</select></label>'
            f'<label><span>La pluie {ec("pluie")}</span><select id="me-pluie">{options(L["pluie_opts"], st["pluie"])}</select></label>'
            f'<label><span>Le soleil {ec("soleil")}</span><select id="me-soleil">{options(L["soleil_opts"], st["soleil"])}</select></label>'
            f'<label id="me-eau-row"{"" if st["uc"] == "plage" else " hidden"}><span>La mer {ec("eau")}</span><select id="me-eau">{options(L["eau_opts"], st["eau"])}</select></label>'
            f'<label><span>La pollution {ec("air")}</span><select id="me-air">{options(L["pollu_opts"], st["air"])}</select></label>'
            f'</div>')


def options(paires, choisi=None):
    return ''.join(f'<option value="{esc(str(v))}"' + (' selected' if str(v) == str(choisi) else '') + f'>{esc(l)}</option>'
                   for v, l in paires)


def choix(nom, aria, opts, ident):
    return f'<span class="mg-choix"><select id="{ident}" name="{nom}" aria-label="{aria}">{opts}</select>{CHEVRON}</span>'


class Rendu:
    """Mise en forme des blocs dynamiques (miroir des fonctions de rendu de js/date-engine.js)."""

    def __init__(self, mi):
        self.r = R('fr', '/meilleure-periode-{s}')
        self.L, self.T = self.r.L, self.r.T
        self.mi = mi

    def href(self, x, st):
        """Fiche mensuelle de la destination, pour le mois du départ."""
        # recherche plage : la fiche affiche la note plage en premier (audit Excellence, UX1 ; même règle dans js/date-engine.js)
        return fiche_mois(x['d']['s'], int(st['from'][5:7]) - 1) + ('?envie=plage' if st.get('uc') == 'plage' else '')

    def pluie(self, x, w):
        r = self.r
        if x['uc'] == 'ski':
            return esc(fmt(self.T['ski_line'], s=r.f1(x['sun']), tn=r.t0(x['tmin'])))
        if x['daily']:
            cases = ''
            for s in x['seasons']:
                c = 'a-sec' if s['rd'] <= w['limit'] else ('a-moyen' if s['rd'] <= 2 * w['limit'] else 'a-humide')
                y = f"{s['y']}-{str(s['y'] + 1)[2:]}" if w['cross'] else str(s['y'])
                cases += f'<i class="{c}" title="{esc(fmt(self.T["season_title"], y=y, r=s["rd"], p="s" if s["rd"] > 1 else ""))}"></i>'
            return fmt(TX['dry'], k=x['dry'], u='saisons' if w['cross'] else 'ans', n=x['ns']) + f' <span class="mo-annees" aria-hidden="true">{cases}</span>'
        if x['mean'] < 0.5:
            return fmt(TX['lt1'], n=w['n'])
        return fmt(TX['approx'], x=r.f1(x['mean']), n=w['n'])

    def ligne(self, x, i, w, st):
        r, d, L = self.r, x['d'], self.L
        nom = d['n'][0]
        ph = d.get('ph')
        img = (f'<img class="mo-img" src="{esc(ph[0])}" alt="" width="72" height="72" loading="lazy" decoding="async" title="{esc(fmt(TX["photo_t"], n=ph[1]))}">'
               if ph else f'<span class="mo-img mo-sans" aria-hidden="true">{esc(nom[:1])}</span>')
        temp = fmt(TX['temp_ski'], a=r.t0(x['tmin']), b=r.t0(x['tmax'])) if x['uc'] == 'ski' else fmt(TX['temp'], t=r.t0(x['tmax']), n=r.t0(x['tmin']))
        mer = fmt(TX['sea'], t=r.t0(x['sea'])) if (x['sea'] is not None and x['uc'] != 'ski') else ''
        alerte = f' · <span class="mo-alerte">{esc(sans_emoji(L["secu"][str(x["rl"])]))}</span>' if x['rl'] >= 2 else ''
        bi = max(1, min(5, d['bi']))
        return (f'<li class="mo-ligne"><a class="mo-lien" href="{self.href(x, st)}">'
                f'<span class="mo-rang">{i + 1}</span>{img}'
                f'<span class="mo-nom"><strong>{esc(nom)}</strong><span>{esc(d["p"][0])} · {esc(r.trajet(x) if x.get("proche") else fmt(TX["flight"], h=r.fmt_h(x["h"])))}</span></span>'
                f'<span class="mo-infos"><span>{temp}{mer}</span><span>{self.pluie(x, w)}</span>'
                f'<span title="{esc(fmt(TX["budget_t"], b=sans_emoji(L["budget"][str(bi)])))}">{EUROS[bi]}{alerte}</span></span>'
                f'<span class="mg-note">{r.f1(x["score"])}<span class="mg-sur10">/10</span></span></a></li>')

    def mini(self, x, st, pays=False):
        r = self.r
        p = f' <span>({esc(x["d"]["p"][0])})</span>' if pays else ''
        t = (r.t0(x['tmin']) + '/' + r.t0(x['tmax']) + ' °C') if x['uc'] == 'ski' else fmt(self.T['mini_rain'], t=r.t0(x['tmax']), r=r.r0(x['share'] * 100))
        return (f'<li><span><a href="{self.href(x, st)}">{esc(x["d"]["n"][0])}</a>{p}</span>'
                f'<span>{esc(t)} · <b>{r.f1(x["score"])}</b></span></li>')

    def carte(self, f, w, st):
        return (f'<a class="mo-fait{" alerte" if f["cls"] == "warn" else ""}" href="{self.href(f["x"], st)}">'
                f'<span class="mo-fait-cle">{esc(self.T[f["k"]])}</span><span class="mo-fait-nom">{esc(f["x"]["d"]["n"][0])}</span>'
                f'<span class="mo-fait-txt">{esc(self.r.fact_text(f, w, st))}</span></a>')

    def titre_liste(self, n, k):
        if k == 0:
            return TX['list_0']
        if k == 1:
            return TX['list_1']
        return fmt(TX['list_all'], k=k) if n >= k else fmt(TX['list_n'], n=n, k=k)

    def legende(self, st, w):
        if st['uc'] in ('ski', 'rando'):
            return ''
        lim = w['limit']
        return (f'<span><i class="a-sec"></i>{esc(fmt(TX["lg_dry"], u="saison" if w["cross"] else "année", l=lim))}</span>'
                f'<span><i class="a-moyen"></i>{esc(fmt(TX["lg_mid"], a=lim + 1, b=2 * lim))}</span>'
                f'<span><i class="a-humide"></i>{esc(fmt(TX["lg_wet"], b=2 * lim))}</span>'
                f'<span>{esc(TX["lg_approx"])}</span><span>{esc(TX["lg_budget"])}</span>')

    def bloc(self, titre, lien, lis):
        return (f'<div class="mo-bloc"><div class="mo-bloc-tete"><h3>{esc(titre)}</h3>{lien}</div>'
                f'<ul class="mo-mini">{lis}</ul></div>')

    def projets(self, view, st):
        out = ''
        for k in ('plage', 'rando', 'ski'):
            top = view['projects'][k]
            lis = ''.join(self.mini(x, st) for x in top) or f'<li><span>{esc(TX["none"])}</span></li>'
            out += self.bloc(PROJETS[k], f'<a href="?envie={k}" data-uc="{k}">{esc(TX["see_all"])}</a>', lis)
        return out

    def regions(self, view, st):
        return ''.join(self.bloc(self.L['regions'][k], f'<a href="?region={k}" data-reg="{k}">{esc(TX["see"])}</a>',
                                 ''.join(self.mini(x, st) for x in view['regions'][k]))
                       for k in self.L['regions'] if k in view['regions'])

    def titre_ou(self, cle, st):
        if st['preset'] == 'month':
            return fmt(TX[cle + '_m'], m=self.L['months'][st['month']])
        return fmt(TX[cle + '_o'], w=self.r.where(st))


def date_courte(L, r, a, b):
    A, B = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
    if A.month == B.month and A.year == B.year:
        return fmt(TX['dates'], a=r.day_num(A.day), b=f"{r.day_num(B.day)} {L['months'][B.month - 1]} {B.year}")
    if A.year == B.year:
        return fmt(TX['dates'], a=f"{r.day_num(A.day)} {L['months'][A.month - 1]}", b=f"{r.day_num(B.day)} {L['months'][B.month - 1]} {B.year}")
    return fmt(TX['dates'], a=f"{r.day_num(A.day)} {L['months'][A.month - 1]} {A.year}", b=f"{r.day_num(B.day)} {L['months'][B.month - 1]} {B.year}")


def court(L, a, b):
    """« 13 → 28 févr. » ou « 20 févr. → 7 mars »."""
    A, B = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
    if A.month == B.month:
        return f"{A.day} → {B.day} {L['ms'][B.month - 1]}"
    return f"{A.day} {L['ms'][A.month - 1]} → {B.day} {L['ms'][B.month - 1]}"


def ajouter_photos(ds):
    """Photo (adresse recadrée, photographe) de chaque destination, pour les lignes du classement."""
    for d in ds:
        p = photo(d['s'], 160, 160)
        if p:
            u = urlsplit(p[0])
            # photos hébergées par le site : adresse relative (pas de domaine écrit en dur dans les données)
            credit = p[1] + (' (Unsplash)' if u.netloc == 'images.unsplash.com' else '')
            d['ph'] = [u.path if u.netloc == urlsplit(site_url()).netloc else p[0], credit]
    return ds


def _vue_vacances(ds, mi, hid, a, b):
    st = E.default_state(mi, 'fr')
    st.update({'preset': hid, 'from': a, 'to': b, 'heat': 20, 'sort': 'score'})
    v = E.compute_view(ds, st, 'fr')
    return [x for x in v['rows'] if x['share'] <= 0.15], v['w'], st


def vacances(ds, mi, rd):
    """Blocs fixes des vacances scolaires du mois (contenu lisible par Google) et réponse de la FAQ."""
    L, r = rd.L, rd.r
    blocs, faq = '', None
    for h in L['holidays'].get(str(mi), []):
        if h.get('zones'):
            zones = []
            for z in ('A', 'B', 'C'):
                a, b = h['zones'][z]
                top, w, st = _vue_vacances(ds, mi, h['id'], a, b)
                top = top[:5]
                lien = f'<a href="#{h["id"]}-{z.lower()}">{esc(TX["see_all"])}</a>'
                blocs += rd.bloc(f'Zone {z} · {court(L, a, b)}', lien, ''.join(rd.mini(x, st) for x in top))
                zones.append((z, r.long_date(a), r.long_date(b), [x['d']['n'][0] for x in top[:3]]))
            faq = faq or (h, None, None, zones)
            titre, lead = f'{h["chip"]} : où partir au soleil ?', ('Les dates dépendent de votre zone. Les meilleurs scores à 20 °C et plus, '
                                                                  'avec au plus 15 % de jours de pluie sur ces dates.')
        else:
            top, w, st = _vue_vacances(ds, mi, h['id'], h['a'], h['b'])
            top = top[:8]
            blocs += rd.bloc(date_courte(L, r, h['a'], h['b']), f'<a href="#{h["id"]}">{esc(TX["see_all"])}</a>',
                             ''.join(rd.mini(x, st) for x in top))
            faq = faq or (h, r.long_date(h['a']), r.long_date(h['b']), [x['d']['n'][0] for x in top[:3]])
            titre, lead = f'{h["chip"]} : où partir au soleil ?', 'Les meilleurs scores à 20 °C et plus, avec au plus 15 % de jours de pluie sur ces dates.'
        return titre, lead, blocs, faq
    return None


def mois_par_mois(ds):
    """Meilleure destination de chaque mois (calculée une fois pour les 12 pages)."""
    out = []
    for i in range(12):
        top = E.compute_view(ds, E.default_state(i, 'fr'), 'fr')['rows'][0]
        out.append((i, top['d']['n'][0], top['d']['p'][0], R('fr', '').f1(top['score'])))
    return out


def css_page():
    """Feuille propre à la page, plus les règles de la phrase et des liens mois par mois reprises de l'accueil."""
    acc = lire(ROOT / 'templates' / 'accueil' / 'accueil.css')
    pref = ('.mg-choix', '.mg-mois-liens', '.mg-mois-nom', '.mg-mois-dest', '.mg-mois-note')
    hors = [l for l in acc.split('\n') if l.startswith(pref)]
    dans = [l for l in acc.split('\n') if l.startswith(tuple(' ' + p for p in pref[1:]))]
    return lire(PAGE_TPL / 'moteur.css') + '\n' + '\n'.join(hors) + '\n@media (min-width:720px){\n' + '\n'.join(dans) + '\n}'


def lien_outil(st, w):
    """Outil « Risque météo de votre séjour » (lib/risque_page.py) aux dates du moteur ;
    même adresse dans js/date-engine.js (lienOutil)."""
    if w.get('error'):
        return '/risque-meteo-sejour'
    return f"/risque-meteo-sejour?a={st['from'][5:]}&amp;n={min(31, w['n'])}"


def page(ds, mi, view, st, meilleurs, tete_args, config_js, js_src):
    """Page complète. tete_args : (titre, desc, canonical, jsonld_de(faq) → liste, hreflang)."""
    rd = Rendu(mi)
    L, T, r = rd.L, rd.T, rd.r
    w, rows = view['w'], view['rows']
    m = L['months'][mi]
    lo = loc()
    credits = []
    for x in rows[:st['shown']]:
        p = photo(x['d']['s'], 160, 160)
        if p:
            credits.append(p)
    liste = ''.join(rd.ligne(x, i, w, st) for i, x in enumerate(rows[:st['shown']]))
    faits = ''.join(rd.carte(f, w, st) for f in view['facts'] if f['cls'] != 'warn')
    piege = ''.join(rd.carte(f, w, st) for f in view['facts'] if f['cls'] == 'warn')
    eviter = ''.join(rd.mini(x, st, True) for x in view['avoid'])
    hs = L['holidays'].get(str(mi), [])
    presets = [('month', fmt(T['all_month'], m=m))] + [(h['id'], h['chip']) for h in hs]
    mois_choix = ''.join(f'<option value="{pilier(i)}"' + (' selected' if i == mi else '') + f'>en {esc(L["months"][i])}</option>' for i in range(12)) \
        + f'<option value="/{lo["pilier"]["all_year_url"][:-5]}">n’importe quand</option>'
    dep_opts = options([(i, d[0]) for i, d in enumerate(L['deps'])], st['dep']) + f'<option value="other">{esc(T["other_city"])}</option>'
    sorts = options([(k, L['sorts'][k]) for k in ('score', 'meteo', 'dry', 'hot', 'cool', 'near', 'cheap')], st['sort'])
    vac = vacances(ds, mi, rd)
    faq = None
    sections = []
    if vac:
        titre_v, lead_v, blocs_v, faq = vac
        sections.append(('t-vacances', f'<h2 class="mg-titre mg-penche" id="t-vacances">{esc(titre_v)}</h2>'
                                       f'<p class="mo-chapo">{esc(lead_v)}</p><div class="mo-blocs">{blocs_v}</div>'))
    sections.append(('t-envies', f'<h2 class="mg-titre mg-penche" id="t-envies">Selon votre envie</h2>'
                                 f'<div class="mo-blocs" id="me-projects">{rd.projets(view, st)}</div>'))
    sections.append(('me-reg-title', f'<h2 class="mg-titre mg-penche" id="me-reg-title">{esc(rd.titre_ou("reg", st))}</h2>'
                                     f'<div class="mo-blocs mo-quatre" id="me-regions">{rd.regions(view, st)}</div>'
                                     f'<h2 class="mg-titre mg-penche mo-h2-suite" id="me-avoid-title">{esc(rd.titre_ou("avoid", st))}</h2>'
                                     f'<p class="mo-chapo" id="me-avoid-lead">{esc(fmt(TX["avoid_lead"], n=view["n_gen"]))}</p>'
                                     f'<ul class="mo-mini mo-eviter mo-blocs mo-quatre" id="me-avoid">{eviter}</ul>'
                                     f'<div class="mo-piege" id="me-piege">{piege}</div>'))
    liens_mois = ''.join(f'<a href="{pilier(i)}"{" aria-current=page" if i == mi else ""}><div class="mg-mois-nom">{esc(maj(L["months"][i]))}</div>'
                         f'<div class="mg-mois-dest">{esc(n)}, {esc(p)}</div><div class="mg-mois-note">{s}/10</div></a>'
                         for i, n, p, s in meilleurs)
    autres = (f'<a href="/meilleures-destinations-meteo">Toute l’année</a>'
              f'<a href="/{lo["classement_pages"]["mondial"]["fr_file"][:-5]}">Classement mondial</a>'
              f'<a href="/destinations">Toutes les destinations</a>')
    sections.append(('t-mois', f'<h2 class="mg-titre mg-penche" id="t-mois">Où partir, mois par mois</h2>'
                               f'<div class="mg-mois-liens">{liens_mois}</div><div class="mo-autres">{autres}</div>'))
    corps_sections = ''
    for n, (ident, contenu) in enumerate(sections):
        if ident == 't-mois':
            corps_sections += encart_carte(mi)
        corps_sections += (f'<section class="mg-section{" mg-fond-gris" if n % 2 == 0 else ""}" aria-labelledby="{ident}">\n'
                           f'<div class="mg-conteneur">{contenu}</div>\n</section>\n')
    zone_opts = options([(z, f'Zone {z}') for z in ('A', 'B', 'C')], st['zone'])
    corps = f"""<body>
<div class="mg-haut">
<div class="mg-conteneur">
{entete(mi, 'ou-partir')}
<main id="contenu">
<h1 class="mg-titre mg-penche mo-titre" id="me-h1">Où partir en {esc(m)} ?</h1>
<form class="mo-outil" id="me-tool" action="" method="get" aria-label="Critères">
<p class="mo-phrase mg-penche">Pour {choix('envie', 'Envie', options(ENVIES, st['uc']), 'me-uc')}, <span class="mg-choix"><select id="me-mois" aria-label="Mois">{mois_choix}</select>{CHEVRON}</span>, depuis {choix('depart', 'Ville de départ', dep_opts, 'me-dep')}, {choix_regions(st)}.</p>
{panneau_regions(L, st)}
<div class="mo-ville" id="me-city" hidden><input type="search" id="me-city-q" autocomplete="off" placeholder="{esc(T['city_ph'])}" aria-label="{esc(T['city_ph'])}"><div class="mo-ville-sug" id="me-city-sug" role="listbox"></div></div>
<div class="mo-reglages">
<details><summary id="me-dates-lbl">{esc(date_courte(L, r, st['from'], st['to']))}</summary><div class="mo-panneau">
<label>Départ<input type="date" id="me-from" value="{st['from']}"></label><label>Retour<input type="date" id="me-to" value="{st['to']}"></label>
<label>Raccourci<select id="me-presets">{options(presets, st['preset'])}</select></label>
<label id="me-zone-row" hidden>Zone scolaire<select id="me-zone">{zone_opts}</select></label></div></details>
<details class="mo-climat" id="me-climat-det"><summary id="me-climat-lbl">Mon climat</summary><div class="mo-panneau">
{panneau_climat(L, st)}
</div></details>
<details><summary>Filtres</summary><div class="mo-panneau">
<label>Éloignement<select id="me-fly">{options(VOLS, st['fly'])}</select></label>
<label>Budget sur place<select id="me-budget">{options([(v, sans_emoji(t)) for v, t in L['budget_opts']], st['budget'])}</select></label>
<label>Sécurité<select id="me-secu">{options([(v, SECU_TXT[v]) for v, _ in L['secu_opts']], st['rl'])}</select></label>
<button type="button" class="mo-reinit" id="me-reinit">Réinitialiser les filtres</button>
</div></details>
</div>
</form>
</main>
</div>
</div>

<section class="mg-section mo-resultats" id="me-classement" aria-labelledby="me-rank-title">
<div class="mg-conteneur">
<div class="mo-tete"><div><h2 id="me-rank-title">{esc(rd.titre_liste(min(st['shown'], len(rows)), len(rows)))}</h2>
<p id="me-count">{esc(compte(view) + (TX['hors_saison'] if rows and max(r['score'] for r in rows) < _S.BON else ''))}</p></div>
<label class="mo-tri"><span>Trier par</span> <select id="me-sort">{sorts}</select></label></div>
<ol class="mo-liste" id="me-list">{liste}</ol>
<button type="button" class="mo-plus" id="me-more"{'' if len(rows) > st['shown'] else ' hidden'}>Afficher 25 de plus</button>
<div class="mo-legende" id="me-legend">{rd.legende(st, w)}</div>
<p class="mo-risque">Une destination en tête ? <a id="me-outil" href="{lien_outil(st, w)}">Voyez le risque de pluie à vos dates, jour par jour sur 10 ans</a>. Plusieurs ? <a id="me-comparer" href="{lien_outil(st, w).replace('/risque-meteo-sejour', '/comparer-destinations-meteo')}">Comparez-les aux mêmes dates</a>.</p>
<h3 class="mo-sous-titre">Autres façons de choisir</h3>
<div class="mo-faits mo-trois" id="me-facts">{faits}</div>
</div>
</section>

{corps_sections}
<section class="mg-section" aria-labelledby="t-methode">
<div class="mg-conteneur mo-methode">
<div><h3 id="t-methode">Comment ce classement est calculé</h3><ul>
<li>Score MeteoGo (général, plage, randonnée ou ski) du mois, pondéré par le nombre de jours de votre séjour dans chaque mois.</li>
<li>Pluie : quand l’historique quotidien existe, vos dates sont rejouées sur chacune des années 2016 à 2025 (réanalyse ERA5, seuil recalé sur les stations météo) ; sinon, part de jours de pluie du mois.</li>
<li>« Presque sec » : au plus un jour de pluie par semaine de séjour, en moyenne.</li>
<li>Intérêt touristique, à part de la note : une cinquantaine de villes surtout d’affaires ou à l’offre touristique très limitée (Karachi, Lagos, Kinshasa…) passent en fin de liste. Le tri « Note météo seule » les remet à leur rang.</li>
<li>Dates de vacances : calendrier scolaire officiel du ministère de l’Éducation nationale.</li></ul></div>
<div><h3>Ce qu’il faut savoir</h3><ul>
<li>Dix saisons, c’est un historique court : « 8 ans sur 10 » veut dire « le plus souvent », pas « garanti ».</li>
<li>Éloignement : distance à vol d’oiseau depuis votre ville de départ, affichée telle quelle jusqu’à 800 km (on y va souvent en train ou en voiture), puis convertie en temps de vol direct estimé (45 min plus la distance à 850 km/h).</li>
<li>Pays où le Royaume-Uni ou le Canada déconseillent les voyages (tous, ou non essentiels) exclus par défaut ; les pays dont seules certaines zones sont déconseillées restent affichés, avec la mention.</li>
<li>Températures de la réanalyse ERA5, en moyenne un peu sous les relevés des stations ; recalées sur la station la plus proche quand l’écart propre au lieu dépasse 1,5 °C (îles montagneuses, côtes).</li></ul></div>
</div>
</section>
{pied(credits)}
<script>window.BDW_ENGINE={config_js};</script>
<script src="{js_src}" defer></script>
</body>
</html>"""
    titre, desc, canonical, jsonld_de, hreflang = tete_args
    return tete(titre, desc, canonical, titre, jsonld_de(faq), css_page(), hreflang) + corps


def config_client(st, data_url, mi):
    """Configuration lue par js/date-engine.js."""
    L = E.I18N['fr']
    keep = {k: L[k] for k in ('months', 'ms', 'wd', 'uc', 'uc_t', 'regions', 'secu', 'budget', 'sorts', 'deps', 'holidays', 'zones', 't', 'nf',
                                'jour_bandes', 'nuit_bandes', 'climat_raccourcis')}
    lo = loc()
    return json.dumps({'lang': 'fr', 'state': st, 'data': data_url, 'annual': '/meilleure-periode-{s}', 'page': E.PAGE, 'i18n': keep,
                       'tx': TX, 'proj': PROJETS, 'fm': '/{s}' + lo['url']['monthly_sep'] + '{m}', 'fa': '/meilleure-periode-{s}', 'mu': lo['month_url'],
                       'vols': VOLS, 'regp': REGIONS_PHRASE}, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')

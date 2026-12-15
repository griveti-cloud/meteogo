"""Niveau de sécurité affiché par MeteoGo : ministère britannique (FCDO) et gouvernement du Canada.

Règle (décision de Gilles du 15/12/2026) : niveau = le plus sévère de
  - l'avis britannique (data/securite_uk.json, scripts/fetch_securite_uk.py, API gov.uk) :
      aucun avertissement -> 1 ; certaines zones déconseillées -> 2 ;
      voyages non essentiels déconseillés dans tout le pays -> 3 ; tout voyage déconseillé -> 4 ;
  - l'avis canadien (data/securite_ca.json), SEULEMENT quand il déconseille les voyages (états 2 et 3,
    niveaux MeteoGo 3 et 4). Son état 1, « grande prudence », s'applique à une grande partie du monde
    (France, Espagne, Allemagne… pour le risque terroriste) : il n'est pas retenu.
Relevés chaque matin par .github/workflows/securite.yml. Le Worker (/api/advisories) relit le Canada
en direct et le combine avec donnees/securite.json (écrit à la construction).

Historique : jusqu'au 13/12/2026, recherche de mots dans France Diplomatie (figée au 3/08/2026) ;
le 13/12, ministère allemand (site fermé aux robots) ; le 14/12, Canada seul (trop prudent) ;
le 15/12, Royaume-Uni + Canada.

Niveaux MeteoGo (chiffre utilisé par les filtres) :
  1 = Aucun avis défavorable
  2 = Certaines zones déconseillées
  3 = Voyages non essentiels déconseillés  (exclu par défaut de « Où partir »)
  4 = Tout voyage déconseillé              (exclu par défaut de « Où partir »)
"""
import csv
import json
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Territoires sans fiche canadienne propre : fiche de l'État dont ils dépendent.
SOUVERAIN = {'CW': 'NL', 'AW': 'NL', 'BQ': 'NL', 'SX': 'NL', 'PR': 'US', 'VI': 'US', 'GU': 'US',
             'TC': 'GB', 'KY': 'GB', 'GI': 'GB', 'BM': 'GB', 'VG': 'GB', 'AI': 'GB',
             'NC': 'FR', 'PF': 'FR', 'GP': 'FR', 'MQ': 'FR', 'GF': 'FR', 'RE': 'FR', 'YT': 'FR',
             'PM': 'FR', 'BL': 'FR', 'MF': 'FR', 'WF': 'FR', 'CK': 'NZ'}

LIBELLES = {
    'fr': {1: 'Aucun avis défavorable', 2: 'Certaines zones déconseillées',
           3: 'Voyages non essentiels déconseillés', 4: 'Tout voyage déconseillé'},
    'en': {1: 'No travel warning', 2: 'Some areas advised against',
           3: 'Non-essential travel advised against', 4: 'All travel advised against'},
    'es': {1: 'Sin advertencias', 2: 'Algunas zonas desaconsejadas',
           3: 'Viajes no esenciales desaconsejados', 4: 'Todo viaje desaconsejado'},
    'de': {1: 'Keine Reisewarnung', 2: 'Teilreisewarnung',
           3: 'Von nicht notwendigen Reisen wird abgeraten', 4: 'Von allen Reisen wird abgeraten'},
}
REGIONAL = {'fr': 'avec avertissements régionaux', 'en': 'with regional advisories',
            'es': 'con advertencias regionales', 'de': 'mit regionalen Warnungen'}
SOURCE = {
    'fr': 'Royaume-Uni et Canada, au {d}',
    'en': 'United Kingdom and Canada, as of {d}',
    'es': 'Reino Unido y Canadá, a {d}',
    'de': 'Vereinigtes Königreich und Kanada, Stand {d}',
}
SOURCE_COURTE = 'Royaume-Uni (FCDO) et Canada'
MOIS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre',
        'octobre', 'novembre', 'décembre']


def libelle(niveau: int, lang: str = 'fr', regional: bool = False) -> str:
    n = min(4, max(1, int(niveau or 1)))
    txt = LIBELLES.get(lang, LIBELLES['en'])[n]
    return f'{txt} ({REGIONAL.get(lang, REGIONAL["en"])})' if regional else txt


def date_fr(iso: str) -> str:
    if not iso or len(iso) < 10:
        return ''
    a, m, j = iso[:10].split('-')
    return f'{int(j)}{"er" if j == "01" else ""} {MOIS[int(m) - 1]} {a}'


def date_releve() -> str:
    d, u = donnees(), donnees_uk()
    return max(d.get('_genere', ''), d.get('_derniere_modification', ''), u.get('_genere', ''))


def source(lang: str = 'fr') -> str:
    d = date_releve()
    return SOURCE.get(lang, SOURCE['en']).format(d=date_fr(d) if lang == 'fr' else d)


@lru_cache(maxsize=1)
def donnees() -> dict:
    p = ROOT / 'data' / 'securite_ca.json'
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}


@lru_cache(maxsize=1)
def donnees_uk() -> dict:
    p = ROOT / 'data' / 'securite_uk.json'
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}


@lru_cache(maxsize=1)
def codes_pays() -> dict:
    """Pays (nom français de destinations.csv) → code ISO2 le plus fréquent de ses destinations."""
    m = defaultdict(Counter)
    with open(ROOT / 'data' / 'destinations.csv', encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            if r.get('flag'):
                m[r['pays']][r['flag'].upper()] += 1
    return {p: c.most_common(1)[0][0] for p, c in m.items()}


def fiche_code(cc: str):
    pays = donnees().get('pays', {})
    cc = (cc or '').upper()
    return pays.get(cc) or pays.get(SOUVERAIN.get(cc, ''))


def niveau_uk(cc: str):
    """Niveau britannique (1 à 4) ou None sans fiche (Royaume-Uni)."""
    pays = donnees_uk().get('pays', {})
    cc = (cc or '').upper()
    e = pays.get(cc) or pays.get(SOUVERAIN.get(cc, ''))
    if not e:
        return None
    a = set(e['alertes'])
    if 'avoid_all_travel_to_whole_country' in a:
        return 4
    if 'avoid_all_but_essential_travel_to_whole_country' in a:
        return 3
    return 2 if a else 1


def niveau_ca(cc: str):
    """Niveau canadien retenu : 3 ou 4 quand le Canada déconseille les voyages, sinon 1 ; None sans fiche."""
    e = fiche_code(cc)
    if not e:
        return None
    return e['etat'] + 1 if e['etat'] >= 2 else 1


def niveau_code(cc: str) -> int:
    """Niveau MeteoGo (1 à 4) : le plus sévère du Royaume-Uni et du Canada (Canada seulement 3 et 4)."""
    return max(niveau_uk(cc) or 1, niveau_ca(cc) or 1)


def niveau_pays(nom: str) -> int:
    return niveau_code(codes_pays().get(nom, ''))


@lru_cache(maxsize=1)
def zones() -> dict:
    p = ROOT / 'data' / 'securite_destinations.json'
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}


def fiche_uk_a_jour(cc: str) -> bool:
    """La fiche FCDO du pays a-t-elle la date lue lors de la vérification par destination ?"""
    z = zones().get('pays', {}).get(cc)
    if not z:
        return False
    pays = donnees_uk().get('pays', {})
    e = pays.get(cc) or pays.get(SOUVERAIN.get(cc, ''))
    return bool(e and e.get('maj') == z.get('fiche_maj'))


def niveau_destination(slug: str, pays: str):
    """(niveau, précis) pour une destination. Dans un pays au niveau 2 (certaines zones déconseillées par le
    Royaume-Uni), le niveau vérifié pour la destination (data/securite_destinations.json) s'applique tant que
    la fiche britannique n'a pas changé ; sinon, le niveau du pays."""
    cc = codes_pays().get(pays, '')
    n = niveau_code(cc)
    if n != 2:
        return n, False
    z = zones().get('destinations', {}).get(slug)
    if z and fiche_uk_a_jour(z['pays']):
        return z['niveau'], True
    return 2, False


def motif_destination(slug: str) -> str:
    return zones().get('destinations', {}).get(slug, {}).get('motif', '')


def zones_pays(pays: str) -> str:
    z = zones().get('pays', {}).get(codes_pays().get(pays, ''))
    return z['zones'] if z else ''


def appliquer(country_info: dict) -> dict:
    """Remplace risk_level, risk_regional, risk_updated et risk_source de chaque pays."""
    if not donnees().get('pays'):
        raise SystemExit('data/securite_ca.json absent ou vide : lancer scripts/fetch_securite_ca.py')
    if not donnees_uk().get('pays'):
        raise SystemExit('data/securite_uk.json absent ou vide : lancer scripts/fetch_securite_uk.py')
    maj = date_releve()
    for nom, info in country_info.items():
        cc = codes_pays().get(nom, '')
        info['risk_level'] = niveau_code(cc)
        info['risk_regional'] = False   # le niveau 2 dit déjà « certaines zones »
        info['risk_sans_objet'] = False
        info['risk_updated'] = maj
        info['risk_source'] = SOURCE_COURTE
        info['risk_cc'] = cc
    return country_info


def base_worker() -> dict:
    """Pour le Worker : par code ISO2, niveau britannique et niveau canadien retenu à la construction.
    Le Worker y combine le Canada relu en direct."""
    codes = set(codes_pays().values()) | set(donnees_uk().get('pays', {})) | set(donnees().get('pays', {}))
    out = {'_updated': date_releve(), '_source': SOURCE_COURTE}
    for cc in sorted(c for c in codes if c):
        out[cc] = {'uk': niveau_uk(cc) or 1, 'ca': niveau_ca(cc) or 1, 'souv': SOUVERAIN.get(cc)}
    return out


FD_BASE = 'https://www.diplomatie.gouv.fr/fr/conseils-aux-voyageurs/conseils-par-pays-destination/'
_FD_ALIAS = {'Viêt Nam': 'Vietnam', 'Émirats arabes unis': 'Émirats Arabes Unis', 'Écosse': 'Royaume-Uni'}


@lru_cache(maxsize=1)
def _slugs_fd() -> dict:
    p = ROOT / 'data' / 'france_diplomatie_slugs.json'
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}


def lien_france_diplomatie(pays: str) -> str:
    """Fiche « Conseils aux voyageurs » du pays ; à défaut, la liste des pays (jamais d'adresse devinée)."""
    slug = _slugs_fd().get(pays) or _slugs_fd().get(_FD_ALIAS.get(pays, ''))
    return f'{FD_BASE}{slug}/' if slug else FD_BASE

"""Niveau de sécurité affiché par MeteoGo : conseils aux voyageurs du gouvernement du Canada.

Source unique : data/securite_ca.json (scripts/fetch_securite_ca.py, données ouvertes
d'Affaires mondiales Canada, relevées chaque matin par .github/workflows/securite.yml).

Historique : jusqu'au 13/12/2026, niveau déduit par recherche de mots dans France Diplomatie
(peu fiable, figé au 3/08/2026) ; le 13/12, ministère allemand ; le 14/12, Canada, parce que le
site allemand filtre les robots (pas de mise à jour automatique possible). Choix de Gilles.

Niveaux MeteoGo (chiffre utilisé par les filtres) = état canadien + 1 :
  1 = Prendre des mesures de sécurité normales
  2 = Faire preuve d'une grande prudence
  3 = Éviter tout voyage non essentiel   (exclu par défaut de « Où partir »)
  4 = Éviter tout voyage                 (exclu par défaut de « Où partir »)
Le Canada ne publie pas d'avis sur lui-même : ses destinations ont le niveau 1, libellé « sans objet ».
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
    'fr': {1: 'Mesures de sécurité normales', 2: 'Grande prudence',
           3: 'Éviter tout voyage non essentiel', 4: 'Éviter tout voyage'},
    'en': {1: 'Normal security precautions', 2: 'High degree of caution',
           3: 'Avoid non-essential travel', 4: 'Avoid all travel'},
    'es': {1: 'Precauciones normales', 2: 'Mucha precaución',
           3: 'Evitar viajes no esenciales', 4: 'Evitar todo viaje'},
    'de': {1: 'Normale Vorsicht', 2: 'Erhöhte Vorsicht',
           3: 'Nicht notwendige Reisen vermeiden', 4: 'Alle Reisen vermeiden'},
}
REGIONAL = {'fr': 'avec avertissements régionaux', 'en': 'with regional advisories',
            'es': 'con advertencias regionales', 'de': 'mit regionalen Warnungen'}
SOURCE = {
    'fr': 'Gouvernement du Canada, au {d}',
    'en': 'Government of Canada, as of {d}',
    'es': 'Gobierno de Canadá, a {d}',
    'de': 'Regierung von Kanada, Stand {d}',
}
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
    d = donnees()
    return max(d.get('_genere', ''), d.get('_derniere_modification', ''))


def source(lang: str = 'fr') -> str:
    d = date_releve()
    return SOURCE.get(lang, SOURCE['en']).format(d=date_fr(d) if lang == 'fr' else d)


@lru_cache(maxsize=1)
def donnees() -> dict:
    p = ROOT / 'data' / 'securite_ca.json'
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


def niveau_code(cc: str):
    """Niveau MeteoGo (1 à 4) pour un code ISO2, ou None si le Canada n'a pas de fiche (Canada)."""
    e = fiche_code(cc)
    return e['etat'] + 1 if e else None


def niveau_pays(nom: str) -> int:
    return niveau_code(codes_pays().get(nom, '')) or 1


def appliquer(country_info: dict) -> dict:
    """Remplace risk_level, risk_regional, risk_updated et risk_source de chaque pays."""
    if not donnees().get('pays'):
        raise SystemExit('data/securite_ca.json absent ou vide : lancer scripts/fetch_securite_ca.py')
    maj = date_releve()
    for nom, info in country_info.items():
        cc = codes_pays().get(nom, '')
        e = fiche_code(cc)
        info['risk_level'] = e['etat'] + 1 if e else 1
        info['risk_regional'] = bool(e and e['regional'])
        info['risk_sans_objet'] = not e
        info['risk_updated'] = maj
        info['risk_source'] = 'Gouvernement du Canada'
        info['risk_cc'] = cc
    return country_info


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

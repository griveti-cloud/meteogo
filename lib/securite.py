"""Niveau de sécurité affiché par MeteoGo : avertissements du ministère allemand des Affaires étrangères.

Source unique : data/securite_aa.json (scripts/fetch_securite_aa.py, données ouvertes de
l'Auswärtiges Amt). Choix de Gilles du 13/12/2026 : l'ancien niveau, déduit par recherche de mots
dans les pages France Diplomatie et figé au 3 août 2026, n'était pas fiable.

Niveaux (le chiffre sert aux filtres, 3 n'est plus utilisé) :
  1 = aucun avertissement de voyage
  2 = avertissement pour certaines zones du pays
  4 = voyages déconseillés dans tout le pays

Conditions de reprise de l'Auswärtiges Amt : information tenue à jour par l'interface et
clairement attribuée au ministère allemand. Chaque affichage nomme donc la source et la date.
"""
import csv
import json
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Territoires sans fiche propre à l'Auswärtiges Amt : fiche de l'État dont ils dépendent.
SOUVERAIN = {'CW': 'NL', 'AW': 'NL', 'BQ': 'NL', 'SX': 'NL', 'PR': 'US', 'VI': 'US', 'GU': 'US',
             'TC': 'GB', 'KY': 'GB', 'GI': 'GB', 'BM': 'GB', 'VG': 'GB', 'AI': 'GB',
             'NC': 'FR', 'PF': 'FR', 'GP': 'FR', 'MQ': 'FR', 'GF': 'FR', 'RE': 'FR', 'YT': 'FR',
             'PM': 'FR', 'BL': 'FR', 'MF': 'FR', 'WF': 'FR', 'CK': 'NZ'}

LIBELLES = {
    'fr': {1: 'Aucun avertissement', 2: 'Avertissement sur certaines zones', 4: 'Voyages déconseillés'},
    'en': {1: 'No travel warning', 2: 'Warning for some areas', 4: 'Travel advised against'},
    'es': {1: 'Sin advertencia', 2: 'Advertencia en algunas zonas', 4: 'Viajes desaconsejados'},
    'de': {1: 'Keine Reisewarnung', 2: 'Teilreisewarnung', 4: 'Reisewarnung'},
}
SOURCE = {
    'fr': 'Ministère allemand des Affaires étrangères, au {d}',
    'en': 'German Federal Foreign Office, as of {d}',
    'es': 'Ministerio alemán de Asuntos Exteriores, a {d}',
    'de': 'Auswärtiges Amt, Stand {d}',
}
MOIS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre',
        'octobre', 'novembre', 'décembre']


def libelle(niveau: int, lang: str = 'fr') -> str:
    n = 4 if niveau >= 3 else max(1, niveau)
    return LIBELLES.get(lang, LIBELLES['en'])[n]


def date_fr(iso: str) -> str:
    if not iso or len(iso) < 10:
        return ''
    a, m, j = iso[:10].split('-')
    return f'{int(j)}{"er" if j == "01" else ""} {MOIS[int(m) - 1]} {a}'


def source(lang: str = 'fr') -> str:
    d = donnees().get('_derniere_modification', '')
    return SOURCE.get(lang, SOURCE['en']).format(d=date_fr(d) if lang == 'fr' else d)


@lru_cache(maxsize=1)
def donnees() -> dict:
    p = ROOT / 'data' / 'securite_aa.json'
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


def niveau_code(cc: str):
    """Niveau pour un code ISO2, ou None si l'Auswärtiges Amt n'a pas de fiche (Allemagne…)."""
    pays = donnees().get('pays', {})
    cc = (cc or '').upper()
    e = pays.get(cc) or pays.get(SOUVERAIN.get(cc, ''))
    return e['niveau'] if e else None


def niveau_pays(nom: str) -> int:
    n = niveau_code(codes_pays().get(nom, ''))
    return n if n else 1


def appliquer(country_info: dict) -> dict:
    """Remplace risk_level, risk_updated et risk_source de chaque pays par les données allemandes."""
    if not donnees().get('pays'):
        raise SystemExit('data/securite_aa.json absent ou vide : lancer scripts/fetch_securite_aa.py')
    maj = donnees().get('_derniere_modification', '')
    for nom, info in country_info.items():
        cc = codes_pays().get(nom, '')
        info['risk_level'] = niveau_code(cc) or 1
        info['risk_updated'] = maj
        info['risk_source'] = 'Auswärtiges Amt (DE)'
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

"""Avertissements saisonniers hors météo (data/avertissements_saisonniers.json).

Ajouté le 20/12/2026 pour la saison des fumées du nord de la Thaïlande (février à avril), signalée
par un lecteur et vérifiée dans la presse thaïlandaise (données du Pollution Control Department).
L'indice de qualité de l'air moyen du mois (CAMS) lisse les pics : Chiang Mai en mars ressort à 62,
alors que les seuils thaïlandais sont dépassés des jours durant. Ces avertissements ne changent aucune note.
"""
import json
from html import escape
from pathlib import Path

_F = Path(__file__).resolve().parent.parent / 'data' / 'avertissements_saisonniers.json'
_DATA = None


def _donnees():
    global _DATA
    if _DATA is None:
        _DATA = {k: v for k, v in json.loads(_F.read_text(encoding='utf-8')).items() if not k.startswith('_')}
    return _DATA


def _sources(a):
    return ' '.join(f'<a href="{escape(s["url"])}" rel="nofollow noopener" target="_blank">{escape(s["titre"])}</a>'
                    for s in a['sources'])


def mois(slug, mi):
    """HTML de l'avertissement pour la fiche du mois mi (0 = janvier), ou ''."""
    out = [a for a in _donnees().values() if slug in a['slugs'] and mi + 1 in a['mois']]
    return ''.join(f'<p class="mg-alerte" role="note"><strong>{escape(a["titre"])}.</strong> '
                   f'{escape(a["texte_mois"])} <span class="mg-alerte-src">Sources : {_sources(a)}</span></p>'
                   for a in out)


def annee(slug):
    """HTML de l'avertissement pour la fiche annuelle, ou ''."""
    out = [a for a in _donnees().values() if slug in a['slugs']]
    return ''.join(f'<p class="mg-alerte" role="note"><strong>{escape(a["titre"])}.</strong> {escape(a["texte_annee"])}</p>'
                   for a in out)

"""Lecture commune des photos des destinations (data/destination_photos.csv).

La colonne photo_url contient soit une adresse complète (Unsplash, Wikimedia
Commons), soit le chemin d'une photo hébergée sur le site, par exemple
« photos/darwin.jpg ». Dans ce second cas, read_photo_rows() la transforme en
adresse complète du site, tirée de la table centrale lib/sites.py : aucune
donnée ne dépend ainsi du domaine.

Tous les générateurs lisent les photos par ce module.
"""
import csv
import re
from pathlib import Path

from lib.sites import asset_url

PHOTOS_CSV = Path(__file__).resolve().parent.parent / 'data' / 'destination_photos.csv'
_ABSOLUTE = re.compile(r'^https?://', re.IGNORECASE)


def resolve_photo_url(value: str) -> str:
    """Adresse complète d'une photo : inchangée si déjà complète, sinon adresse du site."""
    if not value or _ABSOLUTE.match(value.strip()):
        return value
    return asset_url(value.strip())


def read_photo_rows(path=None) -> list:
    """Lignes du fichier des photos, photo_url résolue en adresse complète."""
    rows = []
    with open(path or PHOTOS_CSV, encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            row['photo_url'] = resolve_photo_url(row.get('photo_url', ''))
            rows.append(row)
    return rows


def photo_db(path=None) -> dict:
    """Lignes du fichier des photos, par identifiant de destination (slug_fr)."""
    return {r['slug_fr']: r for r in read_photo_rows(path)}

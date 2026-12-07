#!/usr/bin/env python3
"""Pages rédigées à la main : à propos, FAQ, méthodologie, contact, mentions
légales, confidentialité, widgets, intégration du widget, page 404, et le
manifeste de l'application installable (manifest.json).

Les sources sont dans templates/static/. Les adresses du site y sont des
marqueurs, remplis depuis la table centrale lib/sites.py :
  {{SITE_URL}}       origine du site principal, sans barre finale
  {{SITE_HOST}}      domaine affiché aux visiteurs
  {{CONTACT_EMAIL}}  adresse de contact publique
  {{BRAND_NAME}}     nom de la marque
  {{BRAND_LOGO}}     logo texte (Début<em>Partie</em>Fin)
  {{BRAND_SHORT_NAME}}, {{BRAND_APP_NAME}}  noms de l'application installable

Les pages produites sont écrites à la racine (non versionnées).
À lancer avant apply_indexation.py, qui ajuste ensuite les balises robots et
les liens entre versions linguistiques.

Usage : python3 generate_static_pages.py
"""
import re
from pathlib import Path

from lib.sites import site_url, site_host, CONTACT_EMAIL, BRAND_NAME, BRAND_SHORT_NAME, BRAND_APP_NAME, brand_logo_html

ROOT = Path(__file__).resolve().parent
SRC = ROOT / 'templates' / 'static'
MARKER_RE = re.compile(r'\{\{[A-Z_]+\}\}')


def values() -> dict:
    return {
        '{{SITE_URL}}': site_url(),
        '{{SITE_HOST}}': site_host(),
        '{{CONTACT_EMAIL}}': CONTACT_EMAIL,
        '{{BRAND_NAME}}': BRAND_NAME,
        '{{BRAND_LOGO}}': brand_logo_html(),
        '{{BRAND_SHORT_NAME}}': BRAND_SHORT_NAME,
        '{{BRAND_APP_NAME}}': BRAND_APP_NAME,
    }


def render(text: str) -> str:
    for marker, value in values().items():
        text = text.replace(marker, value)
    unknown = sorted(set(MARKER_RE.findall(text)))
    if unknown:
        raise SystemExit(f'❌ Marqueurs inconnus : {unknown}')
    return text


def main() -> None:
    pages = sorted(SRC.glob('*.html')) + sorted(SRC.glob('*.json'))
    for src in pages:
        # newline='' : octets de fin de ligne conservés tels quels
        with open(src, encoding='utf-8', newline='') as f:
            out = render(f.read())
        with open(ROOT / src.name, 'w', encoding='utf-8', newline='') as f:
            f.write(out)
    print(f'✅ {len(pages)} fichiers générés depuis templates/static/')


if __name__ == '__main__':
    main()

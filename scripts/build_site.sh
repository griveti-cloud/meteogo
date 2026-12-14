#!/usr/bin/env bash
# Génère tout le site publié, à lancer avant chaque publication (test ou production).
# Les pages ne sont pas versionnées : la publication envoie ce que ce script produit.
#
#   bash scripts/build_site.sh
#
# Ordre : pages, puis politique d'indexation (balises robots et hreflang), puis
# plans du site. Les langues publiées viennent de lib/sites.py.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1

etape() {
  local titre="$1"; shift
  local t0=$SECONDS
  echo "── $titre"
  "$@"
  echo "   ($((SECONDS - t0)) s)"
}

etape "Sécurité (gouvernement du Canada)" python3 scripts/appliquer_securite.py
etape "Pages rédigées à la main" python3 generate_static_pages.py
etape "Questions fréquentes" python3 generate_faq.py
etape "Pages pratiques" python3 generate_pratiques.py
etape "Pages pays" python3 generate_pays.py
for L in $(python3 -c "from lib.sites import active_langs; print(' '.join(active_langs()))"); do
  etape "Fiches destinations ($L)" python3 generate_pages.py --lang "$L" --v6
done
etape "Classements" python3 generate_classements.py
etape "Pages piliers" python3 generate_piliers.py
etape "Pages « Où partir en [mois] » et données du moteur" python3 generate_moteur_mois.py
etape "Carte du climat" python3 generate_map.py
etape "Widgets" python3 generate_widgets.py
etape "Application météo (app.html)" python3 generate_index_hub.py
etape "Accueil et page Destinations" python3 generate_accueil.py

# Données lues par l'application (core.js, bandeau météo) : data/ n'est pas
# publié (.assetsignore) ; le Worker sert /data/monthly.json et
# /data/suggestions.json depuis ce dossier.
mkdir -p donnees
cp data/monthly.json data/suggestions.json donnees/

etape "Politique d'indexation" python3 apply_indexation.py
etape "Plans du site" python3 generate_sitemaps.py

etape "Version en ligne (version.json)" python3 scripts/ecrire_version.py
echo "✅ Site généré : $(find . -name '*.html' -not -path './templates/*' -not -path './node_modules/*' -not -path './.git/*' | wc -l) pages HTML"

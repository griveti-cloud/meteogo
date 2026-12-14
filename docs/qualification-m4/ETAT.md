# État des investigations (fichier de reprise)

Dernière mise à jour : 14/12/2026. Commande : contre-analyse GPT du 14/12/2026 transmise par Gilles (lots 1 à 6).
Décisions du 14/12 appliquées : plafond de froid, une seule pénalité d'humidité (rapport.md §9).
Règle : aucune modification de la formule M4, de ses pondérations ou de ses seuils sans arbitrage de Gilles.

| Lot | État | Preuves | Reste à faire |
|---|---|---|---|
| 1. Corrections rapides | fait | data_version.json (14/12), dest-map.js versionné + contrôle « scripts sans ?v= », CSP complète des pages intégrables + contrôle, en-tête de scoring.py, version.json (commit, données, moteur) + contrôle après publication | vérifier en production |
| 2. Qualification mathématique | fait | tests/test_m4_proprietes.py (bloquant), scripts/qualification_m4.py, rapport.md §1 à 4 | arbitrages §9 du rapport |
| 3. Données manquantes | fait (qualité de l'air, quarantaine levée le 14/12) | data/aqi_complement.json, data/quarantaine.json, rapport.md §5 et §9 | qualité de l'air sur plusieurs années |
| 4. Validation climatologique | partielle | rapport.md §6 (température, 518 destinations, par strate) | seconde source d'observations sur 2016-2025 (GHCN, Meteostat) ; jours de pluie et soleil ; îles à part |
| 5. Validation touristique | faite (44 attentes) | docs/qualification-m4/attentes_touristiques.json (commit 4fb1fe4, avant les notes), rapport.md §7 | élargir le panel, faire relire les attentes par une source climatologique |
| 6. Cohérence | faite | scripts/coherence_notes.py, coherence.json, rapport.md §8 | décision sur la montagne et la note plage |

Différé par Gilles (non validé) : consentement aux traceurs, mentions légales.

## Pour reprendre
1. `bash scripts/build_site.sh` puis `python3 scripts/coherence_notes.py`
2. `python3 scripts/qualification_m4.py` (régénère resultats.json et les graphiques)
3. `python3 -m pytest -q tests`

## Vraisemblance des données (14/12/2026, soir)
Trouvé en vérifiant Tokyo pour la page « climat ingrat » : des valeurs fausses mais dans les bornes.
- Repérage : 49 destinations ; comparaison à ERA5 2021-2025 (`data/vraisemblance.json`).
- Corrigé depuis ERA5 2016-2025 (`scripts/corriger_vraisemblance.py`) : point de rosée de Tokyo, Toulouse, Venise, Varanasi, Vail ; soleil de Florence, Kandy, Rishikesh, Bakuriani (divisé par 30 environ : erreur d'unité), Lake District, Wild Atlantic Way. 82 notes changent (Florence : 0 → 5 bons mois ; Kandy 2 → 9).
- Gardé (station plus fiable qu'ERA5) : soleil d'El Hierro et de La Paz.
- Corse, La Réunion : point de rosée conforme à ERA5 mais point de grille peu représentatif de la côte (non corrigé).
- Reste à faire : comparaison ERA5 de tout le catalogue (pas seulement des destinations repérées), par un workflow GitHub (quotas Open-Meteo).

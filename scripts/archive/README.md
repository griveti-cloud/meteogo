# Scripts archivés (13/12/2026)

Scripts qu'aucun workflow, aucune étape de `scripts/build_site.sh` ni aucun autre script en service
ne lance. Gardés pour l'historique ; ne pas les relancer tels quels (chemins relatifs prévus pour
leur ancien emplacement).

| Famille | Fichiers | Pourquoi archivés |
|---|---|---|
| Corrections ponctuelles de textes | `patch_avis_batch*.py`, `rewrite_batch*_clean.py`, `fill_hero_subs_105.py`, `apply_hero_fixes.py`, `apply_affiliate_block.py` | Appliquées une fois, résultat déjà dans les données |
| Ajouts de destinations anciens | `add_100_destinations.py`, `add_105_destinations.py`, `fetch_missing_49.py`, `fetch_new_destinations.py` | Remplacés par `scripts/climat_nouvelles_destinations.py` et `scripts/integrer_nouvelles_destinations.py` |
| Ancien moteur de note | `recompute_scores.py`, `refetch_precip.py`, `refetch_sun_highlat.py`, `fetch_climate.py` | Écrivaient la note de l'ancien moteur ; la note est celle de MeteoScore M4 (`scripts/recompute_scores_m4.py`) |
| Héritage bestdateweather | `generate_vercel_redirects.py`, `run_editorial.py`, `run_editorial_batch.py`, `generate_email.py`, `fetch_climate_trend.py` (remplacé par `fetch_climate_trend_v2.py`) | Hébergement Vercel abandonné, textes déjà générés, courriel non repris |
| Ancien niveau de sécurité | `fetch_travel_advisories.py` | Déduisait le niveau par recherche de mots dans les pages France Diplomatie : peu fiable (Japon entier en « vigilance renforcée » à cause de la zone de Fukushima). Remplacé par `scripts/fetch_securite_aa.py` et `lib/securite.py` |
| Sécurité, ministère allemand (13/12/2026) | `fetch_securite_aa.py` | Le site de l'Auswärtiges Amt filtre les robots : pas de relevé automatique possible. Remplacé le 14/12/2026 par `scripts/fetch_securite_ca.py` (gouvernement du Canada) |

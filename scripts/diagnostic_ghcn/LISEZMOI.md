# Jours de pluie comptés sur les stations NOAA (GHCN-Daily) : diagnostic du 15/12/2026

Aucune donnée du site n'est modifiée.

- `ghcn_jours.py ID [début fin]` : part des jours >= 1 mm par mois (valeurs rejetées par le contrôle qualité NOAA exclues ; mois retenu s'il a au moins 80 % de jours renseignés ; au moins 5 années par mois).
- `ghcn_proche.py` : stations actives 2016-2025 proches d'un point (hors réseau bénévole CoCoRaHS). Nécessite ghcnd-stations.txt et ghcnd-inventory.txt dans /tmp/ghcn.
- `docs/diagnostic-ghcn/validation_normales.json` : 117 villes à normale publiée ; écart médian 1,8 point (modèle actuel 4,2).
- `docs/diagnostic-ghcn/stations_retenues.json` : 131 destinations aujourd'hui modélisées avec une station à 15 km au plus et 150 m de dénivelé au plus.

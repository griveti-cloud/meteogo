# MeteoScore M4 : formule exacte (rétro-ingénierie du code actif, 14/12/2026)

Mise à jour du 14/12/2026 après les décisions de Gilles : pénalité « point de rosée » retirée (l'humidité ne compte plus qu'une fois, par la « chaleur humide ») ; plafond de froid ajouté.

Source de vérité : `scoring.py`, fonctions `meteoscore_m4`, `_brut_m4`, `_courbe_m4`, `penalite_chaleur_m4`, `classe_m4` et les fonctions qu'elles appellent. Version en ligne : `moteur` dans `/version.json` (empreinte du code et des réglages).

## 1. Variables d'entrée (une ligne de `data/climate.csv` = une destination × un mois)

| Variable | Colonne | Unité | Source | Absente ? |
|---|---|---|---|---|
| Température maximale | `tmax` | °C, moyenne des maximales du mois | ERA5 2016-2025, recalée sur la station proche quand l'écart propre dépasse 1,5 °C (58 destinations) | jamais |
| Jours de pluie | `rain_pct` | % de jours du mois avec ≥ 1 mm | ERA5, recalibré sur 318 stations (8/10/2026) | jamais |
| Soleil | `sun_h` | h/jour | ERA5 corrigé (42 stations) | jamais |
| Quantité de pluie | `precip_mm` | mm/jour, moyenne du mois | ERA5 | jamais ; ignorée pour les 5 destinations en quarantaine |
| Point de rosée | `dew_point_mean` | °C | ERA5 | jamais |
| Qualité de l'air | `aqi_mean` | indice européen EAQI (CAMS, Open-Meteo), moyenne horaire de 2024 | Open-Meteo Air Quality | renseignée partout depuis le 14/12/2026 |

## 2. Indice brut (0 à 1 environ)

```
pluie_effective = rain_pct × facteur(precip_mm)                  plafonnée à 100
   facteur : 0,60 → 0,85 de 0 à 2 mm/j ; 0,85 → 1 de 2 à 5 ; 1 de 5 à 10 ; 1 → 1,15 de 10 à 20 ; 1,15 → 1,25 de 20 à 40 (plafond)
   quantité absente : facteur 1 (équivaut à 5-10 mm/j)

confort(tmax) = t_ideal(tmax) jusqu'à 40 °C, puis 0,05 → 0 de 40 à 42 °C
   t_ideal : 0 sous 5 °C ; 0 → 0,3 de 5 à 14 ; 0,3 → 0,8 de 14 à 22 ; 0,8 → 1 de 22 à 28 ;
             1 → 0,9 de 28 à 31 ; 0,9 → 0,6 de 31 à 34 ; 0,6 → 0,25 de 34 à 37 ; 0,25 → 0,05 de 37 à 40

base = 0,40 × confort + 0,35 × (1 − pluie_effective/100) + 0,25 × min(1, sun_h/15)

pénalités (soustraites de la base, résultat plancher 0) :
   (point de rosée : retirée le 14/12/2026)
   air très sec     : (0 à 0,10 selon l'humidité relative < 30 %) × rampe (tmax−25)/4 bornée à [0, 1]
   fortes pluies    : 0 sous 15 mm/j ; 0 → 0,10 de 15 à 25 ; 0,10 → 0,25 de 25 à 40 ; 0,25 → 0,35 de 40 à 80 (plafond)

indice = max(0, base − pénalités) − chaleur − chaleur humide
   chaleur          : 0 → 0,20 de 33 à 38 °C (plafond)
   chaleur humide   : rampe (tmax−26)/4 × min(0,10, (rosée−20)/4 × 0,10)   si tmax > 26 et rosée > 20
```

## 3. Note sur 10

```
courbe à nœuds fixes (interpolation linéaire, bornée) :
   indice 0 → 0 ; 0,10 → 0,5 ; 0,35 → 3,5 ; 0,55 → 5,4 ; 0,75 → 8,4 ; 0,95 → 10
note = arrondi à 0,1 de min( max(0, courbe(indice) − pénalité air × 10), plafond froid )
   plafond froid : max(1 ; 1 + 0,6 × tmax) → 1 à 0 °C et en dessous, 4 à 5 °C, 7 à 10 °C, sans effet dès 15 °C
   pénalité air : 0 jusqu'à EAQI 60 ; 0 → 0,08 de 60 à 120 (plafond) → au plus −0,8 point
classe = rec si note ≥ 7 ; mid si ≥ 4 ; avoid sinon
« bon mois » (couleur verte, listes) = note ≥ 7,6 (lib/charte.BON)
```

## 4. Valeurs absentes

| Variable absente | Comportement | Risque |
|---|---|---|
| quantité de pluie | facteur 1 et aucune pénalité fortes pluies : équivaut à 5-10 mm/j | avantage si la vraie valeur dépasse 10 mm/j ; aucun cas depuis la levée de la quarantaine (14/12/2026) |
| point de rosée | aucune pénalité « chaleur humide » ni « air très sec » | avantage ; aucun cas dans le catalogue |
| qualité de l'air | aucune pénalité | avantage ; corrigé le 14/12/2026 (94 destinations complétées) |
| température, jours de pluie, soleil | erreur | contrôlé : aucun cas (tests/test_m4_proprietes.py) |

## 5. Où la note est utilisée

| Surface | Note affichée | Source |
|---|---|---|
| Fiches mensuelles et annuelles (hors montagne), titres, descriptions, données structurées, FAQ | M4 | climate.csv |
| Moteurs « Où partir » et par dates, carte, pages pays, widgets (hors montagne) | M4 | climate.csv |
| Fiches de montagne (en tête) et widgets de montagne | note d'activité : max(ski, randonnée) du mois | `compute_ski_score` (avec altitude, glacier, saison), `compute_hiking_score` |
| Plage (moteur « plage », classements, bandeau plage des fiches annuelles) | note plage | colonne `beach_score` (`raw_beach_score`, vagues comprises), contrôlée par `scripts/recompute_beach.py` (bloquant) |
| Profils de la carte (frais, chaud, humide) | notes de profil | `profile_score` dans generate_map.py |

L'ancien moteur (`compute_scores`, classes, min-max) tourne encore dans `lib/v6_adapter.py` pour des champs annexes, mais sa note est remplacée par celle de climate.csv avant tout affichage (`_notes_publiees`). Vérification : `scripts/coherence_notes.py` (0 écart sur toutes les surfaces hors montagne au 14/12/2026).

## 6. Garde-fous

- `scripts/recompute_scores_m4.py` (bloquant avant publication) : les 9 492 notes publiées sont égales au recalcul.
- `tests/test_m4_proprietes.py` (bloquant) : bornes, continuité, monotonie, indépendance du catalogue, arrondi, classes, complétude des données.
- `scripts/verifier_vraisemblance.py --controle` (bloquant, depuis le 14/12/2026) : les destinations dont le point de rosée ou le soleil sort de l'ordinaire (humidité relative selon le climat, soleil selon la latitude, écart avec les voisines) doivent être confirmées par ERA5 ou justifiées (`data/vraisemblance.json`).
- `scripts/qualification_m4.py` : distributions, sensibilité, interactions, attentes touristiques (rapport, non bloquant).

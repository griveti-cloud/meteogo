# Qualification du MeteoScore M4 : rapport du 14/12/2026

Commande de Gilles (contre-analyse GPT du 14/12/2026), lots 1 à 6. Tous les chiffres viennent de scripts du dépôt, relançables :
`python3 -m pytest tests/test_m4_proprietes.py`, `python3 scripts/qualification_m4.py`, `python3 scripts/coherence_notes.py` (après construction).
Résultats bruts : `resultats.json`, `coherence.json`. Formule : `methodologie-m4.md`. État : `ETAT.md`.

Légende : **[DÉMONTRÉ]** reproduit par un script ; **[RISQUE]** possible, non démontré ; **[CORRIGÉ]** corrigé et vérifié ; **[NON TERMINÉ]**.

## 1. Validité informatique et mathématique (lots 1 et 2 B)

| Propriété | Résultat |
|---|---|
| Reproductibilité | [DÉMONTRÉ] 9 492 / 9 492 notes égales au recalcul ; une note faussée bloque la publication (code 1) |
| Bornes 0-10, valeurs extrêmes (−60 à 60 °C, 500 mm/j, EAQI 500) | conforme |
| Continuité (pas de 0,01 sur chaque variable, 60 situations) | conforme : aucun saut > 0,05 point |
| Monotonie : jours de pluie, soleil, quantité de pluie, pollution | conforme |
| Monotonie thermique : sous 22 °C (le chaud aide), au-delà de 33 °C (le chaud nuit) | conforme |
| Monotonie entre 22 et 28 °C | **[DÉMONTRÉ] non conforme par air très humide** : avec un point de rosée ≥ 21 °C, passer de 26 à 28 °C fait perdre jusqu'à 0,45 point (l'humidité pèse plus que le gain de confort). 252 mois réels sont dans cette zone. Défendable (la chaleur humide est moins agréable) mais non documenté jusqu'ici : test marqué « échec attendu » |
| Indépendance du catalogue | conforme : une note ne dépend que du mois |
| Classe et arrondi | conforme sur les 9 492 mois |
| Données complètes | conforme depuis le complément de qualité de l'air (lot 3) |

## 2. Sensibilité (lot 2 C), sur les 9 492 mois

| Perturbation | Écart moyen | 95 % des mois | Classe change | « Bon mois » change | Top 20 inchangé |
|---|---|---|---|---|---|
| Température ±1 °C | 0,27 à 0,29 | 0,7 à 0,8 | 7 à 8 % | 4,5 à 5 % | 68 à 73 % |
| Température ±2 °C | 0,52 à 0,60 | 1,4 à 1,7 | 15 à 18 % | 10 % | 46 à 53 % |
| Point de rosée ±1 °C | 0,06 à 0,07 | 0,4 | 2 % | 1 % | 90 à 94 % |
| Jours de pluie ±5 points | 0,16 à 0,17 | 0,3 | 4,6 % | 3 % | 89 à 95 % |
| Quantité de pluie ±10 % | 0,02 | 0,1 | 0,5 % | 0,2 % | 99 % |
| Soleil ±0,5 h | 0,10 | 0,2 | 2,5 % | 1,7 % | 86 à 88 % |
| Qualité de l'air ±10 | 0,01 | 0,1 | 0,1 à 0,4 % | 0,2 % | 95 % |

**La température domine** : sans elle, la corrélation des classements mensuels tombe à 0,70 et 38 % du top 20 seulement reste ; sans soleil 0,99, sans pluie 0,97, sans point de rosée 0,96, sans quantité de pluie ou pollution 0,999. Entre 33 et 38 °C, la note perd en moyenne 0,92 point par degré (« falaise de chaleur ») : d'où des sauts d'un mois à l'autre comme Agra mars 8,5 → avril 2,2 ou Marrakech juin 8,9 → juillet 3,2.

## 3. Interactions (lot 2 C)

| Interaction | Constat |
|---|---|
| Chaleur × humidité | [DÉMONTRÉ] **double pénalisation** : 2 136 mois (22,5 %) cumulent la pénalité « point de rosée » (−0,58 point en moyenne) et la pénalité « chaleur humide » ajoutée par M4 (−0,74). À elle seule, la seconde fait perdre le statut « bon mois » à 273 mois (Cotonou janvier 8,3 → 7,3, Lomé, Phuket février 6,4) |
| Jours × quantité de pluie | 96 mois où une forte quantité compte deux fois (pluie effective majorée et pénalité fortes pluies) : −0,63 point en moyenne. Faible périmètre |
| Pluie × soleil | Corrélées dans les données (rang −0,60) mais pas dans la formule : pas de double compte mécanique |
| Chaleur × soleil | Une heure de soleil en plus rapporte autant à 35 °C et plus (+0,19) qu'à 25 °C (+0,18) : le soleil n'est pas dévalorisé en canicule. Effet petit |
| Arrondi × seuils | 170 à 190 mois à moins de 0,05 point de chacun des seuils 4 ; 7 ; 7,6 |

## 4. Distributions (lot 2 D)

Moyenne 6,24, médiane 6,3 ; 4 026 mois « recommandés » (≥ 7), 3 330 « bons mois » (≥ 7,6). Pic anormalement chargé entre 8,5 et 9 (1 196 mois, contre 700 de part et d'autre) : la courbe tasse le haut du classement. Saturations : 7 mois à 0 (Dubaï août, Koweït, Bahreïn…), aucun à 10. Par région : Afrique et îles atlantiques ≈ 7,5 ; Europe 5,7 (hivers) ; Asie 5,9 (moussons). Par climat de Köppen : aride 7,2 ; tropical 6,7 ; tempéré 6,4 ; continental 5,1 ; montagne 4,8 (note générale, le ski est noté à part).

## 5. Données manquantes (lot 3)

- [CORRIGÉ] **Qualité de l'air** : 94 destinations sans valeur, dont 100 % de la région « autres pays » (49) et 23 européennes : le biais était bien régional. Complétées avec la même source, le même indice (EAQI européen) et la même année (2024) que les 697 autres ; toutes les heures valides. Médiane 33 contre 30 pour les autres. 51 mois dépassent le seuil de pénalité ; 37 notes baissent (au plus −0,8 : Nouakchott, N'Djamena, poussières sahariennes) ; aucun « bon mois » perdu. Provenance : `data/aqi_complement.json`.
- [RISQUE] La qualité de l'air vient d'une seule année (2024) alors que le climat couvre 2016-2025.
- [NON TERMINÉ] **Quarantaine** (Funafuti, Majuro, Palikir, Palau, Santa Fe) : l'historique quotidien est en cours de collecte (GitHub, lancé le 14/12). Avantage actuel lié à la valeur manquante : +0,1 point si la vraie pluie vaut 12 mm/j, jusqu'à +0,8 à 20 mm/j.

## 6. Validation climatologique (lot 4)

Températures maximales, 518 destinations à moins de 30 km d'une station validée par coordonnées, normales 1991-2020 (Wikipédia).

| Strate | ERA5 brut − station : biais / MAE / RMSE (°C) | Publié − station |
|---|---|---|
| Toutes | −0,75 / 1,35 / 1,82 | −0,66 / 1,15 / 1,47 |
| Côtières | −0,96 / 1,37 / 1,88 | −0,79 / 1,09 / 1,36 |
| Tropicales | **−1,48** / 1,66 / 2,12 | −1,13 / 1,30 / 1,55 |
| Arides | −0,65 / 1,19 / 1,57 | −0,63 / 0,98 / 1,20 |
| Montagne | −0,11 / 1,69 / 2,25 | identique |
| ≥ 60° de latitude (7 destinations) | −1,21 / 1,39 / 1,89 | identique |

[DÉMONTRÉ] ERA5 est plus froid que les stations, surtout sous les tropiques. Comme les normales datent de 1991-2020 et le climat de 2016-2025 (plus chaud), le vrai biais froid est probablement plus fort. Avec une sensibilité de 0,28 point par degré, M4 surestime vraisemblablement le confort des mois chauds. [RISQUE] La colonne « publié » n'est pas une validation indépendante (le recalage utilise ces stations). [NON TERMINÉ] Une validation indépendante demande une seconde source d'observations (GHCN, Meteostat) sur la même période, et les mêmes contrôles pour les jours de pluie et le soleil.

## 7. Validation touristique (lot 5)

44 attentes écrites avant de consulter les notes (commit 4fb1fe4 ; réserve : j'avais vu plus tôt la note de juillet du Caire). **40 conformes, 4 non conformes** :

| Attente | Observé | Lecture |
|---|---|---|
| Astana janvier ≤ 1 (−10 à −15 °C) | 3,6 | **froid sans plancher** |
| Montréal janvier ≤ 2 (−6 °C) | 3,1 | idem |
| La Paz, meilleur mois ≤ 6,5 | 6,8 | idem, à la marge |
| Phuket février ≥ 7 (haute saison) | 6,4 | double pénalité d'humidité |

[DÉMONTRÉ] **Froid sans plancher** : sous 5 °C, le confort vaut 0, mais un mois sec et ensoleillé garde jusqu'à 0,6 d'indice par la pluie et le soleil. Sur 242 mois à 0 °C ou moins, 146 ont 3/10 ou plus ; Mongolie février (−9 °C) : 4,5/10, autant que Singapour en mousson.

## 8. Cohérence entre surfaces (lot 6)

| Surface | Écarts avec climate.csv |
|---|---|
| Fiches mensuelles (note, titre, description, données structurées, bandeau), fiches annuelles, pages pays, carte, moteurs, couleurs | 0 sur plus de 270 000 comparaisons (hors montagne) |
| Widgets de montagne | [CORRIGÉ] 532 écarts : le widget calculait la note de ski sans l'altitude ni la saison. Aligné sur la fiche : 0 écart |
| Année du titre / données structurées | [CORRIGÉ] 8 492 fiches mensuelles annonçaient « avril 2027 » dans le titre et « Avril 2026 » dans les données structurées |
| Montagne (104 destinations) | [RISQUE] trois notes coexistent par conception : note générale M4 (carte, moteurs, pages pays, bandeau annuel), note d'activité en tête de la fiche mensuelle (ski ou randonnée), et sur une page donnée le bandeau des 12 mois suit l'activité de ce mois (en janvier à Chamonix, juillet apparaît à 1,0 en ski, alors que sa propre page affiche 7,7 en randonnée) |
| Note plage | [DÉMONTRÉ] **non reproductible** : 3 436 des 4 020 valeurs ne correspondent à aucune combinaison des données actuelles (ancienne version des données) ; recalculer avec la formule actuelle change la note de 0,23 en moyenne, jusqu'à +2 (La Réunion, après recalage des températures) |
| Langues | sans objet : seul le français est publié |

## 9. Décisions de Gilles du 14/12/2026 et leur effet (site de test)

| Décision | Mise en œuvre | Effet mesuré |
|---|---|---|
| 1B. Plafond de froid | `meteoscore_m4` : note ≤ max(1 ; 1 + 0,6 × tmax) | 465 mois ; aucun mois glacial au-dessus de 1/10 (Mongolie février 4,5 → 1,0 ; Astana janvier 3,6 → 1,0) ; aucun mois au-dessus de 10 °C touché |
| 2B. Une seule pénalité d'humidité | pénalité « point de rosée » retirée de `_brut_m4` ; reste la « chaleur humide » | Phuket février 6,4 → 7,4 ; Cotonou janvier 7,3 → 8,0 ; Singapour juin 4,9 → 5,4 ; Dubaï août 0 → 1,7 |
| Ensemble 1B + 2B (+ quarantaine) | `scripts/recompute_scores_m4.py --apply` | 3 097 notes changent (524 destinations, +0,2 en moyenne) ; 207 « bons mois » gagnés, 0 perdu ; 381 changements de classe ; attentes touristiques 43 / 44 (reste La Paz, meilleur mois 6,8) |
| 3. Note plage | `scripts/recompute_beach.py` (bloquant), vagues comprises (variante la plus proche des valeurs publiées : écart 0,23 contre 0,70 sans) | 3 632 valeurs mises à jour ; écart moyen 0,23, 95 % sous 0,5 ; La Réunion décembre +2,0, La Palma août −1,4 ; 41 « bons mois plage » gagnés, 130 perdus |
| 7. Quarantaine | `scripts/corriger_quarantaine.py` : moyennes de precip_daily 2016-2025 (3 653 jours chacune) | Funafuti, Majuro, Palikir : valeurs stockées absurdes (1 800 à 3 800) remplacées par 5 à 15 mm/j ; Palau et Santa Fe : mm par mois convertis en mm par jour ; quarantaine vide |
| 4. Montagne | maquette (`maquette-montagne.patch`, non appliquée) : titre « Note de ski / de randonnée, mois par mois » au-dessus du bandeau | en attente de validation |
| 5. Biais d'ERA5 | rien (attendre une seconde source) | |
| 6. Entre 26 et 28 °C | accepté, documenté (test « échec attendu ») | |

Réserve : les attentes touristiques ayant servi à comparer les options sont les miennes ; 43 / 44 ne prouve pas que M4 est juste, seulement qu'il n'a plus les défauts que ces attentes détectaient.

"""Seuils de lecture des notes : contrat unique (audit « Excellence » du 15/12/2026, AR2).

Seuils PUBLICS (affichés, légendes, « bon mois », couleurs des fiches et du moteur) :
  EXCELLENT = 8,6 ; BON = 7,6 (« bon mois ») ; MOYEN = 5 (en dessous : défavorable).
Seuils INTERNES (hérités, jamais affichés comme verdict) : classe rec / mid / avoid de climate.csv
  (scoring.classe_m4) et pastilles des anciens gabarits : 7 et 4.
Les scripts du navigateur (js/date-engine.js, js/annual-engine.js) reprennent les seuils publics en dur :
tests/test_seuils.py vérifie qu'ils sont identiques à ceux-ci.
"""
EXCELLENT = 8.6
BON = 7.6
MOYEN = 5.0
CORRECT = 6.3     # nuance « mois correct » (fiche mensuelle, grille annuelle)
FAIBLE = 3.5      # nuance de couleur la plus basse de la grille annuelle
INTERNE_REC = 7.0
INTERNE_MID = 4.0


def ton(note: float) -> str:
    """Classe de couleur publique : n-bon, n-moyen ou n-faible."""
    return 'n-bon' if note >= BON else ('n-moyen' if note >= MOYEN else 'n-faible')

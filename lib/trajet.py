"""Trajet proche ou lointain : distance affichée en km, ou temps de vol estimé.

Règle (demande de Gilles du 25/12/2026) : on affiche la distance quand la destination est à moins de 800 km,
sur la même terre ferme que le départ et sans plus de 150 km de mer en ligne droite ; sinon le temps de vol
direct estimé. On y va alors en train ou en voiture ; au-delà, ou pour une île, en avion ou en bateau.

- Terre et mer : data/masque_terre.json (scripts/masque_terre.py), cases de 0,25° de -30 à 60 °E et de 20 à
  72 °N. Hors de cette zone, seul le seuil de 800 km s'applique.
- Même terre ferme : cases de terre reliées (8 voisines) depuis le départ. Le Pas-de-Calais, Gibraltar ou le
  Grand Belt restent franchissables ; la Corse, les Baléares, la Sardaigne, l'Irlande ne le sont pas.
- Mer en ligne droite : écarte les côtes reliées par un long détour (Marseille-Alger : 335 km de mer).
Exemples vérifiés le 25/12/2026 : Paris-Londres 343 km (proche), Marseille-Ajaccio (vol),
Barcelone-Palma (vol), Barcelone-Avoriaz 649 km (proche), Paris-Dublin (vol).
Même calcul dans js/date-engine.js et js/accueil.js (trajetProche).
"""
import base64
import json
import math
from pathlib import Path

PROCHE_KM = 800
MER_DROITE_KM = 150
PAS_KM = 5

_M = json.loads((Path(__file__).resolve().parent.parent / 'data' / 'masque_terre.json').read_text(encoding='utf-8'))
_BITS = base64.b64decode(_M['bits'])
_W, _H = _M['largeur'], _M['hauteur']
_COMP = {}


def _case(la, lo):
    return math.floor((la - _M['lat0']) / _M['pas']), math.floor((lo - _M['lon0']) / _M['pas'])


def _dedans(j, i):
    return 0 <= j < _H and 0 <= i < _W


def _terre_c(j, i):
    k = j * _W + i
    return bool(_BITS[k >> 3] & (0x80 >> (k & 7)))


def terre(la, lo):
    j, i = _case(la, lo)
    return True if not _dedans(j, i) else _terre_c(j, i)


def _case_terre(la, lo):
    """Case de terre du lieu, ou la plus proche à deux cases près (côte grossière) ; None si hors zone ou en mer."""
    j0, i0 = _case(la, lo)
    if not _dedans(j0, i0):
        return None
    for r in range(3):
        for dj in range(-r, r + 1):
            for di in range(-r, r + 1):
                j, i = j0 + dj, i0 + di
                if max(abs(dj), abs(di)) == r and _dedans(j, i) and _terre_c(j, i):
                    return j * _W + i
    return None


def _composante(k0):
    if k0 in _COMP:
        return _COMP[k0]
    vu, pile = {k0}, [k0]
    while pile:
        k = pile.pop()
        j, i = divmod(k, _W)
        for dj in (-1, 0, 1):
            for di in (-1, 0, 1):
                a, b = j + dj, i + di
                if _dedans(a, b) and _terre_c(a, b):
                    n = a * _W + b
                    if n not in vu:
                        vu.add(n)
                        pile.append(n)
    for k in vu:
        _COMP[k] = vu
    return vu


def mer_droite(la1, lo1, la2, lo2, km):
    """Plus longue suite de mer, en km, sur la ligne droite (points tous les PAS_KM km)."""
    n = max(1, math.ceil(km / PAS_KM))
    pas, eau, pire = km / n, 0.0, 0.0
    for s in range(n + 1):
        t = s / n
        if terre(la1 + (la2 - la1) * t, lo1 + (lo2 - lo1) * t):
            eau = 0.0
        else:
            eau += pas
            pire = max(pire, eau)
    return pire


def carte():
    """La carte telle que la lisent js/date-engine.js et js/accueil.js."""
    return {k: _M[k] for k in ('lon0', 'lat0', 'pas', 'largeur', 'hauteur', 'bits')}


def proche(la1, lo1, la2, lo2, km):
    if km >= PROCHE_KM:
        return False
    a, b = _case_terre(la1, lo1), _case_terre(la2, lo2)
    if a is None or b is None:            # hors de la carte : seul le seuil de distance compte
        return True
    if b not in _composante(a):
        return False
    return mer_droite(la1, lo1, la2, lo2, km) <= MER_DROITE_KM

"""Carte terre et mer en cases de 0,25° (Europe, Maghreb, Proche-Orient), pour repérer une traversée de mer.

Pourquoi (demande de Gilles du 25/12/2026) : sous 800 km, MeteoGo affiche la distance plutôt qu'un temps de vol,
parce qu'on y va en train ou en voiture. Ce n'est plus vrai quand le trajet traverse la mer (Corse, Baléares,
Sardaigne, Afrique du Nord, Irlande) : on y va en avion ou en bateau. lib/trajet.py et js lisent cette carte.

Source : Natural Earth 1:10m, terres et petites îles (domaine public),
https://github.com/nvkelso/natural-earth-vector, geojson/ne_10m_land.geojson et
geojson/ne_10m_minor_islands.geojson, lus dans le dossier passé en argument (non versionnés).
Une case est « terre » si elle touche une terre : les détroits étroits (Pas-de-Calais, Gibraltar, Messine,
Grand Belt) restent franchissables, comme par le tunnel, le pont ou le bac court.

Coupure ajoutée à la main : le canal du Nord (20 km entre l'Écosse et l'Irlande du Nord, bac seulement),
sinon l'Irlande serait reliée par la terre à la Grande-Bretagne et Dublin passerait pour « proche » de Paris.

Usage : python3 scripts/masque_terre.py /chemin/vers/natural_earth
Écrit data/masque_terre.json : lon0, lat0 (coin sud-ouest), pas, largeur, hauteur, bits en base64
(ligne par ligne du sud au nord, bit de poids fort en premier, 1 = terre).
"""
import base64
import json
import sys
from pathlib import Path

from shapely.geometry import box, shape
from shapely.ops import unary_union
from shapely.prepared import prep

ROOT = Path(__file__).resolve().parent.parent
LON0, LAT0, PAS, LARG, HAUT = -30.0, 20.0, 0.25, 360, 208     # -30 à 60 °E, 20 à 72 °N
COUPURES = [(54.5, 55.0, -6.0, -5.25), (55.0, 56.0, -6.75, -5.5)]   # canal du Nord et îles voisines (Rathlin, Islay) : lat min, lat max, lon min, lon max


def main(dossier):
    geoms = []
    for nom in ('ne_10m_land.geojson', 'ne_10m_minor_islands.geojson'):
        g = json.loads((Path(dossier) / nom).read_text(encoding='utf-8'))
        zone = box(LON0 - 1, LAT0 - 1, LON0 + LARG * PAS + 1, LAT0 + HAUT * PAS + 1)
        geoms += [s.intersection(zone) for s in (shape(f['geometry']) for f in g['features']) if s.intersects(zone)]
    terre = prep(unary_union(geoms))
    bits = bytearray((LARG * HAUT + 7) // 8)
    n = 0
    for j in range(HAUT):
        for i in range(LARG):
            lo, la = LON0 + i * PAS, LAT0 + j * PAS
            coupe = any(a <= la < b and c <= lo < d for a, b, c, d in COUPURES)
            if not coupe and terre.intersects(box(lo, la, lo + PAS, la + PAS)):
                k = j * LARG + i
                bits[k >> 3] |= 0x80 >> (k & 7)
                n += 1
    out = {'_source': 'Natural Earth 1:10m (domaine public), scripts/masque_terre.py',
           'lon0': LON0, 'lat0': LAT0, 'pas': PAS, 'largeur': LARG, 'hauteur': HAUT,
           'bits': base64.b64encode(bytes(bits)).decode('ascii')}
    (ROOT / 'data' / 'masque_terre.json').write_text(json.dumps(out) + '\n', encoding='utf-8')
    print(f'{n} cases de terre sur {LARG * HAUT}')


if __name__ == '__main__':
    main(sys.argv[1])

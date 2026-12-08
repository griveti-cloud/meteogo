"""Produit les polices hébergées de l'accueil (fonts/*.woff2), réduites aux caractères du français.

Usage : python3 scripts/build_fonts.py BALOO2_VARIABLE.ttf DOSSIER_INTER_OTF
  BALOO2_VARIABLE.ttf : « Baloo2[wght].ttf » de Google Fonts (licence SIL OFL 1.1)
  DOSSIER_INTER_OTF   : dossier contenant Inter-Regular.otf, Inter-Bold.otf et
                        Inter-ExtraBold.otf (Inter, licence SIL OFL 1.1)
Dépendances (hors CI) : fonttools, brotli.

Baloo 2 est figée en graisse 800 (titres et phrase-moteur, police du logo).
Les mentions de droit d'auteur et de licence restent dans chaque fichier
(table « name »), comme le permet la licence OFL. Après un changement,
generate_accueil.py met à jour la version (?v=) des adresses.
"""
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'fonts'
UNICODES = ('U+0020-007E,U+00A0-00FF,U+0152-0153,U+0178,U+2009,U+202F,U+2013-2014,U+2018-201A,'
            'U+201C-201E,U+2022,U+2026,U+2039-203A,U+20AC,U+2192,U+2212')


def build(src, dst, axes=None):
    font = TTFont(src, recalcTimestamp=False)  # fichiers reproductibles
    if axes:
        font = instancer.instantiateVariableFont(font, axes)
    opts = subset.Options()
    opts.flavor = 'woff2'
    opts.layout_features = ['kern', 'liga', 'calt', 'tnum', 'case']
    opts.name_IDs = ['*']
    opts.notdef_outline = True
    opts.desubroutinize = True
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=subset.parse_unicodes(UNICODES))
    sub.subset(font)
    font.flavor = 'woff2'
    font.save(dst)
    print(f'{dst.relative_to(ROOT)} : {dst.stat().st_size} octets')


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    baloo, inter = Path(sys.argv[1]), Path(sys.argv[2])
    OUT.mkdir(exist_ok=True)
    build(baloo, OUT / 'baloo2-800.woff2', {'wght': 800})
    for poids, nom in ((400, 'Regular'), (700, 'Bold'), (800, 'ExtraBold')):
        build(inter / f'Inter-{nom}.otf', OUT / f'inter-{poids}.woff2')


if __name__ == '__main__':
    main()

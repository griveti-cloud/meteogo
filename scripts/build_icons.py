"""Génère les icônes du site à partir des fichiers maîtres de design/icone/.

Usage : python3 scripts/build_icons.py
Dépendances (hors CI) : cairosvg, Pillow.

Fichiers maîtres (texte déjà converti en tracés, aucune police requise) :
- meteogo-icone.svg            : tuile arrondie (favicon, icônes « any »)
- meteogo-icone-plein.svg      : plein cadre, sans transparence (iOS arrondit lui-même)
- meteogo-icone-masquable.svg  : plein cadre, texte réduit dans la zone sûre Android
                                 (cercle central de rayon 40 % du côté)
"""
import io
import shutil
from pathlib import Path

import cairosvg
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'design' / 'icone'
ARRONDI = SRC / 'meteogo-icone.svg'
PLEIN = SRC / 'meteogo-icone-plein.svg'
MASQUABLE = SRC / 'meteogo-icone-masquable.svg'


def render(svg_path, size):
    png = cairosvg.svg2png(url=str(svg_path), output_width=size, output_height=size)
    return Image.open(io.BytesIO(png)).convert('RGBA')


def save_png(svg_path, size, name, opaque=False):
    im = render(svg_path, size)
    if opaque:
        bg = Image.new('RGB', im.size, (255, 255, 255))
        bg.paste(im, (0, 0), im)
        im = bg
    im.save(ROOT / name, optimize=True)
    return name


def main():
    shutil.copyfile(ARRONDI, ROOT / 'favicon.svg')
    written = ['favicon.svg']
    written.append(save_png(ARRONDI, 16, 'favicon-16x16.png'))
    written.append(save_png(ARRONDI, 32, 'favicon-32x32.png'))
    written.append(save_png(ARRONDI, 192, 'icon-192.png'))
    written.append(save_png(ARRONDI, 512, 'icon-512.png'))
    written.append(save_png(PLEIN, 180, 'apple-touch-icon.png', opaque=True))
    written.append(save_png(MASQUABLE, 192, 'icon-maskable-192.png', opaque=True))
    written.append(save_png(MASQUABLE, 512, 'icon-maskable-512.png', opaque=True))
    # .ico : chaque taille est rendue séparément depuis le vectoriel
    sizes = [16, 32, 48]
    frames = [render(ARRONDI, s) for s in sizes]
    frames[-1].save(ROOT / 'favicon.ico', format='ICO', sizes=[(s, s) for s in sizes],
                    append_images=frames[:-1])
    written.append('favicon.ico')
    for name in written:
        print(f'{name:24} {(ROOT / name).stat().st_size:>7} octets')


if __name__ == '__main__':
    main()

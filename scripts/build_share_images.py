"""Produit les images de partage et de présentation de l'application MeteoGo.

Usage : python3 generate_accueil.py && python3 scripts/build_share_images.py
Dépendances (hors CI) : playwright (Chromium), Pillow.

- og-image.png (1200 × 630) : aperçu des liens partagés (réseaux, messageries),
  dessiné depuis design/partage/og-image.html avec les polices et le logo du site.
  Les bandes du calendrier sont les vraies notes du moteur (lib/date_engine).
- screenshot-mobile.png (780 × 1688) : capture de l'accueil sur téléphone, montrée
  par le navigateur avant l'installation de l'application (manifest.json).
"""
import functools
import http.server
import io
import sys
import threading
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from generate_piliers import load_climate, load_country_info, load_destinations  # noqa: E402
from lib import date_engine as E  # noqa: E402
from lib.engine_render import js_round  # noqa: E402
from lib.sites import site_host  # noqa: E402

BANDES = ['lisbonne', 'marrakech', 'kyoto']   # mêmes destinations que le calendrier de l'accueil
INITIALES = 'JFMAMJJASOND'
MOIS = E.I18N['fr']['months']


def ton(t):
    return 'n-bon' if t >= 76 else ('n-moyen' if t >= 50 else 'n-faible')


def bandes_html():
    ds = {d['s']: d for d in E.build_dataset(load_destinations(), load_climate(), load_country_info())}
    out = []
    for s in BANDES:
        d = ds[s]
        vals = [js_round(v * 10 + 1e-9) for v in d['M']['s']]
        meilleur = max(vals)
        mois = [MOIS[i] for i, t in enumerate(vals) if t == meilleur]
        txt = ' et '.join(mois[:2]) + ('…' if len(mois) > 2 else '')
        cases = ''.join(f'<i class="{ton(t)}">{INITIALES[i]}</i>' for i, t in enumerate(vals))
        out.append(f'<div class="ligne"><div class="nom">{d["n"][0]}<span>idéal : {txt}</span></div>'
                   f'<div class="bande">{cases}</div></div>')
    return ''.join(out)


class _Discret(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serveur():
    gestion = functools.partial(_Discret, directory=str(ROOT))
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), gestion)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def main():
    if not (ROOT / 'index.html').exists():
        sys.exit("index.html absent : lancer d'abord python3 generate_accueil.py")
    gabarit = (ROOT / 'design' / 'partage' / 'og-image.html').read_text(encoding='utf-8')
    tmp = ROOT / 'design' / 'partage' / '_rendu.html'
    tmp.write_text(gabarit.replace('{{BANDES}}', bandes_html()).replace('{{DOMAINE}}', site_host()), encoding='utf-8')
    srv = serveur()
    base = f'http://127.0.0.1:{srv.server_address[1]}'
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(viewport={'width': 1200, 'height': 630})
            pg.goto(base + '/design/partage/_rendu.html', wait_until='networkidle')
            pg.evaluate('document.fonts.ready')
            png = pg.screenshot()
            # Palette réduite : image nette et légère (aplats de couleur)
            Image.open(io.BytesIO(png)).convert('RGB').quantize(colors=128, dither=Image.Dither.NONE) \
                .save(ROOT / 'og-image.png', optimize=True)
            pg.close()

            pg = b.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
            pg.route('**/googletagmanager.com/**', lambda r: r.abort())
            pg.goto(base + '/index.html', wait_until='networkidle')
            pg.evaluate('document.fonts.ready')
            pg.wait_for_timeout(300)
            png = pg.screenshot()
            Image.open(io.BytesIO(png)).convert('RGB').save(ROOT / 'screenshot-mobile.png', optimize=True)
            b.close()
    finally:
        srv.shutdown()
        tmp.unlink(missing_ok=True)
    for f in ('og-image.png', 'screenshot-mobile.png'):
        im = Image.open(ROOT / f)
        print(f'{f} : {im.size[0]} × {im.size[1]}, {(ROOT / f).stat().st_size // 1024} Ko')


if __name__ == '__main__':
    main()

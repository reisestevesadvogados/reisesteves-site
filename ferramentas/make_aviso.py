"""Gera artes de avisos institucionais (feed 1080x1350, stories 1080x1920, Google 1200x900)
em img/redes/avisos/<slug>-{feed,stories,google}.jpg, com a foto real dos sócios no escritório.

Uso: python3 ferramentas/make_aviso.py <slug> "<título>" "<linha de apoio>" "<linha final>" "<selo>"
"""
import os, sys
from PIL import Image, ImageDraw, ImageFilter
import make_instagram as mi

ROOT = mi.ROOT
NIGHT = (10, 20, 38)
FOTO = os.path.join(ROOT, 'img/socios.webp')

def arte(W, H, titulo, apoio, final, selo, out):
    M = 72 if W == 1200 else 84
    im = Image.new('RGBA', (W, H), NIGHT + (255,))
    src = Image.open(FOTO).convert('RGB')
    if H == 1920:
        ph = 820; sw = round(src.width * ph / src.height)
        src = src.resize((sw, ph), Image.LANCZOS).crop(((sw - W) // 2, 0, (sw - W) // 2 + W, ph)).convert('RGBA')
    else:
        ph = round(src.height * W / src.width)
        src = src.resize((W, ph), Image.LANCZOS).convert('RGBA')
    py = H - ph - {1350: 120, 1920: 0, 900: -110}[H]
    py = max(py, int(H * .28))
    im.alpha_composite(src, (0, py))
    # degradê: topo da foto se funde ao fundo, base escurece para o logo
    g = Image.new('L', (W, H)); d = ImageDraw.Draw(g)
    fade = int(ph * .45)
    for y in range(H):
        a = 0
        if y < py: a = 1
        elif y < py + fade: a = 1 - (y - py) / fade
        a = max(a, max(0, (y - (H - 300)) / 300) * .85)
        d.line([(0, y), (W, y)], fill=int(255 * min(a, 1)))
    sh = Image.new('RGBA', (W, H), NIGHT + (255,)); sh.putalpha(g); im.alpha_composite(sh)
    d = ImageDraw.Draw(im)
    big = {1350: 96, 1920: 104, 900: 74}[H]
    ft = mi.f('SemiBold', big); fs = mi.f('Regular', {1350: 40, 1920: 44, 900: 32}[H]); fz = mi.f('Regular', {1350: 30, 1920: 34, 900: 25}[H])
    y = {1350: 150, 1920: 300, 900: 110}[H]
    for ln in [l for part in titulo.split('|') for l in mi.wrap(d, part.strip(), ft, W - 2 * M - 60)]:
        d.text((M - 4, y), ln, font=ft, fill='white'); y += int(big * 1.08)
    y += 24
    for ln in mi.wrap(d, apoio, fs, W - 2 * M):
        d.text((M, y), ln, font=fs, fill=(217, 178, 120)); y += int(fs.size * 1.3)
    y += 16
    for ln in mi.wrap(d, final, fz, W - 2 * M):
        d.text((M, y), ln, font=fz, fill=(255, 255, 255, 225)); y += int(fz.size * 1.35)
    mi.W = W
    mi.tag(d, ['REIS ESTEVES', selo.upper()], top={1350: 74, 1920: 170, 900: 58}[H])
    lw = 220 if W == 1200 else 250
    lg = mi.LOGO.resize((lw, round(mi.LOGO.height * lw / mi.LOGO.width)), Image.LANCZOS)
    bottom = {1350: 70, 1920: 290, 900: 58}[H]
    im.alpha_composite(lg, ((W - lg.width) // 2, H - lg.height - bottom))
    d.text((W // 2, H - bottom + 18), mi.OAB, font=mi.f('Regular', 16 if W == 1200 else 17), fill=(255, 255, 255, 150), anchor='mt')
    im.convert('RGB').save(out, quality=92, optimize=True, progressive=True)

def main():
    slug, titulo, apoio, final, selo = sys.argv[1:6]
    od = os.path.join(ROOT, 'img/redes/avisos'); os.makedirs(od, exist_ok=True)
    for nome, (W, H) in {'feed': (1080, 1350), 'stories': (1080, 1920), 'google': (1200, 900)}.items():
        arte(W, H, titulo, apoio, final, selo, os.path.join(od, f'{slug}-{nome}.jpg'))
    print('ok', slug)

if __name__ == '__main__':
    main()

"""Gera as imagens dos posts de serviço do Perfil da Empresa no Google em img/google/<slug>.jpg.

Formato 1200x900 (4:3, o recomendado pelo Google), no mesmo padrão das artes do Instagram:
foto real de img/fontes/, título branco no alto à esquerda, selo no canto superior direito,
logo branco embaixo e OABs dos sócios. Os serviços ficam em conteudo/google/servicos.json.
"""
import json, os
from PIL import Image, ImageDraw, ImageFilter
import make_instagram as mi

ROOT = mi.ROOT
W, H, M = 1200, 900, 72

def arte(s, out):
    mi.W, mi.H = W, H
    im = mi.photo(os.path.join(ROOT, 'img/fontes', s['foto'] + '.jpg'), float(s.get('focus', .5)))
    d0 = ImageDraw.Draw(im)
    size = 78
    while True:
        ft = mi.f('SemiBold', size); tl = mi.wrap(d0, s['titulo'], ft, W - 2 * M - 260)
        if len(tl) <= 3 or size <= 56: break
        size -= 6
    fs = mi.f('Regular', 32); sl = mi.wrap(d0, s['apoio'], fs, 760)
    lh = int(size * 1.09); y0 = 150
    reach = y0 + len(tl) * lh + 22 + len(sl) * 42 + 160
    g = Image.new('L', (W, H)); dg = ImageDraw.Draw(g)
    for y in range(H):
        a = max(0, .70 * (1 - (y / reach) ** 1.6)) + max(0, .55 * (y - (H - 260)) / 260)
        dg.line([(0, y), (W, y)], fill=int(255 * min(a, .92)))
    sh = Image.new('RGBA', (W, H), (6, 12, 24, 255)); sh.putalpha(g); im.alpha_composite(sh)
    def texts(d, col=None):
        y = y0
        for ln in tl: d.text((M - 4, y), ln, font=ft, fill=col or 'white'); y += lh
        y += 22
        for ln in sl: d.text((M, y), ln, font=fs, fill=col or (255, 255, 255, 240)); y += 42
    shd = Image.new('RGBA', (W, H), (0, 0, 0, 0)); texts(ImageDraw.Draw(shd), (0, 0, 0, 150))
    im.alpha_composite(shd.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(im)
    mi.tag(d, ['REIS ESTEVES', s['selo'].upper()], top=M - 14)
    texts(d)
    lg = mi.LOGO.resize((220, round(mi.LOGO.height * 220 / mi.LOGO.width)), Image.LANCZOS)
    im.alpha_composite(lg, ((W - lg.width) // 2, H - lg.height - 58))
    d.text((W // 2, H - 42), mi.OAB, font=mi.f('Regular', 16), fill=(255, 255, 255, 150), anchor='mt')
    im.convert('RGB').save(out, quality=90, optimize=True, progressive=True)

def main():
    servs = json.load(open(os.path.join(ROOT, 'conteudo/google/servicos.json'), encoding='utf-8'))
    os.makedirs(os.path.join(ROOT, 'img/google'), exist_ok=True)
    for s in servs:
        arte(s, os.path.join(ROOT, 'img/google', s['slug'] + '.jpg'))
    print('imagens google:', len(servs))

if __name__ == '__main__':
    main()

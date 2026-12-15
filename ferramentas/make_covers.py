#!/usr/bin/env python3
"""Gera a imagem de capa de cada artigo do JUSLETTER em img/jusletter/<slug>.jpg.

- Se ferramentas/imagens.json indicar uma foto (img/fontes/<nome>.jpg), usa a foto
  recortada em 1600x900 com o logo claro (sem fundo) no canto inferior esquerdo.
- Senão, cria uma capa no padrão do site: fundo azul-tinta, anel 360° em bronze,
  categoria, título e logo.
"""
import glob, json, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'ferramentas'))
import build_jusletter as b

W, H = 1600, 900
NAVY = (10, 20, 38)
GOLD = (227, 201, 166)
FONT = os.path.join(ROOT, 'ferramentas/marca/bricolage.ttf')
LOGO = Image.open(os.path.join(ROOT, 'ferramentas/marca/logo-claro.png')).convert('RGBA')

def font(size, weight=700):
    f = ImageFont.truetype(FONT, size)
    try:
        f.set_variation_by_axes([96, weight]) if len(f.get_variation_axes()) == 2 else f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f

def paste_logo(img, width=300, margin=56):
    lg = LOGO.resize((width, round(LOGO.height * width / LOGO.width)), Image.LANCZOS)
    img.alpha_composite(lg, (margin, H - lg.height - margin))

def photo_cover(src):
    im = Image.open(src).convert('RGB')
    s = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    l, t = (im.width - W) // 2, (im.height - H) // 2
    im = im.crop((l, t, l + W, t + H)).convert('RGBA')
    grad = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(grad)
    for y in range(H):
        a = max(0, (y - H * 0.45) / (H * 0.55))
        d.line([(0, y), (W, y)], fill=int(205 * a ** 1.3))
    shade = Image.new('RGBA', (W, H), NAVY + (0,))
    shade.putalpha(grad)
    im.alpha_composite(shade)
    paste_logo(im)
    return im

def wrap(draw, text, f, maxw):
    words, lines, cur = text.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if draw.textlength(t, font=f) <= maxw:
            cur = t
        else:
            lines.append(cur); cur = w
    lines.append(cur)
    return lines

def brand_cover(title, category):
    im = Image.new('RGBA', (W, H), NAVY + (255,))
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((1000, 80, 1700, 780), fill=(40, 62, 110, 170))
    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(120)))
    d = ImageDraw.Draw(im)
    cx, cy, r = 1250, 430, 290
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(255, 255, 255, 50), width=3)
    d.arc((cx - r, cy - r, cx + r, cy + r), start=-60, end=20, fill=GOLD + (255,), width=6)
    for ang in range(0, 360, 45):
        import math
        x, y = cx + r * math.cos(math.radians(ang)), cy + r * math.sin(math.radians(ang))
        d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=GOLD + (255,))
    d.text((cx, cy), '360°', font=font(150, 800), fill=GOLD + (255,), anchor='mm')
    fc = font(34, 600)
    d.text((80, 96), category, font=fc, fill=GOLD + (255,))
    size = 74
    while True:
        ft = font(size, 800)
        lines = wrap(d, title.strip('"'), ft, 900)
        if len(lines) <= 5 or size <= 50:
            break
        size -= 4
    y = 160
    for ln in lines:
        d.text((80, y), ln, font=ft, fill=(255, 255, 255, 255))
        y += int(size * 1.08)
    paste_logo(im, width=260, margin=80)
    return im

def main():
    mapping = json.load(open(os.path.join(ROOT, 'ferramentas/imagens.json'), encoding='utf-8'))
    out = os.path.join(ROOT, 'img/jusletter'); os.makedirs(out, exist_ok=True)
    n = 0
    for f in glob.glob(os.path.join(ROOT, 'conteudo/jusletter/*.md')):
        p = b.parse(f)
        src = mapping.get(p['slug'])
        path = os.path.join(ROOT, 'img/fontes', f'{src}.jpg') if src else None
        im = photo_cover(path) if path and os.path.exists(path) else brand_cover(p['title'], p['category'])
        im.convert('RGB').save(os.path.join(out, f"{p['slug']}.jpg"), quality=82, optimize=True, progressive=True)
        n += 1
    print('capas:', n)

if __name__ == '__main__':
    main()

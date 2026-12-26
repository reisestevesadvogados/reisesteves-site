#!/usr/bin/env python3
"""Gera carrosséis do Instagram no padrão cartão (1080x1350) a partir de um arquivo JSON.

Uso: python3 ferramentas/make_carrossel.py conteudo/redes/carrosseis/<nome>.json
Saída: img/redes/carrossel/<nome>/01.jpg, 02.jpg, ...

Formato do JSON:
{"categoria": "DIREITO TRABALHISTA", "foto": "trabalhador-relogio", "ig_fx": 0.5,
 "slides": [{"titulo": "texto com *destaque*", "texto": "corpo opcional", "itens": ["opcional", "..."]}, ...]}
O primeiro slide é a capa (foto inteira + título-gancho + "Arraste"). Os demais usam fundo azul-noite.
O último slide recebe o aviso "Conteúdo informativo. Cada caso exige análise individual."
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_instagram as mi

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, M = 1080, 1350, 84
NIGHT, GOLD, BRONZE = mi.NIGHT, mi.GOLD, mi.BRONZE
f = mi.f

def rodape(im, d, n, total, escuro=True):
    lg = mi.LOGO.resize((200, round(mi.LOGO.height * 200 / mi.LOGO.width)))
    im.alpha_composite(lg, ((W - lg.width) // 2, H - lg.height - 70))
    d.text((W // 2, H - 50), mi.OAB, font=f('Regular', 17), fill=(255, 255, 255, 150), anchor='mt')
    d.text((W - M, M - 10), f'{n:02d}/{total:02d}', font=f('Medium', 22), fill=GOLD, anchor='ra')

def titulo(d, texto, y, size=74, maxw=W - 2 * M):
    while True:
        ft = f('SemiBold', size); lines = mi.wrap_tokens(d, mi.tokens(texto), ft, maxw)
        if len(lines) <= 4 or size <= 54: break
        size -= 4
    lh = int(size * 1.12)
    for ln in lines: mi.draw_tokens(d, M - 3, y, ln, ft, (255, 255, 255), GOLD); y += lh
    return y

def capa(cfg, s, total):
    mi.H = H
    foto = os.path.join(ROOT, 'img/fontes', cfg['foto'] + '.jpg')
    im = mi.photo(foto, .5, float(cfg.get('ig_fx', .5)))
    im.alpha_composite(mi.gradient([(0, 700, .8, 0), (H - 700, H, 0, .92)]))
    d = ImageDraw.Draw(im)
    mi.tag(d, ['JUSLETTER', cfg['categoria']], top=M - 10)
    d.rectangle([W - M - 46, M + 54, W - M, M + 58], fill=mi.AREA.get(cfg['categoria'], BRONZE))
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); titulo(ImageDraw.Draw(sh), s['titulo'].replace('*', ''), 190, 86)
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(im); y = titulo(d, s['titulo'], 190, 86)
    if s.get('texto'):
        y += 20
        for ln in mi.wrap(d, s['texto'], f('Regular', 34), W - 2 * M): d.text((M, y), ln, font=f('Regular', 34), fill=(255, 255, 255, 235)); y += 46
    fp = f('SemiBold', 26); lab = 'Arraste para o lado  →'; pw = d.textlength(lab, font=fp) + 64
    d.rounded_rectangle([M, H - 330, M + pw, H - 276], 27, fill=BRONZE)
    d.text((M + 32, H - 303), lab, font=fp, fill='white', anchor='lm')
    lg = mi.LOGO.resize((230, round(mi.LOGO.height * 230 / mi.LOGO.width)))
    im.alpha_composite(lg, ((W - lg.width) // 2, H - lg.height - 70))
    d.text((W // 2, H - 50), mi.OAB, font=f('Regular', 17), fill=(255, 255, 255, 150), anchor='mt')
    return im

def interno(cfg, s, n, total, ultimo):
    im = Image.new('RGBA', (W, H), NIGHT + (255,))
    g = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dg = ImageDraw.Draw(g)
    dg.ellipse([W - 520, -380, W + 380, 520], fill=(184, 135, 90, 38))
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(60)))
    d = ImageDraw.Draw(im)
    d.rectangle([M, M + 4, M + 60, M + 9], fill=GOLD)
    fc = f('Regular', 40); LH = 58
    corpo = []
    if s.get('texto'): corpo += [('p', ln) for ln in mi.wrap(d, s['texto'], fc, W - 2 * M - 88)]
    for it in s.get('itens', []):
        ls = mi.wrap(d, it, fc, W - 2 * M - 132)
        corpo += [('i0', ls[0])] + [('i', ln) for ln in ls[1:]]
    # mede o título para centralizar o bloco
    size = 88
    while True:
        ft = f('SemiBold', size); tl = mi.wrap_tokens(d, mi.tokens(s['titulo']), ft, W - 2 * M)
        if len(tl) <= 4 or size <= 60: break
        size -= 4
    th = len(tl) * int(size * 1.12)
    ch = (64 + len(corpo) * LH + 30) if corpo else 0
    extra = 190 if ultimo else 0
    total_h = th + (48 + ch if corpo else 0) + extra
    y = max(170, (170 + H - 270 - total_h) // 2)
    y = titulo(d, s['titulo'], y, size)
    if corpo:
        y += 48
        box = Image.new('RGBA', (W, H), (0, 0, 0, 0)); db = ImageDraw.Draw(box)
        db.rounded_rectangle([M, y, W - M, y + ch], 28, fill=(255, 255, 255, 18), outline=(255, 255, 255, 45), width=2)
        im.alpha_composite(box); d = ImageDraw.Draw(im); yy = y + 46
        for k, ln in corpo:
            if k == 'i0': d.ellipse([M + 48, yy + 18, M + 62, yy + 32], fill=GOLD)
            d.text((M + (92 if k != 'p' else 44), yy), ln, font=fc, fill=(255, 255, 255, 240)); yy += LH
        y += ch
    if ultimo:
        d.text((M, y + 50), 'Conteúdo informativo. Cada caso exige análise individual.', font=f('Regular', 28), fill=(255, 255, 255, 170))
        fp = f('SemiBold', 30); lab = 'Matéria completa no link da bio'; pw = d.textlength(lab, font=fp) + 72
        d.rounded_rectangle([M, y + 110, M + pw, y + 172], 31, fill=BRONZE)
        d.text((M + 36, y + 141), lab, font=fp, fill='white', anchor='lm')
    rodape(im, d, n, total)
    return im

def main(path):
    cfg = json.load(open(path, encoding='utf-8'))
    nome = os.path.splitext(os.path.basename(path))[0]
    out = os.path.join(ROOT, 'img/redes/carrossel', nome); os.makedirs(out, exist_ok=True)
    sl = cfg['slides']; total = len(sl)
    for i, s in enumerate(sl, 1):
        im = capa(cfg, s, total) if i == 1 else interno(cfg, s, i, total, i == total)
        im.convert('RGB').save(os.path.join(out, f'{i:02d}.jpg'), quality=92, optimize=True, progressive=True)
    print('carrossel:', out, total, 'slides')

if __name__ == '__main__':
    main(sys.argv[1])

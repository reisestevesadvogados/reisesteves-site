#!/usr/bin/env python3
"""Reel em colagem (estilo documentário explicativo): tela cheia 1080x1920, 30 fps.

Uso: python3 ferramentas/make_reel3.py conteudo/redes/reels/<nome>.json            (render completo)
     python3 ferramentas/make_reel3.py conteudo/redes/reels/<nome>.json 1.5 10 20  (prévias em /tmp/reel3_N.jpg)
     acrescente --guia para desenhar as zonas seguras do Reels/TikTok nas prévias.

Nas falas, "voz" é a duração falada (s): as palavras acendem nesse ritmo.
O JSON tem duas listas:
  "falas": [{"t": 2.4, "txt": "Março de *2025.*"}]  -> texto palavra por palavra; *itálico dourado* / marca-texto no papel
  "cenas": [{"fala": 0, "fundo": {...}, "cam": [1.0, 1.08], "trans": "rasgo", "els": [...]}]
A cena começa no início da fala indicada e vai até a próxima cena. O "t" de cada elemento pode ser
"f3+0.2" (0,2 s depois do início da fala 3): ao sincronizar com a narração, basta trocar o "t" das falas.
Fundos: foto, papel, prancheta, reticula, mapa, quadrados, mural.
Elementos: png, foto, etiqueta, circulo, seta, risco, xis, ficha, login, codigo, contador, rede, predio,
           rasgado, checklist, carimbo, folhinha, balao, estrela, linha.
"""
import json, math, os, random, re, subprocess, sys, tempfile
from functools import lru_cache
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30
# zonas seguras: topo 250, base 420, direita 140 (coluna de ícones, abaixo de y=1000)
SAFE_T, SAFE_B, SAFE_X = 250, 1500, 84
INTER = '/usr/share/fonts/opentype/inter/'
SERIF = os.path.join(ROOT, 'ferramentas/marca/InstrumentSerif-Italic.ttf')
GOLD = (201, 162, 104); WHITE = (255, 255, 255); NAVY = (14, 22, 38); CREME = (240, 233, 220); RED = (206, 62, 52)
OAB = ['Dr. Murilo Carvalho Esteves, OAB/SP 379.705', 'Dr. Guilherme Weckwerth dos Reis Moraes, OAB/SP 353.092']

@lru_cache(None)
def inter(n, s): return ImageFont.truetype(INTER + f'InterDisplay-{n}.otf', int(s))
@lru_cache(None)
def serif(s): return ImageFont.truetype(SERIF, int(s))
def fonte(p): return os.path.join(ROOT, 'img/fontes', p)

def clamp(x, a=0., b=1.): return max(a, min(b, x))
def ease(t): t = clamp(t); return 1 - (1 - t) ** 3
def suave(t): t = clamp(t); return t * t * (3 - 2 * t)
def back(t, c=1.4): t = clamp(t); return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2
def boil(t, k, amp=.7): return random.Random(int(t * 8) * 131 + k).uniform(-amp, amp)  # tremor de stop-motion

def cobre(im, w, h, foco=(.5, .5)):
    s = max(w / im.width, h / im.height)
    im = im.resize((math.ceil(im.width * s), math.ceil(im.height * s)), Image.LANCZOS)
    l, t = int((im.width - w) * foco[0]), int((im.height - h) * foco[1])
    return im.crop((l, t, l + w, t + h))

def sombra(im, blur=16, off=(8, 18), alpha=130):
    pad = blur * 2 + 20
    a = Image.new('L', (im.width + 2 * pad, im.height + 2 * pad), 0)
    a.paste(im.getchannel('A').point(lambda v: v * alpha // 255), (pad + off[0], pad + off[1]))
    out = Image.new('RGBA', a.size, (0, 0, 0, 0)); out.putalpha(a.filter(ImageFilter.GaussianBlur(blur)))
    out.alpha_composite(im, (pad, pad)); return out

def adesivo(im, borda=9, cor=(250, 247, 240)):
    """Contorno de papel recortado à tesoura em volta do recorte."""
    pad = borda + 4
    a = Image.new('L', (im.width + 2 * pad, im.height + 2 * pad), 0); a.paste(im.getchannel('A'), (pad, pad))
    g = a.filter(ImageFilter.GaussianBlur(borda * .75)).point(lambda v: 255 if v > 26 else 0).filter(ImageFilter.GaussianBlur(1))
    out = Image.new('RGBA', a.size, cor + (255,)); out.putalpha(g); out.alpha_composite(im, (pad, pad)); return out

def pontos(g, passo=9, ang=45):
    """Retícula de jornal a partir de uma imagem em cinza."""
    a = np.asarray(g, float) / 255; h, w = a.shape; y, x = np.mgrid[0:h, 0:w]; r = math.radians(ang)
    u = (x * math.cos(r) + y * math.sin(r)) * math.pi / passo; v = (-x * math.sin(r) + y * math.cos(r)) * math.pi / passo
    s = (np.cos(u) * np.cos(v) + 1) / 2
    return Image.fromarray((np.clip((a - s) * 4 + .5, 0, 1) * 255).astype('uint8'))

@lru_cache(None)
def textura(w, h, cor, seed=1, forca=9):
    r = np.random.default_rng(seed); n = np.zeros((h, w))
    for e, p in ((1, .45), (4, .5), (60, 1.1), (300, 1.4)):
        k = Image.fromarray(r.normal(0, 1, (h // e + 2, w // e + 2)).astype('float32')).resize((w, h), Image.BICUBIC); n += np.asarray(k) * p
    return Image.fromarray(np.clip(np.array(cor)[None, None] + n[..., None] * forca * .55, 0, 255).astype('uint8'))

def texto_w(s, f): return f.getlength(s)

# ------------------------------------------------ recortes e objetos
@lru_cache(None)
def recorte(png, w, borda=9, pb=False, ganho=1.0):
    im = Image.open(fonte(png)).convert('RGBA'); im = im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)
    a = im.getchannel('A'); c = im.convert('RGB')
    if ganho != 1: c = c.point(lambda v: min(255, int((v / 255) ** (1 / ganho) * 255)))
    if pb:
        g = ImageOps.autocontrast(c.convert('L'), cutoff=1); d = pontos(g, 5)
        g = Image.blend(g, d, .28); c = ImageOps.colorize(g, (16, 22, 36), (244, 238, 226))
    im = c.convert('RGBA'); im.putalpha(a)
    return sombra(adesivo(im, borda) if borda else im)

@lru_cache(None)
def foto_card(foto, w, h, fx=.5, fy=.5, pb=False, fita=True):
    im = cobre(Image.open(fonte(foto)).convert('RGB'), w, h, (fx, fy))
    im = ImageEnhance.Brightness(im).enhance(1.35)
    if pb: im = ImageOps.colorize(ImageOps.autocontrast(im.convert('L')), (16, 22, 36), (244, 238, 226))
    m = 20; c = textura(w + 2 * m, h + 2 * m + 44, (248, 244, 236), 5, 5).convert('RGBA'); c.paste(im, (m, m))
    s = sombra(c)
    if fita: f = fita_img(170); s.alpha_composite(f, ((s.width - f.width) // 2, 26))
    return s

@lru_cache(None)
def fita_img(w=170):
    im = Image.new('RGBA', (w, 48), (226, 205, 160, 205)); d = ImageDraw.Draw(im); r = random.Random(w)
    for x in (0, w):
        for y in range(0, 48, 8): d.polygon([(x, y), (x, y + 8), (x + (7 if x == 0 else -7) * r.uniform(.4, 1), y + 4)], fill=(0, 0, 0, 0))
    return im.rotate(-3, Image.BICUBIC, expand=True)

@lru_cache(None)
def etiqueta(txt, tam=44, cor='creme'):
    f = inter('Bold', tam); tw = int(texto_w(txt, f)); px, py = int(tam * .55), int(tam * .36)
    fundo, tinta = {'creme': ((246, 240, 228), NAVY), 'ouro': (GOLD, NAVY), 'azul': (NAVY, WHITE), 'verm': (RED, WHITE)}[cor]
    w, h = tw + 2 * px, tam + 2 * py; im = textura(w, h, fundo, len(txt), 5).convert('RGBA'); r = random.Random(txt)
    m = Image.new('L', (w, h), 0)
    ImageDraw.Draw(m).polygon([(r.randint(0, 6), r.randint(0, 5)), (w - r.randint(0, 6), r.randint(0, 5)), (w - r.randint(0, 6), h - r.randint(0, 5)), (r.randint(0, 6), h - r.randint(0, 5))], fill=255)
    im.putalpha(m); ImageDraw.Draw(im).text((w / 2, h / 2), txt, font=f, fill=tinta, anchor='mm')
    return sombra(im, 9, (4, 9), 120)

def folha(w, h, seed=3, cor=CREME, rasga=True):
    im = textura(w, h, cor, seed, 7).convert('RGBA'); m = Image.new('L', (w, h), 0); r = random.Random(seed)
    j = 9 if rasga else 0; n = 60
    pts = [(w * i / n, r.uniform(0, j)) for i in range(n)] + [(w - r.uniform(0, j / 2), h * i / n) for i in range(n)]
    pts += [(w - w * i / n, h - r.uniform(0, j)) for i in range(n)] + [(r.uniform(0, j / 2), h - h * i / n) for i in range(n)]
    ImageDraw.Draw(m).polygon(pts, fill=255); im.putalpha(m); return im

@lru_cache(None)
def faixa(w, h): return sombra(folha(w, h, w), 10, (4, 9), 110)

@lru_cache(None)
def folhinha(mes, dia, ano):
    im = folha(400, 440, 8, (248, 244, 236), False); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 400, 106), fill=RED); d.text((200, 55), mes, font=inter('Bold', 58), fill=WHITE, anchor='mm')
    d.text((200, 245), dia, font=inter('Bold', 200 if len(dia) < 3 else 120), fill=NAVY, anchor='mm')
    d.text((200, 390), ano, font=inter('SemiBold', 44), fill=(110, 104, 96), anchor='mm')
    for x in (90, 310): d.rounded_rectangle((x - 9, -20, x + 9, 34), 9, fill=(60, 64, 74))
    return sombra(im)

@lru_cache(None)
def login(n, w=720):
    im = Image.new('RGBA', (w, 430), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, 429), 26, fill=(249, 246, 240)); d.rounded_rectangle((0, 0, w - 1, 70), 26, fill=(34, 44, 66)); d.rectangle((0, 40, w - 1, 70), fill=(34, 44, 66))
    for k, c in enumerate((RED, GOLD, (120, 150, 120))): d.ellipse((28 + k * 34, 26, 48 + k * 34, 46), fill=c)
    d.text((50, 120), 'Usuário', font=inter('Medium', 30), fill=(110, 104, 96), anchor='lm')
    d.rounded_rectangle((44, 146, w - 44, 216), 14, outline=(180, 174, 162), width=3); d.text((66, 181), 'tecnico.ti', font=inter('SemiBold', 38), fill=NAVY, anchor='lm')
    d.text((50, 254), 'Senha', font=inter('Medium', 30), fill=(110, 104, 96), anchor='lm')
    d.rounded_rectangle((44, 280, w - 44, 360), 14, outline=GOLD, width=5)
    for k in range(n): d.ellipse((70 + k * 44, 308, 94 + k * 44, 332), fill=NAVY)
    d.line((74 + n * 44, 298, 74 + n * 44, 342), fill=GOLD, width=4)
    return sombra(im)

@lru_cache(None)
def predio(w=560, h=840, acesas=0):
    im = textura(w, h, (58, 72, 104), 11, 6).convert('RGBA'); d = ImageDraw.Draw(im); r = random.Random(4); k = 0
    d.rectangle((0, 0, w, 34), fill=(38, 48, 74))
    for y in range(80, h - 190, 88):
        for x in range(44, w - 70, 98):
            on = r.random() < .45; d.rectangle((x, y, x + 62, y + 54), fill=(236, 200, 130) if on else (28, 36, 58)); d.line((x + 31, y, x + 31, y + 54), fill=(58, 72, 104), width=4)
    d.rectangle((0, h - 150, w, h), fill=(38, 48, 74)); d.rectangle((w / 2 - 74, h - 130, w / 2 + 74, h), fill=(236, 200, 130)); d.line((w / 2, h - 130, w / 2, h), fill=(38, 48, 74), width=6)
    return sombra(adesivo(im, 10))

@lru_cache(None)
def codigo(w=780, h=560):
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle((0, 0, w - 1, h - 1), 24, fill=(9, 14, 26), outline=(70, 86, 120), width=3)
    r = random.Random(9); cores = [(120, 150, 200), GOLD, (190, 196, 210), (110, 160, 140)]
    for i in range(10):
        x = 50 + 44 * [0, 1, 1, 2, 2, 1, 1, 2, 1, 0][i]; y = 54 + i * 48
        for _ in range(r.randint(2, 4)):
            l = r.randint(50, 150)
            if x + l > w - 50: break
            d.rounded_rectangle((x, y, x + l, y + 18), 9, fill=r.choice(cores)); x += l + 18
    return sombra(im)

@lru_cache(None)
def checklist(itens, feitos):
    w, lh = 850, 168; im = folha(w, 70 + lh * len(itens), 21); d = ImageDraw.Draw(im)
    for i, it in enumerate(itens):
        y = 40 + i * lh
        d.rounded_rectangle((52, y + 34, 134, y + 116), 14, outline=NAVY, width=7)
        if i < feitos: d.line((66, y + 74, 90, y + 102, 146, y + 14), fill=RED, width=15, joint='curve')
        d.text((176, y + 75), it, font=inter('Bold', 58), fill=NAVY, anchor='lm')
        if i: d.line((52, y - 8, w - 52, y - 8), fill=(205, 196, 180), width=3)
    return sombra(im)

@lru_cache(None)
def carimbo(txt, tam=80, papel=False):
    f = inter('Bold', tam); w = int(texto_w(txt, f)) + 90; im = Image.new('RGBA', (w, tam + 80), RED + (0,)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((6, 6, w - 6, tam + 74), 18, outline=RED, width=10); d.text((w / 2, tam / 2 + 40), txt, font=f, fill=RED, anchor='mm')
    n = np.asarray(textura(w, tam + 80, (128, 128, 128), 31, 60).convert('L')).astype(float)
    im.putalpha(Image.fromarray((np.asarray(im.getchannel('A')) * np.clip((n - 40) / 60, .25, 1)).astype('uint8')))
    if papel: b = folha(w + 50, tam + 126, 17); b.alpha_composite(im, (25, 23)); return sombra(b, 10, (4, 10), 120)
    return im

@lru_cache(None)
def balao(txt, n):
    f = inter('Bold', 74); w = int(texto_w(txt, f)) + 120; im = Image.new('RGBA', (w, 210), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, 160), 50, fill=CREME); d.polygon([(70, 150), (140, 150), (70, 208)], fill=CREME)
    d.text((60, 80), txt[:n], font=f, fill=NAVY, anchor='lm')
    if n < len(txt): x = 64 + texto_w(txt[:n], f); d.line((x, 44, x, 116), fill=GOLD, width=6)
    return sombra(im)

@lru_cache(None)
def painel(h):
    """Faixa de papel azul-noite rasgada em cima, para assentar pessoas e receber a assinatura final."""
    w = W + 80; r = random.Random(12); im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); topo = [(w * i / 70, 16 + r.uniform(-9, 9) + math.sin(i * .6) * 7) for i in range(71)]
    ImageDraw.Draw(im).polygon(topo + [(w, h), (0, h)], fill=(246, 240, 228, 255)); m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).polygon([(x, y + 15 + r.uniform(0, 7)) for x, y in topo] + [(w, h), (0, h)], fill=255)
    im.paste(textura(w, h, NAVY, 14, 5), (0, 0), m); return sombra(im, 14, (0, -6), 130)

@lru_cache(None)
def estrela(sz=170):
    im = Image.new('RGBA', (sz, sz), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = sz / 2
    for k in range(6): a = math.radians(k * 30); d.line((c - math.cos(a) * c * .92, c - math.sin(a) * c * .92, c + math.cos(a) * c * .92, c + math.sin(a) * c * .92), fill=GOLD, width=int(sz * .07))
    return im

@lru_cache(None)
def metades(png, w):
    im = Image.open(fonte(png)).convert('RGBA'); im = im.resize((w, int(im.height * w / im.width)), Image.LANCZOS); im = adesivo(im, 9)
    r = random.Random(2); ms = []; h = im.height; pts = [(im.width * i / 22, h * .60 + (i - 11) * -5 + r.uniform(-16, 16)) for i in range(23)]
    for lado in (0, 1):
        m = Image.new('L', im.size, 0); dy = 0 if lado == 0 else 6; p = [(x, y + dy) for x, y in pts]
        ImageDraw.Draw(m).polygon(p + ([(im.width, 0), (0, 0)] if lado == 0 else [(im.width, h), (0, h)]), fill=255)
        c = im.copy(); c.putalpha(ImageChops.multiply(im.getchannel('A'), m)); ms.append(sombra(c))
    return ms

# ------------------------------------------------ traço de marcador
def traco(lay, pts, p, cor=RED, larg=13, seta=False):
    """Desenha a fração p de um caminho, com espessura irregular de caneta."""
    if p <= 0: return
    n = max(2, int(len(pts) * clamp(p))); q = pts[:n]; xs = [a for a, _ in q]; ys = [b for _, b in q]
    x0, y0 = int(min(xs)) - 60, int(min(ys)) - 60; w, h = int(max(xs)) - x0 + 60, int(max(ys)) - y0 + 60
    im = Image.new('RGBA', (w * 2, h * 2), cor + (0,)); d = ImageDraw.Draw(im)
    for i, (x, y) in enumerate(q):
        r = larg * (.82 + .22 * math.sin(i * .31) + .1 * math.sin(i * 1.7)); X, Y = (x - x0) * 2, (y - y0) * 2
        d.ellipse((X - r, Y - r, X + r, Y + r), fill=cor + (255,))
        if i: d.line((PX, PY, X, Y), fill=cor + (255,), width=int(r * 2))
        PX, PY = X, Y
    if seta and p >= .98:
        (xa, ya), (xb, yb) = q[-10], q[-1]; a = math.atan2(yb - ya, xb - xa)
        for s in (2.55, -2.55): d.line(((xb - x0) * 2, (yb - y0) * 2, (xb - x0 + math.cos(a + s) * 52) * 2, (yb - y0 + math.sin(a + s) * 52) * 2), fill=cor + (255,), width=int(larg * 2))
    im = im.resize((w, h), Image.BILINEAR); sobre(lay, im, x0, y0)

def reta(a, b, curva=0, n=150):
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; dx, dy = b[0] - a[0], b[1] - a[1]; mx -= dy * curva; my += dx * curva
    return [((1 - u) ** 2 * a[0] + 2 * u * (1 - u) * mx + u * u * b[0], (1 - u) ** 2 * a[1] + 2 * u * (1 - u) * my + u * u * b[1]) for u in (i / n for i in range(n + 1))]
def oval(cx, cy, rx, ry, n=230): return [(cx + rx * (1 + .035 * i / n) * math.cos(-2.2 + i / n * 6.9), cy + ry * (1 + .07 * i / n) * math.sin(-2.2 + i / n * 6.9)) for i in range(n + 1)]

def sobre(base, im, x, y):
    x, y = int(x), int(y); l, t = max(0, -x), max(0, -y); r, b = min(im.width, base.width - x), min(im.height, base.height - y)
    if r > l and b > t: base.alpha_composite(im.crop((l, t, r, b)) if (l, t, r, b) != (0, 0, im.width, im.height) else im, (x + l, y + t))

def cola(base, im, cx, cy, s=1., rot=0., a=1.):
    if a <= 0 or s <= .01: return
    if abs(s - 1) > .002: im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BILINEAR)
    if abs(rot) > .05: im = im.rotate(rot, Image.BICUBIC, expand=True)
    if a < 1: im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * a)))
    sobre(base, im, cx - im.width / 2, cy - im.height / 2)

# ------------------------------------------------ fundos (devolvem RGB W x H)
@lru_cache(None)
def fundo_fixo(chave):
    f = json.loads(chave); tp = f['tipo']; bw, bh = int(W * 1.3), int(H * 1.3)
    if tp == 'foto':
        im = cobre(Image.open(fonte(f['foto'])).convert('RGB'), bw, bh, tuple(f.get('foco', (.5, .5))))
        if f.get('blur'): im = im.filter(ImageFilter.GaussianBlur(f['blur']))
        im = ImageEnhance.Brightness(im).enhance(f.get('brilho', 1.0))
        if f.get('duotom'):
            g = ImageOps.autocontrast(im.convert('L'), cutoff=1); g = Image.blend(g, pontos(g, 8), .35); im = ImageOps.colorize(g, NAVY, f['duotom'] if isinstance(f['duotom'], str) else tuple(f['duotom']))
        g = np.linspace(1, 0, bh)[:, None]; s = 1 - .62 * np.clip((g - .52) / .3, 0, 1) - .35 * np.clip((.22 - g) / .22, 0, 1)
        return Image.fromarray((np.asarray(im) * s[..., None]).astype('uint8'))
    if tp == 'papel':
        im = textura(bw, bh, CREME, 2, 8).copy(); d = ImageDraw.Draw(im)
        for x in range(0, bw, 70): d.line((x, 0, x, bh), fill=(222, 213, 196), width=2)
        for y in range(0, bh, 70): d.line((0, y, bw, y), fill=(222, 213, 196), width=2)
        return im
    if tp == 'prancheta':
        im = textura(bw, bh, (20, 32, 56), 3, 6).copy(); d = ImageDraw.Draw(im)
        for k in range(0, bh, 56):
            c = (44, 60, 92) if k % 280 == 0 else (30, 44, 72); L = 3 if k % 280 == 0 else 1
            d.line((0, k, bw, k), fill=c, width=L)
            if k < bw: d.line((k, 0, k, bh), fill=c, width=L)
        return im
    if tp == 'reticula':
        ca, cb = {'ouro': ((201, 162, 104), (176, 136, 78)), 'azul': ((14, 22, 38), (32, 46, 76)), 'creme': (CREME, (216, 200, 170))}[f.get('cor', 'ouro')]
        y, x = np.mgrid[0:bh, 0:bw]; g = np.clip(np.hypot((x - bw / 2) / bw, (y - bh * .56) / bh) * 1.25, 0, 1)
        d = pontos(Image.fromarray((g * 235).astype('uint8')), 15); base = textura(bw, bh, ca, 6, 6)
        return Image.composite(Image.new('RGB', base.size, cb), base, d)
    if tp == 'mapa':
        svg = open(fonte('mapa-brasil.svg')).read()
        def ras(estilo, w):
            with tempfile.NamedTemporaryFile('w', suffix='.svg') as s:
                s.write(re.sub(r'<path\s', '<path stroke-width="1.1" ' + estilo + ' ', svg).replace('id="sp"', 'id="sp" class="sp"').replace('aria-label="Map of Brazil"\n>', 'aria-label="m">\n<style>.sp{fill:#C9A268;stroke:#0E1626}</style>')); s.flush()
                p = s.name + '.png'; subprocess.check_call(['rsvg-convert', '-w', str(w), s.name, '-o', p]); im = Image.open(p).convert('RGBA'); im.load(); os.remove(p); return im
        m = ras('fill="#2B3B5E" stroke="#F0E9DC"', 2000); bg = fundo_fixo('{"tipo": "papel"}').resize((2160, 3840), Image.BICUBIC).convert('RGBA')
        s = sombra(adesivo(m, 12), 24, (14, 26), 120); bg.alpha_composite(s, ((2160 - s.width) // 2, 1080)); return bg.convert('RGB')
    raise ValueError(tp)

SP_MAPA = (1300, 2560)   # posição do estado de São Paulo no mapa (tela 2160x3840)

def fundo(f, p, lt, t):
    tp = f['tipo']
    if tp == 'mapa':
        im = fundo_fixo(json.dumps(f)); k = suave(lt / f.get('dur', 2.4)); z = 1.0 + 1.5 * k; cw, ch = 2160 / z, 3840 / z
        ax, ay = f.get('alvo', (.5, .5)); cx = 1080 + (SP_MAPA[0] - 1080 + (.5 - ax) * cw) * k; cy = 1920 + (SP_MAPA[1] - 1920 + (.5 - ay) * ch) * k
        l = clamp(cx - cw / 2, 0, 2160 - cw); u = clamp(cy - ch / 2, 0, 3840 - ch)
        return im.resize((W, H), Image.BILINEAR, box=(l, u, l + cw, u + ch))
    if tp == 'quadrados': return quadrados(f, lt)
    if tp == 'mural':
        im = mural(json.dumps(f)); k = suave(lt / f.get('dur', 2.0)); z = 2.6 - 1.6 * k; cw, ch = 2160 / z, 3840 / z; fx, fy = f['inicio']
        cx = fx * 2 * (1 - k) + 1080 * k; cy = fy * 2 * (1 - k) + 1920 * k; l = clamp(cx - cw / 2, 0, 2160 - cw); u = clamp(cy - ch / 2, 0, 3840 - ch)
        return im.resize((W, H), Image.BILINEAR, box=(l, u, l + cw, u + ch))
    im = fundo_fixo(json.dumps(f)); z = 1 + .10 * p; cw, ch = W * 1.18 / z, H * 1.18 / z
    cx = im.width / 2 + math.sin(t * .9) * 7 + f.get('dx', 0) * (p - .5); cy = im.height / 2 + math.cos(t * .7) * 7
    return im.resize((W, H), Image.BILINEAR, box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2))

def quadrados(f, lt):
    """Escala real: 1 quadrado = R$ 15 mil; a tela cheia tem 33.333 (R$ 500 milhões)."""
    k = suave(clamp(lt / f['dur'])); vol = f.get('volta')
    if vol and lt > vol[0]: k = 1 - suave((lt - vol[0]) / vol[1])
    cel = math.exp(math.log(300) * (1 - k) + math.log(W / 137) * k); ss = 2 if cel < 40 else 1   # 137 x 243,3 = 33.333
    w, h = W * ss, H * ss; c = cel * ss; x = (np.arange(w) - w / 2) / c + .5; y = (np.arange(h) - h * .56) / c + .5
    ix, iy = np.floor(x), np.floor(y); g = .13; mx = (np.abs(x - ix - .5) < .5 - g); my = (np.abs(y - iy - .5) < .5 - g)
    m = my[:, None] & mx[None, :]; tom = ((ix[None, :] * 7 + iy[:, None] * 13) % 5) * 5
    out = np.empty((h, w, 3), 'uint8'); base = np.array(NAVY)
    for i in range(3): out[..., i] = np.where(m, np.clip(GOLD[i] - tom, 0, 255), base[i])
    c0 = m & (iy == 0)[:, None] & (ix == 0)[None, :]; out[c0] = (250, 246, 238)
    im = Image.fromarray(out); return im.resize((W, H), Image.BOX) if ss > 1 else im

@lru_cache(None)
def mural(chave):
    f = json.loads(chave); S = 2; im = textura(W * S, H * S, (24, 34, 56), 12, 9).convert('RGBA')
    pos = []
    for it in f['itens']:
        if it['tipo'] == 'foto': o = foto_card(it['foto'], it['w'] * S, it['h'] * S, it.get('fx', .5), it.get('fy', .5))
        elif it['tipo'] == 'png': o = recorte(it['png'], it['w'] * S, 14)
        else:
            c = folha(it['w'] * S, it['h'] * S, 7); d = ImageDraw.Draw(c); d.text((c.width / 2, c.height * .40), it['l1'], font=inter('Bold', 52 * S), fill=RED, anchor='mm'); d.text((c.width / 2, c.height * .72), it['l2'], font=inter('SemiBold', 34 * S), fill=NAVY, anchor='mm'); o = sombra(c)
        cola(im, o, it['x'] * S, it['y'] * S, 1, it.get('rot', 0))
        if it.get('rotulo'): cola(im, etiqueta(it['rotulo'], 34 * S), it['x'] * S, (it['y'] + it.get('ry', 170)) * S, 1, -2)
        pos.append(((it.get('px', it['x'])) * S, it['py'] * S))
    for a, b in zip(pos, pos[1:]): traco(im, reta(a, b, .05, 900), 1, RED, 6)
    d = ImageDraw.Draw(im)
    for x, y in pos: d.ellipse((x - 21, y - 17, x + 25, y + 29), fill=(0, 0, 0, 90)); d.ellipse((x - 22, y - 22, x + 22, y + 22), fill=RED); d.ellipse((x - 12, y - 14, x - 1, y - 3), fill=(255, 190, 180))
    return im.convert('RGB')

# ------------------------------------------------ vídeo
class Reel:
    def __init__(s, cfg):
        s.cfg = cfg; s.total = cfg['fim']; F = s.falas = cfg['falas']; C = s.cenas = cfg['cenas']
        for i, b in enumerate(F): b['fim'] = F[i + 1]['t'] if i + 1 < len(F) else s.total
        for c in C: c['t'] = s.T(c['fala']) if isinstance(c['fala'], str) else F[c['fala']]['t']
        for i, c in enumerate(C):
            c['fim'] = C[i + 1]['t'] if i + 1 < len(C) else s.total
            for e in c.get('els', []): e['_t'] = s.T(e['t']); e['_f'] = s.T(e['ate']) if 'ate' in e else 1e9
        r = np.random.default_rng(1); s.grao = [r.normal(0, 3.2, (H // 2, W // 2, 1)).astype('float32').repeat(2, 0).repeat(2, 1) for _ in range(5)]
        y, x = np.mgrid[0:H, 0:W]; s.vin = (1 - .30 * np.clip(np.hypot((x - W / 2) / W, (y - H / 2) / H) * 1.5 - .45, 0, 1))[..., None].astype('float32')
        rr = random.Random(5); s.borda = [rr.uniform(-1, 1) for _ in range(90)]
    def T(s, v):
        if not isinstance(v, str): return float(v)
        m = re.match(r'f(\d+)([+-][\d.]+)?$', v); return s.falas[int(m[1])]['t'] + float(m[2] or 0)

    def el(s, L, e, t, k):
        lt = t - e['_t']
        if lt < 0 or t >= e['_f']: return
        x, y, rot = e.get('x', W / 2), e.get('y', 960), e.get('rot', 0); tp = e['tipo']; a = 1.; sc = e.get('esc', 1.)
        if tp in ('circulo', 'seta', 'risco', 'xis', 'linha'):
            cor = {'verm': RED, 'ouro': GOLD, 'azul': NAVY, 'branco': WHITE}[e.get('cor', 'verm')]; p = suave(lt / e.get('dur', .4)); lg = e.get('larg', 12)
            if tp == 'circulo': traco(L, oval(x, y, e['rx'], e['ry']), p, cor, lg)
            elif tp == 'xis':
                r = e['r']; traco(L, reta((x - r, y - r), (x + r, y + r), .05), p * 2, cor, lg); traco(L, reta((x + r, y - r), (x - r, y + r), -.05), p * 2 - 1, cor, lg)
            else: traco(L, reta(e['de'], e['para'], e.get('curva', 0), 260), p, cor, lg, tp == 'seta')
            return
        if tp == 'contador':
            p = ease(lt / e['dur']); v = e['de'] + (e['para'] - e['de']) * p; txt = 'R$ ' + f'{int(v):,}'.replace(',', '.')
            im = etiqueta(txt, e.get('tam', 96), e.get('cor', 'creme')); cola(L, im, x, y, back(lt / .3), rot); return
        if tp == 'carimbo': cola(L, carimbo(e['txt'], e.get('tam', 80), e.get('papel', False)), x, y, 1 + .9 * (1 - ease(lt / .18)), e.get('rot', -8), clamp(lt / .08)); return
        if tp == 'rasgado':
            A, B = metades(e['png'], e['w']); k2 = ease((lt - e.get('atraso', .35)) / .5); sh = math.sin(lt * 70) * 7 * (lt < e.get('atraso', .35))
            en = back(lt / .3); cola(L, B, x + 60 * k2 + sh, y + 120 * k2, en, rot - 13 * k2); cola(L, A, x - 40 * k2 + sh, y - 60 * k2, en, rot + 9 * k2); return
        if tp == 'estrela': cola(L, estrela(e.get('sz', 170)), x, y, back(lt / .4), lt * 50); return
        if tp == 'png': im = recorte(e['png'], e['w'], e.get('borda', 9), e.get('pb', False), e.get('ganho', 1.0))
        elif tp == 'foto': im = foto_card(e['foto'], e['w'], e['h'], e.get('fx', .5), e.get('fy', .5), e.get('pb', False))
        elif tp == 'etiqueta': im = etiqueta(e['txt'], e.get('tam', 44), e.get('cor', 'creme'))
        elif tp == 'folhinha': im = folhinha(e['mes'], e['dia'], e['ano'])
        elif tp == 'login': im = login(int(clamp((lt - .25) / e.get('dur', .9)) * 9))
        elif tp == 'predio': im = predio()
        elif tp == 'codigo': im = codigo()
        elif tp == 'checklist': im = checklist(tuple(e['itens']), sum(t >= s.T(q) for q in e['marcas']))
        elif tp == 'painel': im = painel(e['h'])
        elif tp == 'balao': im = balao(e['txt'], int(clamp((lt - .3) / e.get('dur', .9)) * len(e['txt'])))
        else: raise ValueError(tp)
        en = e.get('entra', 'cola'); p = back(lt / e.get('ed', .36))
        if en == 'cola': sc *= 1.35 - .35 * ease(lt / .2); a = clamp(lt / .07); rot += 5 * (1 - ease(lt / .22))
        elif en == 'cai': y -= (1 - p) * 1100; rot += (1 - p) * 22
        elif en == 'sobe': y += (1 - p) * 1200
        elif en == 'esq': x -= (1 - p) * 1100; rot -= (1 - p) * 10
        elif en == 'dir': x += (1 - p) * 1100; rot += (1 - p) * 10
        if t > e['_f'] - .16: q = ease((t - e['_f'] + .16) / .16); y += q * 160; a *= 1 - q
        x += e.get('vx', 0) * lt; y += e.get('vy', 0) * lt; sc *= 1 + e.get('vz', 0) * lt
        cola(L, im, x, y, sc, rot + (boil(t, k) if e.get('boil', True) else 0), a)

    def texto(s, im, b, papel, t):
        ws = [(w, i % 2 == 1) for i, p in enumerate(b['txt'].split('*')) for w in p.split()]
        if not ws: return
        d = ImageDraw.Draw(im); lt = t - b['t']; dur = b['fim'] - b['t']; tam = b.get('tam', 84); n = len(ws); rev = b['voz'] * .94 if 'voz' in b else max(.2, min(dur * .6, .2 * n)); maxw = W - 2 * SAFE_X
        F = lambda it: serif(tam * 1.2) if it else inter('Bold', tam); esp = texto_w(' ', inter('Bold', tam)); linhas = [[]]; cw = 0
        for w, it in ws:
            l = texto_w(w, F(it))
            if linhas[-1] and cw + l > maxw: linhas.append([]); cw = 0
            linhas[-1].append((w, it, l)); cw += l + esp
        y = b.get('y', 420); lh = tam * 1.18; y -= (len(linhas) - 1) * lh / 2; k = 0
        if b.get('faixa'):   # tira de papel atrás do texto (fundos muito desenhados)
            lw = max(sum(l for *_, l in li) + esp * (len(li) - 1) for li in linhas)
            cola(im, faixa(int(lw + 90), int(lh * len(linhas) + 50)), W / 2, y + (len(linhas) - 1) * lh / 2, 1.12 - .12 * ease(lt / .15), 0, clamp(lt / .08)); d = ImageDraw.Draw(im)
        for li in linhas:
            x = (W - sum(l for *_, l in li) - esp * (len(li) - 1)) / 2; k0 = k; xx = x
            if papel:   # marca-texto atrás das palavras em itálico
                for w, it, l in li:
                    q = ease((lt - k * rev / n - .08) / .2)
                    if it and q > 0: d.polygon([(xx - 14, y - tam * .42), (xx - 14 + (l + 30) * q, y - tam * .46), (xx - 14 + (l + 26) * q, y + tam * .5), (xx - 10, y + tam * .46)], fill=(222, 184, 112))
                    xx += l + esp; k += 1
                k = k0
            for w, it, l in li:
                a = ease((lt - k * rev / n) / .12)
                if a > 0:
                    yy = y + (1 - a) * 22 - (tam * .06 if it else 0); cor = NAVY if papel else (GOLD if it else WHITE)
                    if not papel:
                        for ox, oy in ((0, 5), (3, 3)): d.text((x + ox, yy + oy), w, font=F(it), fill=(6, 9, 16), anchor='lm')
                    d.text((x, yy), w, font=F(it), fill=cor, anchor='lm')
                x += l + esp; k += 1
            y += lh

    def cena(s, c, t):
        lt = t - c['t']; p = clamp(lt / max(.1, c['fim'] - c['t'])); f = c['fundo']; L = fundo(f, p, lt, t).convert('RGBA')
        for k, e in enumerate(c.get('els', [])): s.el(L, e, t, k)
        z0, z1 = c.get('cam', (1.0, 1.04)); z = z0 + (z1 - z0) * p; bate = [e['_t'] for e in c.get('els', []) if e.get('impacto')]; dx = dy = 0
        for q in bate:
            if 0 <= t - q < .22: w = (1 - (t - q) / .22) * 14; dx += math.sin(t * 95) * w; dy += math.cos(t * 83) * w; z = max(z, 1.03)
        if z > 1.001:
            cw, ch = W / z, H / z; l = clamp((W - cw) / 2 + dx, 0, W - cw); u = clamp((H - ch) / 2 + dy, 0, H - ch); L = L.resize((W, H), Image.BILINEAR, box=(l, u, l + cw, u + ch))
        return L

    def frame(s, t, guia=False):
        i = max(k for k, c in enumerate(s.cenas) if c['t'] <= t + 1e-6); c = s.cenas[i]; L = s.cena(c, t); D = .26
        papel = c['fundo']['tipo'] in ('papel', 'mapa') or c['fundo'].get('cor') in ('creme', 'ouro') or c['fundo']['tipo'] == 'quadrados'
        b = next((b for b in reversed(s.falas) if b['t'] <= t), None)
        if b: s.texto(L, b, b.get('papel', papel), t)
        if i and c.get('trans') == 'rasgo' and t - c['t'] < D:   # a cena nova entra como papel rasgado
            ant = s.cena(s.cenas[i - 1], c['t'] - .001); k = suave((t - c['t']) / D); y0 = H * 1.06 - k * H * 1.18; n = len(s.borda) - 1
            pts = [(W * j / n, y0 + s.borda[j] * 20 + math.sin(j * .5) * 26) for j in range(n + 1)]; m = Image.new('L', (W, H), 0)
            ImageDraw.Draw(m).polygon(pts + [(W, H * 2), (0, H * 2)], fill=255); pd = ImageDraw.Draw(ant)
            pd.polygon([(x, y - 26 - 9 * s.borda[-1 - j]) for j, (x, y) in enumerate(pts)] + [(W, H * 2), (0, H * 2)], fill=(248, 244, 236, 255)); ant.paste(L, (0, 0), m); L = ant
        s.fixo(L, t); a = np.asarray(L.convert('RGB'), 'float32') * s.vin + s.grao[int(t * 12) % 5]; im = Image.fromarray(np.clip(a, 0, 255).astype('uint8'))
        if guia:
            d = ImageDraw.Draw(im); d.rectangle((0, 0, W, SAFE_T), outline=(255, 0, 255), width=4); d.rectangle((0, SAFE_B, W, H), outline=(255, 0, 255), width=4); d.rectangle((W - 140, 1000, W, SAFE_B), outline=(255, 0, 255), width=4)
        return im

    def fixo(s, L, t):
        g = s.cfg
        if t >= g['cta_desde']:
            a = int(255 * ease((t - g['cta_desde'] - .2) / .4)); lay = Image.new('RGBA', (W, 560), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
            lg = Image.open(os.path.join(ROOT, 'ferramentas/marca/logo-claro.png')).convert('RGBA'); lg = lg.resize((250, int(250 * lg.height / lg.width)), Image.LANCZOS); lay.alpha_composite(lg, ((W - 250) // 2, 0)); y = lg.height + 34
            for l, f, c in [(q, inter('Medium', 28), (225, 228, 236)) for q in g['fontes']] + [(q, inter('SemiBold', 28), WHITE) for q in OAB] + [('Casos reais, explicados. @reisestevesadvogados', inter('Bold', 33), GOLD)]:
                d.text((W / 2, y), l, font=f, fill=c, anchor='mm'); y += 44
            lay.putalpha(lay.getchannel('A').point(lambda v: v * a // 255)); L.alpha_composite(lay, (0, g.get('assinatura_y', 1040)))
        else: L.alpha_composite(etiqueta(g['selo'], 34, 'azul'), (SAFE_X - 38, SAFE_T - 72))

def render(cfgp, a, b, out):
    r = Reel(json.load(open(cfgp)))
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-b:v', '9M', '-maxrate', '13M', '-bufsize', '18M', '-profile:v', 'high', '-pix_fmt', 'yuv420p',
                          '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709', '-threads', '1', out], stdin=subprocess.PIPE)
    for i in range(a, b): p.stdin.write(r.frame(i / FPS).tobytes())
    p.stdin.close(); assert p.wait() == 0

def main():
    cfgp = sys.argv[1]; cfg = json.load(open(cfgp)); ts = [a for a in sys.argv[2:] if a != '--guia']
    if ts:
        r = Reel(cfg)
        for k, q in enumerate(ts): r.frame(float(q), '--guia' in sys.argv).save(f'/tmp/reel3_{k}.jpg', quality=88)
        return
    from multiprocessing import Process
    n = int(cfg['fim'] * FPS); nome = os.path.splitext(os.path.basename(cfgp))[0]; out = os.path.join(ROOT, 'img/redes/reels', nome + '.mp4'); td = tempfile.mkdtemp(); k = os.cpu_count() or 2
    ps = [Process(target=render, args=(cfgp, n * i // k, n * (i + 1) // k, f'{td}/{i}.mp4')) for i in range(k)]
    [p.start() for p in ps]; [p.join() for p in ps]; assert all(p.exitcode == 0 for p in ps)
    open(f'{td}/l.txt', 'w').write(''.join(f"file '{td}/{i}.mp4'\n" for i in range(k)))
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{td}/l.txt']
    if cfg.get('audio'): cmd += ['-i', os.path.join(ROOT, cfg['audio']), '-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-t', str(cfg['fim'])]
    subprocess.check_call(cmd + ['-c:v', 'copy', '-movflags', '+faststart', out]); print('reel:', out)

if __name__ == '__main__': main()

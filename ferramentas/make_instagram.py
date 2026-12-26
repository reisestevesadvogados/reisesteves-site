#!/usr/bin/env python3
"""Gera a arte do Instagram de cada post do JUSLETTER em img/redes/jusletter/<slug>.jpg.

Padrão aprovado pelo Dr. Murilo (referência: post da taxação das Big Techs):
- 1080x1350 (4:5, formato padrão do feed);
- foto real de img/fontes/ ocupando a arte inteira (nunca imagem de IA);
- título em branco, Inter Display SemiBold, no alto à esquerda, com subtítulo em Regular;
- selo de duas linhas no canto superior direito (JUSLETTER | categoria);
- logo branco sem fundo centralizado embaixo e OABs dos sócios.

Campos opcionais no front matter do post:
  ig_title  título curto da arte (padrão: title)
  ig_sub    subtítulo da arte (padrão: primeira frase do summary)
  ig_focus  recorte vertical da foto, de 0 (topo) a 1 (base); padrão 0.5
  ig_fx     recorte horizontal da foto, de 0 (esquerda) a 1 (direita); padrão 0.5

Variante "cartão" (aprovada pelo Dr. Murilo em 26/12/2026; padrão para posts novos):
  ig_hook   título-gancho em forma de pergunta; trechos entre *asteriscos* saem em dourado
  ig_card   2 ou 3 linhas que explicam o ponto principal, num cartão azul-noite com o selo "Leia a legenda"
  Com ig_card preenchido, a arte sai no estilo cartão; sem ele, no estilo clássico (ig_title + ig_sub).
A foto vem de ferramentas/imagens.json; sem mapeamento, usa FOTO_PADRAO.

Também gera a versão de Stories (1080x1920) em img/redes/jusletter/stories/<slug>.jpg.

Uso: python3 ferramentas/make_instagram.py [slug ...]   (sem slug: gera todos)
"""
import glob, json, os, re, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'ferramentas'))
import build_jusletter as b

W, H, M = 1080, 1350, 84
FOTO_PADRAO = 'mf-equiparacao'
INTER = '/usr/share/fonts/opentype/inter/'
BRICOLAGE = os.path.join(ROOT, 'ferramentas/marca/bricolage.ttf')
OAB = 'Dr. Murilo Carvalho Esteves, OAB/SP 379.705  |  Dr. Guilherme Weckwerth dos Reis Moraes, OAB/SP 353.092'

def f(name, size):
    p = INTER + f'InterDisplay-{name}.otf'
    return ImageFont.truetype(p if os.path.exists(p) else BRICOLAGE, size)

_lg = Image.open(os.path.join(ROOT, 'ferramentas/marca/logo-claro.png')).convert('RGBA')
LOGO = Image.new('RGBA', _lg.size, (255, 255, 255, 255)); LOGO.putalpha(_lg.getchannel('A'))

def wrap(d, text, font, maxw):
    out, cur = [], ''
    for w in text.split():
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=font) <= maxw: cur = t
        else: out.append(cur); cur = w
    out.append(cur)
    return out

def photo(path, focus=0.5, fx=0.5):
    src = Image.open(path).convert('RGB')
    s = max(W / src.width, H / src.height)
    src = src.resize((round(src.width * s), round(src.height * s)), Image.LANCZOS)
    l = int((src.width - W) * fx); t = int((src.height - H) * focus)
    im = src.crop((l, t, l + W, t + H))
    im = ImageEnhance.Contrast(im).enhance(1.06); im = ImageEnhance.Color(im).enhance(1.05)
    return im.convert('RGBA')

def shade(im, top=.66, bottom=.5, reach=760):
    g = Image.new('L', (W, H)); d = ImageDraw.Draw(g)
    for y in range(H):
        a = max(0, top * (1 - (y / reach) ** 1.6)) + max(0, bottom * (y - (H - (400 if H == 1350 else 720))) / (400 if H == 1350 else 480))
        d.line([(0, y), (W, y)], fill=int(255 * min(a, .92)))
    sh = Image.new('RGBA', (W, H), (6, 12, 24, 255)); sh.putalpha(g)
    im.alpha_composite(sh)

def tag(d, lines, top=M - 10):
    ft = f('Medium', 19); tr = 4.2
    for i, t in enumerate(lines):
        chars = list(t); ws = [d.textlength(c, font=ft) for c in chars]
        cx = W - M - (sum(ws) + tr * (len(chars) - 1))
        for c, w in zip(chars, ws):
            d.text((cx, top + i * 28), c, font=ft, fill=(255, 255, 255, 235)); cx += w + tr

def first_sentence(s, maxlen=110):
    s = re.split(r'(?<=[.!?])\s', s.strip())[0]
    return s if len(s) <= maxlen else s[:maxlen].rsplit(' ', 1)[0] + '…'

NIGHT = (10, 20, 38); BRONZE = (184, 135, 90); GOLD = (227, 201, 166)
AREA = {'DIREITO DO CONSUMIDOR': BRONZE, 'DIREITO TRABALHISTA': (110, 150, 210), 'DIREITO PREVIDENCIÁRIO': (120, 170, 120),
        'GOLPES DIGITAIS E PIX': (220, 120, 100), 'GOLPES DIGITAIS': (220, 120, 100), 'FAMÍLIA E SUCESSÕES': (190, 130, 150),
        'CRIANÇAS E ADOLESCENTES ONLINE': (230, 190, 110), 'CRIADORES DE CONTEÚDO': (170, 140, 220),
        'RECUPERAÇÃO DE CONTAS': (110, 190, 200), 'EMPRESAS E PATRIMÔNIO': GOLD, 'MÉDICOS E CLÍNICAS': (120, 190, 170)}

def tokens(text):
    out, hl = [], False
    for part in re.split(r'(\*)', text):
        if part == '*': hl = not hl; continue
        for w in part.split():
            if out and w[0] in ',.;:!?)' and not hl: out[-1] = (out[-1][0] + w, out[-1][1])
            else: out.append((w, hl))
    return out

def wrap_tokens(d, toks, font, maxw):
    lines, cur = [], []
    for t in toks:
        test = cur + [t]
        if d.textlength(' '.join(w for w, _ in test), font=font) <= maxw or not cur: cur = test
        else: lines.append(cur); cur = [t]
    lines.append(cur); return lines

def draw_tokens(d, x, y, line, font, col, colhl):
    for w, h in line:
        d.text((x, y), w, font=font, fill=colhl if h else col); x += d.textlength(w + ' ', font=font)

def gradient(stops):
    g = Image.new('L', (W, H)); d = ImageDraw.Draw(g)
    for y in range(H):
        a = 0
        for y0, y1, a0, a1 in stops:
            if y0 <= y <= y1: a = max(a, a0 + (a1 - a0) * (y - y0) / max(1, y1 - y0))
        d.line([(0, y), (W, y)], fill=int(255 * a))
    sh = Image.new('RGBA', (W, H), NIGHT + (255,)); sh.putalpha(g); return sh

def cartao(p, foto, out):
    st = H == 1920
    im = photo(foto, float(p.get('ig_focus', .5)), float(p.get('ig_fx', .5)))
    hook = p.get('ig_hook') or p.get('ig_title') or p['title']
    d0 = ImageDraw.Draw(im); size = 84
    while True:
        ft = f('SemiBold', size); lines = wrap_tokens(d0, tokens(hook), ft, W - 2 * M - 30)
        if len(lines) <= 4 or size <= 62: break
        size -= 4
    lh = int(size * 1.1); y0 = 300 if st else 170
    im.alpha_composite(gradient([(0, y0 + lh * len(lines) + 160, .78, 0), (H - (900 if st else 640), H, 0, .9)]))
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
    for i, ln in enumerate(lines): draw_tokens(ds, M - 3, y0 + i * lh, ln, ft, (0, 0, 0, 140), (0, 0, 0, 140))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(im)
    cat = p.get('category', '').upper(); top = 170 if st else M - 10
    tag(d, ['JUSLETTER', cat], top=top)
    d.rectangle([W - M - 46, top + 64, W - M, top + 68], fill=AREA.get(cat, BRONZE))
    for i, ln in enumerate(lines): draw_tokens(d, M - 3, y0 + i * lh, ln, ft, (255, 255, 255), GOLD)
    fc = f('Regular', 33); tl = wrap(d, p['ig_card'], fc, W - 2 * M - 88)
    ch = 44 + len(tl) * 46 + 30 + 52 + 40; cy = H - (360 if st else 250) - ch
    box = Image.new('RGBA', (W, H), (0, 0, 0, 0)); db = ImageDraw.Draw(box)
    db.rounded_rectangle([M, cy, W - M, cy + ch], 28, fill=NIGHT + (205,), outline=(255, 255, 255, 40), width=2)
    db.rectangle([M + 44, cy + 30, M + 92, cy + 34], fill=GOLD)
    im.alpha_composite(box); d = ImageDraw.Draw(im); y = cy + 54
    for ln in tl: d.text((M + 44, y), ln, font=fc, fill=(255, 255, 255, 240)); y += 46
    y += 22; fp = f('SemiBold', 24); lab = 'Leia a legenda'; pw = d.textlength(lab, font=fp) + 64
    d.rounded_rectangle([M + 44, y, M + 44 + pw, y + 50], 25, fill=BRONZE)
    d.text((M + 44 + 32, y + 25), lab, font=fp, fill='white', anchor='lm')
    lg = LOGO.resize((230, round(LOGO.height * 230 / LOGO.width)), Image.LANCZOS)
    im.alpha_composite(lg, ((W - lg.width) // 2, H - lg.height - (290 if st else 70)))
    d.text((W // 2, H - (250 if st else 50)), OAB, font=f('Regular', 17), fill=(255, 255, 255, 150), anchor='mt')
    im.convert('RGB').save(out, quality=92, optimize=True, progressive=True)

def arte(p, foto, out, altura=1350):
    global H, Y0
    H = altura; Y0 = 180 if altura == 1350 else 300
    if p.get('ig_card'): return cartao(p, foto, out)
    im = photo(foto, float(p.get('ig_focus', .5)), float(p.get('ig_fx', .5)))
    title = p.get('ig_title') or p['title']
    sub = p.get('ig_sub') or first_sentence(p.get('summary', ''))
    d0 = ImageDraw.Draw(im)
    size = 92
    while True:
        ft = f('SemiBold', size); tl = wrap(d0, title, ft, W - 2 * M - 40)
        if len(tl) <= 4 or size <= 64: break
        size -= 6
    fs = f('Regular', 36); sl = wrap(d0, sub, fs, 800)
    lh = int(size * 1.09)
    reach = Y0 + len(tl) * lh + 26 + len(sl) * 48 + 220
    shade(im, reach=max(640, reach))
    def texts(d, col=None):
        y = Y0
        for ln in tl: d.text((M - 4, y), ln, font=ft, fill=col or 'white'); y += lh
        y += 26
        for ln in sl: d.text((M, y), ln, font=fs, fill=col or (255, 255, 255, 240)); y += 48
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); texts(ImageDraw.Draw(sh), (0, 0, 0, 150))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(im)
    tag(d, ['JUSLETTER', p.get('category', '').upper()], top=M - 10 if H == 1350 else 170)
    texts(d)
    lg = LOGO.resize((250, round(LOGO.height * 250 / LOGO.width)), Image.LANCZOS)
    im.alpha_composite(lg, ((W - lg.width) // 2, H - lg.height - (70 if H == 1350 else 290)))
    d.text((W // 2, H - (52 if H == 1350 else 250)), OAB, font=f('Regular', 17), fill=(255, 255, 255, 150), anchor='mt')
    im.convert('RGB').save(out, quality=92, optimize=True, progressive=True)

def main():
    want = set(sys.argv[1:])
    mapping = json.load(open(os.path.join(ROOT, 'ferramentas/imagens.json'), encoding='utf-8'))
    out = os.path.join(ROOT, 'img/redes/jusletter'); os.makedirs(os.path.join(out, 'stories'), exist_ok=True)
    n = 0
    for fp in sorted(glob.glob(os.path.join(ROOT, 'conteudo/jusletter/*.md'))):
        p = b.parse(fp)
        if want and p['slug'] not in want: continue
        nome = mapping.get(p['slug']) or FOTO_PADRAO
        foto = os.path.join(ROOT, 'img/fontes', f'{nome}.jpg')
        if not os.path.exists(foto): foto = os.path.join(ROOT, 'img/fontes', f'{FOTO_PADRAO}.jpg')
        arte(p, foto, os.path.join(out, f"{p['slug']}.jpg"))
        arte(p, foto, os.path.join(out, 'stories', f"{p['slug']}.jpg"), altura=1920); n += 1
    print('artes instagram:', n)

if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Reel de tipografia animada (1080x1920, 30 fps, sem áudio) no padrão Reis Esteves.

Uso: python3 ferramentas/make_reel.py conteudo/redes/reels/<nome>.json
Saída: img/redes/reels/<nome>.mp4

JSON: {"foto": "<nome em img/fontes>", "cenas": [
  {"dur": 2.8, "linhas": ["Recebeu o boleto do IPVA", "*pelo WhatsApp?*"], "tam": 78, "foto": true},
  {"dur": 3.0, "linhas": [...], "itens": ["...", "..."]},
  {"dur": 4.0, "cta": true, "linhas": ["comenta *IPVA*", "que eu te mando o passo a passo"]}]}
Trechos entre *asteriscos* saem em itálico serifado dourado. O áudio é colocado no app
do Instagram (áudio em alta), por isso o vídeo sai sem som.
"""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30
INTER = '/usr/share/fonts/opentype/inter/'
SERIF = '/mnt/skills/examples/canvas-design/canvas-fonts/InstrumentSerif-Italic.ttf'
if not os.path.exists(SERIF):
    SERIF = '/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf'
GOLD = (201, 162, 104); WHITE = (255, 255, 255); NAVY = (14, 22, 38)
OAB = 'Dr. Murilo Carvalho Esteves, OAB/SP 379.705  |  Dr. Guilherme Weckwerth dos Reis Moraes, OAB/SP 353.092'
AVISO = 'Conteúdo informativo. Cada caso exige análise individual.'
CX0, CY0, CX1, CY1 = 90, 430, 990, 1440  # cartão central

def inter(n, s):
    return ImageFont.truetype(INTER + f'InterDisplay-{n}.otf', s)

def serif(s):
    return ImageFont.truetype(SERIF, s)

_lg = Image.open(os.path.join(ROOT, 'ferramentas/marca/logo-claro.png')).convert('RGBA')
LOGO = Image.new('RGBA', _lg.size, (255, 255, 255, 255)); LOGO.putalpha(_lg.getchannel('A'))

def ease(t):
    t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3

def segs(text):
    out, it = [], False
    for i, p in enumerate(text.split('*')):
        if p: out.append((p, i % 2 == 1))
    return out

def seg_font(it, size):
    return serif(int(size * 1.18)) if it else inter('SemiBold', size)

def line_w(d, text, size):
    return sum(d.textlength(p, font=seg_font(it, size)) for p, it in segs(text))

def wrap(d, text, size, maxw):
    # quebra preservando marcações: trabalha palavra a palavra
    words, out, cur, it = text.split(' '), [], '', False
    for w in words:
        t = (cur + ' ' + w).strip()
        if line_w(d, t.replace('*', '') if False else t, size) <= maxw or not cur:
            cur = t
        else:
            if cur.count('*') % 2: cur += '*'; w = '*' + w
            out.append(cur); cur = w
    out.append(cur)
    return out

def draw_line(layer, text, size, cy, alpha):
    d = ImageDraw.Draw(layer)
    x = (W - line_w(d, text, size)) / 2
    for p, it in segs(text):
        fnt = seg_font(it, size)
        col = GOLD if it else WHITE
        dy = -int(size * 0.06) if it else 0
        d.text((x, cy + dy), p, font=fnt, fill=col + (int(255 * alpha),), anchor='lm')
        x += d.textlength(p, font=fnt)

def background(foto):
    src = Image.open(os.path.join(ROOT, 'img/fontes', foto + '.jpg')).convert('RGB')
    BW, BH = int(W * 1.12), int(H * 1.12)
    s = max(BW / src.width, BH / src.height)
    src = src.resize((round(src.width * s), round(src.height * s)), Image.LANCZOS)
    l, t = (src.width - BW) // 2, (src.height - BH) // 2
    bg = src.crop((l, t, l + BW, t + BH)).filter(ImageFilter.GaussianBlur(6))
    shade = Image.new('RGB', bg.size, NAVY)
    return Image.blend(bg, shade, 0.45)

def inset_photo(foto, w, h):
    src = Image.open(os.path.join(ROOT, 'img/fontes', foto + '.jpg')).convert('RGB')
    s = max(w / src.width, h / src.height)
    src = src.resize((round(src.width * s), round(src.height * s)), Image.LANCZOS)
    l, t = (src.width - w) // 2, (src.height - h) // 2
    im = src.crop((l, t, l + w, t + h)).convert('RGBA')
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w, h), 28, fill=255)
    im.putalpha(m); return im

def card_layer():
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle((CX0, CY0, CX1, CY1), 44, fill=NAVY + (232,))
    return lay

def scene_layer(sc, t, foto_inset):
    """Camada RGBA com o conteúdo da cena no instante t (segundos desde o início da cena)."""
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    size = sc.get('tam', 64); maxw = CX1 - CX0 - 120
    blocks = []  # (tipo, conteúdo, altura)
    if sc.get('foto'): blocks.append(('foto', None, 330 + 50))
    lines = []
    for ln in sc.get('linhas', []): lines += wrap(d, ln, size, maxw)
    for ln in lines: blocks.append(('linha', ln, int(size * 1.32)))
    if sc.get('itens'):
        blocks.append(('esp', None, 40))
        for it in sc['itens']:
            for k, ln in enumerate(wrap(d, it, 44, maxw - 60)):
                blocks.append(('item', (ln, k == 0), 62))
            blocks.append(('esp', None, 18))
    if sc.get('cta'):
        blocks.append(('esp', None, 50)); blocks.append(('logo', None, 120))
    total = sum(b[2] for b in blocks)
    y = (CY0 + CY1) / 2 - total / 2
    step = sc.get('ritmo', 0.32); i = 0
    for kind, val, hgt in blocks:
        if kind == 'esp': y += hgt; continue
        a = ease((t - 0.08 - i * step) / 0.35); off = (1 - a) * 34
        if a > 0:
            if kind == 'foto':
                ph = foto_inset.copy(); ph.putalpha(ph.getchannel('A').point(lambda v: int(v * a)))
                lay.alpha_composite(ph, ((W - ph.width) // 2, int(y + off)))
            elif kind == 'linha':
                draw_line(lay, val, size, y + hgt / 2 + off, a)
            elif kind == 'item':
                ln, first = val; fnt = inter('Medium', 44)
                x0 = CX0 + 90
                if first:
                    d.ellipse((x0 - 34, y + hgt / 2 - 8 + off, x0 - 18, y + hgt / 2 + 8 + off), fill=GOLD + (int(255 * a),))
                xx = x0
                for p, itl in segs(ln):
                    fn = serif(52) if itl else fnt
                    d.text((xx, y + hgt / 2 + off), p, font=fn, fill=(GOLD if itl else WHITE) + (int(255 * a),), anchor='lm')
                    xx += d.textlength(p, font=fn)
            elif kind == 'logo':
                lg = LOGO.copy(); lw = 300; lg = lg.resize((lw, int(lg.height * lw / lg.width)), Image.LANCZOS)
                lg.putalpha(lg.getchannel('A').point(lambda v: int(v * a)))
                lay.alpha_composite(lg, ((W - lg.width) // 2, int(y + off)))
        y += hgt; i += 1
    return lay

def frame(bg, card, sc, t, T, gt, total, foto_inset):
    # fundo com zoom lento
    z = 1 + 0.06 * (gt / total)
    bw, bh = int(W * 1.12 / z * z), int(H * 1.12)
    cw, ch = int(bg.width / z), int(bg.height / z)
    l, tp = (bg.width - cw) // 2, (bg.height - ch) // 2
    base = bg.crop((l, tp, l + cw, tp + ch)).resize((W, H), Image.BILINEAR).convert('RGBA')
    base.alpha_composite(card)
    lay = scene_layer(sc, t, foto_inset)
    fade_out = 1 - ease((t - (T - 0.28)) / 0.28) if not sc.get('cta') else 1
    if fade_out < 1:
        lay.putalpha(lay.getchannel('A').point(lambda v: int(v * fade_out)))
    base.alpha_composite(lay)
    d = ImageDraw.Draw(base)
    d.text((W / 2, CY1 + 70), AVISO, font=inter('Regular', 30), fill=(255, 255, 255, 215), anchor='mm')
    d.text((W / 2, 300), 'JUSLETTER  ·  REIS ESTEVES ADVOGADOS', font=inter('SemiBold', 26), fill=GOLD + (255,), anchor='mm')
    if sc.get('cta'):
        d.text((W / 2, CY1 + 118), OAB, font=inter('Regular', 21), fill=(255, 255, 255, 190), anchor='mm')
    return base.convert('RGB')

def main(cfg_path):
    cfg = json.load(open(cfg_path)); nome = os.path.splitext(os.path.basename(cfg_path))[0]
    out_dir = os.path.join(ROOT, 'img/redes/reels'); os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, nome + '.mp4'); tmp = out[:-4] + '.tmp.mp4'
    bg = background(cfg['foto']); card = card_layer(); inset = inset_photo(cfg['foto'], 620, 330)
    total = sum(s['dur'] for s in cfg['cenas'])
    if len(sys.argv) > 2:  # prévia: python3 make_reel.py cfg.json 3.1 10.4 ...
        for k, ts in enumerate(sys.argv[2:]):
            ts = float(ts); acc = 0
            for sc in cfg['cenas']:
                if ts < acc + sc['dur']: break
                acc += sc['dur']
            frame(bg, card, sc, ts - acc, sc['dur'], ts, total, inset).save(f'/tmp/reel_prev_{k}.jpg', quality=88)
        return
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                          '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18',
                          '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
    gt = 0.0
    for sc in cfg['cenas']:
        n = int(round(sc['dur'] * FPS))
        for i in range(n):
            t = i / FPS
            p.stdin.write(frame(bg, card, sc, t, sc['dur'], gt + t, total, inset).tobytes())
        gt += sc['dur']
    p.stdin.close()
    if p.wait() == 0:
        os.replace(tmp, out); print('reel:', out, f'{total:.1f}s')
    else:
        sys.exit('ffmpeg falhou')

if __name__ == '__main__':
    main(sys.argv[1])

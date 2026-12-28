#!/usr/bin/env python3
"""Reel em camadas, sincronizado com a narração (1080x1920, 30 fps).

Uso: python3 ferramentas/make_reel2.py conteudo/redes/reels/<nome>.json [t1 t2 ...]
     (com tempos: só gera quadros de prévia em /tmp/reel2_prev_N.jpg)

JSON:
{"audio": "caminho/narracao.mp3", "fundo": "<foto em img/fontes>", "cta": "INCIDENTE",
 "gancho": {"ate": 2.4, "foto": "<foto>", "legenda": "quinze mil reais derrubaram *quinhentos milhões*"},
 "beats": [{"t": 0.0, "txt": "Março de *2025.*", "vis": {"tipo": "foto", "foto": "mf2-corredor"}}, ...]}

Tipos de visual: foto (cartão com foto), contador (de/ate/prefixo), chips, cadeado, x (risca o anterior),
checklist (itens), carimbo (texto), cofre, estrela (asterisco da marca), nada.
Cada beat dura até o próximo. As palavras entram uma a uma nos primeiros 55% do beat.
"""
import json, math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30
INTER = '/usr/share/fonts/opentype/inter/'
SERIF = '/mnt/skills/examples/canvas-design/canvas-fonts/InstrumentSerif-Italic.ttf'
GOLD = (201, 162, 104); WHITE = (255, 255, 255); NAVY = (14, 22, 38); INK = (10, 12, 16)
OAB = 'Dr. Murilo Carvalho Esteves, OAB/SP 379.705  |  Dr. Guilherme Weckwerth dos Reis Moraes, OAB/SP 353.092'

# janela (tela do "monitor") dentro do quadro
MX0, MY0, MX1, MY1 = 70, 300, 1010, 1560   # monitor (com moldura)
WX0, WY0, WX1, WY1 = 96, 326, 984, 1534    # área útil da janela

_fc = {}
def inter(n, s):
    k = (n, s)
    if k not in _fc: _fc[k] = ImageFont.truetype(INTER + f'InterDisplay-{n}.otf', s)
    return _fc[k]
def serif(s):
    k = ('S', s)
    if k not in _fc: _fc[k] = ImageFont.truetype(SERIF, s)
    return _fc[k]

def ease(t): t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3
def back(t):  # entrada com leve "overshoot"
    t = max(0.0, min(1.0, t)); c = 1.70158; return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2

def segs(text):
    return [(p, i % 2 == 1) for i, p in enumerate(text.split('*')) if p]

def words(text):
    out = []
    for p, it in segs(text):
        for w in p.split(' '):
            if w: out.append((w, it))
    return out

def load(foto, w, h, radius=26):
    src = Image.open(os.path.join(ROOT, 'img/fontes', foto + '.jpg')).convert('RGB')
    s = max(w / src.width, h / src.height)
    src = src.resize((round(src.width * s), round(src.height * s)), Image.LANCZOS)
    l, t = (src.width - w) // 2, (src.height - h) // 2
    im = src.crop((l, t, l + w, t + h)).convert('RGBA')
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius, fill=255)
    im.putalpha(m); return im

def shadowed(im, blur=18, off=14, alpha=150):
    pad = blur * 3
    out = Image.new('RGBA', (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    sh = Image.new('RGBA', im.size, (0, 0, 0, alpha)); sh.putalpha(im.getchannel('A').point(lambda v: v * alpha // 255))
    out.alpha_composite(sh, (pad, pad + off)); out = out.filter(ImageFilter.GaussianBlur(blur))
    out.alpha_composite(im, (pad, pad)); return out

def paste_center(base, im, cx, cy, scale=1.0, rot=0.0, alpha=1.0):
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BILINEAR)
    if rot: im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    if alpha < 1: im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * alpha)))
    base.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

# ---------- objetos desenhados ----------
def obj_chip(sz=150):
    im = Image.new('RGBA', (sz, int(sz * 1.25)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon([(0, 0), (sz * .7, 0), (sz, sz * .3), (sz, sz * 1.25), (0, sz * 1.25)], fill=(232, 232, 236))
    d.rounded_rectangle((sz * .22, sz * .45, sz * .78, sz * 1.0), 10, fill=GOLD)
    for k in range(1, 3): d.line((sz * .22, sz * (.45 + .183 * k), sz * .78, sz * (.45 + .183 * k)), fill=(150, 118, 70), width=3)
    d.line((sz * .5, sz * .45, sz * .5, sz * 1.0), fill=(150, 118, 70), width=3)
    return shadowed(im, 10, 8, 120)

def obj_lock(sz=260, aberto=0.0):
    im = Image.new('RGBA', (sz, int(sz * 1.3)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    lift = int(aberto * sz * .18)
    d.arc((sz * .2, sz * .02 - lift, sz * .8, sz * .62 - lift), 180, 360, fill=(200, 204, 212), width=int(sz * .09))
    d.line((sz * .2 + sz * .045, sz * .32 - lift, sz * .2 + sz * .045, sz * .55), fill=(200, 204, 212), width=int(sz * .09))
    d.line((sz * .8 - sz * .045, sz * .32 - lift, sz * .8 - sz * .045, sz * .5 - lift), fill=(200, 204, 212), width=int(sz * .09))
    d.rounded_rectangle((sz * .08, sz * .5, sz * .92, sz * 1.25), 28, fill=GOLD)
    d.ellipse((sz * .43, sz * .75, sz * .57, sz * .89), fill=NAVY); d.rectangle((sz * .48, sz * .85, sz * .52, sz * 1.02), fill=NAVY)
    return shadowed(im)

def obj_safe(sz=360, aberto=0.0):
    im = Image.new('RGBA', (sz, sz), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, sz, sz), 30, fill=(60, 66, 78)); d.rounded_rectangle((18, 18, sz - 18, sz - 18), 22, fill=(34, 38, 48))
    glow = int(220 * aberto)
    d.ellipse((sz * .2, sz * .2, sz * .8, sz * .8), fill=(min(255, 40 + glow), min(255, 34 + int(glow * .75)), 20))
    if aberto < .5:
        d.ellipse((sz * .2, sz * .2, sz * .8, sz * .8), fill=(120, 126, 138))
        for k in range(8):
            a = k * math.pi / 4 + aberto * 6
            d.line((sz / 2, sz / 2, sz / 2 + math.cos(a) * sz * .26, sz / 2 + math.sin(a) * sz * .26), fill=(70, 74, 86), width=10)
        d.ellipse((sz * .42, sz * .42, sz * .58, sz * .58), fill=GOLD)
    return shadowed(im)

def obj_star(sz=150, rot=0):
    im = Image.new('RGBA', (sz, sz), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k in range(6):
        a = math.radians(rot + k * 30)
        d.line((sz / 2 - math.cos(a) * sz * .46, sz / 2 - math.sin(a) * sz * .46, sz / 2 + math.cos(a) * sz * .46, sz / 2 + math.sin(a) * sz * .46), fill=GOLD, width=int(sz * .07))
    return im

def obj_stamp(text, sz=420):
    f = inter('Bold', 64); tw = int(ImageDraw.Draw(Image.new('RGB', (1, 1))).textlength(text, font=f))
    im = Image.new('RGBA', (tw + 80, 130), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((4, 4, im.width - 4, im.height - 4), 16, outline=(214, 74, 64), width=8)
    d.text((im.width / 2, im.height / 2), text, font=f, fill=(214, 74, 64), anchor='mm')
    return im

def obj_check(items, prog):
    w, lh = 700, 92; im = Image.new('RGBA', (w, lh * len(items) + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w, im.height), 28, fill=(244, 240, 232))
    for i, it in enumerate(items):
        y = 30 + i * lh; done = prog * len(items) > i + .35
        d.rounded_rectangle((34, y + 18, 84, y + 68), 10, outline=NAVY, width=5, fill=GOLD if done else None)
        if done: d.line((46, y + 44, 58, y + 58, 74, y + 30), fill=NAVY, width=7)
        d.text((110, y + 44), it, font=inter('SemiBold', 40), fill=NAVY, anchor='lm')
    return shadowed(im)

# ---------- cena ----------
class Reel:
    def __init__(self, cfg):
        self.cfg = cfg; self.beats = cfg['beats']
        for i, b in enumerate(self.beats):
            b['fim'] = self.beats[i + 1]['t'] if i + 1 < len(self.beats) else cfg['fim']
        self.total = cfg['fim']
        bg = Image.open(os.path.join(ROOT, 'img/fontes', cfg['fundo'] + '.jpg')).convert('RGB')
        BW, BH = int(W * 1.15), int(H * 1.15); s = max(BW / bg.width, BH / bg.height)
        bg = bg.resize((round(bg.width * s), round(bg.height * s)), Image.LANCZOS)
        l, t = (bg.width - BW) // 2, (bg.height - BH) // 2
        bg = bg.crop((l, t, l + BW, t + BH)).filter(ImageFilter.GaussianBlur(3))
        self.bg = Image.blend(bg, Image.new('RGB', bg.size, (8, 12, 20)), .35)
        g = cfg.get('gancho')
        self.hook = None
        if g:
            hb = Image.open(os.path.join(ROOT, 'img/fontes', g['foto'] + '.jpg')).convert('RGB')
            s = max(W * 1.1 / hb.width, H * 1.1 / hb.height)
            hb = hb.resize((round(hb.width * s), round(hb.height * s)), Image.LANCZOS)
            self.hook = hb
        self.cache = {}

    def card(self, foto, w=620, h=440):
        k = ('card', foto, w, h)
        if k not in self.cache: self.cache[k] = shadowed(load(foto, w, h))
        return self.cache[k]

    def png(self, path, w):
        k = ('png', path, w)
        if k not in self.cache:
            im = Image.open(os.path.join(ROOT, 'img/fontes', path)).convert('RGBA')
            im = im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)
            self.cache[k] = shadowed(im, 22, 18, 160)
        return self.cache[k]

    def cena(self, path, t, lt):
        k = ('cena', path)
        if k not in self.cache:
            im = Image.open(os.path.join(ROOT, 'img/fontes', path)).convert('RGB')
            ww, hh = WX1 - WX0, WY1 - WY0; s = max(ww * 1.12 / im.width, hh * 1.12 / im.height)
            self.cache[k] = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
        im = self.cache[k]; ww, hh = WX1 - WX0, WY1 - WY0
        z = 1 + .05 * min(1, lt / 3); cw, ch = int(ww / z * 1.0), int(hh / z)
        l = (im.width - cw) // 2; tp = (im.height - ch) // 2
        c = im.crop((l, tp, l + cw, tp + ch)).resize((ww, hh), Image.BILINEAR).convert('RGBA')
        g = Image.new('L', (1, hh)); 
        for y in range(hh): g.putpixel((0, y), int(200 * max(0, 1 - y / (hh * .45)) + 90 * max(0, (y - hh * .7) / (hh * .3))))
        c = Image.alpha_composite(c, Image.merge('RGBA', [Image.new('L', (ww, hh), 0)] * 3 + [g.resize((ww, hh))]))
        m = Image.new('L', (ww, hh), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, ww - 1, hh - 1), 26, fill=255); c.putalpha(m)
        return c

    def beat_at(self, t):
        for b in self.beats:
            if b['t'] <= t < b['fim']: return b
        return self.beats[-1]

    def draw_text(self, lay, b, t):
        d = ImageDraw.Draw(lay); dur = b['fim'] - b['t']; lt = t - b['t']
        ws = words(b['txt']); n = len(ws); size = b.get('tam', 58)
        reveal = max(.35, min(dur * .55, 0.22 * n + .2))
        # quebra em linhas
        maxw = WX1 - WX0 - 120; lines, cur, cw = [], [], 0
        for w, it in ws:
            f = serif(int(size * 1.2)) if it else inter('SemiBold', size)
            ww = d.textlength(w + ' ', font=f)
            if cur and cw + ww > maxw: lines.append((cur, cw)); cur, cw = [], 0
            cur.append((w, it, ww)); cw += ww
        lines.append((cur, cw))
        y0 = b.get('y', WY0 + 230); idx = 0
        for li, (ln, lw) in enumerate(lines):
            x = (W - lw) / 2; y = y0 + li * size * 1.3
            for w, it, ww in ln:
                a = ease((lt - idx * reveal / max(1, n)) / .18)
                if a > 0:
                    f = serif(int(size * 1.2)) if it else inter('SemiBold', size)
                    col = GOLD if it else WHITE
                    d.text((x, y + (1 - a) * 18 - (size * .07 if it else 0)), w, font=f, fill=col + (int(255 * a),), anchor='lm')
                x += ww; idx += 1

    def draw_vis(self, lay, b, t):
        v = b.get('vis') or {}; tp = v.get('tipo', 'nada'); lt = t - b['t']; dur = b['fim'] - b['t']
        cx, cy = W / 2, v.get('y', WY0 + 720)
        a_in = 1.0 if v.get('cont') else back(lt / .45); fade = 1 - ease((lt - (dur - .18)) / .18) if v.get('sai', True) else 1
        if tp == 'nada' or a_in <= 0: return
        if tp == 'cena':
            c = self.cena(v['foto'], t, lt)
            if fade < 1 or lt < .25:
                c = c.copy(); al = min(1, lt / .25) * fade; c.putalpha(c.getchannel('A').point(lambda q: int(q * al)))
            lay.alpha_composite(c, (WX0, WY0)); return
        if tp == 'recorte':
            im = self.png(v['png'], v.get('w', 560)); modo = v.get('modo', 'cai')
            if modo == 'cai':
                k = back(lt / .5); y = cy - (1 - k) * 700; r = v.get('rot', -6) * k + (1 - k) * 25
                paste_center(lay, im, cx, y, 1, r, min(1, lt / .15) * fade)
            elif modo == 'zoom':
                k = back(lt / .45); paste_center(lay, im, cx, cy, .6 + .4 * k + .04 * lt, v.get('rot', 0), min(1, k) * fade)
            elif modo == 'treme':
                k = back(lt / .4); sh = math.sin(lt * 60) * 10 * max(0, 1 - abs(lt - .9) / .4)
                paste_center(lay, im, cx + sh, cy + (1 - k) * 160, 1, v.get('rot', 4), min(1, k) * fade)
            elif modo == 'desliza':
                k = back(lt / .5); paste_center(lay, im, cx + (1 - k) * 900 * v.get('lado', 1), cy, 1, v.get('rot', -4) * k, fade)
            if v.get('risca'):
                d = ImageDraw.Draw(lay); p1 = ease((lt - .35) / .18); p2 = ease((lt - .5) / .18); L = 220
                if p1 > 0: d.line((cx - L, cy - L, cx - L + 2 * L * p1, cy - L + 2 * L * p1), fill=(214, 74, 64, 255), width=24)
                if p2 > 0: d.line((cx + L, cy - L, cx + L - 2 * L * p2, cy - L + 2 * L * p2), fill=(214, 74, 64, 255), width=24)
            return
        if tp == 'foto':
            im = self.card(v['foto'], v.get('w', 620), v.get('h', 440))
            paste_center(lay, im, cx + (1 - a_in) * v.get('dx', 0), cy + (1 - a_in) * 120, .85 + .15 * a_in + .03 * lt / max(dur, .1), v.get('rot', -3) * a_in, min(1, a_in) * fade)
        elif tp == 'fotos':  # leque de 3
            for k, f in enumerate(v['fotos']):
                ak = back((lt - k * .12) / .4)
                if ak <= 0: continue
                paste_center(lay, self.card(f, 360, 270), cx + (k - 1) * 250 * ak, cy + (1 - ak) * 200 + abs(k - 1) * 30, 1, (k - 1) * -9 * ak, min(1, ak) * fade)
        elif tp == 'contador':
            p = ease((lt - .1) / max(.4, dur * .6)); val = v['de'] + (v['ate'] - v['de']) * p
            s = v.get('prefixo', 'R$ ') + f"{int(val):,}".replace(',', '.') + v.get('sufixo', '')
            d = ImageDraw.Draw(lay); f = inter('Bold', v.get('tam', 120))
            d.text((cx, cy), s, font=f, fill=GOLD + (int(255 * min(1, a_in) * fade),), anchor='mm')
            if v.get('legenda'): d.text((cx, cy + 100), v['legenda'], font=serif(56), fill=WHITE + (int(230 * fade),), anchor='mm')
        elif tp == 'chips':
            for k in range(3):
                ak = back((lt - k * .1) / .4)
                if ak > 0: paste_center(lay, obj_chip(), cx + (k - 1) * 200 * ak, cy + (1 - ak) * -260, 1, (k - 1) * 14 * ak + 8, min(1, ak) * fade)
        elif tp == 'cadeado':
            ab = ease((lt - .5) / .4) if v.get('abre') else 0
            paste_center(lay, obj_lock(aberto=ab), cx, cy + (1 - a_in) * 120, .8 + .2 * a_in, 0, min(1, a_in) * fade)
        elif tp == 'cofre':
            ab = ease((lt - .4) / .6)
            paste_center(lay, obj_safe(aberto=ab), cx, cy + (1 - a_in) * 120, .85 + .15 * a_in, 0, min(1, a_in) * fade)
        elif tp == 'estrela':
            paste_center(lay, obj_star(v.get('sz', 150), lt * 90), cx, cy, a_in, 0, min(1, a_in) * fade)
        elif tp == 'carimbo':
            s = 1.8 - .8 * ease(lt / .22)
            paste_center(lay, obj_stamp(v['texto']), cx, cy, s, -8, min(1, lt / .12) * fade)
        elif tp == 'checklist':
            prog = (t - v.get('desde', b['t'])) / v.get('dur', max(.5, dur * .7))
            paste_center(lay, obj_check(v['itens'], prog), cx, cy + (1 - a_in) * 120, 1, 0, min(1, a_in) * fade)
        elif tp == 'x':  # cartão + X riscando
            im = self.card(v['foto'], 560, 400)
            fall = ease((lt - .55) / .5)
            paste_center(lay, im, cx, cy + fall * 260, 1, -3 + fall * 18, (1 - fall * .8) * fade)
            d = ImageDraw.Draw(lay); p1 = ease((lt - .15) / .2); p2 = ease((lt - .3) / .2)
            L = 230
            if p1 > 0: d.line((cx - L, cy - L * .7 + fall * 260, cx - L + 2 * L * p1, cy - L * .7 + 1.4 * L * p1 + fall * 260), fill=(214, 74, 64, 255), width=22)
            if p2 > 0: d.line((cx + L, cy - L * .7 + fall * 260, cx + L - 2 * L * p2, cy - L * .7 + 1.4 * L * p2 + fall * 260), fill=(214, 74, 64, 255), width=22)

    def frame(self, t):
        # câmera: drift lento + tremidinha de mão
        z = 1.0 + .035 * t / self.total
        sx = math.sin(t * 1.3) * 5 + math.sin(t * 3.1) * 2; sy = math.cos(t * 1.1) * 4
        g = self.cfg.get('gancho')
        if g and t < g['ate']:
            hb = self.hook; zz = 1 + .06 * t / g['ate']
            cw, ch = int(W / zz), int(H / zz); l = (hb.width - cw) // 2 + int(sx); tp = (hb.height - ch) // 2 + int(sy)
            base = hb.crop((l, tp, l + cw, tp + ch)).resize((W, H), Image.BILINEAR).convert('RGBA')
            base = Image.alpha_composite(base, Image.new('RGBA', (W, H), (0, 0, 0, 70)))
            lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            self.draw_text(lay, {'t': 0, 'fim': g['ate'], 'txt': g['legenda'], 'tam': 70, 'y': 760}, t)
            base.alpha_composite(lay)
            # transição: "entra" no monitor nos últimos 0,35 s
            if t > g['ate'] - .35:
                k = ease((t - (g['ate'] - .35)) / .35)
                base = Image.blend(base, Image.new('RGBA', (W, H), (0, 0, 0, 255)), k * .9)
            return base.convert('RGB')
        bw, bh = self.bg.size; cw, ch = int(W / z), int(H / z)
        l = (bw - cw) // 2 + int(sx * .6); tp = (bh - ch) // 2 + int(sy * .6)
        base = self.bg.crop((l, tp, l + cw, tp + ch)).resize((W, H), Image.BILINEAR).convert('RGBA')
        # entrada no monitor (zoom de 1.25 -> 1) logo após o gancho
        t0 = g['ate'] if g else 0; k = ease((t - t0) / .5)
        mon = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(mon)
        d.rounded_rectangle((MX0, MY0, MX1, MY1), 40, fill=(18, 20, 24, 255))
        d.rounded_rectangle((WX0, WY0, WX1, WY1), 26, fill=INK + (255,))
        d.ellipse((W / 2 - 7, MY0 + 6, W / 2 + 7, MY0 + 20), fill=(40, 44, 52, 255))
        b = self.beat_at(t)
        self.draw_vis(mon, b, t); self.draw_text(mon, b, t)
        # selo do episódio
        d.text((W / 2, WY0 + 70), self.cfg.get('selo', 'INVASÃO  ·  EP. 1'), font=inter('SemiBold', 26), fill=GOLD + (230,), anchor='mm')
        sc = 1.25 - .25 * k
        mon2 = mon.resize((int(W * sc), int(H * sc)), Image.BILINEAR) if sc != 1 else mon
        base.alpha_composite(mon2, (int((W - mon2.width) / 2 + sx), int((H - mon2.height) / 2 + sy)))
        d = ImageDraw.Draw(base)
        if t > self.cfg.get('cta_desde', self.total - 4):
            d.text((W / 2, 1650), f'comenta “{self.cfg.get("cta", "PALAVRA")}”', font=inter('Bold', 50), fill=WHITE + (255,), anchor='mm')
            d.line((W / 2 - 170, 1690, W / 2 + 170, 1690), fill=GOLD + (255,), width=5)
        if t > self.total - 2.2:
            d.text((W / 2, 1760), 'Caso público. Fontes: CNN Brasil, Gazeta do Povo, InfoMoney (2025). Conteúdo informativo. Cada caso exige análise individual.', font=inter('Regular', 20), fill=(255, 255, 255, 200), anchor='mm')
            d.text((W / 2, 1795), OAB, font=inter('Regular', 19), fill=(255, 255, 255, 180), anchor='mm')
        return base.convert('RGB')

def main(cfgp):
    cfg = json.load(open(cfgp)); r = Reel(cfg)
    if len(sys.argv) > 2:
        for k, ts in enumerate(sys.argv[2:]): r.frame(float(ts)).save(f'/tmp/reel2_prev_{k}.jpg', quality=88)
        return
    nome = os.path.splitext(os.path.basename(cfgp))[0]
    out = os.path.join(ROOT, 'img/redes/reels', nome + '.mp4'); tmp = out[:-4] + '.tmp.mp4'; vid = out[:-4] + '.v.mp4'
    os.makedirs(os.path.dirname(out), exist_ok=True)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', vid], stdin=subprocess.PIPE)
    for i in range(int(r.total * FPS)): p.stdin.write(r.frame(i / FPS).tobytes())
    p.stdin.close(); assert p.wait() == 0
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', vid]
    if cfg.get('audio'): cmd += ['-i', cfg['audio'], '-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-b:a', '192k', '-shortest']
    cmd += ['-c:v', 'copy', '-movflags', '+faststart', tmp]
    subprocess.check_call(cmd); os.replace(tmp, out); os.remove(vid); print('reel:', out)

if __name__ == '__main__':
    main(sys.argv[1])

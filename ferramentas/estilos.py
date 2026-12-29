#!/usr/bin/env python3
"""Biblioteca de estilos de animação da Reis Esteves: o mesmo personagem em 10 mundos (1080x1920, 30 fps).

Uso: python3 ferramentas/estilos.py saida.mp4            (demonstração com os 10)
     python3 ferramentas/estilos.py --previa 0.5 4 7 ... (quadros em /tmp/est_N.jpg)
     from estilos import ESTILOS; ESTILOS['quadrinhos'](t, dur) -> PIL.Image RGB 1080x1920
Tudo é desenho próprio (cairo/numpy), sem crédito e sem personagem ou marca de terceiros.
"""
import colorsys, math, os, random, subprocess, sys, tempfile
from functools import lru_cache
import cairo, cv2, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
W, H, FPS = 1080, 1920, 30
AQ = os.path.dirname(os.path.abspath(__file__)); MK = AQ + '/marca/'
IN = '/usr/share/fonts/opentype/inter/InterDisplay-%s.otf'
@lru_cache(None)
def fonte(n, s): return ImageFont.truetype(IN % n[2:] if n.startswith('i:') else MK + n + '.ttf', int(s))
def hx(h, a=1.): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (a,)
def cl(x, a=0., b=1.): return max(a, min(b, x))
def ease(t): t = cl(t); return 1 - (1 - t) ** 3
def suave(t): t = cl(t); return t * t * (3 - 2 * t)
def back(t, c=1.6): t = cl(t); return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2

class Tela:
    def __init__(s, w=W, h=H, aa=True):
        s.w, s.h = w, h; s.sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); s.c = cairo.Context(s.sf)
        s.c.set_line_cap(cairo.LINE_CAP_ROUND); s.c.set_line_join(cairo.LINE_JOIN_ROUND)
        if not aa: s.c.set_antialias(cairo.ANTIALIAS_NONE)
    def pil(s):
        s.sf.flush(); a = np.ndarray((s.h, s.w, 4), 'uint8', s.sf.get_data()).copy(); al = a[..., 3:4].astype('float32'); 
        rgb = np.where(al > 0, a[..., 2::-1].astype('float32') * 255 / np.maximum(al, 1), 0); return Image.fromarray(np.dstack([np.clip(rgb, 0, 255).astype('uint8'), a[..., 3]]), 'RGBA')
    def rgb(s): s.sf.flush(); return Image.fromarray(np.ndarray((s.h, s.w, 4), 'uint8', s.sf.get_data())[..., 2::-1].copy())
    def fundo(s, *cores):
        g = cairo.LinearGradient(0, 0, 0, s.h)
        for p, c in cores: g.add_color_stop_rgba(p, *hx(c))
        s.c.set_source(g); s.c.paint()
    def poli(s, pts, cor, traco=None, lw=0, fecha=True):
        c = s.c; c.new_path(); c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]
        if fecha: c.close_path()
        if cor: c.set_source_rgba(*cor); c.fill_preserve() if traco else c.fill()
        if traco: c.set_source_rgba(*traco); c.set_line_width(lw); c.stroke()
    def circ(s, x, y, r, cor, traco=None, lw=0, ry=None):
        c = s.c; c.new_path(); c.save(); c.translate(x, y); c.scale(1, (ry or r) / max(r, .001)); c.arc(0, 0, max(r, .01), 0, 7); c.restore()
        if cor: c.set_source_rgba(*cor); c.fill_preserve() if traco else c.fill()
        if traco: c.set_source_rgba(*traco); c.set_line_width(lw); c.stroke()
        c.new_path()
    def lin(s, pts, cor, lw): s.poli(pts, None, cor, lw, False)

# ------------------------------------------------ personagem: empresário com maleta, de perfil, andando para a direita
PAL = dict(pele='#C98F62', cab='#1C1512', terno='#22386B', escuro='#16264C', camisa='#F6F1E6', grav='#C9A268', maleta='#8A5A2E', sapato='#14100E', contorno=None, lw=0)
def andar(T, x, y, u, fase, pal=None, tremor=0, seed=0, corre=1., cabeca=1., braco=None, olho=True, vira=1):
    """x,y = chão entre os pés; u = tamanho (altura total ~ 9.6u)."""
    P = dict(PAL, **(pal or {})); r = random.Random(seed); c = T.c; O = hx(P['contorno']) if P['contorno'] else None; lw = P['lw']
    J = (lambda: r.uniform(-tremor, tremor)) if tremor else (lambda: 0)
    p = lambda a, b: (x + vira * a * u + J(), y + b * u + J())
    s = math.sin(fase); bob = abs(math.cos(fase)) * .16 * corre; q = (0, -4.35 - bob); inc = .22 * corre
    def perna(f):
        a = .52 * corre * math.sin(f); fl = .18 + .75 * max(0, math.cos(f)) * corre; j = (q[0] + 2.1 * math.sin(a), q[1] + 2.1 * math.cos(a)); b = a - fl
        return q, j, (j[0] + 2.05 * math.sin(b), min(-.22, j[1] + 2.05 * math.cos(b))), b
    ombro = (inc * 1.1, q[1] - 2.55)
    def bracof(f, carga=False):
        a = (-.42 if not carga else -.16) * corre * math.sin(f); fl = .28 + .25 * max(0, -math.sin(f)) if not carga else .06
        j = (ombro[0] + 1.4 * math.sin(a), ombro[1] + 1.4 * math.cos(a)); b = a + fl; return ombro, j, (j[0] + 1.3 * math.sin(b), j[1] + 1.3 * math.cos(b)), b
    def membro(pts, cor, g):
        q_ = [p(*k) for k in pts]
        if O: T.lin(q_, O, g * u + 2 * lw)
        T.lin(q_, hx(cor), g * u)
    def pe(e, b):
        pts = [p(e[0] - .22, e[1] - .18), p(e[0] + .25, e[1] - .2), p(e[0] + .85, e[1] + .05), p(e[0] + .9, e[1] + .24), p(e[0] - .28, e[1] + .24)]; T.poli(pts, hx(P['sapato']), O, lw)
    a, j, e, b = bracof(fase + math.pi) if braco is None else braco; membro([a, j, e], P['escuro'], .72); T.circ(*p(e[0] + .05, e[1] + .25), .3 * u, hx(P['pele']), O, lw)
    a, j, e, b = perna(fase + math.pi); pe(e, b); membro([a, j, e], P['escuro'], .85)
    a, j, e, b = perna(fase); pe(e, b); membro([a, j, e], P['terno'], .9)
    o = ombro; T.poli([p(q[0] - .72, q[1] + .55), p(q[0] - .78, q[1] - .6), p(o[0] - .82, o[1] + .3), p(o[0] - .55, o[1] - .32), p(o[0] + .1, o[1] - .5), p(o[0] + .62, o[1] - .15), p(o[0] + .82, o[1] + .9), p(q[0] + .78, q[1] - .2), p(q[0] + .72, q[1] + .6)], hx(P['terno']), O, lw)
    T.poli([p(o[0] + .12, o[1] - .5), p(o[0] + .62, o[1] - .15), p(o[0] + .78, o[1] + .85), p(o[0] + .5, o[1] + 1.35)], hx(P['camisa']), O, lw * .7)
    T.poli([p(o[0] + .42, o[1] - .22), p(o[0] + .62, o[1] - .12), p(o[0] + .74, o[1] + .8), p(o[0] + .56, o[1] + 1.1), p(o[0] + .5, o[1] + .7)], hx(P['grav']), O, lw * .6)
    h = (o[0] + .2, o[1] - 1.25 - .35 * (cabeca - 1)); k = cabeca
    membro([(o[0] + .05, o[1] - .25), (h[0], h[1] + .4)], P['pele'], .5)
    T.circ(*p(*h), .84 * u * k, hx(P['pele']), O, lw); T.poli([p(h[0] + .74 * k, h[1] - .08), p(h[0] + 1.06 * k, h[1] + .2), p(h[0] + .74 * k, h[1] + .3)], hx(P['pele']), O, lw * .8)
    if O: T.circ(*p(h[0] + .45 * k, h[1] + .1), .36 * u * k, hx(P['pele']))
    T.poli([p(h[0] + a_ * k, h[1] + b_ * k) for a_, b_ in ((.82, -.32), (.95, -.72), (.45, -1.08), (-.35, -1.08), (-.92, -.62), (-.98, .1), (-.72, .5), (-.5, .1), (-.3, -.2), (.1, -.36))], hx(P['cab']), O, lw)
    T.circ(*p(h[0] - .22 * k, h[1] + .12 * k), .17 * u * k, hx(P['pele']), O, lw * .7)
    if olho:
        T.circ(*p(h[0] + .5 * k, h[1] - .02), .085 * u * k, hx(P['cab'])); T.lin([p(h[0] + .32 * k, h[1] - .26 * k), p(h[0] + .66 * k, h[1] - .22 * k)], hx(P['cab']), .09 * u); T.lin([p(h[0] + .42 * k, h[1] + .46 * k), p(h[0] + .68 * k, h[1] + .44 * k)], hx(P['cab'], .8), .07 * u)
    a, j, e, b = bracof(fase, True); m = (e[0] + .02, e[1] + .3); T.lin([p(m[0] - .3, m[1] + .3), p(m[0] - .3, m[1] + .02), p(m[0] + .3, m[1] + .02), p(m[0] + .3, m[1] + .3)], O or hx(P['maleta']), .13 * u)
    T.poli([p(m[0] - 1.1, m[1] + .3), p(m[0] + 1.1, m[1] + .3), p(m[0] + 1.1, m[1] + 1.75), p(m[0] - 1.1, m[1] + 1.75)], hx(P['maleta']), O, lw); T.lin([p(m[0] - 1.08, m[1] + .85), p(m[0] + 1.08, m[1] + .85)], O or hx(P['sapato'], .5), .07 * u); T.poli([p(m[0] - .16, m[1] + .72), p(m[0] + .16, m[1] + .72), p(m[0] + .16, m[1] + 1.02), p(m[0] - .16, m[1] + 1.02)], hx(P['grav']))
    membro([a, j, e], P['terno'], .76); T.circ(*p(e[0] + .03, e[1] + .26), .32 * u, hx(P['pele']), O, lw)

def soma(im, luz, k=1.): return Image.fromarray(np.clip(np.asarray(im, 'float32') + np.asarray(luz, 'float32') * k, 0, 255).astype('uint8'))
def brilho(im, r=30, k=.6, lim=170):
    a = cv2.resize(np.asarray(im), (W // 4, H // 4), interpolation=cv2.INTER_AREA).astype('float32'); a = cv2.GaussianBlur(np.clip(a - lim, 0, 255) * 255 / (255 - lim), (0, 0), r / 4); return soma(im, cv2.resize(a, (W, H)), k)
def grao(im, f, t): r = np.random.default_rng(int(t * 24) % 7); n = r.normal(0, f, (H // 2, W // 2, 1)).astype('float32').repeat(2, 0).repeat(2, 1); return Image.fromarray(np.clip(np.asarray(im, 'float32') + n, 0, 255).astype('uint8'))
def escreve(d, xy, txt, f, cor, contorno=None, cw=0, anc='mm'): d.text(xy, txt, font=f, fill=cor, anchor=anc, stroke_width=cw, stroke_fill=contorno)
@lru_cache(None)
def retic(passo, w=W, h=H, ang=45):
    y, x = np.mgrid[0:h, 0:w].astype('float32'); r = math.radians(ang); u = (x * math.cos(r) + y * math.sin(r)) * math.pi / passo; v = (-x * math.sin(r) + y * math.cos(r)) * math.pi / passo; return (np.cos(u) * np.cos(v) + 1) / 2

# ------------------------------------------------ 1. filme de anime
@lru_cache(None)
def _nuvens(seed, w, base, cores, n):
    T = Tela(w, 1000); r = random.Random(seed); bol = []
    for _ in range(n):
        cx = r.uniform(.1, .9) * w; larg = r.uniform(130, 300); alt = r.uniform(180, 520)
        for i in range(26): k = i / 26; bol.append((cx + r.uniform(-1, 1) * larg * (1 - k * .72), base - alt * k + r.uniform(-20, 20), r.uniform(70, 150) * (1 - k * .45)))
    bol.sort(key=lambda b: b[1])
    for dx, dy, e, c in ((0, 0, 1, cores[0]), (22, -20, .82, cores[1]), (38, -36, .56, cores[2])):
        for x, y, rr in bol: T.circ(x + dx * rr / 90, y + dy * rr / 90, rr * e, hx(c))
    T.c.set_source_rgba(*hx(cores[0])); T.c.rectangle(0, base, w, 400); T.c.fill(); return T
@lru_cache(None)
def _cidade(seed, cor, jan, hmin, hmax, y0, w=1500):
    T = Tela(w, H); r = random.Random(seed); x = 0
    while x < w:
        l = r.randint(70, 170); h = r.randint(hmin, hmax); T.c.set_source_rgba(*hx(cor)); T.c.rectangle(x, y0 - h, l + 1, h + 900); T.c.fill()
        if r.random() < .4: T.lin([(x + l / 2, y0 - h), (x + l / 2, y0 - h - r.randint(30, 90))], hx(cor), 5)
        for yy in range(int(y0 - h + 22), y0 + 200, 34):
            for xx in range(int(x + 14), int(x + l - 16), 26):
                if r.random() < .34: T.c.set_source_rgba(*hx(jan, r.uniform(.45, 1))); T.c.rectangle(xx, yy, 12, 17); T.c.fill()
        x += l
    return T
def anime(t, D=3.2):
    p = t / D; T = Tela(); T.fundo((0, '#1B2A6B'), (.3, '#5B4BA8'), (.5, '#E8748A'), (.66, '#FFB46B'), (.8, '#FFE2A0'), (1, '#FFE2A0')); c = T.c; r = random.Random(3)
    for _ in range(70): T.circ(r.random() * W, r.random() * 640, r.uniform(1, 3.2), (1, 1, 1, .35 + .5 * abs(math.sin(t * 2 + r.random() * 6))))
    g = cairo.RadialGradient(700, 1130, 10, 700, 1130, 620); g.add_color_stop_rgba(0, 1, .98, .85, 1); g.add_color_stop_rgba(.13, 1, .95, .75, 1); g.add_color_stop_rgba(.16, 1, .8, .45, .55); g.add_color_stop_rgba(1, 1, .6, .3, 0); c.set_source(g); c.paint()
    for sf, v, y in ((_nuvens(5, 1700, 640, ('#B65C93', '#F08C8E', '#FFD0A0'), 5), 26, 470), (_nuvens(9, 1700, 640, ('#7A4C97', '#D8728F', '#FFC08C'), 4), 60, 690)): c.set_source_surface(sf.sf, -330 - v * t, y); c.paint()
    c.set_source_surface(_cidade(1, '#6A3F86', '#FFE7A6', 120, 420, 1420).sf, -120 - 26 * t, 0); c.paint(); c.set_source_surface(_cidade(2, '#38265F', '#FFD98A', 60, 260, 1520).sf, -160 - 60 * t, 0); c.paint()
    c.set_source_rgba(*hx('#1B1638')); c.rectangle(0, 1560, W, 400); c.fill(); c.set_source_rgba(*hx('#FF9E6B')); c.rectangle(0, 1560, W, 6); c.fill()
    dx = -(t * 330) % 180
    for i in range(-1, 8): T.lin([(i * 180 + dx, 1560), (i * 180 + dx, 1400)], hx('#1B1638'), 11)
    T.lin([(0, 1400), (W, 1400)], hx('#1B1638'), 15); T.lin([(0, 1394), (W, 1394)], hx('#FFB07A'), 3)
    f = t * 7.4; sil = dict(pele='#A85B4C', cab='#150F2B', terno='#1F1A45', escuro='#161236', camisa='#E89A7C', grav='#C9604A', maleta='#5A3350', sapato='#0E0A20')
    andar(T, 472, 1650, 63, f, dict((k, '#FFC08A') for k in PAL if k not in ('contorno', 'lw')) | dict(contorno=None, lw=0), olho=False); andar(T, 464, 1653, 63, f, sil)
    im = T.rgb(); L = Tela(); r = random.Random(8)
    for i in range(34):
        x = (r.random() * 1300 - t * r.uniform(90, 260)) % 1200 - 60; y = (r.random() * H + t * r.uniform(50, 130)) % H; a = t * 3 + i; s = r.uniform(7, 15); L.poli([(x + s * math.cos(a), y + s * .5 * math.sin(a)), (x - s * .5 * math.sin(a), y + s * .4), (x - s * math.cos(a), y - s * .5 * math.sin(a)), (x + s * .5 * math.sin(a), y - s * .4)], hx('#FFD3C4', .9))
    im.paste(L.rgb(), (0, 0), L.pil().getchannel('A')); return brilho(im, 50, .5, 180)

# ------------------------------------------------ 2. colagem de notícia (motor aprovado do EP 1)
@lru_cache(None)
def _colagem():
    import json, make_reel3 as M; I = 'invasao-ep1/'
    return M.Reel(dict(fim=9, cta_desde=99, selo='CASOS REAIS', falas=[dict(t=0, txt='A senha tinha um *preço.*', tam=92, voz=1.0)], cenas=[dict(fala=0, fundo=dict(tipo='foto', foto=I + 'data-center.jpg', brilho=1.2), cam=[1, 1.08], els=[
        dict(tipo='login', t=.1, x=560, y=900, rot=-3, entra='sobe', dur=.7), dict(tipo='png', t=.7, png=I + 'envelope.png', w=620, x=400, y=1210, rot=-8, entra='esq', impacto=1), dict(tipo='etiqueta', t=1.05, txt='acesso vendido', tam=60, x=700, y=1390, rot=4, cor='verm'),
        dict(tipo='seta', t=1.3, de=[850, 1330], para=[760, 1080], curva=.3, dur=.35), dict(tipo='carimbo', t=1.9, txt='CASO REAL', tam=100, x=540, y=690, rot=-7, papel=True, impacto=1)])]))
def colagem(t, D=3.2): r = _colagem(); r.fixo = lambda L, q: None; return r.frame(t)

# ------------------------------------------------ 3. um contra a multidão
@lru_cache(None)
def _boneco(k, u, cor):
    T = Tela(int(u * 6), int(u * 11)); pal = {'cinza': dict(pele='#8D97AB', cab='#3A4459', terno='#56627C', escuro='#465069', camisa='#A5AEBF', grav='#6B7690', maleta='#4A546C', sapato='#2D3547'), 'ouro': dict(terno='#C9A268', escuro='#A8834C', grav='#CE3E34', camisa='#FFFFFF')}[cor]
    andar(T, T.w / 2, T.h - u * .5, u, k * 2 * math.pi / 12, pal, vira=-1 if cor == 'cinza' else 1); return T
def multidao(t, D=3.2):
    p = suave(t / (D * .92)); T = Tela(); T.fundo((0, '#0E1626'), (.45, '#2A3856'), (1, '#1A2540')); c = T.c; z = 2.5 - 1.5 * p; cx, cy = 540, 1100; c.save(); c.translate(540, 1100); c.scale(z, z); c.translate(-cx, -cy)
    g = cairo.RadialGradient(540, 1180, 20, 540, 1190, 380); g.add_color_stop_rgba(0, 1, .84, .55, .8); g.add_color_stop_rgba(1, 1, .84, .55, 0); r = random.Random(4)
    for li in range(19):
        k = li / 18; y = 500 + 1500 * k ** 1.35; u = 9 + 22 * k; passo = u * 4.3; v = (22 + 60 * k); n = int(W * 1.3 / passo) + 3; dx = -(t * v) % passo
        if li == 11: c.set_source(g); c.paint()
        for i in range(-2, n):
            idx = i + int(t * v // passo); q = random.Random(li * 997 + idx); x = i * passo + dx + q.uniform(-.7, .7) * u - 60; yy = y + q.uniform(-.6, .6) * u
            d = math.hypot((x - 540) / 185, (yy - 1250) / 120)
            if d < 1: x += (1 if x > 540 else -1) * 185 * (1 - d)
            sf = _boneco(int(t * 12 + q.random() * 12) % 12, int(round(u)) if u < 30 else 30, 'cinza'); c.set_source_surface(sf.sf, x - sf.w / 2, yy - sf.h); c.paint_with_alpha(.55 + .45 * k)
        if li == 11: sf = _boneco(int(t * 13) % 12, 34, 'ouro'); T.circ(540, 1262, 120, (0, 0, 0, .35), None, 0, 16); c.set_source_surface(sf.sf, 540 - sf.w / 2, 1280 - sf.h); c.paint()
    c.restore(); g = cairo.LinearGradient(0, 0, 0, 900); g.add_color_stop_rgba(0, *hx('#0E1626')); g.add_color_stop_rgba(.5, *hx('#0E1626', .8)); g.add_color_stop_rgba(1, *hx('#0E1626', 0)); c.set_source(g); c.rectangle(0, 0, W, 900); c.fill(); return brilho(T.rgb(), 40, .35, 190)

# ------------------------------------------------ 4. desenho dos anos 1930
def vintage(t, D=3.2):
    t2 = int(t * 16) / 16; T = Tela(); c = T.c; T.fundo((0, '#D8D8D8'), (.62, '#F2F2F2'), (1, '#BDBDBD')); K = '#141414'
    T.circ(810, 560, 130, hx('#FFFFFF'), hx(K), 8)
    for i in range(12): a = i * math.pi / 6 + t2; T.lin([(810 + 160 * math.cos(a), 560 + 160 * math.sin(a)), (810 + (200 + 16 * math.sin(t2 * 12 + i)) * math.cos(a), 560 + (200 + 16 * math.sin(t2 * 12 + i)) * math.sin(a))], hx(K), 11)
    T.lin([(770, 535), (770, 560)], hx(K), 20); T.lin([(850, 535), (850, 560)], hx(K), 20); c.set_source_rgba(*hx(K)); c.set_line_width(9); c.arc(810, 575, 55, .3, math.pi - .3); c.stroke()
    for i in range(-1, 6):   # prédios que dançam
        x = i * 260 - (t2 * 120) % 260; s = math.sin(t2 * 9 + i) * 26; h = 430 + (i * 37 % 5) * 34; T.poli([(x, 1400), (x + s, 1400 - h), (x + 200 + s, 1400 - h - 14), (x + 200, 1400)], hx('#A9A9A9' if i % 2 else '#8D8D8D'), hx(K), 8)
        for a, b in ((.28, .75), (.72, .75), (.28, .48), (.72, .48)): T.circ(x + 200 * a + s * b, 1400 - h * b, 20, hx('#F4F4F4'), hx(K), 6, 28)
        T.circ(x + 100, 1395, 34, hx(K), None, 0, 60)
    c.set_source_rgba(*hx('#E4E4E4')); c.rectangle(0, 1400, W, 600); c.fill(); T.lin([(0, 1400), (W, 1400)], hx(K), 9)
    for i in range(-1, 9): x = i * 170 - (t2 * 420) % 170; T.lin([(x, 1540), (x + 70, 1540)], hx('#9A9A9A'), 10)
    f = t2 * 10; b = abs(math.sin(f)) * 46; X, Y = 500, 1500 - b; T.circ(X, 1508, 150 - b, hx('#8A8A8A', .8), None, 0, 20)
    def mole(a, z, dob, lw): c.set_line_width(lw); c.move_to(*a); m = ((a[0] + z[0]) / 2 + dob, (a[1] + z[1]) / 2); c.curve_to(m[0], a[1], m[0], z[1], *z); c.set_source_rgba(*hx(K)); c.stroke()
    q = (X, Y - 250)
    for s in (1, -1):
        e = (X + s * 105 * math.sin(f), 1488 - max(0, s * math.cos(f)) * 80); mole(q, e, 44, 27); T.circ(e[0] + 30, e[1], 66, hx(K), None, 0, 32)
    e = (X - 190 - 20 * math.sin(f), Y - 350 + 60 * math.cos(f)); mole((X - 30, Y - 440), e, -36, 24); T.circ(*e, 40, hx('#FFFFFF'), hx(K), 8)
    T.poli([(X - 96, Y - 230), (X - 112, Y - 400), (X - 60, Y - 500), (X + 60, Y - 500), (X + 112, Y - 400), (X + 96, Y - 230)], hx('#5B5B5B'), hx(K), 9); T.poli([(X - 40, Y - 500), (X + 50, Y - 500), (X + 6, Y - 380)], hx('#FFFFFF'), hx(K), 6); T.poli([(X - 8, Y - 492), (X + 18, Y - 492), (X + 28, Y - 330), (X + 5, Y - 300), (X - 16, Y - 330)], hx(K))
    hy = Y - 630 + 10 * math.sin(f * 2); T.circ(X, hy, 152, hx('#FAFAFA'), hx(K), 10)
    c.new_path(); c.arc(X, hy, 154, math.pi * 1.02, -.02 * math.pi); c.curve_to(X + 90, hy - 80, X + 20, hy - 60, X - 20, hy - 74); c.curve_to(X - 80, hy - 50, X - 120, hy - 40, X - 154, hy - 5); c.close_path(); c.set_source_rgba(*hx(K)); c.fill()
    pisca = (t2 % 1.4) < .1
    for ex in (-4, 78):
        if pisca: T.lin([(X + ex - 26, hy + 5), (X + ex + 26, hy + 5)], hx(K), 9)
        else: T.circ(X + ex, hy, 30, hx('#FFFFFF'), hx(K), 6, 48); T.circ(X + ex + 7, hy + 10, 18, hx(K), None, 0, 30); T.poli([(X + ex + 7, hy + 10), (X + ex + 42, hy - 12), (X + ex + 42, hy + 16)], hx('#FFFFFF'))
    T.circ(X + 142, hy + 34, 30, hx('#FAFAFA'), hx(K), 8, 24); c.new_path(); c.set_line_width(9); c.arc(X + 40, hy + 52, 62, .15, 2.4); c.set_source_rgba(*hx(K)); c.stroke()
    e = (X + 190 + 14 * math.sin(f), Y - 270); mole((X + 40, Y - 440), e, 40, 24); mx = e[0]; my = e[1] + 30; T.lin([(mx - 34, my + 26), (mx - 34, my), (mx + 34, my), (mx + 34, my + 26)], hx(K), 12); T.poli([(mx - 100, my + 26), (mx + 100, my + 26), (mx + 108, my + 156), (mx - 108, my + 156)], hx('#D0D0D0'), hx(K), 9); T.lin([(mx - 102, my + 72), (mx + 102, my + 72)], hx(K), 7); T.circ(*e, 40, hx('#FFFFFF'), hx(K), 8)
    a = np.asarray(T.rgb().convert('L').filter(ImageFilter.GaussianBlur(1.6)), 'float32'); r = random.Random(int(t2 * 16)); a = np.roll(a, (r.randint(-4, 4), r.randint(-3, 3)), (0, 1)); y, x = np.mgrid[0:H, 0:W]
    a = a * (1.04 - .62 * np.clip(np.hypot((x - 540) / 760, (y - 960) / 1180) - .45, 0, 1)) * r.uniform(.93, 1.03) + np.random.default_rng(int(t2 * 16)).normal(0, 9, (H // 2, W // 2)).repeat(2, 0).repeat(2, 1)
    im = Image.fromarray(np.clip(np.stack([a * 1.0, a * .955, a * .84], -1), 0, 255).astype('uint8')); d = ImageDraw.Draw(im)
    for _ in range(3): x = r.randint(0, W); d.line((x, 0, x + r.randint(-6, 6), H), fill=(236, 226, 200), width=r.choice((1, 2)))
    for _ in range(9): x, y, q = r.randint(0, W), r.randint(0, H), r.randint(2, 8); d.ellipse((x, y, x + q, y + q * r.uniform(.5, 2)), fill=r.choice(((25, 22, 18), (240, 232, 210))))
    iris = 1500 * ease(t / .6)
    if iris < 1300: m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).ellipse((540 - iris, 1050 - iris, 540 + iris, 1050 + iris), fill=255); im = Image.composite(im, Image.new('RGB', (W, H), (16, 14, 11)), m)
    return im

# ------------------------------------------------ 5. cidade de brinquedo
def brinquedo(t, D=3.2):
    T = Tela(); T.fundo((0, '#F6D9A8'), (1, '#E9B27C')); c = T.c; e = 104 * (1 + .05 * t / D); ox, oy = 540, 830; iso = lambda x, y, z=0: (ox + (x - y) * e * .866, oy + (x + y) * e * .5 - z * e)
    def tom(h, k): q = hx(h); return tuple(cl(v * k) for v in q[:3]) + (1,)
    def bloco(x, y, w, d, z0, h, cor):
        if h <= .01: return
        A, B, C_, E_ = (x, y), (x + w, y), (x + w, y + d), (x, y + d); z1 = z0 + h
        T.poli([iso(*E_, z0), iso(*C_, z0), iso(*C_, z1), iso(*E_, z1)], tom(cor, .86)); T.poli([iso(*C_, z0), iso(*B, z0), iso(*B, z1), iso(*C_, z1)], tom(cor, .68)); T.poli([iso(*A, z1), iso(*B, z1), iso(*C_, z1), iso(*E_, z1)], tom(cor, 1.1)); T.lin([iso(*E_, z1), iso(*C_, z1), iso(*B, z1)], (1, 1, 1, .5), 3)
    def janelas(x, y, w, d, h, cor, nx=2):
        for z in np.arange(.35, h - .3, .5):
            for i in range(nx):
                a = x + w * (i + .22) / nx; b = x + w * (i + .78) / nx; T.poli([iso(a, y + d, z), iso(b, y + d, z), iso(b, y + d, z + .3), iso(a, y + d, z + .3)], hx(cor)); a = y + d * (i + .22) / nx; b = y + d * (i + .78) / nx; T.poli([iso(x + w, a, z), iso(x + w, b, z), iso(x + w, b, z + .3), iso(x + w, a, z + .3)], tom(cor, .8))
    som = Tela(); base = [iso(-1.2, -1.2), iso(8.2, -1.2), iso(8.2, 8.2), iso(-1.2, 8.2)]; T.poli([(a, b + 90) for a, b in base], hx('#7A4A22', .25)); bloco(-1.1, -1.1, 9.2, 9.2, -.45, .45, '#8FC27A')
    for k in (2, 5): T.poli([iso(-1.1, k), iso(8.1, k), iso(8.1, k + 1), iso(-1.1, k + 1)], hx('#59606E')); 
    for k in (2, 5): T.poli([iso(k, -1.1), iso(k + 1, -1.1), iso(k + 1, 8.1), iso(k, 8.1)], hx('#59606E'))
    for k in (2, 5):
        for q in np.arange(-.9, 8, .8):
            if not (1.6 < q < 3 or 4.6 < q < 6): T.lin([iso(q, k + .5), iso(q + .35, k + .5)], hx('#FFF3D0'), 6); T.lin([iso(k + .5, q), iso(k + .5, q + .35)], hx('#FFF3D0'), 6)
    obj = []; cores = ['#E4573D', '#F2B134', '#4FA3C7', '#F4EBDD', '#2F5D8C', '#EE8A5B', '#6FB08A', '#D94F70']; r = random.Random(6); n = 0
    for gx in ((-.9, 2.7), (3.15, 1.7), (6.15, 1.7)):
        for gy in ((-.9, 2.7), (3.15, 1.7), (6.15, 1.7)):
            w = min(1.7, gx[1]); X, Y = gx[0] + (.5 if gx[1] > 2 else 0), gy[0] + (.5 if gy[1] > 2 else 0); n += 1
            if (gx[0], gy[0]) == (6.15, 6.15): obj.append((X + Y + 1.6, 'praca', X, Y)); continue
            h = (r.choice((1.3, 1.9, 2.5)) if gx[0] > 3 or gy[0] > 3 else 3.2) * back((t - n * .07) / .5); ouro = (gx[0], gy[0]) == (3.15, 3.15); obj.append((X + Y + w, 'pred', X, Y, w, 3.1 * back((t - .7) / .5) if ouro else h, '#C9A268' if ouro else cores[n % 8], ouro))
    for i, (v, fx, eixo) in enumerate(((1.5, 2.25, 'x'), (-1.2, 2.62, 'x'), (1.25, 5.25, 'y'), (-1.6, 5.62, 'y'), (1.0, 5.25, 'x'), (1.4, 2.25, 'y'))):
        q = (i * 2.3 + v * t) % 9 - 1; x, y = (q, fx) if eixo == 'x' else (fx, q); obj.append((x + y + .4, 'carro', x, y, eixo, cores[(i * 3) % 8]))
    for o in sorted(obj, key=lambda o: o[0]):
        if o[1] == 'pred':
            _, _, x, y, w, h, cor, ouro = o; T.poli([iso(x, y + w), iso(x + w, y + w), iso(x + w + .5, y + w + .2), iso(x + w + .5, y + .3), iso(x + w, y)], (0, 0, 0, .18)); bloco(x, y, w, w, 0, h, cor)
            if h > .8: janelas(x, y, w, w, h, '#FFF6DC' if ouro else '#CFE8F2', 3 if ouro else 2); bloco(x + .15, y + .15, w - .3, w - .3, h, .16, cor)
        elif o[1] == 'carro':
            _, _, x, y, ax, cor = o; a, b = (.8, .4) if ax == 'x' else (.4, .8); T.poli([iso(x, y + b), iso(x + a, y + b), iso(x + a + .1, y + b + .06), iso(x + a, y)], (0, 0, 0, .3)); bloco(x, y, a, b, .08, .2, cor); bloco(x + a * .22, y + b * .12, a * .5, b * .76, .28, .18, '#EAF4F8')
        else:
            _, _, x, y = o; T.poli([iso(x, y), iso(x + 1.7, y), iso(x + 1.7, y + 1.7), iso(x, y + 1.7)], hx('#E8DCC0'))
            for a, b in ((.25, .25), (1.45, .3), (.25, 1.45)): q = iso(x + a, y + b); T.lin([q, (q[0], q[1] - 40)], hx('#8A5A2E'), 14); T.circ(q[0], q[1] - 82, 48, hx('#4E9A5B')); T.circ(q[0] + 13, q[1] - 96, 28, hx('#6FBF7A'))
            k = .5 + .5 * math.sin(t * 2); q = iso(x + .8 + .25 * k, y + 1.0); j = abs(math.sin(t * 9)) * 9; qx, qy = q[0], q[1] - j; T.circ(q[0] + 10, q[1] + 4, 38, (0, 0, 0, .25), None, 0, 14); T.poli([(qx - 32, qy), (qx + 32, qy), (qx + 24, qy - 92), (qx - 24, qy - 92)], hx('#22386B')); T.circ(qx, qy, 32, hx('#22386B'), None, 0, 11); T.poli([(qx - 9, qy - 92), (qx + 9, qy - 92), (qx, qy - 40)], hx('#C9A268')); T.circ(qx, qy - 122, 38, hx('#E2B58C')); c.new_path(); c.arc(qx, qy - 126, 39, math.pi, 0); c.set_source_rgba(*hx('#2A1B14')); c.fill(); T.circ(qx + 10, qy - 112, 4, hx('#2A1B14')); T.circ(qx - 8, qy - 112, 4, hx('#2A1B14')); bloco(x + 1.25 + .25 * k, y + 1.12, .3, .14, .05, .24, '#8A5A2E')
    im = T.rgb(); a = np.asarray(im, 'float32'); b = cv2.GaussianBlur(a, (0, 0), 11); y = np.abs(np.arange(H) - 1180) / 960; m = np.clip((y - .36) / .32, 0, 1)[:, None, None]; return Image.fromarray(np.clip(a * (1 - m) + b * m, 0, 255).astype('uint8'))

# ------------------------------------------------ 6. quadrinhos
def _raios(T, cx, cy, n, r0, r1, cor, seed, x0, y0, x1, y1):
    r = random.Random(seed); c = T.c; c.save(); c.rectangle(x0, y0, x1 - x0, y1 - y0); c.clip()
    for i in range(n): a = i * 2 * math.pi / n + r.uniform(-.03, .03); d = r.uniform(.008, .035); q = r0 * r.uniform(.9, 1.4); T.poli([(cx + q * math.cos(a), cy + q * math.sin(a)), (cx + r1 * math.cos(a - d), cy + r1 * math.sin(a - d)), (cx + r1 * math.cos(a + d), cy + r1 * math.sin(a + d))], cor)
    c.restore()
def quadrinhos(t, D=3.2):
    K = '#10131C'; B = Tela(); B.fundo((0, '#F7F0DF'), (1, '#EFE4CB')); s8 = int(t * 10)
    def quadro(x, y, w, h, cor1, cor2, fora, des):
        if fora <= 0: return
        T = Tela(w, h); T.c.set_source_rgba(*hx(cor1)); T.c.paint(); des(T, w, h); im = T.rgb(); gy = np.linspace(0, 1, h)[:, None]; m = (retic(17, w, h) < gy * .75).astype('uint8') * 255
        T2 = Tela(w, h); T2.c.set_source_rgba(*hx(cor1)); T2.c.paint(); bg = T2.rgb(); eh = np.all(np.abs(np.asarray(im).astype(int) - np.asarray(bg)[0, 0].astype(int)) < 6, -1); a = np.asarray(im).copy(); a[eh & (m > 0)] = [int(v * 255) for v in hx(cor2)[:3]]
        base.paste(Image.fromarray(a), (int(x), int(y))); ImageDraw.Draw(base).rectangle((x, y, x + w, y + h), outline=(16, 19, 28), width=11)
    base = B.rgb(); k1, k2, k3 = ease(t / .28), ease((t - .85) / .25), ease((t - 1.6) / .22); pal = dict(contorno=K, lw=7)
    def q1(T, w, h):
        for i in range(-1, 9): x = i * 150 - (t * 330) % 150; hh = 150 + (i * 53 % 7) * 30; T.poli([(x, h - 90), (x, h - 90 - hh), (x + 128, h - 90 - hh), (x + 128, h - 90)], hx('#2C6FA6'), hx(K), 6)
        T.poli([(0, h - 90), (w, h - 90), (w, h), (0, h)], hx('#F4EBDD'), hx(K), 7); andar(T, 430, h - 34, 50, t * 8.5, pal)
        r = random.Random(s8)
        for _ in range(9): y = r.uniform(100, h - 110); x = r.uniform(0, w); T.lin([(x, y), (x + r.uniform(80, 220), y)], (1, 1, 1, .9), r.uniform(4, 9))
    quadro(50 - (1 - k1) * 1100, 310, 980, 540, '#7CC5EA', '#4E9FD0', k1, q1)
    def q2(T, w, h): _raios(T, w / 2, h / 2, 46, 120, 800, hx('#F0503C'), s8, 0, 0, w, h)
    quadro(50, 870 + (1 - k2) * 1200, 470, 640, '#FFD23E', '#FFB01F', k2, q2)
    def q3(T, w, h):
        _raios(T, w * .5, h * .62, 60, 330, 1000, hx(K), s8 + 5, 0, 0, w, h); X, Y, R = w * .46, h * .74, 150; O = hx(K)
        T.poli([(X - 230, h + 20), (X - 180, Y + 170), (X - 40, Y + 110), (X + 120, Y + 130), (X + 230, h + 20)], hx('#22386B'), O, 10); T.poli([(X - 30, Y + 110), (X + 110, Y + 120), (X + 60, h)], hx('#FFFFFF'), O, 7); T.poli([(X + 36, Y + 140), (X + 76, Y + 142), (X + 84, h), (X + 30, h)], hx('#CE3E34'), O, 6)
        T.poli([(X - 130, Y - 120), (X + 130, Y - 130), (X + 150, Y - 10), (X + 186, Y + 34), (X + 146, Y + 56), (X + 130, Y + 130), (X + 40, Y + 172), (X - 70, Y + 130), (X - 130, Y + 20)], hx('#D9A074'), O, 10)
        T.poli([(X + 160, Y - 70), (X + 176, Y - 170), (X + 90, Y - 236), (X - 80, Y - 236), (X - 186, Y - 140), (X - 180, Y + 50), (X - 128, Y + 96), (X - 104, Y + 10), (X - 70, Y - 80), (X + 40, Y - 104)], hx('#1C1512'), O, 8); T.circ(X - 84, Y + 24, 27, hx('#D9A074'), O, 8, 36)
        T.circ(X + 66, Y - 14, 28, hx('#FFFFFF'), O, 6, 22); T.circ(X + 76, Y - 12, 12, O); T.circ(X + 138, Y - 14, 14, hx('#FFFFFF'), O, 6, 20); T.circ(X + 142, Y - 12, 8, O); T.lin([(X + 24, Y - 66), (X + 98, Y - 42)], O, 17); T.lin([(X + 124, Y - 44), (X + 158, Y - 62)], O, 15)
        a = 16 + 14 * abs(math.sin(t * 14)); T.circ(X + 92, Y + 98, 44, hx('#5A1712'), O, 8, a); T.poli([(X + 56, Y + 98 - a * .7), (X + 128, Y + 98 - a * .7), (X + 122, Y + 98 - a * .25), (X + 62, Y + 98 - a * .25)], hx('#FFFFFF'))
    quadro(550 + (1 - k3) * 700, 870, 480, 640, '#F4EBDD', '#D8C9A8', k3, q3); d = ImageDraw.Draw(base)
    if k1 > .9: d.rectangle((610, 774, 1030, 850), fill=(255, 226, 110), outline=(16, 19, 28), width=8); escreve(d, (820, 812), 'BAURU, 8H02', fonte('ComicRelief-Bold', 46), (16, 19, 28))
    if k2 > .5:
        z = back((t - 1.0) / .25) if t > 1 else 0
        if z > 0:
            E = Tela(700, 560); r = random.Random(2); pts = []
            for i in range(26): a = i * 2 * math.pi / 26; q = (1 if i % 2 else .68) * r.uniform(.9, 1.05); pts.append((350 + 300 * q * math.cos(a), 280 + 235 * q * math.sin(a)))
            E.poli([(a + 12, b + 14) for a, b in pts], hx(K)); E.poli(pts, hx('#FFFFFF'), hx(K), 11); im = E.pil(); dd = ImageDraw.Draw(im); escreve(dd, (350, 275), 'TUM!', fonte('EricaOne-Regular', 170), (206, 62, 52), (16, 19, 28), 9); im = im.resize((int(700 * z), int(560 * z)), Image.BILINEAR).rotate(-9 + 2 * math.sin(t * 40) * (t < 1.5), Image.BICUBIC, expand=True); base.paste(im, (int(285 - im.width / 2), int(1190 - im.height / 2)), im)
    if t > 1.85:
        z = back((t - 1.85) / .25); w, h = 400 * z, 190 * z; d.ellipse((790 - w / 2, 985 - h / 2, 790 + w / 2, 985 + h / 2), fill=(255, 255, 255), outline=(16, 19, 28), width=9); d.polygon([(800, 985 + h / 2 - 12), (850, 985 + h / 2 - 16), (838, 1130)], fill=(255, 255, 255)); d.line([(800, 985 + h / 2 - 3), (838, 1130), (850, 985 + h / 2 - 6)], fill=(16, 19, 28), width=8)
        if z > .8: escreve(d, (790, 960), 'ESSA MARCA', fonte('ComicRelief-Bold', 46), (16, 19, 28)); escreve(d, (790, 1014), 'É MINHA!', fonte('ComicRelief-Bold', 54), (206, 62, 52))
    return base

# ------------------------------------------------ 7. rabisco de computador
def rabisco(t, D=3.2):
    q = 4; w, h = W // q, 330; T = Tela(w, h, False); c = T.c; c.set_source_rgba(1, 1, 1, 1); c.paint(); f8 = int(t * 7); r = random.Random(f8); p = cl(t / 1.0); j = lambda a: a + r.uniform(-1.3, 1.3)
    def ln(pts, cor, lw=2, de=0., ate=1.):
        k = cl((p - de) / max(.01, ate - de)); n = max(0, int(len(pts) * k + .5)); 
        if n > 1: T.lin([(j(a), j(b)) for a, b in pts[:n]], hx(cor), lw)
    if t > 1.15: c.set_source_rgba(*hx('#8FD3FF')); c.rectangle(0, 0, w, 232 * ease((t - 1.15) / .3)); c.fill()
    if t > 1.4: c.set_source_rgba(*hx('#56C45A')); c.rectangle(0, 232, w * ease((t - 1.4) / .3), 100); c.fill()
    ln([(i * w / 24, 232 + 3 * math.sin(i)) for i in range(25)], '#1E7A2E', 4, 0, .3); sol = [(225 + 24 * math.cos(a), 44 + 24 * math.sin(a)) for a in np.linspace(0, 6.4, 24)]
    if t > 1.3: T.circ(225, 44, 23, hx('#FFE11F'))
    ln(sol, '#FF9A00', 3, .1, .4); [ln([(225 + 30 * math.cos(a), 44 + 30 * math.sin(a)), (225 + 42 * math.cos(a), 44 + 42 * math.sin(a))], '#FF9A00', 3, .35, .5) for a in np.linspace(.2, 6.3, 9)]
    if t > 1.5: c.set_source_rgba(*hx('#D9D9D9')); c.rectangle(18, 112, 74, 120); c.fill()
    ln([(18, 232), (18, 112), (92, 112), (92, 232)], '#000000', 3, .2, .6)
    for a in (30, 62):
        for b in (126, 160): ln([(a, b), (a + 18, b), (a + 18, b + 18), (a, b + 18), (a, b)], '#1238D6', 2, .5, .75)
    x = 150 + 16 * math.sin(t * 2.4) * (t > 1.2); s = math.sin(t * 9) * (t > 1.2)
    if t > 1.65: T.poli([(x - 17, 176), (x + 17, 176), (x + 19, 224), (x - 19, 224)], hx('#1238D6')); T.circ(x, 152, 20, hx('#FFC79B')); T.poli([(x + 34, 218), (x + 66, 218), (x + 66, 242), (x + 34, 242)], hx('#A5602A'))
    ln([(x + 21 * math.cos(a), 152 + 21 * math.sin(a)) for a in np.linspace(0, 6.4, 20)], '#000000', 3, .4, .7); ln([(x - 17, 176), (x + 17, 176), (x + 19, 224), (x - 19, 224), (x - 17, 176)], '#000000', 3, .6, .85); ln([(x, 176), (x + 4, 200), (x, 208), (x - 4, 200), (x, 176)], '#E01010', 3, .7, .9)
    for sg in (1, -1): ln([(x + sg * 9, 224), (x + sg * 10 + 13 * s * sg, 262), (x + sg * 10 + 13 * s * sg + 9, 262)], '#000000', 3, .75, 1)
    ln([(x - 17, 182), (x - 36, 204 + 8 * s)], '#000000', 3, .8, 1); ln([(x + 17, 182), (x + 50, 214)], '#000000', 3, .8, 1); ln([(x + 34, 218), (x + 66, 218), (x + 66, 242), (x + 34, 242), (x + 34, 218)], '#000000', 3, .85, 1)
    if p > .8: T.circ(x - 7, 149, 2.4, hx('#000000')); T.circ(x + 8, 149, 2.4, hx('#000000')); ln([(x + 9 * math.cos(a), 156 + 8 * math.sin(a)) for a in np.linspace(.2, 2.9, 7)], '#000000', 2, .85, 1)
    ar = np.asarray(T.rgb().resize((w * q, h * q), Image.NEAREST)); im = Image.new('RGB', (W, H), (0, 128, 128)); d = ImageDraw.Draw(im); F = fonte('PixelifySans-Medium', 40)
    d.rectangle((14, 250, W - 14, 1790), fill=(198, 198, 198)); d.line((14, 1790, 14, 250, W - 14, 250), fill=(255, 255, 255), width=6); d.line((W - 14, 250, W - 14, 1790, 14, 1790), fill=(60, 60, 60), width=6); d.rectangle((26, 262, W - 26, 326), fill=(14, 34, 104)); escreve(d, (46, 293), 'meu_caso.bmp', F, (255, 255, 255), anc='lm')
    for i, s_ in enumerate('x□_'): bx = W - 86 - i * 58; d.rectangle((bx, 270, bx + 50, 318), fill=(198, 198, 198)); d.line((bx, 318, bx, 270, bx + 50, 270), fill=(255, 255, 255), width=4); (d.line((bx + 14, 282, bx + 36, 306), fill=0, width=6), d.line((bx + 36, 282, bx + 14, 306), fill=0, width=6)) if s_ == 'x' else (d.rectangle((bx + 13, 281, bx + 37, 306), outline=0, width=5) if s_ == '□' else d.line((bx + 12, 306, bx + 36, 306), fill=0, width=6))
    escreve(d, (46, 356), 'Arquivo   Editar   Imagem   Ajuda', fonte('PixelifySans-Medium', 34), (0, 0, 0), anc='lm'); im.paste(Image.fromarray(ar).crop((20, 0, 1060, 1290)), (20, 390)); d.rectangle((20, 388, W - 21, 1682), outline=(70, 70, 70), width=5)
    for i, cor in enumerate(('#000000', '#7F7F7F', '#E01010', '#FF9A00', '#FFE11F', '#56C45A', '#8FD3FF', '#1238D6', '#7A2BC8', '#FFC79B', '#A5602A', '#FFFFFF')): x_ = 34 + i * 85; d.rectangle((x_, 1700, x_ + 72, 1772), fill=tuple(int(v * 255) for v in hx(cor)[:3]), outline=(60, 60, 60), width=4)
    a = t * 2.2; mx, my = (int(560 + 330 * math.cos(a * 1.7)), int(960 + 330 * math.sin(a * 2.3))); cur = [(0, 0), (0, 64), (15, 50), (25, 74), (37, 69), (27, 46), (47, 46)]; d.polygon([(mx + x_, my + y_) for x_, y_ in cur], fill=(255, 255, 255), outline=(0, 0, 0)); d.line([(mx + x_, my + y_) for x_, y_ in cur + cur[:1]], fill=(0, 0, 0), width=5); return im

# ------------------------------------------------ 8. corrida
def corrida(t, D=3.2):
    T = Tela(); T.fundo((0, '#070B1C'), (.3, '#1B1B4D'), (.44, '#C2415A'), (.47, '#FFB25E'), (.471, '#0A0E1A'), (1, '#0A0E1A')); c = T.c; hz = 904; vp = 540 + 26 * math.sin(t * 1.5); z0 = t * 26
    c.save(); c.rectangle(0, 0, W, hz); c.clip(); g = cairo.LinearGradient(0, 560, 0, 900); g.add_color_stop_rgba(0, *hx('#FFE08A')); g.add_color_stop_rgba(1, *hx('#FF4F6A')); c.set_source(g); c.arc(vp, 830, 210, 0, 7); c.fill(); c.restore()
    for i in range(5): c.set_source_rgba(*hx('#B63B5B')); c.rectangle(vp - 220, 800 + i * 24, 440, 5 + i * 2); c.fill()
    r = random.Random(2); x = -60
    while x < W + 60: l = r.randint(36, 96); h = r.randint(40, 210) * (.5 + abs(x - 540) / 620); c.set_source_rgba(*hx('#120E2C')); c.rectangle(x + (vp - 540) * .5, hz - h, l, h); c.fill(); [(c.set_source_rgba(*hx('#FFCB72', .8)), c.rectangle(x + (vp - 540) * .5 + 9 + a * 18, hz - h + 12 + b * 24, 7, 10), c.fill()) for a in range(int(l / 22)) for b in range(int(h / 34)) if r.random() < .4]; x += l
    P = lambda x_, z, y_=0: (vp + (x_ * 900 + (540 - vp) * 1.6 / 1) / z, hz + (460 - y_ * 460) / z * 1.0)
    for i in range(40, 0, -1):
        za, zb = i * .9 - (z0 % .9) + .42, i * .9 - .9 - (z0 % .9) + .42; zb = max(zb, .42); k = (i + int(z0 / .9)) % 2; T.poli([P(-9, za), P(9, za), P(9, zb), P(-9, zb)], hx('#101A2E' if k else '#0C1424')); T.poli([P(-1.3, za), P(1.3, za), P(1.3, zb), P(-1.3, zb)], hx('#2A3145' if k else '#252B3D'))
        for s in (-1, 1): T.poli([P(s * 1.3, za), P(s * 1.42, za), P(s * 1.42, zb), P(s * 1.3, zb)], hx('#CE3E34' if k else '#F7F2E6'))
        if k: [T.poli([P(a - .02, za), P(a + .02, za), P(a + .02, zb), P(a - .02, zb)], hx('#F7F2E6')) for a in (-.43, .43)]
    for i in range(7, 0, -1):
        z = i * 2.6 - (z0 % 2.6) + .5
        for s in (-1, 1): a, b = P(s * 1.62, z), P(s * 1.62, z, 2.4); T.lin([a, b], hx('#8EA0C8'), 16 / z); T.lin([b, P(s * 1.25, z, 2.45)], hx('#8EA0C8'), 12 / z); T.circ(*P(s * 1.22, z, 2.4), 34 / z, hx('#FFE9B0'))
    zz = 9 - 9.2 * ((t * .62) % 1); placas = ('PRAZO', '3 DIAS ÚTEIS')
    if zz > .62:
        a, b = P(-1.75, zz, 2.5), P(1.75, zz, 1.75); [T.lin([P(s * 1.7, zz), P(s * 1.7, zz, 2.5)], hx('#8EA0C8'), 26 / zz) for s in (-1, 1)]; T.poli([a, (b[0], a[1]), b, (a[0], b[1])], hx('#0F6B4A'), hx('#F7F2E6'), 14 / zz)
    X = 540 + 150 * math.sin(t * 2.1); Y = 1470 + 5 * math.sin(t * 40); inc = 60 * math.cos(t * 2.1) * -.35; O = hx('#0A0C14')
    def riv(cor, dx, Y, s, a):
        R = lambda px, py: (dx + (px * math.cos(a) - py * math.sin(a)) * s, Y + (px * math.sin(a) + py * math.cos(a)) * s); T.circ(dx, Y + 8 * s, 235 * s, (0, 0, 0, .5), None, 0, 26 * s)
        for q in (-1, 1): T.poli([R(q * 210, -80), R(q * 140, -80), R(q * 140, 6), R(q * 210, 6)], O)
        T.poli([R(-222, -40), R(-226, -130), R(-190, -178), R(-128, -186), R(-96, -262), R(96, -262), R(128, -186), R(190, -178), R(226, -130), R(222, -40)], hx(cor), O, 9 * s); T.poli([R(-104, -190), R(-80, -246), R(80, -246), R(104, -190)], hx('#1A2338')); T.poli([R(-60, -196), R(-40, -240), R(-10, -240), R(-30, -196)], (1, 1, 1, .25)); T.poli([R(-200, -146), R(200, -146), R(196, -112), R(-196, -112)], O)
        for q in (-1, 1): T.poli([R(q * 196, -142), R(q * 116, -142), R(q * 122, -116), R(q * 194, -116)], hx('#FF3A2E'))
        T.poli([R(-62, -100), R(62, -100), R(62, -58), R(-62, -58)], hx('#F7F2E6')); T.poli([R(-236, -292), R(236, -292), R(236, -270), R(-236, -270)], hx(cor), O, 7 * s); [T.lin([R(q * 150, -270), R(q * 150, -186)], O, 14 * s) for q in (-1, 1)]; return R
    zr = 1.9 + 1.3 * suave(t / D); q = P(.62, zr); riv('#8C96AB', q[0], q[1], .98 / zr, 0); R = riv('#C9A268', X, Y, 1.12, inc * .004); im = T.rgb(); d = ImageDraw.Draw(im)
    if zz > .62 and zz < 5: escreve(d, ((a[0] + b[0]) / 2, a[1] + (b[1] - a[1]) * .32), placas[0], fonte('i:Bold', 150 / zz), (247, 242, 230)); escreve(d, ((a[0] + b[0]) / 2, a[1] + (b[1] - a[1]) * .7), placas[1], fonte('i:Bold', 150 / zz), (255, 214, 120))
    e = R(0, -78); escreve(d, e, 'R·E 360', fonte('i:Bold', 32), (14, 22, 38)); L = Tela(); r = random.Random(int(t * 20))
    for _ in range(46): a = r.uniform(0, 6.283); q0 = r.uniform(620, 900); q1_ = q0 + r.uniform(150, 420); L.lin([(vp + q0 * math.cos(a), hz + q0 * 1.25 * math.sin(a)), (vp + q1_ * math.cos(a), hz + q1_ * 1.25 * math.sin(a))], (1, 1, 1, r.uniform(.15, .5)), r.uniform(2, 6))
    im.paste(L.rgb(), (0, 0), L.pil().getchannel('A')); return brilho(im, 34, .6, 175)

# ------------------------------------------------ 9. caderno animado
@lru_cache(None)
def _papel():
    r = np.random.default_rng(3); a = np.full((H, W, 3), (250, 246, 234), 'float32') + cv2.GaussianBlur(r.normal(0, 1, (H, W)).astype('float32'), (0, 0), 1.2)[..., None] * 9 + cv2.resize(r.normal(0, 1, (12, 8)).astype('float32'), (W, H), interpolation=cv2.INTER_CUBIC)[..., None] * 2.5; im = Image.fromarray(np.clip(a, 0, 255).astype('uint8')); d = ImageDraw.Draw(im)
    for y in range(250, H, 74): d.line((0, y, W, y), fill=(178, 203, 224), width=3)
    d.line((128, 0, 128, H), fill=(226, 130, 130), width=4)
    for y in range(110, H, 190): d.ellipse((36, y, 84, y + 48), fill=(196, 186, 166), outline=(170, 160, 140), width=3)
    return im
def caderno(t, D=3.2):
    q8 = int(t * 9); im = _papel().copy(); T = Tela(); L = '#2B2F3A'; r = random.Random(q8); j = lambda v, a=3: v + r.uniform(-a, a)
    def risco(pts, cor=L, lw=6, rep=2):
        for _ in range(rep): T.lin([(j(a), j(b)) for a, b in pts], hx(cor, .72), lw * r.uniform(.6, 1))
    risco([(140 + i * 60, 1508) for i in range(16)]); dx = (q8 / 9 * 150) % 420
    for i in range(-1, 4):   # casinhas passando
        x = 170 + i * 420 - dx
        if x > 130: risco([(x, 1505), (x, 1320), (x + 90, 1230), (x + 180, 1320), (x + 180, 1505)]); risco([(x - 14, 1326), (x + 90, 1222), (x + 194, 1326)], '#CE3E34', 7, 1); risco([(x + 70, 1505), (x + 70, 1410), (x + 112, 1410), (x + 112, 1505)])
    risco([(860 + 62 * math.cos(a), 560 + 62 * math.sin(a)) for a in np.linspace(0, 6.5, 22)], '#C9912E'); [risco([(860 + 84 * math.cos(a), 560 + 84 * math.sin(a)), (860 + 118 * math.cos(a), 560 + 118 * math.sin(a))], '#C9912E', 6, 1) for a in np.linspace(.1, 6.2, 10)]
    f = q8 / 9 * 8.2; andar(T, 520, 1510, 62, f, dict(pele='#FAF6EA', cab='#3A3E4A', terno='#FAF6EA', escuro='#E9E4D4', camisa='#FAF6EA', grav='#C9A268', maleta='#EBD6B0', sapato='#3A3E4A', contorno=L, lw=5), tremor=3.2, seed=q8, corre=1.05)
    for i in range(9): x = 418 + i * 15; T.lin([(j(x), j(1120 + i * 5)), (j(x + 46), j(1206 + i * 5))], hx('#22386B', .55), 4)
    p = T.pil(); im.paste(p, (0, 0), p); d = ImageDraw.Draw(im); F = fonte('NothingYouCouldDo-Regular', 66); escreve(d, (178, 385), 'Toda família', F, (34, 56, 107), anc='lm')
    if t > .5: escreve(d, (178, 480), 'tem uma história.', F, (34, 56, 107), anc='lm')
    if t > .9: k = ease((t - .9) / .3); d.line([(180 + i * 5.6 * k, 528 + 7 * math.sin(i * .25)) for i in range(100)], fill=(206, 62, 52), width=6)
    v = (t % 1.07) / 1.07
    if v < .2 and t > .5:   # folha virando
        k = suave(v / .2); xw = int(W * (1 - k)); a = np.asarray(im).copy(); fl = np.asarray(_papel().resize((max(2, xw), H))) if xw > 2 else None
        if fl is not None: s = (.78 + .22 * np.linspace(1, 0, xw))[None, :, None]; a[:, :xw] = fl * s; a[:, xw:min(W, xw + 60)] = (a[:, xw:min(W, xw + 60)] * np.linspace(.7, 1, 60)[None, :min(60, W - xw), None]).astype('uint8')
        im = Image.fromarray(a.astype('uint8'))
    return im

# ------------------------------------------------ 10. floresta pintada
def _pinceladas(a, n, cor, xy, comp, larg, ang, seed, jc=14, al=1.):
    r = np.random.default_rng(seed)
    for i in range(n):
        x, y = xy(r); c0 = np.array(cor(x, y, r), float) + r.normal(0, jc) + r.normal(0, jc / 3, 3); L = r.uniform(*comp); w = r.uniform(*larg); an = ang(x, y, r); cv2.ellipse(a, (int(x), int(y)), (max(1, int(L)), max(1, int(w))), an, 0, 360, tuple(float(v) for v in np.clip(c0, 0, 255)) + (255.,), -1, cv2.LINE_AA)
    return a
@lru_cache(None)
def _floresta():
    w = 1360; ini = lambda c=(0, 0, 0, 0): np.full((H, w, 4), c, 'uint8'); lerp = lambda a, b, k: np.array(a) * (1 - k) + np.array(b) * k; cam = []
    a = ini((120, 176, 150, 255)); _pinceladas(a, 5200, lambda x, y, r: lerp(lerp((250, 236, 168), (104, 170, 152), min(1, abs(x - 780) / 620)), (58, 110, 92), max(0, (y - 900) / 1000)), lambda r: (r.uniform(0, w), r.uniform(0, H)), (26, 80), (8, 22), lambda x, y, r: 90 + r.normal(0, 14), 1); cam.append((a, 14))
    def troncos(seed, xs, lg, ca, cb, vel, y1):
        a = ini(); q = random.Random(seed)
        for x0 in xs:
            L = q.uniform(*lg); cv2.fillPoly(a, [np.array([(x0 - L * .5, 0), (x0 + L * .5, 0), (x0 + L * .56, y1 - 160), (x0 + L * .95, y1), (x0 - L * .95, y1), (x0 - L * .56, y1 - 160)], 'int32')], tuple(ca) + (255,)); 
            _pinceladas(a, int(L * 5), lambda x, y, r: lerp(ca, cb, max(0, min(1, (x - x0) / L + .5)) ** 1.6), lambda r: (r.uniform(x0 - L * .46, x0 + L * .46), r.uniform(0, y1 - 40)), (30, 120), (3, 8), lambda x, y, r: 90 + r.normal(0, 4), seed + int(x0), 12)
            _pinceladas(a, int(L * 1.6), lambda x, y, r: (98, 150, 78), lambda r: (r.choice([x0 - L * .45, x0 + L * .4]) + r.normal(0, 12), r.uniform(300, y1)), (5, 13), (4, 8), lambda x, y, r: r.uniform(0, 180), seed + 5 + int(x0), 26)
        cam.append((a, vel))
    troncos(2, (120, 420, 620, 900, 1130, 1300), (44, 80), (96, 142, 122), (196, 206, 146), 34, 1330); troncos(3, (40, 330, 1010, 1250), (110, 170), (74, 66, 52), (206, 158, 86), 78, 1440)
    a = ini(); _pinceladas(a, 5200, lambda x, y, r: lerp((156, 186, 86), (26, 70, 52), min(1, max(0, (y - 1330) / 420))) + (np.array((80, 60, 0)) if abs(y - 1475) < 34 and r.random() < .75 else 0), lambda r: (r.uniform(0, w), 1325 + r.beta(1.2, 1) * 620), (14, 44), (4, 10), lambda x, y, r: (r.normal(0, 10) if abs(y - 1475) < 50 else 90 + r.normal(0, 34)), 7, 13); cam.append((a, 150))
    a = ini(); _pinceladas(a, 2600, lambda x, y, r: (18, 62, 48) if r.random() < .7 else (64, 118, 62), lambda r: (r.uniform(0, w), 1640 + r.beta(2, 1) * 330), (30, 90), (5, 12), lambda x, y, r: 90 + r.normal(0, 40), 9, 12)
    _pinceladas(a, 2400, lambda x, y, r: (24, 74, 50) if r.random() < .6 else (112, 156, 70), lambda r: (r.uniform(0, w), abs(r.normal(0, 95)) + 0), (10, 26), (6, 13), lambda x, y, r: r.uniform(0, 180), 10, 14)
    _pinceladas(a, 90, lambda x, y, r: (255, 246, 214), lambda r: (r.uniform(0, w), r.uniform(1690, 1900)), (5, 9), (4, 7), lambda x, y, r: 0, 12, 4); cam.append((a, 250)); return [(Image.fromarray(a, 'RGBA'), v) for a, v in cam]
@lru_cache(None)
def _feixes():
    a = np.zeros((H, W), 'uint8')
    for x, l, f in ((760, 80, 90), (930, 130, 120), (560, 60, 70), (1100, 90, 100), (380, 50, 60)): cv2.fillPoly(a, [np.array([(x, -20), (x + l, -20), (x + l - 560, 1560), (x - 720, 1560)], 'int32')], int(f))
    return cv2.GaussianBlur(a, (0, 0), 26).astype('float32') * np.linspace(1, .15, H)[:, None]
def floresta(t, D=3.2):
    im = Image.new('RGB', (W, H)); cam = _floresta()
    for i, (a, v) in enumerate(cam):
        if i == 4:
            K = 2; T = Tela(); f = int(t * 14) / 14 * 6.2; andar(T, 532, 1494, 48, f, dict((k, '#FFE3A0') for k in PAL if k not in ('contorno', 'lw')) | dict(contorno=None, lw=0), olho=False); andar(T, 525, 1497, 48, f, dict(terno='#27406E', escuro='#1B2D50', pele='#BC8258', maleta='#7A4C26')); p = T.pil(); ar = np.asarray(p).copy(); s = ar[940:1540, 280:780]; m = cv2.medianBlur(s, 7); s[:] = m; q = Image.fromarray(ar, 'RGBA'); sh = Tela(); sh.circ(500, 1500, 130, hx('#12382C', .55), None, 0, 17); z = sh.pil(); im.paste(z, (0, 0), z); im.paste(q, (0, 0), q)
        im.paste(a, (int(-20 - v * t * .42), 0), a)
        if i == 2: im = soma(im, (_feixes() * (.85 + .15 * math.sin(t * 2)))[..., None] * np.array((1., .92, .62)), .9)
    L = np.zeros((H // 2, W // 2, 3), 'float32'); r = random.Random(5)
    for i in range(80): x = (r.random() * 1200 + 30 * math.sin(t * r.uniform(.6, 1.6) + i) - t * 24) % 1100; y = (r.random() * 1700 - t * r.uniform(20, 60)) % 1700; b = .4 + .6 * abs(math.sin(t * 2.4 + i)); cv2.circle(L, (int(x / 2), int(y / 2)), r.choice((1, 2, 2, 3)), (255 * b, 240 * b, 170 * b), -1, cv2.LINE_AA)
    L = cv2.resize(L + cv2.GaussianBlur(L, (0, 0), 4) * 2.2, (W, H)); return brilho(soma(im, L), 40, .3, 190)

ESTILOS = dict(anime=anime, colagem=colagem, multidao=multidao, vintage=vintage, brinquedo=brinquedo, quadrinhos=quadrinhos, rabisco=rabisco, corrida=corrida, caderno=caderno, floresta=floresta)
NOMES = dict(anime=('Filme de anime', 'especiais e recomeços'), colagem=('Colagem de notícia', 'Invasão'), multidao=('Um contra a multidão', 'Perfil em Risco'), vintage=('Desenho antigo', 'curiosidades'), brinquedo=('Cidade de brinquedo', 'Bateu o Ponto'), quadrinhos=('Quadrinhos', 'Briga de Gigantes'), rabisco=('Rabisco de computador', 'Arquivo Digital'), corrida=('Corrida', 'prazos e urgências'), caderno=('Caderno animado', 'Laços de Família'), floresta=('Floresta pintada', 'episódios especiais'))
CLARO = {'caderno'}

def rotulo(im, i, k, t):
    import make_reel3 as M
    L = im.convert('RGBA'); n, s = NOMES[k]; p = back((t - .12) / .3)
    if p > 0: a = M.etiqueta(f'{i + 1}. {n}', 60, 'azul'); b = M.etiqueta(s, 38, 'ouro'); M.sobre(L, a, 40 - (1 - p) * 700, 128); M.sobre(L, b, 62 - (1 - back((t - .24) / .3)) * 700, 222)
    return L.convert('RGB')
INI, DUR = 1.8, 3.2; TOTAL = INI + 10 * DUR + 2.4
def cartao(t, l1, l2, l3):
    T = Tela(); T.fundo((0, '#0E1626'), (1, '#182544')); im = T.rgb(); g = retic(16); a = np.asarray(im).copy(); y, x = np.mgrid[0:H, 0:W]; a[g < np.clip(np.hypot((x - 540) / 900, (y - 960) / 1200) - .35, 0, .5)] = (34, 50, 84); im = Image.fromarray(a); d = ImageDraw.Draw(im)
    for q, (txt, f, cor, yy) in enumerate(((l1, fonte('i:Bold', 150), (255, 255, 255), 780), (l2, fonte('InstrumentSerif-Italic', 150), (201, 162, 104), 930), (l3, fonte('i:SemiBold', 44), (214, 220, 234), 1070))):
        k = ease((t - q * .18) / .3)
        if k > 0: escreve(d, (540, yy + (1 - k) * 60), txt, f, cor)
    return im
def quadro(t):
    if t < INI: return cartao(t, '10 estilos', 'de animação', 'O mesmo personagem, dez mundos.')
    i = int((t - INI) / DUR)
    if i >= 10: return cartao(t - INI - 10 * DUR, 'Qual é o', 'próximo caso?', 'Casos reais, explicados. @reisestevesadvogados')
    k = list(ESTILOS)[i]; q = t - INI - i * DUR; im = rotulo(ESTILOS[k](q, DUR), i, k, q)
    if q < .1: im = Image.blend(im, Image.new('RGB', (W, H), (255, 250, 240)), .75 * (1 - q / .1))
    return im
def _parte(a, b, out):
    cv2.setNumThreads(1); p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-b:v', '10M', '-maxrate', '15M', '-bufsize', '20M', '-pix_fmt', 'yuv420p', '-threads', '1', out], stdin=subprocess.PIPE)
    for i in range(a, b): p.stdin.write(quadro(i / FPS).tobytes())
    p.stdin.close(); assert p.wait() == 0
if __name__ == '__main__':
    if sys.argv[1] == '--previa': [quadro(float(q)).save(f'/tmp/est_{i}.jpg', quality=90) for i, q in enumerate(sys.argv[2:])]; sys.exit()
    from multiprocessing import Process
    n = int(TOTAL * FPS); k = os.cpu_count() or 2; td = tempfile.mkdtemp(); ps = [Process(target=_parte, args=(n * i // k, n * (i + 1) // k, f'{td}/{i}.mp4')) for i in range(k)]; [p.start() for p in ps]; [p.join() for p in ps]; assert all(p.exitcode == 0 for p in ps)
    open(td + '/l', 'w').write(''.join(f"file '{td}/{i}.mp4'\n" for i in range(k))); a = sys.argv[2:3]
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', td + '/l'] + (['-i', a[0], '-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-b:a', '192k', '-shortest'] if a else []) + ['-c:v', 'copy', '-movflags', '+faststart', sys.argv[1]])

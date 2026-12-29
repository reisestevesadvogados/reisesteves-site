#!/usr/bin/env python3
"""Mistura a trilha/narração com sons sintetizados (papel, impacto, caneta) nos tempos do JSON do make_reel3. Sem custo.
Uso: python3 ferramentas/sons_colagem.py cfg.json entrada.wav|- saida.m4a [volume_dos_sons] [ganho_da_entrada]"""
import json, os, subprocess, sys, tempfile
import numpy as np
from scipy.signal import butter, sosfilt
from scipy.io import wavfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_reel3 import Reel
SR = 48000; R = np.random.default_rng(3)
def banda(x, a, b): return sosfilt(butter(2, [a, b], 'band', fs=SR, output='sos'), x)
def env(n, at, k): t = np.arange(n) / SR; return np.minimum(1, t / at) * np.exp(-np.maximum(0, t - at) * k)
def papel(): n = int(.34 * SR); return banda(R.normal(0, 1, n) * (.5 + R.random(n // 240 + 1).repeat(240)[:n]), 900, 7000) * env(n, .13, 16) * .5
def batida(): n = int(.3 * SR); t = np.arange(n) / SR; return np.sin(2 * np.pi * (62 * t + 1.6 * (1 - np.exp(-t * 30)))) * np.exp(-t * 17) * .7 + banda(R.normal(0, 1, n), 700, 4500) * np.exp(-t * 60) * .5
def pousa(): n = int(.12 * SR); return banda(R.normal(0, 1, n), 1200, 6000) * env(n, .008, 45) * .4
def caneta(d): n = int(max(.12, d) * SR); t = np.arange(n) / SR; return banda(R.normal(0, 1, n), 2500, 8000) * (.55 + .45 * np.sin(2 * np.pi * 11 * t)) * np.minimum(1, np.minimum(t, t[::-1]) / .03) * .16
cfg, ent, sai = sys.argv[1:4]; vol = float(sys.argv[4]) if len(sys.argv) > 4 else .5; gan = float(sys.argv[5]) if len(sys.argv) > 5 else .8   # ganho da voz/trilha de entrada
r = Reel(json.load(open(cfg))); N = int(r.total * SR); m = np.zeros(N + SR)
def poe(s, t):
    i = int(max(0, t) * SR)
    if i < N: q = s[:len(m) - i]; m[i:i + len(q)] += q
for k, c in enumerate(r.cenas):
    if k and c.get('trans'): poe(papel(), c['t'] - .04)
    for e in c.get('els', []):
        if e['_t'] < 0: continue
        if e.get('impacto'): poe(batida(), e['_t'] + .1)
        elif e['tipo'] in ('circulo', 'seta', 'risco', 'xis', 'linha'): poe(caneta(e.get('dur', .4)), e['_t'])
        else: poe(pousa(), e['_t'] + .06)
m = sosfilt(butter(2, 3200, 'low', fs=SR, output='sos'), m)   # sem chiado agudo sobre a voz
m = m[:N] * vol; base = np.zeros((N, 2))
if ent != '-':
    w = tempfile.mktemp('.wav'); subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', ent, '-ar', str(SR), '-ac', '2', w]); a = wavfile.read(w)[1] / 32768; base[:min(N, len(a))] = a[:N]
x = base * gan + m[:, None]; x = np.clip(x, -1.2, 1.2); x = np.where(np.abs(x) > .75, np.sign(x) * (.75 + .17 * np.tanh((np.abs(x) - .75) / .17)), x); w = tempfile.mktemp('.wav'); wavfile.write(w, SR, (x * 32767).astype('int16'))
os.makedirs(os.path.dirname(os.path.abspath(sai)), exist_ok=True); subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', w, '-c:a', 'aac', '-b:a', '192k', sai]); print('áudio:', sai)

#!/usr/bin/env python3
"""Encontra os trechos de fala de uma narração (pelas pausas) para sincronizar os beats do Reel.

Uso: python3 ferramentas/sincroniza_narracao.py narracao.m4a [--ruido -35] [--pausa 0.35]
Saída: uma linha por trecho de fala: início, fim e duração (segundos). Cada trecho costuma ser
uma frase do roteiro, porque o Dr. Murilo grava com uma pausa curta entre as frases.
Use os inícios como "t" dos beats no JSON do make_reel2.py (somando a duração do gancho).
"""
import re, subprocess, sys

def trechos(path, ruido=-35, pausa=0.35):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', path, '-af', f'silencedetect=noise={ruido}dB:d={pausa}', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    dur = float(re.search(r'Duration: (\d+):(\d+):([\d.]+)', r).groups()[2]) + 60 * float(re.search(r'Duration: (\d+):(\d+)', r).groups()[1])
    ini = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', r)]
    fim = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', r)]
    falas, cur = [], 0.0
    for a, b in zip(ini, fim + [dur]):
        if a - cur > 0.15: falas.append((cur, a))
        cur = b
    if dur - cur > 0.15: falas.append((cur, dur))
    return falas

if __name__ == '__main__':
    args = sys.argv[1:]; ruido = -35; pausa = 0.35
    if '--ruido' in args: ruido = float(args[args.index('--ruido') + 1])
    if '--pausa' in args: pausa = float(args[args.index('--pausa') + 1])
    for i, (a, b) in enumerate(trechos(args[0], ruido, pausa), 1):
        print(f'{i:2d}  {a:6.2f}  {b:6.2f}  ({b - a:.2f}s)')

import numpy as np
from scipy.io import wavfile
SR=48000; T=1.8+32+2.4; N=int(T*SR); z=np.zeros(N)
def n(f,d,k): u=np.arange(int(d*SR))/SR; return (np.sin(2*np.pi*f*u)+.4*np.sin(4*np.pi*f*u)*np.exp(-u*6)+.15*np.sin(6*np.pi*f*u)*np.exp(-u*12))*np.exp(-u*k)*np.minimum(1,u/.004)
def p(s,t,g):
    i=int(t*SR)
    if 0<=i<N: s=s[:N-i]; z[i:i+len(s)]+=s*g
ac=[(220,261.6,329.6,392),(174.6,220,261.6,349.2),(261.6,329.6,392,523.3),(196,246.9,293.7,392)]; b=.4
for bar in range(24):
    A=ac[bar%4]; t0=1.8-1.6+bar*1.6
    if t0>T-2.6: break
    p(n(A[0]/2,1.5,2.2),t0,.30)
    for j,k in enumerate((0,2,1,3,2,1,3,2)): p(n(A[k]*2,.7,6),t0+j*b/2,.085)
    for f in A: p(n(f,1.8,1.6),t0,.05)
for i in range(11): t=1.8+i*3.2; [p(n(f,.5,9),t+.03*j,.10) for j,f in enumerate((523.3,784,1046.5))]
[p(n(f,3,1.1),T-2.4,.09) for f in (130.8,261.6,329.6,392,523.3)]
z*=np.interp(np.arange(N)/SR,[0,.3,T-1,T],[0,1,1,0]); z*=.55/np.abs(z).max(); wavfile.write('/tmp/p/est.wav',SR,(np.stack([z,z],1)*32767).astype('int16'))

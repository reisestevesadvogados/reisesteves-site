import numpy as np, subprocess, re, json
from scipy.io import wavfile
from scipy.signal import butter, sosfilt
SR=48000
sr,x=wavfile.read('/tmp/p/voz.wav'); x=x.astype(float)/32768
print('corr LR',np.corrcoef(x[:,0],x[:,1])[0,1], 'rms L/R/mono',[float(np.sqrt((q**2).mean())) for q in (x[:,0],x[:,1],x.mean(1))])
m=x[:,0]
# divisão entre "Cinco mil" e "depois mais dez"
e=np.sqrt(np.convolve(m**2,np.ones(1200)/1200,'same')); a=int(15.85*SR); k=(a+np.argmin(e[a:int(16.4*SR)]))/SR; print('divisão 7/8',k)
F=[(2.30,4.39),(4.77,6.28),(6.48,8.77),(8.99,10.46),(10.66,11.83),(12.06,13.21),(13.46,15.17),(15.51,k),(k,17.10),(17.23,18.0),(18.07,18.90),(19.32,20.34),(20.47,24.48),(24.78,25.52),(25.61,26.45),(26.65,27.85),None,(28.17,29.16),(29.46,30.30),(31.08,32.50),(32.62,34.72),(34.97,35.60),(35.93,37.29),(37.49,38.87),(39.10,41.15),(41.36,42.47),(42.62,43.86),(44.03,46.12),(46.37,48.84),(49.23,51.61),(51.79,54.05)]
# blocos contínuos da gravação e pausa extra entre eles
B=[(2.12,28.0,.30),(28.0,30.50,.40),(31.075,34.85,0),(34.85,54.35,.30)]   # corta "Dois" (30,65-31,07)
out=np.zeros(0); mp=[]
for a,b,p in B:
    s=m[int(a*SR):int(b*SR)].copy(); n=int(.014*SR); r=np.linspace(0,1,n); s[:n]*=r; s[-n:]*=r[::-1]
    out=np.concatenate([out,np.zeros(int(p*SR))]); mp.append((a,b,len(out)/SR)); out=np.concatenate([out,s])
def T(t):
    for a,b,o in mp:
        if a-1e-6<=t<=b+1e-6: return round(o+t-a,3)
    raise ValueError(t)
fim=round(T(54.05)+1.7,2); out=np.concatenate([out,np.zeros(int(fim*SR)+SR-len(out))])[:int(fim*SR)]
wavfile.write('/tmp/p/v1.wav',SR,(out*32767*.8).astype('int16'))
subprocess.check_call(['ffmpeg','-v','error','-y','-i','/tmp/p/v1.wav','-af','highpass=f=75,afftdn=nr=10:nf=-48,equalizer=f=260:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1.2:g=2.5,acompressor=threshold=-20dB:ratio=2.6:attack=8:release=140:makeup=1.5,loudnorm=I=-15:TP=-2:LRA=8,aresample=48000','/tmp/p/v2.wav'])
t0=[T(f[0]) if f else None for f in F]; t1=[T(f[1]) if f else None for f in F]; t0[16]=t1[15]+.12; t1[16]=t0[16]
json.dump(dict(t0=t0,t1=t1,fim=fim),open('/tmp/p/tempos.json','w')); print('fim',fim,'\n',list(zip(t0,t1)))
# trilha própria: pulso grave, tique, tensão crescente, silêncio antes do ponto alto
N=int(fim*SR); t=np.arange(N)/SR; R=np.random.default_rng(8); z=np.zeros(N)
def poe(s,q,g=1):
    i=int(q*SR); s=s[:N-i]; z[i:i+len(s)]+=s*g
def nota(f,d,k): u=np.arange(int(d*SR))/SR; return np.sin(2*np.pi*f*u)*np.exp(-u*k)*np.minimum(1,u/.006)
tic=sosfilt(butter(2,6000,'high',fs=SR,output='sos'),R.normal(0,1,int(.05*SR)))*np.exp(-np.arange(int(.05*SR))/SR*110)
CL=t0[17]; SIL=t0[16]; REP=t0[21]; b=60/96
def g(q): return .55+.45*min(1,q/SIL) if q<SIL else (0 if q<CL else (.5 if q<REP-.2 else (0 if q<t0[22] else .8)))
q=0;i=0
while q<fim-1.2:
    v=g(q)
    if v:
        poe(nota(55 if (i//8)%2==0 else 49,.55,7),q,.5*v)
        if q>t0[7]: poe(tic,q+b/2,.10*v)
        if q>t0[12] : poe(tic,q+b*.75,.06*v)
    q+=b;i+=1
for f0 in (55,82.4,110.3,164.8): 
    en=np.interp(t,[0,3,t0[11],SIL-.03,SIL,CL,CL+.05,REP-.25,REP-.1,t0[22],t0[24],fim-1.2,fim],[.2,.5,.75,1,0,0,.7,.5,0,.25,.7,.7,0]); z+=np.sin(2*np.pi*f0*t+.6*np.sin(2*np.pi*.13*t+f0))*en*.045
ri=int(2.6*SR);i0=int((SIL)*SR)-ri; u=np.linspace(0,1,ri); z[i0:i0+ri]+=sosfilt(butter(2,[500,5000],'band',fs=SR,output='sos'),R.normal(0,1,ri))*u**3*.16+np.sin(2*np.pi*np.cumsum(110+330*u**2)/SR)*u**3*.05
poe(nota(41,1.6,2.6),CL,1.1); poe(nota(41,1.2,3),REP,.7)
v=wavfile.read('/tmp/p/v2.wav')[1].astype(float)/32768; v=v.mean(1) if v.ndim>1 else v; v=np.pad(v,(0,max(0,N-len(v))))[:N]
env=np.sqrt(np.convolve(v**2,np.ones(4800)/4800,'same')); duck=1-.5*np.clip(env/.08,0,1)
z*=duck*.42; w=v+z; w*=.9/max(.9,np.abs(w).max()); wavfile.write('/tmp/p/mix.wav',SR,(np.stack([w,w],1)*32767).astype('int16'))

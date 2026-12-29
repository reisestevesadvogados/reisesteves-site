import numpy as np, subprocess, re, json
from scipy.io import wavfile
from scipy.signal import butter, sosfilt
SR=48000
sr,x=wavfile.read('/tmp/p/out2/nr48.wav'); x=x.astype(float)/32768; x=np.stack([x,x],1) if x.ndim==1 else x
print('corr LR',np.corrcoef(x[:,0],x[:,1])[0,1], 'rms L/R/mono',[float(np.sqrt((q**2).mean())) for q in (x[:,0],x[:,1],x.mean(1))])
m=x[:,0]
# divisão entre "Cinco mil" e "depois mais dez"
e=np.sqrt(np.convolve(m**2,np.ones(1200)/1200,'same')); a=int(15.85*SR); k=(a+np.argmin(e[a:int(16.4*SR)]))/SR; print('divisão 7/8',k)
F=[(2.30,4.39),(4.77,6.28),(6.48,8.77),(8.99,10.46),(10.66,11.83),(12.06,13.21),(13.46,15.17),(15.51,k),(k,17.10),(17.23,18.0),(18.07,18.90),(19.32,20.34),(20.47,24.48),(24.78,25.52),(25.61,26.45),(26.65,27.85),None,(28.17,29.16),(29.46,30.30),(31.08,32.50),(32.62,34.72),(34.97,35.60),(35.93,37.29),(37.49,38.87),(39.10,41.15),(41.36,42.47),(42.62,43.86),(44.03,46.12),(46.37,48.84),(49.23,51.61),(51.79,54.05)]
# blocos contínuos da gravação e pausa extra entre eles
B=[(2.12,28.0,.30),(28.0,30.50,.40),(31.075,34.85,0),(34.85,54.35,.10)]   # corta "Dois" (30,65-31,07)
out=np.zeros(0); mp=[]
for a,b,p in B:
    s=m[int(a*SR):int(b*SR)].copy(); n=int(.02*SR); r=np.linspace(0,1,n); s[:n]*=r; s[-n:]*=r[::-1]
    out=np.concatenate([out,np.zeros(int(p*SR))]); mp.append((a,b,len(out)/SR)); out=np.concatenate([out,s])
def T(t):
    for a,b,o in mp:
        if a-1e-6<=t<=b+1e-6: return round(o+t-a,3)
    raise ValueError(t)
fim=round(T(54.05)+1.7,2); out=np.concatenate([out,np.zeros(int(fim*SR)+SR-len(out))])[:int(fim*SR)]
wavfile.write('/tmp/p/v1.wav',SR,(out*32767*.8).astype('int16'))
cad='highpass=f=70,equalizer=f=240:t=q:w=1:g=-1.5,equalizer=f=3200:t=q:w=1.3:g=1.5,acompressor=threshold=-18dB:ratio=2:attack=12:release=180:knee=6'
q=subprocess.run(['ffmpeg','-hide_banner','-i','/tmp/p/v1.wav','-af',cad+',ebur128','-f','null','-'],capture_output=True,text=True).stderr; I=float(re.findall(r'I:\s+(-[\d.]+) LUFS',q)[-1]); print('I antes',I)
subprocess.check_call(['ffmpeg','-v','error','-y','-i','/tmp/p/v1.wav','-af',cad+f',volume={-17.3-I:.2f}dB,alimiter=limit=0.8:attack=4:release=60:level=0','-ar','48000','/tmp/p/v2.wav'])
t0=[T(f[0]) if f else None for f in F]; t1=[T(f[1]) if f else None for f in F]; t0[16]=t1[15]+.12; t1[16]=t0[16]
json.dump(dict(t0=t0,t1=t1,fim=fim),open('/tmp/p/tempos.json','w')); print('fim',fim,'\n',list(zip(t0,t1)))
# cama musical macia: acordes lentos, sem chiado nem batida; some antes do ponto alto
N=int(fim*SR); t=np.arange(N)/SR; z=np.zeros(N); CL=t0[17]; SIL=t0[16]
AC=[(110,164.8,220,261.6),(87.3,130.8,174.6,220),(130.8,196,261.6,329.6),(98,146.8,196,246.9)]; D=4.2; k=0; q=0
while q<fim:
    a=int(q*SR); n=min(N-a,int((D+1.6)*SR)); u=np.arange(n)/SR; en=np.clip(u/1.4,0,1)*np.clip((D+1.6-u)/1.6,0,1)
    for f in AC[k%4]: z[a:a+n]+=(np.sin(2*np.pi*f*u)+.35*np.sin(2*np.pi*f*1.003*u)+.12*np.sin(4*np.pi*f*u))*en*.06/ (1+f/300)
    q+=D;k+=1
z*=np.interp(t,[0,1,SIL-.5,SIL,CL+.6,CL+2.5,fim-1.4,fim],[.4,1,1,0,0,1,1,0])
v=wavfile.read('/tmp/p/v2.wav')[1].astype(float)/32768; v=v.mean(1) if v.ndim>1 else v; v=np.pad(v,(0,max(0,N-len(v))))[:N]
env=np.sqrt(np.convolve(v**2,np.ones(4800)/4800,'same')); duck=1-.5*np.clip(env/.08,0,1)
z*=duck*.32; w=v+z; w*=.9/max(.9,np.abs(w).max()); wavfile.write('/tmp/p/mix.wav',SR,(np.stack([w,w],1)*32767).astype('int16'))

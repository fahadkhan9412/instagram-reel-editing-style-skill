#!/usr/bin/env python3
"""audio.py WORK [--edl edl.json] [--music file] [--no-music] : synthesises every SFX from the EDL times,
adds a ducked music bed, cleans the voice, masters to -14 LUFS -> WORK/mix.wav (+ WORK/sfx.wav stem)."""
import argparse,json,os,re,subprocess as sp
import numpy as np,scipy.signal as sg
import scipy.io.wavfile as wf
SR=48000;rng=np.random.default_rng(7)
T=lambda d:np.arange(int(d*SR))/SR
def bp(x,lo,hi,o=2): return sg.sosfilt(sg.butter(o,[lo,hi],'band',fs=SR,output='sos'),x)
def norm(x,g): return x/(np.abs(x).max()+1e-9)*g
def whoosh(d=.55,g=.42):          # ring / camera transition: noise band sweeping up then down
    t=T(d);n=rng.standard_normal(len(t));o=np.zeros_like(t);k=np.sin(np.pi*(t/d)**.7)
    for c in np.geomspace(300,7000,9):
        w=np.exp(-(np.log(c/(350*(16**k)))**2)/.35);o+=bp(n,c*.75,min(c*1.35,20000))*w
    return norm(o*np.sin(np.pi*t/d)**1.5,g)
def flutter(d=.48,g=.11):         # digital pixel chatter, 10-15 kHz, ~52 pulses/s (measured in the reference)
    t=T(d);x=bp(rng.standard_normal(len(t)),9500,15500);x+=.5*sum(np.sin(2*np.pi*f*t) for f in(10200,11900,13600))
    return norm(x*np.exp(-((t*52)%1)*7)*np.minimum(1,(d-t)*9)*np.minimum(1,t*60),g)
def ding(g=.10):                  # glassy sparkle on key words
    t=T(.7);return norm(sum(a*np.sin(2*np.pi*f*t)*np.exp(-t*k) for f,a,k in((2093,1,9),(3136,.7,10),(6272,.5,8),(9400,.35,6),(12900,.2,6)))*np.minimum(1,t*400),g)
def pop(g=.26,f=520):
    t=T(.11);return norm(np.sin(2*np.pi*(f*t+f*.9*(1-np.exp(-t*45))/45))*np.exp(-t*38)*np.minimum(1,t*900),g)
def tick(g=.16):
    t=T(.05);return norm((bp(rng.standard_normal(len(t)),2500,9000)+np.sin(2*np.pi*2600*t))*np.exp(-t*130),g)
def boom(g=.62,d=.9):
    t=T(d);return norm(np.sin(2*np.pi*(46*t+70*(1-np.exp(-t*22))/22))*np.exp(-t*4.5)+.12*bp(rng.standard_normal(len(t)),200,3000)*np.exp(-t*40),g)
def thud(g=.34): return boom(g,.3)
def riser(d=.6,g=.3):
    t=T(d);n=rng.standard_normal(len(t));k=t/d;return norm((bp(n,800,4000)*k**2+bp(n,4000,14000)*k**3+.25*np.sin(2*np.pi*(180*t+500*t**2))*k**2),g)
def sweep(d=.5,g=.24):            # energy ribbon
    t=T(d);k=t/d;return norm((np.sin(2*np.pi*(240*t+900*t**2))*.5+sg.sawtooth(2*np.pi*(120*t+450*t**2))*.12+bp(rng.standard_normal(len(t)),1500,9000)*.35)*np.sin(np.pi*k)**1.2,g)
def click(g=.3): return np.concatenate([tick(g),np.zeros(int(.03*SR)),tick(g*.6)])
def glitch(g=.34):
    x=np.concatenate([np.repeat(rng.standard_normal(int(.022*SR)//k+1),k)[:int(.022*SR)] for k in(3,9,2,14,5,7)]);return norm(x*np.linspace(1,.3,len(x)),g)
def typing(n,d): 
    o=np.zeros(int((d+.1)*SR))
    for i in range(n): s=int(i*d/n*SR);k=tick(.07+.04*rng.random());o[s:s+len(k)]+=k
    return o
def events(E):
    ev=[]
    if E.get('negativeFlash',True): ev+=[(0,'glitch'),(.13,'boom')]
    for r in E.get('rings',[]): ev.append((r['at']-.12,'whoosh'))
    for r in E.get('trans',[]): ev+=[(r['at']-.24,'whooshT')]+([(r['at']-.02,'thud')] if r.get('kind') in('wipe','zoom','spin') else [])
    for r in E.get('ribbons',[]): ev.append((r['at'],'sweep'))
    last=-9
    for i,o in enumerate(sorted([o for o in E.get('text',[]) if o.get('style','hero')=='hero'],key=lambda o:o.get('at',(o.get('words')or[[0,0]])[0][1]))):
        a=o.get('at',(o.get('words')or[[0,0]])[0][1]);ev.append((a-.04,'thud'))
        if a-last>.9: ev+=[(a-.02,'flutter')]+([(a+.16,'ding')] if i%2==0 else []);last=a
    for k in('images','pills','badges'):
        for j,o in enumerate(E.get(k,[])): ev.append((o['at']+.03,'pop' if j%2 else 'pop2'))
    for o in E.get('phones',[]): ev+=[(o['at']-.1,'whoosh')]+([] if o.get('src') else [(o['at']+.12,('typing',len(o.get('query','your business')),.6)),(o['at']+1.2,'pop')])
    for s in E.get('shots',[]):
        if s.get('exit'): ev.append((s['to']-.3,'whoosh'))
        for c in s.get('cam',[])[1:]: ev.append((c['t']-.03,'whooshS'))
    c=E.get('card')
    if c:
        n=len(c['items']);i0,st=c.get('itemsAt',.72),c.get('step',.16);e=c['at']+i0+n*st
        ev+=[(c['at']-.72,'riser'),(c['at']-.12,'boom'),(c['at']+.02,'whoosh'),(c['at']+.3,'pop')]+[(c['at']+i0+i*st,'tick') for i in range(n)]
        if c.get('price') is not None: ev+=[(e+.05,('typing',16,.62)),(e+.72,'ding'),(e+.72,'thud')]
        if c.get('cta'): ev.append((e+.72,'click'))
        if c.get('contact'): ev.append((e+.95,'whooshS'))
    return ev+[(x['at'],x['name']) for x in E.get('sfx',[])]
def bed(d,bpm,drop):               # neutral synth bed; replace with a licensed track through --music
    b=60/bpm;t=T(d);o=np.zeros_like(t);ch=[(45,57,60,64),(41,53,57,60),(48,55,60,64),(43,55,59,62)];hz=lambda m:440*2**((m-69)/12)
    def add(s,x):
        i=int(s*SR)
        if 0<=i<len(o): x=x[:len(o)-i];o[i:i+len(x)]+=x
    q=int(d/b)+1
    for i in range(q):
        s=i*b;c=ch[(i//4)%4];full=s>=drop-.05
        if i%4==0:
            u=T(4*b);add(s,sum(np.sin(2*np.pi*hz(m)*u+m)+.3*np.sin(4*np.pi*hz(m)*u) for m in c[1:])*.045*np.minimum(1,u*5)*np.minimum(1,(4*b-u)*5))
        add(s,boom(.42 if full else .30,.28))
        if i%2: add(s,norm(bp(rng.standard_normal(int(.14*SR)),900,8000)*np.exp(-T(.14)*32),.13))
        for h in(0,.5): add(s+h*b,norm(bp(rng.standard_normal(int(.05*SR)),7000,15000)*np.exp(-T(.05)*90),.05))
        u=T(b*.46)
        for h in(0,.75)if i%2==0 else(.5,): add(s+h*b,np.tanh(2*np.sin(2*np.pi*hz(c[0]-12)*u))*np.exp(-u*5)*(.17 if full else .11))
        add(s+.25*b,np.sin(2*np.pi*hz(c[1+i%3]+12)*u)*np.exp(-u*11)*.05)
    return o
def main():
    p=argparse.ArgumentParser();p.add_argument('work');p.add_argument('--edl',default='edl.json');p.add_argument('--music');p.add_argument('--music-lufs',type=float,default=-20);p.add_argument('--duck',type=float,default=.68);p.add_argument('--no-music',action='store_true');p.add_argument('--bpm',type=float,default=94);a=p.parse_args()
    E=json.load(open(f'{a.work}/{a.edl}'));d=E['duration'];n=int(d*SR);sfx=np.zeros((n,2))
    lib=dict(whoosh=whoosh,whooshS=lambda:whoosh(.4,.2),whooshT=lambda:whoosh(.5,.36),flutter=flutter,ding=ding,pop=pop,pop2=lambda:pop(.24,640),tick=tick,boom=boom,thud=thud,riser=riser,sweep=sweep,click=click,glitch=glitch)
    log=[]
    for i,(t,k) in enumerate(sorted(events(E),key=lambda e:e[0])):
        x=typing(*k[1:]) if isinstance(k,tuple) else lib[k]();s=max(0,int(t*SR));x=x[:max(0,n-s)]
        name=k[0] if isinstance(k,tuple) else k;pan=0 if name in('boom','thud','tick','click','riser') else .25*(-1)**i
        sfx[s:s+len(x)]+=np.stack([x*(1-pan),x*(1+pan)],1);log.append(f'{t:.2f} {name}')
    print(' | '.join(log))
    v=f'{a.work}/voice.wav';vx=np.zeros(n)
    if os.path.exists(v):
        b=sp.run(['ffmpeg','-v','error','-i',v,'-af','highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=6:release=120,equalizer=f=3500:t=q:w=1.2:g=2.5,loudnorm=I=-16:TP=-2','-ac','1','-ar',str(SR),'-f','f32le','-'],check=True,capture_output=True).stdout
        x=np.frombuffer(b,np.float32)[:n];vx[:len(x)]=x
    m=np.zeros((n,2))
    if a.music:
        b=sp.run(['ffmpeg','-v','error','-stream_loop','-1','-i',a.music,'-t',str(d),'-af',f'loudnorm=I={a.music_lufs}:TP=-2:LRA=20,equalizer=f=2200:t=q:w=.8:g=-4','-ac','2','-ar',str(SR),'-f','f32le','-'],check=True,capture_output=True).stdout;x=np.frombuffer(b,np.float32).reshape(-1,2)[:n];m[:len(x)]=x
    elif not a.no_music: m=np.repeat((bed(d,a.bpm,(E.get('card')or{}).get('at',1e9))*.8)[:,None],2,1)
    env=sg.sosfiltfilt(sg.butter(1,1.6,fs=SR,output='sos'),np.abs(vx));duck=1-a.duck*np.clip(env/.05,0,1)
    m*=duck[:,None];fade=np.minimum(1,(d-np.arange(n)/SR)/.35)[:,None]
    mix=(vx[:,None]+sfx*.85+m)*fade;pk=np.abs(mix).max()
    wf.write(f'{a.work}/sfx.wav',SR,(np.clip(sfx,-1,1)*32767).astype(np.int16));wf.write(f'{a.work}/premix.wav',SR,(mix/max(1,pk)*32000).astype(np.int16))
    r=sp.run(['ffmpeg','-hide_banner','-i',f'{a.work}/premix.wav','-af','loudnorm=I=-14:TP=-1.5:LRA=7:print_format=json','-f','null','-'],capture_output=True,text=True).stderr
    j=json.loads(r[r.rindex('{'):r.rindex('}')+1])
    g=min(-14-float(j['input_i']),12)
    sp.run(['ffmpeg','-v','error','-y','-i',f'{a.work}/premix.wav','-af',f'volume={g}dB,alimiter=limit=0.84:level=false','-ar','48000',f'{a.work}/mix.wav'],check=True);print('gain',round(g,1),'dB ->',f'{a.work}/mix.wav')
if __name__=='__main__': main()

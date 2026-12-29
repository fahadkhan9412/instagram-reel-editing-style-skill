"""Original travel-pop track (D major, ~122 bpm) whose beats are pinned to the cuts of the reel."""
import mido,random,numpy as np,subprocess as sp
random.seed(4)
A=[(0,.11),(6,3.1),(11,5.55),(34,16.933),(42,20.9),(55,27.3),(68,33.7),(72,35.7),(82,40.5),(86,42.5),(93,45.95),(103,50.88)]
bt=lambda b:float(np.interp(b,*zip(*A)))
EV=[]   # time,channel,note,vel,dur
def n(ch,b,p,v,d): 
    t=bt(b)+random.uniform(-.004,.004);EV.append((max(0,t),ch,p,int(max(1,min(127,v+random.randint(-5,5)))),max(.05,bt(b+d)-bt(b))))
KAL,GTR,BASS,PAD,PNO,BELL,VOX=0,1,2,3,4,5,6;PROG={KAL:108,GTR:25,BASS:33,PAD:89,PNO:0,BELL:9,VOX:48}
PAN={KAL:80,GTR:40,BASS:64,PAD:64,PNO:58,BELL:88,VOX:64};VOL={KAL:112,GTR:92,BASS:104,PAD:74,PNO:92,BELL:60,VOX:70}
CH=[(50,(62,66,69,74)),(45,(61,64,69,73)),(47,(62,66,71,74)),(43,(62,67,71,74))]   # D A Bm G
def bars(a,b):
    o=[]
    while a<b-1e-6: o.append((a,min(4,b-a)));a+=4
    return o
def sec(a,b,parts,c0=0,lv=1):
    for i,(s,L) in enumerate(bars(a,b)):
        r,c=CH[(i+c0)%4]
        if 'pad' in parts:
            for p in c[:3]: n(PAD,s,p,62*lv,L)
        if 'str' in parts:
            for p in c[1:]: n(VOX,s,p,66*lv,L)
        if 'pno' in parts:
            for p in (r,)+c[:3]: n(PNO,s,p,74*lv,L)
        if 'kal' in parts:
            for h,k in zip((0,.75,1.5,2,2.75,3.5),(0,2,1,3,2,1)):
                if h<L: n(KAL,s+h,c[k]+12*(k==0 and i%2),(92 if h in(0,2) else 76)*lv,.7)
        if 'gtr' in parts:
            for h in (.5,1.5,2.5,3.5):
                if h<L:
                    for j,p in enumerate(c[:3]): n(GTR,s+h+j*.012,p,70*lv,.32)
        if 'bass' in parts:
            for h,d in ((0,.7),(.75,.6),(1.5,.45),(2.5,.45),(3,.8)):
                if h<L: n(BASS,s+h,r-12 if r>45 else r,(100 if h==0 else 86)*lv,d)
        if 'bassL' in parts: n(BASS,s,r-12 if r>45 else r,84*lv,L*.9)
        for h in range(int(L)):
            if 'kick' in parts: n(9,s+h,36,104*lv,.2)
            if 'clap' in parts and h%2: n(9,s+h,39,84*lv,.2);n(9,s+h,38,46*lv,.2)
            if 'hat' in parts: n(9,s+h+.5,46 if h%4==3 else 42,58*lv,.2)
            if 'shk' in parts:
                for q in(0,.25,.5,.75): n(9,s+h+q,70,(62 if q==.5 else 40)*lv,.1)
def fill(b,L,k=38):   # rising snare/clap roll into a section
    x=0
    while x<L-1e-6: n(9,b+x,k,38+62*x/L,.1);x+=.5 if x<L/2 else .25
def mel(b,notes,v=88,ch=BELL):
    for h,p,d in notes: n(ch,b+h,p,v,d);n(KAL,b+h,p,v-6,d)
HOOK=[(0,78,.7),(.75,81,.7),(1.5,83,.5),(2,81,1),(3,78,.5),(3.5,76,.5),(4,76,.7),(4.75,78,.7),(5.5,73,.5),(6,76,1.5)]
sec(0,11,['pad','kal']);fill(10,1,39);n(9,0,49,52,1)
sec(11,24,['pad','kal','gtr','bass','kick','shk']);sec(24,34,['pad','kal','bassL','shk','hat'],3,.92);fill(32,2)
sec(34,42,['pno','str','pad'],2);n(9,34,49,80,1)                       # khwab: breathes
sec(42,50,['pno','str','kal','bassL','shk','kick'],0);sec(50,54,['str','kal','shk','kick'],3);fill(50,4)   # one-beat stop, then the drop
FULL=['pad','kal','gtr','bass','kick','clap','hat','shk']
sec(55,68,FULL);n(9,55,49,104,1);n(9,55,57,70,1)
sec(68,72,['pno','str','pad'],2)
sec(72,82,FULL,0,.96);n(9,72,49,84,1);sec(82,86,['str','kal','kick','shk'],3);fill(82,3.75);n(9,82,49,70,1)
sec(86,93,FULL+['str']);n(9,86,49,100,1);fill(91.5,1.5)
sec(93,101,FULL+['str']);n(9,93,49,108,1);n(9,93,57,80,1);mel(93,HOOK)
for p in(38,50,62,66,69,74): n(PNO,101,p,92,2);n(VOX,101,p if p>50 else 62,66,2)
n(KAL,101,86,88,2);n(BELL,101,86,84,2);n(9,101,49,86,1);n(9,101,36,100,.3)
# two stems: drums/bass (untouched) and harmony (pumped by the kick)
def render(name,keep):
    m=mido.MidiFile(ticks_per_beat=1000);tr=mido.MidiTrack();m.tracks.append(tr);tr.append(mido.MetaMessage('set_tempo',tempo=1000000))
    for c,p in PROG.items(): tr+= [mido.Message('program_change',channel=c,program=p),mido.Message('control_change',channel=c,control=10,value=PAN[c]),mido.Message('control_change',channel=c,control=7,value=VOL[c]),mido.Message('control_change',channel=c,control=91,value=55 if c!=BASS else 5)]
    tr.append(mido.Message('control_change',channel=9,control=91,value=25))
    L=[]
    for t,c,p,v,d in EV:
        if keep(c): L+=[(t,1,mido.Message('note_on',channel=c,note=p,velocity=v)),(t+d,0,mido.Message('note_off',channel=c,note=p))]
    pt=0
    for t,_,msg in sorted(L,key=lambda x:(x[0],x[1])): k=int(t*1000);msg.time=k-pt;pt=k;tr.append(msg)
    m.save(name+'.mid');sp.run(['fluidsynth','-ni','-g','.5','-r','48000','-F',name+'.wav','/usr/share/sounds/sf2/FluidR3_GM.sf2',name+'.mid'],check=True,capture_output=True)
render('rhy',lambda c:c in(9,BASS));render('har',lambda c:c not in(9,BASS))
import scipy.io.wavfile as wf,scipy.signal as sg
SR=48000;N=int(50.6*SR)
def ld(f): x=wf.read(f)[1].astype(float)/32768;o=np.zeros((N,2));x=x[:N];o[:len(x)]=x;return o
r,h=ld('rhy.wav'),ld('har.wav');pump=np.ones(N)
for t,c,p,v,d in EV:
    if c==9 and p==36:
        i=int(t*SR);u=np.arange(min(N-i,int(.42*SR)))/SR;
        if len(u)>0: pump[i:i+len(u)]=np.minimum(pump[i:i+len(u)],1-.5*np.exp(-u*9))
lo=sg.butter(2,130,'high',fs=SR,output='sos');h=sg.sosfilt(lo,h,axis=0)
def nz(a,b):   # noise riser into beat b
    i,j=int(bt(a)*SR),int(bt(b)*SR);k=np.linspace(0,1,j-i);x=np.random.default_rng(3).standard_normal((j-i,2));h[i:j]+=sg.sosfilt(sg.butter(2,[1500,11000],'band',fs=SR,output='sos'),x,axis=0)*(k**2.5)[:,None]*.05
nz(50,55);nz(82,86);nz(32,34)
m=r*1.0+h*pump[:,None]*1.15;m=np.tanh(m/np.percentile(np.abs(m),99.9)*1.1)*.8
m[:int(.02*SR)]*=np.linspace(0,1,int(.02*SR))[:,None]
wf.write('track.wav',SR,(m*32767).astype(np.int16))

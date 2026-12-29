#!/usr/bin/env python3
"""prep.py cut|asr|matte - turn raw footage into the inputs the renderer needs.
 cut   RAW WORK [--keep "0.4-3.2,4.0-9.1" | --tight]   -> WORK/tight.mp4 (30fps), WORK/voice.wav
 asr   WORK [--lang en|ur|ar|hi|...]                    -> WORK/words.json
 matte WORK [--mode rvm|isnet|chroma] [--from s --to s] -> WORK/person/%05d.webp + WORK/person.json
 clip  SRC WORK NAME [--start s --dur s --speed x]        -> WORK/NAME/%04d.jpg (b-roll for images[].clip)
"""
import argparse,json,os,subprocess as sp,sys
import numpy as np
M=os.environ.get('RKR_MODELS',os.path.expanduser('~/.cache/red-kinetic-reel'))
FPS=30
def sh(*a): sp.run(['ffmpeg','-v','error','-y',*a],check=True)
def wav(path,sr=16000):
    b=sp.run(['ffmpeg','-v','error','-i',path,'-ac','1','-ar',str(sr),'-f','f32le','-'],check=True,capture_output=True).stdout
    return np.frombuffer(b,np.float32)
def vad(x):
    import sherpa_onnx as so
    c=so.VadModelConfig();c.silero_vad.model=f'{M}/silero_vad.onnx';c.silero_vad.min_silence_duration=.25;c.silero_vad.max_speech_duration=25;c.sample_rate=16000
    v=so.VoiceActivityDetector(c,buffer_size_in_seconds=600);out=[]
    def drain():
        while not v.empty(): out.append((v.front.start/16000,len(v.front.samples)/16000)); v.pop()
    for i in range(0,len(x)-511,512): v.accept_waveform(x[i:i+512]);drain()
    v.flush();drain();return [(s,s+d) for s,d in out]
def cut(a):
    os.makedirs(a.work,exist_ok=True)
    if a.keep: keep=[tuple(map(float,k.split('-'))) for k in a.keep.split(',')]
    elif a.tight:
        x=wav(a.raw);keep=[]
        for s,e in vad(x):
            s,e=max(0,s-.10),min(len(x)/16000,e+.14)
            if keep and s-keep[-1][1]<.12: keep[-1]=(keep[-1][0],e)
            else: keep.append((s,e))
        if not keep: sys.exit('No speech found; pass --keep instead')
    else: keep=None
    vf=f'fps={FPS},setsar=1'
    if keep:
        g=''.join(f'[0:v]trim={s}:{e},setpts=PTS-STARTPTS[v{i}];[0:a]atrim={s}:{e},asetpts=PTS-STARTPTS,afade=t=in:d=0.008,areverse,afade=t=in:d=0.008,areverse[a{i}];' for i,(s,e) in enumerate(keep))
        g+=''.join(f'[v{i}][a{i}]' for i in range(len(keep)))+f'concat=n={len(keep)}:v=1:a=1[vv][a];[vv]{vf}[v]'
    else: g=f'[0:v]{vf}[v];[0:a]anull[a]'
    sh('-i',a.raw,'-filter_complex',g,'-map','[v]','-map','[a]','-c:v','libx264','-crf','14','-preset','veryfast','-pix_fmt','yuv420p','-c:a','aac','-b:a','256k',f'{a.work}/tight.mp4')
    sh('-i',f'{a.work}/tight.mp4','-ac','1','-ar','48000',f'{a.work}/voice.wav')
    json.dump(keep,open(f'{a.work}/cuts.json','w'));print('kept',keep)
def asr(a):
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
    from whisper_align import Whisper
    x=wav(f'{a.work}/voice.wav');w=Whisper(M);W=[];lang=a.lang
    seg=vad(x);ch=[]                      # merge speech into <=25s chunks: more context, better words
    for s,e in seg:
        if ch and e-ch[-1][0]<25: ch[-1][1]=e
        else: ch.append([s,e])
    for s,e in ch:
        o=max(0,s-.2);lang,r=w.words(x[int(o*16000):int((e+.2)*16000)],lang)
        W+=[dict(t=t,start=round(o+p,3),end=round(o+q,3)) for t,p,q in r]
    json.dump(W,open(f'{a.work}/words.json','w'),ensure_ascii=False,indent=0)
    print('lang',lang);print(' '.join(f"{w['t']}@{w['start']:.2f}" for w in W))
def clip(a):
    d=f'{a.work}/{a.name}';os.makedirs(d,exist_ok=True)
    sh('-ss',str(a.start),'-t',str(a.dur),'-i',a.src,'-an','-vf',f'setpts=PTS/{a.speed},fps={FPS},scale={a.width}:-2','-q:v','3',f'{d}/%04d.jpg')
    print(a.name,'frames',len(os.listdir(d)))
def matte(a):
    import cv2,onnxruntime as ort
    from PIL import Image
    from concurrent.futures import ThreadPoolExecutor
    d=f'{a.work}/person';os.makedirs(d,exist_ok=True)
    c=cv2.VideoCapture(f'{a.work}/tight.mp4');W,H=int(c.get(3)),int(c.get(4));N=int(c.get(7))
    o=ort.SessionOptions();o.intra_op_num_threads=os.cpu_count()
    if a.mode!='chroma': s=ort.InferenceSession(f'{M}/{a.mode}.onnx',o)
    ds=np.array([min(1,512/max(W,H))],np.float32);r=[np.zeros((1,1,1,1),np.float32)]*4
    f0,f1=int(a.start*FPS),min(N,int(a.to*FPS));B={};ex=ThreadPoolExecutor(3);jobs=[];prev=None
    n=0
    while True:
        ok,f=c.read()
        if not ok or n>=f1: break
        if n>=f0:
            rgb=f[:,:,::-1]
            if a.mode=='rvm':
                fg,al,*r=s.run(None,dict(src=rgb.transpose(2,0,1)[None].astype(np.float32)/255,r1i=r[0],r2i=r[1],r3i=r[2],r4i=r[3],downsample_ratio=ds))
                al=al[0,0];rgb=(fg[0].transpose(1,2,0)*255).astype(np.uint8)
            elif a.mode=='isnet':
                i=cv2.resize(rgb,(1024,1024)).astype(np.float32)/255-.5
                q=s.run(None,{s.get_inputs()[0].name:i.transpose(2,0,1)[None]})[0][0,0]
                q=(q-q.min())/(q.max()-q.min()+1e-6);al=cv2.resize(q,(W,H))
                if prev is not None and abs(al-prev).mean()<.05: al=.7*al+.3*prev
                prev=al
            else:
                y=rgb.astype(np.float32);k=y[:,:,1]-np.maximum(y[:,:,0],y[:,:,2])
                ref=max(np.percentile(k,85),20);al=np.clip(1-(k/ref-.12)/.5,0,1)
                y[:,:,1]=np.minimum(y[:,:,1],np.maximum(y[:,:,0],y[:,:,2]));rgb=y.astype(np.uint8)
            al=np.clip((al-.04)/.92,0,1)
            q=cv2.dilate(cv2.resize((al>.15).astype(np.uint8),None,fx=.25,fy=.25,interpolation=0),np.ones((5,5),np.uint8))
            k,lb,st,_=cv2.connectedComponentsWithStats(q)      # keep the main subject, drop stray blobs
            if k>2: al=al*cv2.resize((lb==1+np.argmax(st[1:,4])).astype(np.float32),(W,H))
            m=(al>.5).astype(np.uint8);k,_,st,_=cv2.connectedComponentsWithStats(cv2.resize(m,None,fx=.25,fy=.25,interpolation=0))
            if k>1:
                b=st[1+np.argmax(st[1:,4])]
                if b[4]>.005*W*H/16: B[n]=[int(v)*4 for v in b[:4]]
            im=np.dstack([rgb,(al*255).astype(np.uint8)])
            jobs.append(ex.submit(lambda im,n:Image.fromarray(im).save(f'{d}/{n:05d}.webp',quality=90,method=0),im,n))
            if len(jobs)>40: jobs.pop(0).result()
        n+=1
    [j.result() for j in jobs]
    p=f'{a.work}/person.json';old=json.load(open(p))['boxes'] if os.path.exists(p) else {}
    old.update({str(k):v for k,v in B.items()});json.dump(dict(w=W,h=H,frames=N,boxes=old),open(p,'w'))
    if B:
        z=np.array(list(B.values()));md=np.median(z,0).astype(int).tolist()
        print('frames',len(B),'median bbox x,y,w,h',md,'of',W,H,'cropped_bottom',md[1]+md[3]>H*.985)
    else: print('WARNING: no subject found')
p=argparse.ArgumentParser();q=p.add_subparsers(dest='c',required=True)
x=q.add_parser('cut');x.add_argument('raw');x.add_argument('work');x.add_argument('--keep');x.add_argument('--tight',action='store_true')
x=q.add_parser('asr');x.add_argument('work');x.add_argument('--lang',default='')
x=q.add_parser('matte');x.add_argument('work');x.add_argument('--mode',default='rvm',choices=['rvm','isnet','chroma']);x.add_argument('--from',dest='start',type=float,default=0);x.add_argument('--to',type=float,default=1e6)
x=q.add_parser('clip');x.add_argument('src');x.add_argument('work');x.add_argument('name');x.add_argument('--start',type=float,default=0);x.add_argument('--dur',type=float,default=4);x.add_argument('--speed',type=float,default=1);x.add_argument('--width',type=int,default=960)
a=p.parse_args();globals()[a.c](a)

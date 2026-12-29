"""Whisper small (sherpa-onnx int8 files) greedy decode + cross-attention DTW word timing. Any Whisper language."""
import os,base64
import numpy as np
HEADS=[(5,3),(5,9),(8,0),(8,4),(8,7),(8,8),(9,0),(9,7),(9,9),(10,5)]   # whisper-small alignment heads
def mel(x):
    n=480000;x=np.pad(x[:n],(0,max(0,n-len(x))))
    p=np.pad(x,200,mode='reflect');w=np.hanning(401)[:-1]
    fr=np.lib.stride_tricks.sliding_window_view(p,400)[::160][:3000]*w
    P=np.abs(np.fft.rfft(fr,axis=1)).T**2
    f=np.linspace(0,8000,201);h2m=lambda h:np.where(h<1000,h*3/200,15+np.log(np.maximum(h,1e-9)/1000)*27/np.log(6.4))
    m2h=lambda m:np.where(m<15,m*200/3,1000*np.exp(np.log(6.4)/27*(m-15)))
    c=m2h(np.linspace(h2m(np.array(0.)),h2m(np.array(8000.)),82))
    B=np.maximum(0,np.minimum((f[None]-c[:-2,None])/(c[1:-1]-c[:-2])[:,None],(c[2:,None]-f[None])/(c[2:]-c[1:-1])[:,None]))*(2/(c[2:]-c[:-2]))[:,None]
    L=np.log10(np.maximum(B@P,1e-10));L=np.maximum(L,L.max()-8);return ((L+4)/4).astype(np.float32)[None]
class Whisper:
    def __init__(s,M,threads=None):
        import onnx,onnxruntime as ort
        d=f'{M}/small-decoder.attn.onnx'
        if not os.path.exists(d):        # expose the cross-attention softmaxes (odd-numbered nodes)
            m=onnx.load(f'{M}/small-decoder.int8.onnx')
            names=[n.output[0] for n in m.graph.node if n.op_type=='Softmax'][1::2]
            for n in names: m.graph.output.append(onnx.helper.make_tensor_value_info(n,1,None))
            onnx.save(m,d)
        o=ort.SessionOptions();o.intra_op_num_threads=threads or os.cpu_count()
        s.e=ort.InferenceSession(f'{M}/small-encoder.int8.onnx',o);s.d=ort.InferenceSession(d,o)
        md=s.e.get_modelmeta().custom_metadata_map
        s.langs=dict(zip(md['all_language_codes'].split(','),map(int,md['all_language_tokens'].split(','))))
        s.bad=[int(v) for v in md['non_speech_tokens'].split(',')]
        s.tok={int(l.split()[1]):base64.b64decode(l.split()[0]) for l in open(f'{M}/small-tokens.txt') if len(l.split())==2}
    def run(s,ids,ck,cv,k,v,off,names):
        return s.d.run(names,dict(tokens=np.array([ids],np.int64),in_n_layer_self_k_cache=k,in_n_layer_self_v_cache=v,n_layer_cross_k=ck,n_layer_cross_v=cv,offset=np.array([off],np.int64)))
    def words(s,x,lang=''):
        """x: <=30s of 16k mono. returns (lang,[(word,start,end)])"""
        ck,cv=s.e.run(None,{'mel':mel(x)});z=lambda:np.zeros((12,1,448,768),np.float32)
        N=[o.name for o in s.d.get_outputs()];base=N[:3];att=N[3:]
        if not lang:
            lg=s.run([50258],ck,cv,z(),z(),0,base)[0][0,-1];lang=max(s.langs,key=lambda c:lg[s.langs[c]])
        pre=[50258,s.langs[lang],50359,50363];ids=[];cur=pre;off=0;k,v=z(),z()
        while len(ids)<200:
            lg,k,v=s.run(cur,ck,cv,k,v,off,base);off+=len(cur);l=lg[0,-1].copy();l[s.bad]=-1e9;l[50258:]=-1e9
            if not ids: l[[220,50257]]=-1e9
            t=int(l.argmax())
            if t==50257 or (len(ids)>12 and ids[-4:]==ids[-8:-4]==ids[-12:-8]): break
            ids.append(t);cur=[t]
        if not ids: return lang,[]
        A=s.run(pre+ids+[50257],ck,cv,z(),z(),0,att)
        nf=max(2,min(1500,int(len(x)/320)))
        W=np.stack([A[l].reshape(12,-1,A[l].shape[-1])[h][:,:nf] for l,h in HEADS])
        from scipy.ndimage import median_filter
        W=median_filter(W,(1,1,7));W=(W-W.mean(1,keepdims=True))/(W.std(1,keepdims=True)+1e-8);C=-W.mean(0)[len(pre)-1:-1]
        n,T=C.shape;D=np.full((n+1,T+1),np.inf);D[0,0]=0;tr=np.zeros((n+1,T+1),int)
        for j in range(1,T+1):
            for i in range(1,n+1):
                o=(D[i-1,j-1],D[i-1,j],D[i,j-1]);b=int(np.argmin(o));D[i,j]=C[i-1,j-1]+o[b];tr[i,j]=b
        i,j=n,T;st=[0]*(n+1)
        while i>0 and j>0:
            st[i-1]=j-1;b=tr[i,j]
            if b==0:i-=1;j-=1
            elif b==1:i-=1
            else:j-=1
        # row r predicts token r: st[r] is where ids[r] starts
        st[n]=nf;out=[]
        for q,t in enumerate(ids):
            b=s.tok.get(t,b'')
            if b.startswith(b' ') or not out: out.append([b,st[q]*.02,0])
            else: out[-1][0]+=b
            out[-1][2]=st[q+1]*.02 if q+1<n else nf*.02
        return lang,[(b.decode('utf8','ignore').strip(),a,e) for b,a,e in out if b.strip()]

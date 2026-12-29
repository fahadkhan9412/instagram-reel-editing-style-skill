import json,sys,subprocess as sp,os
from concurrent.futures import ThreadPoolExecutor
R=json.load(open('r2.json'));CR='vid/credits.json';C=json.load(open(CR)) if os.path.exists(CR) else {}
def g(a):
    n,k,q=a.split('=');x=[v for v in R[k] if q in v['t']][0];u=x['url'].split('?')[0];f=u.split('/')[-1]
    T=u.replace('/commons/','/commons/transcoded/');c=[T+f'/{f}.{q}.webm' for q in('720p.vp9','480p.vp9')]
    for v in c:
        r=sp.run(['curl','-fsSL','-m','45','-A','reel-asset-fetch/1.0','-o',f'vid/{n}',v],capture_output=True,text=True)
        if r.returncode==0: C[n]={z:x[z] for z in('t','lic','by','page')};return n,x['mb'],os.path.getsize(f'vid/{n}')
    return n,x['mb'],r.stderr[-150:]
with ThreadPoolExecutor(2) as ex:
    for r in ex.map(g,sys.argv[1:]): print(r,flush=True);json.dump(C,open(CR,'w'),ensure_ascii=False,indent=1)
json.dump(C,open(CR,'w'),ensure_ascii=False,indent=1)

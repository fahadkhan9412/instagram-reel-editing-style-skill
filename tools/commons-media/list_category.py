import json,re,time,urllib.request,urllib.parse,urllib.error,sys,os
from concurrent.futures import ThreadPoolExecutor
F=sys.argv[2];C=json.load(open(sys.argv[1]));t0=time.time()
def get(c,vid):
    p=dict(action='query',format='json',generator='categorymembers',gcmtitle='Category:'+c,gcmtype='file',gcmlimit=200 if not vid else 100,prop='imageinfo',iiprop='url|size|extmetadata',iiextmetadatafilter='LicenseShortName|Artist',iiurlwidth=1280)
    r=urllib.request.Request('https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(p),headers={'User-Agent':'reel-asset-fetch/1.0'})
    for i in range(6):
        try: d=json.load(urllib.request.urlopen(r,timeout=25));break
        except urllib.error.HTTPError as e: time.sleep(min(40,int(e.headers.get('Retry-After') or 5)))
        except Exception as e: time.sleep(3)
    else: return c,None
    o=[]
    for g in d.get('query',{}).get('pages',{}).values():
        if 'imageinfo' not in g: continue
        i=g['imageinfo'][0];m=i.get('extmetadata',{});l=m.get('LicenseShortName',{}).get('value') or ''
        isv=bool(re.search(r'\.(webm|ogv|mpg|mpeg)$',g['title'],re.I))
        if isv!=vid or not re.match(r'(CC0|Public domain|PD|CC BY \d)',l) or i['width']*i['height']<6e5: continue
        o.append(dict(t=g['title'],lic=l,by=re.sub('<[^>]+>','',m.get('Artist',{}).get('value',''))[:70].strip(),w=i['width'],h=i['height'],dur=i.get('duration'),mb=round(i['size']/1e6),url=i['url'],th=i.get('thumburl'),page=i['descriptionurl']))
    return c,o
R=json.load(open(F)) if os.path.exists(F) else {}
def run(k):
    for c in C[k]:
        if c in R or time.time()-t0> 900: continue
        R[c]=get(c,k.endswith('v'))[1]; json.dump({k:v for k,v in R.items() if v is not None},open(F,'w'));time.sleep(1.5)
with ThreadPoolExecutor(1) as ex: list(ex.map(run,C))
json.dump({k:v for k,v in R.items() if v is not None},open(F,'w'))
for k in C:
    for c in C[k]:
        v=R.get(c);print(f'## {k} / {c}:',None if v is None else len(v))
        if k.endswith('v'):
            for n,x in enumerate((v or [])[:14]): print('  ',n,x['t'][5:80],x['lic'],x['w'],x['h'],x['dur'] and round(x['dur']),x['mb'])

import json,sys,urllib.request,time,re
R=json.load(open('r2.json'));old=json.load(open('r.json')) if __import__('os').path.exists('r.json') else {}
R['kyoto']=old.get('kyoto',[]);C=json.load(open('med/credits.json')) if __import__('os').path.exists('med/credits.json') else {}
for a in sys.argv[1:]:
    n,k,i=a.split('=');x=R[k][int(i)];u=x['th'] or x['url']
    for t in range(4):
        try:
            b=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'reel-asset-fetch/1.0'}),timeout=40).read();open(f'med/{n}.jpg','wb').write(b);C[n]={q:x[q] for q in('t','lic','by','page')};print(n,len(b));break
        except Exception as e: print(n,e);time.sleep(4)
    time.sleep(.5)
json.dump(C,open('med/credits.json','w'),ensure_ascii=False,indent=1)

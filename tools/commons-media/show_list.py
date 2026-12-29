import json
R=json.load(open('r2.json'))
for k,v in R.items():
    if v and isinstance(v[0],dict):
        print('##',k,len(v))
        for n,x in enumerate(v[:26]): print(n,x['t'][5:62],x['lic'],x['w'],x['h'],x['dur'] and round(x['dur']) or '')
print(len(R),list(R)[-3:])

// node render.mjs WORK [--edl edl.json] [--stills 0.5,1.2] [--out final.mp4] [--procs N]
import http from 'node:http';import fs from 'node:fs';import path from 'node:path';import os from 'node:os';import {createRequire} from 'node:module';import {spawnSync,spawn} from 'node:child_process';
const req=createRequire(import.meta.url);let pw;try{pw=req('playwright')}catch{pw=req(path.join(spawnSync('npm',['root','-g']).stdout.toString().trim(),'playwright'))}
const a=process.argv.slice(2),work=path.resolve(a[0]),opt=(k,d)=>{const i=a.indexOf('--'+k);return i<0?d:a[i+1]};
const here=path.dirname(new URL(import.meta.url).pathname),skill=path.dirname(here),edl=opt('edl','edl.json'),E=JSON.parse(fs.readFileSync(path.join(work,edl)));
const N=Math.round(E.duration*30),stills=opt('stills'),fr=path.join(work,stills?'stills':'frames');fs.mkdirSync(fr,{recursive:true});
if(!stills)for(const f of fs.readdirSync(fr))if(/^\d{5}\.jpg$/.test(f))fs.unlinkSync(path.join(fr,f));
const srv=http.createServer((q,r)=>{const u=decodeURIComponent(q.url.split('?')[0]);
  if(q.method=='PUT'){const c=[];q.on('data',d=>c.push(d)).on('end',()=>{fs.writeFileSync(path.join(fr,u.split('/').pop().padStart(5,'0')+'.jpg'),Buffer.concat(c));r.end()});return}
  const root=u.startsWith('/work/')?work:skill,f=path.resolve(root,u.replace(/^\/(work|skill)\//,''));if(!f.startsWith(root+path.sep)||!fs.existsSync(f)){r.statusCode=404;return r.end()}
  r.setHeader('content-type',{'.html':'text/html','.svg':'image/svg+xml'}[path.extname(f)]||'application/octet-stream');fs.createReadStream(f).pipe(r)}).listen(0,'127.0.0.1');
await new Promise(r=>srv.once('listening',r));const url=`http://127.0.0.1:${srv.address().port}/skill/scripts/engine.html?edl=${edl}`;
const page=async()=>{const b=await pw.chromium.launch();const p=await b.newPage();p.on('pageerror',e=>console.error('PAGE',e.message));await p.goto(url);await p.waitForFunction(()=>document.title=='ready'||document.title.startsWith('ERR'));const t=await p.title();if(t!='ready')throw Error(t);return[b,p]};
const t0=Date.now();
if(stills){const[b,p]=await page();for(const s of stills.split(',')){const n=Math.round(s*30);await p.evaluate(n=>grab(n,.92),n);}await b.close();console.log('stills in',fr)}
else{const k=+opt('procs',Math.max(1,Math.min(6,os.cpus().length)));await Promise.all([...Array(k)].map(async(_,i)=>{const[b,p]=await page();await p.evaluate(([i,N,k])=>go(i,N,k),[i,N,k]);await b.close()}));
  const got=fs.readdirSync(fr).filter(f=>/^\d{5}\.jpg$/.test(f)).length;if(got!=N)throw Error(`frames ${got}/${N}`);console.log('frames',N,(Date.now()-t0)/1000+'s');
  const mix=path.join(work,'mix.wav'),out=opt('out',path.join(work,'final.mp4')),r=spawnSync('ffmpeg',['-v','error','-y','-framerate','30','-i',path.join(fr,'%05d.jpg'),...(fs.existsSync(mix)?['-i',mix,'-c:a','aac','-b:a','256k','-shortest']:[]),'-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709','-c:v','libx264','-crf','17','-preset','fast','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',out],{stdio:'inherit'});if(r.status)process.exit(1);console.log(out)}
srv.close();

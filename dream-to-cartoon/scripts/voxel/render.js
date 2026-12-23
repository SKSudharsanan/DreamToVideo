#!/usr/bin/env node
// Voxel renderer: headless Chrome draws every frame with three.js, ffmpeg joins them with the sound.
//   node render.js PROJECT stills 1,4.5,9 check.jpg      contact sheet, use it to check shots
//   node render.js PROJECT video out.mp4 [from to]       full video, or only a part in seconds
// PROJECT holds script.json, shots.js, timing.json (timing.py), lips.json (lips.py), build/mix.wav (mix.py) and assets/.
const fs=require('fs'),path=require('path'),os=require('os'),http=require('http'),{spawn,execSync}=require('child_process');
const die=m=>{console.error(m);process.exit(1)};
const[,,projArg,mode,...rest]=process.argv;if(!projArg||!['stills','video'].includes(mode))die('usage: render.js PROJECT stills TIMES out.jpg | PROJECT video out.mp4 [from to]');
const proj=path.resolve(projArg);let groot='';try{groot=execSync('npm root -g').toString().trim()}catch{}
const mod=n=>[path.join(proj,'node_modules'),path.join(__dirname,'node_modules'),path.join(process.cwd(),'node_modules'),groot].map(d=>path.join(d,n)).find(d=>fs.existsSync(d));
const pwDir=mod('playwright')||mod('playwright-core');if(!pwDir)die('Playwright is missing. Run: npm install -g playwright && npx playwright install chromium');
const three=mod('three');if(!three)die('three.js is missing. Run: npm install -g three@0.180');
const read=f=>{try{return JSON.parse(fs.readFileSync(path.join(proj,f),'utf8'))}catch(e){die(`${f}: ${e.code==='ENOENT'?'missing'+(f==='timing.json'?', run timing.py first':f==='lips.json'?', run lips.py first':''):e.message}`)}};
const script=read('script.json'),timing=read('timing.json'),fps=24,style=script.style||'voxel';
if(!/^[\w-]+$/.test(style))die('Bad style name in script.json');
const lookFile=[path.join(proj,'styles'),path.join(__dirname,'../../styles')].map(d=>path.join(d,style,'look.json')).find(f=>fs.existsSync(f));if(!lookFile)die('No style named '+style);
const look={...JSON.parse(fs.readFileSync(lookFile,'utf8')),...script.look};if(look.engine!=='voxel')die(`The style ${style} is not a voxel style.`);const lips=read('lips.json');
for(const f of[script.font,...Object.values(script.images||{})])if(!f||!fs.existsSync(path.join(proj,f)))die('Missing file in script.json: '+f);
const js=o=>JSON.stringify(o).replace(/</g,'\\u003c'),[W,H]=script.format==='wide'?[1920,1080]:[1080,1920];
const page=`<!doctype html><meta charset=utf8><style>@font-face{font-family:News;src:url("/p/${encodeURI(script.font)}");font-weight:100 900}body{margin:0;background:#000}</style><canvas id=cv width=${W} height=${H}></canvas>
<script>const SCRIPT=${js(script)},TIMING=${js(timing)},LOOK=${js(look)},LIPS=${js(lips)};</script><script type=importmap>{"imports":{"three":"/three/build/three.module.js","three/addons/":"/three/examples/jsm/"}}</script><script type=module src=/e/main.js></script>`;
const roots={p:proj,e:__dirname,three},types={'.js':'text/javascript','.html':'text/html','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.svg':'image/svg+xml'};
const server=http.createServer((q,r)=>{const u=decodeURIComponent(q.url.split('?')[0]);if(u==='/'){r.setHeader('content-type','text/html');return r.end(page)}
 const[,k,...p]=u.split('/'),root=roots[k],f=root&&path.join(root,...p);if(!f||!f.startsWith(root+path.sep)||!fs.existsSync(f)||!fs.statSync(f).isFile()){r.statusCode=404;return r.end()}
 r.setHeader('content-type',types[path.extname(f)]||'application/octet-stream');fs.createReadStream(f).pipe(r)});
const run=(c,a)=>new Promise((ok,no)=>spawn(c,a,{stdio:'inherit'}).on('error',no).on('close',x=>x?no(new Error(c+' failed')):ok()));
(async()=>{await new Promise(ok=>server.listen(0,'127.0.0.1',ok));const{chromium}=require(pwDir),args=['--ignore-gpu-blocklist','--enable-unsafe-swiftshader'];
 if(os.platform()==='linux')args.push('--use-angle=swiftshader');if(process.getuid&&process.getuid()===0)args.push('--no-sandbox');
 // one browser per worker: pages of one browser share a single drawing process and wait for each other
 const start=async()=>{let b,err;for(const o of[{},{channel:'chrome'},{executablePath:process.env.CHROME||'/usr/bin/google-chrome'}]){try{b=await chromium.launch({...o,args});break}catch(e){err=e}}if(!b)throw err;return b};
 const open=async()=>{const b=await start(),p=await b.newPage();let bad;p.on('pageerror',e=>{bad=e;console.error('PAGE ERROR:',e.message)});p.on('console',m=>{if(m.type()==='error'&&!/404/.test(m.text()))console.error('PAGE:',m.text().slice(0,600))});
  await p.goto(`http://127.0.0.1:${server.address().port}/`);await p.waitForFunction('window.ready',null,{timeout:120000}).catch(()=>{throw bad||new Error('The page did not load')});return p};
 const shot=(p,t,q)=>p.evaluate(([t,q])=>{frame(t);return cv.toDataURL('image/jpeg',q)},[t,q]).then(d=>Buffer.from(d.split(',')[1],'base64'));
 if(mode==='stills'){const ts=rest[0].split(',').map(Number),p=await open(),k=Math.min(W>H?3:5,ts.length);
  const d=await p.evaluate(([ts,k])=>{const w=cv.width>cv.height?640:400,h=w*cv.height/cv.width,c=document.createElement('canvas');c.width=w*k;c.height=h*Math.ceil(ts.length/k);const x=c.getContext('2d');
   ts.forEach((t,i)=>{frame(t);x.drawImage(cv,(i%k)*w,Math.floor(i/k)*h,w,h);x.fillStyle='#0f0';x.font='18px sans-serif';x.fillText(t+'s',(i%k)*w+w-64,Math.floor(i/k)*h+22)});return c.toDataURL('image/jpeg',.88)},[ts,k]);
  fs.writeFileSync(rest[1]||'check.jpg',Buffer.from(d.split(',')[1],'base64'));await p.context().browser().close();server.close();return}
 const build=path.join(proj,'build'),sound=path.join(build,'mix.wav');if(!fs.existsSync(sound))die('build/mix.wav is missing, run mix.py first');
 const out=path.resolve(rest[0]||'video.mp4'),a=Math.round((+rest[1]||0)*fps),z=Math.round((rest[2]?+rest[2]:timing.duration)*fps),n=Math.max(1,Math.min(4,os.cpus().length,Math.ceil((z-a)/fps)));let done=0;const t0=Date.now();
 const parts=await Promise.all([...Array(n)].map(async(_,k)=>{const f0=a+Math.round((z-a)*k/n),f1=a+Math.round((z-a)*(k+1)/n),f=path.join(build,`part${k}.mp4`),p=await open();
  const ff=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-c:v','mjpeg','-r',''+fps,'-i','-','-vf','scale=out_range=tv:out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-preset','veryfast','-crf','21','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-r',''+fps,f],{stdio:['pipe','inherit','inherit']});
  const end=new Promise((ok,no)=>ff.on('error',no).on('close',c=>c?no(new Error('ffmpeg failed')):ok()));end.catch(()=>{});ff.stdin.on('error',()=>{});
  for(let i=f0;i<f1;i++){if(!ff.stdin.write(await shot(p,i/fps,.94)))await Promise.race([new Promise(r=>ff.stdin.once('drain',r)),end]);if(++done%120===0)console.log(`${done}/${z-a} frames, ${Math.round((Date.now()-t0)/1000)} s`)}
  ff.stdin.end();await end;await p.context().browser().close();return f}));server.close();
 const list=path.join(build,'parts.txt');fs.writeFileSync(list,parts.map(f=>`file '${path.basename(f)}'`).join('\n'));
 await run('ffmpeg',['-v','error','-y','-f','concat','-safe','0','-i',list,'-ss',''+a/fps,'-i',sound,'-map','0:v','-map','1:a','-c:v','copy','-af','loudnorm=I=-14:TP=-1.2:LRA=9,aresample=44100','-c:a','aac','-b:a','192k','-t',''+(z-a)/fps,'-movflags','+faststart',out]);console.log('wrote',out)})().catch(e=>die(e.message||e));

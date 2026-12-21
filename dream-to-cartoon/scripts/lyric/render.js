#!/usr/bin/env node
// Lyric video renderer: headless Chrome draws every frame, ffmpeg joins them with the song.
//   node render.js PROJECT stills 3.5,14,27 check.jpg     contact sheet, use it to check scenes
//   node render.js PROJECT video out.mp4 [from to]        full video, or only a part in seconds
// PROJECT holds song.json, shots.js, analysis.json (from analyze_song.py) and assets/.
const fs=require('fs'),path=require('path'),os=require('os'),{spawn,execSync}=require('child_process'),{pathToFileURL}=require('url');
function pw(){for(const n of['playwright','playwright-core']){try{return require(n)}catch{}try{return require(path.join(execSync('npm root -g').toString().trim(),n))}catch{}}
 console.error('Playwright is missing. Run: npm install -g playwright && npx playwright install chromium');process.exit(1)}
const[,,projArg,mode,...rest]=process.argv;if(!projArg||!['stills','video'].includes(mode)){console.error('usage: render.js PROJECT stills TIMES out.jpg | PROJECT video out.mp4 [from to]');process.exit(1)}
const proj=path.resolve(projArg),read=f=>JSON.parse(fs.readFileSync(path.join(proj,f),'utf8'));
const song=read('song.json'),data=read('analysis.json');song.fps=data.fps;song.bpm=song.bpm||data.bpm;song.beat0=song.beat0??data.beat0;
if(song.style){if(!/^[\w-]+$/.test(song.style)){console.error('Bad style name in song.json');process.exit(1)}
 const f=[path.join(proj,'styles'),path.join(__dirname,'../../styles')].map(d=>path.join(d,song.style,'look.json')).find(f=>fs.existsSync(f));if(!f){console.error('No style named '+song.style);process.exit(1)}
 const base=JSON.parse(fs.readFileSync(f,'utf8')),o=song.look||{};song.look={...base,...o,lyrics:{...base.lyrics,...o.lyrics}}}
const build=path.join(proj,'build');fs.mkdirSync(build,{recursive:true});
const url=p=>pathToFileURL(p).href,js=o=>JSON.stringify(o).replace(/</g,'\\u003c');
for(const f of[song.font,song.audio,...Object.values(song.images||{})])if(!f||!fs.existsSync(path.join(proj,f))){console.error('Missing file in song.json: '+f);process.exit(1)}
const page=path.join(build,'page.html');
fs.writeFileSync(page,`<!doctype html><meta charset=utf8><style>@font-face{font-family:Song;src:url("${url(path.join(proj,song.font))}");font-weight:100 900}</style><canvas id=cv width=1920 height=1080></canvas>
<script>const SONG=${js(song)},DATA=${js(data)},CAST=SONG.cast||{},BASE=${js(url(proj)+'/')};</script>
${['rig','bg','fx'].map(f=>`<script src="${url(path.join(__dirname,f+'.js'))}"></script>`).join('')}<script src="${url(path.join(proj,'shots.js'))}"></script>
${['lyrics','main'].map(f=>`<script src="${url(path.join(__dirname,f+'.js'))}"></script>`).join('')}`);
const run=(c,a)=>new Promise((ok,no)=>spawn(c,a,{stdio:'inherit'}).on('error',no).on('close',x=>x?no(new Error(c+' failed')):ok()));
(async()=>{const{chromium}=pw(),args=['--allow-file-access-from-files'];if(process.getuid&&process.getuid()===0)args.push('--no-sandbox');
 let b;for(const o of[{},{channel:'chrome'},{executablePath:process.env.CHROME||'/usr/bin/google-chrome'}]){try{b=await chromium.launch({...o,args});break}catch(e){var err=e}}if(!b)throw err;
 const open=async()=>{const p=await b.newPage();let bad;p.on('pageerror',e=>{bad=e;console.error('PAGE ERROR:',e.message)});await p.goto(url(page));await p.waitForFunction('window.ready',null,{timeout:30000}).catch(()=>{throw bad||new Error('page did not load')});return p};
 if(mode=='stills'){const ts=rest[0].split(',').map(Number),p=await open();const d=await p.evaluate(ts=>{const k=ts.length>4?3:Math.min(2,ts.length),w=k==3?640:960,h=w*9/16,c=document.createElement('canvas');c.width=w*k;c.height=h*Math.ceil(ts.length/k);const x=c.getContext('2d');ts.forEach((t,i)=>{frame(t);x.drawImage(cv,(i%k)*w,Math.floor(i/k)*h,w,h);x.fillStyle='#0f0';x.font='20px sans-serif';x.fillText(t+'s',(i%k)*w+w-70,Math.floor(i/k)*h+24)});return c.toDataURL('image/jpeg',.88)},ts);fs.writeFileSync(rest[1]||'check.jpg',Buffer.from(d.split(',')[1],'base64'));await b.close();return}
 const fps=data.fps,out=path.resolve(rest[0]||'lyric.mp4'),a=Math.round((+rest[1]||0)*fps),z=Math.round((rest[2]?+rest[2]:data.duration)*fps),n=Math.max(1,Math.min(4,os.cpus().length,Math.ceil((z-a)/fps)));let done=0;const t0=Date.now();
 const parts=await Promise.all([...Array(n)].map(async(_,k)=>{const f0=a+Math.round((z-a)*k/n),f1=a+Math.round((z-a)*(k+1)/n),f=path.join(build,`part${k}.mp4`),p=await open();
  const ff=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-c:v','mjpeg','-r',''+fps,'-i','-','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-r',''+fps,f],{stdio:['pipe','inherit','inherit']});const end=new Promise((ok,no)=>ff.on('error',no).on('close',c=>c?no(new Error('ffmpeg failed')):ok()));end.catch(()=>{});ff.stdin.on('error',()=>{});
  for(let i=f0;i<f1;i++){const d=await p.evaluate(t=>{frame(t);return cv.toDataURL('image/jpeg',.93)},i/fps);if(!ff.stdin.write(Buffer.from(d.split(',')[1],'base64')))await Promise.race([new Promise(r=>ff.stdin.once('drain',r)),end]);if(++done%240==0)console.log(`${done}/${z-a} frames, ${Math.round((Date.now()-t0)/1000)} s`)}
  ff.stdin.end();await end;return f}));await b.close();
 const list=path.join(build,'parts.txt');fs.writeFileSync(list,parts.map(f=>`file '${path.basename(f)}'`).join('\n'));
 await run('ffmpeg',['-v','error','-y','-f','concat','-safe','0','-i',list,'-ss',''+a/fps,'-i',path.join(proj,song.audio),'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','256k','-t',''+(z-a)/fps,'-movflags','+faststart',out]);console.log('wrote',out)})().catch(e=>{console.error(e.message||e);process.exit(1)});

// Runs PROJECT/shots.js for the voxel style: finds the shot, poses the actors, renders, then draws captions and credit.
import * as Vx from './voxel.js';
import {actor,S as UNIT} from './actor.js';
import {Post} from './post.js';
const{T,cl,ss,mix,kf,wob,rnd}=Vx,W=cv.width,H=cv.height,WIDE=W>H,g=cv.getContext('2d'),END=TIMING.duration;
const CREDIT='made with dream-to-cartoon \u00b7 @sudharsanan_kirubanandhan';// required by the LICENSE: keep it visible
const canvas=document.createElement('canvas');canvas.width=W;canvas.height=H;
const R=new T.WebGLRenderer({canvas,preserveDrawingBuffer:true});R.setSize(W,H,false);R.shadowMap.enabled=true;R.shadowMap.type=T.PCFShadowMap;R.toneMapping=T.NoToneMapping;R.outputColorSpace=T.LinearSRGBColorSpace;
const post=new Post(R,W,H),C=new T.PerspectiveCamera(33,W/H,.1,120),v3=a=>new T.Vector3(...a);
// ---------- time: at('line'), at('line:word'), at('line:word#2'), at('line:end')
const key=w=>w.toLowerCase().replace(/[^\p{L}\p{M}\p{N}_.%]+/gu,'').replace(/^\.+|\.+$/g,'');
const at=(q,shift=0)=>{const[id,w]=q.split(':'),l=TIMING.lines[id];if(!l)throw new Error(`There is no line "${id}" in script.json`);if(!w)return l.at+shift;if(w==='end')return l.end+shift;
 const[n,k]=w.split('#'),hit=l.words.filter(x=>key(x[0]).startsWith(key(n)))[(k||1)-1];if(!hit)throw new Error(`The word "${w}" is not in line "${id}"`);return hit[1]+shift};
// ---------- the frame being built: every shot sets these again
let now={scene:null,focus:3,blur:.8,light:1};
const world=(sky,haze=0)=>{const s=new T.Scene();s.background=new T.Color(sky);if(haze)s.fog=new T.FogExp2(sky,haze);return s};
const use=s=>{now.scene=s};
const light=(s,kind,color,power,pos,to=[0,1,0],o={})=>{let l;if(kind==='sky'){l=new T.HemisphereLight(color,o.ground||'#3a3430',power);s.add(l);return l}
 if(kind==='bulb'){l=new T.PointLight(color,power,o.reach||3,1.6)}else if(kind==='spot'){l=new T.SpotLight(color,power,0,o.angle||.8,.8,1.6);l.target.position.set(...to);s.add(l.target);
  if(o.shadow){l.castShadow=true;l.shadow.mapSize.set(2048,2048);l.shadow.camera.near=.2;l.shadow.camera.far=o.reach||14;l.shadow.bias=-.0006;l.shadow.normalBias=.012;l.shadow.radius=3}}
 else throw new Error(`No light named "${kind}". Use sky, spot or bulb`);l.position.set(...pos);s.add(l);return l};
// cam(from, to, fov, {focus: point that is sharp, blur: 0 to 1.2, shake})
const cam=(from,to,fov=33,o={})=>{const s=o.shake??.006,t=now.t;C.fov=fov;C.position.set(from[0]+wob(t,1,.8)*s,from[1]+wob(t,5,.7)*s,from[2]);C.lookAt(to[0]+wob(t,8,.6)*s*.8,to[1]+wob(t,3,.9)*s*.8,to[2]);C.updateProjectionMatrix();C.updateMatrixWorld();now.focus=C.position.distanceTo(v3(o.focus||to));now.blur=o.blur??.8;now.light=o.light??1};
// ---------- acting
const speaking=(who,t)=>{for(const l of SCRIPT.lines){const k=TIMING.lines[l.id];if(l.who===who&&t>=k.at&&t<k.end+.1){return LIPS[l.id][Math.floor((t-k.at)*24+.5)]||'M'}}return'M'};
const FEEL={calm:{},happy:{m:'smile',open:.92,brow:.7},sad:{m:'sad',open:.8,brow:.5,tilt:1},angry:{open:.85,brow:-.5,tilt:-1},shocked:{m:'gasp',open:1.3,brow:1.9},worried:{open:1.05,brow:1,tilt:.75},proud:{m:'smile',open:.75,brow:.4,tilt:-.3},tired:{open:.55,tilt:.4}};
const cast={};let seed=0;
// person(name, looks): name is the "who" of their lines in script.json, so their mouth moves by itself
const person=(name,o)=>{const p=actor(o),id=seed++;cast[name]=p;
 // play(scene, {at, turn, look: [side, up], eyes: [side, up], feel, sit, tear}) stands them in a scene in a neutral pose; move arms after it
 p.play=(s,o={})=>{const t=now.t;if(p.root.parent!==s)s.add(p.root);p.reset();p.root.position.set(...(o.at||[0,0,0]));p.root.rotation.y=o.turn||0;if(o.sit)p.sit();
  const m=speaking(name,t),k=m==='M'?0:1,f=FEEL[o.feel||'calm'];if(!f)throw new Error(`No feeling named "${o.feel}". Use: ${Object.keys(FEEL).join(', ')}`);
  p.chest.rotation.x=.02+Math.sin(t*1.9+id)*.012;const[x,y]=o.look||[0,0];p.look(x+wob(t,id*3,.5)*.02,y+k*.03*Math.sin(t*9),o.roll||0);
  const lid=((t*.31+id*.37)%1)<.032?0:1;p.ex({m:m==='M'?(f.m||'M'):m,open:(f.open??1)*lid,brow:(f.brow||0)+k*.15,tilt:f.tilt||0,look:o.eyes||[x*.6,y*.6],tear:o.tear||0})};return p};
// ---------- words on the picture
const text=(s,x,y,size,o={})=>{g.save();g.font=`${o.weight||700} ${size}px News, sans-serif`;g.textAlign=o.align||'center';g.globalAlpha*=o.alpha??1;g.lineJoin='round';if(o.edge!==0){g.lineWidth=size*(o.edge||.18);g.strokeStyle='rgba(8,8,14,.9)';g.strokeText(s,x,y)}g.fillStyle=o.color||LOOK.ink;g.fillText(s,x,y);g.restore()};
const width=(s,size,weight=700)=>{g.save();g.font=`${weight} ${size}px News, sans-serif`;const w=g.measureText(s).width;g.restore();return w};
const fit=(s,z,max,w)=>{while(z>20&&width(s,z,w)>max)z-=2;return z};
const title=(s,y=WIDE?150:300,size=WIDE?84:96,o={})=>s.split('\n').forEach((l,i,a)=>text(l,W/2,y+i*size*1.25,Math.min(...a.map(q=>fit(q,size,W*.88))),{...o,color:i?LOOK.accent:LOOK.ink}));
const colours=Object.fromEntries(SCRIPT.lines.map(l=>[l.id,SCRIPT.cast?.[l.who]?.color]));
function caption(t){const c=TIMING.captions.find(c=>t>=c[0]-.04&&t<c[1]-.04+(c[1]===Math.max(...TIMING.captions.map(k=>k[1]))?.2:0));if(!c)return;const max=W*(WIDE?.72:.88),z0=WIDE?50:58,id=Object.keys(TIMING.lines).find(k=>c[0]>=TIMING.lines[k].at-.001&&c[0]<TIMING.lines[k].end);
 let rows=[c[2]];if(width(c[2],z0*.8)>max){const ws=c[2].split(' ');let b=1e9;for(let i=1;i<ws.length;i++){const p=[ws.slice(0,i).join(' '),ws.slice(i).join(' ')],d=Math.max(...p.map(s=>width(s,z0)));if(d<b){b=d;rows=p}}}
 const z=Math.min(...rows.map(s=>fit(s,z0,max))),y=(WIDE?H-150:1530)-(rows.length-1)*z*.6;rows.forEach((s,i)=>text(s,W/2,y+i*z*1.25,z,{color:colours[id]||LOOK.ink}));if(c[3])text(c[3],W/2,y+rows.length*z*1.25,fit(c[3],z*.72,max,500),{weight:500,color:LOOK.sub})}
const api={...Vx,UNIT,W,H,WIDE,END,at,world,use,light,cam,person,text,width,title,ctx:g,IMG:{}};
let shots;window.frame=t=>{let i=shots.length-1;while(i>0&&shots[i][0]>t+1e-4)i--;const[a,draw]=shots[i],b=i+1<shots.length?shots[i+1][0]:END;now={t,scene:null,focus:3,blur:.8,light:1};
 for(const p of Object.values(cast))p.root.visible=false;const over=draw(t,cl((t-a)/(b-a)),b-a);if(!now.scene)throw new Error(`shots.js: shot ${i+1} never calls use(scene)`);
 post.render(now.scene,C,{t,focus:now.focus,ap:now.blur,ex:now.light*(LOOK.light||1)});g.setTransform(1,0,0,1,0,0);g.globalAlpha=1;g.drawImage(canvas,0,0);
 if(typeof over==='function'){g.save();over(g);g.restore()}caption(t);
 text(CREDIT,28,46,WIDE?26:28,{align:'left',alpha:.8,edge:.12});if(SCRIPT.handle)text(SCRIPT.handle,W-28,H-(WIDE?26:44),WIDE?26:32,{align:'right',alpha:.8,edge:.12});
 const f=ss(END-.5,END-.05,t);if(f>0){g.fillStyle=`rgba(6,8,14,${f})`;g.fillRect(0,0,W,H)}};
await Promise.all(Object.entries(SCRIPT.images||{}).map(async([k,src])=>{const i=new Image;i.src='/p/'+src;await i.decode();api.IMG[k]=i}));
await Promise.all([500,700].map(w=>document.fonts.load(`${w} 40px News`,TIMING.captions.map(c=>c[2]+c[3]).join('')+(SCRIPT.hook||''))));
shots=(await import('/p/shots.js')).default(api);for(let i=1;i<shots.length;i++)if(shots[i][0]<=shots[i-1][0])throw new Error(`shots.js: shot ${i+1} starts before shot ${i}`);
window.ready=1;

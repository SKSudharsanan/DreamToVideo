// Voxel people: a sculpted, jointed body with hands, eyes, brows and mouth shapes. actor(o) builds one.
import {T,sculpt,glow,cube,flat,rnd,cl,mix,ss} from './voxel.js';
export const S=.0215;
const MATS={SKIN:new T.MeshStandardMaterial({vertexColors:true,roughness:.68}),CLOTH:new T.MeshStandardMaterial({vertexColors:true,roughness:.93}),HAIR:new T.MeshStandardMaterial({vertexColors:true,roughness:.95})};
const EYE=new T.MeshStandardMaterial({color:'#f1ebe0',roughness:.35}),DARK=flat('#0e0807',.95),TEETH=flat('#efe7d8',.45),IN=flat('#2b0c0a',.8),TONG=flat('#a84a42',.7),GL=glow('#ffffff',1.2);
const MOUTH={M:['...........','...........','...........','.lllllllll.','...........','...........','...........'],
S:['...........','...........','.lllllllll.','..ttttttt..','..lllllll..','...........','...........'],
A:['..lllllll..','.lttttttl..','.lttttttttl','.ldddddddl.','.ldrrrrrdl.','..ldrrrdl..','...lllll...'],
E:['...........','.lllllllll.','.lttttttt l','..lddddddl.','..ldrrrdl..','...lllll...','...........'],
I:['...........','.lllllllll.','l.ttttttt.l','.ltttttttl.','..lllllll..','...........','...........'],
O:['....lll....','...lddd l..','...lddddl..','...lddddl..','...ldrrdl..','....llll...','...........'],
U:['...........','....lll....','...lddd l..','...lddddl..','....llll...','...........','...........'],
smile:['...........','...........','.l.......l.','.ll.....ll.','..lllllll..','...........','...........'],
sad:['...........','...........','....lll....','..ll...ll..','.l.......l.','...........','...........'],
gasp:['...llll....','..lttttl...','..lddddl...','..lddddl...','..lddddl...','..ldrrdl...','...llll....']};
const fix={A:['..lllllll..','.lttttttt l','.ltttttttl.','.ldddddddl.','.ldrrrrrdl.','..ldrrrdl..','...lllll...'],E:['...........','.lllllllll.','.ltttttttl.','..ldddddl..','..ldrrrdl..','...lllll...','...........'],O:['....lll....','...ldddl...','...ldddl...','...ldddl...','...ldrdl...','....lll....','...........'],U:['...........','....lll....','...ldddl...','...ldddl...','....lll....','...........','...........'],I:['...........','.lllllllll.','.ltttttttl.','.ltttttttl.','..lllllll..','...........','...........'],gasp:['....lll....','...ltttl...','...ldddl...','...ldddl...','...ldddl...','...ldrdl...','....lll....']};fix.A[1]='.ltttttttl.';Object.assign(MOUTH,fix);
const Q=.5;
function mouths(lip){const g=new T.Group(),M={l:flat(lip,.8),d:IN,t:TEETH,r:TONG},o={},c=Q*S;
  for(const k in MOUTH){const q=new T.Group();MOUTH[k].forEach((row,j)=>[...row].forEach((ch,i)=>{if(!M[ch])return;const x=(i-5)*Q,m=cube(c*1.02,c*1.02,c*(ch==='l'?1.1:.8),M[ch]);m.position.set(x*S,(3-j)*c,-x*x*.035*S);q.add(m)}));q.visible=false;g.add(q);o[k]=q}
  g.show=k=>{for(const j in o)o[j].visible=j===k};g.show('M');return g}
const grp=(p,x,y,z)=>{const g=new T.Group();g.position.set(x*S,y*S,z*S);p.add(g);return g};
const sh=(c,k)=>'#'+new T.Color(c).multiplyScalar(k).getHexString();
const prof=(y,K)=>{if(y<=K[0][0])return K[0][1];for(let i=1;i<K.length;i++)if(y<K[i][0]){const k=(y-K[i-1][0])/(K[i][0]-K[i-1][0]);return mix(K[i-1][1],K[i][1],k)}return K[K.length-1][1]};
const ell=(x,y,z,a,b,c)=>(Math.hypot(x/a,y/b,z/c)-1)*Math.min(a,b,c);
const cap=(x,y,z,y0,y1,r0,r1)=>{const k=cl((y0-y)/(y0-y1)),r=mix(r0,r1,k);return Math.hypot(x,y-mix(y0,y1,k),z)-r};
const smin=(a,b,k)=>{const h=cl(.5+.5*(b-a)/k);return mix(b,a,h)-k*h*(1-h)};
// ---- the head: jaw, cheeks, brow, nose and ears as one sculpture. chin y=0, crown y=18
function headF(o){const J=o.jaw??1,Wd=[[0,3.3*J],[2.5,5.1*J],[5.5,6.3*mix(1,J,.6)],[9,6.9],[13,7],[16,6.2],[18,4.2],[18.6,2]],Zf=[[0,6],[2,6.5],[4.5,6.6],[7,6.5],[10,6.35],[12,6.8],[15,6.2],[17.4,4],[18.6,1]],Zb=[[0,-.5],[3,-3],[6,-6],[10,-7.3],[14,-7.2],[17,-5],[18.6,-1.5]];
  const skull=(x,y,z,g=0)=>{const w=prof(y,Wd)+g,a=prof(y,Zf)+g,b=prof(y,Zb)-g,m=(a+b)/2,d=(a-b)/2;const e=Math.pow(Math.pow(Math.abs(x)/w,2.7)+Math.pow(Math.abs(z-m)/d,2.7),1/2.7)-1;return Math.max(e*Math.min(w,d),-(y+g*.6),y-18.6-g)};
  const nose=(x,y,z)=>{const k=cl((y-6.3)/4.6),wd=mix(o.fem?1.15:1.75,o.fem?.5:.75,k),pr=mix(o.fem?8.1:8.9,6.9,k*k*.6+k*.4);return Math.max(Math.abs(x)-wd+Math.max(0,z-7)*.42,6.1-y-(z-8)*.25,y-11,z-pr,5-z)};
  const full=(x,y,z)=>{let d=skull(x,y,z);d=smin(d,nose(x,y,z),.5);const X=Math.abs(x);d=smin(d,ell(X-7.2,y-9.1,z+.6,1.3,2.3,1.6),.3);
    d=Math.max(d,-ell(X-3.1,y-10.7,z-7.7,2.7,1.9,1.35));return d};
  return{skull,full}}
function body(o){const{SKIN,CLOTH,HAIR}={...MATS,...(o.mats||{})};const FEM=o.fem;
  const sk=o.skin,sk2=sh(sk,.86),root=new T.Group(),LEG=o.leg||32,hips=grp(root,0,LEG,0),chest=grp(hips,0,2.5,0),K=o.bulk||1;
  const add=(g,f,b,col,mat,opt,q=Q)=>{const m=new T.Mesh(sculpt(f,b,q,S,col,opt),mat);g.add(m);return m};
  const patch=(c,k=.07)=>(x,y,z)=>sh(c,1+(rnd(Math.floor(x/2.5),Math.floor(y/2),Math.floor(z/2.5),4)-.5)*k*2);
  const superE=(x,z,w,d,e=2.8)=>(Math.pow(Math.pow(Math.abs(x)/w,e)+Math.pow(Math.abs(z)/d,e),1/e)-1)*Math.min(w,d);
  // pelvis + torso
  add(hips,(x,y,z)=>Math.max(superE(x,z,6.7*K,4.5*K),y-4,-2.5-y),[-9,-3,-7,9,5,7],patch(o.pants),CLOTH);
  const TW=FEM?[[0,6.9],[4,5.7],[8,5.8],[14,7],[18,7.3],[19.6,5.7],[21,3.1]]:[[0,7],[1,6.9],[7,7],[14,8.1],[18,8.5],[19.6,6.6],[21,3.4]],TD=FEM?[[0,4.6],[5,3.9],[12,4.6],[15,4.5],[18,3.5],[21,2.6]]:[[0,4.7],[7,4.5],[14,4.9],[18,4],[21,2.8]],pt=patch(o.shirt),B=o.belly||0;
  add(chest,(x,y,z)=>{const w=prof(y,TW)*K,d=prof(y,TD)*K+(z>0?B*Math.exp(-Math.pow((y-6)/5,2)):0);return Math.max(superE(x,z,w,d),y-21,-y)},[-11,0,-8,11,21,9],(x,y,z)=>{if(o.chestCol){const c=o.chestCol(x,y,z,pt);if(c)return c}
    const v=y-16.6;if(z>0&&v>0&&Math.abs(x)<(o.buttons?v*.55:0)||y>19.8&&Math.abs(x)<2.7)return sk;
    if(!o.buttons&&!o.jacket&&y>19&&Math.abs(x)<3.7)return sh(o.shirt,.82);
    if(o.jacket&&z>0&&Math.abs(x)<.5)return'#8d9298';if(o.buttons&&z>1){if(Math.abs(x)<.3&&(y+.7)%3.6<.8)return'#6e5836';if(x>-.9&&x<-.5)return sh(o.shirt,.84);if(x>2.6&&x<6&&y>11.5&&y<15.6)return y>14.7?sh(o.shirt,.86):x<3.1||x>5.5||y<12?sh(o.shirt,.9):sh(o.shirt,1.05)}
    return y<1?sh(o.shirt,.85):pt(x,y,z)},CLOTH);
  if(o.buttons||o.jacket)for(const s of[-1,1])add(chest,(x,y,z)=>{const u=s*x;return Math.max(Math.abs(z-(3.9-(y-17)*.42))-.55,(u-(1.1+(y-16.4)*.55))*-1,u-(3.4+(y-16.4)*.25),16.3+Math.abs(u-2.2)*.5-y,y-20.6)},[-6,15,-1,6,21,6],()=>sh(o.shirt,o.jacket?1.5:1.1),CLOTH);
  const neck=grp(chest,0,20,0);add(neck,(x,y,z)=>Math.max(Math.hypot(x,z)-2.75*K,-1.5-y,y-4.5),[-4,-2,-4,4,5,4],()=>sk2,SKIN);
  const head=grp(neck,0,2.6,.2),H=headF(o),bb=[-10,-1,-10,10,21,11];
  add(head,H.full,[-9,-1,-8.5,9,19,10],(x,y,z)=>{const X=Math.abs(x);if(z>4&&y>4.4&&y<8.5&&X>2.4&&X<6)return new T.Color(sk).lerp(new T.Color(FEM?'#e0506a':'#b5503a'),FEM?.26:.10).getStyle();if(z>6.6&&y<6.7&&y>6&&X<1.2&&X>.4)return sh(sk,.6);return sk},SKIN,{sm:.86,noise:.012,ao:.05});
  o.hair(head,H,(f,col,q=1,opt)=>{const m=add(head,f,opt?.bb||bb,col,HAIR,{sm:.45,noise:.16,ao:.1,...opt},q);return m});
  // eyes sit in carved sockets
  const face=grp(head,0,0,0),EM=o.eyeS||1;const eyes=[-1,1].map(s=>{const g=grp(face,s*3.1,10.6,6.55);g.rotation.y=s*.16;g.scale.setScalar(EM);const U=(w,h,d,m,x=0,y=0,z=0,p=g)=>{const c=cube(w*S,h*S,d*S,m);c.position.set(x*S,y*S,z*S);p.add(c);return c};
    U(3.6,2.4,.5,EYE);U(3,3.1,.48,EYE);const p=new T.Group();g.add(p);U(2.1,2.6,.5,flat(o.iris||'#4a2614',.95),0,0,.12,p);U(1.6,3,.5,flat(o.iris||'#4a2614',.95),0,0,.11,p);U(1.15,1.6,.5,DARK,0,-.05,.18,p);U(.65,.65,.5,GL,.55,.65,.24,p);
    const lid=U(3.7,1,.6,flat(sh(sk,FEM?.84:.62),.9),0,0,.12),low=U(3.6,1,.55,flat(sh(sk,.75),.9),0,0,.08),lash=U(3.9,.5,1,flat(o.lash||'#160d0a',.8),0,0,.24),lc=U(.5,.6,1,flat(o.lash||'#160d0a',.8),s*1.95,0,.2);
    if(FEM){U(.5,.45,1,flat('#160d0a',.8),s*2.35,.35,.2).userData.k=1}const br=new T.Group();if(FEM)br.scale.set(.92,.72,1);br.position.set(s*3.2*S,14.1*S,7*S);br.rotation.y=s*.16;face.add(br);const bm=flat(o.brow,.9),bh=o.bh||1.15;U(3.1,bh,.9,bm,-s*.6,0,0,br);U(1.7,bh*.82,.9,bm,s*1.7,-.3,-.05,br);
    const tear=cube(.55*S,.9*S,.4*S,new T.MeshStandardMaterial({color:'#cfeaff',emissive:'#5b8fb0',emissiveIntensity:.5,roughness:.05}));tear.visible=false;face.add(tear);return{g,p,lid,low,lash,lc,br,s,tear}});
  const mouth=mouths(o.lip||sh(sk,.52));mouth.scale.setScalar(o.ms||1);mouth.position.set(0,(o.my??3.5)*S,(o.mz??6.75)*S);face.add(mouth);if(o.face)o.face(face,H,(f,b,c,q,op)=>{const m=new T.Mesh(sculpt(f,b,q||Q,S,c,op),HAIR);face.add(m);return m});
  // arms: shoulder, elbow, wrist, real fingers
  const long=o.sleeve>14;const arms=[-1,1].map(s=>{const a=grp(chest,s*(FEM?7.5:8.7)*K,18,0),sl=o.sleeve??7,A=[-5,-14,-5,5,4,5];
    if(!long)add(a,(x,y,z)=>cap(x,y,z,-3,-12,FEM?1.95:2.35*K,FEM?1.7:2),A,()=>sk,SKIN);add(a,(x,y,z)=>Math.max(cap(x,y,z,-.6,-13,FEM?2.6:3.25*K,FEM?2.3:long?2.7*K:3.1*K),-sl-y),A,(x,y,z)=>y<-sl+1?sh(o.shirt,.84):pt(x+9,y,z),CLOTH);
    const f=grp(a,0,-12,0);add(f,(x,y,z)=>cap(x,y,z,0,-10,long?2.6*K:FEM?1.75:2.15,long?2.2*K:FEM?1.2:1.45),[-4,-13,-4,4,3,4],(x,y,z)=>o.watch&&s>0&&y<-7.6&&y>-9.4?'#17181c':long&&y>-10?pt(x,y,z):sk,long?CLOTH:SKIN);
    if(o.watch&&s>0){const w=cube(.9*S,2.1*S,2.1*S,flat('#23262c',.3));w.position.set(2*S,-8.5*S,0);f.add(w)}
    const hd=grp(f,0,-10.6,0),bx=(x,y,z,w,h,d,r=.4)=>{const X=Math.max(Math.abs(x)-w+r,0),Y=Math.max(Math.abs(y)-h+r,0),Z=Math.max(Math.abs(z)-d+r,0);return Math.hypot(X,Y,Z)-r+Math.min(Math.max(Math.abs(x)-w,Math.abs(y)-h,Math.abs(z)-d)+r,0)};
    const open=add(hd,(x,y,z)=>{let d=bx(x,y+2.2,z,1.95,2.4,1);for(let i=0;i<4;i++){const L=[2.6,3.2,3,2.2][s>0?3-i:i];d=Math.min(d,bx(x-(i-1.5)*1.02,y+4.2+L/2,z-.12*Math.pow(Math.max(0,-y-5),1.5),.42,L/2+.6,.5,.2))}const tx=x*s+1.9;d=Math.min(d,bx(tx+(-y-2.6)*.35,y+3,z-.4,.55,1.7,.6,.3));return d},[-4,-9,-2,4,1,4],(x,y,z)=>y<-4.6&&Math.abs(((x/1.02+10)%1)-.0)<.18?sk2:sk,SKIN,{sm:.6,noise:.01,ao:.07},.34),
      fist=add(hd,(x,y,z)=>Math.min(bx(x,y+2.4,z-.2,2,2.3,1.7,.7),bx(x*s+1.6,y+2.4,z-1.4,.7,1.6,.9,.3)),[-4,-6,-3,4,1,4],(x,y,z)=>z>1&&Math.abs(((x/1.02+10)%1)-.0)<.2?sk2:sk,SKIN,{sm:.7},.34);fist.visible=false;return{a,f,hd,open,fist,s}});
  if(FEM)for(const a of arms)a.hd.scale.setScalar(.86);const h2=LEG/2,pp=patch(o.pants,.05),fold=(x,y,z)=>sh(o.pants,.9+.14*Math.sin(Math.atan2(z,x)*9+y*.12));
  if(o.skirt)add(hips,(x,y,z)=>{const k=cl(-y/(LEG-1)),A=Math.atan2(z,x),w=mix(6.7,8.6,k)+Math.sin(A*9)*.35*k;return Math.max(superE(x,z,w,mix(4.6,7.2,k),2.3),y-2.5,-(LEG-1.2)-y)},[-10,-LEG,-9,10,3,9],(x,y,z)=>o.skirt(x,y+LEG,z),CLOTH);
  const legs=[-1,1].map(s=>{const a=grp(hips,s*3.5*K,0,0),v=o.wrap;if(o.skirt)return{a,f:grp(a,0,-h2,0)};add(a,(x,y,z)=>v?superE(x+s*.5,z,mix(3.9,4.5,-y/h2),mix(4.4,4.9,-y/h2),2.3)+Math.max(0,y-1,-h2-1-y)*2:cap(x,y,z,0,-h2,3.6*K,2.8*K),[-7,-h2-4,-7,7,4,7],v?fold:pp,CLOTH);
    const f=grp(a,0,-h2,0);if(v){add(f,(x,y,z)=>cap(x,y,z,0,-h2+2.2,1.9,1.3),[-4,-h2,-4,4,2,4],()=>sk,SKIN);add(f,(x,y,z)=>Math.max(superE(x+s*.5,z,4.15,4.5,2.3),y-1.5,-h2+6-y),[-7,-h2+5,-7,7,2,7],(x,y,z)=>y<-h2+7.2?(o.wrapEdge||'#b5862c'):fold(x,y-h2,z),CLOTH);
      add(f,(x,y,z)=>Math.min(Math.max(superE(x,z-2,1.9,4.2,3),-h2+.5-y,y+h2-1.9+Math.max(0,z)*.12),Math.max(superE(x,z-2,2.3,4.7,3),y+h2-.6,-h2-y)),[-4,-h2,-5,4,-h2+4,8],(x,y,z)=>y<-h2+.6||(z>2&&z<3.6&&y>-h2+1)?'#46281a':sk,SKIN)}
    else{add(f,(x,y,z)=>cap(x,y,z,0,-h2+2,2.8*K,2.35*K),[-5,-h2,-5,5,4,5],pp,CLOTH);add(f,(x,y,z)=>Math.max(superE(x,z-1.8,2.5,4.9,2.8),-h2-y,y+h2-3.4+Math.max(0,z-1)*.38),[-4,-h2,-5,4,-h2+4,8],(x,y,z)=>y<-h2+.9?'#d8d2c4':o.shoe||'#4a3527',CLOTH)}return{a,f}});
  root.traverse(m=>{if(m.isMesh){m.castShadow=!m.material.isMeshBasicMaterial;m.receiveShadow=true}});
  return{root,hips,chest,neck,head,face,eyes,mouth,arms,legs,LEG,
    ex({look=[0,0],open=1,brow=0,tilt=0,m='M',tear=0}){for(const e of eyes){e.p.position.set((look[0]*.8)*S,look[1]*.45*S,0);const top=mix(-1.1,1.55,cl(open*.86,0,1.12)),h=Math.max(1.62-top,.12),lw=-1.35+.25*cl(1-Math.abs(open-.85));e.lid.scale.y=Math.max(h,.01);e.lid.position.y=(top+h/2)*S;e.lash.position.y=top*S;e.lc.position.y=(top-.45)*S;e.low.scale.y=.8;e.low.position.y=(lw-.4)*S;e.br.position.y=(13.9+brow*.75+tilt*.15)*S;e.br.rotation.z=-e.s*tilt*.36;
      e.tear.visible=tear>0;e.tear.position.set(e.s*3.3*S,(8.7-tear*4.4)*S,(6.95-tear*.1)*S)}mouth.show(m)},
    arm(i,x=0,z=0,el=0,y=0,hx=0,grip=false){const a=arms[i];a.a.rotation.set(-x,y*-a.s,z*a.s,'YXZ');a.f.rotation.x=-el;a.hd.rotation.x=-hx;a.fist.visible=grip;a.open.visible=!grip},
    leg(i,x,k){legs[i].a.rotation.x=-x;legs[i].f.rotation.x=k},
    run(p,amp=1){const s=Math.sin(p),c=-s;this.leg(0,s*.75*amp,Math.max(0,-Math.cos(p))*1.1*amp+.1);this.leg(1,c*.75*amp,Math.max(0,Math.cos(p))*1.1*amp+.1);hips.position.y=(LEG+Math.abs(Math.cos(p))*2.2*amp-1)*S}}}
const tone=(a,b)=>(x,y,z,i,j,k)=>rnd(i,j,k,7)>.6?b:a;
// chunky locks: 3-cell clumps pushed out by different amounts
const tuft=(i,j,k,s=2,n=0)=>rnd(Math.floor(i/s),Math.floor(j/s),Math.floor(k/s),n);
function longHair(H,add,h1,h2,low){add((x,y,z,i,j,k)=>{const X=Math.abs(x),t=tuft(i,j,k);const part=z>2?15.6-Math.pow(Math.max(0,X-.4),1.35)*.42:z>-1.8?mix(9,12,ss(-1.8,2,z)):1.5;const lock=X>5.7&&z>-3&&z<3.4&&y>1+t*2;if(y<part&&!lock)return 1;const up=ss(11,17,y)*(.9+t*.7);return H.skull(x,Math.max(y-up,.6),z,.75+t*.75)},tone(h1,h2),.8);
  if(low<0){const m=add((x,y,z,i,j,k)=>{const k2=cl((8-y)/24),w=mix(7.6,5,k2*k2)+Math.sin(y*.5)*.45,t=tuft(i,Math.floor(j/2),k,2,5);return Math.max((Math.pow(Math.pow(Math.abs(x)/w,2.6)+Math.pow(Math.abs(z+6.9)/2.1,2.6),1/2.6)-1)*2+t*.5,y-9,low+t*5-y)},tone(h1,h2),.85,{bb:[-9,low,-11,9,10,-3]});}}

// ---------- hair and face parts, chosen by name in actor({hair, beard, ...})
const HAIR_STYLES={
  short(H,add,c){add((x,y,z,i,j,k)=>{const line=z>3?14:z>-1.6?mix(11.5,14.4,ss(-1.6,3,z)):mix(4.5,6.5,ss(-6,-1.6,z));if(y<line&&!(Math.abs(x)>6&&z>-1.6&&z<1.2&&y>8.5))return 1;return H.skull(x,y,z,.7+tuft(i,j,k)*.7)},c,.8)},
  messy(H,add,c){add((x,y,z,i,j,k)=>{const line=z>3?12.6+rnd(i>>1,4,9)*2.8:z>-1.6?mix(10.5,13.5,ss(-1.6,3,z)):mix(3.6,5.4,ss(-6,-1.6,z));if(y<line&&!(Math.abs(x)>6&&z>-1.6&&z<1.8&&y>7))return 1;return H.skull(x,y-ss(12,16,y)*(.6+tuft(i,0,k,2,11)*3.4),z,.7+tuft(i,j,k,2,3)*1.5)},c,.85)},
  curly(H,add,c){add((x,y,z,i,j,k)=>{const line=z>3?13.6:z>-1.6?mix(8.5,13,ss(-1.6,3,z)):3;if(y<line)return 1;return H.skull(x,y,z,1.5+tuft(i,j,k,3,2)*1.9)},c,.9)},
  long(H,add,c,o){longHair(H,add,...c.pair,o.hairLength??-13)},
  bun(H,add,c){longHair(H,add,...c.pair,1);add((x,y,z,i,j,k)=>ell(x,y-14.5,z+8.4,3.4,3.4,2.9)+tuft(i,j,k)*.5,c,.8,{bb:[-6,9,-13,6,19,-4]})},
  braids(H,add,c){longHair(H,add,...c.pair,1);for(const s of[-1,1])add((x,y,z,i,j)=>Math.max(Math.hypot(x-s*7.6,z+1.5)-1.5-.4*Math.sin(y*1.9),y-6,-12-y),c,.7,{bb:[s>0?4:-11,-12,-5,s>0?11:-4,7,3]})},
  bald(H,add,c){add((x,y,z,i,j,k)=>z<1.6&&y>5.5&&y<12.5&&!(Math.abs(x)>5.5&&z>-1.8&&y<11.2)?H.skull(x,y,z,.6+tuft(i,j,k)*.9):1,c,.8)}};
const BEARDS={
  moustache(H,add,c){add((x,y,z,i,j,k)=>{const X=Math.abs(x);return ell(X-1.7,y-4.8+X*.2,z-6.9,2.2,.75,.95)+(tuft(i,j,k,1)-.5)*.25},[-6,2,4,6,7,9],c,.45,{sm:.5})},
  full(H,add,c){add((x,y,z,i,j,k)=>{const X=Math.abs(x);if(X<2.6&&y>1.9&&y<4.7&&z>3)return 1;const low=y<5+Math.max(0,X-4)*1.1&&z>-1.2,lip=X<3.4&&y>=4.7&&y<5.9&&z>3;return low||lip?H.skull(x,y+.5,z,.7+tuft(i,j,k,1)*.8):1},[-9,-3,-4,9,10,9],c,.55,{sm:.55,noise:.1,ao:.05})}};
// o.skin is the only thing needed. Clothes: shirt, pants, sleeve (length), buttons, jacket, skirt, wrap, shoe, watch.
// Body: fem, tall (about 1), bulk, belly, jaw. Face: hair, hairColor, beard, beardColor, brow, iris, lip, glasses, hat, hatColor.
export function actor(o){const hc=o.hairColor||'#1a1210',pair=[hc,sh(hc,1.45)],c=tone(...pair);c.pair=pair;const bc=tone(o.beardColor||hc,sh(o.beardColor||hc,1.35));
  if(!(HAIR_STYLES[o.hair||'short']))throw new Error(`No hair named "${o.hair}". Use: ${Object.keys(HAIR_STYLES).join(', ')}`);if(o.beard&&!BEARDS[o.beard])throw new Error(`No beard named "${o.beard}". Use: ${Object.keys(BEARDS).join(', ')}`);
  const fem=o.fem?{bulk:.98,jaw:.82,eyeS:1.18,ms:.82,my:3.2,sleeve:6}:{},skirt=o.skirt&&typeof o.skirt!=='function'?((x,y,z)=>Math.sin(Math.atan2(z,x)*9)>.6?sh(o.skirt,.85):o.skirt):o.skirt;
  const p=body({...fem,shirt:'#7c8a99',pants:'#39424f',brow:sh(hc,.9),...o,skirt,
    hair(h,H,add){HAIR_STYLES[o.hair||'short'](H,add,c,o);if(o.hat){const q=o.hatColor||'#33415c';
      add((x,y,z)=>y<13.2?1:H.skull(x,(y-13)*.82+13,z,1.5),()=>q,.7,{sm:.8,noise:.05,bb:[-10,12,-10,10,25,10]});if(o.hat==='cap')add((x,y,z)=>Math.max(ell(x,y-13.6,z-8,6.5,40,6.5),Math.abs(y-13.6)-.45,3-z),()=>sh(q,.8),.6,{sm:.8,bb:[-8,12,2,8,15,16]});else add((x,y,z)=>H.skull(x,y,z,2.7)>0||y<12.4||y>15?1:-1,()=>sh(q,1.25),.7,{sm:.4,bb:[-12,12,-12,12,16,12]})}},
    face(f,H,add){if(o.beard)BEARDS[o.beard](H,add,bc);if(o.glasses){const m=flat(o.glasses===true?'#1b1b1f':o.glasses,.4),bar=(x,y,z,w,h,d)=>{const b=cube(w*S,h*S,d*S,m);b.position.set(x*S,y*S,z*S);f.add(b)};for(const s of[-1,1]){for(const y of[8.1,13.1])bar(s*3.2,y,8.1,4.6,.5,.5);for(const x of[.9,5.5])bar(s*x,10.6,8.1,.5,4.6,.5);bar(s*7,11.4,4,.5,.5,8.4)}bar(0,11.2,8.1,1.6,.5,.5)}}});
  p.look=(x,y,roll=0)=>{p.neck.rotation.set(-y*.5,x*.5,roll*.5,'YXZ');p.head.rotation.set(-y*.5,x*.5,roll*.5,'YXZ')};
  p.sit=()=>{p.hips.position.y=(p.LEG/2+3)*S;p.leg(0,1.5,1.5);p.leg(1,1.5,1.5)};
  p.reset=()=>{p.root.visible=true;p.root.position.set(0,0,0);p.root.rotation.set(0,0,0);p.root.scale.setScalar(o.tall||1);p.hips.position.y=p.LEG*S;p.hips.rotation.set(0,0,0);p.chest.rotation.set(0,0,0);p.look(0,0);p.leg(0,0,0);p.leg(1,0,0);p.arm(0,.05,.1,.2);p.arm(1,.05,.1,.2)};
  p.reset();return p}

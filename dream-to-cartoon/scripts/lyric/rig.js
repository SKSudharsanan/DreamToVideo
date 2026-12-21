// Cartoon puppets for lyric videos. Heads come from a character sheet (cut_character.py) or are drawn in code;
// bodies, arms, hands and faces are always drawn in code, so expressions and lip-sync never break.
// Rig units: a head is about 400 wide, a person about 2370 tall. Part of dream-to-cartoon, see LICENSE.
const W=1920,H=1080,BEAT=60/SONG.bpm,B0=SONG.beat0;let C;
const TAU=Math.PI*2,cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),mix=(a,b,t)=>a+(b-a)*t;
const es=t=>{t=cl(t);return t*t*(3-2*t)},back=t=>{t=cl(t);const c=1.9;return 1+(c+1)*(t-1)**3+c*(t-1)**2};
const seg=(t,a,b)=>cl((t-a)/(b-a)),osc=(t,p=1,ph=0)=>Math.sin(((t-B0)/BEAT/p+ph)*TAU),bt=t=>(t-B0)/BEAT;
const pulse=(t,p=1)=>{const f=((bt(t)/p)%1+1)%1;return Math.pow(1-f,2.2)};
const rnd=n=>{const x=Math.sin(n*127.1+311.7)*43758.5453;return x-Math.floor(x)};
const LOOK={ink:'#120d0c',line:1,vignette:.4,...SONG.look},INK=LOOK.ink;let SK='#c8783c',SKD='#a4552a';// skin colours of the person being drawn
const IMG={};
function P(f){const p=new Path2D();f(p);return p}
function ink(p,fill,lw=12){C.lineJoin=C.lineCap='round';if(lw){C.strokeStyle=INK;C.lineWidth=lw*2*LOOK.line;if(LOOK.line)C.stroke(p)}if(fill){C.fillStyle=fill;C.fill(p)}}
function at(x,y,r,sx,sy,f){C.save();C.translate(x,y);if(r)C.rotate(r);C.scale(sx,sy);f();C.restore()}
const ell=(x,y,a,b,r=0)=>P(p=>p.ellipse(x,y,a,b,r,0,TAU));
const poly=(a)=>P(p=>{a.forEach((q,i)=>i?p.lineTo(...q):p.moveTo(...q));p.closePath()});
const rr=(x,y,w,h,r)=>P(p=>p.roundRect(x,y,w,h,r));
function taper(x0,y0,w0,x1,y1,w1){const a=Math.atan2(y1-y0,x1-x0),n=a+Math.PI/2,c=Math.cos(n),s=Math.sin(n);
 return P(p=>{p.arc(x0,y0,w0/2,n,n+Math.PI);p.arc(x1,y1,w1/2,n+Math.PI,n+TAU);p.closePath()})}
function limb(ps,fill,shade){ // joined tapered pieces with one outline
 ps.forEach(p=>ink(p,null,12));ps.forEach(p=>{C.fillStyle=fill;C.fill(p)});
 if(shade)ps.forEach(p=>{C.save();C.clip(p);C.translate(-22,4);C.strokeStyle=shade;C.lineWidth=26;C.stroke(p);C.restore()})}
function hand(k){ // +y is away from the arm, thumb on +x
 const F=(x0,y0,x1,y1,w)=>taper(x0,y0,w,x1,y1,w*.86);let f;
 if(k=='open')f=[ell(0,48,46,50),F(-32,72,-56,140,27),F(-11,82,-18,163,28),F(12,82,20,160,28),F(32,70,54,134,26),F(34,40,84,60,28)];
 else if(k=='point')f=[ell(0,46,45,46),F(-22,70,-30,86,30),F(0,76,0,92,30),F(26,60,34,176,28),F(34,34,60,70,27)];
 else if(k=='fist'||k=='mic')f=[rr(-46,6,92,92,34)];
 else f=[ell(0,46,42,48),F(-26,72,-30,126,26),F(-6,80,-7,144,27),F(14,78,16,138,27),F(30,66,34,116,25),F(30,34,56,76,26)];
 if(k=='mic')at(8,52,0,1,1,()=>{ink(rr(-60,-14,150,30,12),'#2a2a33',9);ink(ell(-88,0,44,42),'#9aa1ad',9);ink(ell(-88,0,30,28),'#c9ced6',0)});
 limb(f,SK);
 if(k=='fist'||k=='mic'){C.strokeStyle=INK;C.lineWidth=7;for(const x of[-20,4,26]){C.beginPath();C.moveTo(x,40);C.lineTo(x-2,88);C.stroke()}}
 if(k=='flower'){at(4,50,Math.PI,1,1,()=>{ink(rr(-8,-150,16,210,8),'#3f8f3a',7);for(let i=0;i<6;i++)ink(ell(Math.cos(i)*30,-170+Math.sin(i)*30,30,30),'#e2264d',6);ink(ell(0,-170,24,24),'#ff6b81',0)});limb([rr(-46,20,92,72,30)],SK)}
}
function arm(side,sx,sy,a,cfg){ // a=[shoulder, elbow, hand, handRot]; 0=down, + = outward
 const u=cfg.u,f=cfg.f,A=a[0],B=a[0]+a[1],ex=sx+side*Math.sin(A)*u,ey=sy+Math.cos(A)*u,wx=ex+side*Math.sin(B)*f,wy=ey+Math.cos(B)*f;
 at(wx,wy,-side*(B+(a[3]||0)),-side,1,()=>hand(a[2]||'rest'));
 limb([taper(sx,sy,cfg.w*1.02,ex,ey,cfg.w*.86),taper(ex,ey,cfg.w*.86,wx,wy,cfg.w*.6)],SK,SKD);
 const k=cfg.sl,mx=sx+side*Math.sin(A)*k,my=sy+Math.cos(A)*k;
 const s=taper(sx,sy,cfg.w*1.55,mx,my,cfg.w*1.5);
 C.save();const nx=Math.cos(A)*side,ny=-Math.sin(A);
 const q=P(p=>{const w0=cfg.w*.78,w1=cfg.w*.82;p.moveTo(sx-nx*w0,sy-ny*w0);p.lineTo(mx-nx*w1,my-ny*w1);p.quadraticCurveTo(mx+side*Math.sin(A)*14,my+Math.cos(A)*14,mx+nx*w1,my+ny*w1);p.lineTo(sx+nx*w0,sy+ny*w0);p.arc(sx,sy,w0,Math.atan2(ny,nx),Math.atan2(-ny,-nx),side>0);p.closePath()});
 ink(q,cfg.cloth);C.clip(q);C.translate(-20,-8);C.strokeStyle=cfg.shade;C.lineWidth=26;C.stroke(q);C.restore();
 C.fillStyle=cfg.cloth;C.fill(ell(sx-side*cfg.w*.42,sy+cfg.w*.12,cfg.w*.62,cfg.w*.6));
}
function leg(side,a,o,lift=0){const x0=side*92,y0=-10,u=480,f=470,A=a[0],B=a[0]+a[1];
 const kx=x0+side*Math.sin(A)*u,ky=y0+Math.cos(A)*u,fx=kx+side*Math.sin(B)*f,fy=ky+Math.cos(B)*f;
 at(fx,fy,-side*B*.35,side,1,()=>{ink(P(p=>{p.moveTo(-62,-20);p.lineTo(64,-20);p.quadraticCurveTo(84,26,150,48);p.quadraticCurveTo(182,66,170,92);p.lineTo(-62,92);p.quadraticCurveTo(-82,40,-62,-20)}),o.shoe||'#4a342c');ink(rr(-66,78,238,20,8),'#8d7a6b',0)});
 limb([taper(x0,y0,196,kx,ky,168),taper(kx,ky,168,fx,fy,142)],o.pants||'#27435a',o.pantsShade||'#1a2e42');return fy}
function eye(x,y,w,h,o,ir,lash){ // o.open 0..1, o.lx, o.ly, o.sq smile-squint
 const op=o.open??1;if(op<.12||o.happy){C.strokeStyle=INK;C.lineWidth=11;C.lineCap='round';C.beginPath();const k=o.happy?-1:1;C.moveTo(x-w,y+4*-k);C.quadraticCurveTo(x,y+4+k*h*.95,x+w,y+4*-k);C.stroke();return}
 if(o.heart){heart(x,y,h*(1.35+.3*(o.heart-1)),'#ff1f4b',5);return}
 const e=P(p=>{p.moveTo(x-w,y+4);p.bezierCurveTo(x-w*.6,y-h*1.35*op,x+w*.6,y-h*1.35*op,x+w,y+4);p.bezierCurveTo(x+w*.6,y+h*1.15,x-w*.6,y+h*1.15,x-w,y+4)});
 C.fillStyle='#fff';C.fill(e);C.save();C.clip(e);const ix=x+(o.lx||0)*w*.42,iy=y+(o.ly||0)*h*.4,R=(o.pin?.42:.8)*h;
 {
 C.fillStyle=ir;C.beginPath();C.arc(ix,iy,R,0,TAU);C.fill();C.fillStyle='#1a0c08';C.beginPath();C.arc(ix,iy,R*.55,0,TAU);C.fill();C.fillStyle='#fff';C.beginPath();C.arc(ix+R*.35,iy-R*.4,R*.26,0,TAU);C.fill()}C.restore();
 C.strokeStyle=INK;C.lineCap='round';C.lineWidth=9;C.beginPath();C.moveTo(x-w,y+4);C.bezierCurveTo(x-w*.6,y-h*1.35*op,x+w*.6,y-h*1.35*op,x+w,y+4);C.stroke();C.lineWidth=4;C.beginPath();C.moveTo(x-w,y+4);C.bezierCurveTo(x-w*.6,y+h*1.15,x+w*.6,y+h*1.15,x+w,y+4);C.stroke();
 if(lash){C.lineWidth=9;C.beginPath();C.moveTo(x+lash*w*.85,y-2);C.lineTo(x+lash*w*1.3,y-14);C.stroke()}
 if(op<.8){C.strokeStyle=SKD;C.lineWidth=4;C.beginPath();C.moveTo(x-w*.8,y-h*.5);C.quadraticCurveTo(x,y-h*1.4,x+w*.8,y-h*.5);C.stroke()}}
function brow(x,y,w,sd,b,th){const r=b.r||0,a=-(b.a||0)*sd;at(x,y-r*26,a,sd,1,()=>{ink(P(p=>{p.moveTo(-w*.95,-6);p.quadraticCurveTo(-w*.2,-th*1.5,w*.98,th*1.1);p.quadraticCurveTo(w*.2,-th*.1,-w*.95,th*.85);p.quadraticCurveTo(-w*1.12,3,-w*.95,-6)}),'#1a1210',3)})}
function mouth(x,y,w,m,lip){const o=cl(m.o||0),s=m.s??.4;w*=(m.w||1)*(1-.22*o);C.lineCap='round';
 if(o<.08){C.strokeStyle=lip?'#6e2620':INK;C.lineWidth=lip?9:8;C.beginPath();C.moveTo(x-w,y-s*12);C.quadraticCurveTo(x,y+s*30,x+w,y-s*12);C.stroke();if(lip){C.strokeStyle='#b5523c';C.lineWidth=10;C.beginPath();C.moveTo(x-w*.45,y+s*12+13);C.quadraticCurveTo(x,y+s*18+17,x+w*.45,y+s*12+13);C.stroke()}return}
 const h=16+o*56,p=P(p=>{p.moveTo(x-w,y-s*14);p.quadraticCurveTo(x,y-6+s*4,x+w,y-s*14);p.bezierCurveTo(x+w*.95,y+h*.9,x+w*.45,y+h,x,y+h);p.bezierCurveTo(x-w*.45,y+h,x-w*.95,y+h*.9,x-w,y-s*14)});
 ink(p,'#4a1016',lip?0:5);C.save();C.clip(p);C.fillStyle='#fff';C.fillRect(x-w,y-20,w*2,20+Math.min(15,h*.3));C.fillStyle='#d9575f';C.beginPath();C.ellipse(x,y+h+4,w*.62,h*.45,0,0,TAU);C.fill();C.restore();
 C.strokeStyle=lip?'#8a3530':INK;C.lineWidth=lip?9:6;C.stroke(p)}
// default heads, used when a character has no head image
function codeHead(ch){const hc=ch.hair||'#241a18',long=ch.hairStyle=='long';
 if(long)for(const k of[-1,1])ink(P(p=>{p.moveTo(k*205,-330);p.bezierCurveTo(k*250,-120,k*262,60,k*214,190);p.quadraticCurveTo(k*160,214,k*120,176);p.quadraticCurveTo(k*166,40,k*120,-140);p.closePath()}),hc);
 for(const k of[-1,1])ink(ell(k*192,-225,34,56),k<0?SKD:SK,10);
 ink(P(p=>{p.moveTo(-178,-400);p.bezierCurveTo(-200,-160,-150,0,0,8);p.bezierCurveTo(150,0,200,-160,178,-400);p.bezierCurveTo(120,-520,-120,-520,-178,-400)}),SK,11);
 C.save();C.beginPath();C.moveTo(-178,-400);C.bezierCurveTo(-200,-160,-150,0,0,8);C.bezierCurveTo(-110,-40,-150,-180,-140,-400);C.closePath();C.fillStyle=SKD;C.globalAlpha=.6;C.fill();C.restore();
 ink(P(p=>{p.moveTo(-196,-290);p.bezierCurveTo(-240,-600,240,-610,196,-290);p.quadraticCurveTo(180,-360,150,-400);p.quadraticCurveTo(40,-360,-60,-424);p.quadraticCurveTo(-150,-390,-196,-290)}),hc,11);
 if(ch.beard){ink(P(p=>{p.moveTo(-176,-220);p.bezierCurveTo(-170,-40,-90,14,0,16);p.bezierCurveTo(90,14,170,-40,176,-220);p.quadraticCurveTo(130,-120,96,-150);p.lineTo(-96,-150);p.quadraticCurveTo(-130,-120,-176,-220)}),hc,4);C.fillStyle=SK;C.fill(rr(-72,-136,144,82,34))}
 C.strokeStyle=INK;C.lineWidth=7;C.lineCap='round';C.beginPath();C.moveTo(10,-268);C.quadraticCurveTo(34,-190,24,-178);C.quadraticCurveTo(4,-166,-14,-176);C.stroke()}
const FACE0={joint:[0,0],eyes:[[-80,-250],[80,-250]],eyeSize:[43,31],brows:[[-82,-312],[82,-312]],browSize:[50,15],mouth:[0,-112,54],ears:[[-192,-190],[192,-190]]};
function head(ch,f){const g={...FACE0,...ch},J=g.joint,X=x=>x-J[0],Y=y=>y-J[1],e=f.eye||{},b=f.brow||{},[ew,eh]=g.eyeSize,[bw,bh]=g.browSize;
 if(ch.head)C.drawImage(IMG[ch.head],-J[0],-J[1]);else codeHead(ch);
 g.eyes.forEach((q,i)=>eye(X(q[0]),Y(q[1]),ew,eh,e,ch.iris||'#6a3418',ch.lashes?(i?1:-1):0));
 g.brows.forEach((q,i)=>brow(X(q[0]),Y(q[1]),bw,i?1:-1,b,bh));
 mouth(X(g.mouth[0]),Y(g.mouth[1]),g.mouth[2],f.mouth||{},ch.lips);
 const[E0,E1]=g.eyes;
 if(f.blush){C.globalAlpha=f.blush*.5;C.fillStyle='#ff4a4a';C.fill(ell(X(E0[0]-26),Y(E0[1]+66),30,17));C.fill(ell(X(E1[0]+26),Y(E1[1]+66),30,17));C.globalAlpha=1}
 if(f.tear){C.fillStyle='#9fe0ff';[E0,E1].forEach((q,i)=>{const d=(f.tear*1.7+i*.5)%1;C.fill(ell(X(q[0]),Y(q[1]+36+d*90),8,14))})}
 if(f.sweat){C.fillStyle='#9fe0ff';for(let i=0;i<3;i++)C.fill(ell(X(E0[0]-100+i*8),Y(E0[1]-140+i*46),9,15,.3))}
 if(f.earphones)g.ears.forEach((q,i)=>{if(f.earphones=='left'&&i)return;ink(ell(X(q[0]),Y(q[1]),13,14),'#fff',4);ink(rr(X(q[0])-6,Y(q[1])+4,12,38,6),'#fff',4)})}
// person('hero',{x,y,s,...}): x = centre, y = ground line, s = size (0.4 full body, 0.6 waist-up, 0.8 close-up).
// If y > 1200 the feet are off screen and the head is kept inside the frame.
function person(k,o){const ch=CAST[k];SK=ch.skin||'#c8783c';SKD=ch.skinShade||'#a4552a';o={...o};if(LOOK.body=='stick')stick(ch,o);else if(ch.body=='dress')dressed(ch,o);else shirted(ch,o)}
function shirted(ch,o){if(o.y>1200)o.y=Math.max(o.y,2375*o.s+45);const c={u:330,f:300,w:94,sl:215,cloth:o.cloth||ch.cloth||'#3f8fc9',shade:o.clothShade||ch.clothShade||'#2c6796'};
 at(o.x,o.y,o.rot||0,o.s*(o.flip?-1:1)*(o.sx||1),o.s*(o.sy||1),()=>{
 const ll=o.legL||[.04,-.02],lr=o.legR||[.04,-.02],d=a=>Math.cos(a[0])*480+Math.cos(a[0]+a[1])*470+82;
 C.translate(o.dx||0,-Math.max(d(ll),d(lr))-(o.jump||0));
 if(!o.nolegs){leg(-1,ll,ch);leg(1,lr,ch)}
 C.rotate(o.lean||0);
 const T=P(p=>{p.moveTo(-105,-742);p.lineTo(-196,-706);p.quadraticCurveTo(-232,-640,-216,-520);p.lineTo(-216,18);p.quadraticCurveTo(0,58,216,18);p.lineTo(216,-520);p.quadraticCurveTo(232,-640,196,-706);p.lineTo(105,-742);p.closePath()});
 ink(T,c.cloth);C.save();C.clip(T);C.fillStyle=c.shade;C.beginPath();C.moveTo(-240,-760);C.lineTo(-170,-700);C.quadraticCurveTo(-190,-200,-150,60);C.lineTo(-240,60);C.fill();C.strokeStyle='#3b3432';C.lineWidth=5;C.beginPath();C.moveTo(-90,-440);C.quadraticCurveTo(10,-456,100,-438);C.stroke();C.restore();
 const A=()=>{arm(-1,-190,-640,o.armL||[.12,-.1],c);arm(1,190,-640,o.armR||[.12,-.1],c)};
 const N=()=>{ink(P(p=>{p.moveTo(-88,-850);p.lineTo(-92,-752);p.quadraticCurveTo(0,-668,92,-752);p.lineTo(88,-850)}),SK,11);C.fillStyle=SKD;C.beginPath();C.moveTo(-84,-850);C.lineTo(-84,-790);C.quadraticCurveTo(0,-735,84,-790);C.lineTo(84,-850);C.fill()};
 const HD=()=>at(o.hx||0,-800+(o.hy||0),o.hr||0,1,1,()=>head(ch,o.face||{}));
 N();if(o.front){HD();A()}else{A();HD()}
 })}
function dressed(ch,o){if(o.y>1200)o.y=Math.max(o.y,2165*o.s+60);const pk=o.cloth||ch.cloth||'#f2b84b',pd=o.clothShade||ch.clothShade||'#cf8f2a',c={u:290,f:270,w:72,sl:165,cloth:pk,shade:pd};
 at(o.x,o.y,o.rot||0,o.s*(o.flip?-1:1),o.s*(o.sy||1),()=>{C.translate(0,-1010-(o.jump||0));const sw=o.sway||0,st=o.step||0;
 for(const k of[-1,1])at(k*95+sw*20,925-(Math.max(0,k*st)*46),0,k,1,()=>{ink(P(p=>{p.moveTo(-50,-60);p.lineTo(44,-60);p.quadraticCurveTo(100,30,112,60);p.lineTo(-52,60);p.closePath()}),'#f4f4f4',11);ink(rr(-54,48,170,18,8),ch.shoe||'#ff6f91',0)});
 const D=P(p=>{p.moveTo(-84,-612);p.lineTo(-150,-590);p.quadraticCurveTo(-176,-500,-150,-430);p.quadraticCurveTo(-118,-280,-150,-160);p.quadraticCurveTo(-240,300,-310+sw*60,860);p.quadraticCurveTo(sw*60,960,310+sw*60,860);p.quadraticCurveTo(240,300,150,-160);p.quadraticCurveTo(118,-280,150,-430);p.quadraticCurveTo(176,-500,150,-590);p.lineTo(84,-612);p.closePath()});
 ink(D,pk);C.save();C.clip(D);C.fillStyle=pd;C.beginPath();C.moveTo(-200,-640);C.quadraticCurveTo(-110,-200,-190,100);C.quadraticCurveTo(-230,500,-250+sw*60,980);C.lineTo(-400,980);C.fill();
 for(const q of[-60,130]){C.beginPath();C.moveTo(q,120);C.quadraticCurveTo(q+10,500,q-24+sw*60,960);C.lineTo(q+40+sw*60,960);C.quadraticCurveTo(q+20,500,q,120);C.fill()}
 C.strokeStyle=ch.trim||'#fff2c4';C.lineWidth=26;C.beginPath();C.moveTo(-330+sw*60,826);C.quadraticCurveTo(sw*60,926,330+sw*60,826);C.stroke();C.restore();
 ink(P(p=>{p.moveTo(-58,-720);p.lineTo(-62,-640);p.quadraticCurveTo(-88,-626,-92,-612);p.quadraticCurveTo(-60,-505,0,-500);p.quadraticCurveTo(60,-505,92,-612);p.quadraticCurveTo(88,-626,62,-640);p.lineTo(58,-720)}),SK,10);C.fillStyle=SKD;C.beginPath();C.moveTo(-54,-720);C.lineTo(-56,-668);C.quadraticCurveTo(0,-640,56,-668);C.lineTo(54,-720);C.fill();
 const A=()=>{arm(-1,-142,-540,o.armL||[.14,-.1],c);arm(1,142,-540,o.armR||[.14,-.1],c)},HD=()=>at(o.hx||0,-672+(o.hy||0),o.hr||0,1,1,()=>head(ch,o.face||{}));
 if(o.front){HD();A()}else{A();HD()}if(o.phone)at(o.phone[0],o.phone[1],o.phone[2]||0,1,1,()=>{ink(rr(-42,-76,84,152,14),'#20242e',8);ink(rr(-34,-64,68,128,6),'#7fd4ff',0)})
 })}
// whole-figure cut-out that hops to the beat (background dancers): put its PNG in SONG.images
function buddy(k,x,y,s,t,ph=0){const im=IMG[k],b=osc(t,2,ph),h=Math.abs(osc(t,2,ph+.25));at(x,y-h*46*s,b*.09,s*(Math.floor(bt(t)/8+ph)%2?1:-1),s*(1+(.5-h)*.07),()=>{C.transform(1,0,-b*.13,1,0,0);C.drawImage(im,-im.width/2,-im.height+20)})}
function heart(x,y,r,col='#ff2d55',lw=7,face){at(x,y,0,r/50,r/50,()=>{const p=P(p=>{p.moveTo(0,46);p.bezierCurveTo(-80,-10,-50,-62,-18,-46);p.quadraticCurveTo(-4,-40,0,-24);p.quadraticCurveTo(4,-40,18,-46);p.bezierCurveTo(50,-62,80,-10,0,46)});ink(p,col,lw*50/r);C.save();C.globalAlpha*=.55;C.fillStyle='#fff';C.beginPath();C.ellipse(-24,-26,8,13,.6,0,TAU);C.fill();C.restore();if(face)face()})}

// stick figure with the same options as a full person. Told apart by hair, cloth colour (scarf) or hat.
function stickFace(ch,f){if(LOOK.board=='black')ch={...ch,hair:INK};const e=f.eye||{},b=f.brow||{},w=LOOK.line*16,ln=(...q)=>{C.beginPath();C.moveTo(q[0],q[1]);q.length>4?C.quadraticCurveTo(q[2],q[3],q[4],q[5]):C.lineTo(q[2],q[3]);C.stroke()};
 C.strokeStyle=INK;C.lineWidth=w;C.lineCap=C.lineJoin='round';
 if(ch.hairStyle=='long'){C.strokeStyle=ch.hair||INK;C.lineWidth=w*1.5;for(const k of[-1,1])for(const d of[0,34])ln(k*(150-d*.3),-300,k*(236-d),-120,k*(196-d),70);C.strokeStyle=INK;C.lineWidth=w}
 const h=ell(0,-215,185,195);C.fillStyle=LOOK.paper||'#fff';C.fill(h);C.stroke(h);
 C.strokeStyle=ch.hair||INK;C.lineWidth=w*1.4;if(ch.hairStyle=='long'){ln(-160,-300,-60,-450,0,-392);ln(0,-392,70,-450,160,-300)}else for(let i=-2;i<3;i++)ln(i*44,-400+Math.abs(i)*12,i*58,-452+Math.abs(i)*16);
 if(ch.hat){ink(rr(-150,-560,300,170,24),ch.hat,w/2);ink(rr(-220,-410,440,40,20),ch.hat,w/2)}
 C.strokeStyle=INK;C.lineWidth=w*.8;for(const k of[-1,1]){const x=k*66+(e.lx||0)*20,y=-245+(e.ly||0)*16,op=e.open??1;
  if(e.heart)heart(k*66,-245,34*(1+.3*(e.heart-1)),'#ff1f4b',4);else if(e.happy||op<.12)ln(k*66-30,-238,k*66,e.happy?-278:-218,k*66+30,-238);else{C.fillStyle=INK;C.fill(ell(x,y,e.pin?9:17,e.pin?9:26*op))}
  const r=(b.r||0)*22,a=-(b.a||0)*60;ln(k*66-34,-306-r+(k<0?1:-1)*-a*.5*-1,k*66+34,-306-r+(k<0?-1:1)*-a*.5*-1)}
 mouth(0,-140,56,f.mouth||{});if(f.blush){C.globalAlpha=f.blush*.4;C.fillStyle='#ff4a4a';for(const k of[-1,1])C.fill(ell(k*120,-185,28,16));C.globalAlpha=1}
 if(f.tear||f.sweat){C.fillStyle='#4aa8e8';for(const k of[-1,1])C.fill(ell(k*76,-200+((f.tear||0)*1.7+k*.25+1)%1*90,9,16))}
 if(f.earphones){C.strokeStyle=INK;C.lineWidth=w;C.beginPath();C.arc(0,-230,206,Math.PI*1.08,Math.PI*1.92);C.stroke();for(const k of[-1,1])ink(ell(k*200,-205,26,44),ch.cloth||'#ff5d5d',w/2)}}
function stick(ch,o){const dress=ch.body=='dress';if(o.y>1200)o.y=Math.max(o.y,2330*o.s+(ch.hat?110*o.s:0)+45);const w=LOOK.line*24,col=o.cloth||ch.cloth;
 at(o.x,o.y,o.rot||0,o.s*(o.flip?-1:1),o.s*(o.sy||1),()=>{const ll=o.legL||[.12,-.04],lr=o.legR||[.12,-.04],D=a=>Math.cos(a[0])*480+Math.cos(a[0]+a[1])*500;
 C.translate(o.dx||0,-Math.max(D(ll),D(lr))-(o.jump||0));const L=(q,c=INK,z=w)=>{C.strokeStyle=c;C.lineWidth=z;C.lineCap=C.lineJoin='round';C.beginPath();q.forEach((p,i)=>i?C.lineTo(...p):C.moveTo(...p));C.stroke()};
 for(const[k,a]of[[-1,ll],[1,lr]]){const x=k*Math.sin(a[0])*480,y=Math.cos(a[0])*480,X=x+k*Math.sin(a[0]+a[1])*500,Y=y+Math.cos(a[0]+a[1])*500;L([[0,0],[x,y],[X,Y],[X+k*80,Y]])}
 C.rotate(o.lean||0);L([[0,0],[0,-800]]);
 if(dress){const p=poly([[0,-640],[250+(o.sway||0)*50,330],[-250+(o.sway||0)*50,330]]);C.fillStyle=LOOK.board?LOOK.paper:col||LOOK.paper;C.fill(p);C.strokeStyle=LOOK.board&&col?col:INK;C.lineWidth=w;C.stroke(p)}
 else if(col)L([[-52,-742],[0,-712],[52,-742],[0,-712],[46,-560]],col,w*1.9);
 const A=()=>{for(const[k,a]of[[-1,o.armL||[.35,.1]],[1,o.armR||[.35,.1]]]){const x=k*Math.sin(a[0])*330,y=-650+Math.cos(a[0])*330,g=a[0]+a[1],X=x+k*Math.sin(g)*330,Y=y+Math.cos(g)*330;L([[0,-650],[x,y],[X,Y]]);
  if(a[2]=='mic'){L([[X-k*20,Y+60],[X-k*50,Y-60]],INK,w*1.3);ink(ell(X-k*60,Y-100,44,48),LOOK.paper||'#fff',w/3)}
  else if(a[2]=='flower'){L([[X,Y+60],[X,Y-120]],'#3f9a4c',w*.8);ink(ell(X,Y-160,50,46),'#ff3b5c',w/3)}
  else if(a[2]=='open'||a[2]=='point'){for(const d of a[2]=='open'?[-.5,0,.5]:[0])L([[X,Y],[X+k*Math.sin(g+d)*80,Y+Math.cos(g+d)*80]],INK,w*.75)}
  else{C.fillStyle=INK;C.fill(ell(X,Y,w*.95,w*.95))}}};
 const HD=()=>at(o.hx||0,-790+(o.hy||0),o.hr||0,1,1,()=>stickFace(ch,o.face||{}));if(o.front){HD();A()}else{A();HD()}})}

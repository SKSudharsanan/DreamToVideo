// Expressions, dance moves, props and effects for lyric videos.
// F = singing faces (mouth follows the voice), G = faces for people who are not singing.
const DARK=(a,c='#000')=>{C.save();C.setTransform(1,0,0,1,0,0);C.globalAlpha=a;C.fillStyle=c;C.fillRect(0,0,W,H);C.restore()};
let MO=0;// singing mouth amount
const sing=(s=.5,w=1)=>({o:MO,s,w}),blink=(t,k=0)=>((t+k)%3.1<.12?0:1);
const F={happy:(t,x={})=>({eye:{open:blink(t),...x},brow:{r:.3+pulse(t)*.3},mouth:sing(.8)}),
 plead:(t,x={})=>({eye:{open:blink(t),ly:-.15,...x},brow:{r:.45,a:-.36},mouth:sing(-.3)}),
 sad:(t,x={})=>({eye:{open:.72*blink(t),ly:.4,...x},brow:{r:.15,a:-.42},mouth:sing(-.6)}),
 love:(t)=>({eye:{heart:1+pulse(t)},brow:{r:.6},mouth:sing(1),blush:1}),
 dizzy:(t)=>({eye:{pin:1,lx:Math.cos(t*9),ly:Math.sin(t*9)},brow:{r:.6,a:-.1},mouth:sing(1),blush:.8}),
 think:(t,x={})=>({eye:{open:blink(t),lx:.7,ly:-.7,...x},brow:{r:.2,a:.12},mouth:sing(-.2)}),
 scared:(t)=>({eye:{pin:1},brow:{r:.9,a:-.4},mouth:{o:Math.max(MO,.25),s:-.9},sweat:1})};
const G={vibe:(t)=>({eye:{happy:1},brow:{r:.3},mouth:{o:0,s:1},blush:.4}),calm:(t,x={})=>({eye:{open:blink(t,1),...x},brow:{},mouth:{o:0,s:.5}}),
 laugh:(t)=>({eye:{happy:1},brow:{r:.5},mouth:{o:.55+.35*osc(t,.5),s:1},blush:.7}),
 glare:(t)=>({eye:{open:.72,ly:.1},brow:{a:.42,r:-.35},mouth:{o:0,s:-1}}),what:(t)=>({eye:{open:1.12*blink(t),lx:-.3},brow:{r:.9},mouth:{o:.3,s:.2,w:.6}})};
// dance: list of poses, one per `per` beats, eased with overshoot
const POSES=[{a:[2.5,.35,'open'],b:[.5,1.9,'point'],l:-.08,h:-.1,x:-24},{a:[.6,1.7,'fist'],b:[2.55,.3,'open'],l:.08,h:.12,x:24},{a:[1.45,1.35,'fist'],b:[1.45,1.35,'fist'],l:-.05,h:.08,x:-16},{a:[1.5,.1,'open'],b:[1.5,.1,'open'],l:.06,h:-.08,x:16},{a:[2.2,-.9,'point'],b:[.35,1.2,'fist'],l:-.1,h:-.12,x:-26},{a:[.35,1.2,'fist'],b:[2.2,-.9,'point'],l:.1,h:.12,x:26}];
const SOFT=[{a:[.5,1.9,'open'],b:[1.1,.4,'open'],l:-.05,h:-.07,x:-12},{a:[.35,.4,'rest'],b:[1.5,.35,'open'],l:.04,h:.07,x:10},{a:[1.1,.4,'open'],b:[.5,1.9,'open'],l:.05,h:.07,x:12},{a:[1.5,.35,'open'],b:[.35,.4,'rest'],l:-.04,h:-.07,x:-10}];
function dance(t,per=2,set=POSES,ph=0){const q=bt(t)/per+ph,i=Math.floor(q),k=back(cl((q-i)*per/1.1)),n=set.length,A=set[((i-1)%n+n)%n],B=set[(i%n+n)%n],m=(a,b)=>mix(a,b,k),p=pulse(t);
 const kn=.09+.13*(1-p)*(per<=2?1:.4);return{armL:[m(A.a[0],B.a[0]),m(A.a[1],B.a[1]),k>.4?B.a[2]:A.a[2]],armR:[m(A.b[0],B.b[0]),m(A.b[1],B.b[1]),k>.4?B.b[2]:A.b[2]],lean:m(A.l,B.l),hr:m(A.h,B.h)*1.2,dx:m(A.x,B.x),legL:[kn+.05,-kn*1.7],legR:[kn+.05,-kn*1.7],hy:-p*10+8}}
const sway=(t,x={})=>({armL:[.25+.1*osc(t,2),.5+.2*osc(t,2,.2),'rest'],armR:[.25-.1*osc(t,2),.5-.2*osc(t,2,.2),'rest'],hr:.07*osc(t,2),sway:.35*osc(t,2),jump:8*Math.abs(osc(t,2)),step:osc(t,2),face:G.vibe(t),...x});
function hearts(t,x,y,n=9,sp=1,w=500){for(let i=0;i<n;i++){const f=(t*.33*sp+rnd(i))%1;C.globalAlpha=Math.sin(f*Math.PI);heart(x+(rnd(i+3)-.5)*w+Math.sin(t*2+i)*24,y-f*620,20+rnd(i+8)*26,['#ff2d55','#ff7aa2','#ffb03a'][i%3],5)}C.globalAlpha=1}
function note(x,y,s,r=0,c='#fff'){at(x,y,r,s,s,()=>{ink(P(p=>{p.ellipse(-14,20,15,11,-.4,0,TAU);p.rect(-2,-44,7,64)}),null,4);C.fillStyle=c;C.fill(ell(-14,20,15,11,-.4));C.fillRect(-2,-44,7,64);C.fill(P(p=>{p.moveTo(4,-44);p.quadraticCurveTo(34,-28,26,2);p.quadraticCurveTo(22,-18,4,-22)}))})}
function notes(t,x,y,n=5,c='#fff'){x+=60;for(let i=0;i<n;i++){const f=(t*.4+i/n)%1;C.globalAlpha=Math.sin(f*Math.PI);note(x+Math.sin(f*5+i)*50+(i-n/2)*30,y-f*260,1+.3*rnd(i),Math.sin(t*3+i)*.3,c)}C.globalAlpha=1}
function qm(t,n,cx,cy,rx,ry,col){for(let i=0;i<n;i++){const a=i/n*TAU+t*.35,x=cx+Math.cos(a)*rx,y=cy+Math.sin(a)*ry;at(x,y,Math.sin(t*2+i)*.3,1,1,()=>{C.font=`800 ${100+50*rnd(i)}px Song`;C.textAlign='center';C.lineWidth=16;C.lineJoin='round';C.strokeStyle=INK;C.strokeText('?',0,30);C.fillStyle=col||['#ffd23f','#ff5d8f','#5de0e6'][i%3];C.fillText('?',0,30)})}}
function rays(t,x,y,n,c,a=.2,sp=.15){C.save();C.globalAlpha=a;C.fillStyle=c;C.translate(x,y);C.rotate(t*sp);for(let i=0;i<n;i++){C.rotate(TAU/n);C.beginPath();C.moveTo(0,0);C.lineTo(2400,-TAU/n*600);C.lineTo(2400,TAU/n*600);C.fill()}C.restore()}
function rainfx(t,n=150){C.strokeStyle='#bfe0ff88';C.lineWidth=4;C.beginPath();for(let i=0;i<n;i++){const x=rnd(i)*2100-60,y=((rnd(i+7)+t*(1.5+rnd(i+2)*.7))%1)*1250-90;C.moveTo(x,y);C.lineTo(x-14,y+62)}C.stroke()}
const cam=(z,x=960,y=540)=>{C.translate(960,540);C.scale(z,z);C.translate(-x,-y)};
const bubble=(x,y,w,h,k,tx,ty)=>{at(x,y,0,k,k,()=>{ink(P(p=>{p.ellipse(0,0,w,h,0,0,TAU)}),null,9);ink(poly([[tx-24,h*.7],[tx+34,h*.7],[tx+ty,h*1.6]]),'#fff',9);C.fillStyle='#fff';C.fill(ell(0,0,w,h))})};
function word(s,x,y,sz,c,r=0,k=1,ol=INK){at(x,y,r,k,k,()=>{C.font=`800 ${sz}px Song`;C.textAlign='center';C.lineJoin='round';C.lineWidth=sz*.2;C.strokeStyle=ol||INK;C.strokeText(s,0,0);C.fillStyle=c;C.fillText(s,0,0)})}
function confetti(t){for(let i=0;i<70;i++){const f=(rnd(i)+t*(.16+.1*rnd(i+3)))%1;at(rnd(i+11)*2000+Math.sin(t*2+i)*40,f*1200-60,t*3+i,1,Math.cos(t*5+i),()=>{C.fillStyle=['#ff2d7a','#ffd23f','#28d7e6','#8a5cff','#fff'][i%5];C.fillRect(-9,-14,18,28)})}}

// Lyrics on top of the scene: each word pops in and turns yellow as it is sung; optional translation line below.
const seg_=new Intl.Segmenter(SONG.lang||'en',{granularity:'grapheme'}),syl=w=>Math.max(1,[...seg_.segment(w)].filter(s=>!/[்?!.]$/.test(s.segment)).length);
const LY=SONG.lines.map((l,i)=>{const t=l.t,s=l.text,nx=i+1<SONG.lines.length?SONG.lines[i+1].t:t+3.2,ws=s.split(' '),n=ws.map(syl),N=n.reduce((a,b)=>a+b),dur=l.dur||Math.min(nx-t-.08,Math.max(1.1,N*.27));let a=0;return{t,s,ws,end:Math.min(nx-.13,t+dur+1.6),dur,wt:n.map(k=>{const q=t+dur*a/N;a+=k;return q}),sub:l.sub||'',big:l.big}});
const inLine=t=>LY.some(l=>t>=l.t-.03&&t<l.t+l.dur+.12);
// SONG.look.lyrics: {style:'pop'|'box'|'rise'|'sweep', now, sung, next, outline, sub, shade, size, y}
const LK={style:'pop',now:'#ffd83d',sung:'#ffffff',next:'#ffffff66',outline:'#1c0b1f',sub:'#ffe9a8',shade:.6,size:122,y:920,...LOOK.lyrics};
function lyric(t){for(const l of LY){if(t<l.t-.12||t>l.end)continue;const sz=LK.size*(l.big?1.45:1),y=LK.y-(l.big?40:0),o=cl((l.end-t)/.15);C.save();C.globalAlpha=o;
 if(LK.shade){const g=C.createLinearGradient(0,y-230,0,H);g.addColorStop(0,'rgba(0,0,0,0)');g.addColorStop(1,`rgba(0,0,0,${LK.shade})`);C.fillStyle=g;C.fillRect(0,y-230,W,H)}
 C.font=`800 ${sz}px Song`;C.lineJoin='round';const sp=sz*(LK.style=='box'?.42:.27),ww=l.ws.map(w=>C.measureText(w).width),tot=ww.reduce((a,b)=>a+b)+sp*(ww.length-1),k=Math.min(1,1640/tot);let x=960-tot*k/2;
 l.ws.forEach((w,i)=>{const u=t-l.wt[i],act=u>-.04,p=act?back((u+.04)/.24):0,e=es((u+.04)/.2),last=i==l.ws.length-1,cur=act&&(last?u<.6:t<l.wt[i+1]),dur=(last?l.t+l.dur:l.wt[i+1])-l.wt[i];
  C.save();C.translate(x+ww[i]*k/2,y);C.scale(k,k);C.textAlign='center';
  const txt=(c,ol=1)=>{if(LK.outline&&ol){C.strokeStyle=LK.outline;C.lineWidth=sz*.17;C.strokeText(w,0,0)}C.fillStyle=c;C.fillText(w,0,0)};
  if(LK.style=='box'){if(cur){C.fillStyle=LK.box||'#ff5d5d';C.save();C.translate(0,-sz*.3);C.scale(p,p);C.fill(rr(-ww[i]/2-sz*.16,-sz*.56,ww[i]+sz*.32,sz*1.16,sz*.22));C.restore()}txt(cur?LK.now:act?LK.sung:LK.next,!cur)}
  else if(LK.style=='rise'){if(act){C.globalAlpha=o*e;C.translate(0,(1-e)*70);C.rotate((1-e)*.12);txt(cur?LK.now:LK.sung)}}
  else if(LK.style=='sweep'){txt(LK.next);C.beginPath();C.rect(-ww[i]/2-20,-sz*1.3,(ww[i]+40)*cl(u/Math.max(.1,dur)),sz*2);C.clip();txt(LK.now)}
  else{const z=act?mix(.75,1,p)*(cur?1.05:1):.94;C.scale(z,z);txt(cur?LK.now:act?LK.sung:LK.next)}
  C.restore();x+=(ww[i]+sp)*k});
 if(l.sub){C.textAlign='center';C.font='700 44px Song';if(LK.outline){C.lineWidth=9;C.strokeStyle=LK.outline;C.strokeText(l.sub,960,y+82)}C.fillStyle=LK.sub;C.fillText(l.sub,960,y+82)}C.restore()}}
function title(t){const T=SONG.titleAt;if(!T||t<T[0]||t>T[1])return;const u=t-T[0],ws=SONG.title.split(' ');C.save();C.globalAlpha=cl((T[1]-t)/.4)*cl(u/.3);
 C.font='800 130px Song';const wd=ws.map(w=>C.measureText(w).width),gp=52,tot=wd.reduce((a,b)=>a+b)+gp*(ws.length-1),k=Math.min(1,1700/tot);let x=960-tot*k/2;
 ws.forEach((w,i)=>{const q=back((u-i*.43)/.4),cx=x+wd[i]*k/2;x+=(wd[i]+gp)*k;if(q>0)word(w,cx,210,130*k,i==ws.length-1?(LK.style=='box'?LK.box||'#ff5d5d':LK.now):LK.sung,[-.03,.02][i%2],q,LK.outline)});C.restore()}

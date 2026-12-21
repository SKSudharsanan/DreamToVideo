const cv=document.getElementById('cv');C=cv.getContext('2d');const DUR=DATA.duration;
const CREDIT='made with dream-to-cartoon \u00b7 @sudharsanan_kirubanandhan';// required by the LICENSE: keep it visible
function frame(t){const v=DATA.v,n=Math.min(v.length-1,Math.floor(t*SONG.fps));
 const f=inLine(t)?((v[n]||0)*.6+(v[n-1]||0)*.25+(v[n+1]||0)*.15):0;MO=f<.12?0:cl(.18+f*.95);
 let i=SHOTS.length-1;while(i>0&&SHOTS[i][0]>t+1e-4)i--;const s=SHOTS[i],e=i+1<SHOTS.length?SHOTS[i+1][0]:DUR,u=t-s[0];
 C.setTransform(1,0,0,1,0,0);C.globalAlpha=1;C.fillStyle='#000';C.fillRect(0,0,W,H);C.save();s[1](t,u,e-s[0]);C.restore();C.globalAlpha=1;
 if(i&&u<.16)DARK((1-u/.16)*(LOOK.flash??.15),'#fff');if(t<.8)DARK(1-t/.8);if(t>DUR-1)DARK(es(t-DUR+1));
 const g=C.createRadialGradient(960,540,620,960,540,1180);g.addColorStop(0,'#00000000');g.addColorStop(1,'rgba(0,0,0,'+LOOK.vignette+')');C.fillStyle=g;C.fillRect(0,0,W,H);
 lyric(t);title(t);if(LOOK.grain)grain(LOOK.grain);C.save();C.globalAlpha=.75;C.font='700 26px Song, sans-serif';C.textAlign='left';C.lineJoin='round';C.lineWidth=5;C.strokeStyle='#000';C.strokeText(CREDIT,28,46);C.fillStyle='#fff';C.fillText(CREDIT,28,46);
 if(SONG.handle){C.textAlign='right';C.strokeText(SONG.handle,W-28,H-26);C.fillText(SONG.handle,W-28,H-26)}C.restore()}
(async()=>{for(const[k,src]of Object.entries(SONG.images||{})){const i=new Image;i.src=BASE+src;await i.decode();IMG[k]=i}
await Promise.all(['800 40px Song','700 40px Song'].map(f=>document.fonts.load(f,SONG.title+(SONG.lines[0]||{}).text)));window.ready=1})();

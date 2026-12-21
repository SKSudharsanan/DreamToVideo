// Helpers for drawing backgrounds. There are no ready-made places on purpose: every song gets its own world, drawn in PROJECT/shots.js.
// const place = bg('name', (w,h) => { ...draw once, it is cached... });   then put(place) in a shot.  Size 2300x1240, frame starts at 190,80.
const cache={};
function bg(name,f,w=2300,h=1240){if(!cache[name]){const c=document.createElement('canvas');c.width=w;c.height=h;const o=C;C=c.getContext('2d');f(w,h);C=o;cache[name]=c}return cache[name]}
const grad=(x0,y0,x1,y1,...s)=>{const g=C.createLinearGradient(x0,y0,x1,y1);s.forEach((c,i)=>g.addColorStop(i/(s.length-1),c));return g};
const box=(x,y,w,h,c,lw=5,r=0)=>ink(r?rr(x,y,w,h,r):P(p=>p.rect(x,y,w,h)),c,lw);
function glow(x,y,r,c,a=1){const g=C.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,c);g.addColorStop(1,c.slice(0,7)+'00');C.save();C.globalAlpha*=a;C.fillStyle=g;C.fillRect(x-r,y-r,2*r,2*r);C.restore()}
function windows(x,y,w,h,nx,ny,on,off,p=.4,seed=1){for(let i=0;i<nx;i++)for(let j=0;j<ny;j++)box(x+i*w/nx+w/nx*.22,y+j*h/ny+h/ny*.2,w/nx*.56,h/ny*.56,rnd(seed+i*13+j*7)<p?on:off,3)}
// a picture from SONG.images as background, filling the frame: photo('beach', zoom, xShift, yShift)
function photo(k,z=1,x=0,y=0){const im=IMG[k],s=Math.max(1920/im.width,1080/im.height)*z,w=im.width*s,h=im.height*s;C.drawImage(im,Math.min(0,Math.max(1920-w,(1920-w)/2+x)),Math.min(0,Math.max(1080-h,(1080-h)/2+y)),w,h)}
const put=(c,x=0,y=0)=>C.drawImage(c,x-190,y-80);

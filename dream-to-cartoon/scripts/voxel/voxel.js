// Voxel toolkit: Vox (grid models for sets and props), sculpt (smooth-lit voxel bodies), timing helpers.
import * as T from 'three';
export {T};
const col=new T.Color();
export const rnd=(x,y,z,s=0)=>{let h=Math.sin(x*127.1+y*311.7+z*74.7+s*19.3)*43758.5453;return h-Math.floor(h)};
// ---------- voxel model: build in integer cells, mesh only the visible faces, bake corner AO
const DIR=[[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]];
export class Vox{
  constructor(){this.m=new Map()}
  k(x,y,z){return (x+512)*1048576+(y+512)*1024+(z+512)}
  has(x,y,z){return this.m.has(this.k(x,y,z))}
  set(x,y,z,c){if(c==null)this.m.delete(this.k(x,y,z));else this.m.set(this.k(x,y,z),[x,y,z,c]);return this}
  box(x,y,z,w,h,d,c){for(let i=0;i<w;i++)for(let j=0;j<h;j++)for(let l=0;l<d;l++){const q=typeof c==='function'?c(x+i,y+j,z+l,i,j,l):c;if(q!==undefined)this.set(x+i,y+j,z+l,q)}return this}
  // box with its vertical edges (r) and top/bottom rim (rt,rb) shaved: softer, more sculpted parts
  round(x,y,z,w,h,d,c,r=1,rt=0,rb=0){return this.box(x,y,z,w,h,d,(X,Y,Z,i,j,l)=>{const a=Math.min(i,w-1-i),b=Math.min(l,d-1-l);let R=r;if(rt&&h-1-j<rt)R+=rt-(h-1-j);if(rb&&j<rb)R+=rb-j;if(a+b<R)return;if(rt&&h-1-j<rt&&(a<rt-(h-1-j)-1||b<rt-(h-1-j)-1))return;return typeof c==='function'?c(X,Y,Z,i,j,l):c})}
  geo(s,ox=0,oy=0,oz=0,noise=.05){
    const P=[],N=[],C=[],U=[],I=[];let n=0;
    for(const [x,y,z,c] of this.m.values()){
      const v=1+(rnd(x,y,z)-.5)*2*noise;col.set(c);const r=col.r*v,g=col.g*v,b=col.b*v;
      for(let f=0;f<6;f++){const D=DIR[f];if(this.has(x+D[0],y+D[1],z+D[2]))continue;
        const ax=f>>1,u=(ax+1)%3,w=(ax+2)%3,ao=[];
        for(let q=0;q<4;q++){const su=(q===1||q===2)?1:-1,sw=q>1?1:-1,p=[x,y,z];p[ax]+=D[ax];
          const a=p.slice();a[u]+=su;const e=p.slice();e[w]+=sw;const h=a.slice();h[w]+=sw;
          const A=this.has(...a),E=this.has(...e),H=this.has(...h);ao.push(A&&E?0:3-(A+E+H));
          const pos=[x,y,z];pos[ax]+=D[ax]>0?1:0;pos[u]+=su>0?1:0;pos[w]+=sw>0?1:0;
          P.push((pos[0]-ox)*s,(pos[1]-oy)*s,(pos[2]-oz)*s);N.push(...D);const k=.52+.16*ao[q];C.push(r*k,g*k,b*k);U.push(su>0?1:0,sw>0?1:0)}
        const pos=D[ax]>0,fl=ao[0]+ao[2]<ao[1]+ao[3],o=fl?[1,2,3,1,3,0]:[0,1,2,0,2,3];
        if(pos)I.push(...o.map(i=>n+i));else I.push(...[o[0],o[2],o[1],o[3],o[5],o[4]].map(i=>n+i));n+=4}}
    const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(P,3));g.setAttribute('normal',new T.Float32BufferAttribute(N,3));g.setAttribute('color',new T.Float32BufferAttribute(C,3));g.setAttribute('uv',new T.Float32BufferAttribute(U,2));g.setIndex(I);return g}
  mesh(s,ox,oy,oz,mat=MAT,noise){const m=new T.Mesh(this.geo(s,ox,oy,oz,noise),mat);m.castShadow=m.receiveShadow=true;return m}
}
// every cube face gets a small bevel: the normal bends near its edges, so edges catch the light
export function voxMat(o={}){const m=new T.MeshStandardMaterial({vertexColors:true,roughness:.78,metalness:0,...o});const bev=o.userData?.bev??.3;
  m.onBeforeCompile=s=>{s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec2 vQ;varying vec3 vT1,vT2;').replace('#include <begin_vertex>',`#include <begin_vertex>
vQ=uv;vec3 an=abs(normal);vec3 t1=an.x>.5?vec3(0,1,0):an.y>.5?vec3(0,0,1):vec3(1,0,0);vec3 t2=an.x>.5?vec3(0,0,1):an.y>.5?vec3(1,0,0):vec3(0,1,0);
vT1=normalMatrix*t1;vT2=normalMatrix*t2;`);
  s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec2 vQ;varying vec3 vT1,vT2;').replace('#include <normal_fragment_maps>',`
{vec2 q=vQ*2.-1.;vec2 fw=fwidth(vQ);float fade=clamp(1.-max(fw.x,fw.y)*2.2,0.,1.);vec2 e=smoothstep(.72,1.,abs(q))*sign(q)*fade;
normal=normalize(normal+(e.x*normalize(vT1)+e.y*normalize(vT2))*${bev.toFixed(2)});float g=max(abs(q.x),abs(q.y));diffuseColor.rgb*=1.-.13*smoothstep(.9,1.,g)*fade;}`)};
  return m}
export const MAT=voxMat();
export const glow=(c,i=1)=>new T.MeshBasicMaterial({color:new T.Color(c).multiplyScalar(i)});
export const cube=(w,h,d,mat)=>{const m=new T.Mesh(new T.BoxGeometry(w,h,d),mat);return m};
const FLAT={};export const flat=(c,r=.6)=>FLAT[c+r]||(FLAT[c+r]=new T.MeshStandardMaterial({color:c,roughness:r}));
// ---------- timing helpers
export const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x));
export const ss=(a,b,x)=>{x=cl((x-a)/(b-a));return x*x*(3-2*x)};
export const mix=(a,b,k)=>a+(b-a)*k;
export const kf=(t,K)=>{if(t<=K[0][0])return K[0][1];for(let i=1;i<K.length;i++)if(t<K[i][0]){const k=ss(K[i-1][0],K[i][0],t),a=K[i-1][1],b=K[i][1];return Array.isArray(a)?a.map((v,j)=>mix(v,b[j],k)):mix(a,b,k)}return K[K.length-1][1]};
export const wob=(t,s=0,f=1)=>(Math.sin(t*1.7*f+s)+Math.sin(t*2.9*f+s*2.3)*.6+Math.sin(t*4.7*f+s*.7)*.3)/1.9;

// sculpted voxels: f(x,y,z)<0 is inside (character units). Cubes give the stepped outline, the sculpture's own
// slope gives the light, so skin and cloth read as smooth facets instead of a grid.
export function sculpt(f,b,q,S,colf,{sm=.8,noise=.03,ao:AO=.075}={}){
  const nx=Math.ceil((b[3]-b[0])/q),ny=Math.ceil((b[4]-b[1])/q),nz=Math.ceil((b[5]-b[2])/q),G=new Uint8Array((nx+2)*(ny+2)*(nz+2)),id=(i,j,k)=>(i+1)+(nx+2)*((j+1)+(ny+2)*(k+1));
  const c=(i,a)=>b[a]+(i+.5)*q;for(let k=0;k<nz;k++)for(let j=0;j<ny;j++)for(let i=0;i<nx;i++)if(f(c(i,0),c(j,1),c(k,2),i,j,k)<0)G[id(i,j,k)]=1;
  const P=[],N=[],C=[],U=[],I=[];let n=0;const h=q*1.2;
  for(let k=0;k<nz;k++)for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){if(!G[id(i,j,k)])continue;let C0=null,g;
    for(let F=0;F<6;F++){const D=DIR[F];if(G[id(i+D[0],j+D[1],k+D[2])])continue;
      if(!C0){const x=c(i,0),y=c(j,1),z=c(k,2);C0=new T.Color(colf(x,y,z,i,j,k));const v=1+(rnd(i,j,k)-.5)*2*noise;C0.multiplyScalar(v);g=[f(x+h,y,z,i,j,k)-f(x-h,y,z,i,j,k),f(x,y+h,z,i,j,k)-f(x,y-h,z,i,j,k),f(x,y,z+h,i,j,k)-f(x,y,z-h,i,j,k)];const L=Math.hypot(...g)||1;g=g.map(v=>v/L)}
      const ax=F>>1,u=(ax+1)%3,w=(ax+2)%3,ao=[],nn=[0,1,2].map(a=>D[a]*(1-sm)+g[a]*sm);
      for(let t=0;t<4;t++){const su=(t===1||t===2)?1:-1,sw=t>1?1:-1,p=[i,j,k];p[ax]+=D[ax];const a=p.slice();a[u]+=su;const e=p.slice();e[w]+=sw;const hh=a.slice();hh[w]+=sw;const A=G[id(...a)]||0,E=G[id(...e)]||0,H=G[id(...hh)]||0;ao.push(A&&E?0:3-(A+E+H));
        const o=[i,j,k];o[ax]+=D[ax]>0?1:0;o[u]+=su>0?1:0;o[w]+=sw>0?1:0;P.push((b[0]+o[0]*q)*S,(b[1]+o[1]*q)*S,(b[2]+o[2]*q)*S);N.push(...nn);const m=1-3*AO+AO*ao[t];C.push(C0.r*m,C0.g*m,C0.b*m);U.push(.5,.5)}
      const pos=D[ax]>0,fl=ao[0]+ao[2]<ao[1]+ao[3],o=fl?[1,2,3,1,3,0]:[0,1,2,0,2,3];I.push(...(pos?o:[o[0],o[2],o[1],o[3],o[5],o[4]]).map(t=>n+t));n+=4}}
  const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(P,3));g.setAttribute('normal',new T.Float32BufferAttribute(N,3));g.setAttribute('color',new T.Float32BufferAttribute(C,3));g.setAttribute('uv',new T.Float32BufferAttribute(U,2));g.setIndex(I);return g}

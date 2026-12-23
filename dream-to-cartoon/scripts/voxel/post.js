// Camera finish: lens blur, bloom, film colours, vignette and a little grain.
import {T} from './voxel.js';
const V='varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}';
export class Post{constructor(R,W,H){this.R=R;const o={type:T.HalfFloatType,minFilter:T.LinearFilter,magFilter:T.LinearFilter};this.a=new T.WebGLRenderTarget(W,H,{...o,samples:4});this.a.depthTexture=new T.DepthTexture(W,H);this.h=new T.WebGLRenderTarget(W/2,H/2,o);this.h2=new T.WebGLRenderTarget(W/2,H/2,o);this.b=[4,4,12,12].map(k=>new T.WebGLRenderTarget(Math.ceil(W/k),Math.ceil(H/k),o));
  this.cam=new T.OrthographicCamera(-1,1,1,-1,0,1);this.q=new T.Mesh(new T.PlaneGeometry(2,2));this.s=new T.Scene();this.s.add(this.q);const mk=(u,f)=>new T.ShaderMaterial({uniforms:Object.fromEntries(Object.entries(u).map(([k,v])=>[k,{value:v}])),vertexShader:V,fragmentShader:'varying vec2 u;'+f,depthTest:false,depthWrite:false});
  const D='uniform float n,f,fd,ap;uniform sampler2D d;float coc(vec2 p){float z=texture2D(d,p).x*2.-1.;float l=2.*n*f/(f+n-z*(f-n));return clamp((l-fd)/l*ap,-1.,1.);}';
  this.down=mk({t:null,d:null,n:0,f:0,fd:0,ap:0},D+'uniform sampler2D t;void main(){gl_FragColor=vec4(min(texture2D(t,u).rgb,vec3(14.)),coc(u));}');
  this.dof=mk({t:null,px:new T.Vector2(2/W,2/H)},'uniform sampler2D t;uniform vec2 px;void main(){vec4 c=texture2D(t,u);vec3 s=c.rgb;float w=1.;for(int i=1;i<34;i++){float r=sqrt(float(i)/34.)*13.,a=float(i)*2.39996;vec2 o=vec2(cos(a),sin(a))*r;vec4 q=texture2D(t,u+o*px);float cc=q.a>c.a?min(abs(q.a),abs(c.a)*1.2):abs(q.a);float k=smoothstep(r-1.5,r+1.5,cc*13.);s+=q.rgb*k;w+=k;}gl_FragColor=vec4(s/w,c.a);}');
  this.br=mk({t:null},'uniform sampler2D t;void main(){vec3 c=texture2D(t,u).rgb;float l=max(c.r,max(c.g,c.b));gl_FragColor=vec4(c*smoothstep(.9,2.4,l),1.);}');
  this.bl=mk({t:null,p:new T.Vector2()},'uniform sampler2D t;uniform vec2 p;void main(){vec3 s=vec3(0.);float w=0.;for(int i=-9;i<=9;i++){float g=exp(-float(i*i)/28.);s+=texture2D(t,u+p*float(i)).rgb*g;w+=g;}gl_FragColor=vec4(s/w,1.);}');
  this.fin=mk({t:null,h:null,b1:null,b2:null,d:null,n:0,f:0,fd:0,ap:0,tm:0,ex:1,fade:1,warm:0,flash:0},D+`uniform sampler2D t,h,b1,b2;uniform float tm,ex,fade,warm,flash;
vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}float r(vec2 p){return fract(sin(dot(p,vec2(12.98,78.23)))*43758.5);}
void main(){vec2 c=u-.5;vec4 hv=texture2D(h,u);float k=smoothstep(.06,.22,max(abs(hv.a),abs(coc(u))));vec3 s=texture2D(t,u).rgb;s=mix(s,hv.rgb,k);s+=texture2D(b1,u).rgb*.32+texture2D(b2,u).rgb*.42;s*=ex;s=aces(s);
float l=dot(s,vec3(.3,.59,.11));s=mix(vec3(l),s,.98);s+=mix(vec3(-.004,.008,.03),vec3(.012,.004,-.012),l)*(1.-l)*1.1;s=pow(s,vec3(1./2.2));s=mix(s,s*s*(3.-2.*s),.28);
s*=1.-dot(c*vec2(1.05,.8),c*vec2(1.05,.8))*1.15;s+=(r(u*vec2(541.,961.)+tm)-.5)*.028;s+=flash;gl_FragColor=vec4(s*fade,1.);}`)}
 pass(m,rt){this.q.material=m;this.R.setRenderTarget(rt);this.R.render(this.s,this.cam)}
 render(sc,cam,o){const R=this.R,b=this.b;R.setRenderTarget(this.a);R.clear();R.render(sc,cam);const set=(m,x)=>{for(const k in x)if(m.uniforms[k])m.uniforms[k].value=x[k]};const D={d:this.a.depthTexture,n:cam.near,f:cam.far,fd:o.focus,ap:o.ap??1.2};
  set(this.down,{t:this.a.texture,...D});this.pass(this.down,this.h);set(this.dof,{t:this.h.texture});this.pass(this.dof,this.h2);set(this.br,{t:this.h2.texture});this.pass(this.br,b[0]);
  const bl=(s,d,x,y)=>{this.bl.uniforms.t.value=s.texture;this.bl.uniforms.p.value.set(x,y);this.pass(this.bl,d)};bl(b[0],b[1],1/b[0].width,0);bl(b[1],b[0],0,1/b[0].height);bl(b[0],b[3],1/b[3].width,0);bl(b[3],b[2],0,1/b[3].height);
  set(this.fin,{t:this.a.texture,h:this.h2.texture,b1:b[0].texture,b2:b[2].texture,...D,tm:o.t%7,ex:o.ex??1,fade:o.fade??1,flash:o.flash||0});this.pass(this.fin,null)}}

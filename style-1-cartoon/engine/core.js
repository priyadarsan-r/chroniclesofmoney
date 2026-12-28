// Canvas helpers. limb() and ik() are from stickman-skill by Krishna Goswami (MIT, see licenses/).
const W=1080,H=1920,FPS=30;
const C={ink:'#1B1833',cream:'#FFF6E3',yellow:'#FFC42E',amber:'#F7A81B',red:'#EE4B3A',green:'#17A673',teal:'#12A79D',tealD:'#0D8C84',blue:'#3D6BEA',blueD:'#2C52C4',sky:'#8FD3F4',paper:'#FFFDF6',grey:'#8A87A3',pink:'#E8437A'};
const cv=document.getElementById('c'),ctx=cv.getContext('2d',{willReadFrequently:true});
const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),lerp=(a,b,t)=>a+(b-a)*t,seg=(t,a,b)=>clamp((t-a)/(b-a));
const ease=t=>{t=clamp(t);return t*t*(3-2*t)};
function rng(s){return()=>{s=(s+0x6D2B79F5)>>>0;let t=s;t=Math.imul(t^t>>>15,t|1);t^=t+Math.imul(t^t>>>7,t|61);return((t^t>>>14)>>>0)/4294967296}}
function mk(w=W,h=H){const c=document.createElement('canvas');c.width=w;c.height=h;return c}
function limb(x,p0,p1,w0,w1,col){const dx=p1[0]-p0[0],dy=p1[1]-p0[1],l=Math.hypot(dx,dy)||1,nx=-dy/l,ny=dx/l;
 x.fillStyle=col;x.beginPath();x.moveTo(p0[0]+nx*w0/2,p0[1]+ny*w0/2);x.lineTo(p1[0]+nx*w1/2,p1[1]+ny*w1/2);
 x.arc(p1[0],p1[1],w1/2,Math.atan2(ny,nx),Math.atan2(ny,nx)+Math.PI,true);x.lineTo(p0[0]-nx*w0/2,p0[1]-ny*w0/2);
 x.arc(p0[0],p0[1],w0/2,Math.atan2(-ny,-nx),Math.atan2(-ny,-nx)+Math.PI,true);x.closePath();x.fill()}
function ik(s,t,a,b,dir){let dx=t[0]-s[0],dy=t[1]-s[1],d=Math.hypot(dx,dy);const reach=a+b-.5;let tt=t;
 if(d>reach){dx*=reach/d;dy*=reach/d;d=reach;tt=[s[0]+dx,s[1]+dy]}
 d=Math.max(d,Math.abs(a-b)+1);const ca=clamp((a*a+d*d-b*b)/(2*a*d),-1,1),g=Math.atan2(dy,dx)+dir*Math.acos(ca);
 return {e:[s[0]+Math.cos(g)*a,s[1]+Math.sin(g)*a],h:tt}}
// at(x, X,Y, scale, rot, fn): draw something in its own space
function at(x,X,Y,s,r,fn){if(s===0)return;x.save();x.translate(X,Y);if(r)x.rotate(r);if(s!==1)x.scale(s,s);fn();x.restore()}
function box(x,X,Y,w,h,r,fill,lw=8,col=C.ink){x.beginPath();x.roundRect(X,Y,w,h,r);if(fill){x.fillStyle=fill;x.fill()}if(lw){x.strokeStyle=col;x.lineWidth=lw;x.lineJoin='round';x.stroke()}}
function txt(x,s,X,Y,size,o={}){x.font=`${o.w||800} ${size}px Baloo`;x.textAlign=o.align||'center';x.textBaseline='alphabetic';
 if(o.max){const m=x.measureText(s).width;if(m>o.max){size*=o.max/m;x.font=`${o.w||800} ${size}px Baloo`}}
 const y=Y+size*.31;if(o.stroke){x.strokeStyle=o.sc||C.ink;x.lineWidth=o.stroke;x.lineJoin='round';x.strokeText(s,X,y)}x.fillStyle=o.fill||C.ink;x.fillText(s,X,y)}
function star(x,n,r1,r2,rot=0){x.beginPath();for(let i=0;i<n*2;i++){const a=rot+i*Math.PI/n,r=i%2?r2:r1;x[i?'lineTo':'moveTo'](Math.cos(a)*r,Math.sin(a)*r)}x.closePath()}
// slow cartoon sunburst
function rays(x,cx,cy,c1,c2,t,n=14){x.fillStyle=c1;x.fillRect(-300,-300,W+600,H+600);x.fillStyle=c2;x.beginPath();const a0=t*.12,R=2400;
 for(let i=0;i<n;i++){const a=a0+i*2*Math.PI/n;x.moveTo(cx,cy);x.lineTo(cx+Math.cos(a)*R,cy+Math.sin(a)*R);x.lineTo(cx+Math.cos(a+Math.PI/n)*R,cy+Math.sin(a+Math.PI/n)*R)}x.fill()}
function camera(x,c){x.translate(W/2+(c.sx||0),H/2+(c.sy||0));x.scale(c.z,c.z);if(c.r)x.rotate(c.r);x.translate(-c.x,-c.y)}
function shake(t,t0,amp=16,d=.35){const u=(t-t0)/d;if(u<0||u>1)return [0,0];const k=(1-u)*amp;return [Math.sin(t*95)*k,Math.cos(t*83)*k]}
const blinkAt=(t,o=0)=>{const u=(t+o)%2.7;return u<.14?Math.sin(u/.14*Math.PI):0};
const rs=n=>'₹'+Math.round(n).toLocaleString('en-IN');
const EVENTS=[],sfx=(t,k,g=1,pitch=1)=>EVENTS.push({t:+t.toFixed(3),k,g,pitch});

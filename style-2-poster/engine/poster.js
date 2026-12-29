/* Poster style: black-and-white cut-outs, one accent colour, big tight type that lands on the voice, whip-pan cuts.
   Everything on screen is described by "shots" in reel.json. Times are written as beat:word, for example "bank:interest",
   with an optional count for repeats (gst:gst:2) and an offset (hook:costs-0.1), so they follow whatever voice is used. */
const W=1080,H=1920,FPS=30,cv=document.getElementById('c'),ctx=cv.getContext('2d',{willReadFrequently:true});
let P={paper:'#EDEAE2',black:'#0B0B0C',accent:'#FF4A00',ink:'#121212',white:'#F7F5F0'};
const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),lerp=(a,b,t)=>a+(b-a)*t,seg=(t,a,b)=>clamp((t-a)/(b-a)),E=n=>gsap.parseEase(n);
const out3=E('power3.out'),back=E('back.out(1.7)'),whip=E('expo.inOut'),io=E('power2.inOut'),inn=E('power2.in');
const mk=(w=W,h=H)=>{const c=document.createElement('canvas');c.width=w;c.height=h;return c};
function rng(s){return()=>{s=(s+0x6D2B79F5)>>>0;let t=s;t=Math.imul(t^t>>>15,t|1);t^=t+Math.imul(t^t>>>7,t|61);return((t^t>>>14)>>>0)/4294967296}}
const EVENTS=[],sfx=(t,k,g=1,pitch=1)=>EVENTS.push({t:+t.toFixed(3),k,g,pitch});
const norm=s=>s.toLowerCase().replace(/[^a-z0-9₹%]/g,'');
function when(q){if(typeof q=='number')return q;const m=/^([a-z]+)(?::([^:+]+?))?(?::(\d+))?([+-][\d.]+)?$/.exec(q.replace(/-(?=\d)/,'~').replace('~','-'));if(!m)throw Error('cannot read the time '+q);const b=REEL.beats.find(b=>b.id==m[1]);if(!b)throw Error('no beat called '+m[1]);let t=b.start;
 if(m[2]){let n=+(m[3]||1);const c=b.caps.find(c=>norm(c[0])==norm(m[2])&&--n==0);if(!c)throw Error(`beat "${b.id}" never shows "${m[2]}"`);t=c[1]}return t+(+m[4]||0)}
// ---- pictures: IMG[name]=[{c,sh}], a list of frames, each with a soft shadow made once
const IMG={};
async function loadArt(names){for(const n of names){const f=CUTOUTS[n];if(!f)throw Error('no cut-out called '+n);IMG[n]=await Promise.all(f.map(async s=>{const i=new Image();i.src='cutouts/'+s;await i.decode();const c=mk(i.width,i.height);c.getContext('2d').drawImage(i,0,0);const k=.2,p=24,sh=mk(Math.ceil(i.width*k)+2*p,Math.ceil(i.height*k)+2*p),x=sh.getContext('2d');x.filter='blur(7px)';x.drawImage(i,p,p,i.width*k,i.height*k);x.filter='none';x.globalCompositeOperation='source-in';x.fillStyle='#000';x.fillRect(0,0,sh.width,sh.height);return {c,sh,k,p,w:i.width,h:i.height}}))}}
function put(x,f,X,Y,h,rot=0,shadow=.38,alpha=1){const s=h/f.h;x.save();x.translate(X,Y);x.rotate(rot);x.scale(s,s);if(shadow){x.globalAlpha=shadow*alpha;const q=1/f.k;x.drawImage(f.sh,-f.w/2-f.p*q+22/s*.8,-f.h/2-f.p*q+34/s*.8,f.sh.width*q,f.sh.height*q)}x.globalAlpha=alpha;x.drawImage(f.c,-f.w/2,-f.h/2);x.restore()}
// ---- type
const face=(x,w,s)=>{x.font=`${w} ${s}px Tight`;x.letterSpacing=(-s*(w>500?.052:.045)).toFixed(2)+'px'};
function word(x,s,X,Y,size,w,col,u,glow){if(u<=0)return;const k=out3(u);x.save();face(x,w,size);x.textBaseline='alphabetic';x.fillStyle=col;x.globalAlpha*=clamp(u*2.2);if(u<1)x.filter=`blur(${((1-k)*size*.13).toFixed(1)}px)`;else if(glow){x.shadowColor='rgba(255,255,255,.35)';x.shadowBlur=26}x.fillText(s,X+(1-k)*size*.12,Y);x.restore()}
/* A text block: {x,y,align,lines:[[size,"thin words *bold words* ^accent bold^"],...],from}. y is the first baseline. */
function layText(s,b,fg){const x=ctx,from=b.from?when(b.from):s.t0-.06,caps=REEL.beats.flatMap(q=>q.caps).filter(c=>c[1]>=from-.02);let k=0,Y=b.y,first=true;const words=[];
 for(const [size,line,extra] of b.lines){if(!first)Y+=size*(b.lead||.92)+(extra||0);first=false;let mode='';const row=[];for(let tk of line.split(' ')){let end=false;if(tk[0]=='*'||tk[0]=='^'){mode=tk[0];tk=tk.slice(1)}if(/[*^]$/.test(tk)){end=true;tk=tk.slice(0,-1)}
   const j=caps.findIndex((c,i)=>i>=k&&norm(c[0])==norm(tk));if(j<0||j>k+6)throw Error(`shot ${s.at}: the voice does not say "${tk}" there`);k=j+1;const w=mode?800:200;face(x,w,size);row.push({s:tk,w,size,col:mode=='^'?P.accent:fg,t:s.still?-1:caps[j][1]-.05,wd:x.measureText(tk).width,gap:size*.2});if(end)mode=''}
  let tot=row.reduce((a,q,i)=>a+q.wd+(i?q.gap:0),0),X=b.align=='center'?b.x-tot/2:b.align=='right'?b.x-tot:b.x;if(tot>1000)throw Error(`shot ${s.at}: the line "${line}" is too wide (${Math.round(tot)})`);row.forEach((q,i)=>{if(i)X+=q.gap;q.x=X;q.y=Y;X+=q.wd;words.push(q)})}
 return words}
// ---- falling coins, run once with Matter.js and stored per frame
function rain(a,t0,t1){const {Engine,Bodies,Body,Composite}=Matter,e=Engine.create({positionIterations:10});e.gravity.y=a.up?1.1:3.4;const r=rng(a.seed||7),n=a.count||26,R=a.r||62,fl=a.floor||1800;Composite.add(e.world,[Bodies.rectangle(540,fl+100,2400,200,{isStatic:true}),Bodies.rectangle(-100,900,200,4000,{isStatic:true}),Bodies.rectangle(1180,900,200,4000,{isStatic:true})]);const q=[],log=[],N=Math.ceil((t1-t0)*FPS)+20;
 for(let f=0;f<N;f++){while(q.length<n&&f/FPS>=q.length*(a.every||.035)){const i=q.length,b=a.up?Bodies.circle(a.x+(r()-.5)*40,a.y,R,{restitution:.45,friction:.3,collisionFilter:{mask:0}}):Bodies.circle(120+r()*840,-120-r()*200,R,{restitution:.35,friction:.4});Body.setAngularVelocity(b,(r()-.5)*.25);if(a.up)Body.setVelocity(b,{x:(r()-.5)*30,y:-9-r()*6});else Body.setVelocity(b,{x:0,y:26});b.o=Math.floor(r()*10);Composite.add(e.world,b);q.push(b)}
  log.push(q.map(b=>[b.position.x,b.position.y,b.angle,b.o,Math.hypot(b.velocity.x,b.velocity.y)]));for(let k=0;k<3;k++)Engine.update(e,1000/90)}
 return t=>log[clamp(Math.round((t-t0)*FPS),0,N-1)]}
// ---- shots
const SHOTS=[];
function build(s,i,all){s.i=i;s.t0=when(s.at);s.hold=i>0&&s.in=='cut';s.r0=s.hold?SHOTS[i-1].r0:s.t0;let e=i+1;while(e<all.length&&all[e].in=='cut')e++;s.r1=e<all.length?when(all[e].at):REEL.dur+1;s.t1=i+1<all.length?when(all[i+1].at):REEL.dur+1;s.fg=s.bg=='paper'?P.ink:P.white;s.words=(s.text||[]).flatMap(b=>layText(s,b,s.fg));
 for(const a of s.art||[]){a.t=a.at?when(a.at):s.r0;if(a.seq){a.sa=when(a.seq[0]);a.sb=a.sa+a.seq[1]}if(a.type=='rain')a.pos=rain(a,a.t,s.t1+.3);if(a.hit&&!s.hold)sfx(a.t+.2,a.hit,.8,a.pitch||1)}
 for(const l of s.labels||[])l.t=l.at?when(l.at):s.t0;for(const l of s.strikes||[]){l.t=when(l.at);sfx(l.t,'cloth3',.8,1.6)}
 s.punch=(s.punch||[]).map(when);if(s.ghost){const g=s.ghost,c=mk(W+400,700),x=c.getContext('2d');face(x,800,g.size||430);x.textAlign='center';x.fillStyle=s.fg;x.filter='blur(9px)';x.fillText(g.s,(W+400)/2,520);s.ghost.c=c}
 if(s.t1-s.t0<(s.hold||all[i+1]?.in=='cut'?.2:.5))throw Error(`shot ${s.at} would show for only ${(s.t1-s.t0).toFixed(2)} s`);if(i&&!s.hold)sfx(s.t0,'whoosh',.75);
 if(s.secret){const q=s.secret;q.t=q.at?when(q.at):1e9;if(q.t>=s.t0-.05&&q.t<s.t1){sfx(q.t,'drop');sfx(q.t-.02,'cloth3',.9,1.2);sfx(q.t+.12,'impactpunch-heavy-001',.8)}}
 for(const [k,b] of (s.bars||[]).entries()){b.t=when(b.at);if(b.t>=s.t0-.05&&b.t<s.t1)sfx(b.t+.05,'cloth3',.6,1.1+k*.25)}
 for(const l of s.stamps||[])sfx(when(l.at)+.1,'impactpunch-heavy-001',.9);for(const h of s.hits||[])sfx(when(h[0]),h[1],h[2]||.8,h[3]||1);SHOTS.push(s)}
/* A covered answer: a slab with a question mark that slides off when the voice says it */
function secret(x,s,t){const q=s.secret;if(!q)return;const u=io(seg(t,q.t-.02,q.t+.3)),d=t-s.r0;let z=q.size;face(x,800,z);while(x.measureText(q.s).width>800){z-=6;face(x,800,z)}const w=Math.max(520,x.measureText(q.s).width+120),h=z*1.35,pop=1+.07*Math.sin(seg(t,q.t+.12,q.t+.5)*Math.PI),jig=t<q.t?Math.sin(d*2.6)*.012:0;
 x.save();const G=1+(Math.min(1.7,960/x.measureText(q.s).width)-1)*back(seg(t,q.t+.16,q.t+.5));x.translate(q.x,q.y-(G-1)*z*.35);x.rotate(jig);x.scale(pop*G,pop*G);x.beginPath();x.rect(-w/2,-h/2,w,h);x.save();x.clip();x.textAlign='center';x.textBaseline='middle';x.fillStyle=s.bg=='accent'?P.white:P.accent;if(u>0)x.fillText(q.s,0,z*.04);
 x.translate((w+20)*u,0);x.fillStyle=s.bg=='paper'?P.ink:P.white;x.fillRect(-w/2,-h/2,w,h);x.fillStyle=s.bg=='accent'?P.accent:P[s.bg=='paper'?'white':'black'];face(x,800,h*.78);x.fillText('?',0,h*.04);
 const g=((d*.55)%1.6-.3)*w;const L=x.createLinearGradient(g-w/2-90,0,g-w/2+90,0);L.addColorStop(0,'rgba(255,255,255,0)');L.addColorStop(.5,s.bg=='paper'?'rgba(255,255,255,.22)':'rgba(255,90,20,.25)');L.addColorStop(1,'rgba(255,255,255,0)');x.fillStyle=L;x.fillRect(-w/2,-h/2,w,h);x.restore();x.restore()}
/* Bars that grow as the voice names them, to one honest scale that starts at zero */
function bars(x,s,t){const B=s.bars;if(!B)return;const {x0,x1,y0,y1}=s.plot,n=B.length,max=Math.max(...B.map(b=>b.v)),cw=(x1-x0)/n,bw=Math.min(300,cw*.72);x.save();x.fillStyle=s.fg;x.globalAlpha=.9;x.fillRect(x0,y1,(x1-x0)*out3(seg(t,s.r0,s.r0+.5)),4);x.globalAlpha=1;
 B.forEach((b,i)=>{const X=x0+cw*(i+.5),u=out3(seg(t,b.t-.05,b.t+.6)),H=(y1-y0)*b.v/max*u,hot=b.v==max;x.textAlign='center';x.textBaseline='alphabetic';x.fillStyle=s.fg;face(x,700,40);x.letterSpacing='-1px';x.globalAlpha=clamp((t-s.r0)*4);x.fillText(b.label,X,y1+58);x.globalAlpha=1;if(u<=0){if(B.some(o=>o.t<=t+.05)||s.still){const hh=(y1-y0)*.62,k=.55+.25*Math.sin(t*4);x.save();x.globalAlpha=k;x.strokeStyle=x.fillStyle=P.accent;x.lineWidth=5;x.setLineDash([18,14]);x.strokeRect(X-bw/2,y1-hh,bw,hh);x.textBaseline='middle';face(x,800,190);x.globalAlpha=1;x.fillText('?',X,y1-hh/2);x.restore()}return}
  x.fillStyle=hot?(s.bg=='accent'?P.white:P.accent):s.fg;x.fillRect(X-bw/2,y1-H,bw,H);let z=92;face(x,800,z);while(x.measureText(b.s).width>cw-20){z-=4;face(x,800,z)}x.fillStyle=s.fg;x.fillText(b.s,X,y1-H-24)});x.restore()}
function tagline(x,s,t){if(!s.tag)return;const u=s.hold&&SHOTS[s.i-1].tag==s.tag?1:back(seg(t,s.t0+.05,s.t0+.4));if(u<=0)return;x.save();face(x,800,34);x.letterSpacing='.5px';const w=x.measureText(s.tag).width+52;x.translate(540,s.tagy||300);x.scale(u,u);x.fillStyle=s.bg=='accent'?P.white:P.accent;x.fillRect(-w/2,-31,w,62);x.fillStyle=s.bg=='accent'?P.accent:P.white;x.textAlign='center';x.textBaseline='middle';x.fillText(s.tag,0,2);x.restore()}
function shapes(x,s,t){for(const q of s.shapes||[]){const u=back(seg(t,s.r0-.05,s.r0+.45)),d=(t-s.r0);x.save();x.fillStyle=P[q.col||'accent'];x.translate(q.x+(q.dx||0)*d,q.y+(q.dy||0)*d);
  if(q.type=='disc'){x.beginPath();x.arc(0,0,q.r*lerp(.72,1,u)*(1+d*.018),0,7);x.fill()}else if(q.type=='box')x.fillRect(-q.w/2,-q.h/2*lerp(.9,1,u),q.w,q.h*lerp(.9,1,u));else if(q.type=='arc'){x.strokeStyle=s.fg;x.globalAlpha=.55;x.lineWidth=2;x.setLineDash([3,11]);x.beginPath();x.arc(0,0,q.r,-1.9+d*.15,-1.9+d*.15+4.2*out3(seg(t,s.t0,s.t0+1.1)));x.stroke()}x.restore()}}
function details(x,s,t){const u=out3(seg(t,s.r0+.05,s.r0+.55)),fg=s.fg;x.save();x.fillStyle=fg;x.strokeStyle=fg;
 if(s.bg=='paper'){x.globalAlpha=.9;x.lineWidth=2;x.beginPath();x.moveTo(64,238);x.lineTo(64+952*u,238);x.stroke();face(x,700,25);x.letterSpacing='-.4px';x.globalAlpha=u;const h=REEL.header||['',''];x.fillText(h[0],64,224);x.fillText(h[1],430,224);x.textAlign='right';x.fillText(String(s.i+1).padStart(2,'0'),1016,224);x.textAlign='left'}
 else{x.globalAlpha=.6*u;x.lineWidth=2.5;for(const [X,Y] of [[64,214],[1016,214],[64,1580],[1016,1580]]){x.beginPath();x.moveTo(X-13,Y);x.lineTo(X+13,Y);x.moveTo(X,Y-13);x.lineTo(X,Y+13);x.stroke()}}
 if(s.barcode){const r=rng(9);let X=s.barcode[0];x.globalAlpha=1;while(X<s.barcode[0]+210*u){const w=2+Math.floor(r()*7);x.fillRect(X,s.barcode[1],w,62);X+=w+3+Math.floor(r()*6)}}
 x.restore()}
function drawShot(x,s,t){const d=t-s.r0,L=Math.max(1.2,s.r1-s.r0);x.setTransform(1,0,0,1,0,0);x.globalAlpha=1;x.filter='none';x.fillStyle=P[s.bg];x.fillRect(0,0,W,H);
 // soft studio falloff
 const g=x.createRadialGradient(540,s.bg=='black'?1050:760,120,540,900,1250);if(s.bg=='black'){g.addColorStop(0,'rgba(255,255,255,.115)');g.addColorStop(1,'rgba(0,0,0,.25)')}else{g.addColorStop(0,'rgba(255,255,255,.2)');g.addColorStop(1,'rgba(0,0,0,.17)')}x.fillStyle=g;x.fillRect(0,0,W,H);
 const pz=(s.punch||[]).reduce((a,p)=>a+.05*Math.sin(Math.PI*Math.pow(seg(t,p,p+.55),.45)),0),z=1+(s.push||.045)*(d/L)+pz;x.translate(540,960);x.scale(z,z);x.translate(-540,-960);
 if(s.ghost){const q=s.ghost;x.globalAlpha=(q.a||.12)*clamp(d*4+.4);x.drawImage(q.c,-200+(q.dx??-34)*d,q.y-520);x.globalAlpha=1}
 shapes(x,s,t);bars(x,s,t);secret(x,s,t);
 for(const a of s.art||[]){if(t<a.t)continue;const e=t-a.t,F=IMG[a.src];
  if(a.type=='rain'){a.pos(t).forEach(p=>put(x,F[(p[3]+Math.floor(e*Math.min(p[4],12)))%F.length],p[0],p[1],(a.r||62)*2.1,p[2],.3));continue}
  let u=seg(e,0,.42),X=a.x+(a.dx||0)*d,Y=a.y+(a.dy||0)*d,h=a.h,r=(a.rot||0)+(a.dr||0)*d,al=1;
  if(a.in=='drop'){Y-=(1-E('power2.in')(seg(e,0,.2)))*900;const q=seg(e,.2,.42);h*=1-.035*Math.sin(q*Math.PI)}else if(a.in=='up')Y+=(1-out3(u))*700;else if(a.in=='right')X+=(1-out3(u))*1000;else if(a.in=='left')X-=(1-out3(u))*1000;else if(a.in=='slam'){h*=lerp(1.9,1,E('power3.in')(seg(e,0,.2)));al=clamp(e*9)}
  if(a.swing)r+=Math.sin(d*3.1+.6)*a.swing*Math.exp(-d*.5);if(a.press){const p=when(a.press);h*=1-.04*Math.sin(seg(t,p,p+.3)*Math.PI)}
  let f=0;if(a.seq){const v=seg(t,a.sa,a.sb);f=Math.round((a.lin?v:io(v))*(F.length-1))}else if(a.spin)f=Math.floor(e*a.spin)%F.length;else if(a.frame)f=a.frame;
  if(a.tile){const [w0,h0]=a.tile;x.save();x.translate(X,Y);x.shadowColor='rgba(0,0,0,.35)';x.shadowBlur=40;x.shadowOffsetY=18;x.fillStyle='#1b1b1c';x.fillRect(-w0/2,-h0/2,w0,h0);x.shadowColor='transparent';x.beginPath();x.rect(-w0/2,-h0/2,w0,h0);x.clip();put(x,F[f],(a.dx||0)*d,0,h,r,0);x.restore()}else put(x,F[f],X,Y,h,r,a.shadow??(s.bg=='black'?0:.36),al)}
 for(const l of s.stamps||[]){const T=when(l.at),u=E('power3.in')(seg(t,T,T+.16));if(t<T)continue;x.save();x.translate(l.x,l.y);x.rotate(l.rot||-.1);x.scale(lerp(1.7,1,u),lerp(1.7,1,u));x.globalAlpha=u;face(x,800,l.size);const w=x.measureText(l.s).width;x.strokeStyle=x.fillStyle=P.accent;x.lineWidth=l.size*.1;x.strokeRect(-w/2-l.size*.35,-l.size*.72,w+l.size*.7,l.size*1.44);x.textBaseline='middle';x.textAlign='center';x.fillText(l.s,0,l.size*.05);x.restore()}
 for(const l of s.labels||[]){x.textAlign='left';face(x,l.w||800,l.size);const w=x.measureText(l.s).width,X=l.align=='center'?l.x-w/2:l.align=='right'?l.x-w:l.x;word(x,l.s,X,l.y,l.size,l.w||800,P[l.col]||s.fg,s.still&&!l.at?1:seg(t,l.t-.05,l.t+.2))}
 for(const w of s.words)word(x,w.s,w.x,w.y,w.size,w.w,w.col,w.t<0?1:seg(t,w.t,w.t+.2),s.bg=='black'&&w.w>500);
 tagline(x,s,t);
 for(const l of s.strikes||[]){const u=out3(seg(t,l.t,l.t+.2));if(u>0){x.fillStyle=P.accent;x.fillRect(l.x0,l.y-(l.th||18)/2,(l.x1-l.x0)*u,l.th||18)}}
 if(s.pill){const T=when(s.pill.at),u=back(seg(t,T,T+.35));if(u>0){x.save();x.translate(s.pill.x,s.pill.y);x.scale(u,u);face(x,700,46);x.letterSpacing='-1px';const w=x.measureText(s.pill.s).width;x.fillStyle=s.fg;x.beginPath();x.roundRect(-w/2-44,-46,w+88,92,46);x.fill();x.fillStyle=P[s.bg];x.textAlign='center';x.textBaseline='middle';x.fillText(s.pill.s,0,3);x.restore()}}
 x.setTransform(1,0,0,1,0,0);details(x,s,t);
 if(REEL.footnote&&s.foot!==false){x.save();x.globalAlpha=.78;x.fillStyle=s.fg;x.textAlign='center';face(x,700,23);x.letterSpacing='-.2px';x.fillText(REEL.footnote,540,1540);x.restore()}}
const GR=[...Array(6)].map((_,k)=>{const c=mk(360,640),x=c.getContext('2d'),d=x.createImageData(360,640),r=rng(k+1);for(let i=0;i<d.data.length;i+=4){const v=r()*255;d.data[i]=d.data[i+1]=d.data[i+2]=v;d.data[i+3]=255}x.putImageData(d,0,0);return c});
const A=mk(),B=mk(),ax=A.getContext('2d',{willReadFrequently:true}),bx=B.getContext('2d',{willReadFrequently:true}),TR=.36;
const DIR={left:[-1,0],right:[1,0],up:[0,-1],down:[0,1]};
window.renderAt=t=>{let i=0;SHOTS.forEach((s,k)=>{if(t>=s.t0-(s.hold?.05:TR*.55))i=k});const s=SHOTS[i],u=(t-(s.t0-TR*.55))/TR;ctx.setTransform(1,0,0,1,0,0);ctx.globalAlpha=1;ctx.globalCompositeOperation='source-over';ctx.filter='none';
 if(i&&u<1&&!s.hold){const [dx,dy]=DIR[s.in||'left'],D=dx?W:H;drawShot(ax,SHOTS[i-1],t);drawShot(bx,s,Math.max(t,s.t0-.05));const n=30,sh=.06/TR;
  for(let k=0;k<n;k++){const p=whip(clamp(u+(k/(n-1)-.5)*sh))*D;ctx.globalAlpha=1/(k+1);ctx.drawImage(A,Math.round(dx*p),Math.round(dy*p));ctx.drawImage(B,Math.round(dx*(p-D)),Math.round(dy*(p-D)))}ctx.globalAlpha=1}
 else drawShot(ctx,s,t);
 ctx.globalAlpha=.06;ctx.globalCompositeOperation='overlay';ctx.imageSmoothingEnabled=false;ctx.drawImage(GR[Math.floor(t*15)%6],0,0,W,H);ctx.imageSmoothingEnabled=true;ctx.globalAlpha=1;ctx.globalCompositeOperation='source-over'};
window.frame=(f,q=.93)=>{renderAt(f/FPS);return cv.toDataURL('image/jpeg',q)};
(async()=>{const z=new URLSearchParams(location.search).get('reel');await new Promise((r,e)=>{const s=document.createElement('script');s.src=z;s.onload=r;s.onerror=e;document.head.append(s)});if(REEL.palette)Object.assign(P,REEL.palette);
 await Promise.all([200,300,700,800].map(w=>document.fonts.load(`${w} 40px Tight`,'₹A')));await loadArt([...new Set(REEL.shots.flatMap(s=>(s.art||[]).map(a=>a.src)))]);REEL.shots.forEach(build);window.READY=true})().catch(e=>{window.FAILED=String(e&&e.message||e)});

// Loads a reel's timeline, builds its scenes, and draws any single frame on request: renderAt(seconds).
const TL=gsap.timeline({paused:true});let DRAW=[],CAPS=[];
function chunks(b){const out=[];let c=[];const flush=()=>{if(c.length)out.push(c);c=[]};
 for(const w of b.caps){const len=c.reduce((n,q)=>n+q[0].length+1,0)+w[0].length;if(c.length&&(len>17||c.length>=4))flush();c.push(w);if(/[.,?!:]$/.test(w[0]))flush()}flush();return out}
function captions(x,t){const i=CAPS.findIndex((c,k)=>t>=c.a&&t<c.z);if(i<0)return;const c=CAPS[i],show=s=>s.replace(/[.,:]+$/,'').toUpperCase();
 let size=100;x.font=`800 ${size}px Baloo`;let ws=c.w.map(w=>x.measureText(show(w[0])).width),gap=26,tot=ws.reduce((a,b)=>a+b,0)+gap*(ws.length-1);const k=Math.min(1,860/tot);const u=clamp((t-c.a)/.13),s=k*(.82+.18*(1-(1-u)*(1-u)));
 x.save();x.translate(W/2,1405);x.scale(s,s);let X=-tot/2;c.w.forEach((w,j)=>{const on=t>=w[1]-.03&&(j==c.w.length-1||t<c.w[j+1][1]-.03);x.save();x.translate(X+ws[j]/2,0);if(on)x.scale(1.07,1.07);txt(x,show(w[0]),0,0,size,{fill:on?C.yellow:'#fff',stroke:26});x.restore();X+=ws[j]+gap});x.restore()}
function footnote(x,s){const p=s.split('. ');x.globalAlpha=.92;p.forEach((l,i)=>txt(x,l,W/2,1500+i*38,31,{fill:'#fff',stroke:8,w:600}));x.globalAlpha=1}
window.renderAt=t=>{TL.seek(t,false);const B=REEL.beats;let i=B.findIndex(b=>t<b.end);if(i<0)i=B.length-1;ctx.setTransform(1,0,0,1,0,0);ctx.save();DRAW[i](ctx,t);ctx.restore();ctx.setTransform(1,0,0,1,0,0);
 // swipe between scenes
 for(let j=1;j<B.length;j++){const u=(t-B[j].start+.17)/.34;if(u>0&&u<1){const dir=j%2?1:-1,X=lerp(-1700,1700,u)*dir;ctx.save();ctx.translate(W/2+X,0);ctx.transform(1,0,-.18,1,170,0);ctx.fillStyle=C.ink;ctx.fillRect(-790,0,1580,H);ctx.fillStyle=[C.yellow,C.pink,C.teal][j%3];ctx.fillRect(-730,0,1460,H);ctx.restore()}}
 if(REEL.footnote&&!B[i].data.noFootnote&&B[i].scene!='ask')footnote(ctx,REEL.footnote);captions(ctx,t);
 if(REEL.brand)txt(ctx,REEL.brand,W/2,1700,40,{fill:'#fff',stroke:10})};
window.frame=(f,q=.93)=>{renderAt(f/FPS);return cv.toDataURL('image/jpeg',q)};
(async()=>{const z=new URLSearchParams(location.search).get('reel');await new Promise((r,e)=>{const s=document.createElement('script');s.src=z;s.onload=r;s.onerror=e;document.head.append(s)});
 await Promise.all([800,600].map(w=>document.fonts.load(`${w} 40px Baloo`,'₹A')));
 for(const b of REEL.beats){if(!SCENES[b.scene])throw Error('no scene called '+b.scene);DRAW.push(SCENES[b.scene](b,TL));chunks(b).forEach(w=>CAPS.push({a:w[0][1]-.03,w}))}
 CAPS.forEach((c,i)=>c.z=Math.min(CAPS[i+1]?CAPS[i+1].a:1e9,c.w[c.w.length-1][2]+.45));
 for(let j=1;j<REEL.beats.length;j++)sfx(REEL.beats[j].start-.02,'whoosh',.5);
 window.READY=true})().catch(e=>{window.FAILED=String(e.message||e)});

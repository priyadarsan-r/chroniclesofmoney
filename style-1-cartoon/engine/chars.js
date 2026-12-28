// The cast. Body proportions and two-bone limbs come from stickman-skill by Krishna Goswami (MIT);
// faces, hair, outfits and the ink outline are redrawn for this channel.
const CAST={
 shopper:{skin:'#C98B5E',hair:'#2B1A2B',cloth:'#E8437A',trim:'#B92C5E',leg:'#34408F',shoe:'#FFC42E',bun:true,bindi:true},
 seller:{skin:'#B9794A',hair:'#241A22',cloth:'#17A673',trim:'#0F7F57',leg:'#4A3B57',shoe:'#1B1833',tash:true,pocket:true},
 banker:{skin:'#DDA878',hair:'#3A2A30',cloth:'#2B3B80',trim:'#1C2759',leg:'#1C2759',shoe:'#1B1833',suit:true,glasses:true},
 taxman:{skin:'#C58D60',hair:'#A9A7B8',cloth:'#8C6BD6',trim:'#6A4BB3',leg:'#453A66',shoe:'#1B1833',tash:true,glasses:true,pocket:true}};
const UA=102,FA=98,HR=100,TH=225,THIGH=125,SHIN=125,STAND=TH+240,TW=205;
const footY=(floor,s)=>floor-(STAND+34)*s;
/* pose: x y s face breath look lookY blink brow(up) sad(+)/angry(-) mouth(-1..1) open(0..1) wide tilt headY
   hands{l,r} in rig units, feet{l,r}, noLegs, sweat */
function figure(x,ch,p){const br=Math.sin(p.breath||0)*3,face=p.face||1,f=p.feet||{l:[-46,STAND],r:[46,STAND]};
 if(!p.noLegs)for(const k of face<0?['r','l']:['l','r']){const hip=[k=='l'?-44:44,TH-14],r=ik(hip,f[k],THIGH,SHIN,face<0?1:-1);
  limb(x,hip,r.e,64,50,ch.leg);limb(x,r.e,r.h,50,36,ch.leg);x.fillStyle=ch.shoe;x.beginPath();x.roundRect(r.h[0]-(face<0?60:22),r.h[1]+4,82,30,14);x.fill()}
 if(ch.bun&&!p.back){x.fillStyle=ch.hair;x.beginPath();x.arc(-14+(p.headX||0),-235+br+(p.headY||0),46,0,7);x.fill()}
 // neck, body
 x.fillStyle=ch.skin;x.fillRect(-26,-50+br,52,70);
 x.fillStyle=ch.cloth;x.beginPath();const hem=ch.bun?34:0,fl=ch.bun?22:0;x.moveTo(-TW/2-fl,TH+hem);x.lineTo(-TW/2,62);x.quadraticCurveTo(-TW/2,-4,-TW/2+58,-8+br);x.lineTo(TW/2-58,-8+br);x.quadraticCurveTo(TW/2,-4,TW/2,62);x.lineTo(TW/2+fl,TH+hem);x.quadraticCurveTo(0,TH+hem+16,-TW/2-fl,TH+hem);x.fill();
 if(ch.suit){x.fillStyle='#fff';x.beginPath();x.moveTo(-44,-10+br);x.lineTo(44,-10+br);x.lineTo(0,120);x.fill();x.fillStyle=C.red;x.beginPath();x.moveTo(-13,2+br);x.lineTo(13,2+br);x.lineTo(17,88);x.lineTo(0,112);x.lineTo(-17,88);x.fill();
  x.fillStyle=ch.trim;for(const s of [-1,1]){x.beginPath();x.moveTo(s*44,-12+br);x.lineTo(s*74,34);x.lineTo(s*50,48);x.lineTo(0,132);x.closePath();x.fill()}}
 else{x.strokeStyle=ch.trim;x.lineWidth=13;x.lineCap='round';x.beginPath();x.arc(0,-10+br,46,.12*Math.PI,.88*Math.PI);x.stroke();
  if(ch.bun){x.strokeStyle=C.yellow;x.lineWidth=11;x.beginPath();x.moveTo(-TW/2-8,TH+14);x.quadraticCurveTo(0,TH+32,TW/2+8,TH+14);x.stroke()}
  if(ch.pocket){x.lineWidth=6;x.strokeRect(28,64,48,50);x.fillStyle=C.yellow;x.fillRect(42,44,9,34)}}
 // arms
 p._h={};const hd=p.hands||{};for(const k of ['l','r']){const q=k=='l'?-1:1,s=[q*(TW/2-30),36+br],g=hd[k]||[q*(TW/2+4),36+br+UA+FA-16],r=ik(s,g,UA,FA,p.elb&&p.elb[k]?p.elb[k]:(p.walk?face:-q));
  limb(x,s,r.e,64,52,ch.trim);limb(x,r.e,r.h,52,40,ch.trim);limb(x,s,r.e,55,45,ch.cloth);limb(x,r.e,r.h,45,36,ch.cloth);
  x.fillStyle=ch.skin;x.beginPath();x.arc(r.h[0],r.h[1],25,0,7);x.fill();p._h[k]=[p.x+r.h[0]*p.s,p.y+r.h[1]*p.s]}
 // head
 x.save();x.translate(p.headX||0,-HR-16+br+(p.headY||0));x.rotate(p.tilt||0);
 x.fillStyle=ch.skin;for(const s of [-1,1]){x.beginPath();x.arc(s*98,14,22,0,7);x.fill()}
 x.beginPath();x.ellipse(0,0,HR,HR*.98,0,0,7);x.fill();
 if(ch.bun){x.fillStyle=C.yellow;for(const s of [-1,1]){x.beginPath();x.arc(s*100,44,11,0,7);x.fill()}}
 // hair
 x.fillStyle=ch.hair;x.beginPath();
 if(ch.bun){x.moveTo(-HR-10,22);x.quadraticCurveTo(-HR-22,-HR-22,0,-HR-20);x.quadraticCurveTo(HR+22,-HR-22,HR+10,22);x.quadraticCurveTo(HR-2,-34,8,-66);x.quadraticCurveTo(-HR+4,-34,-HR-10,22)}
 else{x.moveTo(-HR-6,-4);x.quadraticCurveTo(-HR-10,-HR-18,-10,-HR-20);x.quadraticCurveTo(HR+14,-HR-20,HR+6,-4);x.quadraticCurveTo(HR-12,-50,52,-60);x.quadraticCurveTo(-30,-40,-58,-62);x.quadraticCurveTo(-HR+6,-40,-HR-6,-4)}
 x.fill();
 const lk=(p.look||0),fx=lk*30,ly=(p.lookY||0)*12,bl=p.blink||0,wd=p.wide||0;
 if(ch.bindi){x.fillStyle=C.red;x.beginPath();x.arc(fx*.9,-34+ly*.5,7,0,7);x.fill()}
 x.fillStyle='rgba(238,75,58,.25)';for(const s of [-1,1]){x.beginPath();x.ellipse(s*58+fx*.6,40+ly,17,11,0,0,7);x.fill()}
 for(const s of [-1,1]){const ex=s*36+fx,ey=2+ly,rx=21+wd*7,ry=26+wd*11;x.strokeStyle=C.ink;x.lineCap='round';
  if(bl>.5||p.happy){x.lineWidth=8;x.beginPath();if(p.happy)x.arc(ex,ey+10,18,Math.PI*1.12,Math.PI*1.88);else{x.moveTo(ex-18,ey+4);x.lineTo(ex+18,ey+4)}x.stroke()}
  else{x.fillStyle='#fff';x.beginPath();x.ellipse(ex,ey,rx,ry*(1-bl*1.4),0,0,7);x.fill();x.lineWidth=5;x.stroke();x.fillStyle=C.ink;x.beginPath();x.arc(ex+lk*9,ey+(p.lookY||0)*11,wd>.5?9:12,0,7);x.fill();x.fillStyle='#fff';x.beginPath();x.arc(ex+lk*9+4,ey+(p.lookY||0)*11-5,3.5,0,7);x.fill()}
  const by=ey-ry-13-(p.brow||0)*10,sl=(p.sad||0)*9*s;x.strokeStyle=ch.hair;x.lineWidth=11;x.beginPath();x.moveTo(ex-19,by-sl);x.lineTo(ex+19,by+sl);x.stroke()}
 if(ch.glasses){x.strokeStyle=C.ink;x.lineWidth=6;for(const s of [-1,1]){x.beginPath();x.roundRect(s*36+fx-31,-28+ly,62,60,20);x.stroke()}x.beginPath();x.moveTo(fx-6,-2+ly);x.lineTo(fx+6,-2+ly);x.stroke()}
 const my=54+ly,mx=fx*.95,m=p.mouth||0,op=p.open||0,mw=p.mw||26;
 if(op>.04){x.fillStyle='#5A1024';x.strokeStyle=C.ink;x.lineWidth=5;x.beginPath();const w=20+op*12,h=6+op*26;if(m>.2){x.moveTo(mx-w-8,my-6);x.quadraticCurveTo(mx,my+h*2,mx+w+8,my-6);x.closePath()}else x.ellipse(mx,my+4,w*.85,h,0,0,7);x.fill();x.save();x.clip();x.fillStyle='#F2738A';x.beginPath();x.ellipse(mx,my+h*(m>.2?1.05:.95),w*.6,h*.45,0,0,7);x.fill();if(m>.2){x.fillStyle='#fff';x.fillRect(mx-60,my-10,120,11)}x.restore();x.stroke()}
 else{x.strokeStyle=C.ink;x.lineWidth=8;x.beginPath();x.moveTo(mx-mw,my-m*6);x.quadraticCurveTo(mx,my+m*22,mx+mw,my-m*6);x.stroke()}
 if(ch.tash){x.fillStyle=ch.hair;x.beginPath();x.moveTo(mx,my-28);x.quadraticCurveTo(mx+30,my-34,mx+50,my-8);x.quadraticCurveTo(mx+22,my-8,mx,my-16);x.quadraticCurveTo(mx-22,my-8,mx-50,my-8);x.quadraticCurveTo(mx-30,my-34,mx,my-28);x.fill()}
 if(p.sweat){x.fillStyle='#6CC7F2';x.strokeStyle=C.ink;x.lineWidth=4;const q=(p.sweat%1);x.beginPath();x.moveTo(84,-62+q*50);x.quadraticCurveTo(102,-34+q*50,84,-28+q*50);x.quadraticCurveTo(66,-34+q*50,84,-62+q*50);x.globalAlpha=1-q*.7;x.fill();x.stroke();x.globalAlpha=1}
 x.restore()}
const _a=mk(),_b=mk(),_ax=_a.getContext('2d',{willReadFrequently:true}),_bx=_b.getContext('2d',{willReadFrequently:true});
// person(): the figure with a clean ink outline round its silhouette, like a sticker
function person(x,ch,p,out=7){if(p.s<=0)return p;const m=x.getTransform(),k=Math.hypot(m.a,m.b),R=360*p.s*k,o=m.transformPoint({x:p.x,y:p.y});
 const X=Math.max(0,Math.floor(o.x-R)),Y=Math.max(0,Math.floor(o.y-360*p.s*k)),X2=Math.min(W,Math.ceil(o.x+R)),Y2=Math.min(H,Math.ceil(o.y+560*p.s*k)),w=X2-X,h=Y2-Y;if(w<=0||h<=0)return p;
 for(const q of [_ax,_bx]){q.setTransform(1,0,0,1,0,0);q.globalCompositeOperation='source-over';q.clearRect(X,Y,w,h)}
 _ax.setTransform(m);_ax.translate(p.x,p.y);_ax.scale(p.s,p.s);if(p.rot)_ax.rotate(p.rot);_ax.save();figure(_ax,ch,p);_ax.restore();
 _bx.drawImage(_a,X,Y,w,h,X,Y,w,h);_bx.globalCompositeOperation='source-in';_bx.fillStyle=C.ink;_bx.fillRect(X,Y,w,h);
 x.save();x.setTransform(1,0,0,1,0,0);const r=out*Math.min(1.2,Math.max(.8,k));for(let i=0;i<12;i++){const a=i*Math.PI/6;x.drawImage(_b,X,Y,w,h,X+Math.cos(a)*r,Y+Math.sin(a)*r,w,h)}x.drawImage(_a,X,Y,w,h,X,Y,w,h);x.restore();return p}
// planted-foot walk, after stickman-skill's makeWalk
function walkTo(p,t,t0,t1,x0,x1,steps){const u=ease(seg(t,t0,t1)),n=steps,q=u*n,i=Math.floor(q),f=q-i,mv=u>0&&u<1;p.x=lerp(x0,x1,u);
 if(mv){const P=v=>lerp(x0,x1,clamp(v)),st=P((i+.5)/n),sw=P(lerp((i-.5)/n,(i+1.5)/n,ease(f))),L=(X,l,q)=>[(X-p.x)/p.s+q,STAND-l],e=i%2==0;p.feet={l:e?L(st,0,-26):L(sw,Math.sin(f*Math.PI)*40,-26),r:e?L(sw,Math.sin(f*Math.PI)*40,26):L(st,0,26)};
  const s=Math.sin(q*Math.PI)*46;p.hands=Object.assign({l:[-100+s,215],r:[100-s,215]},p.hands||{});p.walk=true;p.y-=Math.sin(f*Math.PI)*8*p.s}return p}

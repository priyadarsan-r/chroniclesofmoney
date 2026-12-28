/* Scene library. Each scene is (beat, TL) => draw(x,t). A beat's "data" fills it in, and the words named in
   data ("on", "drop", ...) decide when things happen, so a new voice or script re-times the scene by itself.
   GSAP runs every tween on one paused timeline that the renderer seeks frame by frame. Matter.js does the falling. */
const cue=(b,w,n=1)=>{let k=0;for(const q of b.words)if(q[0]===w&&++k===n)return q[1];throw Error(`reel.json: beat "${b.id}" never says "${w}"`)};
const SCENES={};
const P0=(o)=>Object.assign({s:1,mouth:.6},o);
// pop-in tween used everywhere
const pop=(TL,o,k,t,v=1,d=.45)=>TL.fromTo(o,{[k]:0},{[k]:v,duration:d,ease:'back.out(2.2)',immediateRender:false},t);
// Matter.js run once up front; body positions are stored per frame so any frame can be drawn on its own
function simulate(t0,t1,setup,g=1.6){const {Engine,Bodies,Composite}=Matter,E=Engine.create({enableSleeping:false,positionIterations:14,velocityIterations:12});E.gravity.y=g;const q=setup(Bodies,E),bodies=[],log=[],N=Math.ceil((t1-t0)*FPS)+2;q.fixed.forEach(b=>Composite.add(E.world,b));let i=0;
 for(let f=0;f<N;f++){const t=t0+f/FPS;while(i<q.drops.length&&q.drops[i].t<=t){const b=q.drops[i].body;Composite.add(E.world,b);if(q.drops[i].v)Matter.Body.setVelocity(b,q.drops[i].v);if(q.drops[i].av)Matter.Body.setAngularVelocity(b,q.drops[i].av);bodies.push(b);i++}
  log.push(bodies.map(b=>[b.position.x,b.position.y,b.angle]));for(let k=0;k<4;k++)Engine.update(E,1000/FPS/4)}
 return t=>log[clamp(Math.round((t-t0)*FPS),0,N-1)]}

// 1. A product with a sticker that peels off to show the real number
SCENES.sticker=(b,TL)=>{const d=b.data,t0=b.start,r=cue(b,d.reveal),S={z:1.12,y:900,peel:0,fx:0,fy:0,fr:0,num:0,shock:0,ph:1};
 TL.to(S,{z:1,duration:r-t0,ease:'power2.out'},t0).to(S,{peel:1,duration:.28,ease:'power2.in'},r-.34).to(S,{fx:-190,fy:1300,fr:-1.5,duration:.75,ease:'power2.in'},r-.06)
  .fromTo(S,{num:0},{num:1,duration:.5,ease:'back.out(2.6)',immediateRender:false},r).to(S,{shock:1,duration:.18},r+.05).to(S,{z:1.1,y:860,duration:.35,ease:'power3.out'},r);
 sfx(r-.32,'cloth2',.9,1.2);sfx(r,'impactpunch-heavy-001',.9);sfx(r+.04,'impactbell-heavy-002',.35,1.3);
 return (x,t)=>{const k=shake(t,r,20);camera(x,{x:540,y:S.y,z:S.z,sx:k[0],sy:k[1]});shop(x);
  box(x,250,372,580,130,26,C.cream,9);txt(x,'MOBILE SHOP',540,437,86,{fill:C.red});
  const sh=S.shock,wob=Math.sin(t*3);
  person(x,CAST.shopper,{x:205,y:915,s:.98,breath:t*2.4,look:.8,lookY:.1+sh*.1,wide:sh,brow:sh?1.6:.7,sad:sh*.6,mouth:sh?0:1,open:sh?.95:.45,blink:sh?0:blinkAt(t),headY:-sh*14,tilt:.05*wob*(1-sh),hands:sh?{l:[-64,-70],r:[62,-66]}:{l:[-60,130],r:[70,120]}});
  person(x,CAST.seller,{x:880,y:915,s:.98,breath:t*2.1,look:sh?-.1+Math.sin(t*7)*.9:-.7,lookY:0,brow:sh?1:.5,sad:sh,mouth:sh?-.5:1,open:sh?0:.35,mw:sh?18:30,sweat:sh?t*1.4:0,blink:blinkAt(t,1),tilt:-.05*wob,hands:{l:[-180,40+wob*8],r:[90,200]}});
  x.fillStyle='#8E4E2A';x.fillRect(-300,1262,W+600,900);x.fillStyle='#C9793F';x.fillRect(-300,1232,W+600,52);x.fillStyle=C.ink;x.fillRect(-300,1226,W+600,8);x.fillRect(-300,1282,W+600,7);
  at(x,540,890,1+S.num*.05-.05*(S.num>0),Math.sin(t*1.7)*.012,()=>{phone(x,390,690,S.num>0?C.cream:'#DCEBFF',()=>{if(S.num>0){rays(x,0,0,C.cream,'#FFE3A0',t*4);at(x,0,0,S.num,-.06,()=>{txt(x,d.back,0,-10,168,{fill:C.red,stroke:20,sc:C.ink,max:330});txt(x,'EXTRA',0,118,76)})}else phoneUI(x,390,690)});
   if(S.fy<1290)at(x,S.fx,-20+S.fy,1,-.07+S.fr-S.peel*.12,()=>{x.save();x.transform(1,S.peel*.16,0,1-S.peel*.2,0,0);star(x,18,235,205,.1);x.fillStyle=C.red;x.fill();x.strokeStyle=C.ink;x.lineWidth=9;x.lineJoin='round';x.stroke();star(x,18,212,186,.1);x.strokeStyle='#fff';x.lineWidth=5;x.stroke();
    txt(x,d.front[0],0,-66,88,{fill:'#fff',max:340});txt(x,d.front[1],0,22,112,{fill:C.yellow});txt(x,d.small,0,112,56,{fill:'#fff'});
    if(S.peel>.02){x.fillStyle='#F7D9D2';x.strokeStyle=C.ink;x.lineWidth=7;const c=S.peel*130;x.beginPath();x.moveTo(232-c,-120);x.lineTo(232-c*.2,-120+c*1.3);x.lineTo(232-c*1.25,-110+c);x.closePath();x.fill();x.stroke()}x.restore()})})}};

// 2. Instalments drop and stack up to the price
SCENES.blocks=(b,TL)=>{const d=b.data,n=d.count,tA=cue(b,d.drop)-.1,tQ=cue(b,d.puzzle),tE=cue(b,d.total),step=Math.min(.36,(tE-.55-tA)/n),bw=370,bh=112,F=1270;
 const S={ph:0,eq:0,who:0,q:0,z:1};pop(TL,S,'ph',b.start+.05);pop(TL,S,'eq',tE);TL.to(S,{z:1.09,duration:2.2,ease:'sine.inOut'},tA).to(S,{z:1,duration:.4,ease:'power2.out'},tE);pop(TL,S,'q',tQ+.1,1,.5);TL.to(S,{who:1,duration:.45,ease:'back.out(1.5)'},tQ-.12);
 const r=rng(3),lands=[];const pos=simulate(tA-.2,b.end+.3,B=>({fixed:[B.rectangle(780,F+60,900,120,{isStatic:true,friction:1})],drops:[...Array(n)].map((_,i)=>({t:tA+i*step-.05,av:(r()-.5)*.012,body:B.rectangle(780+(r()-.5)*24,F-(i+1)*bh-300,bw,bh,{friction:.95,frictionStatic:2,restitution:.12,density:.004,chamfer:{radius:6}})}))}),2.6);
 for(let i=0;i<n;i++){const L=tA+i*step+.2;lands.push(L);sfx(L,'impactwood-medium-00'+i%5,.75,.9+i*.07)}sfx(tE,'impactbell-heavy-000',.3,1.5);sfx(tQ,'impactplank-medium-002',.4,.8);
 const cols=[C.red,C.yellow,C.green,C.pink,C.blue,'#8C6BD6'];
 return (x,t)=>{const last=lands.filter(v=>v<=t).pop()||0,k=shake(t,last,6,.16);camera(x,{x:540,y:900,z:S.z,sx:0,sy:k[1]});rays(x,540,900,C.teal,'#16ACA1',t);x.fillStyle=C.tealD;x.fillRect(-300,F,W+600,900);x.fillStyle=C.ink;x.fillRect(-300,F-4,W+600,8);
  const cnt=lands.filter(v=>v<=t).length;
  at(x,275,F-342,S.ph,Math.sin(t*1.6)*.01,()=>phone(x,380,672,'#DCEBFF',()=>phoneUI(x,380,672)));
  at(x,275,F-342-420,S.ph,Math.sin(t*2.2)*.035,()=>tag(x,rs(d.price),88));
  if(t<tA+.4){const g={x:800,y:footY(F,.98),s:.98,breath:t*2.4,look:-.8,lookY:-.1,brow:1,mouth:1,open:.5,face:1,blink:blinkAt(t),tilt:-.05+Math.sin(t*5)*.03,hands:{l:[-70,100+Math.sin(t*10)*8],r:[70,100+Math.sin(t*10)*8]}},o=tA-.45;if(t>o){g.hands=null;g.look=.8;walkTo(g,t,o,tA+.3,800,1330,4)}person(x,CAST.shopper,g)}
  if(t>=tA)pos(t).forEach((p,i)=>at(x,p[0],p[1],1,p[2],()=>{box(x,-bw/2,-bh/2,bw,bh,14,cols[i%6],8);txt(x,d.label,0,0,76,{fill:i%6==1?C.ink:'#fff'})}));
  if(cnt){const u=ease(seg(t,last,last+.2));at(x,790,F-342-420,1+.12*Math.sin(u*Math.PI),0,()=>tag(x,rs(cnt*d.each),88,'#fff'))}
  if(S.eq&&S.q<1)at(x,540,350,S.eq*(1-clamp(S.q)),0,()=>{x.fillStyle=C.yellow;x.beginPath();x.arc(0,0,74,0,7);x.fill();x.strokeStyle=C.ink;x.lineWidth=9;x.stroke();x.fillStyle=C.ink;x.fillRect(-36,-24,72,16);x.fillRect(-36,10,72,16)});
  if(S.who>0){const g=Math.sin(t*5);person(x,CAST.shopper,{x:530,y:lerp(2000,985,S.who),s:.98,breath:t*2.4,look:Math.sin((t-tQ)*4.2),lookY:-.4,brow:1.2,sad:.5,mouth:-.35,mw:18,blink:blinkAt(t),tilt:.09*Math.sin((t-tQ)*4.2),hands:{l:[-150,120],r:[84,-150+g*9]},elb:{r:1}});
   [[290,360,-.22],[790,360,.22],[540,300,0]].forEach(([X,Y,a],i)=>at(x,X,Y+Math.sin(t*3+i)*12,S.q,a,()=>txt(x,'?',0,0,230,{fill:C.yellow,stroke:26})))}}};

// 3. The bank pops up
SCENES.bank=(b,TL)=>{const d=b.data,q=cue(b,d.cue),S={up:0,bub:0,z:1,door:0};TL.to(S,{z:1.16,duration:b.end-b.start,ease:'power1.inOut'},b.start).to(S,{up:1,duration:.42,ease:'back.out(1.7)'},q-.15);pop(TL,S,'bub',q+.22);sfx(q-.1,'dooropen-1',.5,1.3);sfx(q+.22,'impactpunch-medium-001',.6,1.2);
 return (x,t)=>{camera(x,{x:540,y:880,z:S.z});rays(x,540,900,C.blue,'#4775F2',t);x.fillStyle=C.blueD;x.fillRect(-300,1270,W+600,900);
  const col=(X,w)=>{box(x,X,640,w,620,6,C.cream,8);x.fillStyle='rgba(27,24,51,.12)';for(let i=1;i<4;i++)x.fillRect(X+w*i/4-4,650,7,600);box(x,X-14,622,w+28,34,8,'#fff',8);box(x,X-14,1236,w+28,36,8,'#fff',8)};
  box(x,110,640,860,630,0,'#E6D6B4',8);box(x,330,740,420,530,10,'#2A2350',8);
  x.save();x.beginPath();x.rect(330,300,420,968);x.clip();person(x,CAST.banker,{x:540,y:lerp(1600,1062,S.up),s:.98,breath:t*2.6,look:0,brow:1,mouth:1,open:.55,happy:t%1.6>1.2,hands:{l:[-86,60],r:[96,90+Math.sin(t*9)*14]}});x.restore();
  for(const X of [150,850])col(X,84);
  x.beginPath();x.moveTo(60,622);x.lineTo(540,392);x.lineTo(1020,622);x.closePath();x.fillStyle='#fff';x.fill();x.strokeStyle=C.ink;x.lineWidth=9;x.lineJoin='round';x.stroke();txt(x,d.sign,540,540,112,{fill:C.blueD});
  if(S.bub)at(x,540,700,S.bub,-.04,()=>{bubble(x,600,150,20,C.yellow);txt(x,d.bubble,0,0,124,{max:560})})}};

// 4. The bill grows line by line, with a visitor for each line
SCENES.bill=(b,TL)=>{const d=b.data,L=d.lines,F=1290,on=L.map(l=>cue(b,l.on)),n=L.length,LH=112,top=222,S={h:150,z:1,y:900,x:540,r:0,line:L.map(()=>({v:0})),st:0};
 TL.fromTo(S,{h:20},{h:190,duration:.5,ease:'power3.out'},b.start);sfx(b.start+.05,'cloth1',.7,1.3);
 on.forEach((t,i)=>{TL.to(S,{h:190+LH*(i+1),duration:.35,ease:'back.out(1.6)'},t-.3);pop(TL,S.line[i],'v',t-.05,1,.35);TL.to(S,{z:1.12,y:800+i*30,duration:.35,ease:'power3.out'},t-.15).to(S,{z:1,y:900,duration:.7,ease:'power2.inOut'},t+1.25);sfx(t-.3,'cloth3',.8,1.2);sfx(t,'impacttin-medium-00'+i,.5,1.1)});
 L.forEach((l,i)=>{S.line[i].p=1;if(!l.punch)return;const t=cue(b,l.punch);TL.to(S.line[i],{p:1.35,duration:.3,ease:'back.out(3)'},t);TL.to(S,{z:1.16,y:820,duration:1.6,ease:'power2.inOut'},t-.1);S.jump=t;sfx(t,'impactpunch-medium-002',.7)});
 const s0=L[0].strike?cue(b,L[0].strike):null;if(s0){TL.fromTo(S,{st:0},{st:1,duration:.22,ease:'power3.in',immediateRender:false},s0+.16);sfx(s0+.38,'impactwood-heavy-001',1,.8)}
 
 // visitors: each line can bring one on ("who", holding "sign"), and the seller stamps a struck line
 const V=[];L.forEach((l,i)=>{const nx=on[i+1]?on[i+1]-.55:b.end+2;if(l.who)V.push({c:l.who,a:i?on[i]-.5:b.start-.3,z:i==0&&s0?s0-1:nx,sign:l.sign,red:i==n-1});if(i==0&&s0)V.push({c:'seller',a:s0-.6,z:nx,stamp:1})});
 return (x,t)=>{const k=s0?shake(t,s0+.38,20,.3):[0,0];camera(x,{x:S.x,y:S.y,z:S.z,sx:k[0],sy:k[1]});x.fillStyle='#F58A6C';x.fillRect(-300,-300,W+600,H+600);x.fillStyle='#F79A7E';for(let i=0;i<8;i++)x.fillRect(-300+i*220,-300,110,1600);x.fillStyle='#D9654B';x.fillRect(-300,F,W+600,900);x.fillStyle=C.ink;x.fillRect(-300,F-4,W+600,8);
  // paper
  const X=130,w=820,h=S.h;x.fillStyle=C.paper;x.strokeStyle=C.ink;x.lineWidth=9;x.lineJoin='round';x.beginPath();x.moveTo(X,top);x.lineTo(X+w,top);x.lineTo(X+w,top+h);const z=20;for(let i=1;i<=z;i++)x.lineTo(X+w-i*w/z,top+h+(i%2?22:0));x.closePath();x.fill();x.stroke();
  box(x,X-34,top-34,w+68,58,29,C.red,9);
  x.save();x.beginPath();x.rect(X,top,w,h);x.clip();txt(x,d.title,540,top+90,82);x.setLineDash([16,12]);x.strokeStyle=C.grey;x.lineWidth=5;x.beginPath();x.moveTo(X+40,top+148);x.lineTo(X+w-40,top+148);x.stroke();x.setLineDash([]);x.restore();
  L.forEach((l,i)=>{const v=S.line[i].v;if(v<=0)return;const Y=top+206+i*LH,off=i==0&&S.st>=1;x.globalAlpha=off?.38:1;at(x,540,Y,v,0,()=>{txt(x,l.label,-w/2+40,0,58,{align:'left',w:600,max:470});txt(x,l.value,w/2-40,0,88*S.line[i].p,{align:'right',fill:C.red});if(off){x.fillStyle=C.ink;x.fillRect(w/2-300,-5,270,11)}});x.globalAlpha=1;
   if(i==0&&S.st>0)at(x,415,Y,lerp(3.2,1,S.st),-.05,()=>{x.globalAlpha=Math.min(1,S.st*1.5);stamp(x,l.stamp,66,C.green);x.globalAlpha=1})});
  // shopper, more shocked with every line
  const c=on.filter(v=>v<=t).length,relief=s0&&t>s0+.4&&t<on[1]-.1,lastOn=[...on,S.jump||1e9].filter(v=>v<=t).pop()||-9,jump=Math.max(0,Math.sin(seg(t,lastOn,lastOn+.35)*Math.PI))*40,sh=relief?0:c/n,s=.68;
  person(x,CAST.shopper,{x:265,y:footY(F,s)-jump,s,breath:t*2.5,look:relief?.7:.5,lookY:relief?0:-.8,wide:relief?0:sh,brow:relief?.6:.6+sh,sad:relief?0:sh,mouth:relief?1:-.4,open:relief?.5:(t<lastOn+1?.35+sh*.6:0),happy:relief&&t%1.4>.7,sweat:c>=2?t:0,blink:blinkAt(t),tilt:Math.sin(t*2)*.04,hands:relief?{l:[-120,40],r:[120,40]}:c>=2?{l:[-70,-80],r:[70,-80]}:{l:[-120,200],r:[60,60]}});
  for(const v of V){if(t<v.a||t>v.z+.6)continue;const q=P0({x:0,y:footY(F,s),s,face:-1,breath:t*2,look:-.7,lookY:-.1,brow:.7,mouth:.9,blink:blinkAt(t,.8)});const IN=v.a+.6;
   const up=v.stamp?-(20+130*Math.sin(clamp(seg(t,s0-.15,s0+.9))*Math.PI)):-20+Math.sin(t*5)*10;
   q.hands={l:[-176,up],r:[100,206]};if(t<=IN)walkTo(q,t,v.a,IN,1240,810,3);else if(t>=v.z){q.face=1;q.look=.7;walkTo(q,t,v.z,v.z+.55,810,1260,3)}else{q.x=810;q.open=v.red||v.stamp?.4:.25*Math.abs(Math.sin(t*9))}
   at(x,q.x-176*s,q.y+up*s,1,v.stamp?.06:-.1,()=>{if(v.stamp){box(x,-15,-64,30,64,14,'#A8683C',7);box(x,-58,-108,116,46,8,C.green,7)}else at(x,0,-112,1,0,()=>sign(x,v.sign,66,v.red?C.red:C.yellow,v.red?'#fff':C.ink))});person(x,CAST[v.c],q)}}};

// 5. The total lands and the coins escape
SCENES.total=(b,TL)=>{const d=b.data,q=cue(b,d.on),t0=b.start,S={v:0,sub:0,z:1.05};TL.to(S,{z:1,duration:.5},t0);pop(TL,S,'v',q-.02,1,.5);const e=b.words.find(w=>w[0]=='extra');pop(TL,S,'sub',e?e[1]:q+.8);sfx(q,'impactpunch-heavy-003',1);sfx(q+.05,'impactbell-heavy-001',.4,1.2);
 const r=rng(11),N=34;const pos=simulate(t0,b.end+.3,B=>({fixed:[B.rectangle(540,1360,1500,100,{isStatic:true}),B.rectangle(-40,900,80,2400,{isStatic:true}),B.rectangle(1120,900,80,2400,{isStatic:true})],drops:[...Array(N)].map((_,i)=>({t:q-.1+i*.03,v:{x:(r()-.5)*26,y:-20-r()*17},av:(r()-.5)*.3,body:B.circle(540+(r()-.5)*60,1010,36,{restitution:.5,friction:.2})}))}),1.5);
 for(let i=0;i<9;i++)sfx(q+.25+i*.13,'impactmetal-light-00'+i%5,.3,1.5+r()*.5);
 return (x,t)=>{const k=shake(t,q,24,.4);camera(x,{x:540,y:900,z:S.z,sx:k[0],sy:k[1]});rays(x,540,620,C.red,'#F25C4C',t*2.4,16);x.fillStyle='#C23527';x.fillRect(-300,1310,W+600,900);x.fillStyle=C.ink;x.fillRect(-300,1306,W+600,8);
  const s=.8,h=t>q;person(x,CAST.shopper,{x:540,y:footY(1310,s),s,breath:t*3,look:0,lookY:h?-.7:.6,wide:h?1:.3,brow:1.4,sad:1,mouth:-.6,open:h?.8:0,sweat:t,hands:{l:[-74,132],r:[74,132]}});
  at(x,540,footY(1310,s)+130*s,1,0,()=>{box(x,-92,-40,184,104,16,'#8E4E2A',8);x.fillStyle='#6E3A1D';x.beginPath();x.moveTo(-92,-40);x.lineTo(0,-6);x.lineTo(92,-40);x.fill();x.stroke()});
  if(t>q-.1)pos(t).forEach(p=>at(x,p[0],p[1],1,0,()=>coin(x,36,p[2])));
  if(S.v)at(x,540,430,S.v,-.05,()=>txt(x,d.value,0,-30,320,{fill:C.yellow,stroke:44}));
  if(S.sub)at(x,540,592,S.sub,.04,()=>{box(x,-190,-62,380,124,24,'#fff',10);txt(x,d.sub,0,0,112)})}};

// 6. Money you could have kept flies away down the street
SCENES.flyaway=(b,TL)=>{const d=b.data,a=cue(b,d.offerOn),q=cue(b,d.on),S={sg:0,n:0,run:0};pop(TL,S,'sg',a);pop(TL,S,'n',a+.75);TL.to(S,{run:1,duration:b.end-q+.2,ease:'power1.in'},q-.1);sfx(a,'impactwood-medium-002',.6,1.1);for(let i=0;i<10;i++)sfx(q-.1+i*.26,'cloth'+(1+i%4),.55,1.5);sfx(b.start+.2,'auto',.5);
 return (x,t)=>{camera(x,{x:540,y:900,z:1+.04*S.run});street(x,t,0);
  at(x,lerp(-260,1700,seg(t,b.start,b.start+4.2)),1262,.92,0,()=>auto(x,t));
  if(S.sg)at(x,272,470,S.sg,Math.sin(t*1.5)*.012,()=>{x.fillStyle='#6B6782';x.fillRect(-14,120,28,680);x.strokeStyle=C.ink;x.lineWidth=7;x.strokeRect(-14,120,28,680);box(x,-215,-140,430,290,26,C.green,10);txt(x,d.offer,0,-40,122,{fill:'#fff',max:390});txt(x,d.offerSub,0,72,50,{fill:'#fff',max:380})});
  const s=.8,go=S.run,hop=go>0?Math.abs(Math.sin((t-q)*6.2))*110:0,nx=lerp(775,860,go),ny=lerp(500,270,go)+Math.sin(t*4)*18;
  person(x,CAST.shopper,{x:lerp(610,690,ease(go*1.6)),y:footY(1300,s)-hop,s,breath:t*2.5,look:.7,lookY:-.9,wide:go>0?.8:0,brow:1.2,sad:go>0?1:0,mouth:go>0?-.4:1,open:go>0?.7:.5,blink:go>0?0:blinkAt(t),hands:go>0?{l:[40,-150],r:[150,-120]}:{l:[-110,190],r:[120,20]},feet:hop>30?{l:[-60,STAND-50],r:[64,STAND-20]}:null});
  if(S.n)at(x,nx,ny,S.n,-.08+Math.sin(t*3)*.05,()=>{wings(x,260,Math.sin(t*(go>0?24:13))*.55+.1);note(x,320,166,d.value)})}};

// 7. Two prices, side by side
SCENES.compare=(b,TL)=>{const d=b.data,tap=cue(b,'tap'),a=cue(b,d.left.on),c=cue(b,d.right.on)-.9,S={ph:1,fin:0,l:0,r:0,stop:0};TL.to(S,{fin:1,duration:Math.max(.3,tap-b.start-.1),ease:'power2.in'},b.start+.05);pop(TL,S,'stop',tap,1,.3);TL.to(S,{ph:0,duration:.3,ease:'back.in(1.6)'},a-.75);TL.fromTo(S,{l:0},{l:1,duration:.5,ease:'back.out(1.5)',immediateRender:false},a-.2).fromTo(S,{r:0},{r:1,duration:.5,ease:'back.out(1.5)',immediateRender:false},c);
 sfx(tap,'impactpunch-medium-003',.8);sfx(a-.1,'impactwood-medium-001',.7);sfx(c+.1,'impactwood-medium-003',.7,.9);
 const card=(x,o,fill,fg)=>{box(x,-235,-250,470,500,36,'#fff',11);x.save();x.beginPath();x.roundRect(-230,-245,460,132,[31,31,0,0]);x.fillStyle=fill;x.fill();x.restore();x.fillStyle=C.ink;x.fillRect(-235,-116,470,9);txt(x,o.title,0,-180,72,{fill:'#fff',max:410});txt(x,o.value,0,10,138,{fill:fg,max:420});txt(x,o.sub,0,150,50,{w:600,max:410})};
 return (x,t)=>{const k=shake(t,tap,14,.3);camera(x,{x:540,y:900,z:1,sx:k[0],sy:k[1]});rays(x,540,900,'#7C5CD6','#8768DE',t);x.fillStyle='#5B3FB0';x.fillRect(-300,1310,W+600,900);x.fillStyle=C.ink;x.fillRect(-300,1306,W+600,8);
  const F=1310,s=.86,wR=t>c+.2,wL=t>a&&!wR;
  if(S.ph>0){at(x,540,690,S.ph,0,()=>{phone(x,450,800,'#DCEBFF',()=>phoneUI(x,450,800))});if(S.fin<1||S.stop<1||1)at(x,lerp(980,640,S.fin)+(S.stop>0?26:0),lerp(1500,1075,S.fin)+(S.stop>0?30:0),S.ph,-.35,()=>{box(x,-34,-40,68,300,34,CAST.shopper.skin,9);box(x,-20,-28,40,46,18,'#F6C6A8',5)})}
  if(S.stop&&S.ph>0)at(x,540,560,S.stop*S.ph,-.08,()=>{star(x,12,265,205);x.fillStyle=C.red;x.fill();x.strokeStyle=C.ink;x.lineWidth=11;x.lineJoin='round';x.stroke();txt(x,'WAIT!',0,0,150,{fill:'#fff'})});
  if(S.l)at(x,lerp(-300,285,S.l),540,1,-.02+Math.sin(t*1.7)*.008,()=>card(x,d.left,C.green,C.green));if(S.r)at(x,lerp(1400,795,S.r),540,1,.02+Math.sin(t*1.7+1)*.008,()=>card(x,d.right,C.red,C.red));
  if(S.ph<.3){const u=ease(seg(t,a-.6,a-.2)),rt=t>c+1;person(x,CAST.shopper,{x:540,y:lerp(1950,footY(F,.72),u),s:.72,breath:t*2.4,look:rt?-.8:wR?.8:wL?-.8:0,lookY:-.8,brow:1,mouth:rt?1:.2,open:rt?.4:0,blink:blinkAt(t),tilt:rt?-.06:wR?.06:-.06,hands:rt?{l:[-150,-110],r:[96,150]}:wR?{l:[-96,180],r:[150,-110]}:wL?{l:[-150,-110],r:[96,180]}:{}})}}};

// 8. Straight to the viewer
SCENES.ask=(b,TL)=>{const d=b.data,t0=b.start,S={b:0,c:0,z:1};pop(TL,S,'b',t0+.1,1,.5);pop(TL,S,'c',cue(b,'you'),1,.45);TL.to(S,{z:1.06,duration:b.end-t0,ease:'none'},t0);sfx(t0+.12,'impactplank-medium-001',.5,1.3);sfx(cue(b,'you'),'impactbell-heavy-003',.3,1.7);
 return (x,t)=>{camera(x,{x:540,y:900,z:S.z});rays(x,540,1000,C.yellow,'#FFD056',t);
  person(x,CAST.shopper,{x:540,y:1215,s:1.32,breath:t*2.4,look:0,brow:1+.4*Math.sin(t*4),mouth:1,open:.3+.25*Math.abs(Math.sin(t*8)),blink:blinkAt(t),tilt:Math.sin(t*2.6)*.05,hands:{l:[-128,150],r:[205,-60+Math.sin(t*9)*22]}},9);
  if(S.b)at(x,540,440,S.b,-.03+Math.sin(t*2)*.008,()=>{bubble(x,860,350,40);txt(x,d.lines[0],0,-78,124);txt(x,d.lines[1],0,66,164,{fill:C.red,max:780})});
  if(S.c)at(x,540,1580,S.c,0,()=>{box(x,-330,-52,660,104,52,C.ink,0);txt(x,d.sub,0,0,52,{fill:'#fff',w:600,max:600})})}};

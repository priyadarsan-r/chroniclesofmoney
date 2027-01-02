"""Models and renders the cut-out objects with Blender Cycles. usage: python props.py <out dir> <size px> <samples> name[:frame/frames] ..."""
import bpy, math, random, sys, os
from mathutils import Vector, Matrix
HERE=os.path.dirname(os.path.abspath(__file__)); OUT,PX,SPP=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
S=None
def fresh():
    global S
    bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
FONT={}
def font(w):
    return bpy.data.fonts.load(f'{HERE}/fonts/InterTight-{w}.ttf',check_existing=True)
def mat(c=.5,rough=.4,metal=0.,bump=0.,scale=8.,img=None,coat=0.,emit=0.,dims=None,glass=False,rgb=None):
    m=bpy.data.materials.new('m');m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;b=n['Principled BSDF']
    b.inputs['Base Color'].default_value=(*(rgb or (c,c,c)),1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal;b.inputs['Coat Weight'].default_value=coat
    if glass:b.inputs['Alpha'].default_value=.16
    if bump:
        t=n.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=scale;t.inputs['Detail'].default_value=9;k=n.new('ShaderNodeBump');k.inputs['Strength'].default_value=bump;k.inputs['Distance'].default_value=.05;co=n.new('ShaderNodeTexCoord');l.new(co.outputs['Object'],t.inputs['Vector']);l.new(t.outputs['Fac'],k.inputs['Height']);l.new(k.outputs['Normal'],b.inputs['Normal'])
        r=n.new('ShaderNodeMapRange');r.inputs['To Min'].default_value=.72;r.inputs['To Max'].default_value=1.2;x=n.new('ShaderNodeVectorMath');x.operation='SCALE';x.inputs[0].default_value=rgb or (c,c,c);l.new(t.outputs['Fac'],r.inputs['Value']);l.new(r.outputs['Result'],x.inputs['Scale']);l.new(x.outputs['Vector'],b.inputs['Base Color'])
    if img:
        t=n.new('ShaderNodeTexImage');t.image=bpy.data.images.load(f'{HERE}/tex/{img}.png');t.extension='EXTEND';co=n.new('ShaderNodeTexCoord')
        if img=='receipt':l.new(co.outputs['UV'],t.inputs['Vector'])
        else:
            mp=n.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1/dims[0],1/dims[1],1);mp.inputs['Location'].default_value=(.5,.5,0);l.new(co.outputs['Object'],mp.inputs['Vector']);l.new(mp.outputs['Vector'],t.inputs['Vector'])
        l.new(t.outputs['Color'],b.inputs['Base Color'])
        if emit:l.new(t.outputs['Color'],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=emit
    return m
def link(o,m,loc=(0,0,0),rot=(0,0,0),scale=None):
    S.collection.objects.link(o);o.location=loc;o.rotation_euler=[math.radians(a) for a in rot]
    if scale:o.scale=scale
    if m:o.data.materials.clear();o.data.materials.append(m)
    return o
def smooth(me,a=35):me.shade_smooth();me.set_sharp_from_angle(angle=math.radians(a))
def lathe(pts,m,seg=96,mod=None,**k):
    v=[];f=[]
    for i,(r,y) in enumerate(pts):
        for j in range(seg):
            a=2*math.pi*j/seg;q=r*(mod(i,j) if mod else 1);v.append((q*math.cos(a),y,q*math.sin(a)))
    for i in range(len(pts)-1):
        for j in range(seg):
            j2=(j+1)%seg;f.append((i*seg+j,(i+1)*seg+j,(i+1)*seg+j2,i*seg+j2))
    f.append(tuple(range(seg)));f.append(tuple(reversed(range((len(pts)-1)*seg,len(pts)*seg))))
    me=bpy.data.meshes.new('l');me.from_pydata(v,[],f);me.validate();smooth(me);return link(bpy.data.objects.new('l',me),m,**k)
def box(w,h,d,m,bev=.02,**k):
    me=bpy.data.meshes.new('b');x,y,z=w/2,h/2,d/2;me.from_pydata([(a*x,b*y,c*z) for a in(-1,1) for b in(-1,1) for c in(-1,1)],[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)])
    o=link(bpy.data.objects.new('b',me),m,**k)
    if bev:q=o.modifiers.new('v','BEVEL');q.width=bev;q.segments=3
    return o
def rrect(w,h,r,ext,m,bev=.01,**k):
    cu=bpy.data.curves.new('r','CURVE');cu.dimensions='2D';cu.fill_mode='BOTH';cu.extrude=ext;cu.bevel_depth=bev;cu.bevel_resolution=4;sp=cu.splines.new('POLY');P=[]
    for cx,cy,a0 in((w/2-r,h/2-r,0),(-w/2+r,h/2-r,90),(-w/2+r,-h/2+r,180),(w/2-r,-h/2+r,270)):
        for i in range(17):a=math.radians(a0+i*90/16);P.append((cx+r*math.cos(a),cy+r*math.sin(a)))
    sp.points.add(len(P)-1);[setattr(sp.points[i],'co',(*p,0,1)) for i,p in enumerate(P)];sp.use_cyclic_u=True
    return link(bpy.data.objects.new('r',cu),m,**k)
def text(s,size,ext,m,w=800,bev=.008,**k):
    cu=bpy.data.curves.new('t','FONT');cu.body=s;cu.font=font(w);cu.size=size;cu.extrude=ext;cu.bevel_depth=bev;cu.bevel_resolution=3;cu.align_x='CENTER';cu.align_y='CENTER';return link(bpy.data.objects.new('t',cu),m,**k)
def torus(R,r,m,**k):return lathe([(R+r*math.cos(a),r*math.sin(a)) for a in[2*math.pi*i/20 for i in range(20)]]+[(R+r,0)],m,seg=128,**k)
def rod(a,b,r,m):
    a,b=Vector(a),Vector(b);d=b-a;o=lathe([(r,0),(r,d.length)],m,seg=16);o.matrix_world=Matrix.Translation(a)@Vector((0,1,0)).rotation_difference(d).to_matrix().to_4x4();return o
def group(objs,loc=(0,0,0),rot=(0,0,0)):
    e=bpy.data.objects.new('e',None);S.collection.objects.link(e)
    for o in objs:o.parent=e
    e.location=loc;e.rotation_euler=[math.radians(a) for a in rot];return e
def coin(m,m2):
    prof=[(.001,-.06),(.84,-.06),(.87,-.085),(.97,-.085),(1,-.06),(1,.06),(.97,.085),(.87,.085),(.84,.06),(.001,.06)]
    o=lathe(prof,m,seg=240,mod=lambda i,j:(1-.012*(j%4<2)) if i in(4,5) else 1);t=text('₹',1.25,.035,m2,loc=(0,.065,.02),rot=(-90,0,0));r=torus(.74,.012,m2,loc=(0,.062,0));t2=text('₹',1.25,.035,m2,loc=(0,-.065,.02),rot=(90,0,0));return group([o,t,r,t2])
A=(1,.07,0)
def p_coin(u):m=mat(.66,.42,1,.06,40);g=coin(m,mat(.75,.22,1));g.rotation_euler=(math.radians(68),math.radians(0),0);g.rotation_mode='XYZ';e=group([g],rot=(0,u*180+22,14));return (0,0,1)
def p_stacks(u):
    random.seed(2);m=mat(.66,.42,1,.06,40);m2=mat(.75,.22,1)
    for x,z,n in((-1.5,-.2,7),(.55,-.5,12),(2.45,.1,4)):
        for i in range(n):g=coin(m,m2);g.location=(x+random.uniform(-.05,.05),i*.172,z+random.uniform(-.05,.05));g.rotation_euler=(0,random.uniform(0,6),0)
    g=coin(m,m2);g.rotation_mode='XYZ';g.rotation_euler=(math.radians(70),0,0);e=group([g],loc=(-.35,.86,1.15),rot=(0,14,0));return (.12,.42,1)
def p_tag(u):
    pap=mat(.9,.6);a=rrect(1.5,2.1,.12,.012,pap,loc=(0,0,0));f=rrect(1.46,2.06,.11,0,mat(img='tagfront',dims=(1.46,2.06),rough=.6),bev=0,loc=(0,0,.026));b=rrect(1.46,2.06,.11,0,mat(img='tagback',dims=(1.46,2.06),rough=.6),bev=0,loc=(0,0,-.026))
    met=mat(.7,.25,1);h=torus(.09,.028,met,loc=(0,.88,.0),rot=(90,0,0));k=lathe([(.075,-.034),(.075,.034)],mat(.02,.9),loc=(0,.88,0),rot=(90,0,0));group([a,f,b,h,k],rot=(4,u*180-16,3))
    st=mat(.12,.8);P=[(0,.88,.06),(.05,1.1,.05),(.12,1.4,0),(.05,1.8,-.05)];Q=[(0,.88,-.06),(-.06,1.1,-.05),(-.02,1.4,0),(.05,1.8,-.05)]
    for L in(P,Q):[rod(L[i],L[i+1],.013,st) for i in range(3)]
    return (0,0,1)
def phonebody(back=False):
    fr=mat(.55,.25,1);o=[rrect(1.5,3.15,.24,.055,fr,bev=.03)]
    if back:
        gl=mat(.09,.18,0,coat=1);o+=[rrect(1.47,3.12,.23,.005,gl,loc=(0,0,.085)),rrect(.74,.74,.18,.03,gl,loc=(-.32,1.12,.11),bev=.02)]
        for x,y in((-.49,1.28),(-.49,.96),(-.15,1.12)):o+=[lathe([(.15,0),(.15,.07),(.125,.08),(.12,.05),(.001,.05)],fr,loc=(x,y,.13),rot=(90,0,0)),lathe([(.085,0),(.085,.055),(.05,.062),(.001,.064)],mat(.01,.05,0,coat=1),loc=(x,y,.13),rot=(90,0,0))]
        o+=[text('₹',.5,.002,mat(.5,.2,1),loc=(0,-.1,.095),bev=.001)]
    else:o+=[rrect(1.49,3.14,.23,.004,mat(.01,.1,0,coat=1),loc=(0,0,.082)),rrect(1.4,3.04,.19,0,mat(img='screen',dims=(1.4,3.04),rough=.12,emit=.55,coat=1),bev=0,loc=(0,0,.099))]
    return o
def p_phone(u):group(phonebody(),rot=(-4,-30+u*22,3));return (0,.02,1)
def p_phones(u):group(phonebody(True),loc=(-.62,.12,-.5),rot=(-4,24,8));group(phonebody(),loc=(.5,-.1,.3),rot=(-4,-24,-5));return (0,.03,1)
def p_bundle(u):
    random.seed(1);e=mat(.78,.7);n=mat(img='note',dims=(2.9,1.34),rough=.65);z=0;o=[]
    for i in range(26):o.append(rrect(2.9,1.34,.015,.006,e,bev=0,loc=(random.uniform(-.015,.015),random.uniform(-.015,.015),i*.0165)))
    o.append(rrect(2.9,1.34,.015,0,n,bev=0,loc=(0,0,26*.0165)));b=mat(.93,.6)
    o+= [box(.42,1.38,.015,b,.004,loc=(.62,0,.448)),box(.42,.02,.45,b,.004,loc=(.62,-.69,.22)),box(.42,.02,.45,b,.004,loc=(.62,.69,.22))];group(o,rot=(-90,0,0));return (-.35,.75,1)
def p_bank(u):
    m=mat(.72,.75,0,.35,5);d=mat(.05,.8);W=5.6
    for i in range(4):box(W+1.2-i*.3,.16,2.6-i*.3,m,.015,loc=(0,-.24+i*.16,.0))
    box(W-.6,3,1,d,.0,loc=(0,1.8,-.75));box(W-.4,3,.6,m,.01,loc=(0,1.8,-1.1))
    fl=lambda i,j:1-.05*(j%8<4)
    for i in range(6):
        x=-W/2+.35+i*(W-.7)/5;lathe([(.27,0),(.27,.1)],m,loc=(x,.32,.55));lathe([(.225,0),(.225,.8),(.19,2.5)],m,seg=128,mod=fl,loc=(x,.42,.55));lathe([(.2,0),(.29,.12)],m,loc=(x,2.92,.55));box(.62,.1,.62,m,.01,loc=(x,3.08,.55))
    box(W+.25,.5,1.9,m,.015,loc=(0,3.38,-.1));box(W+.5,.12,2.1,m,.015,loc=(0,3.69,-.1));text('BANK',.44,.02,mat(.02,.8),loc=(0,3.36,.88),bev=.001)
    def tri(w,h,z0,z1,y,mt):
        me=bpy.data.meshes.new('p');me.from_pydata([(-w/2,y,z0),(w/2,y,z0),(0,y+h,z0),(-w/2,y,z1),(w/2,y,z1),(0,y+h,z1)],[],[(0,2,1),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)]);return link(bpy.data.objects.new('p',me),mt)
    tri(W+.55,1.25,-1.1,.95,3.75,m);tri(W-.7,.88,.9,.958,3.86,mat(.4,.8,0,.35,5));lathe([(.26,0),(.26,.06),(.2,.07),(.001,.07)],m,loc=(0,4.18,.95),rot=(90,0,0));text('₹',.34,.02,mat(.1,.6),loc=(0,4.18,1.03))
    return (-.42,-.02,1)
def p_receipt(u):
    N=160;L=4.2;v=[];f=[];uv=[];y=z=0;a=0;pts=[]
    for i in range(N+1):
        s=i/N;pts.append((y,z));a=.10*math.sin(s*9)+(0 if s<.72 else ((s-.72)/.28)**1.4*4.6);y-=math.cos(a)*L/N;z+=math.sin(a)*L/N
    for i,(y,z) in enumerate(pts):
        for j in range(33):x=(j/32-.5)*1.4;dy=(.03*(1 if j%2 else -1)) if i in(0,) else 0;v.append((x,y+2+dy,z+.04*math.cos(j/32*math.pi*2)*(1-i/N)));uv.append((j/32,1-i/N))
    for i in range(N):
        for j in range(32):f.append((i*33+j,(i+1)*33+j,(i+1)*33+j+1,i*33+j+1))
    me=bpy.data.meshes.new('q');me.from_pydata(v,[],f);U=me.uv_layers.new();[setattr(U.data[k],'uv',uv[lp.vertex_index]) for k,lp in enumerate(me.loops)];me.shade_smooth();o=link(bpy.data.objects.new('q',me),mat(img='receipt',rough=.75));o.rotation_euler=(0,math.radians(-14),math.radians(3));return (0,.05,1)
def p_stamp(u):
    w=mat(.16,.3,0,.12,3,coat=.6);m=mat(.6,.25,1)
    lathe([(.001,2.5),(.3,2.46),(.46,2.25),(.46,2.0),(.3,1.75),(.19,1.45),(.2,1.0),(.33,.72),(.36,.6)][::-1],w);lathe([(.38,.55),(.38,.62)],m);box(2.1,.38,1.15,w,.06,loc=(0,.38,0));box(2.04,.13,1.09,mat(.5,.7,rgb=A),.02,loc=(0,.12,0));return (-.45,.3,1)
def p_percent(u):text('18%',1.7,.3,mat(.7,.55,0,.3,4),bev=.035,rot=(-6,-28,0));return (0,.12,1)
def p_card(u):
    b=mat(.03,.3,0,.03,60,coat=1);m=mat(.75,.25,1);o=[rrect(3.37,2.12,.14,.02,b,bev=.012),rrect(.5,.38,.07,.004,m,loc=(-1.12,.22,.035))]
    dk=mat(.05,.5)
    for y in(.12,.32):o.append(box(.5,.012,.004,dk,0,loc=(-1.12,y,.048)))
    for x in(-1.25,-.99):o.append(box(.012,.38,.004,dk,0,loc=(x,.22,.048)))
    o+=[text('5960  0353  0243  1352',.27,.012,m,w=300,loc=(0,-.32,.035),bev=.004),text('NO-COST EMI',.2,.006,m,w=700,loc=(-.82,-.78,.035),bev=.002),text('CREDIT',.24,.006,m,w=800,loc=(1.1,.76,.035),bev=.002),text('16/12',.18,.006,m,w=300,loc=(1.2,-.78,.035),bev=.002)]
    group(o,rot=(-16,-26,12));return (0,.0,1)
def p_piggy(u):
    m=mat(.8,.12,0,coat=1)
    def ball(l,s):
        me=bpy.data.meshes.new('s');import bmesh;b=bmesh.new();bmesh.ops.create_uvsphere(b,u_segments=48,v_segments=32,radius=1);b.to_mesh(me);b.free();return link(bpy.data.objects.new('s',me),m,loc=l,scale=s)
    P=[ball((0,0,0),(1.35,1.05,1.0)),ball((1.12,.14,0),(.62,.62,.6)),lathe([(.27,0),(.29,.42),(.25,.46)],m,loc=(1.55,.02,0),rot=(0,0,-90))]
    for x in(-.7,.68):
        for z in(-.5,.5):P.append(lathe([(.2,0),(.24,.6)],m,loc=(x,-1.25,z)))
    for z in(-.36,.36):P.append(lathe([(.2,0),(.13,.22),(.03,.42)],m,loc=(1.0,.58,z),rot=(18 if z>0 else -18,0,-8),scale=(1,1,.55)))
    bpy.ops.object.select_all(action='DESELECT');[o.select_set(True) for o in P];bpy.context.view_layer.objects.active=P[0];bpy.ops.object.join();o=P[0];bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    r=o.modifiers.new('r','REMESH');r.mode='VOXEL';r.voxel_size=.03;r.use_smooth_shade=True;s=o.modifiers.new('s','SMOOTH');s.factor=.6;s.iterations=14
    d=mat(.01,.2,coat=1)
    for z in(-.3,.3):
        q=lathe([(.001,-.06),(.05,-.04),(.065,0),(.05,.04),(.001,.06)],d,loc=(1.58,.36,z*1.0));q.rotation_euler=(0,0,math.radians(-90))
    for z in(-.1,.1):lathe([(.001,-.02),(.045,0),(.001,.02)],d,loc=(2.005,.02,z),rot=(0,0,-90),scale=(1,1,1))
    box(.62,.06,.09,d,.02,loc=(-.05,1.03,0));cu=[(-1.33,.15,0),(-1.5,.28,.08),(-1.6,.15,0),(-1.5,.06,-.08),(-1.62,.02,0)];[rod(cu[i],cu[i+1],.05,m) for i in range(4)]
    c=coin(mat(.6,.3,1,.06,40),mat(.75,.22,1));c.scale=(.42,)*3;c.rotation_mode='XYZ';c.rotation_euler=(math.radians(90),0,0);c.location=(-.05,1.36,0);return (.62,.3,1)
def p_lens(u):
    m=mat(.6,.2,1);torus(1,.09,m,rot=(90,0,0));g=lathe([(.001,-.05),(.95,-.012),(.95,.012),(.001,.05)],mat(.95,.0,glass=True),rot=(90,0,0));lathe([(.09,0),(.1,.2),(.07,.22),(.07,.35)],m,loc=(0,-1.4,0));lathe([(.09,0),(.16,.1),(.17,.5),(.13,1.0),(.15,1.6),(.12,1.72)],mat(.05,.25,coat=1),loc=(0,-3.1,0));return (.25,.12,1)
def p_button(u):
    b=mat(.08,.3,1);lathe([(1.5,0),(1.55,.05),(1.55,.35),(1.45,.45),(1.16,.45),(1.14,.3),(.001,.3)],b);torus(1.32,.03,mat(.7,.2,1),loc=(0,.45,0));y=.42-.22*u
    lathe([(1.08,-.2),(1.1,.3),(1.02,.44),(.7,.52),(.001,.55)],mat(.5,.25,rgb=A,coat=1),loc=(0,y,0));text('BUY',.74,.012,mat(.95,.4),loc=(0,y+.545,.0),rot=(-90,0,0),bev=.004);return (.0,.85,1)
def p_scale(u):
    m=mat(.6,.22,1,.03,20);dk=mat(.06,.3,coat=.6);random.seed(4)
    lathe([(1.1,0),(1.1,.12),(.95,.2),(.35,.3),(.16,.5),(.1,.8),(.085,3.3),(.14,3.4),(.001,3.62)],dk);t=math.radians(-15*u);c,s=math.cos(t),math.sin(t);Lx=1.95;py=3.25
    e=lathe([(.001,-Lx),(.05,-Lx),(.085,0),(.05,Lx),(.001,Lx)],m,loc=(0,py,.12));e.rotation_euler=(0,0,math.pi/2+t);lathe([(.17,-.1),(.17,.1)],m,loc=(0,py,.14),rot=(90,0,0))
    cm=mat(.55,.3,1,.06,40);c2=mat(.75,.22,1)
    for sx,n in((-1,2),(1,7)):
        X=sx*Lx*c;Y=py+sx*Lx*s;P=Y-1.75;lathe([(.001,-.16),(.4,-.14),(.75,-.04),(.82,.05),(.8,.05),(.73,-.01),(.38,-.1),(.001,-.12)],m,loc=(X,P,.12))
        for k in range(3):a=k*2.094+.5;rod((X,Y,.12),(X+.8*math.cos(a),P+.04,.12+.8*math.sin(a)),.012,m)
        for i in range(n):g=coin(cm,c2);g.scale=(.42,)*3;g.location=(X+random.uniform(-.03,.03),P-.06+i*.073,.12+random.uniform(-.03,.03))
    return (.0,.12,1)
def p_question(u):text('?',3.2,.42,mat(.7,.55,0,.3,4),bev=.05,rot=(-4,-30+u*24,4));return (0,.1,1)
# ---- the general money-story set: nothing here carries figures from one particular reel
def striped(o,seg,n,mats,rows):
    for m in mats[1:]:o.data.materials.append(m)
    for i,p in enumerate(o.data.polygons):
        if i<rows*seg:p.material_index=int((i%seg)*n/seg)%len(mats)
    return o
def sphere(l,s,m,k=2):
    import bmesh
    me=bpy.data.meshes.new('s');b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=k,radius=1);b.to_mesh(me);b.free();me.shade_smooth();return link(bpy.data.objects.new('s',me),m,loc=l,scale=s if isinstance(s,tuple) else (s,)*3)
def prism(P,z0,z1,m,**k):
    n=len(P);me=bpy.data.meshes.new('p');me.from_pydata([(x,y,z0) for x,y in P]+[(x,y,z1) for x,y in P],[],[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]);return link(bpy.data.objects.new('p',me),m,**k)
def p_popcorn(u):
    random.seed(3);w=mat(.85,.6);a=mat(.5,.55,rgb=A);t=lathe([(.82,0),(.84,.02),(1.2,2.5),(1.24,2.52),(1.2,2.56)],w,seg=160);striped(t,160,16,[w,a],2);c=mat(.86,.7,0,.35,9);d=mat(.62,.7,0,.35,9)
    for i in range(175):
        if i<150:r=1.12*math.sqrt(random.random());q=random.uniform(0,6.28);x,z=r*math.cos(q),r*math.sin(q);y=2.5+.85*math.sqrt(max(0,1-(r/1.2)**2))*random.uniform(.55,1)
        else:continue
        for j in range(5):sphere((x+random.uniform(-.1,.1),y+random.uniform(-.08,.1),z+random.uniform(-.1,.1)),random.uniform(.07,.125),d if j==4 else c)
    for x,y,z in((1.55,.12,.7),(-1.5,.12,.9),(1.2,3.75,.2),(-.75,3.95,.1)):
        for j in range(6):sphere((x+random.uniform(-.1,.1),y+random.uniform(-.06,.1),z+random.uniform(-.1,.1)),random.uniform(.08,.13),c)
    return (0,.22,1)
def p_ticket(u):
    pap=mat(.88,.6);dk=mat(.03,.7);acc=mat(.5,.6,rgb=A)
    def half(sx):
        P=[(0,.75)] if sx>0 else [(0,-.75)]
        P=[(0,-.75),(1.75*1,-.75),(1.75,-.22)]+[(1.75-.22*math.cos(a),.22*math.sin(a)) for a in[math.radians(q) for q in range(-80,81,20)]]+[(1.75,.22),(1.75,.75),(0,.75)]+[((.05 if i%2 else -.03),.75-1.5*i/14) for i in range(1,14)]
        if sx<0:P=[(-x,y) for x,y in P][::-1]
        o=[prism(P,-.02,.02,pap)]
        if sx<0:o+=[text('CINEMA',.4,.004,dk,loc=(-.82,.22,.024),bev=0),text('ADMIT ONE',.2,.004,dk,w=300,loc=(-.82,-.12,.024),bev=0),box(1.1,.05,.006,acc,0,loc=(-.82,-.36,.024))]
        else:
            o+=[text('₹',.95,.004,acc,loc=(.72,0,.024),bev=0)]
            random.seed(5);y=-.5
            while y<.5:h=random.uniform(.015,.05);o.append(box(.24,h,.006,dk,0,loc=(1.32,y,.024)));y+=h+random.uniform(.02,.05)
        return o
    group(half(-1),loc=(-.02-.33*u,-.05*u,0),rot=(-14,-16,8+9*u));group(half(1),loc=(.02+.33*u,-.05*u-.0,0),rot=(-14,-16,8-13*u));return (0,.0,1)
def p_cart(u):
    m=mat(.62,.22,1);a=mat(.5,.4,rgb=A,coat=.5);k=mat(.04,.5)
    T=[(-1.25,2.35),(1.35,2.05)];Bt=[(-.85,1.05),(1.05,1.05)]
    def P(s,v,z):x0=T[0][0]+(Bt[0][0]-T[0][0])*v;x1=T[1][0]+(Bt[1][0]-T[1][0])*v;y0=T[0][1]+(Bt[0][1]-T[0][1])*v;y1=T[1][1]+(Bt[1][1]-T[1][1])*v;return (x0+(x1-x0)*s,y0+(y1-y0)*s,z*(1-.14*v))
    for z in(-.72,.72):
        for i in range(13):rod(P(i/12,0,z),P(i/12,1,z),.016 if i%12 else .035,m)
        for j in range(6):rod(P(0,j/5,z),P(1,j/5,z),.016 if j%5 else .035,m)
    for s in(0,1):
        for i in range(7):z=-.72+1.44*i/6;rod(P(s,0,z),P(s,1,z),.016,m)
        for j in range(6):rod(P(s,j/5,-.72),P(s,j/5,.72),.016 if j%5 else .035,m)
    for i in range(9):rod(P(i/8,1,-.72),P(i/8,1,.72),.016,m)
    for z in(-.62,.62):
        for q,r in(((-1.25,2.35,z),(-1.62,2.75,z)),((-.85,1.05,z),(-1.0,.45,z)),((-1.0,.45,z),(1.15,.38,z)),((1.05,1.05,z),(-.6,.45,z))):rod(q,r,.04,m)
        for x in(-.9,1.05):lathe([(.001,-.07),(.17,-.07),(.2,-.03),(.2,.03),(.17,.07),(.001,.07)],k,loc=(x,.2,z),rot=(90,0,0));rod((x,.2,z),(x,.42,z),.035,m)
    rod((-1.62,2.75,-.66),(-1.62,2.75,.66),.075,a);return (.55,.38,1)
def p_store(u):
    w=mat(.8,.75,0,.2,6);g=mat(.05,.12,coat=1);a=mat(.5,.6,rgb=A);l=mat(.88,.6);f=mat(.25,.5)
    box(4.4,3.1,2.4,w,.03,loc=(0,1.55,0));box(4.7,.16,2.7,l,.02,loc=(0,3.16,0));box(4.7,.14,2.7,f,.01,loc=(0,.02,0));box(4.1,.62,.12,mat(.05,.5),.02,loc=(0,2.72,1.24));text('STORE',.46,.03,l,loc=(0,2.71,1.32),bev=.004)
    box(1.65,1.35,.06,g,.0,loc=(-1.1,1.05,1.21));box(1.0,1.75,.06,g,0,loc=(1.15,.95,1.21))
    for x,y,W,H in((-1.1,1.05,1.65,1.35),(1.15,.95,1.0,1.75)):
        for s in(-1,1):box(.07,H+.07,.1,l,.0,loc=(x+s*W/2,y,1.23));box(W+.07,.07,.1,l,0,loc=(x,y+s*H/2,1.23))
    box(.05,.4,.08,l,.0,loc=(.78,.95,1.3))
    for i in range(10):
        x=-2.1+i*.4667;m=a if i%2==0 else l;me=[(1.2,2.36),(2.05,1.86),(2.05,1.74),(1.2,2.28)];o=prism([(-z,y) for z,y in me],-.2333,.2333,m);o.rotation_euler=(0,math.radians(90),0);o.location=(x+.02,0,0)
    return (-.42,.2,1)
def p_pack(u):
    L=3.3*(1-.17*u);w=mat(.86,.35,0,.12,3,coat=.4);a=mat(.5,.4,rgb=A,coat=.4);d=mat(.03,.6);o=[box(L,1.15,.95,w,.2),box(L*.99,.36,.965,a,.1,loc=(0,-.33,0))]
    for s in(-1,1):o.append(box(.22,1.0,.05,w,.01,loc=(s*(L/2+.08),0,0)))
    for s in(-1,1):
        for i in range(9):o.append(box(.24,.012,.06,mat(.5,.5),0,loc=(s*(L/2+.08),-.42+i*.105,0)))
    o+=[text('BISCUITS',.4,.004,d,loc=(-L*.11,.13,.478),bev=0),text('₹10',.36,.004,mat(.92,.6),loc=(L*.31,-.33,.486),bev=0)];group(o,rot=(12,-24,7));return (0,.05,1)
def p_biscuit(u):
    b=mat(.62,.7,0,.07,5);d=mat(.1,.9)
    def one(l,r):
        o=[rrect(1.7,1.15,.16,.05,b,bev=.03)]
        for i in range(24):
            q=2*math.pi*i/24;x=max(-.85,min(.85,1.15*math.cos(q)));y=max(-.575,min(.575,1.0*math.sin(q)));o.append(lathe([(.07,-.075),(.07,.075)],b,seg=20,loc=(x,y,0),rot=(90,0,0)))
        for x in(-.5,-.17,.17,.5):
            for y in(-.3,.3):o.append(lathe([(.03,0),(.03,.004)],d,seg=16,loc=(x,y,.082),rot=(90,0,0)))
        o.append(text('₹',.5,.02,mat(.45,.7),loc=(0,0,.08),bev=.008));return group(o,loc=l,rot=r)
    for i in range(5):one((.02*(i%2),i*.17,0),(-90,0,6*(i%3)-6))
    one((-.55,.62,1.05),(-20,8,-10));return (.1,.42,1)
def p_calendar(u):
    n=['7','28','30','1'][round(u*3)];w=mat(.9,.6);a=mat(.5,.5,rgb=A);m=mat(.6,.2,1);o=[rrect(2.4,2.5,.14,.05,w,loc=(0,0,-.02*i)) for i in range(4)]+[box(2.4,.62,.13,a,.03,loc=(0,.98,.03)),text(n,1.5 if len(n)>1 else 1.75,.01,mat(.03,.6),loc=(0,-.22,.06),bev=.002),text('DAY' if n=='1' else 'DAYS',.26,.006,mat(.94,.6),loc=(0,.93,.105),bev=0)]
    for x in(-.75,.75):o.append(torus(.17,.045,m,loc=(x,1.3,.0),rot=(0,0,90)))
    group(o,rot=(-8,-26,4));return (0,.05,1)
def p_house(u):
    w=mat(.82,.75,0,.2,6);r=mat(.5,.6,rgb=A);g=mat(.05,.12,coat=1);l=mat(.9,.6);d=mat(.12,.5);prism([(-1.5,0),(1.5,0),(1.5,1.9),(0,3.15),(-1.5,1.9)],-1.2,1.2,w);t=math.degrees(math.atan2(1.25,1.5))
    for s in(-1,1):box(2.25,.14,2.8,r,.02,loc=(s*.86,2.52,0),rot=(0,0,-s*t))
    box(.42,.95,.42,w,.02,loc=(.85,3.05,-.4));box(.7,1.3,.08,d,.02,loc=(0,.65,1.2));sphere((.24,.65,1.28),.04,mat(.7,.2,1));box(3.4,.12,3.0,l,.02,loc=(0,-.03,0))
    for x,y in((-.95,1.05),(.95,1.05),(0,2.12)):
        box(.56,.56,.05,g,0,loc=(x,y,1.2))
        for q in(-1,1):box(.05,.64,.1,l,0,loc=(x+q*.29,y,1.22));box(.64,.05,.1,l,0,loc=(x,y+q*.29,1.22))
        box(.03,.56,.08,l,0,loc=(x,y,1.22))
    return (-.6,.3,1)
def p_plane(u):
    w=mat(.84,.25,coat=.7);a=mat(.5,.35,rgb=A,coat=.6);k=mat(.04,.3);m=mat(.55,.25,1);o=[lathe([(.001,-2.7),(.1,-2.68),(.24,-2.2),(.4,-1.3),(.42,1.5),(.38,2.0),(.24,2.4),(.1,2.58),(.001,2.62)],w)]
    for s in(-1,1):
        q=prism([(0,.55),(s*2.6,-.75),(s*2.6,-1.1),(0,-.5)][::s],-.035,.035,w,loc=(s*.25,.1,-.12));o.append(q);q=prism([(0,.1),(s*1.05,-.45),(s*1.05,-.7),(0,-.45)][::s],-.025,.025,w,loc=(s*.1,-1.95,.05));o.append(q);o.append(lathe([(.16,-.3),(.2,-.1),(.21,.3),(.17,.36),(.13,.3),(.001,.25)],m,loc=(s*1.0,.25,-.38)))
        for i in range(17):o.append(box(.02,.075,.09,k,.0,loc=(s*.412,1.3-i*.17,.08)))
    o.append(prism([(.1,-1.75),(1.25,-2.45),(1.25,-2.8),(.1,-2.55)],-.035,.035,a,rot=(0,-90,0)));o.append(box(.42,.1,.06,k,.02,loc=(0,2.2,.24),rot=(-32,0,0)));group(o,rot=(-52,14,-48));return (0,.1,1)
def p_bottle(u):
    p=mat(.72,.12,0,coat=1);c=mat(.5,.4,rgb=A);l=mat(.92,.5);lathe([(.5,0),(.56,.05),(.56,.5),(.52,.56),(.56,.62),(.56,1.0),(.54,1.05),(.54,2.0),(.56,2.05),(.56,2.3),(.5,2.65),(.3,3.0),(.2,3.12),(.2,3.3)],p);lathe([(.565,1.08),(.565,1.98)],l);lathe([(.25,3.26),(.25,3.56),(.22,3.6)],c,mod=lambda i,j:1-.03*(j%4<2) if i<2 else 1);box(.9,.02,.02,c,0,loc=(0,1.2,.36))
    for i,ch in enumerate('WATER'):
        q=(i-2)*.40;text(ch,.33,.004,mat(.03,.6),loc=(.57*math.sin(q),1.53,.57*math.cos(q)),rot=(0,math.degrees(q),0),bev=0)
    return (.0,.12,1)
def p_bag(u):
    k=mat(.55,.85,0,.3,4);a=mat(.5,.6,rgb=A);W,H,D=1.9,2.5,1.0;box(W,H,D,k,.02,loc=(0,H/2,0));box(W*.98,.02,D*.96,mat(.08,.9),0,loc=(0,H+.005,0));n=30
    for z in(-.36,.36):P=[(.42*math.cos(math.pi*i/14),H-.05+.52*math.sin(math.pi*i/14),z) for i in range(15)];[rod(P[i],P[i+1],.035,k) for i in range(14)]
    lathe([(.62,0),(.62,.01)],a,loc=(0,1.3,.505),rot=(90,0,0));text('₹',.85,.006,mat(.94,.6),loc=(0,1.3,.52),bev=0);p=box(.62,.95,.012,mat(.93,.6),0,loc=(.6,2.45,.53),rot=(0,0,-6))
    for i in range(5):box(.42 if i%2 else .3,.03,.004,mat(.1,.7),0,loc=(.6,2.75-i*.13,.542),rot=(0,0,-6))
    return (-.45,.2,1)
def p_gold(u):
    m=mat(.7,.2,1,.03,20);t=mat(.35,.3,1)
    def bar(l,r=0):
        b=[(-1.2,-.42),(1.2,-.42),(1.2,.42),(-1.2,.42)];q=[(x*.9,z*.72) for x,z in b];me=bpy.data.meshes.new('g');me.from_pydata([(x,0,z) for x,z in b]+[(x,.5,z) for x,z in q],[],[(0,1,2,3),(7,6,5,4)]+[(i,4+i,4+(i+1)%4,(i+1)%4) for i in range(4)]);o=link(bpy.data.objects.new('g',me),m);v=o.modifiers.new('v','BEVEL');v.width=.05;v.segments=3;x=text('GOLD 999.9',.26,.006,t,loc=(0,.505,0),rot=(-90,0,0),bev=.002);return group([o,x],loc=l,rot=(0,r,0))
    bar((-.0,0,-.48));bar((0,0,.48));bar((0,.52,0),4);return (-.5,.5,1)
def p_pay(u):o=phonebody();o[-1].data.materials.clear();o[-1].data.materials.append(mat(img='pay',dims=(1.4,3.04),rough=.12,emit=.55,coat=1));group(o,rot=(-4,-26,5));return (0,.02,1)
def p_note(u):
    e=mat(.78,.7);random.seed(1);o=[rrect(2.9,1.34,.015,.006,e,bev=0,loc=(random.uniform(-.015,.015),random.uniform(-.015,.015),i*.0165)) for i in range(26)]+[rrect(2.9,1.34,.015,0,mat(img='cash',dims=(2.9,1.34),rough=.65),bev=0,loc=(0,0,.429))];b=mat(.5,.6,rgb=A)
    o+=[box(.42,1.38,.015,b,.004,loc=(.62,0,.448)),box(.42,.02,.45,b,.004,loc=(.62,-.69,.22)),box(.42,.02,.45,b,.004,loc=(.62,.69,.22))];group(o,rot=(-90,0,0));return (-.35,.75,1)
def p_plastic(u):
    b=mat(.03,.3,0,.03,60,coat=1);m=mat(.75,.25,1);dk=mat(.05,.5);group([rrect(3.37,2.12,.14,.02,b,bev=.012),rrect(.5,.38,.07,.004,m,loc=(-1.12,.22,.035)),box(.5,.012,.004,dk,0,loc=(-1.12,.22,.048)),box(.012,.38,.004,dk,0,loc=(-1.12,.22,.048)),text('0000  0000  0000  0000',.27,.012,m,w=300,loc=(0,-.32,.035),bev=.004),text('YOUR NAME',.2,.006,m,w=700,loc=(-.88,-.78,.035),bev=.002),text('CARD',.26,.006,m,w=800,loc=(1.15,.76,.035),bev=.002),box(.62,.09,.006,mat(.5,.4,rgb=A),0,loc=(1.12,-.78,.038))],rot=(-16,-26,12));return (0,.0,1)
def p_sign(u):text('%',2.6,.42,mat(.5,.45,0,.15,4,rgb=A),bev=.05,rot=(-6,-28,0));return (0,.12,1)
def p_milk(u):
    w=mat(.88,.4,0,.03,4,coat=.3);a=mat(.5,.45,rgb=A,coat=.3);d=mat(.03,.6);W=1.5
    box(W,2.3,W,w,.03,loc=(0,1.15,0));box(W+.012,.5,W+.012,a,.03,loc=(0,.38,0));prism([(-W/2,2.29),(W/2,2.29),(.03,3.0),(-.03,3.0)],-W/2,W/2,w,rot=(0,90,0));box(W,.34,.09,a,.02,loc=(0,3.13,0))
    text('MILK',.56,.006,d,loc=(0,1.62,W/2+.005),bev=0);text('1 LITRE',.24,.006,d,w=700,loc=(0,1.16,W/2+.005),bev=0);text('₹',1.0,.006,d,loc=(W/2+.005,1.45,0),rot=(0,90,0),bev=0)
    return (.55,.22,1)
def p_train(u):
    w=mat(.86,.3,coat=.6);a=mat(.5,.4,rgb=A,coat=.5);k=mat(.03,.15,coat=1);m=mat(.4,.35,1);o=[]
    def car(z,L):
        o.extend([box(1.7,1.7,L,w,.22,loc=(0,1.35,z)),box(1.715,.26,L-.1,a,.03,loc=(0,.92,z)),box(1.5,.3,L-.2,m,.03,loc=(0,.42,z))])
        n=int(L/.62)
        for i in range(n):o.append(box(1.73,.46,.42,k,.04,loc=(0,1.62,z+(i-(n-1)/2)*.62)))
        for q in(-1,1):
            for s in(-.72,.72):
                for t in(-.3,.3):o.append(lathe([(.26,-.05),(.26,.05)],m,seg=40,loc=(s,.24,z+q*(L/2-.75)+t),rot=(0,0,90)))
    car(0,3.4);car(-3.6,3.4)
    o.extend([box(1.3,.62,.06,k,.05,loc=(0,1.66,1.7)),box(1.2,.22,.08,a,.03,loc=(0,.95,1.7)),box(1.5,.26,.2,m,.04,loc=(0,.46,1.72))])
    for s in(-.58,.58):o.append(lathe([(.11,0),(.11,.06)],mat(.95,.2,emit=0),seg=32,loc=(s,1.2,1.7),rot=(90,0,0)))
    for s in(-.72,.72):o.append(box(.09,.09,7.6,m,.01,loc=(s,-.06,-1.7)))
    for i in range(13):o.append(box(2.1,.08,.24,mat(.25,.8),.01,loc=(0,-.15,1.8-i*.58)))
    return (.95,.42,1)
def p_cylinder(u):
    a=mat(.5,.4,0,.06,5,rgb=A,coat=.4);k=mat(.3,.35,1);b=mat(.7,.3,1)
    lathe([(.001,.18),(.7,.2),(.98,.38),(1.08,.68),(1.08,1.12),(1.095,1.13),(1.095,1.19),(1.08,1.2),(1.08,1.72),(.98,2.02),(.7,2.26),(.34,2.36),(.001,2.38)],a)
    lathe([(.8,0),(.84,0),(.84,.36),(.8,.36)],k);lathe([(.2,2.34),(.2,2.5),(.14,2.52),(.14,2.72),(.001,2.74)],b)
    torus(.64,.05,k,loc=(0,2.92,0))
    for i in range(4):q=math.pi*(i/2+.25);x,z=.64*math.cos(q),.64*math.sin(q);rod((x,2.2,z),(x,2.92,z),.06,k)
    for i,ch in enumerate('LPG'):
        q=(i-1)*.44;text(ch,.62,.006,mat(.95,.6),loc=(1.095*math.sin(q),1.5,1.095*math.cos(q)),rot=(0,math.degrees(q),0),bev=0)
    return (.0,.3,1)
def p_cola(u):
    d=mat(.03,.1,coat=1);c=mat(.5,.4,rgb=A);l=mat(.92,.5)
    lathe([(.4,0),(.5,.05),(.52,.2),(.52,.9),(.49,1.0),(.49,1.75),(.52,1.85),(.5,2.1),(.36,2.45),(.21,2.75),(.18,2.9),(.18,3.05)],d);lathe([(.505,1.02),(.505,1.72)],l);lathe([(.235,3.0),(.235,3.24),(.2,3.28)],c,mod=lambda i,j:1-.03*(j%4<2) if i<2 else 1)
    for i,ch in enumerate('COLA'):
        q=(i-1.5)*.46;text(ch,.36,.004,mat(.03,.6),loc=(.51*math.sin(q),1.37,.51*math.cos(q)),rot=(0,math.degrees(q),0),bev=0)
    return (0,.12,1)
def p_atm(u):
    w=mat(.8,.4,0,.06,4);k=mat(.04,.2,coat=1);a=mat(.5,.5,rgb=A);m=mat(.55,.3,1);n=mat(.92,.6)
    box(1.9,3.6,1.2,w,.06,loc=(0,1.8,0));box(1.92,.5,1.24,a,.04,loc=(0,3.42,.02));text('ATM',.42,.01,n,loc=(0,3.42,.65),bev=0)
    box(1.4,.95,.04,k,.03,loc=(0,2.58,.61));text('₹',.7,.004,n,loc=(0,2.58,.637),bev=0)
    box(1.6,.1,.5,m,.03,loc=(0,1.9,.8))
    for i in range(3):
        for j in range(3):box(.13,.04,.09,k,.01,loc=(-.5+i*.18,1.965,.68+j*.13))
    box(.5,.05,.06,k,.01,loc=(.45,1.965,.75));box(1.2,.12,.05,k,.02,loc=(0,1.4,.61));box(.95,.02,.55,n,.004,loc=(0,1.4,.84),rot=(8,0,0));box(1.96,.14,1.26,m,.02,loc=(0,.07,0))
    return (-.45,.25,1)
def p_papad(u):
    random.seed(4);m=mat(.74,.7,0,.35,7);s=mat(.05,.8);b=mat(.5,.6,rgb=A);o=[]
    def disc(r,seed,specks=0):
        rnd=random.Random(seed);ph=[rnd.uniform(0,6.28) for _ in range(4)];R,N=22,96
        h=lambda q,a:(q/r)**2*(.05*math.sin(3*a+ph[0])+.035*math.sin(5*a+ph[1]))+.02*math.sin(4*q+ph[2])*math.cos(2*a+ph[3])
        v=[(0,0,h(0,0))];f=[]
        for i in range(1,R+1):
            for j in range(N):a=2*math.pi*j/N;q=r*i/R*(1+.012*math.sin(7*a+ph[2])*(i/R));v.append((q*math.cos(a),q*math.sin(a),h(q,a)))
        for j in range(N):
            f.append((0,1+j,1+(j+1)%N))
            for i in range(R-1):x=1+i*N;f.append((x+j,x+N+j,x+N+(j+1)%N,x+(j+1)%N))
        me=bpy.data.meshes.new('d');me.from_pydata(v,[],f);me.shade_smooth();d=link(bpy.data.objects.new('d',me),m);k=d.modifiers.new('s','SOLIDIFY');k.thickness=.045;g=[d]
        for _ in range(specks):
            a=rnd.uniform(0,6.28);q=r*.93*math.sqrt(rnd.random());w=rnd.uniform(.014,.03);g.append(lathe([(w,-.02),(w,.02)],s,seg=8,loc=(q*math.cos(a),q*math.sin(a),h(q,a)+.005),rot=(90,0,0)))
        return g
    for i in range(9):group(disc(1.45,i,60 if i==8 else 0),loc=(random.uniform(-.05,.05),i*.1,-.9+random.uniform(-.05,.05)),rot=(-90,random.uniform(0,90),0))
    group(disc(1.45,20,130),loc=(.35,1.42,1.0),rot=(-16,10,0))
    return (-.2,.32,1)
def p_shirt(u):
    w=mat(.84,.85,0,.12,5);a=mat(.5,.6,rgb=A);k=mat(.06,.8)
    half=[(.34,1.5),(.78,1.36),(1.62,.72),(1.22,.2),(.86,.5),(.84,-1.5)];neck=[(.34*math.cos(t),1.5-.3*math.sin(t)) for t in [math.pi*i/14 for i in range(15)]]
    P=half[1:]+[(-x,y) for x,y in half[:0:-1]]+[(x,y) for x,y in neck[::-1]]
    cu=bpy.data.curves.new('c','CURVE');cu.dimensions='2D';cu.fill_mode='BOTH';sp=cu.splines.new('POLY');sp.points.add(len(P)-1)
    for q,(x,y) in zip(sp.points,P):q.co=(x,y,0,1)
    sp.use_cyclic_u=True;cu.extrude=.03;cu.bevel_depth=.05;cu.bevel_resolution=4;o=[link(bpy.data.objects.new('c',cu),w)]
    o+=[rod((x1,y1,.09),(x2,y2,.09),.035,a) for (x1,y1),(x2,y2) in zip(neck,neck[1:])]
    o+=[rod((q*1.56,.77,.085),(q*1.19,.3,.085),.03,a) for q in(-1,1)]+[rod((-.8,-1.42,.085),(.8,-1.42,.085),.012,k)]
    o+=[lathe([(.56,0),(.56,.012),(.001,.012)],a,loc=(0,.1,.08),rot=(90,0,0)),text('₹',.8,.006,mat(.93,.6),loc=(0,.1,.1),bev=.002)]
    group(o,rot=(-4,-22,4));return (0,.05,1)
def p_bangle(u):
    g=mat(.72,.2,1);r=mat(.5,.15,rgb=A,coat=1)
    def ring(R,t,y):  # open in the middle, a lathe would close it
        N,K=160,20;v=[((R+t*math.cos(q))*math.cos(a),y+t*math.sin(q),(R+t*math.cos(q))*math.sin(a)) for a in [2*math.pi*i/N for i in range(N)] for q in [2*math.pi*j/K for j in range(K)]]
        me=bpy.data.meshes.new('o');me.from_pydata(v,[],[(i*K+j,i*K+(j+1)%K,(i+1)%N*K+(j+1)%K,(i+1)%N*K+j) for i in range(N) for j in range(K)]);me.shade_smooth();return link(bpy.data.objects.new('o',me),g)
    def one(n):
        o=[ring(1.2,.1,0),ring(1.2,.05,.15),ring(1.2,.05,-.15)]
        for i in range(n):
            a=2*math.pi*i/n;gem=i%4==0;w=.1 if gem else .055;o.append(lathe([(.001,-w),(w*.7,-w*.7),(w,0),(w*.7,w*.7),(.001,w)],r if gem else g,seg=20,loc=(1.31*math.cos(a),0,1.31*math.sin(a))))
        return o
    group(one(40),loc=(-.5,0,0),rot=(62,0,18));group(one(40),loc=(.75,-.15,.55),rot=(48,0,-24));return (0,.1,1)
def p_sale(u):
    pap=mat(.9,.6);k=mat(.03,.7);a=mat(.5,.5,rgb=A);met=mat(.7,.25,1)
    o=[rrect(1.6,2.1,.12,.02,pap),box(1.6,.78,.05,a,.01,loc=(0,-.5,.012)),text('SALE',.56,.006,mat(.95,.6),loc=(0,-.5,.045),bev=.002),text('MRP',.5,.006,k,loc=(0,.3,.036),bev=.002),box(1.2,.05,.02,a,0,loc=(0,.3,.06),rot=(0,0,12)),torus(.09,.028,met,loc=(0,.84,0),rot=(90,0,0)),lathe([(.075,-.034),(.075,.034)],mat(.02,.9),loc=(0,.84,0),rot=(90,0,0))]
    group(o,rot=(4,-18,4));st=mat(.12,.8);L=[(-.04,.84,.07),(.02,1.1,.05),(.1,1.4,0),(.04,1.75,-.05)];[rod(L[i],L[i+1],.014,st) for i in range(3)];return (0,0,1)
def pouch(W,H,w,top,bot,label,ink):
    """A filled plastic or paper packet: puffed in the middle, flat crimped seals above and below."""
    N,K=40,48;v=[];f=[]
    for side in(1,-1):
        for i in range(K+1):
            for j in range(N+1):
                x,y=2*j/N-1,2*i/K-1;t=max(0,1-abs(y)**4)*max(0,1-abs(x)**3);wr=.012*math.sin(9*x+3*y)*math.sin(5*y)*t
                v.append((x*W/2*(1-.03*(1-y*y)),y*H/2,side*(.006+.36*t**.6+wr)))
    M=(N+1)*(K+1)
    for q in(0,1):
        for i in range(K):
            for j in range(N):a=q*M+i*(N+1)+j;b=(a,a+1,a+N+2,a+N+1);f.append(b if q==0 else b[::-1])
    me=bpy.data.meshes.new('p');me.from_pydata(v,[],f);me.shade_smooth();o=link(bpy.data.objects.new('p',me),None);me.materials.append(w);me.materials.append(top);me.materials.append(bot)
    for p in me.polygons:y=sum(me.vertices[i].co.y for i in p.vertices)/4;p.material_index=1 if y>H*.3 else 2 if y<-H*.27 else 0
    g=[o]
    for s in(-1,1):
        g.append(box(W,.2,.03,top if s>0 else bot,.005,loc=(0,s*(H/2+.06),0)))
        for i in range(4):g.append(box(W*.99,.012,.045,mat(.6,.5),0,loc=(0,s*(H/2+.0)+s*i*.045,0)))
    for t,size,y,m in label:g.append(text(t,size,.004,m or ink,loc=(0,y,.372),bev=0))
    return g
def p_snack(u):
    w=mat(.86,.3,coat=.5);a=mat(.5,.35,rgb=A,coat=.5);d=mat(.03,.6)
    group(pouch(2.3,3.1,w,a,a,[('BHUJIA',.5,.28,None),('NAMKEEN',.25,-.14,None)],d),rot=(-4,-20,5));return (0,.06,1)
def p_soap(u):
    w=mat(.88,.35,coat=.4);a=mat(.5,.35,rgb=A,coat=.4);k=mat(.05,.3,coat=.4);d=mat(.03,.6)
    group(pouch(2.2,3.0,w,a,k,[('WASHING',.4,.34,None),('POWDER',.4,-.06,None),('1 KG',.24,-.46,None)],d),rot=(-4,20,-4));return (0,.06,1)
def p_toll(u):
    w=mat(.86,.35,coat=.4);a=mat(.5,.4,rgb=A,coat=.4);k=mat(.04,.15,coat=1);m=mat(.45,.35,1);g=mat(.3,.8);n=mat(.95,.6)
    box(6.2,.1,3.4,g,.02,loc=(0,-.05,0));[box(.7,.012,.09,n,0,loc=(-2.4+i*1.2,.008,1.45)) for i in range(5)]
    box(.95,1.9,.95,w,.05,loc=(1.75,.95,-1.05));box(.97,.6,.6,k,.02,loc=(1.75,1.3,-1.05));box(.7,.6,.97,k,.02,loc=(1.75,1.3,-1.05));box(1.35,.16,1.35,a,.03,loc=(1.75,1.98,-1.05))
    box(1.3,.5,.1,k,.03,loc=(1.75,2.36,-.5));text('TOLL',.36,.01,n,loc=(1.75,2.35,-.44),bev=0)
    box(.26,1.05,.26,m,.03,loc=(1.0,.52,-.3))
    for i in range(7):box(.17,.17,.42,a if i%2==0 else n,.01,loc=(1.0,.98,.1+i*.42-.15))
    P=[(-1.15,.28),(1.15,.28),(1.2,.62),(1.1,.8),(.55,.88),(.2,1.32),(-.72,1.34),(-1.08,.9),(-1.18,.78)]
    X=-1.2;o=prism(P,-.5,.5,w);o.location=(X,0,.55);q=o.modifiers.new('v','BEVEL');q.width=.05;q.segments=3
    G=[(.42,.9),(.13,1.25),(-.66,1.27),(-.92,.92)];o=prism(G,-.515,.515,k);o.location=(X,0,.55);box(.05,.4,1.04,w,0,loc=(X-.25,1.08,.55))
    o=prism([(.6,.89),(.25,1.31),(.21,1.27),(.53,.89)],-.42,.42,k);o.location=(X+.02,.01,.55)
    box(2.3,.07,1.03,a,.01,loc=(X,.5,.55))
    for x in(-.7,.72):
        for z in(-.5,.5):lathe([(.001,-.09),(.25,-.09),(.28,-.05),(.28,.05),(.25,.09),(.001,.09)],mat(.03,.7),loc=(X+x,.28,.55+z),rot=(90,0,0));lathe([(.001,-.1),(.15,-.1),(.15,.1),(.001,.1)],m,loc=(X+x,.28,.55+z),rot=(90,0,0))
    return (.38,.42,1)
def render(name,u,out,ref=None):
    fresh();d=Vector(globals()['p_'+name](u)).normalized();S.render.engine='CYCLES';cy=S.cycles;cy.samples=SPP;cy.use_denoising=True;cy.denoiser='OPENIMAGEDENOISE';cy.max_bounces=6;S.render.film_transparent=True;cy.film_transparent_glass=True;S.render.threads_mode='FIXED';S.render.threads=int(os.environ.get('T','4'));S.view_settings.view_transform='AgX';S.view_settings.look='AgX - High Contrast'
    w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.5,.5,.5,1);w.node_tree.nodes['Background'].inputs[1].default_value=.75
    bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();co=[]
    for o in S.objects:
        if o.type!='EMPTY':
            ev=o.evaluated_get(dg);me=ev.to_mesh();co+=[ev.matrix_world@q.co for q in me.vertices];ev.to_mesh_clear()
    lo=Vector(map(min,zip(*co)));hi=Vector(map(max,zip(*co)));mid=(lo+hi)/2;R=max((c-mid).length for c in co)
    z=d;x=Vector((0,1,0)).cross(z).normalized();y=z.cross(x);M=Matrix((x,y,z)).transposed()
    pr=[((c-mid).dot(x),(c-mid).dot(y)) for c in co];a=max(p[0] for p in pr)-min(p[0] for p in pr);b=max(p[1] for p in pr)-min(p[1] for p in pr)
    if ref:a,b=ref
    k=PX/max(a,b);S.render.resolution_x=int(min(a*1.16,max(a,b)*1.16)*k/1.16);S.render.resolution_y=int(b*k)
    cam=bpy.data.cameras.new('c');cam.lens=85;cam.sensor_fit='AUTO';C=bpy.data.objects.new('c',cam);S.collection.objects.link(C);S.camera=C;cam.clip_end=500
    if ref:cam.angle=2*math.atan(max(a,b)*.54/(R*7));C.matrix_world=Matrix.Translation(mid+z*R*7)@M.to_4x4()
    else:
        C.matrix_world=Matrix.Translation(mid+z*R*7)@M.to_4x4();bpy.context.view_layer.update();loc,_=C.camera_fit_coords(bpy.context.evaluated_depsgraph_get(),[q for c in co for q in c]);C.location=Vector(loc)+z*R*.75
    def area(v,size,p):
        L=bpy.data.lights.new('a','AREA');L.size=size*R;L.energy=p*R*R*10;o=bpy.data.objects.new('a',L);S.collection.objects.link(o);q=M@Vector(v)*R*2.6;o.location=mid+q;o.rotation_euler=(-q).to_track_quat('-Z','Y').to_euler()
    area((-.9,1.0,.9),1.6,30);area((1.5,.35,-.5),1.4,34);area((.2,-.6,1.6),2.2,3.5)
    S.render.filepath=out;S.render.image_settings.file_format='PNG';S.render.image_settings.color_mode='RGBA';bpy.ops.render.render(write_still=True)
REF={'pack':(3.7,1.9),'tag':(1.8,3.0),'coin':(2.15,2.15),'scale':(5.7,3.9),'phone':(1.75,3.4),'question':(2.3,2.9),'button':(3.3,2.6)}
for a in sys.argv[4:]:
    n,_,k=a.partition(':');i,_,m=(k or '0/1').partition('/');i,m=int(i),int(m);render(n,i/max(1,m-1),f'{OUT}/{n}_{i:02d}.png',REF.get(n))

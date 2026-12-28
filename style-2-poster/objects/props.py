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
REF={'tag':(1.8,3.0),'coin':(2.15,2.15),'scale':(5.7,3.9),'phone':(1.75,3.4),'question':(2.3,2.9),'button':(3.3,2.6)}
for a in sys.argv[4:]:
    n,_,k=a.partition(':');i,_,m=(k or '0/1').partition('/');i,m=int(i),int(m);render(n,i/max(1,m-1),f'{OUT}/{n}_{i:02d}.png',REF.get(n))

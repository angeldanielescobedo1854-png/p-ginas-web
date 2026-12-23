import bpy,math,random
from lib import *
# ------------------------------------------------------------------ ESTUDIO
def studio(rough=.16):
    fl=pr('floor',(.006,.006,.007),0,rough,spec=.6);n=fl.node_tree
    ns=n.nodes.new('ShaderNodeTexNoise');ns.inputs['Scale'].default_value=.9;ns.inputs['Detail'].default_value=3
    r=n.nodes.new('ShaderNodeMapRange');r.inputs['To Min'].default_value=rough*.7;r.inputs['To Max'].default_value=rough*1.35
    tc=n.nodes.new('ShaderNodeTexCoord');n.links.new(tc.outputs['Object'],ns.inputs['Vector']);n.links.new(ns.outputs[0],r.inputs[0]);n.links.new(r.outputs[0],n.nodes['Principled BSDF'].inputs['Roughness'])
    plane('floor',80,80,(0,0,0),(0,0,0),fl)
def lt(o,p,f=None):
    o.data.energy=max(p,0)
def heads(c,y=-2.3,z=.5,x=.6):
    r=[]
    for sx in(-1,1):
        d=bpy.data.lights.new('hl','SPOT');d.spot_size=math.radians(70);d.spot_blend=.8;d.shadow_soft_size=.05;d.energy=0;d.color=(.9,.95,1)
        o=link(bpy.data.objects.new('hl',d));o.location=(sx*x,y,z);aim(o,(sx*x*1.2,y-6,0));o.parent=c.root;r.append(o)
    return r
def matkeys(ms): 
    out=[]
    for m in ms: out.append((m.node_tree,'nodes["Principled BSDF"].inputs["Emission Strength"].default_value'))
    return out
def es(m,v): m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=v

def s1():
    reset();studio(.14);c=roadster((.012,.012,.014))
    top=softbox('top',1.2,7,(0,.2,4.6),(0,0,0),power=0)
    rimL=softbox('rl',.35,6,(-4.2,1.5,2.4),(0,.3,.6),power=0);rimR=softbox('rr',.35,6,(4.2,1.5,2.4),(0,.3,.6),power=0)
    col=bpy.data.collections.new('solo_coche');[col.objects.link(o) for o in c.meshes]
    for q in(rimL,rimR):q.light_linking.receiver_collection=col
    back=softbox('bk',7,.5,(0,5.5,3.2),(0,0,.7),power=0)
    red=softbox('red',.25,5,(-6,-1.5,2.2),(0,-.5,.5),col=(1,.02,.02),power=0)
    hl=heads(c);cam=camera();refl,ut=text_reflectors('s1',1.1)
    def up(t):
        k=smooth(seg(t,.75,3.9));z=expo(seg(t,3.72,4.0)*.6) if t>3.72 else 0
        setcam(cam,(lerp(.9,0,smooth(seg(t,.75,2.6))),lerp(-10.6,-7.3,k)+z*1.6,lerp(.62,.95,k)),(0,1.0,lerp(.9,1.62,smooth(seg(t,1.8,2.9)))),lerp(46,41,k)+z*14)
        x=lerp(-7,7,seg(t,.7,1.35));red.location=(x,-1.6,2.3);aim(red,(x*.25,-.6,.5));lt(red,900*math.sin(math.pi*seg(t,.7,1.35)))
        a=smooth(seg(t,1.0,2.3));lt(rimL,170*a);lt(rimR,170*a);lt(back,240*a);lt(top,70*smooth(seg(t,2.3,3.2)))
        d=smooth(seg(t,1.9,2.3));f=1 if t>2.5 else 0
        es(c.m['drl'],22*d);es(c.m['main'],2*d+70*expo(seg(t,2.45,2.9)))
        for h in hl:h.data.energy=260*expo(seg(t,2.45,2.9))
        ut(t)
    return cam,up,[red]+refl,[(o.data,'energy') for o in(red,rimL,rimR,back,top,*hl)]+matkeys([c.m['drl'],c.m['main']])

def platform():
    ring=emit('ring',(1,1,1),5);rr=emit('rring',(1,.02,.02),9)
    m=pr('plat',(.012,.012,.013),.6,.22,coat=1)
    def cyl(r,h,z,mat,ri=None,n=160):
        me=bpy.data.meshes.new('c');v=[];f=[]
        ri=ri or 0
        for i in range(n):
            a=2*math.pi*i/n;ca,sa=math.cos(a),math.sin(a)
            v+=[(r*ca,r*sa,z),(r*ca,r*sa,z+h),(ri*ca,ri*sa,z+h),(ri*ca,ri*sa,z)]
        for i in range(n):
            j=(i+1)%n
            for a,b in((0,1),(1,2),(2,3),(3,0)):f.append((4*i+a,4*j+a,4*j+b,4*i+b))
        me.from_pydata(v,[],f);me.materials.append(mat);o=link(bpy.data.objects.new('c',me));return o
    cyl(3.35,.14,.05,m);cyl(3.38,.018,.03,ring,3.30);cyl(3.05,.004,.190,rr,3.03)
def s2(kind):
    reset();studio(.12);platform();c=model_s()
    c.root.location=(0,0,.32)
    top=softbox('top',1.0,6.5,(0,0,4.6),(0,0,0),power=60)
    side=softbox('side',7,.35,(5.0,0,2.9),(0,0,.8),power=130);sl=softbox('sl',7,.35,(-5.0,0,2.9),(0,0,.8),power=110)
    sweep=softbox('sweep',.5,3.2,(3.2,-6,2.6),(0,0,.6),power=260)
    kick=softbox('kick',3,1.2,(3,-6.5,2.2),(0,-1.5,.7),power=0);under=softbox('und',1.4,4,(0,0,.21),(0,0,1),col=(1,.03,.03),power=5)
    hl=heads(c,-2.35,.72,.7);cam=camera();refl=[];ut=None
    es(c.m['drl'],16);es(c.m['tail'],7)
    t0,t1=SHOTS['s2'+kind]
    if kind=='e':refl,ut=text_reflectors('s2e',1.2)
    if kind in 'abcd':dof(cam,3,2.2 if kind in'ab' else 5.6)
    def up(t):
        k=seg(t,t0,t1);e=out(k,2)
        c.root.location=(0,0,.32+.02*math.sin(t*1.7));sweep.location=(3.4,lerp(-5,5,k),2.6);aim(sweep,(0,lerp(-4,4,k),.7))
        if kind=='a':
            p=(lerp(1.95,1.5,e),lerp(-4.0,-3.55,e),lerp(1.16,1.05,e));g=(lerp(.62,.80,e),-2.0,1.0);setcam(cam,p,g,lerp(58,72,e));cam.data.dof.focus_distance=(Vector(p)-Vector((.75,-2.05,1.0))).length;lt(top,34);lt(kick,8);lt(side,40);lt(sl,40);lt(sweep,55)
            es(c.m['drl'],1+8*expo(seg(t,4.04,4.4)))
            sweep.location=(1.6,lerp(-5,-.5,k),2.4);aim(sweep,(.7,-2,.95))
        if kind=='b':
            lt(top,40);lt(sweep,60);lt(side,60)
            p=(lerp(3.5,2.75,e),lerp(-2.7,-1.95,e),lerp(.55,.72,e));g=(.95,lerp(-1.5,-1.56,e),.70);setcam(cam,p,g,lerp(52,60,e),lerp(-3,0,e));cam.data.dof.focus_distance=(Vector(p)-Vector((1.0,-1.55,.7))).length;lt(kick,42)
        if kind=='c':
            p=(lerp(-1.0,.55,e),lerp(-6.4,-5.5,e),lerp(.75,.62,e));setcam(cam,p,(0,-1.2,.95),lerp(40,46,e));cam.data.dof.focus_distance=4;es(c.m['drl'],30);lt(kick,10);lt(top,80)
            sweep.location=(lerp(-4,4,k),-2.6,3.1);aim(sweep,(0,-1.6,1));lt(sweep,130)
            for h in hl:h.data.energy=90
        if kind=='d':
            p=(lerp(3.0,1.5,e),lerp(5.7,6.1,e),lerp(1.35,1.05,e));setcam(cam,p,(lerp(.1,0,e),1.6,.98),lerp(44,50,e));cam.data.dof.focus_distance=4;es(c.m['tail'],2+16*expo(seg(t,6.3,6.65)));lt(top,75);lt(sweep,140);sweep.location=(lerp(4,-4,k),3.4,3.0);aim(sweep,(0,2,1))
        if kind=='e':
            p=(lerp(9.6,8.7,smooth(k)),lerp(-1.6,.5,smooth(k)),lerp(1.15,1.3,k));setcam(cam,p,(-.6,lerp(-.25,.02,smooth(k)),1.93),lerp(34.5,36,k));lt(sweep,220);lt(top,90);lt(sl,40)
        if ut:ut(t)
    L=(top,side,sl,sweep,kick,under,*hl)
    return cam,up,[c.root,sweep]+refl,[(o.data,'energy') for o in L]+matkeys([c.m['drl'],c.m['tail']])

# ------------------------------------------------------------------ CIUDAD
def windows(name,seed=0,col=((1,.72,.42),(.75,.87,1)),strength=3.2,density=.42):
    m=pr(name,(.012,.013,.016),.2,.18,coat=.4);n=m.node_tree;N=n.nodes.new;L=n.links.new;b=n.nodes['Principled BSDF']
    g=N('ShaderNodeNewGeometry');oi=N('ShaderNodeObjectInfo');tc=N('ShaderNodeTexCoord')
    sp=N('ShaderNodeSeparateXYZ');L(tc.outputs['Object'],sp.inputs[0])
    nm=N('ShaderNodeSeparateXYZ');L(tc.outputs['Normal'],nm.inputs[0])
    def M(op,a,b=None,c=None):
        x=N('ShaderNodeMath');x.operation=op
        for i,v in enumerate((a,b,c)):
            if v is None:continue
            if hasattr(v,'links'):L(v,x.inputs[i])
            else:x.inputs[i].default_value=v
        return x.outputs[0]
    ax=M('ABSOLUTE',nm.outputs[0]);h=M('ADD',M('MULTIPLY',sp.outputs[1],ax),M('MULTIPLY',sp.outputs[0],M('SUBTRACT',1.,ax)))
    u=M('DIVIDE',h,.95);v=M('DIVIDE',sp.outputs[2],2.6)
    fu=M('FRACT',u);fv=M('FRACT',v);cu=M('FLOOR',u);cv=M('FLOOR',v)
    mask=M('MULTIPLY',M('MULTIPLY',M('GREATER_THAN',fu,.12),M('LESS_THAN',fu,.88)),M('MULTIPLY',M('GREATER_THAN',fv,.2),M('LESS_THAN',fv,.78)))
    cb=N('ShaderNodeCombineXYZ');L(M('FLOOR',M('DIVIDE',u,3.)),cb.inputs[0]);L(cv,cb.inputs[1]);L(M('MULTIPLY',oi.outputs['Random'],997.),cb.inputs[2])
    wn=N('ShaderNodeTexWhiteNoise');L(cb.outputs[0],wn.inputs[0]);cb2=N('ShaderNodeCombineXYZ');L(cu,cb2.inputs[0]);L(cv,cb2.inputs[1]);L(M('MULTIPLY',oi.outputs['Random'],313.),cb2.inputs[2])
    w2=N('ShaderNodeTexWhiteNoise');L(cb2.outputs[0],w2.inputs[0])
    on=M('MULTIPLY',M('LESS_THAN',wn.outputs[0],density),M('ADD',.25,w2.outputs[0]))
    side=M('LESS_THAN',M('ABSOLUTE',nm.outputs[2]),.5)
    mx=N('ShaderNodeMix');mx.data_type='RGBA';L(oi.outputs['Random'],mx.inputs[0]);mx.inputs[6].default_value=(*col[0],1);mx.inputs[7].default_value=(*col[1],1)
    val=N('ShaderNodeValue');val.name='POWER';val.outputs[0].default_value=strength
    L(mx.outputs[2],b.inputs['Emission Color']);L(M('MULTIPLY',M('MULTIPLY',M('MULTIPLY',on,mask),side),val.outputs[0]),b.inputs['Emission Strength'])
    m.cycles.emission_sampling='NONE';return m
def asphalt(wet=.75,scale=.22):
    m=pr('asph',(.02,.02,.022),0,.4,spec=.55);n=m.node_tree;N=n.nodes.new;L=n.links.new;b=n.nodes['Principled BSDF']
    tc=N('ShaderNodeTexCoord');mp=N('ShaderNodeMapping');mp.inputs['Scale'].default_value=(scale,)*3;L(tc.outputs['Object'],mp.inputs[0])
    def tx(f,cs):
        t=N('ShaderNodeTexImage');t.image=bpy.data.images.load(f'{ASSETS}/tex/asphalt_{f}.jpg');t.image.colorspace_settings.name=cs;L(mp.outputs[0],t.inputs[0]);return t.outputs[0]
    d=tx('diff','sRGB');r=tx('rough','Non-Color');nn=tx('nor_gl','Non-Color')
    ns=N('ShaderNodeTexNoise');ns.inputs['Scale'].default_value=.35;ns.inputs['Detail'].default_value=4;L(tc.outputs['Object'],ns.inputs['Vector'])
    mr=N('ShaderNodeMapRange');mr.inputs[1].default_value=.38;mr.inputs[2].default_value=.62;L(ns.outputs[0],mr.inputs[0]) # 0=charco 1=seco
    mr.inputs[3].default_value=1-wet
    mm=N('ShaderNodeMix');mm.data_type='FLOAT';L(mr.outputs[0],mm.inputs[0]);mm.inputs[2].default_value=.06;
    ro=N('ShaderNodeMath');ro.operation='MULTIPLY';ro.inputs[1].default_value=.62;L(r,ro.inputs[0]);L(ro.outputs[0],mm.inputs[3]);L(mm.outputs[0],b.inputs['Roughness'])
    dk=N('ShaderNodeMix');dk.data_type='RGBA';dk.blend_type='MULTIPLY';dk.inputs[0].default_value=1;L(d,dk.inputs[6]);dk.inputs[7].default_value=(.33,.34,.37,1);L(dk.outputs[2],b.inputs['Base Color'])
    nmn=N('ShaderNodeNormalMap');L(nn,nmn.inputs['Color']);st=N('ShaderNodeMath');st.operation='MULTIPLY';st.inputs[1].default_value=.7;L(mr.outputs[0],st.inputs[0]);L(st.outputs[0],nmn.inputs['Strength']);L(nmn.outputs[0],b.inputs['Normal'])
    return m
def road(world,y0,y1,wet=.75,lanes=(-6.6,-2.2,2.2,6.6),shoulder=True):
    L=y1-y0;yc=(y0+y1)/2;a=asphalt(wet)
    plane('road',18,L,(0,yc,0),(0,0,0),a,world)
    ln=pr('line',(.7,.7,.7),0,.35,emis=(1,1,1),es=.25);ln.cycles.emission_sampling='NONE'
    for x in lanes[1:3]:
        me=None
        for i in range(int(L//9)):
            o=plane('d',.14,3.4,(x,y0+9*i+4,.004),(0,0,0),ln,world) if me is None else link(bpy.data.objects.new('d',me))
            me=o.data;o.location=(x,y0+9*i+4,.004);o.parent=world
    for x in(-8.4,8.4):plane('e',.16,L,(x,yc,.004),(0,0,0),ln,world)
def city(world,y0,y1,seed=3,near=21,hmax=130,strength=1.25):
    R=random.Random(seed);ms=[windows('w1',1,strength=strength),windows('w2',2,((1,.8,.55),(.6,.8,1)),strength*1.1,.3),windows('w3',3,((.9,.95,1),(1,.6,.35)),strength*.9,.55)]
    st=[emit('sw',(1,1,1),7,False),emit('sr',(1,.03,.03),9,False)];bl=[]
    for side in(-1,1):
        for row,(xo,hh) in enumerate(((near,.55),(near+30,1.0),(near+75,1.35))):
            y=y0
            while y<y1:
                w=R.uniform(13,24);d=R.uniform(14,24);h=R.uniform(18,hmax)*hh*(1 if R.random()<.7 else 1.5)
                x=side*(xo+d/2+R.uniform(0,5));b=box('B',(d,w,h),(x,y+w/2,h/2),R.choice(ms),world);bl.append((b,h))
                if row<2 and R.random()<.6:
                    s=R.choice([0,0,1]);xx=x-side*(d/2+.06)
                    for yy in R.choice([[y+.3],[y+w-.3],[y+.3,y+w-.3],[y+w/2]]):
                        q=box('S',(.10,.14,h),(xx,yy,h/2),st[s],world);bl.append((q,h))
                y+=w+R.uniform(2,9)
    return bl,ms
def arches(world,y0,y1,step=24,power=14):
    wh=emit('arch',(.93,.96,1),power);rd=emit('archr',(1,.03,.03),power*.9);dk=pr('am',(.02,.02,.022),.7,.3)
    y=y0;i=0
    while y<y1:
        e=rd if i%4==3 else wh
        for x in(-10,10):
            box('p',(.45,.6,7.6),(x,y,3.8),dk,world);box('pl',(.06,.16,7.2),(x*.976,y,3.8),e,world)
        box('t',(20.4,.6,.4),(0,y,7.6),dk,world);box('tl',(19.4,.22,.05),(0,y,7.37),e,world)
        y+=step;i+=1
    for x in(-9.5,9.5):
        box('rail',(.25,y1-y0,.7),(x,(y0+y1)/2,.35),dk,world);box('rl',(.03,y1-y0,.05),(x*.985,(y0+y1)/2,.6),emit('rl',(1,.04,.04),6),world)
def night(horizon=(.018,.02,.035),zen=(.002,.0025,.006)):
    w=bpy.context.scene.world;n=w.node_tree;b=n.nodes['Background'];tc=n.nodes.new('ShaderNodeTexCoord');s=n.nodes.new('ShaderNodeSeparateXYZ');r=n.nodes.new('ShaderNodeValToRGB')
    n.links.new(tc.outputs['Generated'],s.inputs[0]);n.links.new(s.outputs[2],r.inputs[0]);n.links.new(r.outputs[0],b.inputs[0])
    r.color_ramp.elements[0].color=(*horizon,1);r.color_ramp.elements[0].position=0;r.color_ramp.elements[1].color=(*zen,1);r.color_ramp.elements[1].position=.45
V=46.0 # m/s
def s3(kind):
    reset();bpy.context.scene.cycles.sample_clamp_indirect=4;night();t0,t1=SHOTS['s3'+kind]
    c=roadster((.40,.002,.006));W=empty('WORLD');y0,y1=(-430,150);road(W,y0,y1);city(W,y0,y1);arches(W,y0+3,y1)
    es(c.m['drl'],14);es(c.m['main'],40);es(c.m['tail'],14);hl=heads(c)
    plane('gnd',700,900,(0,-150,-.06),(0,0,0),windows('plaza',9,strength=.5,density=.2),W)
    if kind=='d':
        for i in range(-60,20):
            for x in(-11.5,11.5):box('lamp',(.5,.5,.05),(x,i*7.0,.02),emit('lp',(1,.92,.82),5,False),W)
    for h in hl:h.data.energy=130
    cam=camera();refl=[];ut=None
    fill=softbox('fill',6,.6,(0,-1,5.2),(0,0,.5),power=70)
    if kind=='e':refl,ut=text_reflectors('s3e',1.2)
    if kind=='c':dof(cam,2,2.0)
    def dist(t): return V*(t-9)+ (6*(t-9)**2 if t<11 else 24+24*(t-11))
    D0=dist(t0)
    def up(t):
        k=seg(t,t0,t1);d=dist(t)-D0
        W.location=(0,d%72 if False else d,0)
        for i,w in enumerate(c.wheels):w.rotation_euler=((dist(t)/.335),0,0)
        j=.012*math.sin(t*41)+.008*math.sin(t*67+1)
        if kind=='a':
            p=(lerp(6.2,5.2,smooth(k)),lerp(3.6,-3.4,smooth(k)),lerp(.75,.62,k)+j);setcam(cam,p,(0,lerp(.7,-.9,smooth(k)),.62),lerp(30,34,k),lerp(2,-1.5,k))
        if kind=='b':
            p=(lerp(-1.6,.9,smooth(k)),lerp(-4.6,-7.6,out(k)),lerp(.42,.7,k)+j);setcam(cam,p,(0,0,.62),lerp(24,31,k),lerp(-3,1,k))
        if kind=='c':
            p=(lerp(2.35,2.05,k),lerp(-2.75,-2.25,k),lerp(.36,.46,k)+j);g=(.85,-1.5,.38);setcam(cam,p,g,34,lerp(5,2,k));cam.data.dof.focus_distance=(Vector(p)-Vector((.88,-1.55,.34))).length
        if kind=='d':
            p=(lerp(9,-3,smooth(k)),lerp(13,9,k),lerp(34,20,smooth(k)));setcam(cam,p,(0,lerp(-12,-5,k),0),lerp(19,25,k),lerp(-9,5,smooth(k)))
        if kind=='e':
            z=inn(seg(t,14.72,15.0),2)
            p=(lerp(1.5,-.25,smooth(k)),lerp(-8.9,-7.9,out(k)),lerp(.62,.85,k)+j*.7);setcam(cam,p,(0,1.5,lerp(2.05,2.25,k)),lerp(25,26.5,k)+z*16,lerp(1.5,0,k))
        if ut:ut(t)
    return cam,up,[W,*c.wheels]+refl,[]

# ------------------------------------------------------------------ INTERIOR / TECNOLOGÍA
def ui_texture():
    """interfaz abstracta y sin textos para la pantalla central"""
    import cv2,numpy as np
    H,Wd=1500,2300;im=np.zeros((H,Wd,3),np.float32);im[:]=(.012,.013,.016)
    rng=np.random.RandomState(4)
    x=300
    while x<Wd+900: # mapa: manzanas irregulares
        w=int(rng.choice([4,4,5,14]));cv2.line(im,(x,0),(x-430,H),(.035,.038,.045),w,cv2.LINE_AA);x+=int(rng.uniform(110,250))
    y=-500
    while y<H:
        w=int(rng.choice([4,4,5,14]));cv2.line(im,(820,y),(Wd,y+330),(.035,.038,.045),w,cv2.LINE_AA);y+=int(rng.uniform(100,210))
    river=np.array([(820,260),(1150,330),(1420,250),(1800,300),(Wd,120),(Wd,0),(820,0)],np.int32);cv2.fillPoly(im,[river],(.017,.02,.028),cv2.LINE_AA)
    im[:,:820]=(.02,.021,.025)
    pts=np.array([(1240,H),(1300,1120),(1620,960),(1700,560),(2040,420),(2120,0)],np.int32);cv2.polylines(im,[pts],False,(.9,.04,.05),22,cv2.LINE_AA);cv2.circle(im,(1620,960),34,(1,1,1),-1,cv2.LINE_AA)
    for i,r in enumerate((250,215)):
        cv2.ellipse(im,(410,430),(r,r),0,140,140+(210 if i==0 else 260),(.9,.92,.95) if i==0 else (.8,.03,.04),20 if i==0 else 6,cv2.LINE_AA)
    # silueta del coche visto de lado
    s=np.array([(120,990),(150,930),(260,905),(380,850),(500,845),(620,900),(700,920),(705,985),(640,992)],np.int32);cv2.polylines(im,[s],True,(.85,.87,.9),6,cv2.LINE_AA)
    for x in(225,600):cv2.circle(im,(x,992),42,(.85,.87,.9),6,cv2.LINE_AA)
    for i in range(24):
        h=int(30+110*abs(math.sin(i*.55)*math.cos(i*.21)));cv2.rectangle(im,(110+i*25,1330-h),(122+i*25,1330),(.75,.03,.04) if i%6==0 else (.5,.52,.55),-1)
    im[1410:]=(.03,.031,.035)
    for i in range(9):cv2.circle(im,(300+i*210,1455),20,(.6,.62,.65),4,cv2.LINE_AA)
    px=np.ones((H,Wd,4),np.float32);px[...,:3]=im[::-1]
    i=bpy.data.images.new('ui',Wd,H,float_buffer=True);i.colorspace_settings.name='Linear Rec.709';i.pixels.foreach_set(px.ravel());i.pack();return i
def cabin(c):
    img=ui_texture();m=bpy.data.materials.new('scr');m.use_nodes=True;n=m.node_tree;b=n.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(0,0,0,1);b.inputs['Roughness'].default_value=.12;b.inputs['Coat Weight'].default_value=1
    t=n.nodes.new('ShaderNodeTexImage');t.image=img;n.links.new(t.outputs[0],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=2.4
    bz=pr('bz',(.01,.01,.011),.8,.2,coat=1)
    piv=empty('scr',(0,-.50,.795),c.root);piv.rotation_euler=(math.radians(-14),0,0)
    plane('screen',.40,.262,(0,.0125,0),(math.pi/2,0,math.pi),m,piv);box('bez',(.418,.016,.28),(0,0,0),bz,piv);box('arm',(.06,.05,.22),(0,-.03,-.14),bz,piv)
    amb=emit('amb',(1,.03,.035),10);aw=emit('ambw',(.85,.92,1),5)
    # luz ambiental: curva a lo largo del tablero y puertas
    def strip(pts,mat,r=.0035):
        cu=bpy.data.curves.new('st','CURVE');cu.dimensions='3D';cu.bevel_depth=r;sp=cu.splines.new('NURBS');sp.points.add(len(pts)-1)
        for p,q in zip(sp.points,pts):p.co=(*q,1)
        sp.use_endpoint_u=True;sp.order_u=4;cu.materials.append(mat);o=link(bpy.data.objects.new('st',cu));o.parent=c.root;return o
    strip([(-.66,-.30,.70),(-.62,-.56,.715),(-.30,-.66,.735),(0,-.68,.74),(.30,-.66,.735),(.62,-.56,.715),(.66,-.30,.70)],amb)
    for s in(-1,1):strip([(s*.655,-.32,.64),(s*.68,.0,.63),(s*.68,.4,.64)],amb);strip([(s*.10,-.50,.52),(s*.10,-.2,.43),(s*.10,.25,.40)],aw,.002)
    con=pr('con',(.02,.02,.022),.3,.25,coat=1);box('console',(.19,.95,.05),(0,-.05,.385),con,c.root)
def s4(kind):
    reset();t0,t1=SHOTS['s4'+kind];cam=camera();studio(.12);c=roadster((.40,.002,.006))
    if kind=='a':
        top=softbox('top',1.4,6,(0,0,4.4),(0,0,0),power=160);sl=softbox('l',.4,6,(-4.5,0,2.5),(0,0,.7),power=150);sr=softbox('r',.4,6,(4.5,0,2.5),(0,0,.7),power=150)
        cabin(c);es(c.m['drl'],25);es(c.m['main'],40)
        def up(t):
            k=seg(t,t0,t1);e=inn(k,2.2);setcam(cam,(lerp(-2.6,-.05,smooth(k)),lerp(-5.6,-1.18,e),lerp(1.5,1.06,e)),(0,lerp(-.4,.2,e),lerp(.75,.80,e)),lerp(38,24,e),lerp(-3,0,k))
        return cam,up,[],[]
    bpy.data.objects.remove(bpy.data.objects['floor'])
    cabin(c);c.m['int'].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.03,.03,.033,1)
    bpy.context.scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.004,.005,.008,1)
    roof=softbox('roof',1.1,1.3,(0,.1,2.4),(0,-.1,.6),col=(.9,.95,1),power=120);sw=softbox('sw',.12,1.6,(-2,-.5,1.8),(0,-.4,.7),power=60);frt=softbox('f',2.2,.5,(0,-2.6,1.7),(0,-.3,.75),power=26);yk=softbox('yk',.5,.25,(.42,.42,1.02),(.36,-.6,.68),power=3.2)
    bg=emit('bg',(.9,.95,1),3)
    for i in range(7):box('bk',(.05,.05,5),(-6+i*2,-9,2),bg)
    dof(cam,.8,2.8)
    if kind=='d':
        for o in list(bpy.data.objects):
            if o.name.split('.')[0] in('screen','bez','arm'):o.hide_render=True
    def up(t):
        k=seg(t,t0,t1);e=out(k,2);x=lerp(-1.6,1.6,k);sw.location=(x,-.45,1.75);aim(sw,(x*.4,-.5,.7))
        if kind=='b':p=(lerp(.16,.02,smooth(k)),lerp(.50,.16,e),lerp(.985,.93,e));g=(lerp(.10,.0,k),-.62,lerp(.72,.76,k));setcam(cam,p,g,lerp(19,21,e));cam.data.dof.focus_distance=lerp(1.0,.72,e)
        if kind=='c':p=(lerp(-.32,-.2,k),lerp(-.02,-.10,e),lerp(.90,.87,e));g=(lerp(.06,.03,k),-.52,.79);setcam(cam,p,g,lerp(30,36,e),lerp(-4,0,e));cam.data.dof.focus_distance=.55
        if kind=='d':p=(lerp(-.20,.16,smooth(k)),lerp(-.60,-.50,k),lerp(.97,1.0,k));g=(0,.35,.66);setcam(cam,p,g,18);cam.data.dof.focus_distance=.85;lt(roof,300);lt(frt,340)
    return cam,up,[sw],[]
def s4e():
    s=reset();s.cycles.max_bounces=3;t0,t1=SHOTS['s4e'];cam=camera()
    c=roadster();keep=('car_main','Rims')
    red=emit('hr',(1,.03,.04),3.2,False);wh=emit('hw',(.75,.88,1),1.15,False);blk=emit('hk',(0,0,0),0,False)
    # holograma: malla decimada -> alambre luminoso + casco oscuro ocluyente
    objs=[]
    for o in c.meshes:
        mt=o.data.materials[0].name if o.data.materials else ''
        if mt in('rpaint','rim','gl','gd','chr','cal') or 'Thread' in mt:
            md=o.modifiers.new('d','DECIMATE');md.ratio=.035 if mt!='rim' and 'Thread' not in mt else .012;md.use_collapse_triangulate=False
            wf=o.modifiers.new('w','WIREFRAME');wf.thickness=.0034;wf.use_replace=True;wf.use_even_offset=False
            o.data.materials.clear();o.data.materials.append(red if mt in('cal','rim') or 'Thread' in mt else wh);objs.append(o)
        elif mt not in('drl','tail','main'):o.hide_render=True
    es(c.m['drl'],16);es(c.m['tail'],12)
    # suelo de datos + túnel de líneas
    fl=pr('df',(.004,.004,.005),0,.12);plane('floor',60,200,(0,0,0),(0,0,0),fl)
    T=empty('TUN');R=random.Random(8);L1=emit('l1',(.8,.9,1),2.6,False);L2=emit('l2',(1,.03,.04),6,False);thin=emit('l3',(.5,.6,.75),.35,False)
    for i in range(-14,15):box('g',(.008,160,.004),(i*.9,0,.004),thin,T)
    for i in range(-60,60):box('g',(26,.008,.004),(0,i*1.3,.004),thin,T)
    for i in range(170):
        a=R.uniform(-.15,math.pi+.15);r=R.uniform(6.5,12);ln=R.uniform(2,14);box('s',(.02,ln,.02),(r*math.cos(a),R.uniform(-60,60),1+r*math.sin(a)*.8),L2 if R.random()<.33 else L1,T)
    # anillos holográficos
    rings=[]
    def ring(r,th,m,a0=0,a1=2*math.pi,z=0,n=128):
        cu=bpy.data.curves.new('r','CURVE');cu.dimensions='3D';cu.bevel_depth=th;sp=cu.splines.new('POLY');sp.points.add(n)
        for i,p in enumerate(sp.points):
            a=lerp(a0,a1,i/n);p.co=(r*math.cos(a),r*math.sin(a),z,1)
        cu.materials.append(m);o=link(bpy.data.objects.new('r',cu));rings.append(o);return o
    for i,(r,m,a) in enumerate(((2.9,L1,5.2),(3.15,L2,1.7),(3.4,L1,4.0),(3.75,L2,.9),(4.1,L1,5.9))):ring(r,.012,m,0,a,.03+.01*i)
    scan=empty('scan');sm=emit('scan',(1,.04,.05),9,False)
    for sx in(-1,1):box('sc',(.012,.012,1.5),(sx*1.25,0,0),sm,scan)
    for sz in(-1,1):box('sc',(2.5,.012,.012),(0,0,sz*.75),sm,scan)
    pts=[];pm=emit('pt',(1,.9,.85),7,False);base=box('p',(.014,.014,.014),(0,0,-5),pm)
    for i in range(260):
        o=link(bpy.data.objects.new('p',base.data));o.parent=T;o.location=(R.uniform(-7,7),R.uniform(-40,40),R.uniform(.1,5))
    def up(t):
        k=seg(t,t0,t1);a=lerp(math.radians(-52),math.radians(0),io(seg(t,t0,19.6),2.2));r=lerp(6.0,8.6,smooth(seg(t,t0,19.6)));z=inn(seg(t,20.72,21),2)
        setcam(cam,(r*math.sin(a),-r*math.cos(a),lerp(1.0,1.25,k)),(0,lerp(0,.6,k),lerp(.62,1.5,smooth(seg(t,18.6,19.4)))),lerp(30,27,smooth(seg(t,t0,19.6)))+z*22,lerp(-3,0,k))
        T.location=(0,lerp(-16,22,k),0)
        for i,o in enumerate(rings):o.rotation_euler=(0,0,t*(.9+.35*i)*(1 if i%2 else -1))
        scan.location=(0,lerp(-2.7,2.7,(t*.75)%1),.85)
        for w in c.wheels:w.rotation_euler=(t*9,0,0)
    return cam,up,[T,scan,*rings,*c.wheels],[]

# ------------------------------------------------------------------ FINAL
def s5a():
    s=reset();s.cycles.sample_clamp_indirect=4;t0,t1=SHOTS['s5a'];cam=camera();c=roadster((.40,.002,.006));W=empty('WORLD')
    wn=s.world.node_tree;N=wn.nodes.new;L=wn.links.new;bg=wn.nodes['Background']
    tc=N('ShaderNodeTexCoord');mp=N('ShaderNodeMapping');e=N('ShaderNodeTexEnvironment');e.image=bpy.data.images.load(ASSETS+'/hdr/belfast_sunset_puresky.hdr');L(tc.outputs['Generated'],mp.inputs[0]);L(mp.outputs[0],e.inputs[0]);mp.inputs['Rotation'].default_value=(0,0,math.radians(SUNROT))
    sat=N('ShaderNodeHueSaturation');sat.inputs['Saturation'].default_value=1.25;L(e.outputs[0],sat.inputs['Color']);tint=N('ShaderNodeMix');tint.data_type='RGBA';tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1;L(sat.outputs[0],tint.inputs[6]);tint.inputs[7].default_value=(1.15,.70,.55,1)
    ni=N('ShaderNodeMix');ni.data_type='RGBA';L(tint.outputs[2],ni.inputs[6]);ni.inputs[7].default_value=(.006,.008,.018,1);L(ni.outputs[2],bg.inputs[0])
    y0,y1=-560,60;road(W,y0,y1,.45);plane('ground',1600,1600,(0,-300,-.05),(0,0,0),pr('gr',(.035,.025,.02),0,.9),W)
    # sierra lejana
    R=random.Random(5);mt=pr('mtn',(.022,.016,.018),0,.95);v=[];f=[];n=150
    for side in(-1,1):
        o=len(v)
        for i in range(n):
            y=-1150+i*8.6
            for j,(dx,hh) in enumerate(((120,0),(190,.45),(260,1),(420,.3))):
                h=hh*(34+20*math.sin(i*.11+side)+13*math.sin(i*.31+side*2)+8*math.sin(i*.83+j)+5*math.sin(i*1.7+j*2))+R.uniform(-4,4)*(hh>0);v.append((side*dx,y,max(h,0)))
        for i in range(n-1):
            for j in range(3):
                q=o+i*4+j;f.append((q,q+1,q+5,q+4))
    me=bpy.data.meshes.new('m');me.from_pydata(v,[],f);me.materials.append(mt);mo=link(bpy.data.objects.new('m',me));mo.parent=W
    for p in me.polygons:p.use_smooth=True
    bl,ms=city(W,y0-300,20,seed=11,near=19,strength=1.25)
    for b,h in bl:b['h']=h;b['y']=b.location.y
    rl=emit('rl',(1,.04,.04),6);dk=pr('am',(.02,.02,.022),.7,.3)
    for x in(-9.4,9.4):box('rail',(.22,y1-y0,.65),(x,(y0+y1)/2,.33),dk,W);box('rl',(.03,y1-y0,.05),(x*.985,(y0+y1)/2,.58),rl,W)
    es(c.m['drl'],10);es(c.m['main'],20);es(c.m['tail'],16);hl=heads(c)
    for h in hl:h.data.energy=300
    fill=softbox('fill',4,.6,(0,3.5,4.2),(0,1.5,.8),power=40)
    pw=[m.node_tree.nodes['POWER'] for m in ms]
    def up(t):
        k=seg(t,t0,t1);d=44*(t-t0)+4*(t-t0)**2;W.location=(0,d,0)
        for w in c.wheels:w.rotation_euler=(d/.335,0,0)
        nt=smooth(seg(t,21.75,22.85));ni.inputs[0].default_value=nt;bg.inputs[1].default_value=lerp(.34,1,nt)
        for b,h in bl:
            q=-(b['y'])*.00125;g=out(seg(t,21.55+max(q,0)*.55+(h%7)*.03,22.35+max(q,0)*.55+(h%7)*.03),4)
            b.scale=(1,1,max(g,.0005));b.location.z=h/2*g-(.6 if g<.01 else 0)
        for p in pw:p.outputs[0].default_value=lerp(.3,1.35,nt)
        j=.012*math.sin(t*39)+.007*math.sin(t*63+1);z=inn(seg(t,23.25,23.5),2)
        setcam(cam,(lerp(-1.9,.5,smooth(k)),lerp(8.4,6.5,smooth(k))-z*1.0,lerp(1.15,1.75,smooth(k))+j),(lerp(.1,0,k),-6,lerp(1.10,1.42,smooth(k))),lerp(31,25,smooth(k))+z*12,lerp(-2,0,k))
    ex=[(p.id_data,'nodes["POWER"].outputs[0].default_value') for p in pw]+[(wn,f'nodes["{ni.name}"].inputs[0].default_value'),(wn,'nodes["Background"].inputs[1].default_value')]
    return cam,up,[W,*c.wheels]+[b for b,_ in bl],ex
SUNROT=0
def s5b():
    reset();studio(.12);c=roadster((.42,.002,.006));t0,t1=SHOTS['s5b'];cam=camera()
    top=softbox('top',1.5,6.2,(0,0,4.4),(0,0,0),power=165);tl=softbox('tl',.22,6,(-2.6,0,3.7),(0,0,.6),power=90);tr=softbox('tr',.22,6,(2.6,0,3.7),(0,0,.6),power=90)
    hl=heads(c);es(c.m['tail'],9)
    col=bpy.data.collections.new('solo_coche');[col.objects.link(o) for o in c.meshes]
    ring=[softbox(f'r{i}',.3,3.0,(6.5*math.cos(a),6.5*math.sin(a),2.4),(0,0,.6),power=55) for i,a in enumerate([math.pi*2*j/6+.52 for j in range(6)])]
    for q in (*ring,tl,tr):q.light_linking.receiver_collection=col
    def up(t):
        k=seg(t,t0,26.25);a=2*math.pi*io(k,1.45);r=lerp(6.7,6.1,math.sin(math.pi*k))
        setcam(cam,(r*math.sin(a),-r*math.cos(a),lerp(1.05,1.0,k)+.95*math.sin(math.pi*k)**2),(0,0,.50),41-8.5*abs(math.sin(a))+3*smooth(seg(t,25.9,26.5)))
        g=expo(seg(t,25.45,25.95));es(c.m['drl'],3+30*g);es(c.m['main'],1+85*g)
        for h in hl:h.data.energy=320*g
        fo=1-smooth(seg(t,26.2,26.48));lt(top,165*fo);lt(tl,90*fo);lt(tr,90*fo)
        for q in ring:lt(q,55*fo)
    return cam,up,[],[(o.data,'energy') for o in(top,tl,tr,*ring,*hl)]+matkeys([c.m['drl'],c.m['main']])
BUILD={'s1':s1,'s4e':s4e,'s5a':s5a,'s5b':s5b}
for k in 'abcde':BUILD['s2'+k]=lambda k=k:s2(k);BUILD['s3'+k]=lambda k=k:s3(k)
for k in 'abcd':BUILD['s4'+k]=lambda k=k:s4(k)

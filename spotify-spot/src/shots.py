from lib import *
import lib as L
pi=math.pi; WH=(1,1,1)
EMB=[(-1.6,1.0),(-.8,2.1),(0,3.1),(.8,1.7)]   # x, alto de las 4 barras; el punto cierra el emblema en x=1.6
def emblem(mb):
    out=[]
    for x,h in EMB: o=rrect('bar',.52,h,.52,.259,mb,bev=.13,res=5); o.rotation_euler=(pi/2,0,0); o.location=(x,0,0); out.append(o)
    return out
SHOTS={}
def shot(a,b,spp=8): 
    def d(fn): SHOTS[fn.__name__]=(a,b,spp,fn); return fn
    return d
# ---------- 1 · INTRO
BRAND=lin('1ED760'); INK=lin('191414')
def soft(o): o.visible_glossy=False; return o
def logo(R,glow=0.):
    """logotipo aportado por el usuario: disco calado + tres arcos encajados"""
    Z=np.load(W+'assets/logo.npz'); mg=mat('lg',BRAND,.24,.0,coat=.8,emit=glow); mk=mat('lk',INK,.34,coat=.35)
    def solid(name,loops,d,bev,m):
        cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='2D'; cu.fill_mode='BOTH'; cu.extrude=d/2-bev; cu.bevel_depth=bev; cu.bevel_resolution=4
        for q in loops:
            sp=cu.splines.new('POLY'); sp.points.add(len(q)-1); sp.use_cyclic_u=True
            for a,c in zip(sp.points,q): a.co=(c[0],c[1],0,1)
        o=curvemesh(cu,name,m); o.rotation_euler=(pi/2,0,0); return o
    b=.012*R; t=np.linspace(0,2*pi,241)[:-1]; ci=np.stack([np.cos(t),np.sin(t)],1)*(R-b)
    disc=solid('disc',[ci]+[Z[f'hole{i}']*R for i in range(3)],.30*R,b,mg); arcs=[solid(f'arc{i}',[Z[f'inlay{i}']*R],.22*R,b,mk) for i in range(3)]
    return disc,arcs,mg
R1=1.25; SZ=R1*0.3725813091807328
def intro(a,b):
    reset(a,b,(.0,.0,.0),transparent=True); d,arcs,m=logo(R1,.05)
    for i,o in enumerate(arcs): anim(o,loc=(lambda f:(0,.0+26*ei(79,92,f,2.2),0)) if i==0 else (lambda f:(0,0,0)),scale=(lambda f:1 if f<91 else .0001) if i==0 else None)
    p=dot(.13,9); an=lambda f:2.6-.105*(f-20)      # punto de luz en órbita, independiente del logotipo; guía el paso por el arco
    def P(f):
        o=Vector((2.15*math.cos(an(f)),.55,2.0*math.sin(an(f)))); k=ss(76,87,f); q=Vector((0,-1.1+16*ei(85,96,f,2),SZ)); return o.lerp(q,k)
    anim(p,loc=P,scale=lambda f:.01+.99*ss(16,30,f))
@shot(0,28,10)
def s1a(a,b):
    intro(a,b); area((-5,3,3),(0,0,0),1.2,900,(.05,1,.25),6,e=lambda f:ss(3,16,f)); area((5,2.5,-2),(0,0,0),1,500,(.1,1,.4),6,e=lambda f:ss(10,26,f))
    o=area((0,-4,3),(0,0,0),.5,210,WH,5); anim(o,loc=lambda f:(-7+f*.5,-3,2.5))
    camera(lambda f:(-1.9+f*.075,-2.1,-.35+f*.022),lambda f:(-.95+f*.055,0,.20+f*.006),lambda f:52,lambda f:.38-f*.012,focus=lambda f:(-.8+f*.055,-.2,.2),fstop=1.3)
@shot(28,96,10)
def s1b(a,b):
    intro(a,b); area((-6,3,4),(0,0,0),2,1500,(.05,1,.25),6); area((6,3,-1),(0,0,0),2,1100,(.1,1,.4),6); soft(area((-3,-8,6),(0,0,0),4,1100,WH,2,e=lambda f:.62+.6*beat(f))); soft(area((5,-7,-3),(0,0,0),3,380,(.8,1,.85))); area((0,3.2,0),(0,-5,0),6,700,(.05,1,.3),4,e=lambda f:ei(80,95,f,2))
    def z(f): return -13.5+2.2*ss(28,82,f)+13.9*ei(80,96,f,2.6)
    camera(lambda f:(-1.1*(1-eo(28,60,f)),z(f),mix(.35*(1-ss(28,82,f)),SZ,ss(83,91,f))),lambda f:(0,z(f)+6,mix(0,SZ,ss(83,91,f))),lambda f:46-20*ei(82,96,f,2),lambda f:-.1*(1-eo(28,60,f)),focus=lambda f:(0,max(-.3,z(f)+.5),0),fstop=6)
# ---------- 2 · CIUDAD
def bmat(name,seed,hue):
    """fachada: ventanas + ecualizador verde que sube con el golpe"""
    M=mat(name,(.02,.021,.03),.22,.3,fog=False); nt=M.node_tree; N=nt.nodes.new; K=nt.links.new; P=nt.nodes['Principled BSDF']
    g=N('ShaderNodeNewGeometry'); s=N('ShaderNodeSeparateXYZ'); K(g.outputs['Position'],s.inputs[0])
    def m(op,a,b=None,c=None):
        n=N('ShaderNodeMath'); n.operation=op
        for i,q in enumerate((a,b,c)):
            if q is None: continue
            if isinstance(q,(int,float)): n.inputs[i].default_value=q
            else: K(q,n.inputs[i])
        return n.outputs[0]
    u=m('ADD',m('ADD',s.outputs[0],s.outputs[1]),seed*3.7); v=s.outputs[2]
    cb=N('ShaderNodeCombineXYZ'); K(m('MULTIPLY',u,1/38),cb.inputs[0]); K(m('MULTIPLY',v,1/44),cb.inputs[1]); t=N('ShaderNodeTexImage'); t.image=bpy.data.images.load(W+'assets/win.png',check_existing=True); K(cb.outputs[0],t.inputs[0])
    col=m('FLOOR',m('DIVIDE',u,1.1875*2)); wn=N('ShaderNodeTexWhiteNoise'); wn.noise_dimensions='1D'; K(m('ADD',col,seed),wn.inputs['W'])
    B=N('ShaderNodeValue'); B.name='B'; nval(M,'B',lambda f:beat(f,12,3.2)*(1 if f%24<12 else .72))
    lvl=m('MULTIPLY',m('MULTIPLY_ADD',wn.outputs[0],26,5),m('MULTIPLY_ADD',B.outputs[0],.95,.12)); on=m('LESS_THAN',v,lvl)
    wx=m('LESS_THAN',m('ABSOLUTE',m('SUBTRACT',m('FRACT',m('DIVIDE',u,1.1875*2)),.5)),.36); wy=m('LESS_THAN',m('ABSOLUTE',m('SUBTRACT',m('FRACT',m('DIVIDE',v,.6875)),.5)),.3)
    vert=m('LESS_THAN',m('ABSOLUTE',N('ShaderNodeSeparateXYZ').outputs[2]),2); eq=m('MULTIPLY',m('MULTIPLY',on,wx),wy)
    mx=N('ShaderNodeMix'); mx.data_type='RGBA'; K(eq,mx.inputs['Factor']); K(t.outputs[0],mx.inputs['A']); mx.inputs['B'].default_value=(*hue,1)
    K(mx.outputs['Result'],P.inputs['Emission Color']); K(m('MULTIPLY_ADD',eq,1.9,1.6),P.inputs['Emission Strength'])
    if L.FOG: addfog(M)
    return M
NEON=[(1,.05,.45),(.02,.55,1),(1,.28,.03),(.45,.08,1),(.02,1,.25)]
def city(seed=2,n=15,half=9,people=False):
    R=random.Random(seed); bm=[bmat(f'b{i}',i*11+1,h) for i,h in enumerate((GREEN,(.02,.9,.35),(.9,.05,.5),(.03,.5,1)))]
    g=meshob('ground',[(-120,-60,0),(120,-60,0),(120,320,0),(-120,320,0)],[(0,1,2,3)],[mat('wet',(.012,.013,.018),.1,bump=.55)])
    nm=[mat(f'n{i}',c,.4,anim_e=(lambda f,i=i:3+9*beat(f+6*(i%2),12,4))) for i,c in enumerate(NEON)]; dk=mat('dk',(.03,.03,.04),.4,.5); shp=[mat(f'sh{i}',c,.4,emit=e) for i,(c,e) in enumerate((((1,.45,.14),.9),((1,.62,.3),.5),((.2,.6,1),.6),((1,.12,.4),.7),((.05,.06,.09),.3),((.9,.85,.75),.35)))]
    for s in(-1,1):
        y=-30
        while y<n*17:
            d=R.uniform(9,16); w=R.uniform(10,18); h=R.uniform(16,34)+(R.random()<.35)*R.uniform(15,45); x=s*(half+w/2+R.uniform(0,2.2)); m=R.choice(bm)
            box('bld',(w,d,h),m,(x,y+d/2,h/2)); face=x-s*w/2
            if R.random()<.7: box('top',(w*.7,d*.7,R.uniform(3,9)),m,(x,y+d/2,h+2))
            for q in range(R.choice((1,2,2))):   # rótulos verticales con glifos abstractos
                z=R.uniform(5,14); hh=R.uniform(3,7.5); yy=y+R.uniform(1,d-1); c=R.choice(nm); box('sg',(1.7,.35,hh),dk,(face-s*1.0,yy,z))
                k=R.randrange(3)
                for j in range(int(hh/.95)):
                    zz=z-hh/2+.6+j*.92
                    if k==0: box('gl',(R.uniform(.4,1.3),.45,.5),c,(face-s*1.0,yy,zz))
                    elif k==1: o=ring(.3,.07,c,24); o.rotation_euler=(pi/2,0,0); o.location=(face-s*1.0,yy-.22,zz)
                    else: box('gl',(1.2,.45,.12),c,(face-s*1.0,yy,zz)); box('gl',(.12,.45,.7),c,(face-s*(1.0+.4*(j%2*2-1)),yy,zz))
            c=R.choice(nm); box('ln',(.1,d,.1),c,(face-s*.06,y+d/2,3.9)); [box('shop',(.12,1.25,R.choice((2.2,2.2,1.5))),R.choice(shp),(face-s*.03,y+.9+j*1.5,1.75)) for j in range(int((d-.6)/1.5)) if R.random()<.72]
            y+=d+R.uniform(.3,1.6)
    for k in range(7):  # pasarelas y cables de luz
        o=box('br',(half*2.4,.14,.14),R.choice(nm),(0,18+k*31,R.uniform(17,27))); o.rotation_euler=(0,R.uniform(-.12,.12),0)
    return nm,dk
WK=None
def walkers(specs,rim=(.02,1,.3)):
    """specs: (x0,y,dir,var,fase,vel)"""
    global WK; WK=np.load(W+'assets/walkers.npz'); R=random.Random(3); obs=[]; ms={}
    for v in{s[3] for s in specs}:
        c=[(.05,.06,.12),(.20,.03,.05),(.03,.10,.08),(.22,.15,.03)][v]
        mm=[mat('leg',(.02,.02,.028),.6),mat('cl',c,.55),mat('sk',(.24,.11,.065),.5),mat('shoe',(.6,.6,.62),.4),mat('hair',(.01,.008,.008),.5),mat('hp',rim,.3,emit=5)]
        for i in range(12):
            o=meshob(f'w{v}_{i}',WK[f'v{v}_{i}'],WK[f'f{v}_{i}'],mm,True,WK[f'm{v}_{i}']); ms[v,i]=o.data; bpy.data.objects.remove(o)
    for x0,y,d,v,ph,sp in specs:
        o=link(bpy.data.objects.new('walker',ms[v,0])); o.rotation_euler=(0,0,0 if d>0 else pi); anim(o,loc=lambda f:(x0+d*sp*(f-F0_())/24,y,0)); obs.append((o,v,ph,sp))
    def hook(f):
        for o,v,ph,sp in obs: o.data=ms[v,int(ph+(f-F0_())/24*sp/1.45*12)%12]
    return hook
F0_=lambda:L.F0
@shot(96,144,8)
def s2a(a,b):
    reset(a,b,(.012,.006,.03),fog=((.055,.012,.10),.011,.9)); nm,dk=city(2)
    t=text('FEEL',mat('T',(.9,.9,.9),.3,emit=1.6),7.0,.9,.06); t.rotation_euler=(pi/2,0,0); anim(t,loc=lambda f:(0,62,1.0+16*(1-back(100,109,f,1.2))))
    d=dot(.42,14); y=lambda f:-22+58*eo(96,118,f,2.2)+40*ei(122,146,f,1.8)
    dl=bpy.data.lights.new('p','POINT'); dl.energy=1500; dl.color=(.05,1,.25); dl.shadow_soft_size=.4; lo=link(bpy.data.objects.new('p',dl)); lo.parent=d
    P=lambda f:(3.2*math.sin(f*.19),y(f)+11,3.1+1.2*math.sin(f*.4)); anim(d,loc=P)
    camera(lambda f:(-2.0*math.sin((f-96)*.13)*(1-ss(112,130,f)),y(f),1.2+2.0*ss(118,132,f)+4.6*ss(130,138,f)),lambda f:(1.2*math.sin(f*.16)*(1-ss(108,124,f)),y(f)+14,3.4+.4*ss(110,130,f)+4*ss(131,139,f)),lambda f:19,lambda f:.30*math.sin((f-96)*.16),fstop=4,focus=lambda f:P(f),shake=.05)
@shot(144,192,6)
def s2b(a,b):
    reset(a,b,(.02,.006,.02),fog=((.10,.02,.07),.014,.85)); city(5)
    t=text('THE',mat('T',(.013,.68,.117),.3,anim_e=lambda f:.75+1.5*beat(f,12,4)),6.6,.5,.05,sp=.9); t.rotation_euler=(pi/2,0,0); t.location=(0,21,.35)
    R=random.Random(8); sp=[(-3.0,7.4,1,1,0,.62),(2.6,8.2,-1,0,4,.6),(-.6,9.6,1,2,7,.56),(4.2,10.6,-1,3,2,.6),(-5,11.6,1,0,9,.62),(6,13,-1,1,5,.6),(.9,13.5,1,3,1,.52),(-7.4,14.5,1,2,3,.6),(-2.6,15.2,-1,1,8,.6)]
    h=walkers(sp); area((-6,17,6),(0,8,1),3,1700,(1,.08,.45)); area((6,16,6),(0,8,1),3,1700,(.05,.4,1)); area((0,2,5),(0,9,1),4,130,(.6,.7,1))
    d=dot(.16,14); anim(d,loc=lambda f:(-4.5+9*(f-144)/48,8.8,2.15+.35*abs(math.sin((f-144)*pi/12))))
    R2=random.Random(1); rm=mat('rain',(.6,.75,1),.2,emit=.9,fog=False)
    for i in range(170):   # lluvia en cámara lenta
        o=box('r',(.007,.007,R2.uniform(.1,.3)),rm); x,y0,z0=R2.uniform(-6,6),R2.uniform(4,14),R2.uniform(0,7); anim(o,loc=lambda f:(x,y0,(z0-(f-144)*.075)%7))
    camera(lambda f:(-1.5+3*(f-144)/48,.4,.62+.25*(f-144)/48),lambda f:(-.7+1.4*(f-144)/48,9,1.75),lambda f:34,lambda f:.03,fstop=1.6,focus=lambda f:(0,8.1,1.3)); return h
@shot(192,240,8)
def s2c(a,b):
    reset(a,b,(.004,.014,.035),fog=((.01,.05,.12),.009,.9)); nm,dk=city(11,n=12,half=20)
    mw=mat('T',(.9,.9,.9),.25,emit=1.3); mg=mat('Tg',GREEN,.25,emit=2.4); O=None
    for w,m,z,t0,x0,sz in(('FEEL',mw,19.6,192,-50,8.8),('THE',mg,11.9,198,50,8.8),('MOMENT.',mw,4.6,204,0,7.6)):
        t=text(w,m,sz,1.0,.06,'Wide'); t.rotation_euler=(pi/2,0,0)
        if x0==0: O=island_x(t,1)
        anim(t,loc=lambda f:(x0*(1-back(t0-6,t0+4,f,1.1)),64-(34*(1-eo(t0-4,t0+5,f)) if x0==0 else 0),z))
    d=dot(.7,14); anim(d,loc=lambda f:(21*math.cos(f*.17),60+13*math.sin(f*.17),16+5*math.sin(f*.3)))
    gx,gz=O[0],4.6+O[1]; e=lambda f:ei(224,240,f,3)
    camera(lambda f:(mix(9*(1-eo(192,214,f)),gx,ss(224,236,f)),14+13*eo(192,224,f)+38*e(f),mix(4+8*eo(192,216,f),gz,ss(224,236,f))),lambda f:(mix(0,gx,ss(224,234,f)),70+20*e(f),mix(14,gz,ss(224,235,f))),lambda f:27,lambda f:.22*(1-eo(192,212,f))-.5*e(f),fstop=0,shake=.10)
# ---------- 3 · TELÉFONO
def phone():
    fr=mat('frame',(.75,.77,.76),.18,1); bk=mat('back',(.012,.42,.09),.22,.2,coat=1); bl=mat('blk',(.006,.006,.007),.08,coat=1); sm=mat('scr',(.02,.02,.02),.1,img='ui.png',scale=(1.98,4.18),eimg=1.15,coat=.6)
    a=rrect('body',2.1,4.3,.22,.32,fr,.045); g=rrect('bk',2.02,4.22,.03,.29,bk,.01); g.location=(0,0,-.105); s0=rrect('bz',2.06,4.26,.03,.30,bl,.01); s0.location=(0,0,.10); s=rrect('scr',1.98,4.18,.012,.27,sm,.002); s.location=(0,0,.115)
    isl=rrect('isl',.62,1.5,.09,.31,bl,.02); isl.location=(.55,1.15,-.15); L_=[a,g,s0,s,isl]
    for i in range(2): r=ring(.2,.03,fr,48); r.location=(.55,1.52-i*.55,-.2); L_.append(r)
    nt=rrect('nt',.42,.11,.01,.054,bl,.001); nt.location=(0,1.93,.125); L_.append(nt)
    for y,h in((.9,.5),(.25,.5)): o=rrect('bt',.05,h,.09,.02,fr,.01); o.location=(1.06,y,0); L_.append(o)
    return group(L_,'phone')
def covers(n=12): return [rrect(f'cv{i}',1,1,.1,.07,mat(f'c{i}',(.8,.8,.8),.3,img=f'cover{i}.png',scale=(1,1),eimg=.22,coat=.7),.02,6,2) for i in range(n)]
def studio(c1,c2,k=1.):
    area((-6,-5,6),(0,0,0),4,700*k,c1); area((7,-3,2),(0,0,0),3,600*k,c2,6); area((0,-8,-5),(0,0,0),5,160*k,WH); area((0,6,5),(0,0,0),5,600*k,WH)
@shot(240,288,8)
def s3a(a,b):
    reset(a,b,(.42,.16,.9),.55,transparent=True); studio((1,.75,.9),(.5,.6,1)); p=phone()
    def rz(f): return 2*pi*(-1.75*(1-eo(240,262,f,3)))+.35*math.sin((f-262)*.12)*ss(256,270,f)+2*pi*ei(276,289,f,2.4)
    anim(p,loc=lambda f:(.0,14*(1-eo(238,250,f,3)),-.1+.12*math.sin(f*.25)-5*(1-eo(238,252,f,3))),rot=lambda f:(pi/2-.28*math.cos(f*.13)+1.6*(1-eo(240,256,f)),.30+.12*math.sin(f*.2),rz(f)))
    d=dot(.2,7); anim(d,loc=lambda f:(2.6*math.cos(f*.3),2.0*math.sin(f*.3),1.4*math.sin(f*.21)))
    camera(lambda f:(1.4*math.sin((f-250)*.05),-9.2+1.8*ss(250,276,f)+2.5*ei(276,289,f,2),-.6),lambda f:(0,0,0),lambda f:42,lambda f:.12*math.sin(f*.1),focus=lambda f:(0,-.3,0),fstop=2)
@shot(288,336,8)
def s3b(a,b):
    reset(a,b,(1,.36,.05),.6,transparent=True); studio((1,.8,.5),(1,.35,.3)); p=phone(); p.rotation_euler=(pi/2-.25,-.35,.5); p.location=(0,0,0)
    M=Matrix.LocRotScale(Vector((0,0,0)),Euler((pi/2-.25,-.35,.5)),None); cs=covers(); R=random.Random(4)
    for i in range(34):
        o=inst(cs[i%12]); t0=288+i*1.15; s0=(R.uniform(-.6,.6),R.uniform(-1.6,1.6),.1); a1=R.uniform(0,6.28); q=R.uniform(1.2,4.6); en=(q*math.cos(a1)*1.35,q*math.sin(a1),R.uniform(2.6,7.5)); r1=[R.uniform(-1.6,1.6) for _ in range(3)]; ks=R.uniform(.7,1.25)
        def lo(f): e=eo(t0,t0+26,f,2.6); return M@Vector((mix(s0[0],en[0],e),mix(s0[1],en[1],e),mix(s0[2]-.05,en[2],e)+.012*max(0,f-t0)))
        base=Euler((pi/2-.25,-.35,.5)).to_quaternion(); qs=[]; pq=None
        anim(o,loc=lo,scale=lambda f:max(.0001,ks*back(t0,t0+9,f,2.2)*(.42+.58*eo(t0+2,t0+18,f)))); o.rotation_mode='QUATERNION'
        for f in FR(): e=ss(t0+3,t0+45,f)*1.6; qs.append(base@Euler([x*e for x in r1]).to_quaternion())
        keys(o,'rotation_quaternion',np.array(qs))
    for c in cs: bpy.data.objects.remove(c)
    camera(lambda f:(mix(.5,3.1,ss(288,330,f)),mix(-4.4,-11.5,eo(288,322,f,2.2)),mix(1.0,-1.1,ss(288,336,f))),lambda f:(.2,-1,mix(.6,.1,ss(288,310,f))),lambda f:mix(40,28,ss(288,320,f)),lambda f:mix(.35,-.12,eo(288,320,f)),focus=lambda f:(0,-.8,0),fstop=2.2,shake=.03)
@shot(336,384,8)
def s3c(a,b):
    reset(a,b,(.05,.75,.62),.6,transparent=True); studio((.8,1,.95),(1,.9,.5),1.6); cs=covers(); R=random.Random(12)
    k=ei(366,385,0,2)
    for i in range(84):
        o=inst(cs[i%12]); a0=i*2.39996; r=2.9+4.2*math.sqrt(R.random()); y0=R.uniform(-9,13); s=R.uniform(1.0,2.1); w=[R.uniform(-.06,.06) for _ in range(3)]; p0=[R.uniform(-1.1,1.1) for _ in range(3)]
        anim(o,loc=lambda f:(r*1.5*math.cos(a0+.024*(f-336))*eo(330,350,f),y0-.05*(f-336)-9*ei(364,386,f,2),r*math.sin(a0+.024*(f-336))*.95*eo(330,350,f)),rot=lambda f:(pi/2+p0[0]*.8+w[0]*(f-336),p0[1]*.8+w[1]*(f-336),p0[2]+w[2]*(f-336)),scale=lambda f:s*(1+.12*beat(f,12,5)))
    p=phone(); anim(p,loc=lambda f:(0,3-1*ss(336,372,f),0),rot=lambda f:(pi/2+.18*math.sin(f*.14),.45*math.sin(f*.09)+pi*2*ei(362,386,f,2.2),.5*math.sin(f*.11)),scale=lambda f:.62*(1-ei(372,385,f,2))+.0001)
    d=dot(.3,6); anim(d,loc=lambda f:(0,2.5-1.0*ei(366,385,f),0),scale=lambda f:.01+9*ei(368,385,f,3))
    for c in cs: bpy.data.objects.remove(c)
    camera(lambda f:(0,-14+2.5*ss(336,384,f),0),lambda f:(0,0,0),lambda f:27,lambda f:-.25*(1-eo(336,352,f))+.35*ei(364,385,f,2),focus=lambda f:(0,0,0),fstop=1.4)
# ---------- 4 · EXPERIMENTAL
@shot(384,408,8)
def s4a(a,b):
    reset(a,b,(.004,.006,.005),1); m=mat('gs',(.012,.62,.10),.14,.25,coat=1); area((-6,-4,6),(0,0,0),4,1300); area((6,2,-2),(0,0,0),3,1500,(.1,1,.4)); area((0,6,3),(0,0,0),6,1500,(.75,1,.3))
    s=ball(2,m,6); T=392; anim(s,scale=lambda f:(1.25-.25*eo(384,388,f)-.22*ss(387,392,f)) if f<T else .0001)
    core=ball(1,mat('core',(.6,1,.7),.3,emit=30),4); anim(core,scale=lambda f:.0001 if f<T-1 else 1.5*math.exp(-(f-T+1)*.42))
    P=[ball(1,q,2,f'p{i}') for i,q in enumerate((m,mat('w',(.9,.9,.9),.3,coat=1),mat('e',GREEN,.3,emit=6),mat('ch',(.8,.85,.82),.08,1)))]; R=random.Random(1); n=2600
    for i in range(n):
        z=1-2*(i+.5)/n; ph=i*2.39996; q=math.sqrt(1-z*z); v=Vector((q*math.cos(ph),q*math.sin(ph),z)); o=inst(P[R.choices(range(4),(6,1.2,2,1))[0]]); sp=R.uniform(.9,4.6)*(1+.8*max(0,math.sin(ph*3)*z)); r=R.choice((.035,.05,.07,.1,.16))
        c=Vector((math.sin(v.z*4+i),math.cos(v.x*5),math.sin(v.y*4)))*.5
        def lo(f): t=max(0,f-T); e=1-math.exp(-.30*t)+.012*t; return v*(1.6+sp*e*1.35)+c*e
        anim(o,loc=lo,scale=lambda f:.0001 if f<T-1 else r)
    for p in P: bpy.data.objects.remove(p)
    camera(lambda f:(9*math.sin((f-384)*.035),-9.5*math.cos((f-384)*.035)+1.4*ss(392,408,f),1.2),lambda f:(0,0,0),lambda f:mix(44,30,eo(391,398,f)),lambda f:.02*(f-384),fstop=1.6,focus=lambda f:(0,-1.6,0))
@shot(408,432,8)
def s4b(a,b):
    reset(a,b,(.006,.004,.03),fog=((.02,.03,.22),.02,.85)); ch=mat('chrome',(.82,.84,.9),.07,1); bk=mat('soft',(.012,.012,.016),.65); gl=mat('led',GREEN,.3,anim_e=lambda f:5+14*beat(f,6,4)); H=[]
    H.append(tube([(1.62*math.cos(t),0,1.62*math.sin(t)*1.08) for t in np.linspace(.12*pi,.88*pi,48)],.115,ch)); H.append(tube([(1.47*math.cos(t),0,1.47*math.sin(t)*1.08) for t in np.linspace(.2*pi,.8*pi,40)],.14,bk))
    for s in(-1,1):
        c=lathe([(0,.30),(.42,.30),(.60,.24),(.68,.12),(.70,0),(.66,-.12),(.55,-.16)],ch); r=ring(.48,.035,gl,64); u=ring(.50,.17,bk,64); p=lathe([(0,.012),(.36,.012),(.38,-.03)],mat('pl',(.012,.40,.08),.2,.4,coat=1))
        for o,off in((c,0),(r,.29),(u,-.2),(p,.305)): o.rotation_euler=(0,s*pi/2,0); o.location=(s*(1.5+off),0,-.22); H.append(o)
        H.append(tube([(s*1.53,0,.60),(s*1.66,0,.35),(s*1.72,0,.05)],.06,ch))
    g=group(H); anim(g,loc=lambda f:(0,0,.1*math.sin(f*.4)-.25),rot=lambda f:(.35-.02*(f-408),.18*math.sin(f*.2),-1.5+2.3*eo(404,432,f,2)))
    for i in range(26):   # túnel de aros
        e=mat(f'rg{i}',[(.02,.35,1),(1,.05,.5),(.35,.1,1),GREEN][i%4],.4,anim_e=lambda f,i=i:1.2+11*max(0,1-abs(((f-408)*1.3)%26-i)/3)); r=ring(5.2,.07,e,6 if i%2 else 64); r.rotation_euler=(pi/2,0,i*.12); r.location=(0,-10+i*2.6,0)
    t=text('DISCOVER',mat('T',(.9,.9,.9),.3,emit=2.2),3.7,.35,.03,'Cond'); t.rotation_euler=(pi/2,0,0); anim(t,loc=lambda f:(0,6.2+22*(1-eo(405,413,f)),-1.42),scale=lambda f:(1+.05*beat(f),1.35,1))
    area((-5,-5,4),(0,0,0),3,650,(1,.3,.75)); area((5,-4,-1),(0,0,0),3,650,(.2,.55,1)); area((0,-2,7),(0,0,0),3,400)
    camera(lambda f:(1.2*math.sin((f-408)*.12-1),-8.6+2.4*eo(406,432,f),.3),lambda f:(0,0,-.05),lambda f:33,lambda f:mix(-.5,.08,eo(406,420,f)),fstop=2.2,focus=lambda f:(0,-.6,0))
@shot(432,450,8)
def s4c(a,b):
    reset(a,b,(1,.60,.02),1.); m=[mat('k',(.012,.012,.014),.25,coat=.6),mat('w',(.92,.9,.85),.4),mat('g',GREEN,.3,coat=.5)]
    area((-9,-9,14),(0,0,0),5,3500); meshob('fl',[(-200,-200,-3.2),(200,-200,-3.2),(200,200,-3.2),(-200,200,-3.2)],[(0,1,2,3)],[mat('fl',(1,.50,.005),.6)])
    n=26; pr=[rrect(f'bx{i}',1,1,1,.12,q,.08,4,2) for i,q in enumerate(m)]; R=random.Random(2); T=441
    # la misma rejilla: onda circular -> esfera de bloques
    for i in range(n):
        for j in range(n):
            x,y=(i-n/2+.5)*.56,(j-n/2+.5)*.56; r=math.hypot(x,y); k=i*n+j; z=1-2*(k+.5)/(n*n); ph=k*2.39996; q=math.sqrt(1-z*z); v=Vector((q*math.cos(ph),q*math.sin(ph),z)); o=inst(pr[0 if (i+j)%7 else R.choice((1,2))]); dl=.12*r
            def par(f):
                w=math.sin(r*1.25-(f-432)*.85)*math.exp(-r*.06); h=.25+2.1*(w*.5+.5)**2; e=ss(T-4+dl,T+3+dl,f); rad=3.1+.4*beat(f+3,6,3)
                return e,h,Vector((x,y,h/2-2.2)).lerp(v*rad+Vector((0,0,.6)),e)
            o.rotation_mode='QUATERNION'; qv=v.to_track_quat('Z','Y'); qs=[Quaternion().slerp(qv,par(f)[0]) for f in FR()]; keys(o,'rotation_quaternion',np.array(qs))
            anim(o,loc=lambda f:par(f)[2],scale=lambda f:(.46,.46,mix(par(f)[1],.55+.5*(k%5==0),par(f)[0])))
    for p in pr: bpy.data.objects.remove(p)
    camera(lambda f:(13*math.sin(.5+(f-432)*.05),-13*math.cos(.5+(f-432)*.05),7.5-3.5*eo(436,450,f)),lambda f:(0,0,-.4+1.0*ss(436,444,f)),lambda f:mix(38,31,ss(438,444,f)),lambda f:.15*math.sin((f-432)*.35),fstop=3,focus=lambda f:(2,-3,0))
def vinyl(ci,col=(.01,.01,.012)):
    pf=[(.0,.012),(.34,.012)]+[(.36+k*.0105,.012+(.006 if k%2 else 0)*(k%9!=0)) for k in range(60)]+[(.99,.02),(1,.0),(.99,-.02),(0,-.02)]
    d=lathe(pf,mat('vy',col,.22,.2,coat=.4),96); l=lathe([(.03,.02),(.33,.02),(.335,.01)],mat('lb',(.8,.8,.8),.4,img=f'cover{ci}.png',scale=(.7,.7),eimg=.15),64); return [d,l]
@shot(450,474,6)
def s4d(a,b):
    reset(a,b,(.95,.07,.03),.7); area((0,0,9),(0,0,0),8,1500,(1,.75,.5)); area((0,0,-7),(0,0,0),6,900,(1,.2,.35))
    dome=ball(26,mat('dome',(1,.05,.02),.9,emit=.42),4); cs=covers(); R=random.Random(6); vs=[vinyl(i,c) for i,c in((0,(.01,.01,.012)),(6,(.012,.45,.09)),(9,(.9,.85,.8)))]
    for i in range(46):
        an=i*2*pi/46*3; lv=(1 if i%4<2 else -1)*R.uniform(2.3,5.2); r=R.uniform(4.6,7.8); tx=[R.uniform(-.5,.5) for _ in range(2)]; sp=R.uniform(-.5,.5)
        if i%2: v=R.choice(vs); o=group([inst(q) for q in v]); s=R.uniform(1.0,1.7)
        else: o=inst(cs[R.choice((0,1,2,3,5,6,7,9,10,11))]); s=R.uniform(1.6,2.6)
        w=lambda f:an+(f-450)*.045*(1 if i%3 else 1.5)
        anim(o,loc=lambda f:(r*math.cos(w(f)),r*math.sin(w(f)),lv+.4*math.sin(f*.3+i)),rot=lambda f:(pi/2+tx[0],(f-450)*.2*sp,w(f)-pi/2+tx[1]),scale=lambda f:s*back(446+i*.08,452+i*.08,f))
    for c in cs+[q for v in vs for q in v]: bpy.data.objects.remove(c)
    mt=mat('T',(.95,.95,.95),.3,emit=1.2); G=[text(c,mt,3.4,.22,.03,'Cond') for c in 'SOMETHING']; ws=[o.dimensions.x+.13 for o in G]; ps=[sum(ws[:i])+ws[i]/2-sum(ws)/2 for i in range(9)]
    for i,t in enumerate(G):
        an=lambda f,i=i:pi/2-ps[i]/8.8-(1-back(448,457,f,1.3))*(1.6+.12*i); anim(t,loc=lambda f:(8.8*math.cos(an(f)),8.8*math.sin(an(f))-1.2,-1.5),rot=lambda f:(pi/2,0,an(f)-pi/2),scale=lambda f:(1,1.35,1))
    camera(lambda f:(0,-1.2,0),lambda f:(math.sin(mix(-1.5,0,eo(448,458,f,2.4))+.9*ei(466,475,f,2))*5,math.cos(mix(-1.5,0,eo(448,458,f,2.4))+.9*ei(466,475,f,2))*5-1.2,.15),lambda f:20,lambda f:mix(.5,-.05,eo(448,460,f)),fstop=3.5,focus=lambda f:(0,6,0))
@shot(474,492,8)
def s4e(a,b):
    reset(a,b,(.55,.74,.64),.55); l=bpy.data.lights.new('s','SUN'); l.energy=3.0; l.angle=.03; o=link(bpy.data.objects.new('s',l)); o.rotation_euler=(.75,.25,.6)
    m=[mat('w',(.86,.88,.86),.55),mat('g',GREEN,.35,coat=.4),mat('k',(.02,.025,.022),.3,coat=.5)]; meshob('fl',[(-90,-90,0),(90,-90,0),(90,90,0),(-90,90,0)],[(0,1,2,3)],[mat('fl',(.80,.84,.81),.6)])
    R=random.Random(9); n=20; mm={}
    def bld(k,t):   # torre unitaria con ranuras de planta
        if (k,t) in mm: return mm[k,t]
        v=[];f=[]
        for j in range(9): 
            z0,z1=j/9,(j+.78)/9
            for hs,a0,a1 in((.5,z0,z1),(.44,z1,(j+1)/9)):
                b0=len(v); v+=[(x*hs,y*hs,z) for z in(a0,a1) for x,y in((-1,-1),(1,-1),(1,1),(-1,1))]; f+=[(b0+i,b0+(i+1)%4,b0+4+(i+1)%4,b0+4+i) for i in range(4)]+[(b0+4,b0+5,b0+6,b0+7)]
        o=meshob('tw',v,f,[m[k]]); mm[k,t]=o.data; bpy.data.objects.remove(o); return mm[k,t]
    for i in range(n):
        for j in range(n):
            if i%5==4 or j%5==4: continue
            x,y=(i-n/2+.5)*1.25,(j-n/2+.5)*1.25; k=R.choices((0,1,2),(8,1.6,.8))[0]; H=[R.uniform(.4,1.4)+(R.random()<.45)*R.uniform(1,5.5)*math.exp(-math.hypot(x,y)*.08) for _ in range(6)]; dl=math.hypot(x,y)*.13; o=link(bpy.data.objects.new('tw',bld(k,0))); w=R.uniform(.8,1.05)
            def h(f): q=f-474-dl+6; s=int(max(0,q)//6); u=max(0,q)-s*6; return mix(H[s%6],H[(s+1)%6],back(0,4.5,u,2.4))
            o.location=(x,y,0); anim(o,scale=lambda f:(w,w,max(.1,h(f))),rot=lambda f:(0,0,(pi/2)*ss(486,492,f-dl*.6) if k==1 else 0))
    d=dot(.55,3); anim(d,loc=lambda f:(-7+14*(f-474)/24,-1.5,5.2+2.6*abs(math.sin((f-474)*pi/6))))
    camera(lambda f:(26*math.sin(.6+(f-474)*.03),-26*math.cos(.6+(f-474)*.03),23-7*ss(474,498,f)),lambda f:(0,0,1.2),lambda f:50,lambda f:mix(.12,-.12,(f-474)/24),fstop=0,ortho=lambda f:mix(25,16,eo(474,488,f))-1.0*beat(f,6,4))
# ---------- 5 · MONUMENTO
def wave(i,n,f,s=0): t=i/n*2*pi; return .10+.9*abs(math.sin(3*t+s+.05*f)*math.cos(5*t-.08*f+s)*.75+.4*math.sin(11*t+s*2+.12*f))*(.62+.55*beat(f,12,3))
def monument(lit):
    fl=meshob('fl',[(-300,-300,0),(300,-300,0),(300,300,0),(-300,300,0)],[(0,1,2,3)],[mat('fl',(.008,.012,.01),.12,bump=.25)])
    for q,(R0,n,hh,zc,r,e) in enumerate(((11,84,8.5,7.4,.26,1.9),(16.5,120,13,10,.28,1.2),(24,150,24,14,.36,.7))):
        m=mat(f'mg{q}',GREEN if q!=1 else (.10,.80,.22),.25,.1,coat=.5,anim_e=lambda f,q=q,e=e:e*(.55+1.0*beat(f+q*4,12,3))*lit(f)); b=rrect('b',r*2,1,r*2,r*.6,m,r*.4,4,2)
        for i in range(n):
            an=i/n*2*pi; o=inst(b); o.location=(R0*math.cos(an),R0*math.sin(an),zc); o.rotation_euler=(pi/2,0,an+pi/2); anim(o,scale=lambda f:(1,hh*wave(i,n,f,q*1.3),1))
        bpy.data.objects.remove(b)
    for R0,z,c in((13.5,.15,GREEN),(20,.12,(.5,1,.7)),(13.6,17.5,(.7,1,.85))): r=ring(R0,.06,mat('h',c,.3,anim_e=lambda f:2+8*beat(f,24,3)),160); r.location=(0,0,z)
    h=walkers([(0,0,1,1,3,0)]); 
    dl=bpy.data.lights.new('p','POINT'); dl.energy=900; dl.color=(.4,1,.55); dl.shadow_soft_size=.5; lo=link(bpy.data.objects.new('p',dl)); d=dot(.5,16); lo.parent=d; anim(d,loc=lambda f:(0,0,6.2+.8*math.sin(f*.26)),scale=lambda f:1+.5*beat(f,12,4)); return h
FG5=((.004,.05,.028),.014,.9)
@shot(528,552,8)
def s5a(a,b):
    reset(a,b,(.002,.01,.007),fog=FG5); h=monument(lambda f:1); an=lambda f:-1.9+1.5*eo(526,554,f,1.6)
    camera(lambda f:(7.6*math.cos(an(f)),7.6*math.sin(an(f)),.7+.8*ss(528,552,f)),lambda f:(0,0,4.4-1.2*ss(528,552,f)),lambda f:18,lambda f:mix(-.35,.1,eo(528,546,f)),fstop=2.8,focus=lambda f:(0,0,1.2)); return h
@shot(552,576,8)
def s5b(a,b):
    reset(a,b,(.015,.003,.03),fog=((.05,.008,.09),.012,.9)); h=monument(lambda f:1.5); area((0,0,40),(0,0,0),20,22000,(.6,.15,1)); an=lambda f:.4+2.0*(f-552)/24
    camera(lambda f:(mix(4,13,eo(552,578,f,2))*math.cos(an(f)),mix(4,13,eo(552,578,f,2))*math.sin(an(f)),mix(42,25,ss(552,576,f))),lambda f:(0,0,4),lambda f:22,lambda f:mix(1.0,0,eo(552,572,f)),fstop=0); return h
@shot(576,624,8)
def s5c(a,b):
    lit=lambda f:1-.96*ss(610,622,f); reset(a,b,(.002,.012,.012),fog=((.002,.045,.03),.010,.9)); h=monument(lambda f:.38*lit(f)); mw=mat('T',(.92,.92,.92),.25,anim_e=lambda f:1.1*lit(f)); mg=mat('Tg',GREEN,.25,anim_e=lambda f:2.3*lit(f))
    area((-14,-44,18),(0,-28,8),6,6500,(.85,1,.9),e=lit)
    for s,m,z,t0,x0,sz,sx in(('MORE',mw,12.4,576,-60,6.7,1.12),('THAN',mg,7.0,582,60,6.7,1.14),('MUSIC.',mw,1.6,588,0,6.7,.93)):
        t=text(s,m,sz,.8,.05,'Wide'); t.rotation_euler=(pi/2,0,0); anim(t,loc=lambda f:(x0*(1-back(t0-6,t0+4,f,.9))+(60 if x0<0 else -60)*(x0!=0)*ei(612,624,f,2),-28.0-(24*(1-eo(t0-5,t0+4,f)) if x0==0 else 0)-24*(x0==0)*ei(612,624,f,2),z),scale=lambda f:(sx,1,1))
    camera(lambda f:(58*math.sin(mix(-.55,.07,eo(572,612,f,2))),-61*math.cos(mix(-.55,.07,eo(572,612,f,2)))+2*ss(590,624,f),mix(3,8.5,eo(576,604,f))),lambda f:(0,-24,9.4),lambda f:31,lambda f:mix(.2,0,eo(576,592,f)),fstop=0,shake=.12); return h
# ---------- 6 · CIERRE
@shot(624,720,10)
def s6(a,b):
    reset(a,b,(0,0,0),transparent=True); disc,arcs,m=logo(1.55,.10); g=group([disc]+arcs)
    anim(g,loc=lambda f:(0,9*(1-eo(626,640,f,3)),0),rot=lambda f:(0,0,4*pi*(1-eo(626,636,f,2.6))-.42*ss(647,653,f)*(1-ss(653,672,f))),scale=lambda f:(.0001 if f<627 else eo(626,636,f))*(1+.022*beat(f,24,4)*(f>=660)))
    for i,o in enumerate(arcs):          # cada arco encaja con una nota: 638, 642, 646
        T=638+4*i; anim(o,loc=lambda f:(0,-6.5*(1-ei(T-4,T,f,1.6)) if f<T else -.10*math.exp(-(f-T)*.5)*abs(math.sin((f-T)*1.3)),0),scale=lambda f:.0001 if f<T-4 else 1)
    d=dot(.15,9); T=652                  # el punto de luz cae detrás del disco y lo enciende por el borde
    anim(d,loc=lambda f:(2.6*(1-ei(638,T,f,2)),1.2,4.2*(1-ei(638,T,f,2))),scale=lambda f:.0001 if f<638 or f>T+1 else 1)
    area((0,2.2,0),(0,-6,0),4.2,900,(.05,1,.3),4.2,e=lambda f:0 if f<T-1 else .25+1.5*math.exp(-(f-T)*.12))
    area((-6,3,4),(0,0,0),2,1300,(.2,1,.4),6); area((6,3,-1),(0,0,0),2,1000,(.1,1,.4),6); soft(area((-3,-8,6),(0,0,0),4,1200)); soft(area((4,-8,-3),(0,0,0),3,350)); o=area((0,-5,1),(0,0,0),.5,260,WH,6); anim(o,loc=lambda f:(-13+26*ss(656,712,f),-5,1.5))
    camera(lambda f:(0,-14.5-2.5*ss(652,664,f)+1.0*ss(664,720,f),-1.35*ss(652,664,f)),lambda f:(0,0,-1.35*ss(652,664,f)),lambda f:44,lambda f:0,fstop=5,focus=lambda f:(0,-.2,0))

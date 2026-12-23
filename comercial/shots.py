"""Todas las tomas. Cada función recibe (f0,f1), construye la escena y anima. 120 BPM = 12 cuadros por golpe."""
from lib import *
import lib
R=np.random.RandomState
P=lambda x,y,z:Vector((.1*x,-.1*z,.1*y))     # cm locales del mando -> mundo (mando mirando a -Y)
up=(pi/2,0,0)

def studio(k=1.,f0=0,f1=1,sweep=None,floor=False):
    """luz de producto: contraluz azul, tira blanca lateral y barrido animado"""
    softbox((-3.4,-1.6,2.6),(0,0,0),1.1,4.5,(.12,.34,1),13*k); softbox((3.4,-1.8,2.6),(0,0,.1),.8,4,(1,1,1),9*k)
    softbox((0,3.4,3.6),(0,0,0),5,1.2,(.08,.26,1.),18*k); softbox((0,-4.2,4.4),(0,0,0),4.5,1.4,(.75,.86,1),3.2*k)
    if sweep:
        e=empty(); softbox((0,-3.,1.6),(0,0,0),.35,5,(.8,.9,1),16*k,e); bake(e,'rotation_euler',lambda f:(0,0,sweep(f)),f0,f1)

# ---------------- ESCENA 1 ----------------
def s1a(f0,f1):
    m,k=textmat('t',est=5,dissolve=True); t=text('EL\nMUNDO...',m,1.,line=.8); s=3.65/t['h']; t.scale=(s,)*3; t.rotation_euler=up
    bake(t,'location',lambda f:(0,lerp(-15,0,eout((f-8)/6,3)) if f>=8 else -40,0),f0,f1); w=t['w']/2
    bakeinput(k,lambda f:lerp(-w-1.6,w+1.6,ss(31,47,f)),f0,f1)
    ln=lathe('l',rprof(.018,-9,9,.01),emis('l',(.1,.35,1.),160),24); ln.rotation_euler=(0,pi/2,0); bake(ln,'location',lambda f:(lerp(-26,26,(f-1)/8),-1.5,-.02),f0,f1)
    studio(1.6); e=light('POINT',(0,-2,0),(0,0,0),1500,(.1,.35,1.),.3); bake(e,'location',lambda f:(lerp(-17,17,(f-1)/8),-1.7,.2),f0,f1)
    Cam(f0,f1,lambda f:(lerp(-.5,.35,f/47),lerp(-11.4,-9.2,f/47)-3*exp(-max(f-13,0)/3)*(f>=13)*.12,lerp(-.35,.1,f/47)),(0,0,0),30,roll=lambda f:lerp(-2.5,1.5,f/47),shake=lambda f:.3+3.5*exp(-max(f-12,0)/3.5)*(f>=12))
def s1b(f0,f1):
    m,k=textmat('t',est=5,dissolve=True); t=text('...ESTÁ\nEN TUS\nMANOS.',m,1.,line=.8); s=4.75/t['h']; t.scale=(s,)*3; t.rotation_euler=up; w=t['w']/2
    bake(t,'location',lambda f:(0,lerp(-13,0,eout((f-47)/6,3)),0),f0,f1); bakeinput(k,lambda f:lerp(-w-1.6,w+1.6,ss(69,86,f)),f0,f1)
    p=pulso(); bake(p,'rotation_euler',lambda f:(pi/2-.35+.2*ss(70,95,f),.18*sin(f*.05),lerp(-.9,.12,eout((f-60)/35,2))),f0,f1)
    p.location=(0,24,0); r=empty(); r.location=(0,24,0)
    for a in ((-3.4,-1.6,2.6,1.1,4.5,(.12,.34,1),13),(3.4,-1.8,2.6,.8,4,(1,1,1),9),(0,3.4,3.6,5,1.2,(.08,.26,1.),20),(0,-3.4,4.4,4.5,1.4,(.75,.86,1),3.5)):
        softbox(a[:3],(0,0,0),a[3],a[4],a[5],a[6],r)
    softbox((-6,-5,3),(0,0,0),2,6,(.12,.34,1),12); softbox((6,-4,2),(0,0,0),1,6,(1,1,1),8)
    Cam(f0,f1,lambda f:(lerp(.25,-.15,ss(48,80,f)),keys(f,[(48,-9.6),(74,-8.4)],lambda t:t) if f<74 else lerp(-8.4,20.9,eio((f-74)/21,2.6)),lerp(.1,.25,ss(74,95,f))),lambda f:(0,24,0),30,roll=lambda f:lerp(1.5,-1.5,ss(48,74,f))+7*ss(76,94,f),shake=lambda f:.3+3.5*exp(-max(f-51,0)/3.5)*(f>=51)+ss(74,90,f)*.8)

# ---------------- ESCENA 2 ----------------
def pad_up(): lib.STICKS.clear(); p=pulso(); p.rotation_euler=up; return p
def s2a(f0,f1):
    p=pulso(); bake(p,'rotation_euler',lambda f:(pi/2-.15,.35*(1-eout((f-f0)/22,2)),-tau*1.5*(1-eout((f-f0)/24,1.9))+.15),f0,f1); studio(1.3,f0,f1,lambda f:(f-f0)*.12-1.2)
    Cam(f0,f1,lambda f:(lerp(-.7,.3,(f-f0)/24),-3.35+.25*(f-f0)/24,lerp(.9,-.1,eout((f-f0)/24,2))),(0,0,-.1),42,roll=lambda f:lerp(-9,0,eout((f-f0)/22)),focus=(0,-.1,0),fstop=1.2,shake=.4)
def macro(tgt,a,b,lens,k=.62,fs=.22,sweep=(-1.6,1.4),stick=False,fo=None):
    def go(f0,f1):
        pad_up(); T=P(*tgt); n=f1-f0; studio(k,f0,f1,lambda f:lerp(*sweep,(f-f0)/n))
        if stick:
            for s in lib.STICKS: bake(s,'rotation_euler',lambda f:(.36*sin((f-f0)*.55),.36*cos((f-f0)*.55),0),f0,f1)
        fs_=fs*3.2
        Cam(f0,f1,lambda f:P(*[lerp(x,y,eio((f-f0)/n,1.6)) for x,y in zip(a,b)]),T,lens,roll=lambda f:lerp(-7,5,(f-f0)/n),focus=P(*(fo or tgt)),fstop=fs_,shake=.12)
    return go
s2b=macro((7.0,-1.3,1.),(3.2,-7.5,7.5),(5.6,-6.2,6.2),70,fo=(7.0,-1.6,1.2),fs=.3)
s2c=macro((4.66,1.7,1.7),(9.8,-1.6,7.6),(6.4,-3.4,5.9),62,stick=True,fo=(4.7,1.2,2.),fs=.3)
s2d=macro((5.2,3.2,-.9),(-3.,12.5,-8.5),(3.5,13.5,-5.5),50,sweep=(2.2,4.2),k=1.9,fs=.4)
s2e=macro((0,.7,1.4),(-6.4,-5.4,5.),(-1.2,-6.6,6.2),55,fs=.3)
def s2f(f0,f1):
    p=pulso(); bake(p,'rotation_euler',lambda f:(pi/2-.28,0,lerp(-.55,.3,eout((f-f0)/24,2))),f0,f1); bake(p,'location',lambda f:(0,0,-.12+.02*sin(f*.2)),f0,f1)
    studio(1.3,f0,f1,lambda f:lerp(-1.5,1.5,(f-f0)/24)); m=textmat('t',est=5); t=text('SIÉNTELO.',m); fitw(t,6.7); t.rotation_euler=up
    bake(t,'location',lambda f:(0,lerp(-6,2.2,eout((f-f0+1)/6)),lerp(.4,.42,0)),f0,f1)
    Cam(f0,f1,lambda f:(lerp(1.5,-.55,eout((f-f0)/24,1.6)),-4.3+lerp(0,.35,(f-f0)/24)+(ein((f-186)/6)*2.4 if f>186 else 0),lerp(-.4,.1,(f-f0)/24)),(0,.6,.12),34,focus=(0,0,0),fstop=1.6,shake=lambda f:.2+2.5*exp(-max(f-f0-3,0)/3)*(f>=f0+3))

# ---------------- ESCENA 3: mundos ----------------
def city(f0,f1):
    bpy.context.scene.render.motion_blur_shutter=.28
    fog=((.014,.07,.22),.024,0.,.035); r=R(4); V=[[],[],[]];F=[[],[],[]]
    def bx(q,x,y,z,a,b,h):
        n=len(V[q]); V[q]+=[(x+sx*a,y+sy*b,z+sz*h) for sz in (0,1) for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1))]; F[q]+=[tuple(n+i for i in w) for w in ((0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7))]
    for iy in range(-3,44):
        for ix in range(-9,10):
            if abs(ix)<1: continue
            x=ix*5.4+np.sign(ix)*1.6+r.uniform(-.3,.3); y=iy*5.2+r.uniform(-.4,.4); H=(10+r.gamma(2.2,5.5))*(1+.06*abs(ix)); a,b=r.uniform(1.4,2.3,2); q=r.randint(3); z=0
            for i in range(r.randint(2,5)):
                h=H*(.55 if i==0 else r.uniform(.12,.3)); bx(q,x,y,z,a,b,h); z+=h; bx(2,x,y,z,a*1.03,b*1.03,.12); a*=r.uniform(.6,.9); b*=r.uniform(.6,.9)
            bx(2,x,y,z,.05,.05,r.uniform(1,5))
    for q in range(3):
        g=G('bl%d'%q); s=g.n('SeparateXYZ',{0:g.n('NewGeometry').outputs['Position']}); u=g.math('ADD',s.outputs[0],s.outputs[1]); su,sv=((3.2,4.),(1.1,5.5),(5.5,2.2))[q]
        U=g.math('MULTIPLY',u,su); W=g.math('MULTIPLY',s.outputs[2],sv); c=g.n('CombineXYZ',{0:g.math('FLOOR',U),1:g.math('FLOOR',W)}); wn=g.n('TexWhiteNoise',{0:c}); 
        wx=g.math('LESS_THAN',g.math('ABSOLUTE',g.math('SUBTRACT',g.math('FRACT',U),.5)),.36); wy=g.math('LESS_THAN',g.math('ABSOLUTE',g.math('SUBTRACT',g.math('FRACT',W),.5)),.3)
        big=g.noise(.35,1,vec=g.n('NewGeometry').outputs['Position']); on=g.math('GREATER_THAN',g.math('ADD',wn.outputs[0],g.math('MULTIPLY',big,.55)),1.05)
        nz=g.math('LESS_THAN',g.math('ABSOLUTE',g.n('SeparateXYZ',{0:g.n('NewGeometry').outputs['Normal']}).outputs[2]),.5)
        e=g.math('MULTIPLY',g.math('MULTIPLY',g.math('MULTIPLY',wx,wy),on),nz); col=g.ramp(g.n('SeparateColor',{0:wn.outputs[1]}).outputs[0],[(0,(.06,.24,1)),(.5,(.3,.6,1)),(.86,(1.,.7,.38)),(.96,(1.,.3,.06))],'CONSTANT')
        m=g.done(g.pbr((.02,.026,.038),.22,.5,emit=col,est=g.math('MULTIPLY',e,3.2)),fog); mesh('b%d'%q,V[q],F[q],m,False)
    g=G('road'); tc=g.n('NewGeometry').outputs['Position']; g.done(g.pbr((.008,.01,.015),g.ramp(g.noise(.7,4,vec=tc),[(.4,.03),(.62,.28)]),0,normal=g.bump(g.noise(9,2,vec=tc),.05,.02)),fog); mesh('road',[(-60,-20,0),(60,-20,0),(60,260,0),(-60,260,0)],[(0,1,2,3)],g.m)
    cols=[(.05,.3,1.),(.3,.65,1.),EMBER,(.05,.3,1.)]; mats=[emis('n%d'%i,c,16,fog) for i,c in enumerate(cols)]
    for i in range(90):                                     # rótulos y filos de neón
        sx=r.choice((-1,1)); y=r.uniform(-5,150); z=r.uniform(1.5,17); box((.08,r.uniform(.1,.25),r.uniform(1.5,6)),mats[r.randint(4)],(sx*r.uniform(4.3,4.7),y,z))
    g=G('holo'); uv=g.n('SeparateXYZ',{0:g.n('TexCoord').outputs['Generated']}); ln=g.math('FRACT',g.math('MULTIPLY',uv.outputs[2],46.)); im=g.noise(2.6,3,vec=g.n('TexCoord').outputs['Generated'])
    g.done(g.n('Emission',{0:g.ramp(im,[(.35,(.005,.03,.2)),(.5,(.04,.3,1.)),(.6,(.6,.85,1.)),(.68,(1.,.32,.06))]),1:g.math('ADD',1.2,g.math('MULTIPLY',ln,3.5))}).outputs[0],fog)
    for sx,y,z,h in ((1,16,8.5,7),(-1,30,10,8),(1,52,9,9),(-1,70,12,9)): box((.12,4.2,h),g.m,(sx*4.6,y,z))
    for y in (24,47,83): box((11,.5,.45),mats[1] if y==47 else simple('br%d'%y,(.02,.03,.05),.3,.6,fog),(0,y,r.uniform(9,13)))
    e=empty(); e.location=(0,112,19); torus(13,.42,emis('mega',(.12,.4,1.),24,fog),e,200).rotation_euler=up; torus(13.7,.7,simple('mg',(.03,.04,.06),.3,.8,fog),e,200).rotation_euler=up
    wh=emis('fw',(.7,.85,1.),60,fog); rd=emis('fr',(1.,.16,.03),50,fog); bo=simple('fb',(.02,.03,.05),.2,.8,fog)
    for i in range(110):
        d=1 if i%2 else -1; x=d*r.uniform(.6,3.6); z=r.choice((2.2,4.4,7.,10.2))+r.uniform(-.4,.4); y0=r.uniform(-20,150); v=d*r.uniform(.5,.95); e=empty(); box((.2,.5,.1),bo,parent=e); box((.17,.05,.04),wh,(0,.26*(-1 if d<0 else 1),0),parent=e); box((.17,.05,.03),rd,(0,-.26*(-1 if d<0 else 1),.01),parent=e)
        for f in (f0-1,f1+1): e.location=(x,y0+v*(f-f0),z); e.keyframe_insert('location',frame=f)
    Cam(f0,f1,lambda f:(1.8*sin((f-f0)*.13),lerp(-14,20,ein((f-f0)/36,1.25)),keys(f,[(f0,21),(f0+20,5.2),(f1,6.8)])),lambda f:(1.8*sin((f-f0+9)*.13)*.7,lerp(-14,20,ein((f-f0)/36,1.25))+12,keys(f,[(f0,11),(f0+18,5.5),(f1,11)])),19,roll=lambda f:24*cos((f-f0)*.13+.5),shake=.5)
    w=bpy.context.scene.world.node_tree.nodes['Background']; w.inputs[0].default_value=(.010,.05,.17,1)
    light('SUN',(0,0,50),(20,40,0),1.6,(.2,.45,1.),.2)

def vnoise(n,m,c,rs):
    from scipy.ndimage import map_coordinates
    g=rs.rand(c+3,int(c*m/n)+4); a=np.linspace(0,c,n)[:,None]+1; b=np.linspace(0,c*m/n,m)[None]+1; return map_coordinates(g,np.broadcast_arrays(a,b),order=3,mode='nearest')
def terrain(nx,ny,seed,oct=8,base=4,ridge=True):
    r=R(seed); h=np.zeros((nx,ny)); a=1.; w=np.ones_like(h)
    for i in range(oct):
        v=vnoise(nx,ny,base*2**i,r); 
        if ridge: v=(1-abs(2*v-1))**2*w; w=np.clip(v*1.7,0,1)
        h+=a*v; a*=.48
    return h/1.6
def grid(h,x0,x1,y0,y1,mat):
    nx,ny=h.shape; X,Y=np.meshgrid(np.linspace(x0,x1,nx),np.linspace(y0,y1,ny),indexing='ij'); i=np.arange(nx*ny).reshape(nx,ny); f=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4); return mesh('terr',np.stack([X,Y,h],-1).reshape(-1,3),f,mat)
def hdri(name,rot,st,fogc=None,k=0,tint=None):
    t=bpy.context.scene.world.node_tree; n=t.nodes; bg=n['Background']; e=n.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(f'{A}/hdri/{name}.hdr'); mp=n.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value=(0,0,rot); tc=n.new('ShaderNodeTexCoord'); L=t.links.new
    L(tc.outputs['Generated'],mp.inputs[0]); L(mp.outputs[0],e.inputs[0]); src=e.outputs[0]
    if tint: x=n.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; L(src,x.inputs[6]); x.inputs[7].default_value=(*tint,1); src=x.outputs[2]
    if fogc:   # bruma en el horizonte
        s=n.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'],s.inputs[0]); m=n.new('ShaderNodeMath'); m.operation='MULTIPLY'; L(s.outputs[2],m.inputs[0]); m.inputs[1].default_value=-k; q=n.new('ShaderNodeMath'); q.operation='EXPONENT'; L(m.outputs[0],q.inputs[0]); q.use_clamp=True
        x=n.new('ShaderNodeMix'); x.data_type='RGBA'; L(q.outputs[0],x.inputs[0]); L(src,x.inputs[6]); x.inputs[7].default_value=(*[c/st for c in fogc],1); src=x.outputs[2]
    L(src,bg.inputs[0]); bg.inputs[1].default_value=st
def flap(o,amp,per,ph,f0,f1):
    me=o.data; v=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',v); v=v.reshape(-1,3); o.shape_key_add(name='b')
    for nm,sg in (('u',1),('d',-1)):
        ax=abs(v[:,0]); a=sg*amp*np.clip(ax-1,0,None)/8.6; q=v.copy(); L=np.clip(ax-1,0,None); q[:,2]+=np.sin(a)*L; q[:,0]=np.sign(v[:,0])*(ax-L+np.cos(a)*L); q[:,2]+=sg*.35*np.sin(v[:,1]*.22+1)*np.clip(-v[:,1]/8,0,3)
        k=o.shape_key_add(name=nm); k.data.foreach_set('co',q.ravel()); bake(k,'value',lambda f:max(0,sg*sin(tau*(f-f0)/per+ph)),f0,f1)
def fantasy(f0,f1):
    fc=(.30,.36,.52); fog=(fc,.0042,0.,.018); hdri('belfast_sunset_puresky',radians(200),1.15,fc,9)
    n,m=620,900; X=np.linspace(-150,150,n)[:,None]; Y=np.linspace(-20,420,m)[None]; r=R(3)
    c=14*np.sin(Y*.02)*np.clip(Y/200,0,1); d=np.abs(X-c); h=terrain(n,m,11,8,5)
    prof=np.clip((d-20-6*vnoise(n,m,14,r))/75,0,1); H=h*105*prof**.8+2*prof
    H+=np.clip((Y-260)/110,0,1)**1.3*h*120                                                   # macizo del fondo
    mesa=(1/(1+np.exp(-(d-27-5*vnoise(n,m,22,r))*1.6)))*(.5+.5*np.tanh((vnoise(n,m,9,r)-.42)*9)); H=np.maximum(H,mesa*(24+10*vnoise(n,m,30,r))); H-=2.2*(1-np.clip((d-15)/9,0,1))
    H+=vnoise(n,m,120,r)*1.1*np.clip(d/40,0,1)
    g=G('rock'); pos=g.n('NewGeometry').outputs['Position']; mp=g.n('Mapping',{0:pos,'Scale':(.045,)*3}).outputs[0]; nz=g.n('SeparateXYZ',{0:g.n('NewGeometry').outputs['Normal']}).outputs[2]; pz=g.n('SeparateXYZ',{0:pos}).outputs[2]
    ro=g.mix(.35,g.img('rock_face_03_d',mp,box=True),(.10,.12,.16)); gr=g.mix(.45,g.img('aerial_grass_rock_d',mp,box=True),(.045,.085,.03)); nn=g.noise(.08,5,vec=pos)
    col=g.mix(g.ramp(g.math('ADD',nz,g.math('MULTIPLY',g.math('SUBTRACT',nn,.5),.5)),[(.62,0),(.78,1)]),ro,gr); sn=g.math('MULTIPLY',g.ramp(nz,[(.45,0),(.62,1)]),g.ramp(g.math('DIVIDE',g.math('ADD',pz,g.math('MULTIPLY',nn,26.)),110.),[(.55,0),(.68,1)])); col=g.mix(sn,col,(.75,.82,.95))
    g.done(g.pbr(col,.9,normal=g.bump(g.img('rock_face_03_h',mp,True,True),.9,1.6)),fog); grid(H,-150,150,-20,420,g.m)
    g=G('water'); pos=g.n('NewGeometry').outputs['Position']; g.done(g.pbr((.006,.03,.045),.05,0,normal=g.bump(g.noise(.9,4,vec=g.n('Mapping',{0:pos,'Scale':(1,.35,1)}).outputs[0]),.22,.35),spec=.7),fog); mesh('w',[(-150,-20,0),(150,-20,0),(150,420,0),(-150,420,0)],[(0,1,2,3)],g.m)
    # cascadas: se busca el borde de la meseta a cada lado
    ys=np.linspace(-20,420,m); xs=np.linspace(-150,150,n); g=G('fall'); uv=g.n('TexCoord').outputs['Object']; mp=g.n('Mapping',{0:uv,'Scale':(1.6,1.6,.07)}); bakeinput(mp.inputs['Location'],lambda f:(0,0,(f-f0)*.075),f0,f1)
    al=g.ramp(g.noise(1.5,5,.65,vec=mp.outputs[0]),[(.3,.35),(.55,1)]); g.done(g.mixs(al,g.n('BsdfTransparent').outputs[0],g.pbr((.85,.92,1.),.5,emit=(.7,.85,1.),est=.55)),fog)
    mi=G('mist'); t=mi.n('TexCoord').outputs['Object']; rr=mi.n('VectorMath',{0:t},operation='LENGTH').outputs['Value']; a=mi.math('MULTIPLY',mi.ramp(rr,[(.0,.55),(.5,0)]),mi.noise(3.,4,vec=t)); mi.done(mi.mixs(a,mi.n('BsdfTransparent').outputs[0],mi.n('Emission',{0:(.62,.74,.95),1:1.}).outputs[0]))
    for sx,y,w in ((-1,70,7),(1,96,9),(-1,128,12),(1,165,14),(-1,205,14),(1,235,16),(1,58,4)):
        j=int((y+20)/440*(m-1)); cx=int(np.argmin(abs(xs-c[0,j]))); rng=range(cx,n) if sx>0 else range(cx,0,-1); top=None
        for i in rng:
            if H[i,j]>15: top=i; break
        if top is None: continue
        xt=xs[top]+sx*1.5; zt=H[min(max(top+2*sx,0),n-1),j]; pr=[(xt+sx*3,zt+.4),(xt,zt+.3),(xt-sx*1.6,zt-1.2),(xt-sx*2.8,zt*.6),(xt-sx*3.6,zt*.25),(xt-sx*4,-.5)]
        v=[(px,y+q*w/2+(.5*sin(q*5+pz)),pz) for px,pz in pr for q in np.linspace(-1,1,9)]; f=[(a*9+b,a*9+b+1,a*9+b+10,a*9+b+9) for a in range(5) for b in range(8)]; mesh('fall',v,f,g.m)
        for q in range(5):
            bpy.ops.mesh.primitive_plane_add(size=1,location=(xt-sx*(5+q),y+(q-2)*w*.22,1.5+q%3)); o=bpy.context.object; o.scale=(17,13,1); o.rotation_euler=(pi/2,0,0); o.data.materials.append(mi.m)
    cr=G('crea'); t=cr.n('TexCoord').outputs['Object']; z=cr.n('SeparateXYZ',{0:cr.n('TexCoord').outputs['Normal']}).outputs[2]; vo=cr.n('TexVoronoi',{'Scale':1.6,'Vector':t}).outputs[0]
    cr.done(cr.pbr(cr.mix(cr.ramp(z,[(.35,0),(.65,1)]),(.42,.5,.62),(.025,.05,.10)),.38,emit=(.08,.45,1.),est=cr.math('MULTIPLY',cr.math('LESS_THAN',vo,.13),7.),normal=cr.bump(cr.noise(5,5,vec=t),.35,.1)),fog)
    for i,(x,y,z,s,v,hd,per) in enumerate(((-15,17,14.,1.25,.62,-.38,44),(26,95,34,2.,.5,.35,60),(-34,150,52,2.6,.5,-.2,70),(12,190,62,1.8,.4,.1,52))):
        o=sdfmesh('levi',cr.m); flap(o,.75,per,i*1.4+.6,f0,f1); o.scale=(s,)*3
        bake(o,'location',lambda f,x=x,y=y,z=z,v=v,hd=hd:(x-sin(hd)*v*(f-f0),y+cos(hd)*v*(f-f0),z+.04*(f-f0)),f0,f1); o.rotation_euler=(.06,-.12*np.sign(x),hd)
    m=textmat('t',est=7,fog=(fc,.0018,0,0),fst=1.6); t=text('EXPLORA.',m); fitw(t,50); t.rotation_euler=up; bake(t,'location',lambda f:(0,62,lerp(-9,6.4,eout((f-f0+1)/7))),f0,f1)
    light('SUN',(60,200,60),(0,0,0),3.6,(1.,.72,.45),.02); light('SUN',(-50,-100,60),(0,0,0),.5,(.5,.7,1.),.3)
    Cam(f0,f1,lambda f:(lerp(4,-2,(f-f0)/36),lerp(-4,20,eio((f-f0)/36,1.3)),lerp(1.3,8.5,ss(f0+2,f1,f))),lambda f:(0,70,lerp(13,11,ss(f0,f1,f))),23,roll=lambda f:lerp(-5,3,(f-f0)/36),shake=.4)

def stars(st=1.,neb=(.012,.05,.2)):
    t=bpy.context.scene.world.node_tree; n=t.nodes; L=t.links.new; tc=n.new('ShaderNodeTexCoord'); add=None; bg=n['Background']
    v=n.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value=140; L(tc.outputs['Generated'],v.inputs[0]); m=n.new('ShaderNodeValToRGB'); m.color_ramp.elements[0].color=(9*st,11*st,14*st,1); m.color_ramp.elements[1].color=(0,0,0,1); m.color_ramp.elements[1].position=.055; L(v.outputs[0],m.inputs[0])
    q=n.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value=1.7; q.inputs['Detail'].default_value=9; q.inputs['Distortion'].default_value=.9; L(tc.outputs['Generated'],q.inputs['Vector']); r=n.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].position=.44; e[0].color=(0,0,.002,1); e[1].position=.62; e[1].color=(*neb,1); x=e.new(.76); x.color=(.4,.13,.05,1); L(q.outputs[0],r.inputs[0])
    a=n.new('ShaderNodeMix'); a.data_type='RGBA'; a.blend_type='ADD'; a.inputs[0].default_value=1; L(m.outputs[0],a.inputs[6]); L(r.outputs[0],a.inputs[7]); L(a.outputs[2],bg.inputs[0])
def sphere(R_,mat,loc=(0,0,0),seg=128,parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=seg//2,radius=R_,location=loc); o=bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(mat); o.parent=parent; o.select_set(False); return o
def ship(seed,L,mat,eng,win):
    """nave propia: quilla escalonada con greebles y motores"""
    r=R(seed); e=empty()
    for i in range(9): t=i/8; box((lerp(.34,.05,t)*L*.5,L/8,lerp(.12,.04,t)*L*.6),mat,(0,(t-.5)*L,0),.01*L,e,2)
    for sx in (-1,1): box((.05*L,.5*L,.03*L),mat,(sx*.16*L,-.2*L,0),.006*L,e,2); box((.015*L,.2*L,.16*L),mat,(sx*.185*L,-.36*L,.03*L),.004*L,e,2); sphere(.017*L,eng,(sx*.16*L,-.46*L,0),24,e); box((.045*L,.02*L,.024*L),eng,(sx*.05*L,-.565*L,0),0,e)
    gr=[[],[]]
    for i in range(170):
        y=r.uniform(-.5,.35); w=lerp(.34,.05,y+.5)*.25; gr[int(r.rand()<.16)].append((r.uniform(.006,.035,3)*L,(r.uniform(-w,w)*L,y*L,r.choice((-1,1))*lerp(.036,.014,y+.5)*L)))
    boxes(gr[0],mat,e); boxes(gr[1],win,e)
    return e
def space(f0,f1):
    stars(); hull=simple('hull',(.24,.27,.32),.38,.7,bump=.2,bs=3); eng=emis('en',(.12,.42,1.),70); win=emis('wi',(1.,.62,.3),7)
    g=G('planet'); t=g.n('TexCoord').outputs['Object']; mp=g.n('Mapping',{0:t,'Scale':(.004,.004,.013)}); n1=g.noise(1.6,10,.62,vec=mp.outputs[0],Distortion=0) if 0 else g.noise(1.6,10,.62,vec=mp.outputs[0]); col=g.ramp(n1,[(.3,(.01,.035,.12)),(.47,(.03,.13,.34)),(.55,(.30,.36,.42)),(.62,(.10,.17,.28)),(.75,(.75,.8,.88))])
    g.done(g.pbr(col,.6,normal=g.bump(n1,.6,9.))); pl=sphere(260,g.m,(-150,760,-90),256); pl.rotation_euler=(.4,.35,0)
    at=G('atm'); lw=at.n('LayerWeight',{0:.5}).outputs[1]; a=at.ramp(lw,[(.0,0.),(.55,.02),(.86,.75),(1.,0.)]); sd=at.n('SeparateXYZ',{0:at.n('NewGeometry').outputs['Normal']}); lit=at.math('ADD',at.math('MULTIPLY',sd.outputs[0],.75),at.math('MULTIPLY',sd.outputs[2],.55),cl=True); at.done(at.n('AddShader',{0:at.n('BsdfTransparent'),1:at.n('Emission',{0:(.08,.33,1.),1:at.math('MULTIPLY',at.math('MULTIPLY',a,lit),6.)})}).outputs[0]); sphere(268,at.m,(-150,760,-90),256)
    rg=G('rings'); t=rg.n('TexCoord').outputs['Object']; r_=rg.n('VectorMath',{0:t},operation='LENGTH').outputs['Value']; b=rg.noise(.09,8,.75,vec=rg.n('CombineXYZ',{0:r_}).outputs[0]); rg.done(rg.mixs(rg.ramp(b,[(.4,.02),(.62,.8)]),rg.n('BsdfTransparent').outputs[0],rg.pbr((.5,.58,.7),.8)))
    o=lathe('rg',[(330,0),(560,0)],rg.m,256); o.location=(-150,760,-90); o.rotation_euler=(.33,.30,0)
    sphere(28,simple('moon',(.3,.3,.33),.9,bump=1.,bs=.08),(330,900,150),96)
    big=ship(3,46,hull,eng,win); bake(big,'location',lambda f:(14,92+(f-f0)*.6,9),f0,f1); big.rotation_euler=(0,.12,.25)
    for i,(x,z,v,ph) in enumerate(((-3.2,-1.2,3.1,-13),(2.7,-1.9,3.4,-22),(-.6,2.2,2.9,-30),(5.2,1.6,3.2,-34))):
        s=ship(20+i,3.4,hull,eng,win); bake(s,'location',lambda f,x=x,z=z,v=v,ph=ph:(x+.5*sin(f*.12+x),ph+v*(f-f0)*1.05,z+.3*sin(f*.15+z)),f0,f1); bake(s,'rotation_euler',lambda f,x=x:(0,.5*sin(f*.12+x+1),0),f0,f1)
    r=R(8); ast=simple('ast',(.16,.15,.15),.95,bump=1.,bs=2.5); base=[]
    for i in range(5):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5,radius=1,location=(0,-900,0)); o=bpy.context.object; v=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',v); v=v.reshape(-1,3); 
        d=sum(np.sin(v@r.normal(size=3)*k+r.rand()*6)*.55/k for k in (1.5,2,3,3.7,5,7,9,13,17,23)); v*=(1+.45*d)[:,None]*np.array([1,.8,.7]); o.data.vertices.foreach_set('co',v.ravel()); bpy.ops.object.shade_smooth(); o.data.materials.append(ast); base.append(o.data); o.select_set(False)
    for i in range(150):
        o=link(bpy.data.objects.new('a',base[i%5])); y=r.uniform(4,320); q=r.uniform(9,60)*(.4+y/200); a=r.uniform(0,tau); o.location=(q*cos(a),y,q*sin(a)*.55-2); o.scale=(r.uniform(.12,.8)*(1. if y<60 else 3.),)*3; e0=r.uniform(0,6,3); bake(o,'rotation_euler',lambda f,e0=e0:tuple(e0+f*.02),f0,f1,step=max(1,(f1-f0)//2))
    light('SUN',(300,-60,220),(0,0,0),5.5,(1.,.95,.88),.01); light('SUN',(-200,300,-60),(0,0,0),.7,(.1,.3,1.),.1)
    Cam(f0,f1,lambda f:(lerp(-1.5,1.5,(f-f0)/24),(f-f0)*1.5,lerp(.8,-.2,(f-f0)/24)),lambda f:(lerp(-14,6,(f-f0)/24),110+(f-f0)*1.5,4),24,roll=lambda f:lerp(-22,10,ss(f0,f1,f)),shake=.5)

def wheel(p,x,y,r_,rub,rim,glow,f0,f1,v):
    e=empty(p); e.location=(x,y,.35 if r_<.4 else .37); a=empty(e); a.rotation_euler=(0,pi/2,0); sp=empty(a); lathe('ty',rprof(r_,-.14,.14,.05,r0=r_*.68),rub,64,sp); lathe('rm',[(r_*.7,-.13),(r_*.66,-.11),(r_*.64,.11),(r_*.7,.13)],rim,64,sp)
    for i in range(9): b=box((r_*.66,.035,.03),rim,(r_*.33*cos(i*tau/9),r_*.33*sin(i*tau/9),.1*np.sign(x)),0,sp); b.rotation_euler=(0,0,i*tau/9)
    t=torus(r_*.72,.008,glow,a,64); t.location=(0,0,.142*np.sign(x)); bake(sp,'rotation_euler',lambda f:(0,0,-v*(f-f0)/r_*.35),f0,f1)
def carobj(col,acc,f0,f1,v,met=.6):
    e=empty(); g=G('paint'); t=g.n('TexCoord').outputs['Object']; s=g.n('SeparateXYZ',{0:t}); x,y,z=s.outputs; nz=g.n('SeparateXYZ',{0:g.n('TexCoord').outputs['Normal']}).outputs[2]
    cx=g.math('ADD',g.math('ADD',g.math('POWER',g.math('DIVIDE',x,.60),2.),g.math('POWER',g.math('DIVIDE',g.math('ADD',y,.05),1.18),2.)),0.); glass=g.math('MULTIPLY',g.math('LESS_THAN',cx,1.),g.math('GREATER_THAN',z,.80))
    stripe=g.math('MULTIPLY',g.math('LESS_THAN',g.math('ABSOLUTE',g.math('SUBTRACT',g.math('ABSOLUTE',x),g.math('ADD',.22,g.math('MULTIPLY',y,.05)))),.05),g.math('GREATER_THAN',nz,.3)); low=g.math('LESS_THAN',z,.2)
    c=g.mix(low,g.mix(stripe,col,acc),(.008,.009,.012)); p=g.pbr(c,.22,met,coat=1.,normal=None); g.done(g.mixs(glass,p,g.pbr((.003,.004,.006),.03,0,coat=1.))); sdfmesh('car',g.m,1.,e); sdfmesh('carx',simple('cf',(.01,.011,.014),.25,.3,coat=1.),1.,e)
    wh=emis('hl',(.75,.88,1.),90); re=emis('tl',(1.,.05,.02),60); ac=emis('ac',acc,12); rub=simple('rub',(.012,.012,.013),.7); rim=simple('rim',(.12,.13,.15),.25,1.)
    for sx in (-1,1):                                    # firma luminosa: arco de eclipse
        c=bpy.data.curves.new('h','CURVE'); c.dimensions='3D'; c.bevel_depth=.013; sp=c.splines.new('POLY'); pts=[(sx*(.62+.17*cos(a)),2.33-.10*(cos(a)+1)*.9-.02,.41+.055*sin(a)) for a in np.linspace(-2.6,2.0,20)]; sp.points.add(19)
        for q,u in zip(sp.points,pts): q.co=(*u,1)
        c.materials.append(wh); link(bpy.data.objects.new('h',c),e)
        for y,r_ in ((1.42,.35),(-1.42,.37)): wheel(e,sx*.86,y,r_,rub,rim,ac,f0,f1,v)
    box((1.5,.02,.022),re,(0,-2.395,.55),0,e); return e
def race(f0,f1):
    fog=((.010,.035,.12),.012,0,.06); v=3.3; w=bpy.context.scene.world.node_tree.nodes['Background']; w.inputs[0].default_value=(.003,.010,.038,1); env=empty(); bake(env,'location',lambda f:(0,-v*(f-f0),0),f0,f1)
    g=G('asph'); t=g.n('TexCoord').outputs['Object']; mp=g.n('Mapping',{0:t,'Scale':(.25,)*3}).outputs[0]; s=g.n('SeparateXYZ',{0:t}); wet=g.ramp(g.noise(.25,4,vec=t),[(.42,.05),(.62,.42)])
    ln=g.math('MULTIPLY',g.math('LESS_THAN',g.math('ABSOLUTE',g.math('SUBTRACT',g.math('ABSOLUTE',s.outputs[0]),2.4)),.07),g.math('LESS_THAN',g.math('FRACT',g.math('MULTIPLY',s.outputs[1],.1)),.5)); g.done(g.pbr(g.mix(ln,g.mix(.6,g.img('asphalt_02_d',mp),(.012,.014,.02)),(.7,.75,.8)),wet,normal=g.bump(g.img('asphalt_02_h',mp,True),.25,.02)),fog)
    mesh('rd',[(-9,-250,0),(9,-250,0),(9,260,0),(-9,260,0)],[(0,1,2,3)],g.m,parent=env)
    wall=simple('wl',(.03,.035,.05),.25,.5,fog); bl=emis('bl',(.06,.3,1.),22,fog); wh=emis('wh',(.75,.88,1.),16,fog); em=emis('em',EMBER,22,fog); st=simple('st',(.02,.025,.035),.4,.6,fog)
    for sx in (-1,1):
        box((.4,510,1.1),wall,(sx*8.2,5,.55),0,env); box((.05,510,.09),bl,(sx*7.97,5,.95),0,env); 
        for i in range(64): box((.05,3.,.28),(em if i%4==0 else wh),(sx*7.97,-245+i*8,.45),0,env)
        box((26,510,.5),st,(sx*23,5,8.),0,env).rotation_euler=(0,-sx*.5,0)
        r=R(sx+5)
        cr=[[],[],[]]
        for i in range(700): x=sx*r.uniform(11,22); cr[r.choice(3,p=(.6,.3,.1))].append(((.12,)*3,(x,r.uniform(-250,250),4.6+(abs(x)-11)*.55)))
        for q,mm in zip(cr,(wh,bl,em)): boxes(q,mm,env)
    for y in range(-240,250,33):
        e=empty(env); e.location=(0,y,1.6); a=torus(9.6,.3,st,e,96); a.rotation_euler=up; b=torus(9.25,.075,bl,e,96); b.rotation_euler=up
    cars=[((.62,.68,.78),BLUE,(-.35,0),.35),((.01,.06,.5),(.75,.85,1.),(-3.2,-5.2),.5),((.55,.10,.015),(.9,.9,.95),(2.9,-7.5),.5),((.02,.022,.03),EMBER,(-.2,-13),.6)]
    for i,(c,a,(x,y),me) in enumerate(cars):
        o=carobj(c,a,f0,f1,v,me); bake(o,'location',lambda f,x=x,y=y,i=i:(x+.35*sin((f-f0)*.14+i*2),y+(f-f0)*(.10 if i else .02)*(1+i*.3),.012*sin(f*2.1+i)),f0,f1); bake(o,'rotation_euler',lambda f,i=i:(0,.012*sin(f*.9+i),-.05*cos((f-f0)*.14+i*2)),f0,f1)
        l=light('SPOT',(0,2.4,.5),(0,30,.1),2200,(.75,.88,1.),.1,parent=o); l.data.spot_size=1.1
    m=textmat('t',est=9,fst=1.4); t=text('COMPITE.',m); fitw(t,14.6); t.rotation_euler=(pi/2,0,pi); bake(t,'location',lambda f:(0,lerp(9,-17,eout((f-f0+1)/6)),4.45),f0,f1)
    softbox((0,4,6),(0,0,0),8,3,(.7,.85,1.),5); softbox((-7,3,2.5),(0,0,.5),1,9,(.1,.35,1.),16); softbox((7,2,2.5),(0,0,.5),1,9,(.7,.85,1.),6)
    Cam(f0,f1,lambda f:(lerp(3.3,-2.3,eio((f-f0)/24,1.5)),lerp(5.2,6.3,(f-f0)/24),lerp(.42,.95,(f-f0)/24)),lambda f:(lerp(.3,-.1,(f-f0)/24),-4,lerp(1.55,1.75,(f-f0)/24)),25,roll=lambda f:lerp(8,-5,(f-f0)/24),shake=1.3)

def ruins(f0,f1):
    fc=(.42,.33,.25); fog=(fc,.0062,0.,.022); hdri('drackenstein_quarry_puresky',radians(150),.55,fc,7,(.8,.88,1.1)); r=R(12)
    def st(name,tex,sc,tint=(.5,.42,.33),b=.8,mx=.4):
        g=G(name); p=g.n('NewGeometry').outputs['Position']; mp=g.n('Mapping',{0:p,'Scale':(sc,)*3}).outputs[0]; nz=g.n('SeparateXYZ',{0:g.n('NewGeometry').outputs['Normal']}).outputs[2]; c=g.mix(mx,g.img(tex+'_d',mp,box=True),tint); moss=g.math('MULTIPLY',g.ramp(nz,[(.4,0),(.9,1)]),g.ramp(g.noise(.4,5,vec=p),[(.45,0),(.6,.8)])); c=g.mix(moss,c,(.05,.075,.025)); return g.done(g.pbr(c,.88,normal=g.bump(g.img(tex+'_h',mp,True,True),b,.12)),fog)
    col=st('col','rock_wall_02',.12,(.55,.46,.36)); wal=st('wal','castle_wall_slates',.09); flo=st('flo','monastery_stone_floor',.14,(.35,.3,.25))
    mesh('fl',[(-90,-30,0),(90,-30,0),(90,330,0),(-90,330,0)],[(0,1,2,3)],flo)
    def column(x,y,H,R_,broken):
        n=72; hs=np.linspace(0,H,26); v=[]; tilt=r.uniform(0,tau)
        for k,h in enumerate(hs):
            for i in range(n):
                a=i*tau/n; q=R_*(1-.10*h/38)*(1-.045*abs(cos(a*12))**.6)*(1-.03*(k%5==0)); top=h+(broken*(1.8*cos(a-tilt)+.9*sin(3*a+tilt)+.5*sin(7*a)) if k==25 else 0); v.append((x+q*cos(a),y+q*sin(a),top))
        f=[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for k in range(25) for i in range(n)]; v.append((x,y,H-(.8 if broken else 0))); o=mesh('c',v,f,col); me=mesh('cp',v[-1:]+v[25*n:26*n],[(0,1+i,1+(i+1)%n) for i in range(n)],col,False)
        box((R_*3,R_*3,1.6),col,(x,y,.8),.2); box((R_*2.6,R_*2.6,.9),col,(x,y,2.),.3)
        if not broken: box((R_*2.7,R_*2.7,1.1),col,(x,y,H+.5),.25); box((R_*3.1,R_*3.1,1.2),col,(x,y,H+1.6),.2)
    for i in range(11):
        for sx in (-1,1):
            y=10+i*19; br=r.rand()<.3 and i>0; H=38 if not br else r.uniform(12,30); column(sx*17,y,H,2.7,1. if br else 0); column(sx*31,y+4,38 if r.rand()>.35 else r.uniform(10,25),2.7,1.)
            if not br and r.rand()>.25: box((5,19.2,3.4),wal,(sx*17,y+9.5,41.8),.25)
    for i in range(170):
        s=r.uniform(.3,2.6)*r.uniform(.4,1); o=box((s*r.uniform(.7,1.8),s,s*r.uniform(.6,1)),col,(r.choice((-1,1))*r.uniform(8,26),r.uniform(0,210),s*.25),.08*s); o.rotation_euler=tuple(r.uniform(-.5,.5,3)+np.array((0,0,r.uniform(0,3))))
    for i in range(12): box((46-i*1.6,3.,.7),flo,(0,182+i*2.6,.35+i*.7),.08)
    p=empty(); p.location=(0,226,30); a=lathe('pt',[(16,-2.4),(16.6,-3),(21,-3),(22,-2),(22,2),(21,3),(16.6,3),(16,2.4)],wal,140,p,True); a.rotation_euler=up; b=torus(15.9,.35,emis('pg',(.08,.35,1.),40,fog),p,140); b.rotation_euler=up
    for i in range(24): q=box((1.,1.2,3.6),col,(24*cos(i*tau/24),0,24*sin(i*tau/24)),.15,p); q.rotation_euler=(0,-i*tau/24+pi/2,0)
    g=G('en'); t=g.n('TexCoord').outputs['Object']; rr=g.n('VectorMath',{0:t},operation='LENGTH').outputs['Value']; nz=g.noise(.16,6,.6,vec=t); g.done(g.n('Emission',{0:g.ramp(g.math('ADD',nz,g.math('MULTIPLY',rr,.016)),[(.42,(.004,.02,.10)),(.6,(.03,.22,1.)),(.8,(.55,.8,1.))]),1:3.}).outputs[0],fog); o=lathe('ds',[(0,0),(16,0)],g.m,100,p); o.rotation_euler=up
    dark=simple('ex',(.012,.012,.016),.8,fog=fog); ex=empty(); bake(ex,'location',lambda f:(0,37+(f-f0)*.07,0),f0,f1)       # exploradora con capa y farol
    lathe('cape',[(.0,1.72),(.14,1.66),(.24,1.5),(.3,1.1),(.42,.5),(.55,.12)],dark,24,ex); sphere(.135,dark,(0,0,1.8),24,ex); lathe('hood',[(.0,2.02),(.13,1.95),(.17,1.8),(.15,1.62)],dark,24,ex)
    b=lathe('stf',rprof(.025,0,2.5,.01),dark,12,ex); b.location=(.5,0,0); sphere(.11,emis('lan',EMBER,300),(.5,0,2.55),24,ex); light('POINT',(.5,-.3,2.5),(0,0,0),900,(1.,.5,.2),.15,parent=ex); ex.scale=(1.6,)*3
    sh=G('shaft'); uv=sh.n('SeparateXYZ',{0:sh.n('TexCoord').outputs['UV']}); e=sh.math('MULTIPLY',sh.math('SINE',sh.math('MULTIPLY',uv.outputs[0],pi)),sh.math('SINE',sh.math('MULTIPLY',uv.outputs[1],pi))); sh.done(sh.n('AddShader',{0:sh.n('BsdfTransparent'),1:sh.n('Emission',{0:(1.,.72,.42),1:sh.math('MULTIPLY',e,.13)})}).outputs[0])
    for i in range(9): bpy.ops.mesh.primitive_plane_add(size=1,location=(-4+r.uniform(-9,9),26+i*17,20)); o=bpy.context.object; o.scale=(6+r.uniform(0,6),64,1); o.rotation_euler=(pi/2,.62,0); o.data.materials.append(sh.m); o.visible_shadow=False
    light('SUN',(70,120,95),(0,40,0),5.5,(1.,.74,.46),.012); m=textmat('t',est=8,fst=1.7,fog=(fc,.0012,0,0)); t=text('DESCUBRE.',m); fitw(t,33); t.rotation_euler=up; bake(t,'location',lambda f:(0,58,lerp(46,14.6,eout((f-f0+1)/7))),f0,f1)
    Cam(f0,f1,lambda f:(lerp(-4.5,.5,eout((f-f0)/24,2)),lerp(4,25,eio((f-f0)/24,1.5)),lerp(1.1,4.2,(f-f0)/24)),lambda f:(0,70,lerp(15.5,13,(f-f0)/24)),21,roll=lambda f:lerp(6,0,(f-f0)/24),shake=.6)

def portal(f0,f1):
    b=emis('b',(.012,.10,1.),1.6); w=emis('w',(.03,.2,1.),4.); e_=emis('e',EMBER,30); r=R(2); e=empty(); bake(e,'location',lambda f:(0,-2.0*(f-f0),0),f0,f1)
    for i in range(34):
        y=i*3.4; q=empty(e); q.location=(0,y,0); a=torus(6.4,.05 if i%3 else .11,b if i%3 else w,q,120); a.rotation_euler=up; an=i*.7; sphere(.16,e_,(6.4*cos(an),0,6.4*sin(an)),16,q)
        for j in range(5): an=r.uniform(0,tau); u=box((.03,r.uniform(1,6),.03),b,(7.2*cos(an),r.uniform(-2,2),7.2*sin(an)),0,q)
    m=textmat('t',est=5); studio(1.8)
    for i,(s,wd,z) in enumerate((('SUPERA',6.7,1.42),('TUS',3.1,.02),('LÍMITES.',6.9,-1.42))):
        t=text(s,m); k=1.12/ (t['h'] if i<2 else t['h']*.80); t.scale=(k*(wd/(t['w']*k)) if 0 else min(k*1.12,wd/t['w']),)*3; t.rotation_euler=up; h=f0+i*6
        bake(t,'location',lambda f,h=h,z=z:(0,lerp(-13,0,eout((f-h+1)/5)) if f>=h else -60,z),f0,f1)
    Cam(f0,f1,lambda f:(0,-7.4+(f-f0)*.03+ein((f-353)/7,2.)*7.0*(f>353),0),(0,60,0),30,roll=lambda f:lerp(-7,3,(f-f0)/24),shake=lambda f:.4+2.5*max(exp(-(f-h-3)/2.)*(f>=h+3) for h in (f0,f0+6,f0+12)))

# ---------------- ESCENA 4: consola ----------------
def cstudio(f0,f1,k=1.,sweep=None):
    fl=G('fl'); p=fl.n('NewGeometry').outputs['Position']; fl.done(fl.pbr((.004,.005,.008),fl.ramp(fl.noise(.8,4,vec=p),[(.4,.10),(.65,.2)]),0.)); mesh('fl',[(-40,-40,0),(40,-40,0),(40,40,0),(-40,40,0)],[(0,1,2,3)],fl.m)
    softbox((-4.6,-1.2,2.6),(0,0,1.7),1.3,5,(.06,.24,1),26*k); softbox((4.8,-.6,3.),(0,0,1.7),.6,5,(.9,.95,1),13*k); softbox((0,4.4,4.6),(0,0,1.7),6,1.,(.08,.28,1.),24*k); softbox((0,-1.5,6.4),(0,0,1.7),5,.8,(.6,.8,1.),8*k)
    if sweep: e=empty(); softbox((0,-5.4,2.6),(0,0,1.7),.4,6,(.8,.9,1),8*k,e); bake(e,'rotation_euler',lambda f:(0,0,sweep(f)),f0,f1)
def s4a(f0,f1):
    c=lumbra(1.2); bake(c,'rotation_euler',lambda f:(0,0,lerp(-.12,.5,eout((f-f0)/24,2))),f0,f1); cstudio(f0,f1,1.,lambda f:lerp(-1.4,1.,(f-f0)/24))
    Cam(f0,f1,lambda f:(lerp(0,-1.6,eout((f-f0)/24,2)),lerp(-.95,-7.6,eout((f-f0+1)/24,2.6)),lerp(1.75,1.05,eout((f-f0)/24,2))),lambda f:(0,0,lerp(1.78,1.68,ss(f0,f1,f))),36,roll=lambda f:lerp(-28,0,eout((f-f0)/20)),shake=.4)
def s4b(f0,f1):
    c=lumbra(1.2); bake(c,'rotation_euler',lambda f:(0,0,lerp(-.95,-.75,(f-f0)/12)),f0,f1); cstudio(f0,f1,1.3,lambda f:lerp(-2.,.4,(f-f0)/12))
    Cam(f0,f1,lambda f:(lerp(1.9,2.35,(f-f0)/12),lerp(-2.6,-2.3,(f-f0)/12),lerp(3.6,2.5,(f-f0)/12)),lambda f:(.75,-.95,lerp(2.75,2.1,(f-f0)/12)),62,roll=lambda f:lerp(-12,6,(f-f0)/12),focus=(.88,-1.0,2.4),fstop=.35,shake=.1)
def s4c(f0,f1):
    c=lumbra(1.2); c.rotation_euler=(0,0,.35); cstudio(f0,f1,1.3,lambda f:lerp(1.2,-1.,(f-f0)/12))
    Cam(f0,f1,lambda f:(lerp(-1.5,-.5,eio((f-f0)/12,1.6)),lerp(-2.0,-2.3,(f-f0)/12),lerp(.12,.34,(f-f0)/12)),lambda f:(lerp(-.1,.15,(f-f0)/12),-.35,.17),52,roll=lambda f:lerp(5,-3,(f-f0)/12),focus=(.12,-.42,.12),fstop=.4,shake=.1)
def s4d(f0,f1):
    c=lumbra(1.2); bake(c,'rotation_euler',lambda f:(0,0,lerp(-1.0,.55,(f-f0)/48)),f0,f1); cstudio(f0,f1,1.15,lambda f:lerp(-1.8,1.8,(f-f0)/48)); m=textmat('t',est=5)
    for i,(s,z) in enumerate((('NO SOLO',4.15),('JUEGUES.',1.35))):
        t=text(s,m); fitw(t,(12.6,13.4)[i]); t.rotation_euler=up; h=f0+i*12; bake(t,'location',lambda f,h=h,z=z:(0,lerp(-14,3.1,eout((f-h+1)/7)) if f>=h else -60,z),f0,f1)
    Cam(f0,f1,lambda f:(lerp(3.1,-2.2,eio((f-f0)/48,1.4)),lerp(-9.7,-9.2,(f-f0)/48),lerp(.6,1.6,(f-f0)/48)),(0,1.2,2.45),31,roll=lambda f:lerp(3,-1.5,(f-f0)/48),focus=(0,0,1.7),fstop=2.8,shake=lambda f:.2+2.6*max(exp(-(f-h-3)/3.)*(f>=h+3) for h in (f0,f0+12)))
def s4e(f0,f1):
    c=lumbra(1.6); bake(c,'rotation_euler',lambda f:(0,0,lerp(.35,0,eout((f-f0)/14))),f0,f1); cstudio(f0,f1,1.15,lambda f:lerp(-1.4,1.4,(f-f0)/24)); m=textmat('t',est=5); t=text('VÍVELO.',m); fitw(t,7.4); t.rotation_euler=up
    bake(t,'location',lambda f:(0,lerp(-10,-1.9,eout((f-f0+1)/6)) ,1.72),f0,f1); bake(t,'scale',lambda f:(t.scale[0],)*3,f0,f1)
    Cam(f0,f1,lambda f:(lerp(.8,.06,eout((f-f0)/18,2)),lerp(-10.6,-8.2,eout((f-f0)/16,2))+ein((f-468)/12,2.4)*7.6*(f>468),lerp(1.3,1.76,eout((f-f0)/18,2))),(.05,0,1.74),32,roll=lambda f:14*ein((f-466)/14,2)*(f>466),shake=lambda f:.3+3.5*exp(-max(f-f0-4,0)/3)*(f>=f0+4))

# ---------------- ESCENA 5 ----------------
def energy(f0,f1,n=11):
    r=R(5)
    for i in range(n):
        g=G('en%d'%i); u=g.n('SeparateXYZ',{0:g.n('TexCoord').outputs['UV']}); val=g.n('Value'); sp=r.choice((-1,1))*r.uniform(.022,.045); p0=r.rand(); bakeinput(val.outputs[0],lambda f:p0+sp*(f-f0),f0,f1); a=g.math('FRACT',g.math('ADD',u.outputs[0],val.outputs[0])); a=a if sp<0 else g.math('SUBTRACT',1.,a); k=g.math('POWER',a,5.)
        ember=i%5==4; g.done(g.mixs(g.math('MINIMUM',g.math('MULTIPLY',k,3.),1.),g.n('BsdfTransparent').outputs[0],g.n('Emission',{0:EMBER if ember else (.05,.3,1.),1:g.math('MULTIPLY',k,75.)}).outputs[0]))
        N=300; R1=r.uniform(2.5,3.5); ph=r.uniform(0,tau); W=r.uniform(.03,.14); tilt=(r.uniform(-.42,.42),r.uniform(-.42,.42),r.uniform(0,tau)); th=np.linspace(0,tau,N,endpoint=False)
        C=np.stack([R1*np.cos(th),R1*np.sin(th),W*np.sin(3*th+ph)+0*th],1); T=np.roll(C,-1,0)-np.roll(C,1,0); T/=np.linalg.norm(T,axis=1)[:,None]; B=np.cross(T,(0,0,1.)); B/=np.linalg.norm(B,axis=1)[:,None]; U=np.cross(B,T); M=6; rad=r.uniform(.004,.010)
        v=np.concatenate([C+rad*(cos(q*tau/M)*B+sin(q*tau/M)*U) for q in range(M)]+[C[:1]+rad*(cos(q*tau/M)*B[:1]+sin(q*tau/M)*U[:1]) for q in range(M)]); ix=lambda q,j:(q%M)*N+j if j<N else M*N+q%M
        fa=[(ix(q,j),ix(q,j+1),ix(q+1,j+1),ix(q+1,j)) for q in range(M) for j in range(N)]; o=mesh('en',v,fa,g.m); uv=o.data.uv_layers.new(name='UVMap'); d=np.array([(x/N,0) for q in range(M) for j in range(N) for x in (j,j+1,j+1,j)],np.float32); uv.data.foreach_set('uv',d.ravel()); o.location=(0,.1,1.75); o.rotation_euler=tilt
def s5a(f0,f1):
    c=lumbra(1.5); c.location=(0,.9,0); cstudio(f0,f1,1.1,lambda f:lerp(-2.2,2.,(f-f0)/72)); p=pulso(1.3); s=1.0; p.scale=(s,)*3
    bake(p,'location',lambda f:(0,-1.35,1.02+.05*sin(f*.13)+lerp(1.6,0,eout((f-f0)/20))),f0,f1); bake(p,'rotation_euler',lambda f:(pi/2-.42,.0,lerp(-4.2,0,eout((f-f0)/52,2.2))),f0,f1); energy(f0,f1)
    A_=lambda f:lerp(-2.3,0,eio((f-f0)/62,1.7)); D=lambda f:keys(f,[(f0,6.3),(f0+34,7.8),(f1,6.5)])
    Cam(f0,f1,lambda f:(D(f)*sin(A_(f)),-D(f)*cos(A_(f)),lerp(3.3,1.5,ss(f0,f0+60,f))),lambda f:(0,0,1.62),33,roll=lambda f:lerp(-9,0,ss(f0,f0+58,f)),shake=lambda f:.5*(1-ss(f0+30,f1-6,f)))
def s5b(f0,f1):
    m=textmat('t',est=4.5,fst=1.0,side=(.03,.07,.2)); lm=emis('lw',(.9,.95,1.),1.25); lm2=emis('le',EMBER,9.); root=empty(); lo=logo2d(.80,None,.09,.018,root,None)
    for c in lo.children: c.data.materials.append(lm2 if c.name.startswith('spark') else m)
    lo.rotation_euler=up; H=564; bake(lo,'location',lambda f:(0,lerp(-11,0,eout((f-H+4)/5)) if f>=H-4 else -80,1.78),f0,f1); bake(lo,'rotation_euler',lambda f:(pi/2,0,-1.1*(1-eout((f-H+4)/14))),f0,f1)
    for s,z,h,w in (('EL LÍMITE',.12,576,6.5),('NO JUEGA.',-1.16,582,6.5)):
        t=text(s,m); fitw(t,w); t.rotation_euler=up; bake(t,'location',lambda f,h=h,z=z:(0,lerp(-12,0,eout((f-h+4)/5)) if f>=h-4 else -80,z),f0,f1)
    x=-1.62
    for i,ch in enumerate('LUMBRA'):
        t=text(ch,lm,.40,.02,.004); t.rotation_euler=up; h=600+i*2; bake(t,'location',lambda f,i=i,h=h:(x+i*.65,lerp(4,0,eout((f-h)/10)) if f>=h else -80,-2.32),f0,f1); t.scale=(1,)*3
    studio(1.5,f0,f1,lambda f:lerp(-2.4,2.4,ss(596,640,f)))
    Cam(f0,f1,lambda f:(0,lerp(-10.9,-10.35,(f-f0)/96),0),(0,0,-.12),35,shake=lambda f:.05+3.*max(exp(-(f-h)/3.)*(f>=h) for h in (564,576,582))*(f<600))

SHOTS={'s1a':(0,47,s1a),'s1b':(48,95,s1b),'s2a':(96,119,s2a),'s2b':(120,131,s2b),'s2c':(132,143,s2c),'s2d':(144,155,s2d),'s2e':(156,167,s2e),'s2f':(168,191,s2f),
'city':(192,227,city),'fantasy':(228,263,fantasy),'space':(264,287,space),'race':(288,311,race),'ruins':(312,335,ruins),'portal':(336,359,portal),
's4a':(360,383,s4a),'s4b':(384,395,s4b),'s4c':(396,407,s4c),'s4d':(408,455,s4d),'s4e':(456,479,s4e),'s5a':(480,551,s5a),'s5b':(552,647,s5b)}

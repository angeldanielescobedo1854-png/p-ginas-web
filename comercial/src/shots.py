"""TURBAZO - UNLEASH THE SPEED. 30 s, 24 fps, 144 BPM (1 golpe = 10 cuadros)."""
import sys,os,time; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from tz_world import *
import tz_world as W
WHITE=(1,1,1)
def sun_az(h):
    import cv2; im=cv2.imread(TEX+h+'_2k.hdr',-1).sum(-1); im=cv2.GaussianBlur(im,(0,0),4); y,x=np.unravel_index(im.argmax(),im.shape); H,Wd=im.shape
    return math.degrees(-(((x+.5)/Wd)-.5)*2*math.pi), 90-(y+.5)/H*180
def outdoor(h,az,strength,fog,sunE,sunC,minel=0,**k):
    a,el=sun_az(h); sc,cam=new_scene(h,strength,rot=a-az,fog=fog,**k); e=math.radians(max(el,minel)); r=math.radians(az); d=(math.cos(e)*math.cos(r),math.cos(e)*math.sin(r),math.sin(e)); sun([-x for x in d],sunE,sunC,1.5); return sc,cam
def rig(car,k=260,r=420,kc=(1,.93,.85),rc=(.75,.85,1),top=0):
    R=car['root']
    if k: area((3.5,-5,3.2),(0,0,.5),k,kc,3,1.2,R)
    if r: area((-4.5,4.2,2.6),(0,0,.6),r,rc,3,.8,R)
    if top: area((0,0,4.5),(0,0,0),top,(1,1,1),.5,5,R)
def on(path,sf,lat=lambda f:0,h=0):
    def pose(f): p,t,l,u=path.at(sf(f)); return p+l*lat(f)+u*(.0+h),(t,l,u)
    return pose
def rel(path,s,o,lag=0): p,t,l,u=path.at(s-lag); q=path.at(s)[0]; return q+t*o[0]+l*o[1]+u*o[2]
def lerp(a,b,k): return np.asarray(a,float)*(1-k)+np.asarray(b,float)*k
class Jump:
    """rampa + vuelo balístico + aterrizaje; las tres piezas comparten posición y pendiente"""
    def __init__(s,p0,head,run,deg,R,D,g,ops):
        s.a=Path(p0,head,[('F',run),('P',deg,R),('F',4)]); p,t,l,u=s.a.at(s.a.L); s.p0,s.t0=p,t; s.S1=s.a.L; s.D=D; s.g=g; s.h=nrm([t[0],t[1],0]); s.tn=t[2]/math.hypot(t[0],t[1])
        e=s.fly(D)[0]; sl=math.degrees(math.atan(s.tn-2*g*D)); s.b=Path(e,head,[('F',6),('P',-sl,30)]+list(ops),pitch=sl); s.S2=s.S1+D
    def fly(s,d): p=s.p0+s.h*d+UP*(s.tn*d-s.g*d*d); t=nrm(s.h+UP*(s.tn-2*s.g*d)); l=nrm(np.cross(UP,t)); return p,t,l,np.cross(t,l)
    def at(s,q):
        if q<=s.S1: return s.a.at(q)
        if q>=s.S2: return s.b.at(q-s.S2)
        return s.fly(q-s.S1)
def smoke(col=(.75,.72,.8),d=.5,e=0): return puff_mat(col,dens=d,emit=e)
SPK=lambda: glow('spark',(1,.55,.12),30,fog=False)
# ---------------- ESCENA 1: oscuridad ----------------
def dark(rot=70,strength=.10,led=2.5):
    sc,cam=new_scene('photo_studio_loft_hall',strength,rot=rot,tint=(.55,.6,1.0),cam_bg=(0,0,0)); FOG.update(col=(0,0,0),den=.02,start=16)
    link(box('fl',(0,0,-.42),(200,200,.1),pbr('floor',(.012,.012,.016),.16),0)) if False else box('fl',(0,0,-.60),(200,200,.1),pbr('floor',(.012,.012,.016),.18),0)
    p=Path((-60,0,0),0,[('F',140)]); m=track_mats(led); track(p,0,140,m); sc['x']=1; dark.led=m[3]; return sc,cam,p
def s_streak(a,b):
    sc,cam,p=dark(strength=.0); A=Anim(a,b); le=dark.led.node_tree.nodes['Emission'].inputs[1]
    for f in A.fr: le.default_value=3.0*math.exp(-max(0,f-14)*.10) if f>=14 else 0.0; le.keyframe_insert('default_value',frame=f)
    c=build('rayo',0); A.pose(c['root'],lambda f:((0,0,0),((1,0,0),(0,1,0),(0,0,1))))
    m=glow('streak',(.42,1,.03),70,True); trail=glow('trail',(.42,1,.03),12,True)
    hd=lambda f:-34+ (max(f,0)/19)**2.1*84
    h=box('head',(0,-2.35,.62),(5,.05,.05),m,.02); t=box('trail',(0,-2.35,.62),(1,.022,.022),trail,0)
    A.val(h,'location',lambda f:hd(f)-2,0); A.val(t,'location',lambda f:(hd(f)-40)/2,0); A.val(t,'scale',lambda f:max(.01,hd(f)+40),0)
    e=trail.node_tree.nodes['Emission'].inputs[1]
    for f in A.fr: e.default_value=14*math.exp(-max(0,f-13)*.22); e.keyframe_insert('default_value',frame=f)
    A.cam(cam,lambda f:((2.6-.03*f,-8.6+.05*f,1.0),(.0,0,.62),32),.6,2.8)
def s_wheel(a,b):
    sc,cam,p=dark(strength=.06); A=Anim(a,b); c=build('rayo',0); d=lambda f:max(0,f-35)**2.0*.0060
    A.car(c,lambda f:((0,0,0),((1,0,0),(0,1,0),(0,0,1))),d,spin=.40,sq=lambda f:-.012*ss(40,56,f)); 
    k=area((0,-4,2),(0,0,.4),320,(.75,.85,1),.35,3); k.rotation_euler=(0,0,0)
    def kp(f): x=-7+13*ss(27,48,f); m=Vector((-1.2-x,3.2,-1.2)).to_track_quat('-Z','Y').to_matrix(); return ((x,-3.6,1.9),m)
    A.pose(k,kp); area((-4.5,-2,.6),(-1.3,-1,.4),60,LIME,.4,1.5); area((1.5,-2.5,.25),(-1.3,-1,.3),45,MAGENTA,.5,1)
    A.cam(cam,lambda f:(lerp((-.35,-3.3,.62),(-.72,-2.62,.40),ss(26,60,f)**.8),lerp((-1.2,-1,.46),(-1.31,-1,.44),ss(26,60,f)),lerp(60,58,ss(26,60,f)),.10-.16*ss(26,60,f)),.5+0,1.6)
    sparks(A,50,46,(-1.35,-.95,.03),(-.30,-.05,.07),(.10,.05,.04),SPK(),1,10,.010,.006,.8,14,.01)
    puffs(A,16,44,(-1.55,-.95,.08),(-.10,-.05,.02),smoke((.6,.6,.7),.5),2,14,24,.25,1.3,.02)
def s_ready(a,b):
    sc,cam,p=dark(strength=.10); A=Anim(a,b); c=build('rayo',22); A.car(c,lambda f:((0,0,0),((1,0,0),(0,1,0),(0,0,1))),lambda f:0,sq=lambda f:.010*math.sin(f*1.9),bounce=.02)
    area((-6,-5,3),(0,0,.6),900,(.55,.45,1),1,4); area((-6,5,3),(0,0,.6),900,(1,.25,.5),1,4); area((6,0,5),(0,0,.3),180,(1,1,1),4,1)
    A.cam(cam,lambda f:((8.6-.05*(f-60),-1.5+.03*(f-60),.62),(0,.0,1.25),30,-.03),.9+1.2*math.exp(-abs(b-a)*.1),0)
    A.text('READY?',64,16.5,.80,(0.0,.085),mats=text_mats(WHITE,2.0))
    puffs(A,18,50,(-1.8,0,.2),(-.03,0,.02),smoke((.5,.45,.8),.35),3,20,60,1.0,3.6,.05)
def s_launch(a,b):
    sc,cam,p=dark(strength=.10); A=Anim(a,b); c=build('rayo',22); x=lambda f:.040*max(0,f-85)**2.55
    A.car(c,lambda f:((x(f),0,0),((1,0,0),(0,1,0),(0,0,1))),x,sq=lambda f:-.05*ss(85,88,f))
    area((-6,-5,3),(0,0,.6),900,(.55,.45,1),1,4); area((-6,5,3),(0,0,.6),900,(1,.25,.5),1,4); area((9,-4,3),(6,0,.3),500,(1,1,1),2,2); area((16,4,3),(13,0,.3),500,LIME,2,2)
    A.cam(cam,lambda f:((12.5,-2.45,.42),lerp((0,0,.7),(18,.2,.5),ss(91,99,x(f)*0+f)),lerp(34,20,ss(84,98,f)),.05),1.6)
    puffs(A,30,85,lambda f:(x(f)-1.6,(-1)**f*.95,.15),(-.06,0,.03),smoke((.75,.7,.9),.6),4,10,40,.5,3.0,.05); sparks(A,60,86,lambda f:(x(f)-1.6,(-1)**f*.95,.05),(-.10,0,.10),(.14,.10,.05),SPK(),4,14,.014,.007,.9,10,.0)
# ---------------- ESCENA 2: cielo ----------------
SKY=dict(h='qwantani_sunset_puresky')
def sky(az=150,cloud=(0,0),strength=1.0,z=-75):
    sc,cam=outdoor(SKY['h'],az,strength*.85,((.60,.20,.25),.00085,60),4.2,(1,.62,.36),minel=9,tint=(1.05,.74,.86)); cloudsea(z,*cloud,col=(1.0,.82,.78),shadow=(.30,.20,.46)); return sc,cam
def skypath(): return Path((0,0,0),0,[('F',160),('LOOP',21,6),('F',40),('Y',70,90,24),('F',30),('P',14,60),('P',-14,60),('Y',-80,80,26),('F',60),('LOOP',26,-7),('F',220)])
def sky_track(p,a=0,b=None): 
    m=track_mats(); track(p,a,b or p.L,m,step=.75); pylons(p,np.arange(20,p.L,48),-110,m[2],m[1],1.0)
def decor_ribbons(seed=3,n=3,c=(150,0)):
    r=np.random.default_rng(seed); m=track_mats()
    for i in range(n):
        q=Path((c[0]-120+r.uniform(-60,60),c[1]+(70+60*i)*(1 if i%2 else -1),r.uniform(-20,40)),r.uniform(-25,25),[('F',50),('LOOP',r.uniform(16,34),7),('F',30),('Y',r.uniform(-90,90),70,25),('F',40),('LOOP',22,-6),('F',120)]); track(q,0,q.L,m,step=1.5,ribs=False)
def s_sky_wheel(a,b):
    sc,cam=sky(); p=skypath(); sky_track(p); A=Anim(a,b); c=build('rayo'); s=lambda f:40+3.1*(f-a); A.car(c,on(p,s),s); rig(c,220,260)
    A.cam(cam,lambda f:(rel(p,s(f),lerp((-3.6,-2.15,.42),(-2.9,-2.35,.55),ss(a,b,f))),rel(p,s(f),(1.2,-1.0,.62)),24,.10),1.0,2.0,lambda f:1.7); sparks(A,40,a-6,lambda f:rel(p,s(f),(-1.5,-1,.03)),(1.7,-.05,.08),(.25,.06,.05),SPK(),5,8,.010,.006,.4,20)
def s_sky_side(a,b):
    sc,cam=sky(az=70); p=skypath(); sky_track(p); decor_ribbons(); A=Anim(a,b); c=build('rayo'); s=lambda f:60+3.2*(f-a); A.car(c,on(p,s),s); rig(c,420,100)
    A.cam(cam,lambda f:(rel(p,s(f),lerp((-3.2,-6.6,.7),(3.0,-5.0,1.3),ss(a,b,f))),rel(p,s(f),lerp((.9,0,.55),(.2,0,.6),ss(a,b,f))),34,-.05),1.0,2.8)
def s_faster(a,b):
    sc,cam=sky(az=165); p=skypath(); sky_track(p); A=Anim(a,b); c=build('rayo',18); s=lambda f:20+3.4*(f-a)+.03*(f-a)**2; A.car(c,on(p,s),s); rig(c,420,300)
    A.cam(cam,lambda f:(rel(p,s(f),lerp((11.5,-2.0,.55),(5.4,-1.5,.8),ss(a,b,f)**1.3)),rel(p,s(f),(0,0,1.15)),26,.04),1.5)
    A.text('FASTER.',140,20,.84,(0,.12),mats=text_mats(WHITE,2.6))
def s_loop_chase(a,b):
    sc,cam=sky(az=30); p=skypath(); sky_track(p); A=Anim(a,b); c=build('rayo'); s=lambda f:134+4.6*(f-a); A.car(c,on(p,s),s); rig(c,300,300)
    A.cam(cam,lambda f:(rel(p,s(f),(-7.2,.5,2.3),0),rel(p,s(f),(6,0,1.0)),21,0,p.at(s(f)-3)[3]),1.4)
def s_higher(a,b):
    sc,cam=sky(az=95,cloud=(160,0)); p=skypath(); sky_track(p); A=Anim(a,b); c=build('rayo'); s=lambda f:178+4.3*(f-a); A.car(c,on(p,s),s); rig(c,1500,900)
    ctr=np.array([160,3,20.]); an=lambda f:math.radians(-112+1.2*(f-a))
    A.cam(cam,lambda f:(ctr+np.array([math.cos(an(f))*50,math.sin(an(f))*50,-15-.0*(f-a)]),ctr+[0,0,3+.12*(f-a)],24,.05),1.0)
    A.text('HIGHER.',180,64,.84,(0,.02),mats=text_mats(WHITE,2.6))
def s_further(a,b):
    sc,cam=sky(az=20,cloud=(300,60)); p=Path((0,0,0),0,[('F',70),('Y',28,150,16),('Y',-50,170,20),('F',50),('Y',40,140,18),('F',500)]); sky_track(p); decor_ribbons(7,2,(330,60)); A=Anim(a,b); c=build('rayo'); s=lambda f:30+3.6*(f-a); A.car(c,on(p,s),s); rig(c,300,600)
    A.cam(cam,lambda f:(rel(p,s(f),lerp((-7,-1.4,2.0),(-15,-2.5,8.5),ss(a,b,f))),rel(p,s(f),lerp((8,0,2.2),(15,0,1.8),ss(a,b,f))),24,-.05+.10*ss(a,b,f)),1.0)
    A.text('FURTHER.',200,70,.84,(0,.165),mats=text_mats(WHITE,2.6))
# ---------------- ESCENA 3: mundos ----------------
def assemble(A,p,a,b,front,chunk=5,seed=1,far=60,mats=None):
    r=np.random.default_rng(seed); m=mats or track_mats()
    for q in np.arange(a,b,chunk):
        o=track(p,q,min(q+chunk+.02,b),m,'chunk',step=.5); c=Vector(p.at(q+chunk/2)[0]); o.data.transform(Matrix.Translation(-c)); d=Vector(r.normal(0,1,3)); d.z=-abs(d.z)*.8+.2*r.normal(); d.normalize(); ax=Vector(r.normal(0,1,3)).normalized(); an=r.uniform(1.5,4)*r.choice([-1,1])
        def pose(f):
            k=np.clip((q-front(f))/far,0,1); e=k**1.5; return c+d*e*34,Matrix.Rotation(an*e,3,ax)
        A.pose(o,pose)
def city(p,seed=4):
    sc,cam=new_scene('qwantani_night_puresky',.8,rot=40,fog=((.035,.030,.12),.0042,25),tint=(.7,.6,1.3)); r=np.random.default_rng(seed); P=p.P[::20,:2]
    C=[];Z=[];rn=[]; mn_,mx=P.min(0)-230,P.max(0)+230
    for x in np.arange(mn_[0],mx[0],25):
        for y in np.arange(mn_[1],mx[1],25):
            w,d=r.uniform(11,20,2); cx,cy=x+r.uniform(-3,3),y+r.uniform(-3,3); ds=np.min(np.hypot(P[:,0]-cx,P[:,1]-cy))
            if ds<11+max(w,d)*.55: continue
            h=r.gamma(4,34)+40+ (70 if ds<50 else 0); q=r.random(); C.append((cx,cy,h/2)); Z.append((w,d,h)); rn.append(q)
            if r.random()<.6: h2=h*r.uniform(1.1,1.35); C.append((cx,cy,h2/2)); Z.append((w*.6,d*.6,h2)); rn.append(q)
    win=window_mat([(.25,.55,1),(1,.62,.28),(.6,.25,1),(.15,.9,1),(1,.2,.55)],3.4,.5); boxes(C,Z,[win],rnd=np.array(rn),name='city')
    ne=[glow('n%d'%i,c_,s_) for i,(c_,s_) in enumerate([((.05,.6,1),16),((1,.05,.45),16),((.45,.12,1),18),((.4,1,.05),9)])]; Cn=[];Zn=[];Mi=[]
    for (c0,z0) in zip(C,Z):
        if r.random()<.42:
            k=int(r.choice(4,p=[.35,.3,.27,.08])); sx,sy=r.choice([-1,1],2)
            Cn.append((c0[0]+sx*z0[0]/2,c0[1]+sy*z0[1]/2,c0[2]));Zn.append((.45,.45,z0[2]));Mi.append(k)
            Cn.append((c0[0],c0[1],z0[2]+.2));Zn.append((z0[0]+.6,z0[1]+.6,.6));Mi.append(k)
        if r.random()<.25:
            k=int(r.integers(0,3)); Cn.append((c0[0],c0[1]+r.choice([-1,1])*(z0[1]/2+.2),r.uniform(80,150)));Zn.append((z0[0]*.7,.3,r.uniform(8,22)));Mi.append(k)
    boxes(Cn,Zn,ne,np.array(Mi),name='neon'); box('street',(0,0,-.5),(4000,4000,1),pbr('street',(.02,.02,.035),.25,.2),0)
    for i in range(-20,21): box('ave',(i*25+12,0,.3),(1.2,1600,.2),ne[i%2 if i%3 else 1],0)
    return sc,cam
CITY=lambda: Path((0,0,112),0,[('F',150),('Y',55,95,28),('F',30),('Y',-70,85,30),('F',160)])
def s_city1(a,b):
    p=CITY(); sc,cam=city(p); A=Anim(a,b); c=build('toro',20); s=lambda f:30+3.3*(f-a); A.car(c,on(p,s),s); rig(c,420,520,(.6,.7,1),(1,.3,.8)); track(p,0,45,track_mats())
    assemble(A,p,45,230,lambda f:s(f)+16,far=62)
    A.cam(cam,lambda f:(rel(p,s(f),lerp((-7.5,2.6,1.5),(-8.5,-1.5,3.4),ss(a,b,f))),rel(p,s(f),(12,0,1.4)),22,.08-.12*ss(a,b,f)),1.2)
def s_city2(a,b,cams=0):
    p=CITY(); sc,cam=city(p); track(p,0,p.L,track_mats(),step=.75); A=Anim(a,b); c=build('toro',20); s=lambda f:150+3.4*(f-a); A.car(c,on(p,s),s); rig(c,520,620,(.6,.7,1),(1,.3,.8))
    if cams==0: A.cam(cam,lambda f:(rel(p,s(f),lerp((17,-9,9.5),(5.5,-6,1.6),ss(a,b,f))),rel(p,s(f),(0,0,.6)),25,-.18+.22*ss(a,b,f)),1.0)
def s_city3(a,b):
    p=CITY(); sc,cam=city(p); A=Anim(a,b); c=build('toro',20); s=lambda f:150+3.4*(f-a); A.car(c,on(p,s),s); rig(c,520,620,(.6,.7,1),(1,.3,.8)); track(p,110,140,track_mats()); assemble(A,p,140,300,lambda f:s(f)+6,far=40,seed=8)
    A.cam(cam,lambda f:(rel(p,s(f),lerp((-14,8,12),(-8,5,6),ss(a,b,f))),rel(p,s(f),(8,0,0)),20,.3-.03*(f-a)),1.2)
def mount(p,az=60):
    sc,cam=outdoor('kloofendal_43d_clear_puresky',az,.75,((.42,.60,.88),.0006,140),6.5,(1,.90,.76),minel=34); P=p.P[::16]
    def h(X,Y):
        z=fbm(X/330,Y/330,8,21,True)*150-120; d=np.full(X.shape,1e9); 
        for q in P: d=np.minimum(d,np.hypot(X-q[0],Y-q[1]))
        side=ss(34,230,d); return (-95+fbm(X/60,Y/60,5,4)*22)*(1-side)+side*(z+95*ss(90,330,d))
    c=p.P.mean(0); grid(h,c[0],c[1],1500,1500,620,620,[snowrock()]); return sc,cam
MNT=lambda: Path((0,0,30),0,[('F',60),('Y',85,75,34),('F',35),('Y',-120,70,36),('F',50),('LOOP',24,7),('F',150)])
def s_mount1(a,b):
    p=MNT(); sc,cam=mount(p); m=track_mats(); track(p,0,p.L,m,step=.75); pylons(p,np.arange(30,p.L,42),-110,m[2],m[1],1.0); A=Anim(a,b); c=build('flecha'); s=lambda f:90+3.4*(f-a); A.car(c,on(p,s),s); rig(c,300,200)
    A.cam(cam,lambda f:(rel(p,s(f),lerp((-21,-9,6.0),(-7.5,-4.2,1.9),ss(a,b,f))),p.at(s(f)+10)[0]+UP*lerp(7.5,3.0,ss(a,b,f)),18,.10-.14*ss(a,b,f)),.8)
def s_mount2(a,b):
    p=MNT(); sc,cam=mount(p,20); m=track_mats(); track(p,0,p.L,m,step=.75); A=Anim(a,b); s=lambda f:215+3.3*(f-a); c=build('flecha'); A.car(c,on(p,s),s); rig(c,400,100)
    A.cam(cam,lambda f:(rel(p,s(f),lerp((8.0,3.2,.75),(4.6,-4.4,1.3),ss(a,b,f))),rel(p,s(f),(0,0,.7)),23,.12),1.4)
def s_mount3(a,b):
    p=MNT(); sc,cam=mount(p,60); m=track_mats(); track(p,0,p.L,m,step=.75); A=Anim(a,b); s=lambda f:300+4*(f-a); c=build('flecha'); A.car(c,on(p,s),s); rig(c,900,300)
    A.cam(cam,lambda f:(rel(p,s(f),lerp((-12,9,11),(-9,5,6),ss(a,b,f))),rel(p,s(f),(9,0,1)),20,.25-.03*(f-a)),.8)
def tunnel(p):
    sc,cam=new_scene(None,bg=(.002,.004,.012)); FOG.update(col=(.01,.06,.20),den=.010,start=20)
    dk=pbr('tp',(.05,.06,.09),.22,.7,.5); d2=pbr('tp2',(.02,.022,.03),.4,.6); bl=glow('tb',(.03,.28,1),26,True); cy=glow('tc',(.1,.75,1),14,True); vi=glow('tv',(.40,.06,1),16,True); n=8; R=6.2
    a=np.linspace(0,2*math.pi,n,endpoint=False)+math.pi/n; oc=[(R*math.cos(q),R*math.sin(q)+2.6) for q in a]
    vs=[];fs=[];mi=[]; q=np.arange(0,p.L,2.5)
    for s in q: P,t,l,u=p.at(s); vs+= [P+l*y+u*z for y,z in oc]
    for i in range(len(q)-1):
        for j in range(n): fs.append((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j)); mi.append((i//2+j)%2)
    link(mesh('shell',vs,fs,[dk,d2],False,mi))
    for i,s in enumerate(np.arange(4,p.L-2,8)):
        P,t,l,u=p.at(s); pts=[P+l*y*.95+u*(2.6+(z-2.6)*.95) for y,z in oc]; pts.append(pts[0]); tube(pts,.10,(bl,cy,bl,vi)[i%4]); tube([P+t*.5+l*y*.97+u*(2.6+(z-2.6)*.97) for y,z in oc+[oc[0]]],.28,d2)
    for j in (0,3,4,7): tube([p.at(s)[0]+p.at(s)[2]*oc[j][0]*.93+p.at(s)[3]*(2.6+(oc[j][1]-2.6)*.93) for s in np.arange(1,p.L-1,2.5)],.05,bl)
    return sc,cam
TUN=lambda: Path((0,0,0),0,[('F',80),('Y',35,130,14),('F',30),('Y',-45,120,16),('F',90)])
def s_tun1(a,b):
    p=TUN(); sc,cam=tunnel(p); track(p,0,p.L,track_mats()); A=Anim(a,b); c=build('brisa',18); s=lambda f:20+3.6*(f-a); A.car(c,on(p,s),s); rig(c,120,160,(.5,.8,1),(.5,.4,1))
    A.cam(cam,lambda f:(rel(p,s(f),lerp((-8,0,3.4),(-5.6,-.6,1.5),ss(a,b,f))),rel(p,s(f),(8,0,1.1)),20,math.pi*.9*(1-ss(a-2,b-3,f))),1.0)
def s_tun2(a,b,o=0):
    p=TUN(); sc,cam=tunnel(p); track(p,0,p.L,track_mats()); A=Anim(a,b); c=build('brisa',18); s=lambda f:90+3.8*(f-a); A.car(c,on(p,s),s); rig(c,160,160,(.5,.8,1),(.5,.4,1))
    A.cam(cam,lambda f:(rel(p,s(f),lerp((8.5,-1.2,.55),(4.2,-1.9,.9),ss(a,b,f))),rel(p,s(f),(0,0,.75)),20,-.12+.24*ss(a,b,f)),1.6)
def s_tun3(a,b):
    p=TUN(); sc,cam=tunnel(p); track(p,0,p.L,track_mats()); A=Anim(a,b); c=build('brisa',18); s=lambda f:150+4.4*(f-a); A.car(c,on(p,s),s); rig(c,160,160,(.5,.8,1),(.5,.4,1))
    A.cam(cam,lambda f:(rel(p,s(f),(-6,1.5,3.6)),rel(p,s(f),(5,0,.4)),16,-1.0+.16*(f-a)),1.6)
FAC=lambda: Path((0,0,9),0,[('F',110),('Y',30,120,16),('F',25),('Y',-30,120,16),('F',160)])
def factory(p,A):
    sc,cam=new_scene('industrial_workshop_foundry',.40,rot=20,tint=(1,.75,.55),cam_bg=(.05,.022,.012)); FOG.update(col=(.20,.075,.030),den=.0055,start=30)
    pl=texmat('plate','plate',.22,(.55,.50,.48),.02,'World',.8,metal=.75); co=texmat('conc','conc',.10,(.35,.32,.32),.04,'World'); dk=pbr('fd',(.035,.035,.04),.4,.7); ye=pbr('fy',(.75,.38,.02),.35,.2,.5); hot=glow('hot',(1,.24,.03),34,True); lamp=glow('lamp',(1,.62,.30),22,True); tl=glow('teal',(.05,.7,.8),12)
    box('floor',(150,0,-1),(420,150,2),co,0); C=[];Z=[];Mi=[]
    for x in np.arange(-20,340,16):
        for y in (-26,-52,40,66):
            C+=[(x,y,24),(x,y-1.5,24),(x,y+1.5,24)];Z+=[(.5,3,48),(2.4,.4,48),(2.4,.4,48)];Mi+=[1]*3; C.append((x,y,1));Z.append((4,4.5,2));Mi.append(1)
        for z in (30,37): C.append((x,7,z));Z.append((.9,120,.9));Mi.append(1)
        for k in range(12):
            C.append((x,-50+k*10,33.5));Z.append((.4,.4,7));Mi.append(1)
        C.append((x+8,7,29));Z.append((1.0,14,.4));Mi.append(2)
        for y in (-25,39): C.append((x,y+(1.8 if y<0 else -1.8),12));Z.append((.4,.3,9));Mi.append(3 if (x//16)%3==0 else 2)
    boxes(C,Z,[co,pl,lamp,tl],np.array(Mi),name='hall')
    r=np.random.default_rng(3)
    for k,(z,y,rad) in enumerate([(20,-22,.9),(23,-22.5,.6),(18,-22,.35),(21,35,.9),(25,35,.6),(6,-24,.5)]): tube([(-30,y,z),(340,y,z)],rad,[pl,ye,dk][k%3],n=20)
    for k in range(8):                                # engranes monumentales
        x=18+k*38; y=(-15.5,22)[k%2]+(p.at(min(x,p.L-1))[0][1] if x>100 else 0); g=gear(10.5,2.2,22,pl,ye); g.location=(x,y,13); g2=gear(5.6,2.0,12,ye,dk); g2.location=(x+15.3,y,17)
        for o,sg,rt in ((g,1,.05),(g2,-1,.0917)): A.val(o,'rotation_euler',lambda f,sg=sg,rt=rt:sg*rt*f,1)
    for k in range(6):                                # prensas sincronizadas al golpe (10 cuadros)
        x=36+k*44; y=p.at(min(x,p.L-1))[0][1]+(-10 if k%2 else 11); box('anv',(x,y,2),(7,6,4),dk,.2); h=box('ram',(x,y,14),(5.5,5,7),ye,.25); st=tube([(x,y,17),(x,y,34)],1.0,pl); box('ingot',(x,y,4.4),(3.4,2.4,.9),hot,.15)
        A.val(h,'location',lambda f:8.6+7*min(1,((f+5*(k%2))%10)/7.0)**2 if ((f+5*(k%2))%10)>0 else 8.6,2)
    for k,x in enumerate((60,128,200,262)):            # colada de metal
        y=p.at(min(x,p.L-1))[0][1]+(19 if k%2 else -17); tube([(x,y,28),(x,y+.3,20),(x,y+.5,1)],.55,hot,n=16); v,f=lathe([(0,-3.4),(3.0,-3.4),(3.9,3),(3.5,3),(2.8,-2.8),(0,-2.8)],40); o=link(mesh('cru',v,f,[dk])); o.rotation_euler=(math.pi/2+.35,0,0); o.location=(x,y,29); box('pool',(x,y+.5,.12),(9,7,.25),hot,.05); area((x,y,8),(x,y*.2,8),5000,(1,.35,.08),6)
        sparks(A,34,A.fr[0]-8,(x,y+.5,.6),(0,-.1,.62),(.30,.30,.22),hot,60+k,16,.05,.022,.55,28)
    return sc,cam
def s_fac1(a,b):
    p=FAC(); A=Anim(a,b); sc,cam=factory(p,A); m=track_mats(); track(p,0,p.L,m); pylons(p,np.arange(8,p.L,24),0,m[2],m[1],.6); c=build('forja',18); s=lambda f:26+3.2*(f-a); A.car(c,on(p,s),s); rig(c,360,420,(1,.7,.45),(.5,.8,1))
    A.cam(cam,lambda f:(rel(p,s(f),lerp((-15,7,7.0),(-7,3.0,1.7),ss(a,b,f))),rel(p,s(f),(5,0,1.2)),21,-.12+.14*ss(a,b,f)),1.0)
def s_fac2(a,b,k=0):
    p=FAC(); A=Anim(a,b); sc,cam=factory(p,A); m=track_mats(); track(p,0,p.L,m); pylons(p,np.arange(8,p.L,24),0,m[2],m[1],.6); c=build('forja',18); s0=(110,196)[k]; s=lambda f:s0+3.2*(f-a); A.car(c,on(p,s),s); rig(c,420,420,(1,.7,.45),(.5,.8,1))
    an=lambda f:(-.35-1.9*ss(a,b,f)) if k==0 else (2.6-1.8*ss(a,b,f))
    A.cam(cam,lambda f:(rel(p,s(f),(math.cos(an(f))*7.2,math.sin(an(f))*6.0,1.1 if k==0 else 2.4)),rel(p,s(f),(0,0,.75)),22,.07),1.3)
    sparks(A,60,a-5,lambda f:rel(p,s(f),(-1.5,-1,.05)),(2.0,0,.12),(.30,.12,.07),SPK(),5,10,.014,.008,.4,b-a+4)
DJ=lambda y=0,z=16: Jump((0,y,z),0,70,24,45,58,.0088,[('F',60),('Y',-35,110,20),('F',160)])
def desert(az=35,el=27):
    sc,cam=outdoor('qwantani_late_afternoon_puresky',az,.85,((.90,.55,.33),.0011,60),5.2,(1,.72,.45),minel=el); sd=texmat('sand','sand',.06,(1.15,.80,.58),.6,'World'); ms=texmat('mesa','mesa',.030,(1.15,.66,.48),2.2,'World')
    def h(X,Y): d=ss(16,90,np.abs(Y)); w=fbm(X/95+.35*np.sin(Y/60),Y/50,3,9); return -4+(1-np.abs(w)*1.9)*9*(.35+.65*d)+fbm(X/300,Y/300,2,2)*16*d+fbm(X/9,Y/9,3,6)*.35
    grid(h,180,0,1500,1100,700,520,[sd]); r=np.random.default_rng(12)
    def mesa(x,y,R,H,seed):
        n,m=150,60; th=np.linspace(0,2*np.pi,n,endpoint=False); z=np.linspace(0,1,m); T_,Z_=np.meshgrid(th,z,indexing='ij'); st=np.interp(Z_,[0,.25,.45,.9,.97,1],[1.7,1.25,1.02,.92,.86,.0]); ns=fbm(np.cos(T_)*2.2+9,np.sin(T_)*2.2+Z_*.25+5,6,seed)*.42+np.sin(Z_*42+fbm(np.cos(T_)*2+3,Z_*5+np.sin(T_)*2+3,2,seed+3)*3)*.018; q=R*st*(1+ns*(Z_<.985)); v=np.stack([x+q*np.cos(T_),y+q*np.sin(T_),-12+Z_**.95*(H+12)+fbm(np.cos(T_)+2,np.sin(T_)+2,4,seed)*H*.10],-1).reshape(-1,3)
        fs=[(i*m+j,((i+1)%n)*m+j,((i+1)%n)*m+j+1,i*m+j+1) for i in range(n) for j in range(m-1)]; link(mesh('mesa',v,fs,[ms]))
    for i,(x,y,R,H) in enumerate([(150,95,34,78),(260,-110,42,92),(60,150,40,70),(360,120,52,110),(430,-70,30,84),(-60,-140,44,80),(120,-170,50,96),(520,40,46,120),(230,190,55,90),(-90,120,30,60),(330,-230,60,130),(600,-180,70,140),(620,200,70,120)]): mesa(x,y,R,H,30+i)
    return sc,cam
def jtrack(j,m,ground=-8,end=None):
    track(j.a,0,j.a.L,m); track(j.b,0,end or j.b.L,m,step=.75); pylons(j.a,np.arange(6,j.a.L,16),ground,m[2],m[1],.7); pylons(j.b,np.arange(4,(end or j.b.L),24),ground,m[2],m[1],.7)
def dust(A,s,j,a,n=26): puffs(A,n,a-6,lambda f:j.at(s(f)-2.5)[0]-UP*.0,(0.6,0,.03),smoke((.92,.62,.42),.30),8,20,26,.8,3.6,.07)
def s_des1(a,b):
    sc,cam=desert(-40); m=track_mats(); j=DJ(); jtrack(j,m); k=DJ(9.5,13); jtrack(k,m); A=Anim(a,b); s=lambda f:j.S1-18+3.3*(f-a); s2=lambda f:s(f)-13; c=build('coyote',16); A.car(c,on(j,s),s,sq=lambda f:-.05); rig(c,2200,400,(1,.85,.7)); c2=build('toro',14); A.car(c2,on(k,s2),s2); rig(c2,900,0,(1,.85,.7))
    mid=j.fly(26)[0]; A.cam(cam,lambda f:(mid+np.array([-10+1.9*(f-a),-5.6,-3.4]),j.at(s(f))[0]+UP*.8,lerp(20,24,ss(a,b,f)),.08),.8); dust(A,s,j,a)
def s_des2(a,b):
    sc,cam=desert(25); m=track_mats(); j=DJ(); jtrack(j,m); k=DJ(9.5,13); jtrack(k,m); A=Anim(a,b); s=lambda f:j.S2+10+3.4*(f-a); s2=lambda f:s(f)-3+.35*(f-a); c=build('coyote',16); A.car(c,on(j,s),s); rig(c,500,300,(1,.85,.7)); c2=build('toro',14); A.car(c2,on(k,s2),s2); rig(c2,500,300,(1,.85,.7))
    A.cam(cam,lambda f:(j.at(s(f))[0]+np.array([lerp(-16,-9,ss(a,b,f)),lerp(-3,4.8,ss(a,b,f)),lerp(9,3.6,ss(a,b,f))]),j.at(s(f)+5)[0]+np.array([0,3.6,0]),22,-.05),1.1); dust(A,s,j,a,18)
def s_des3(a,b):
    sc,cam=desert(-150); m=track_mats(); j=DJ(); jtrack(j,m); A=Anim(a,b); s=lambda f:j.S1-4+3.4*(f-a); c=build('coyote',18); A.car(c,on(j,s),s,sq=lambda f:-.06); rig(c,900,400,(1,.85,.7))
    e=j.fly(40)[0]; A.cam(cam,lambda f:(j.at(s(f))[0]+lerp((10.5,-3.4,-2.4),(5.6,-3.0,-1.7),ss(a,b,f)),j.at(s(f))[0]+UP*.5,21,.16),1.2); dust(A,s,j,a)
# ---------------- ESCENA 4: el gran salto ----------------
GR=14.
def bigjump(az):
    sc,cam=sky(az=az,cloud=(140,0),z=-95); j=Jump((0,0,0),0,110,27,60,92,.0056,[('F',60),('Y',20,160,14),('F',200)]); m=track_mats(); track(j.a,0,j.a.L,m); track(j.b,0,j.b.L,m,step=.75); pylons(j.a,np.arange(12,j.a.L,30),-130,m[2],m[1],1.2); pylons(j.b,np.arange(6,j.b.L,36),-130,m[2],m[1],1.2)
    gm=(texmat('gate','plate',.25,(.30,.30,.38),.03,'Object',.8,metal=.8),pbr('gv',(.18,.03,.70),.22,.7,1),glow('gl',(.42,1,.04),18)); c0,t0=j.fly(46)[:2]
    for i,(d,rad) in enumerate([(46,GR),(30,GR*1.25),(64,GR*1.25)]):
        c,t=j.fly(d)[:2]; g=gate(rad,gm); g.location=c; g.rotation_euler=(0,0,0)
        for s in(1,-1): box('leg',(c[0],s*(rad+4.2),c[2]-70-rad*.2),(4.2,3.4,140),gm[0],.3); box('legl',(c[0]-2.15,s*(rad+4.2),c[2]-60),(.12,.35,130),gm[2],0); box('cap',(c[0],s*(rad+4.2),c[2]+rad*.12-0),(5.2,4.6,6),gm[1],.4)
    return sc,cam,j
def s_app1(a,b):
    sc,cam,j=bigjump(12); A=Anim(a,b); c=build('rayo',16); s=lambda f:24+2.9*(f-a)+.02*(f-a)**2; A.car(c,on(j,s),s); rig(c,300,500)
    A.cam(cam,lambda f:(rel(j.a,s(f),lerp((-9,1.6,2.6),(-6.2,-.4,1.35),ss(a,b,f))),rel(j.a,s(f),(16,0,lerp(3.2,4.6,ss(a,b,f)))),lerp(26,20,ss(a,b,f)),.03),1.2)
def s_app2(a,b):
    sc,cam,j=bigjump(200); A=Anim(a,b); c=build('rayo',20); s=lambda f:j.S1-3.7*(450-f); A.car(c,on(j,s),s,sq=lambda f:-.03); rig(c,420,400)
    A.cam(cam,lambda f:(rel(j.a,s(f),lerp((5.2,-3.1,.45),(3.4,-2.7,.5),ss(a,b,f))),rel(j.a,s(f),(.4,-.2,.6)),22,.16),1.9); sparks(A,60,a-4,lambda f:rel(j.a,s(f),(-1.9,0,.05)),(1.5,0,.12),(.3,.2,.07),SPK(),6,10,.014,.008,.4,20)
_tau=None
def tau(f):
    """tiempo del auto: normal -> cámara lenta -> normal (unidades de pista desde el despegue en 450)"""
    global _tau
    if _tau is None:
        k=np.arange(440,561,.25); v=3.7*(1-ss(451,459,k)*.835)+3.7*.835*ss(515,529,k)*1.0; _tau=(k,np.cumsum(v)*.25); 
        z=np.interp(450,*_tau); _tau=(k,_tau[1]-z)
    return float(np.interp(f,*_tau))
def s_slow(a,b):
    sc,cam,j=bigjump(118); A=Anim(a,b); c=build('rayo',14); T1=tau(b); sc_=88/T1; s=lambda f:j.S1+tau(f)*sc_*1.0-2
    def pose(f):
        p,t,l,u=j.at(s(f)); k=np.clip((s(f)-j.S1)/j.D,0,1); r=.42*math.sin(math.pi*2*k)*(1 if k<.5 else .55); pt=-.10*math.sin(math.pi*k); t2=t*math.cos(pt)+u*math.sin(pt); u2=np.cross(t2,l); return p,(t2,l*math.cos(r)+u2*math.sin(r),u2*math.cos(r)-l*math.sin(r))
    A.car(c,pose,lambda f:s(f)*1.0,spin=.30,steer=lambda f:.10*math.sin((f-450)*.06)); rig(c,650,520,top=120)
    an=lambda f:math.radians(-158+250*ss(446,534,f)); R=lambda f:lerp(7.6,6.0,ss(455,490,f)) if f<500 else lerp(6.0,8.2,ss(500,528,f))
    A.cam(cam,lambda f:(pose(f)[0]+np.array([math.cos(an(f))*R(f),math.sin(an(f))*R(f),-1.1+2.3*ss(455,525,f)]),pose(f)[0]+UP*(.55+.45*ss(472,482,f)),lerp(24,28,ss(455,480,f))-4*ss(512,528,f),.08*math.sin((f-450)*.05)),.35,0)
    A.text('NO LIMITS.',480,18,.86,(0,.10),mats=text_mats(WHITE,2.7),grow=.0022,out=516)
    sparks(A,70,449,lambda f:j.a.at(j.a.L-.6)[0]+UP*.05,(.10,0,.05),(.07,.10,.05),SPK(),7,60,.018,.0007,1.2,3)
def s_land(a,b):
    sc,cam,j=bigjump(150); A=Anim(a,b); c=build('rayo',16); s=lambda f:j.S2-3.4*(536-f)+0; k=lambda f:max(0,f-536)
    A.car(c,on(j,s),s,sq=lambda f:(-.07 if f<536 else .06*math.exp(-k(f)*.3)*math.cos(k(f)*.9))); rig(c,500,400); q=c['sus']
    for f in A.fr: q.location=(0,0,(.06 if f<536 else -.10*math.exp(-k(f)*.28)*math.cos(k(f)*.95))); q.keyframe_insert('location',frame=f)
    L=j.b.at(16)[0]; A.cam(cam,lambda f:(lerp(L+np.array([-2,-4.2,1.0]),j.at(s(f))[0]+np.array([6,-3.4,.9]),.55),j.at(s(f))[0]+UP*.6,lerp(24,20,ss(a,b,f)),.06),1.3)
    sparks(A,130,536,lambda f:j.at(s(f))[0]+np.array([-1.6,(-1)**f*1.0,.1]),(1.6,0,.16),(.5,.28,.12),SPK(),9,16,.020,.012,.5,7); puffs(A,24,536,lambda f:j.at(s(f))[0]+np.array([-1.2,(-1)**f*1.0,.2]),(1.0,0,.05),smoke((.95,.80,.78),.5),9,7,26,.8,3.8,.12)
# ---------------- ESCENA 5 ----------------
def s_m_loop(a,b):
    sc,cam=sky(az=60,cloud=(160,0)); p=skypath(); sky_track(p); A=Anim(a,b); c=build('rayo',16); s=lambda f:196+4.6*(f-a); A.car(c,on(p,s),s); rig(c,420,400)
    A.cam(cam,lambda f:(rel(p,s(f),lerp((6.8,1.6,3.6),(5.2,2.2,2.6),ss(a,b,f))),rel(p,s(f),(0,0,.6)),19,.2,p.at(s(f)+2)[3]),1.6)
def s_m_wheel(a,b):
    sc,cam=sky(az=-60); p=skypath(); sky_track(p); A=Anim(a,b); c=build('rayo'); s=lambda f:70+3.6*(f-a); A.car(c,on(p,s),s,spin=.44); rig(c,300,100)
    A.cam(cam,lambda f:(rel(p,s(f),lerp((2.35,-2.5,.42),(1.9,-2.0,.45),ss(a,b,f))),rel(p,s(f),(1.2,-1.0,.44)),38,.12),1.0,1.8); sparks(A,50,a-6,lambda f:rel(p,s(f),(1.2,-1.02,.03)),(1.7,-.05,.10),(.35,.07,.05),SPK(),15,8,.009,.006,.35,18)
def s_final(a,b):
    sc,cam=new_scene('photo_studio_loft_hall',.12,rot=70,tint=(.6,.55,1.0),cam_bg=(.004,.002,.010)); FOG.update(col=(.010,.004,.030),den=.012,start=14)
    box('fl',(0,0,-.60),(400,400,.1),pbr('floor',(.012,.012,.018),.14),0); p=Path((-150,0,0),0,[('F',190)]); track(p,0,190,track_mats(2.5)); A=Anim(a,b); gm=(texmat('gate','plate',.25,(.22,.22,.30),.03,'Object',.8,metal=.8),pbr('gv',(.18,.03,.70),.22,.7,1),glow('gl',(.42,1,.04),5,True)); gm2=gm[:2]+(glow('gl2',(.35,.05,1),11,True),); gm3=gm[:2]+(glow('gl3',(1,.05,.35),8,True),)
    for i,x in enumerate((-14,-32,-54,-80,-110)): g=gate(7.5,(gm,gm2,gm3,gm2,gm)[i],18); g.location=(x,0,3.6)
    e=620; stop=642; x=lambda f:-78*(1-min(1,(f-a)/(stop-a)))**1.9 if f>=a else -78-7*(a-f)
    yaw=lambda f:-.42*ss(630,642,f)
    def pose(f): y=yaw(f); return ((x(f)+.6,0+.0,0),((math.cos(y),math.sin(y),0),(-math.sin(y),math.cos(y),0),(0,0,1)))
    c=build('rayo',22); A.car(c,pose,lambda f:x(f),steer=lambda f:.38*ss(630,636,f)*(1-.6*ss(640,648,f)),sq=lambda f:.045*ss(628,634,f)*(1-ss(641,644,f))-.02*math.exp(-max(0,f-643)*.3)*(f>=643)); rig(c,0,500,rc=(.6,.5,1)); area((5,-4.5,3.0),(0,0,.5),420,(1,.95,.9),2.5,1); area((3,4.5,2.2),(0,0,.5),380,MAGENTA,1,2)
    A.cam(cam,lambda f:(lerp((10.5,-2.4,.55),(6.1,-1.9,.75),ss(a,646,f)),(0,-.1,lerp(1.5,.72,ss(a,642,f))),lerp(24,31,ss(a,646,f)),.05*(1-ss(a,646,f))),1.6*0+.9)
    puffs(A,34,630,lambda f:(x(f)-1.2,(-1)**f*1.0,.12),(.22,-.02,.03),smoke((.7,.65,.9),.5),4,13,40,.5,3.0,.07); sparks(A,50,631,lambda f:(x(f)-1.2,(-1)**f*1.0,.05),(.5,0,.10),(.22,.14,.05),SPK(),3,12,.012,.008,.6,9)
def s_logo(a,b):
    sc,cam=new_scene('photo_studio_loft_hall',.55,rot=20,tint=(.8,.75,1.0),cam_bg=(0,0,0)); FOG.update(den=0); A=Anim(a,b)
    # logotipo original: TURBA / rayo-Z / O sobre placa violeta con filo lima
    P=bpy.data.objects.new('logo',None); link(P); ch=pbr('lw',(1,1,1),.25,0,1,(1,1,1),1.15,False); vi=pbr('lv',(.13,.015,.50),.22,.7,1,(.16,.02,.62),.30,False); li=glow('ll',(.42,1,.03),2.6); dk=pbr('ld',(.015,.012,.03),.3,.5,1,fog=False)
    L,w1,h1=text3d('TURBA',[ch,dk],.10); O,w2,h2=text3d('O',[ch,dk],.10); H=1.0; k=H/h1; bw=.80; gap=.03; tot=w1*k+bw+w2*k+gap*2; x0=-tot/2
    for o,cx in ((L,x0+w1*k/2),(O,tot/2-w2*k/2)): o.scale=(k,)*3; o.location=(cx,0,.12); o.parent=P
    B=bolt3d(li,dk,.13); B.scale=(1.02*H,1.42*H,1); B.location=(x0+w1*k+gap+bw/2,0,.16); B.parent=P
    def plate(sx,sy,sh,z,d,m,name):
        vs=[(-sx-sh*.0,-sy),(sx-sh*1.2,-sy),(sx+.12,sy*.15),(sx+sh*.2,sy),(-sx+sh*1.2,sy),(-sx-.12,-sy*.15)]; n=len(vs); V=[(x,y,z_) for z_ in (z,z-d) for x,y in vs]; o=link(mesh(name,V,[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,n+i,n+(i+1)%n,(i+1)%n) for i in range(n)],[m],False)); md=o.modifiers.new('b','BEVEL'); md.width=.03; md.segments=3; o.parent=P; return o
    plate(tot/2+.34,.84,.30,-.02,.16,vi,'pl'); plate(tot/2+.42,.92,.30,-.10,.12,li,'pr'); hit=660
    P.rotation_mode='XYZ'
    for f in A.fr:
        q=f-hit; e=np.clip((q+7)/7,0,1); sz=(1+(1-e)**2*5+(.07*math.exp(-q*.35)*math.cos(q*1.1) if q>=0 else 0)+.0009*max(q,0)) if q>=-7 else 1e-4; P.scale=(sz,)*3; P.location=(0,0.66,0); P.rotation_euler=(-.10*math.cos(max(q,0)*.045)-(1-e)*.8,.16*math.sin((f-hit)*.05-.7),0)
        for a_ in('scale','location','rotation_euler'): P.keyframe_insert(a_,frame=f)
    A.cam(cam,lambda f:((0,0,11.8),(0,0,0),50,0,np.array([0,1.,0])),.25+0)
    A.text('UNLEASH THE SPEED.',680,11.8,.86,(0,-.130),mats=text_mats(WHITE,1.6),grow=.0004,depth=.10)
    ln=area((-7,2,3),(0,0,0),500,(1,1,1),.4,4); A.val(ln,'location',lambda f:-8+16*ss(662,690,f),0); area((0,-4,3),(0,0,0),120,MAGENTA,5,1); area((0,5,3),(0,0,0),160,(.7,.8,1),5,1)
    sparks(A,90,hit,(0,.4,-.2),(0,0,.0),(.16,.09,.05),glow('sk',(.5,1,.06),20),11,26,.014,.0008,1.0,2)
def s_close(a,b):
    """cierre sin marca: solo el lema; el tercio superior queda en negro para colocar un logotipo en edición"""
    sc,cam=new_scene('photo_studio_loft_hall',.55,rot=20,tint=(.8,.75,1.0),cam_bg=(0,0,0)); FOG.update(den=0); A=Anim(a,b)
    A.cam(cam,lambda f:((0,0,11.8),(0,0,0),50,0,np.array([0,1.,0])),.25)
    o=A.text('UNLEASH THE SPEED.',660,11.8,.86,(0,-.130),mats=text_mats(WHITE,1.6),grow=.0004,depth=.10)
    ln=area((-9,-1.4,2.2),(0,-1.1,0),420,LIME,.4,3); A.val(ln,'location',lambda f:-9+18*ss(676,694,f),0); area((0,-4,3),(0,-1.1,0),120,MAGENTA,5,1)
    sparks(A,70,660,(0,-1.1,-.2),(0,-.01,0),(.17,.035,.05),glow('sk',(.5,1,.06),20),11,20,.014,.0016,1.0,2)
SHOTS=[('streak',0,26,s_streak),('wheel',26,60,s_wheel),('ready',60,84,s_ready),('launch',84,100,s_launch),
 ('skywheel',100,115,s_sky_wheel),('skyside',115,135,s_sky_side),('faster',135,160,s_faster),('loopchase',160,177,s_loop_chase),('higher',177,196,s_higher),('further',196,220,s_further),
 ('city1',220,240,s_city1),('city2',240,260,s_city2),('mount1',260,281,s_mount1),('mount2',281,300,s_mount2),('tun1',300,316,s_tun1),('tun2',316,330,s_tun2),('fac1',330,350,s_fac1),('fac2',350,370,s_fac2),('des1',370,391,s_des1),('des2',391,410,s_des2),
 ('app1',410,432,s_app1),('app2',432,450,s_app2),('slow',450,530,s_slow),('land',530,550,s_land),
 ('mloop',550,560,s_m_loop),('mdes',560,570,s_des3),('mwheel',570,580,s_m_wheel),('mcity',580,590,s_city3),('mmount',590,600,s_mount3),('mfac',600,610,lambda a,b:s_fac2(a,b,1)),('mtun',610,620,s_tun3),
 ('final',620,654,s_final),('logo',654,720,s_logo)]
if os.environ.get('TZ_CIERRE')=='sin_marca': SHOTS[-1]=('logo',654,720,s_close)
def setup(sc,w,h,spp,out):
    r=sc.render; r.engine='CYCLES'; c=sc.cycles; c.samples=spp; c.use_adaptive_sampling=True; c.adaptive_threshold=.03; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'
    for k,v in dict(denoising_prefilter='FAST',denoising_quality='BALANCED',max_bounces=5,diffuse_bounces=2,glossy_bounces=3,transmission_bounces=2,transparent_max_bounces=14,sample_clamp_indirect=4,sample_clamp_direct=40,caustics_reflective=False,caustics_refractive=False,use_light_tree=True,blur_glossy=.5).items():
        try: setattr(c,k,v)
        except Exception as e: print('opt',k,e)
    r.resolution_x=w; r.resolution_y=h; r.resolution_percentage=100; r.fps=24; r.use_motion_blur=True; r.motion_blur_shutter=.55; r.use_persistent_data=True; r.threads_mode='AUTO'
    i=r.image_settings; i.file_format='OPEN_EXR'; i.color_depth='16'; i.color_mode='RGB'; i.exr_codec='DWAA'; r.use_compositing=False; r.use_sequencer=False
if __name__=='__main__':
    import argparse; ap=argparse.ArgumentParser(); ap.add_argument('--shots',default='all'); ap.add_argument('--res',default='640x360'); ap.add_argument('--spp',type=int,default=8); ap.add_argument('--out',default=S+'/prev'); ap.add_argument('--n',type=int,default=0); ap.add_argument('--threads',type=int,default=0); ap.add_argument('--part',default='0/1'); ap.add_argument('--skip',default=''); a=ap.parse_args()
    w,h=map(int,a.res.split('x')); os.makedirs(a.out,exist_ok=True); want=None if a.shots=='all' else a.shots.split(',')
    for nm,f0,f1,fn in SHOTS:
        if (want and nm not in want) or nm in a.skip.split(','): continue
        fr=list(range(f0,f1)) if not a.n else [int(round(f0+(f1-1-f0)*(i+.5)/a.n)) for i in range(a.n)]
        pi,pn=map(int,a.part.split('/')); fr=[f for f in fr if f%pn==pi]
        fr=[f for f in fr if not os.path.exists(f'{a.out}/{f:04d}.exr')]
        if not fr: continue
        t0=time.time(); fn(f0,f1); sc=bpy.context.scene; setup(sc,w,h,a.spp,a.out); sc.render.motion_blur_shutter={'slow':.28,'ready':.4,'logo':.3}.get(nm,.55)
        if a.threads: sc.render.threads_mode='FIXED'; sc.render.threads=a.threads
        t1=time.time()
        for f in fr: sc.frame_set(f); sc.render.filepath=f'{a.out}/.tmp{f:04d}.exr'; bpy.ops.render.render(write_still=True); os.replace(sc.render.filepath,f'{a.out}/{f:04d}.exr')
        print(f'SHOT {nm} build {t1-t0:.1f}s render {(time.time()-t1)/len(fr):.2f}s/f x{len(fr)}',flush=True)

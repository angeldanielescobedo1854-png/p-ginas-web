"""Autos TURBAZO: diseños originales generados por parámetros (superficie S(x,v) + mapas horneados)."""
import bpy, bmesh, numpy as np, math, os
from scipy.interpolate import PchipInterpolator as P
from tz_mat import *
WORK=os.environ.get('TZ_WORK','/tmp/tz')
HL=2.2
def base_spec(**k):
    d=dict(name='rayo',wx=(1.34,-1.30),wr=(.405,.44),ww=(.34,.42),
      half=[(-2.2,.93),(-1.3,1.03),(-.5,.95),(.3,.92),(1.3,.99),(2.2,.88)],
      sill=[(-2.2,.36),(-1.6,.24),(0,.17),(1.6,.2),(2.2,.24)],
      belt=[(-2.2,.80),(-1.35,.90),(-.4,.76),(.5,.70),(1.3,.735),(1.9,.56),(2.2,.42)],
      deck=[(-2.2,.80),(-1.7,.84),(-1.0,1.02),(-.45,1.17),(.05,1.18),(.35,1.10),(1.0,.76),(1.5,.63),(2.0,.48),(2.2,.38)],
      gw=[(-2.2,.72),(-1.2,.70),(-.2,.78),(.6,.78),(1.3,.66),(2.2,.6)],
      rw=[(-2.2,.52),(-1.2,.44),(-.3,.54),(.2,.56),(.8,.60),(1.4,.45),(2.2,.42)],
      side=[(-.95,.86),(-.38,1.105),(.12,1.12),(.86,.80),(.2,.80)],
      wind=(.26,1.0),rear=(-1.32,-.62),
      col=MAGENTA,col2=(.02,.02,.025),acc=LIME,livery='bolt',wing='gt',spokes=10,rim='silver',blower=False,lift=0,flare=.045,fin=False,roofpod=False)
    d.update(k); return d
SPECS={
 'rayo':base_spec(),
 'toro':base_spec(name='toro',wx=(1.40,-1.28),wr=(.41,.46),ww=(.32,.46),
      half=[(-2.2,.95),(-1.3,1.04),(-.5,.96),(.3,.95),(1.3,.98),(2.2,.93)],
      belt=[(-2.2,.92),(-1.35,.99),(-.5,.86),(.4,.84),(1.4,.87),(2.0,.80),(2.2,.66)],
      deck=[(-2.2,.92),(-1.75,.96),(-1.2,1.08),(-.65,1.28),(-.2,1.31),(.1,1.25),(.62,.92),(1.4,.89),(2.0,.80),(2.2,.64)],
      side=[(-1.05,.97),(-.62,1.22),(-.1,1.24),(.52,.90),(-.1,.90)],wind=(.02,.60),rear=(-1.5,-.80),
      col=(.012,.10,.78),col2=(.9,.9,.92),acc=(.95,.95,.95),livery='stripes',wing='duck',spokes=5,rim='chrome',blower=True),
 'flecha':base_spec(name='flecha',wx=(1.42,-1.38),wr=(.40,.42),ww=(.36,.44),
      half=[(-2.2,1.0),(-1.3,1.06),(-.5,.93),(.3,.9),(1.4,1.04),(2.2,.98)],
      belt=[(-2.2,.72),(-1.38,.90),(-.5,.60),(.4,.54),(1.42,.84),(2.0,.52),(2.2,.34)],
      deck=[(-2.2,.70),(-1.4,.80),(-.8,1.0),(-.2,1.12),(.15,1.10),(.5,.93),(1.0,.60),(1.6,.48),(2.2,.30)],
      gw=[(-2.2,.6),(-1.2,.52),(-.2,.6),(.6,.6),(1.3,.55),(2.2,.6)],rw=[(-2.2,.40),(-1.2,.3),(-.3,.40),(.2,.42),(.8,.42),(1.4,.38),(2.2,.42)],
      side=[(-.62,.78),(-.22,1.05),(.14,1.06),(.72,.70),(.1,.70)],wind=(.17,.92),rear=(-3,-2.9),
      col=(.98,.60,.0),col2=(.015,.015,.02),acc=(.02,.02,.02),livery='split',wing='lmp',spokes=12,rim='black',fin=True),
 'brisa':base_spec(name='brisa',wx=(1.36,-1.30),wr=(.41,.41),ww=(.34,.36),
      half=[(-2.2,.92),(-1.3,1.02),(-.5,.94),(.3,.93),(1.3,1.01),(2.2,.9)],
      belt=[(-2.2,.90),(-1.35,.97),(-.4,.87),(.5,.83),(1.35,.86),(2.0,.70),(2.2,.55)],
      deck=[(-2.2,.92),(-1.95,1.12),(-1.4,1.33),(-.6,1.42),(-.1,1.41),(.2,1.34),(.85,.92),(1.5,.82),(2.0,.68),(2.2,.52)],
      side=[(-1.45,.97),(-1.2,1.24),(-.5,1.33),(-.02,1.33),(.72,.92),(-.1,.90)],wind=(.10,.82),rear=(-2.02,-1.5),
      col=(.0,.55,.58),col2=(.93,.93,.95),acc=MAGENTA,livery='slash',wing='roof',spokes=7,rim='white',roofpod=True),
 'forja':base_spec(name='forja',col=(.22,.02,.70),col2=(.02,.02,.025),acc=LIME,livery='slash',wing='lmp',spokes=5,rim='bronze',fin=True,
      deck=[(-2.2,.80),(-1.7,.84),(-1.0,.98),(-.35,1.14),(.15,1.15),(.45,1.05),(1.05,.76),(1.5,.63),(2.0,.48),(2.2,.38)],side=[(-.75,.86),(-.28,1.07),(.22,1.08),(.90,.80),(.2,.80)],wind=(.36,1.05)),
 'coyote':base_spec(name='coyote',wx=(1.42,-1.36),wr=(.56,.58),ww=(.44,.50),lift=.10,flare=.07,
      half=[(-2.2,.86),(-1.3,.98),(-.5,.93),(.3,.93),(1.3,.96),(2.2,.86)],
      sill=[(-2.2,.55),(-1.6,.42),(0,.26),(1.6,.40),(2.2,.48)],
      belt=[(-2.2,.98),(-1.35,1.03),(-.4,.92),(.5,.90),(1.35,.98),(2.0,.86),(2.2,.72)],
      deck=[(-2.2,.98),(-1.5,1.05),(-1.0,1.22),(-.55,1.42),(-.1,1.43),(.15,1.36),(.7,.98),(1.5,.93),(2.0,.84),(2.2,.70)],
      side=[(-.95,1.02),(-.6,1.30),(-.06,1.34),(.55,.98),(-.1,.97)],wind=(.05,.68),rear=(-1.35,-.78),
      col=(.72,.03,.02),col2=(.93,.90,.85),acc=(.02,.02,.02),livery='slash',wing='duck',spokes=6,rim='bronze',roofpod=True),
}
def ev(tab,x):
    a=np.array(sorted(tab)); return P(a[:,0],a[:,1])(np.clip(x,a[0,0],a[-1,0]))
VA=np.array([0,.09,.20,.33,.45,.64,.82,1.0])
def surf(sp,x,v):
    """x:[N] v:[M] -> puntos (N,M,3), lado +y"""
    W=ev(sp['half'],x); e=np.clip((np.abs(x)-1.55)/(HL-1.55),0,1)
    cap=(1-e**3.6)**(1/3.6)
    W=W*np.where(x>0,.60+.40*cap,.74+.26*cap)
    zs=ev(sp['sill'],x); zb=ev(sp['belt'],x); zd=ev(sp['deck'],x); gw=np.minimum(ev(sp['gw'],x),W*.86); rw=np.minimum(ev(sp['rw'],x),gw*.93)
    for wx,wr in zip(sp['wx'],sp['wr']):
        W=W+.035*np.exp(-((x-wx)/.45)**2); top=2*wr+.055+sp['lift']*.6+.075; zb=np.maximum(zb,0)+np.maximum(0,top-ev(sp['belt'],np.array([wx]))[0])*np.exp(-((x-wx)/.42)**4)
    zd=np.maximum(zd,zb-.26); mid=zs+(zb-zs)*.55
    waist=.045*np.exp(-((x+.15)/.75)**2)          # cintura cóncava entre ruedas
    pts=[(W*.93,zs),(W*.985,zs+.07),(W-waist,zs+(zb-zs)*.38),(W*.995,zs+(zb-zs)*.76),(gw+(W-gw)*.45,zb+.01),(gw*.62+rw*.38,zb*.55+zd*.45),(rw*.90,zd-.03),(0*W,zd+.012)]
    A=np.array([[p[0],p[1]] for p in pts])   # (8,2,N)
    Y=P(VA,A[:,0,:],axis=0)(v).T; Z=P(VA,A[:,1,:],axis=0)(v).T
    # cierre de punta y cola
    c=np.clip((np.abs(x)-(HL-.10))/.10,0,1); s=np.sqrt(np.clip(1-c**2,0,1)); zc=(zs+np.minimum(zb,zd))/2
    Z=zc[:,None]+(Z-zc[:,None])*(.55+.45*s)[:,None]
    X=np.repeat(x[:,None],len(v),1)
    return np.stack([X,Y,Z],-1)
def sm(d,w): return np.clip(.5-d/w,0,1)
def poly(px,py,pts,r=0.0):
    """distancia con signo a polígono"""
    pts=np.array(pts,float); d=np.full(px.shape,1e9); s=np.ones(px.shape); n=len(pts); j=n-1
    for i in range(n):
        ex,ey=pts[j]-pts[i]; wx=px-pts[i,0]; wy=py-pts[i,1]
        t=np.clip((wx*ex+wy*ey)/(ex*ex+ey*ey),0,1); d=np.minimum(d,(wx-ex*t)**2+(wy-ey*t)**2)
        c1=py>=pts[i,1]; c2=py<pts[j,1]; c3=ex*wy>ey*wx
        f=(c1&c2&c3)|(~c1&~c2&~c3); s=np.where(f,-s,s); j=i
    return s*np.sqrt(d)-r
BOLT=np.array([(.10,1),(.72,1),(.50,.60),(.92,.60),(.20,-.05),(.40,.42),(0,.42)])-[.46,.48]
def bake(sp):
    fn=f"{WORK}/car_{sp['name']}"
    nx,nv=3072,1024
    x=np.linspace(-HL,HL,nx); v=np.linspace(0,1,nv); p=surf(sp,x,v).astype(np.float32)
    X,Y,Z=p[...,0],p[...,1],p[...,2]
    N=np.cross(np.gradient(p,axis=0),np.gradient(p,axis=1)); N/=np.linalg.norm(N,axis=-1,keepdims=True)+1e-9
    if N[nx//2,-1,2]<0: N=-N
    ny,nz,nxn=N[...,1],N[...,2],N[...,0]
    a=.006; V=np.repeat(v[None],nx,0)
    col=np.empty(p.shape,np.float32); col[:]=sp['col']; c2=np.array(sp['col2']); ac=np.array(sp['acc'])
    def put(m,c): col[:]=col*(1-m[...,None])+np.array(c,np.float32)*m[...,None]
    zb=ev(sp['belt'],x)[:,None]
    L=sp['livery']; side=sm(V-.44,.01)
    if L=='bolt':
        put(sm(poly(X,Z,[(-2.3,.0),(-2.3,.42),(-.9,.44),(-.7,.30),(.9,.36),(1.1,.25),(2.3,.30),(2.3,0)]),a),c2)
        put(sm(np.abs(poly(X,Z,[(-2.3,.0),(-2.3,.42),(-.9,.44),(-.7,.30),(.9,.36),(1.1,.25),(2.3,.30),(2.3,0)])-.03)-.012,a),ac)
        put(sm(np.abs(Y-.20)-.075,a)*(V>.6),c2); put(sm(np.abs(Y-.30)-.010,a)*(V>.6),ac)
        q=BOLT*[.62,.42]+[-.05,.60]; put(sm(poly(X,Z,q),a)*side,(.95,.95,.95))
    elif L=='stripes':
        put(sm(np.abs(Y-.19)-.12,a)*(V>.55),c2); put(sm(np.abs(Y-.36)-.014,a)*(V>.55),c2)
        put(sm(np.abs(Z-.36)-.045,a)*side*(np.abs(X)<.86),c2)
    elif L=='split':
        put(sm(X-(-.35+.55*(Z-.5)),a),c2); put(sm(np.abs(X-(-.27+.55*(Z-.5)))-.02,a),(.95,.95,.95))
        put(sm(np.abs(X-(-.17+.55*(Z-.5)))-.02,a),(.95,.95,.95)); put(sm(Y-.10,a)*(V>.6)*(X>.6),c2)
    elif L=='slash':
        for k,(o,w,c) in enumerate([(-.95,.26,c2),(-.55,.07,ac),(-1.42,.09,c2),(-.38,.03,c2)]):
            put(sm(np.abs(X-o-.9*(Z-.55))-w,a),c)
        put(sm(np.abs(Y)-.16,a)*(V>.6)*(X>.3),c2)
    rough=np.full(X.shape,.30,np.float32); met=np.full(X.shape,.55,np.float32); coat=np.ones(X.shape,np.float32); em=np.zeros(p.shape,np.float32)
    lum=col.max(-1); met=np.where((col.min(-1)>.8)|(lum<.06),.0,met)
    def blk(m,c=(.012,.012,.014),r=.35,mt=0,ct=0):
        put(m,c)
        for arr,val in ((rough,r),(met,mt),(coat,ct)): arr[:]=arr*(1-m)+val*m
    # líneas de panel
    def line(d,w=.0065): blk(sm(np.abs(d)-w,a),(.004,.004,.004),.6)
    door=poly(X,Z,[(-.62,.26),(-.70,.80),(-.4,1.6),(.3,1.6),(.70,.74),(.62,.26)]); m=side; blk(sm(np.abs(door)-.0065,a)*m,(.004,.004,.004),.6)
    hood=poly(X,Y,[(1.06,-1),(1.06,.60),(1.95,.46),(1.95,-1)],.02); blk(sm(np.abs(hood)-.0065,a)*(V>.5),(.004,)*3,.6)
    # toma lateral, rejillas del cofre
    si=poly(X,Z,[(-.92,.40),(-.72,.68),(-.50,.60),(-.62,.40)],.015); blk(sm(si,a)*side,(.006,)*3,.7)
    for k in range(3): blk(sm(poly(X,Y,[(1.22+k*.13,.18),(1.30+k*.13,.18),(1.26+k*.13,.44),(1.18+k*.13,.44)],.008),a)*(V>.55),(.006,)*3,.7)
    # vidrios
    gl=(.010,.013,.018)
    sd=poly(X,Z,sp['side'],.02)*1.0; gs=sm(sd,a)*(V>.36)*(V<.86); tr=sm(np.abs(sd-.012)-.012,a)*(V>.36)*(V<.86)
    blk(tr,(.01,)*3,.3); blk(gs,gl,.04,0,1)
    x0,x1=sp['wind']; wy=ev(sp['rw'],x)[:,None]
    def topg(xa,xb):
        q=np.maximum(np.maximum(xa-X,X-xb),(.80-V)*1.6+.0)
        q=np.maximum(q,(.775-V)*1.6+.18*(X-xa)*0); blk(sm(np.abs(q-.014)-.014,a),(.01,)*3,.3); blk(sm(q,a),gl,.04,0,1)
    topg(x0,x1); topg(*sp['rear'])
    # frente: parrilla y faros
    fr=(X>1.6)
    zf=ev(sp['sill'],np.array([2.1]))[0]; zt=ev(sp['belt'],np.array([2.1]))[0]
    g=poly(Y,Z,[(-1,zf+.03),(.50,zf+.03),(.62,zf+.10),(.42,zf+(zt-zf)*.50),(-1,zf+(zt-zf)*.50)]); gm=sm(g,a)*(X>2.02)
    blk(gm,(.006,)*3,.6); hx=(np.sin(Y*95)*np.sin(Z*95)>.55)*gm; blk(hx*.9,(.10,)*3,.3,1)
    hl=poly(X,Y,[(1.62,.70),(1.98,.40),(2.12,.44),(1.98,.70),(1.72,.86)],.01); hm=sm(hl,a)*(V>.30)*fr; blk(hm,(.02,)*3,.05,0,1)
    bar=sm(np.abs(poly(X,Y,[(1.70,.72),(1.98,.47),(2.06,.50),(1.92,.69),(1.76,.80)]))-.008,a)*hm; em+=.6*bar[...,None]*np.array([.85,.95,1.0],np.float32)
    for cx,cy in ((1.84,.68),(1.95,.57)): em+=(sm(np.hypot(X-cx,Y-cy)-.030,a)*hm)[...,None]*np.array([.85,.95,1.],np.float32)
    # cola
    tz0=(ev(sp['belt'],np.array([-2.15]))[0]+ev(sp['sill'],np.array([-2.15]))[0])/2+.24
    bk=(X<-1.98)
    t=poly(Y,Z,[(-1,tz0-.21),(.80,tz0-.23),(.90,tz0-.07),(-1,tz0-.09)]); tm=sm(t,a)*bk; blk(tm,(.012,.006,.006),.1,0,1)
    tl=sm(np.abs(Z-(tz0-.15))-.016,a)*tm*(Y<.8); em+=tl[...,None]*np.array([1,.03,.05],np.float32)
    pass
    d=poly(Y,Z,[(-1,.2),(.62,.2),(.70,.44),(-1,.44)]); blk(sm(d,a)*bk,(.01,)*3,.6)
    blk(sm(V-.075,.004),(.012,)*3,.35)
    def save(arr,suf,srgb):
        import cv2
        im=arr.transpose(1,0,2)[::-1]
        if srgb: im=np.where(im<=.0031308,im*12.92,1.055*np.clip(im,1e-6,None)**(1/2.4)-.055)
        cv2.imwrite(f'{fn}_{suf}.png',(np.clip(im,0,1)*255+.5).astype(np.uint8)[...,::-1])
    save(col,'c',True); save(np.stack([rough,met,coat],-1),'o',False); save(em,'e',True)
    return fn
def link(o,col=None): (col or bpy.context.scene.collection).objects.link(o); return o
def mesh(name,vs,fs,mats=(),smooth=True,mi=None,uv=None):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(map(float,p)) for p in vs],[],[tuple(map(int,f)) for f in fs])
    for m in mats: me.materials.append(m)
    if mi is not None: me.polygons.foreach_set('material_index',np.asarray(mi,np.int32))
    if uv is not None:
        l=me.uv_layers.new(name='UVMap'); idx=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',idx); l.data.foreach_set('uv',np.asarray(uv,np.float32)[idx].ravel())
    me.polygons.foreach_set('use_smooth',[smooth]*len(me.polygons)); me.update(); return bpy.data.objects.new(name,me)
def apply(o):
    dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data=me; return o
def box(name,c,s,mat,bev=.01,rot=(0,0,0),taper=None):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); 
    for v in bm.verts:
        v.co.x*=s[0];v.co.y*=s[1];v.co.z*=s[2]
        if taper: taper(v.co)
    if bev: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bev,segments=3,affect='EDGES',profile=.5)
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    for p in me.polygons: p.use_smooth=True
    try: me.set_sharp_from_angle(angle=math.radians(35))
    except Exception: pass
    o=bpy.data.objects.new(name,me); o.location=c; o.rotation_euler=rot; return link(o)
def lathe(prof,n=96,axis='y'):
    """perfil [(radio, y)] cerrado o abierto -> verts, faces"""
    prof=np.array(prof); m=len(prof); a=np.linspace(0,2*np.pi,n,endpoint=False)
    vs=np.stack([np.outer(np.cos(a),prof[:,0]),np.repeat(prof[None,:,1],n,0),np.outer(np.sin(a),prof[:,0])],-1).reshape(-1,3)
    fs=[(i*m+j,i*m+j+1,((i+1)%n)*m+j+1,((i+1)%n)*m+j) for i in range(n) for j in range(m-1)]
    return vs,fs
def tube(pts,r,mat,name='tube',n=12):
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; s=cu.splines.new('POLY'); s.points.add(len(pts)-1)
    for q,p in zip(s.points,pts): q.co=(*map(float,p),1)
    cu.bevel_depth=r; cu.bevel_resolution=n//4; cu.use_fill_caps=True; cu.materials.append(mat); return link(bpy.data.objects.new(name,cu))
def join(objs,name):
    """une objetos (geometría evaluada, en espacio de mundo) en una malla"""
    dg=bpy.context.evaluated_depsgraph_get(); dg.update()
    bm=bmesh.new(); mats=[]
    for o in objs:
        me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world if o.parent else o.matrix_basis)
        mp=[]
        for m in me.materials:
            if m not in mats: mats.append(m)
            mp.append(mats.index(m))
        for p in me.polygons: p.material_index=mp[p.material_index] if mp else 0
        bm.from_mesh(me); bpy.data.meshes.remove(me)
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    for o in objs: bpy.data.objects.remove(o)
    return link(bpy.data.objects.new(name,me))
def paint_mat(fn,name,lights=14):
    m=bpy.data.materials.new(name); t=NT(m); uv=t.n('ShaderNodeUVMap').outputs[0]
    T=lambda s,c: t.n('ShaderNodeTexImage',image=img(f'{fn}_{s}.png',c),extension='EXTEND',inp={0:uv}).outputs[0]
    o=t.n('ShaderNodeSeparateColor',inp={0:T('o',False)}); c=T('c',True); e=T('e',True)
    # hojuela metálica fina
    co=t.n('ShaderNodeTexCoord').outputs['Object']; vo=t.n('ShaderNodeTexVoronoi',inp={'Vector':co,'Scale':420.0}).outputs['Color']
    fl=t.math('MULTIPLY',t.math('SUBTRACT',t.n('ShaderNodeSeparateColor',inp={0:vo}).outputs[0],.5),t.math('MULTIPLY',o.outputs[1],.35))
    r=t.math('ADD',o.outputs[0],fl)
    p=t.n('ShaderNodeBsdfPrincipled',inp={'Base Color':c,'Roughness':r,'Metallic':o.outputs[1],'Coat Weight':o.outputs[2],'Coat Roughness':.02,'Coat IOR':1.6,'Emission Color':e,'Emission Strength':lights})
    t.out(p.outputs[0]); return m
def wheel(sp,k,M):
    R=sp['wr'][k]; w=sp['ww'][k]/2; ri=R*.70
    objs=[]
    tp=[(ri,-w*.92),(ri+.015,-w),(R*.86,-w*1.04),(R*.955,-w*.98),(R*.99,-w*.86)]
    for g in (-.55,-.18,.18,.55): tp+=[(R,(g-.07)*w),(R-.018,(g-.055)*w),(R-.018,(g+.055)*w),(R,(g+.07)*w)]
    tp+=[(R*.99,w*.86),(R*.955,w*.98),(R*.86,w*1.04),(ri+.015,w),(ri,w*.92)]
    v,f=lathe(tp,160); objs.append(link(mesh('tire',v,f,[M['tire']])))
    st=[(R*.80,w*1.018+.002),(R*.80,w*1.034+.003),(R*.835,w*1.042+.003),(R*.835,w*1.03+.002)]
    v,f=lathe(st,120); objs.append(link(mesh('stripe',v,f,[M['stripe']])))
    rim=[(ri+.004,-w*.9),(ri-.03,-w*.88),(ri-.045,-w*.5),(ri-.05,w*.35),(ri-.028,w*.70),(ri-.022,w*.92),(ri+.002,w*1.0),(ri+.014,w*.985),(ri+.012,w*.92)]
    v,f=lathe(rim,128); objs.append(link(mesh('rim',v,f,[M['rimlip']])))
    n=sp['spokes']; tw=(2*math.pi/n)
    vs=[];fs=[]
    rs=np.linspace(.04,ri-.026,9); fork=n<=7
    for i in range(n):
        for sgn in ((-1,1) if fork else (0,)):
            b=len(vs)
            for q,r in enumerate(rs):
                t=q/(len(rs)-1); hw=(.020+.030*(1-t)**1.5) if not fork else (.017+.016*(1-t)); a=i*tw+sgn*tw*.24*t**1.2
                yo=w*(.60+.32*t**1.6)-.05*math.sin(math.pi*t)*0; th=.05-.02*t; ca,sa=math.cos(a),math.sin(a)
                for lx,ly in ((-hw,yo-th),(-hw*.98,yo-.012),(-hw*.55,yo),(hw*.55,yo),(hw*.98,yo-.012),(hw,yo-th)): vs.append((r*ca-lx*sa,ly,r*sa+lx*ca))
            for q in range(len(rs)-1):
                for j in range(6): fs.append((b+q*6+j,b+q*6+(j+1)%6,b+(q+1)*6+(j+1)%6,b+(q+1)*6+j))
    objs.append(link(mesh('spokes',vs,fs,[M['rim']],smooth=False)))
    v,f=lathe([(0,w*.70),(.030,w*.70),(.036,w*.665),(.036,w*.60),(.062,w*.60),(.088,w*.57),(.092,w*.3),(.0,w*.3)],48); objs.append(link(mesh('hub',v,f,[M['acc']])))
    for i in range(5):
        a=i*2*math.pi/5; v,f=lathe([(0,w*.655),(.009,w*.655),(.011,w*.64),(.011,w*.55)],6); v=v+np.array([.058*math.cos(a),0,.058*math.sin(a)]); objs.append(link(mesh('nut',v,f,[M['rimlip']],smooth=False)))
    W=join(objs,f"{sp['name']}_wheel{k}")
    try: W.data.set_sharp_from_angle(angle=math.radians(40))
    except Exception: pass
    # freno (no gira)
    v,f=lathe([(.07,-.004),(ri-.075,-.004),(ri-.075,.02),(.07,.02)],96); d=link(mesh('disc',v,f,[M['disc']]))
    aa=np.linspace(-.55,.55,12); vs=[];fs=[]
    for a in aa:
        for r,y in ((ri*.52,-.04),(ri*.52,.055),(ri-.058,.055),(ri-.058,-.04)): vs.append((r*math.cos(a),y,r*math.sin(a)))
    for i in range(11):
        for j in range(4): fs.append((i*4+j,i*4+(j+1)%4,(i+1)*4+(j+1)%4,(i+1)*4+j))
    fs+=[(0,1,2,3),(47,46,45,44)]
    c=link(mesh('caliper',vs,fs,[M['cal']],smooth=False)); B=join([d,c],f"{sp['name']}_brake{k}")
    return W,B
def tire_mat():
    m=bpy.data.materials.new('tire'); t=NT(m); co=t.n('ShaderNodeTexCoord').outputs['Object']
    s=t.n('ShaderNodeSeparateXYZ',inp={0:co}); ang=t.math('ARCTAN2',s.outputs[2],s.outputs[0]); rad=t.math('SQRT',t.math('ADD',t.math('MULTIPLY',s.outputs[0],s.outputs[0]),t.math('MULTIPLY',s.outputs[2],s.outputs[2])))
    ay=t.math('ABSOLUTE',s.outputs[1]); w=t.math('SINE',t.math('ADD',t.math('MULTIPLY',ang,44.0),t.math('MULTIPLY',ay,26.0)))
    tread=t.math('MULTIPLY',t.math('GREATER_THAN',w,.72),-1.0)
    ring=t.math('MULTIPLY',t.math('SINE',t.math('MULTIPLY',rad,420.0)),.10)
    b=t.n('ShaderNodeBump',inp={'Strength':1.0,'Distance':.012,'Height':t.math('ADD',tread,ring)})
    n=t.n('ShaderNodeTexNoise',inp={'Vector':co,'Scale':30.0}).outputs[0]
    p=t.n('ShaderNodeBsdfPrincipled',inp={'Base Color':(.016,.016,.018),'Roughness':t.math('ADD',.42,t.math('MULTIPLY',n,.25)),'Normal':b.outputs[0]}); t.out(p.outputs[0]); return m
RIMS={'silver':((.62,.63,.66),.22),'chrome':((.85,.85,.87),.06),'black':((.03,.03,.035),.25),'white':((.85,.85,.87),.35),'bronze':((.50,.26,.09),.24)}
def build(name,lights=14):
    """devuelve dict(root, body, wheels=[(steer,spin)], spec)"""
    sp=SPECS[name]; fn=bake(sp) if not os.path.exists(f'{WORK}/car_{name}_e.png') else f'{WORK}/car_{name}'
    rc,rr=RIMS[sp['rim']]; metal=0 if sp['rim']=='white' else 1
    M=dict(tire=tire_mat(),stripe=pbr('stripe',sp['acc'] if max(sp['acc'])>.1 else (.9,.9,.9),.5),rim=pbr('rim',rc,rr,metal,.4),rimlip=pbr('rimlip',(.80,.81,.84),.10,1),
      acc=pbr('hub',LIME if name!='rayo' else VIOLET,.3,.6,1),disc=pbr('disc',(.42,.42,.44),.28,1),cal=pbr('cal',LIME,.35,.1,1),
      blk=pbr('trim',(.012,.012,.014),.32,0,.3),carbon=pbr('carbon',(.02,.02,.023),.25,.2,1),chrome=pbr('chrome',(.82,.82,.85),.07,1),dark=pbr('inner',(.004,.004,.005),.8),
      tail=glow('tail',(1,.02,.04),lights*.9),amb=glow('pod',(.9,.95,1),lights*1.2),col=pbr('colr',sp['col'],.3,.5,1))
    pm=paint_mat(fn,'paint_'+name,lights)
    # malla
    nu,nv=300,72; th=np.linspace(-1,1,nu); x=HL*np.sin(th*np.pi/2)*.35+HL*th*.65; x[0]=-HL;x[-1]=HL
    v=np.linspace(0,1,nv); p=surf(sp,x,v); 
    R=p.copy(); L=p[:,::-1].copy(); L[...,1]*=-1
    ring=np.concatenate([R,L[:,1:]],1); m=ring.shape[1]
    vs=ring.reshape(-1,3); vv=np.concatenate([v,v[::-1][1:]]); uv=np.stack([np.repeat((x+HL)/(2*HL),m),np.tile(vv,nu)],-1)
    fs=[(i*m+j,(i+1)*m+j,(i+1)*m+j+1,i*m+j+1) for i in range(nu-1) for j in range(m-1)]; mi=[0]*len(fs)
    fs+=[(i*m+m-1,(i+1)*m+m-1,(i+1)*m,i*m) for i in range(nu-1)]; mi+=[1]*(nu-1)
    fs+=[tuple(range(m)),tuple((nu-1)*m+j for j in range(m-1,-1,-1))]; mi+=[0,0]
    body=link(mesh('body',vs,fs,[pm,M['dark']],True,mi,uv))
    bm=bmesh.new(); bm.from_mesh(body.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(body.data); bm.free()
    lift=sp['lift']; cut=[]
    for k in (0,1):
        for s in (1,-1):
            r=sp['wr'][k]+.055+lift*.25; vq,fq=lathe([(0,.62),(r,.62),(r,1.6),(0,1.6)],96); vq=vq*[1,s,1]+[sp['wx'][k],0,sp['wr'][k]+lift*.35]
            c=link(mesh('cut',vq,fq,[M['dark']])); b2=bmesh.new(); b2.from_mesh(c.data); bmesh.ops.remove_doubles(b2,verts=b2.verts,dist=1e-5); bmesh.ops.recalc_face_normals(b2,faces=b2.faces); b2.to_mesh(c.data); b2.free(); cut.append(c)
    for c in cut:
        md=body.modifiers.new('b','BOOLEAN'); md.operation='DIFFERENCE'; md.object=c; md.solver='EXACT'
        try: md.material_mode='TRANSFER'
        except Exception: pass
    bpy.context.view_layer.update(); apply(body)
    for c in cut: bpy.data.objects.remove(c)
    try: body.data.set_sharp_from_angle(angle=math.radians(50))
    except Exception: pass
    parts=[]
    # salpicaderas: siguen la superficie alrededor del arco
    vfine=np.linspace(0,.62,700)
    for k in (0,1):
        r=sp['wr'][k]+.052+lift*.25; zc=sp['wr'][k]+lift*.35; zs=ev(sp['sill'],np.array([sp['wx'][k]]))[0]
        a0=math.asin(np.clip((zs+.01-zc)/r,-1,1)); aa=np.linspace(a0,math.pi-a0,56); line=[]
        for a in aa:
            xx=sp['wx'][k]+r*math.cos(a); zz=zc+r*math.sin(a); q=surf(sp,np.array([xx]),vfine)[0]; i=np.argmin(np.abs(q[:,2]-zz)+(vfine>.5)*.02); line.append((a,q[i,1]))
        for s in (1,-1):
            vs=[];fs=[]; fl=sp['flare']
            prof=[(-.005,-.10),(-.005,fl*.75),(.010,fl),(.045,fl*.92),(.085,fl*.25),(.10,-.05)]
            for a,y in line:
                for dr,dy in prof: vs.append((sp['wx'][k]+(r+dr)*math.cos(a),s*(y+dy),zc+(r+dr)*math.sin(a)))
            n=len(prof)
            for i in range(len(line)-1):
                for j in range(n-1): fs.append((i*n+j,i*n+j+1,(i+1)*n+j+1,(i+1)*n+j))
            parts.append(link(mesh('flare',vs,fs,[M['carbon']])))
    zsF=ev(sp['sill'],np.array([2.0]))[0]; zsR=ev(sp['sill'],np.array([-2.0]))[0]
    if lift<.05:
        def tp(co):
            if co.x>0: co.y*=.70
        parts.append(box('split',(2.0,0,zsF-.02),(.66,1.92,.035),M['carbon'],.012,taper=tp))
        for s in (1,-1):
            parts.append(box('skirt',(0,s*.93,.17),(1.75,.12,.05),M['carbon'],.014)); parts.append(box('canard',(1.92,s*.80,zsF+.14),(.26,.16,.014),M['carbon'],.005,(s*.18,-.22,s*-.5)))
        for y in (-.5,-.25,0,.25,.5): parts.append(box('diff',(-2.06,y,zsR-.08),(.42,.022,.20),M['carbon'],.006))
    else:
        parts.append(box('skid',(2.10,0,zsF+.02),(.10,1.1,.24),M['chrome'],.03,(0,.5,0)))
        for yy in (-.42,-.14,.14,.42): parts.append(tube([(2.24,yy-.0,zsF+.36),(2.27,yy,zsF+.36)],.085,M['amb'],n=16)); parts.append(tube([(2.12,yy,zsF+.36),(2.245,yy,zsF+.36)],.10,M['blk'],n=16))
        parts.append(tube([(2.16,-.60,zsF+.24),(2.18,.60,zsF+.24)],.03,M['chrome']))
        for k in (0,1): parts.append(tube([(sp['wx'][k],-.8,sp['wr'][k]),(sp['wx'][k],.8,sp['wr'][k])],.07,M['blk']))
        for k in (0,1):
            for s in (1,-1): parts.append(tube([(sp['wx'][k]-.1,s*.62,sp['wr'][k]),(sp['wx'][k]-.02,s*.60,sp['wr'][k]+.22)],.05,M['cal'],n=16))
    for s in (1,-1):
        parts.append(tube([(-1.9,s*.30,zsR+.10),(-2.27,s*.30,zsR+.10)],.072,M['chrome'],n=16)); parts.append(tube([(-2.2,s*.30,zsR+.10),(-2.274,s*.30,zsR+.10)],.056,M['dark'],n=16))
        zb=ev(sp['belt'],np.array([.55]))[0]
        parts.append(box('mirror',(.62,s*1.03,zb+.17),(.13,.20,.10),M['col'],.035)); parts.append(tube([(.62,s*.86,zb+.03),(.62,s*.98,zb+.14)],.016,M['blk']))
    dz=lambda q: float(ev(sp['deck'],np.array([q]))[0])
    def foil(cx,cz,span,ch,mat):
        n=24; t=np.linspace(0,1,n); c=ch*(1-t); th=.16*ch*(2.97*np.sqrt(t)-1.26*t-3.52*t**2+2.84*t**3-1.0*t**4)/1.2
        lo=np.stack([cx+c,cz-th*.9-.05*np.sin(np.pi*t)+.10*(t-.4)*.9],-1); up=np.stack([cx+c,cz+th*.35-.05*np.sin(np.pi*t)+.10*(t-.4)*.9],-1); pr=np.concatenate([lo,up[::-1]]); m=len(pr)
        vs=[(q[0],y,q[1]) for y in (-span,span) for q in pr]; fs=[(j,(j+1)%m,m+(j+1)%m,m+j) for j in range(m)]+[tuple(range(m-1,-1,-1)),tuple(range(m,2*m))]
        o=link(mesh('foil',vs,fs,[mat])); o.data.set_sharp_from_angle(angle=math.radians(40)); return o
    wg=sp['wing']
    if wg in('gt','lmp'):
        cz=1.30 if wg=='gt' else 1.16; sp_=.94 if wg=='gt' else 1.02; cx=-2.30
        parts+= [foil(cx,cz,sp_,.44,M['carbon']),foil(cx-.10,cz+.08,sp_,.16,M['col'])]
        for s in (1,-1):
            parts.append(box('endp',(cx+.17,s*sp_,cz),(.60,.02,.24),M['col'],.008)); parts.append(box('strut',(cx+.32,s*.42,(cz+dz(-1.9))/2-.03),(.16,.022,cz-dz(-1.9)+.06),M['carbon'],.008,(0,-.18,0)))
    elif wg=='duck':
        parts.append(box('duck',(-2.10,0,dz(-2.1)+.05),(.30,1.56,.045),M['col'],.02,(0,.30,0)))
    elif wg=='roof':
        parts.append(foil(-2.28,1.36,.74,.52,M['col']))
        for s in (1,-1): parts.append(box('endp',(-2.02,s*.74,1.33),(.50,.02,.16),M['carbon'],.008))
    if sp['fin']:
        vs=[(-.55,0,1.0),(-2.1,0,.72),(-2.24,0,1.14),(-1.5,0,1.20)]; vs=[(a,y,c) for y in(-.012,.012) for a,b,c in vs]
        parts.append(link(mesh('fin',vs,[(0,1,2,3),(7,6,5,4)]+[(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)],[M['col']],False)))
    if sp['blower']:
        z=dz(1.3); parts+=[box('blow',(1.12,0,z+.09),(.52,.34,.20),M['chrome'],.03),box('scoop',(1.16,0,z+.27),(.40,.44,.15),M['carbon'],.04),box('mouth',(1.355,0,z+.275),(.03,.37,.10),M['dark'],.01)]
        for i in range(6): parts.append(box('rib',(.92+i*.08,0,z+.10),(.022,.38,.17),M['chrome'],.006))
        for s in (1,-1):
            for i in range(4): parts.append(tube([(.90-i*.15+.5,s*.93,.52),(.86-i*.15+.42,s*1.05,.44),(.6-i*.15+.42,s*1.08,.26)],.036,M['chrome']))
            parts.append(tube([(.95,s*1.08,.26),(-.72,s*1.09,.24),(-.80,s*1.12,.24)],.062,M['chrome'],n=16))
    if sp['roofpod']:
        z=dz(-.05)-.0
        parts.append(tube([(.06,-.5,z),(.06,.5,z)],.022,M['blk']))
        for yy in(-.36,-.12,.12,.36): parts+= [tube([(.0,yy,z+.05),(.11,yy,z+.05)],.075,M['blk'],n=16),tube([(.10,yy,z+.05),(.118,yy,z+.05)],.062,M['amb'],n=16)]
    B=join([body]+parts,'car_'+name)
    root=link(bpy.data.objects.new('root_'+name,None)); sus=link(bpy.data.objects.new('sus_'+name,None)); sus.parent=root; B.parent=sus; B.location.z=lift*.5
    wh=[]
    for k in (0,1):
        W,Br=wheel(sp,k,M)
        for s in (1,-1):
            st=link(bpy.data.objects.new('hubpiv',None)); st.parent=root; st.location=(sp['wx'][k],s*(sp['ww'][k]/2*-1+1.02+(.10 if lift else 0)),sp['wr'][k]); 
            if s<0: st.rotation_euler=(0,0,math.pi)
            w=link(W.copy()); w.parent=st; b=link(Br.copy()); b.parent=st
            wh.append((st,w,sp['wr'][k],s))
        bpy.data.objects.remove(W); bpy.data.objects.remove(Br)
    return dict(root=root,sus=sus,body=B,wheels=wh,spec=sp,mats=M,paint=pm)

"""Trayectorias, pista, animación, cámara, textos y escenarios."""
import bpy, bmesh, numpy as np, math
from mathutils import Vector, Matrix, Quaternion, noise as mn
import tz_mat as T
from tz_mat import *
from tz_car import mesh, link, box, tube, lathe, join, build
UP=np.array([0,0,1.])
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def nrm(v): v=np.asarray(v,float); return v/(np.linalg.norm(v)+1e-12)
def new_scene(hdr=None,strength=1.0,rot=0.0,fog=None,bg=None,tint=None,cam_bg=None):
    bpy.ops.wm.read_factory_settings(use_empty=True); T.clear()
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    FOG.update(col=(0,0,0),den=0.0,start=0.0)
    if fog: FOG.update(col=fog[0],den=fog[1],start=fog[2] if len(fog)>2 else 0)
    sc=bpy.context.scene; w=bpy.data.worlds.new('w'); sc.world=w; t=w.node_tree or (setattr(w,'use_nodes',True) or w.node_tree); t.nodes.clear()
    o=t.nodes.new('ShaderNodeOutputWorld'); b=t.nodes.new('ShaderNodeBackground'); t.links.new(b.outputs[0],o.inputs[0]); b.inputs[1].default_value=strength
    if hdr:
        c=t.nodes.new('ShaderNodeTexCoord'); m=t.nodes.new('ShaderNodeMapping'); m.inputs[2].default_value=(0,0,math.radians(rot)); e=t.nodes.new('ShaderNodeTexEnvironment')
        e.image=img(TEX+hdr+'_2k.hdr',False); e.image.colorspace_settings.name='Linear Rec.709'
        t.links.new(c.outputs[0],m.inputs[0]); t.links.new(m.outputs[0],e.inputs[0]); out=e.outputs[0]
        if tint:
            x=t.nodes.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; x.inputs[7].default_value=(*tint,1); t.links.new(out,x.inputs[6]); out=x.outputs[2]
        t.links.new(out,b.inputs[0])
        if cam_bg is not None:   # fondo visible distinto de la iluminación
            lp=t.nodes.new('ShaderNodeLightPath'); b2=t.nodes.new('ShaderNodeBackground'); b2.inputs[0].default_value=(*cam_bg,1); mx=t.nodes.new('ShaderNodeMixShader')
            t.links.new(lp.outputs['Is Camera Ray'],mx.inputs[0]); t.links.new(b.outputs[0],mx.inputs[1]); t.links.new(b2.outputs[0],mx.inputs[2]); t.links.new(mx.outputs[0],o.inputs[0])
    else: b.inputs[0].default_value=(*(bg or (0,0,0)),1)
    cam=link(bpy.data.objects.new('cam',bpy.data.cameras.new('cam'))); sc.camera=cam; cam.data.clip_end=6000; cam.data.clip_start=.02; cam.rotation_mode='QUATERNION'
    return sc,cam
def sun(d,e,col=(1,1,1),ang=1.0):
    l=bpy.data.lights.new('sun','SUN'); l.energy=e; l.color=col; l.angle=math.radians(ang); o=link(bpy.data.objects.new('sun',l)); o.rotation_euler=Vector(d).to_track_quat('-Z','Y').to_euler(); return o
def area(p,q,e,col,size,sy=None,parent=None):
    l=bpy.data.lights.new('area','AREA'); l.energy=e; l.color=col; l.size=size
    if sy: l.shape='RECTANGLE'; l.size_y=sy
    o=link(bpy.data.objects.new('area',l)); o.location=p; o.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler(); o.parent=parent; o.visible_camera=False; return o
# ---------- trayectoria ----------
class Path:
    DS=.25
    def __init__(s,p0=(0,0,0),head=0,ops=(),pitch=0):
        P=[np.array(p0,float)]; h=math.radians(head)
        F=np.array([[math.cos(h),math.sin(h),0],[-math.sin(h),math.cos(h),0],[0,0,1.]]); F=np.array(Matrix.Rotation(-math.radians(pitch),3,Vector(F[1])))@F.T; F=F.T; Fs=[F.copy()]; roll=[0.]; ds=s.DS; s.marks={}
        off=[np.zeros(3)]; base=np.zeros(3)
        def rot(F,ax,a): return np.array(Matrix.Rotation(a,3,Vector(ax)))@F.T
        for op in ops:
            k=op[0]; a0=len(P)
            if k=='F': L=op[1]; yaw=pit=0; bank=0; sh=0
            elif k=='Y': yaw=math.radians(op[1]); L=abs(yaw)*op[2]; pit=0; bank=math.radians(op[3] if len(op)>3 else 0)*(1 if op[1]>0 else -1); sh=0
            elif k=='P': pit=math.radians(op[1]); L=abs(pit)*op[2]; yaw=0; bank=0; sh=0
            elif k=='LOOP': pit=2*math.pi; L=pit*op[1]; yaw=0; bank=0; sh=op[2]
            elif k=='M': s.marks[op[1]]=(len(P)-1)*ds; continue
            n=max(1,int(round(L/ds))); lat=F[1].copy()
            for i in range(n):
                if k=='LOOP': # radio variable tipo clotoide: entrada amplia, cima cerrada
                    u=(i+.5)/n; da=pit/n*(1-.35*math.cos(2*math.pi*u))
                    F=rot(F,F[1],-da).T
                elif k=='P': u=(i+.5)/n; F=rot(F,F[1],-pit/n*(1-math.cos(2*math.pi*u))).T
                elif k=='Y': u=(i+.5)/n; F=rot(F,F[2],yaw/n*(1.0 if n<40 else 1-math.cos(2*math.pi*u)*.8)).T
                P.append(P[-1]+F[0]*ds); Fs.append(F.copy()); u=(i+1)/n
                roll.append(-bank*math.sin(math.pi*u)**.8 if bank else 0); off.append(base+lat*sh*float(ss(0,1,u)))
            base=off[-1].copy()
        s.P=np.array(P)+np.array(off); s.F=np.array(Fs); s.R=np.array(roll)
        k=np.ones(9)/9; s.R=np.convolve(np.pad(s.R,4,'edge'),k,'valid'); s.L=(len(P)-1)*ds
    def at(s,q):
        x=np.clip(q/s.DS,0,len(s.P)-1.001); i=int(x); f=x-i; p=s.P[i]*(1-f)+s.P[i+1]*f
        t=nrm(s.F[i,0]*(1-f)+s.F[i+1,0]*f); u=s.F[i,2]*(1-f)+s.F[i+1,2]*f; r=s.R[i]*(1-f)+s.R[i+1]*f
        l=nrm(np.cross(u,t)); u=np.cross(t,l); l2=l*math.cos(r)+u*math.sin(r); u2=np.cross(t,l2); return p,t,l2,u2
def track_mats(led=5):
    m=bpy.data.materials.new('track'); t=NT(m); uv=t.n('ShaderNodeSeparateXYZ',inp={0:t.n('ShaderNodeUVMap').outputs[0]}); s,y=uv.outputs[0],uv.outputs[1]
    ay=t.math('ABSOLUTE',y); ch=t.math('FRACT',t.math('DIVIDE',t.math('SUBTRACT',s,t.math('MULTIPLY',ay,-.9)),6.0))
    cv=t.math('MULTIPLY',t.math('LESS_THAN',ch,.11),t.math('LESS_THAN',ay,1.0)); ed=t.math('MULTIPLY',t.math('GREATER_THAN',ay,1.24),t.math('LESS_THAN',ay,1.32)); mk=t.math('MAXIMUM',cv,ed)
    col=t.mix(mk,(.27,.66,.008),(.10,.012,.40)); j=t.math('LESS_THAN',t.math('FRACT',t.math('DIVIDE',s,12.0)),.006); col=t.mix(j,col,(.02,.05,.0))
    ns=t.n('ShaderNodeTexNoise',inp={'Vector':t.n('ShaderNodeUVMap').outputs[0],'Scale':1.3,'Detail':6.0}).outputs[0]
    p=t.n('ShaderNodeBsdfPrincipled',inp={'Base Color':col,'Roughness':t.math('ADD',.16,t.math('MULTIPLY',ns,.22)),'Coat Weight':.7,'Coat Roughness':.05,'Emission Color':col,'Emission Strength':.03}); t.out(p.outputs[0])
    return [m,pbr('rail',(.20,.03,.75),.18,.75,1),pbr('rib',(.05,.05,.07),.35,.6),glow('led',(.45,1,.05),led)]
def track(path,a,b,mats,name='track',led=True,step=.5,ribs=True):
    n=max(2,int((b-a)/step)+1); sv=np.linspace(a,b,n); fr=[path.at(q) for q in sv]
    P=np.array([f[0] for f in fr]);Lq=np.array([f[2] for f in fr]);U=np.array([f[3] for f in fr]);Tq=np.array([f[1] for f in fr])
    V=[];Fc=[];M=[];UV=[]
    def sweep(prof,mi,closed=True):
        pr=np.array(prof,float); m=len(pr); b0=sum(len(v) for v in V)
        v=(P[:,None]+Lq[:,None]*pr[None,:,0,None]+U[:,None]*pr[None,:,1,None]).reshape(-1,3); V.append(v); UV.append(np.stack([np.repeat(sv,m),np.tile(pr[:,0],n)],-1))
        i,j=np.meshgrid(np.arange(n-1),np.arange(m if closed else m-1),indexing='ij'); i=i.ravel();j=j.ravel();k=(j+1)%m
        Fc.append(np.stack([i*m+j,(i+1)*m+j,(i+1)*m+k,i*m+k],-1)+b0); M.extend([mi]*len(i))
    e=.0
    sweep([(1.60,-.02),(1.60,-.12),(1.52,-.16),(-1.52,-.16),(-1.60,-.12),(-1.60,-.02),(-1.55,.0),(-.05,.0),(-.035,-.02),(.035,-.02),(.05,.0),(1.55,.0)],0)
    c=[(math.cos(q),math.sin(q)) for q in np.linspace(0,2*math.pi,10,endpoint=False)]
    for s in (1,-1):
        sweep([(s*1.70+.13*x,.07+.17*y) for x,y in c],1)
        if led: sweep([(s*1.70-.03,.232),(s*1.70+.03,.232),(s*1.70+.03,.252),(s*1.70-.03,.252)],3)
    sweep([(.16*x,-.36+.16*y) for x,y in c],1)
    if ribs:
        for q in np.arange(math.ceil(a/3)*3,b-.2,3.0):
            p,t,l,u=path.at(q); b0=sum(len(v) for v in V); cc=[(-1.6,-.14),(1.6,-.14),(.22,-.48),(-.22,-.48)]
            V.append(np.array([p+t*d+l*y+u*z for d in (-.12,.12) for y,z in cc])); UV.append(np.zeros((8,2))); fs=[(0,1,2,3),(7,6,5,4)]+[(i,4+i,4+(i+1)%4,(i+1)%4) for i in range(4)]
            Fc.append(np.array(fs)+b0); M.extend([2]*6)
    o=mesh(name,np.concatenate(V),np.concatenate(Fc),mats,True,M,np.concatenate(UV)); o.data.set_sharp_from_angle(angle=math.radians(35)); return link(o)
def pylons(path,ss_,ground,mat,mat2,w=.5):
    for q in ss_:
        p,t,l,u=path.at(q); h=p[2]-ground-.6
        if h<1 or u[2]<.88 or abs(t[2])>.5: continue
        box('py',(p[0],p[1],ground+h/2),(w,w*1.6,h),mat,.05,(0,0,math.atan2(t[1],t[0]))); box('pyt',(p[0],p[1],p[2]-.75),(w*1.8,2.6,.35),mat2,.08,(0,0,math.atan2(t[1],t[0])))
# ---------- animación ----------
def mat3(t,l,u): return Matrix([[t[i],l[i],u[i]] for i in range(3)])
class Anim:
    """evalúa f->pose por cuadro y lo graba como curvas lineales (así el motion blur es real)"""
    def __init__(s,f0,f1): s.fr=range(f0-1,f1+2)
    def pose(s,o,fn):
        o.rotation_mode='QUATERNION'; last=None
        for f in s.fr:
            p,m=fn(f); q=(m if isinstance(m,Matrix) else mat3(*m)).to_quaternion()
            if last and q.dot(last)<0: q.negate()
            last=q.copy(); o.location=p; o.rotation_quaternion=q; o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f)
    def val(s,o,prop,fn,idx=-1):
        for f in s.fr:
            v=fn(f)
            if idx>=0: getattr(o,prop)[idx]=v; o.keyframe_insert(prop,index=idx,frame=f)
            else: setattr(o,prop,v); o.keyframe_insert(prop,frame=f)
    def car(s,car,pose,dist,spin=.42,steer=lambda f:0,sq=lambda f:0,bounce=.012):
        """pose(f)->(p,(t,l,u)); dist(f)=distancia recorrida"""
        s.pose(car['root'],pose)
        rng=lambda f,k: mn.noise(Vector((f*.31,k*7.1,.3)))
        for f in s.fr:
            car['sus'].location=(0,0,bounce*rng(f,1)); car['sus'].rotation_euler=(.012*rng(f,2),sq(f)+.008*rng(f,3),0)
            car['sus'].keyframe_insert('location',frame=f); car['sus'].keyframe_insert('rotation_euler',frame=f)
        f0=s.fr[0]; rate={}
        for i,(st,w,r,sd) in enumerate(car['wheels']):
            w.rotation_mode='XYZ'; ang=0; prev=dist(f0)
            for f in s.fr:
                d=dist(f); da=(d-prev)/r; prev=d; lim=spin*2*math.pi; da=max(-lim,min(lim,da)) if abs(da)<lim*8 else lim; ang+=da   # tope estroboscópico: evita que la rueda "gire al revés"
                w.rotation_euler=(0,ang*sd,0); w.keyframe_insert('rotation_euler',index=1,frame=f)
                if i<2: st.rotation_euler[2]=(0 if sd>0 else math.pi)+steer(f); st.keyframe_insert('rotation_euler',index=2,frame=f)
            w.cycles.use_motion_blur=True; w.cycles.motion_steps=4
    def cam(s,cam,fn,shake=.0,fstop=0,focus=None):
        """fn(f)->(pos,target,lens[,roll])"""
        last=None; s.C={}
        for f in s.fr:
            r=fn(f); p,q,l=r[:3]; ro=r[3] if len(r)>3 else 0; p=np.asarray(p,float);q=np.asarray(q,float); upv=r[4] if len(r)>4 else UP
            d=nrm(q-p); n=lambda k,a=.55: mn.noise(Vector((f*a,k*13.7,1.7)))+.5*mn.noise(Vector((f*a*2.3,k*3.1,9.)))
            d=nrm(d+shake*np.array([n(1),n(2),n(3)])*.03); p=p+shake*.02*np.array([n(4),n(5),n(6)])
            rt=nrm(np.cross(d,upv)); u=np.cross(rt,d); ro+=shake*.008*n(7); rt,u=rt*math.cos(ro)+u*math.sin(ro),u*math.cos(ro)-rt*math.sin(ro)
            Q=mat3(rt,u,-d).to_quaternion()
            if last and Q.dot(last)<0: Q.negate()
            last=Q.copy(); cam.location=p; cam.rotation_quaternion=Q; cam.data.lens=l; s.C[f]=(p,rt,u,d,l)
            cam.keyframe_insert('location',frame=f); cam.keyframe_insert('rotation_quaternion',frame=f); cam.data.keyframe_insert('lens',frame=f)
            if fstop: cam.data.dof.focus_distance=float(np.linalg.norm(q-p)) if focus is None else float(focus(f)); cam.data.dof.keyframe_insert('focus_distance',frame=f)
        if fstop: cam.data.dof.use_dof=True; cam.data.dof.aperture_fstop=fstop
    def text(s,txt,hit,dist,frac=.92,off=(0,0),tilt=(0,0),mats=None,grow=.004,rise=5,out=None,depth=.16):
        """texto 3D anclado a cámara: entra de golpe en `hit`, rebota y sigue creciendo"""
        o,w,h=text3d(txt,mats,depth); o.rotation_mode='QUATERNION'; last=None
        for f in s.fr:
            p,rt,u,d,l=s.C[f]; W=36/l*dist; k=f-hit
            if k<-rise: sc=0.0; z=0;yw=0
            else:
                e=np.clip((k+rise)/rise,0,1)**2; sc=1+(1-e)*2.6+(.10*math.exp(-k*.55)*math.cos(k*1.5) if k>=0 else 0)+grow*max(k,0); yw=(1-e)*.9
                if out and f>=out: q_=min(1,(f-out)/8); sc=sc*(1-q_**1.6) if q_<1 else 0.0
            S=frac*W/w*sc; o.scale=(S,)*3 if sc else (1e-4,)*3
            m=mat3(rt,u,-d)@Matrix.Rotation(tilt[0]+yw,3,'Y')@Matrix.Rotation(tilt[1],3,'X'); q=m.to_quaternion()
            if last and q.dot(last)<0: q.negate()
            last=q.copy(); o.rotation_quaternion=q; o.location=p+d*dist+rt*off[0]*W+u*off[1]*W; o.hide_render=bool(sc==0)
            for a in ('scale','rotation_quaternion','location','hide_render'): o.keyframe_insert(a,frame=f)
        return o
def font(n='kanit'):
    p=f'{S}/fonts/{n}.ttf'; return next((f for f in bpy.data.fonts if f.filepath==p),None) or bpy.data.fonts.load(p)
def text_mats(face=(1,1,1),fs=2.2,side=MAGENTA,ss_=.6):
    return [glow('tf',face,fs,fog=False),pbr('tside',side,.18,.8,1,side,ss_,fog=False)]
def text3d(txt,mats=None,depth=.16):
    mats=mats or text_mats(); cu=bpy.data.curves.new('t','FONT'); cu.body=txt; cu.font=font(); cu.extrude=depth; cu.bevel_depth=.012; cu.bevel_resolution=2; cu.space_character=.94; cu.resolution_u=8
    o=link(bpy.data.objects.new('txt',cu)); bpy.context.view_layer.update(); me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    v=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',v); v=v.reshape(-1,3); lo,hi=v.min(0),v.max(0); v-= (lo+hi)/2; me.vertices.foreach_set('co',v.ravel()); me.materials.clear()
    for m in mats: me.materials.append(m)
    zmax=v[:,2].max()
    for p in me.polygons: p.material_index=0 if p.normal.z>.99 and v[p.vertices[0],2]>zmax-.004 else 1; p.use_smooth=False
    me.update(); return link(bpy.data.objects.new('txt',me)),float(hi[0]-lo[0]),float(hi[1]-lo[1])
def bolt3d(mat,mat2,depth=.1):
    from tz_car import BOLT
    n=len(BOLT); vs=[(x,y,z) for z in (depth,-depth) for x,y in BOLT]; fs=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
    o=mesh('bolt',vs,fs,[mat,mat2],False,[0,0]+[1]*n); bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4]); bm.to_mesh(o.data); bm.free(); return link(o)
# ---------- partículas ----------
def sparks(anim,n,t0,origin,vel,spread,mat,seed=0,life=14,size=.018,grav=.018,streak=1.0,emit=1,floor=None):
    r=np.random.default_rng(seed); me=None
    for i in range(n):
        tb=t0+int(r.integers(0,emit)); v=np.array(vel)+r.normal(0,1,3)*spread; lf=life*r.uniform(.5,1); org=np.array(origin(tb) if callable(origin) else origin)+r.normal(0,.06,3)
        if me is None:
            b=box('sp',(0,0,0),(1,.5,.5),mat,0); me=b.data; bpy.data.objects.remove(b)
        o=link(bpy.data.objects.new('sp',me)); o.rotation_mode='QUATERNION'
        for f in anim.fr:
            k=f-tb
            if k<0 or k>lf: o.scale=(1e-4,)*3; o.location=org
            else:
                V=v+np.array([0,0,-grav*2*k]); p=org+v*k+np.array([0,0,-grav*k*k])
                if floor is not None and p[2]<floor: p[2]=floor+(floor-p[2])*.3
                fa=1-k/lf; o.location=p; o.rotation_quaternion=Vector(V).to_track_quat('X','Z'); o.scale=(max(np.linalg.norm(V)*streak,.05),size*fa+.002,size*fa+.002)
            for a in ('location','rotation_quaternion','scale'): o.keyframe_insert(a,frame=f)
def puff_mat(col,name='puff',dens=.55,emit=.0):
    m=bpy.data.materials.new(name); t=NT(m); co=t.n('ShaderNodeTexCoord'); c=co.outputs['Generated']; r=t.n('ShaderNodeObjectInfo').outputs['Random']
    v=t.n('ShaderNodeVectorMath',operation='SUBTRACT',inp={0:c,1:(.5,.5,.0)}).outputs[0]; l=t.n('ShaderNodeVectorMath',operation='LENGTH',inp={0:v}).outputs['Value']
    ns=t.n('ShaderNodeTexNoise',noise_dimensions='4D',inp={'Vector':c,'W':t.math('MULTIPLY',r,50.0),'Scale':3.2,'Detail':5.0}).outputs[0]
    a=t.math('MULTIPLY',t.math('SMOOTHSTEP',l,.5) if False else t.math('MAXIMUM',t.math('SUBTRACT',1.0,t.math('MULTIPLY',l,2.05)),0.0),t.math('MAXIMUM',t.math('MULTIPLY',t.math('SUBTRACT',ns,.30),3.0),0.0))
    a=t.math('MINIMUM',t.math('MULTIPLY',a,dens),1.0); oc=t.n('ShaderNodeObjectInfo').outputs['Alpha']; a=t.math('MULTIPLY',a,oc)
    d=t.n('ShaderNodeBsdfDiffuse',inp={0:col}); tr=t.n('ShaderNodeBsdfTranslucent',inp={0:col}); ad=t.n('ShaderNodeAddShader',inp={0:d.outputs[0],1:tr.outputs[0]})
    if emit: ad=t.n('ShaderNodeAddShader',inp={0:ad.outputs[0],1:t.n('ShaderNodeEmission',inp={0:col,1:emit}).outputs[0]})
    t.out(t.n('ShaderNodeMixShader',inp={0:a,1:t.n('ShaderNodeBsdfTransparent').outputs[0],2:ad.outputs[0]}).outputs[0],False); return m
def puffs(anim,n,t0,origin,vel,mat,seed=0,emit=1,life=30,s0=.5,s1=3.0,spread=.05,drag=.10):
    r=np.random.default_rng(seed); me=mesh('q',[(-.5,-.5,0),(.5,-.5,0),(.5,.5,0),(-.5,.5,0)],[(0,1,2,3)],[mat]).data
    for i in range(n):
        tb=t0+(i*emit)//n; o=link(bpy.data.objects.new('puff',me)); o.rotation_mode='QUATERNION'; o.visible_shadow=False; org=np.array(origin(tb) if callable(origin) else origin)+r.normal(0,.15,3); v=np.array(vel(tb) if callable(vel) else vel)+r.normal(0,1,3)*spread; lf=life*r.uniform(.6,1); ro=r.uniform(0,6.28); w=r.uniform(-.03,.03); s=r.uniform(.7,1.3)
        for f in anim.fr:
            k=f-tb; p,rt,u,d,l=anim.C[f]
            if k<0 or k>lf: o.scale=(1e-4,)*3; al=0; k=0
            else: q=k/lf; sz=(s0+(s1-s0)*(1-(1-q)**2))*s; o.scale=(sz,)*3; al=min(1,(1-q)**1.2*1.2)
            o.location=org+v*(1-math.exp(-k*drag))/drag; o.color=(1,1,1,al); o.rotation_quaternion=(mat3(rt,u,-d)@Matrix.Rotation(ro+w*k,3,'Z')).to_quaternion()
            for a in ('location','rotation_quaternion','scale','color'): o.keyframe_insert(a,frame=f)
# ---------- escenarios ----------
def fbm(x,y,oct=6,seed=0,ridge=False,lac=2.03,gain=.5):
    r=np.random.default_rng(seed); out=np.zeros_like(x,float); a=1.0; f=1.0; prev=1.0
    for o in range(oct):
        G=r.uniform(0,2*np.pi,(256,256)); ox,oy=r.uniform(0,99,2); X=x*f+ox; Y=y*f+oy; xi=np.floor(X).astype(int); yi=np.floor(Y).astype(int); fx=X-xi; fy=Y-yi
        g=lambda i,j: np.cos(G[(xi+i)%256,(yi+j)%256])*(fx-i)+np.sin(G[(xi+i)%256,(yi+j)%256])*(fy-j)
        w=lambda t:t*t*t*(t*(t*6-15)+10); u,v=w(fx),w(fy); n=(g(0,0)*(1-u)+g(1,0)*u)*(1-v)+(g(0,1)*(1-u)+g(1,1)*u)*v
        if ridge: n=(1-np.abs(n)*2.2)**2; n=n*prev; prev=np.clip(n*1.4,0,1); out+=a*n
        else: out+=a*n*1.5
        a*=gain; f*=lac
    return out
def grid(fn,cx,cy,sx,sy,nx,ny,mats,name='terr'):
    x=np.linspace(cx-sx/2,cx+sx/2,nx); y=np.linspace(cy-sy/2,cy+sy/2,ny); X,Y=np.meshgrid(x,y,indexing='ij'); Z=fn(X,Y); v=np.stack([X,Y,Z],-1).reshape(-1,3)
    i,j=np.meshgrid(np.arange(nx-1),np.arange(ny-1),indexing='ij'); i=i.ravel();j=j.ravel(); return link(mesh(name,v,np.stack([i*ny+j,(i+1)*ny+j,(i+1)*ny+j+1,i*ny+j+1],-1),mats))
def cloudsea(z,cx=0,cy=0,size=2600,col=(.95,.93,.95),amp=26,shadow=(.42,.36,.55)):
    m=bpy.data.materials.new('cloud'); t=NT(m); g=t.n('ShaderNodeNewGeometry'); h=t.n('ShaderNodeSeparateXYZ',inp={0:g.outputs['Position']}).outputs[2]
    k=t.math('DIVIDE',t.math('SUBTRACT',h,z-amp*.5),amp*1.3,True); n=t.n('ShaderNodeTexNoise',inp={'Vector':g.outputs['Position'],'Scale':.05,'Detail':8.0}).outputs[0]
    b=t.n('ShaderNodeBump',inp={'Strength':.7,'Distance':9.0,'Height':n}); c=t.mix(k,shadow,col); d=t.n('ShaderNodeBsdfDiffuse',inp={0:c,'Normal':b.outputs[0]}); tr=t.n('ShaderNodeBsdfTranslucent',inp={0:c}); t.out(t.n('ShaderNodeMixShader',inp={0:.3,1:d.outputs[0],2:tr.outputs[0]}).outputs[0])
    return grid(lambda X,Y: z+amp*(np.abs(fbm(X/150,Y/150,6,3))*1.5+.6*fbm(X/420,Y/420,2,8)),cx,cy,size,size,420,420,[m],'clouds')
def boxes(cs,ss_,mats,mi=0,rnd=None,name='boxes',rots=None):
    """muchas cajas en una sola malla con atributo aleatorio por caja"""
    cs=np.array(cs,float);sz=np.array(ss_,float);n=len(cs); q=np.array([(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)])*.5
    v=q[None]*sz[:,None]
    if rots is not None: c,s=np.cos(rots)[:,None],np.sin(rots)[:,None]; v=np.stack([v[...,0]*c-v[...,1]*s,v[...,0]*s+v[...,1]*c,v[...,2]],-1)
    v=(v+cs[:,None]).reshape(-1,3); f=np.array([(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]); fs=(f[None]+np.arange(n)[:,None,None]*8).reshape(-1,4)
    o=mesh(name,v,fs,mats,False,np.repeat(np.full(n,mi) if np.isscalar(mi) else mi,6)); a=o.data.attributes.new('rnd','FLOAT','FACE'); r=np.random.default_rng(5).random(n) if rnd is None else rnd; a.data.foreach_set('value',np.repeat(r,6).astype(np.float32)); return link(o)
def window_mat(cols,s=3.0,dens=.5):
    m=bpy.data.materials.new('win'); t=NT(m); g=t.n('ShaderNodeNewGeometry'); p=t.n('ShaderNodeSeparateXYZ',inp={0:g.outputs['Position']}); n=t.n('ShaderNodeSeparateXYZ',inp={0:g.outputs['True Normal']}); r=t.n('ShaderNodeAttribute',attribute_name='rnd').outputs['Fac']
    side=t.math('LESS_THAN',t.math('ABSOLUTE',n.outputs[2]),.5); ux=t.math('ADD',t.math('MULTIPLY',p.outputs[0],t.math('ABSOLUTE',n.outputs[1])),t.math('MULTIPLY',p.outputs[1],t.math('ABSOLUTE',n.outputs[0])))
    U=t.math('MULTIPLY',ux,t.math('ADD',.55,t.math('MULTIPLY',r,.6))); Z=t.math('MULTIPLY',p.outputs[2],t.math('ADD',.42,t.math('MULTIPLY',r,.22)))
    cu,cz=t.math('FLOOR',U),t.math('FLOOR',Z); fu,fz=t.math('FRACT',U),t.math('FRACT',Z)
    w=t.math('MULTIPLY',t.math('MULTIPLY',t.math('GREATER_THAN',fu,.14),t.math('LESS_THAN',fu,.86)),t.math('MULTIPLY',t.math('GREATER_THAN',fz,.25),t.math('LESS_THAN',fz,.80)))
    wn=t.n('ShaderNodeTexWhiteNoise',noise_dimensions='3D',inp={'Vector':t.n('ShaderNodeCombineXYZ',inp={0:cu,1:cz,2:t.math('MULTIPLY',r,99.0)}).outputs[0]}).outputs[0]
    lit=t.math('MULTIPLY',t.math('GREATER_THAN',wn,t.math('SUBTRACT',1.0,t.math('MULTIPLY',t.math('ADD',r,.35),dens))),w); lit=t.math('MULTIPLY',lit,side); lit=t.math('MULTIPLY',lit,t.math('ADD',.25,t.math('MULTIPLY',t.math('FRACT',t.math('MULTIPLY',wn,37.0)),1.0)))
    c=t.ramp(t.math('FRACT',t.math('MULTIPLY',r,7.3)),[(i/len(cols),q) for i,q in enumerate(cols)],'CONSTANT')
    b=t.n('ShaderNodeBsdfPrincipled',inp={'Base Color':(.03,.035,.06),'Roughness':t.math('SUBTRACT',.45,t.math('MULTIPLY',w,.35)),'Metallic':.5,'Emission Color':c,'Emission Strength':t.math('MULTIPLY',lit,s)}); t.out(b.outputs[0]); return m
def snowrock(snow0=.62):
    m=bpy.data.materials.new('snowrock'); t=NT(m); g=t.n('ShaderNodeNewGeometry'); nz=t.n('ShaderNodeSeparateXYZ',inp={0:g.outputs['Normal']}).outputs[2]
    mp=t.n('ShaderNodeMapping',inp={0:g.outputs['Position'],3:(.022,)*3}).outputs[0]; tx=lambda n,s: t.n('ShaderNodeTexImage',image=img(TEX+n,s),projection='BOX',projection_blend=.3,inp={0:mp}).outputs[0]
    ns=t.n('ShaderNodeTexNoise',inp={'Vector':g.outputs['Position'],'Scale':.06,'Detail':8.0}).outputs[0]
    k=t.math('MULTIPLY',t.math('SUBTRACT',t.math('ADD',nz,t.math('MULTIPLY',t.math('SUBTRACT',ns,.5),.5)),snow0),9.0,True); c=t.mix(k,t.mix(.45,tx('rock_d.jpg',True),(.16,.17,.22)),(.86,.90,.97)); h=t.math('MULTIPLY',tx('rock_h.jpg',False),t.math('SUBTRACT',1.0,t.math('MULTIPLY',k,.85)))
    b=t.n('ShaderNodeBump',inp={'Strength':.9,'Distance':5.0,'Height':h}); p=t.n('ShaderNodeBsdfPrincipled',inp={'Base Color':c,'Roughness':.75,'Normal':b.outputs[0]}); t.out(p.outputs[0]); return m
def gear(R,w,n,mat,mat2,hole=.35):
    pr=[]
    for i in range(n):
        a=2*math.pi*i/n; d=2*math.pi/n
        for q,r in ((-.30,R*.90),(-.17,R),(.17,R),(.30,R*.90)): pr.append((r*math.cos(a+q*d),r*math.sin(a+q*d)))
    m=len(pr); r0=R*.74; inn=[(r0*x/math.hypot(x,z),r0*z/math.hypot(x,z)) for x,z in pr]; vs=[(x,y,z) for y in(-w/2,w/2) for x,z in pr]+[(x,y,z) for y in(-w/2,w/2) for x,z in inn]; fs=[]
    for i in range(m):
        j=(i+1)%m; fs+=[(i,j,m+j,m+i),(2*m+i,3*m+i,3*m+j,2*m+j),(i,2*m+i,2*m+j,j),(m+i,m+j,3*m+j,3*m+i)]
    o=link(mesh('gear',vs,fs,[mat],False)); ps=[o]; v,f=lathe([(R*.0,-w*.62),(R*.18,-w*.62),(R*.20,-w*.55),(R*.20,w*.55),(R*.18,w*.62),(0,w*.62)],48); ps.append(link(mesh('hub',v,f,[mat2],False)))
    for k in range(6): a=k*math.pi/3; ps.append(box('spk',(R*.47*math.cos(a),0,R*.47*math.sin(a)),(R*.60,w*.55,R*.13),mat,.04,(0,-a,0)))
    return join(ps,'gear')
def gate(R,mats,n=24):
    """portal monumental original: anillo segmentado con costillas y doble línea de luz"""
    dk,vi,led=mats; ps=[]; e=[]
    for i in range(n):
        a=2*math.pi*(i+.5)/n; c,s=math.cos(a),math.sin(a); w=2*math.pi*R/n
        big=i%3==0
        ps.append(box('g',(0,(R+.9)*c,(R+.9)*s),(3.2 if big else 2.2,w*.98,2.6 if big else 1.7),vi if big else dk,.12,(a-math.pi/2,0,0)))
        ps.append(box('g',(0,(R+2.6)*c,(R+2.6)*s),(1.2,w*.55,2.4 if big else 1.0),dk,.10,(a-math.pi/2,0,0)))
    for x in (-1.15,1.15): 
        v,f=lathe([(R-.06,x-.10),(R-.06,x+.10),(R+.10,x+.10),(R+.10,x-.10),(R-.06,x-.10)],128); o=link(mesh('l',v,f,[led])); o.rotation_euler=(0,0,-math.pi/2); e.append(o)
    v,f=lathe([(R+3.0,-.12),(R+3.0,.12),(R+3.2,.12),(R+3.2,-.12),(R+3.0,-.12)],128); o=link(mesh('l',v,f,[led])); o.rotation_euler=(0,0,-math.pi/2); e.append(o)
    return join(ps+e,'gate')

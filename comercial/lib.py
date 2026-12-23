"""Utilidades de escena (Blender/Cycles) y los dos productos: mando PULSO y consola LUMBRA ONE."""
import bpy, numpy as np, math, os, json
from mathutils import Vector, Matrix, Euler
from math import sin,cos,pi,radians,exp,tau
HERE=os.path.dirname(os.path.abspath(__file__))
A=os.path.join(HERE,'assets'); CACHE=os.environ.get('LUMBRA_CACHE',os.path.join(HERE,'cache'))
BLUE=(.012,.13,1.); ICE=(.35,.62,1.); EMBER=(1.,.27,.04); WHITE=(1,1,1)
clamp=lambda x,a=0.,b=1.:max(a,min(b,x)); lerp=lambda a,b,t:a+(b-a)*t
def ss(a,b,x): t=clamp((x-a)/(b-a)); return t*t*(3-2*t)
def eout(t,p=3): return 1-(1-clamp(t))**p
def ein(t,p=3): return clamp(t)**p
def eio(t,p=3):
    t=clamp(t); return .5*(2*t)**p if t<.5 else 1-.5*(2-2*t)**p
def keys(x,ks,e=lambda t:t*t*(3-2*t)):
    """interpola [(t,valor)...] con suavizado; valores escalares o tuplas"""
    if x<=ks[0][0]: return ks[0][1]
    for (a,va),(b,vb) in zip(ks,ks[1:]):
        if x<=b:
            t=e((x-a)/(b-a)); return tuple(lerp(p,q,t) for p,q in zip(va,vb)) if isinstance(va,tuple) else lerp(va,vb,t)
    return ks[-1][1]

def reset(f0,f1):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene; s.render.fps=24; s.frame_start=f0; s.frame_end=f1
    s.render.engine='CYCLES'; c=s.cycles; c.device='CPU'
    c.samples=48; c.use_adaptive_sampling=True; c.adaptive_threshold=.03
    c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'
    c.max_bounces=4; c.diffuse_bounces=2; c.glossy_bounces=3; c.transmission_bounces=4; c.transparent_max_bounces=12; c.volume_bounces=0
    c.caustics_reflective=False; c.caustics_refractive=False; c.sample_clamp_indirect=6; c.sample_clamp_direct=0; c.blur_glossy=.5
    c.use_animated_seed=True
    r=s.render; r.use_motion_blur=True; r.motion_blur_shutter=.5; r.use_persistent_data=True
    r.resolution_x=1920; r.resolution_y=1080; r.image_settings.file_format='OPEN_EXR'; r.image_settings.color_mode='RGB'; r.image_settings.color_depth='16'; r.image_settings.exr_codec='DWAA'
    r.film_transparent=False
    s.view_settings.view_transform='Standard'
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True
    w.node_tree.nodes['Background'].inputs[0].default_value=(0,0,0,1)
    return s
def link(o,p=None):
    bpy.context.scene.collection.objects.link(o)
    if p: o.parent=p
    return o
def empty(p=None): return link(bpy.data.objects.new('e',None),p)
def bake(o,path,fn,f0,f1,step=1):
    for f in range(f0-1,f1+2,step):
        v=fn(f)
        if '.' in path or '[' in path:
            base,_,at=path.rpartition('.'); t=o.path_resolve(base) if base else o
            setattr(t,at,v); t.keyframe_insert(at,frame=f)
        else: setattr(o,path,v); o.keyframe_insert(path,frame=f)
def bakeinput(sock,fn,f0,f1):
    for f in range(f0-1,f1+2): sock.default_value=fn(f); sock.keyframe_insert('default_value',frame=f)

# ---------- materiales ----------
class G:
    """mini constructor de nodos"""
    def __init__(s,name):
        s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.t.nodes.clear(); s.out=s.t.nodes.new('ShaderNodeOutputMaterial')
    def n(s,typ,_in=None,**k):
        n=s.t.nodes.new('ShaderNode'+typ)
        for a,b in k.items(): setattr(n,a,b)
        for a,b in (_in or {}).items(): s.set(n.inputs[a],b)
        return n
    def set(s,i,v):
        if isinstance(v,bpy.types.NodeSocket): s.t.links.new(v,i)
        elif isinstance(v,bpy.types.Node): s.t.links.new(v.outputs[0],i)
        else:
            if isinstance(v,tuple) and len(v)==3 and i.type=='RGBA': v=(*v,1)
            i.default_value=v
    def math(s,op,a,b=None,c=None,cl=False):
        n=s.t.nodes.new('ShaderNodeMath'); n.operation=op; n.use_clamp=cl
        for i,v in enumerate((a,b,c)):
            if v is not None: s.set(n.inputs[i],v)
        return n.outputs[0]
    def attr(s,name): return s.n('Attribute',attribute_name=name).outputs['Fac']
    def ramp(s,f,stops,interp='LINEAR'):
        n=s.n('ValToRGB',{0:f}); e=n.color_ramp.elements; n.color_ramp.interpolation=interp
        while len(e)<len(stops): e.new(.5)
        for q,(p,c) in zip(e,stops): q.position=p; q.color=(*c,1) if isinstance(c,tuple) else (c,c,c,1)
        return n.outputs[0]
    def mix(s,f,a,b):
        n=s.t.nodes.new('ShaderNodeMix'); n.data_type='RGBA'; s.set(n.inputs[0],f); s.set(n.inputs[6],a); s.set(n.inputs[7],b); return n.outputs[2]
    def mixs(s,f,a,b): return s.n('MixShader',{0:f,1:a,2:b}).outputs[0]
    def pbr(s,color=(.5,.5,.5),rough=.4,metal=0.,emit=None,est=0.,coat=0.,normal=None,spec=.5,**k):
        d={'Base Color':color,'Roughness':rough,'Metallic':metal,'Specular IOR Level':spec,'Coat Weight':coat,'Coat Roughness':.04}
        if emit is not None: d['Emission Color']=emit; d['Emission Strength']=est
        if normal is not None: d['Normal']=normal
        return s.n('BsdfPrincipled',{**d,**k}).outputs[0]
    def bump(s,h,st=.2,dist=.01,normal=None):
        d={'Height':h,'Strength':st,'Distance':dist}
        if normal is not None: d['Normal']=normal
        return s.n('Bump',d).outputs[0]
    def noise(s,scale,detail=4,rough=.5,vec=None,out=0,**k):
        d={'Scale':scale,'Detail':detail,'Roughness':rough}
        if vec is not None: d['Vector']=vec
        return s.n('TexNoise',d,**k).outputs[out]
    def img(s,name,vec=None,data=False,box=False):
        im=bpy.data.images.load(f'{A}/tex/{name}.jpg',check_existing=True)
        if data: im.colorspace_settings.name='Non-Color'
        n=s.n('TexImage',{0:vec} if vec is not None else None,image=im)
        if box: n.projection='BOX'; n.projection_blend=.25
        return n.outputs[0]
    def fog(s,sh,fog):
        """niebla por distancia (y altura) dentro del material: conserva bordes limpios con motion blur"""
        if not fog: return sh
        col,k,hz,hk=fog[:4]
        d=s.n('CameraData').outputs['View Distance']
        if hk:
            z=s.n('SeparateXYZ',{0:s.n('NewGeometry').outputs['Position']}).outputs[2]
            hf=s.math('EXPONENT',s.math('MULTIPLY',s.math('MAXIMUM',s.math('SUBTRACT',z,hz),0.),-hk))
            d=s.math('MULTIPLY',d,hf)
        f=s.math('SUBTRACT',1.,s.math('EXPONENT',s.math('MULTIPLY',d,-k)),cl=True)
        f=s.math('MULTIPLY',f,s.n('LightPath').outputs['Is Camera Ray'])
        return s.mixs(f,sh,s.n('Emission',{0:col,1:1.}))
    def done(s,sh,fog=None): s.set(s.out.inputs[0],s.fog(sh,fog)); return s.m
def emis(name,c,st,fog=None): g=G(name); return g.done(g.n('Emission',{0:c,1:st}).outputs[0],fog)
def simple(name,c,r=.4,m=0.,fog=None,bump=0,bs=200,**k):
    g=G(name); nn=g.bump(g.noise(bs,3,vec=g.n('TexCoord').outputs['Object']),bump,.002) if bump else None
    return g.done(g.pbr(c,r,m,normal=nn,**k),fog)

# ---------- mallas ----------
def mesh(name,v,f,mat=None,smooth=True,normals=None,attrs=None,parent=None):
    me=bpy.data.meshes.new(name); v=np.asarray(v,np.float32); f=np.asarray(f,np.int32); k=f.shape[1]
    me.vertices.add(len(v)); me.vertices.foreach_set('co',v.ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index',f.ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,f.size,k)); 
    me.update(calc_edges=True); me.polygons.foreach_set('use_smooth',np.full(len(f),smooth))
    for a,d in (attrs or {}).items(): me.attributes.new(a,'FLOAT','POINT').data.foreach_set('value',np.asarray(d,np.float32))
    if normals is not None: me.normals_split_custom_set_from_vertices(normals.tolist())
    me.validate(); 
    if mat: me.materials.append(mat)
    return link(bpy.data.objects.new(name,me),parent)
def sdfmesh(name,mat,scale=1.,parent=None):
    d=np.load(f'{CACHE}/{name}.npz'); at={k[2:]:d[k] for k in d.files if k.startswith('m_')}
    return mesh(name,d['v']*scale,d['f'],mat,True,d['n'],at,parent)
def lathe(name,prof,mat,seg=96,parent=None,closed=False,smooth=35):
    """revoluciona perfil [(r,z)] alrededor de z"""
    P=np.array(prof,float); n=len(P); a=np.linspace(0,tau,seg,endpoint=False)
    v=np.stack([np.outer(np.cos(a),P[:,0]),np.outer(np.sin(a),P[:,0]),np.tile(P[:,1],(seg,1))],-1).reshape(-1,3)
    f=[]
    for i in range(seg):
        j=(i+1)%seg
        for k in range(n if closed else n-1):
            l=(k+1)%n; f.append((i*n+k,j*n+k,j*n+l,i*n+l))
    o=mesh(name,v,f,mat,True,parent=parent); 
    bpy.context.view_layer.objects.active=o; o.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=1e-5); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
    if smooth: bpy.ops.object.shade_smooth_by_angle(angle=radians(smooth))
    o.select_set(False); return o
def rprof(R,h0,h1,b,n=6,r0=0.):
    """perfil de disco con canto redondeado: de (r0,h0) a (r0,h1)"""
    p=[(r0,h0)]+[(R-b+b*sin(t),h0+b-b*cos(t)) for t in np.linspace(0,pi/2,n)]+[(R-b+b*cos(t),h1-b+b*sin(t)) for t in np.linspace(0,pi/2,n)]+[(r0,h1)]
    return p
def torus(R,r,mat,parent=None,seg=160): return lathe('torus',[(R+r*cos(t),r*sin(t)) for t in np.linspace(0,tau,14,endpoint=False)],mat,seg,parent,True,0)
CUBE_V=np.array([(x,y,z) for z in (-.5,.5) for x,y in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))]); CUBE_F=np.array([(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
def box(size,mat,loc=(0,0,0),bev=0.,parent=None,seg=3):
    o=mesh('box',CUBE_V*np.array(size),CUBE_F,mat,bool(bev),parent=parent); o.location=loc
    if bev:
        o.data.set_sharp_from_angle(angle=radians(35)); m=o.modifiers.new('b','BEVEL'); m.width=bev; m.segments=seg; m.harden_normals=True
    return o
def boxes(items,mat,parent=None):
    """muchas cajas (size,loc) en una sola malla"""
    n=len(items); v=np.concatenate([CUBE_V*np.array(a)+np.array(l) for a,l in items]); f=np.concatenate([CUBE_F+8*i for i in range(n)]); return mesh('boxes',v,f,mat,False,parent=parent)
def shape2d(name,splines,ext,bev,mat,parent=None):
    c=bpy.data.curves.new(name,'CURVE'); c.dimensions='2D'; c.fill_mode='BOTH'; c.extrude=ext; c.bevel_depth=bev; c.bevel_resolution=3
    for pts in splines:
        s=c.splines.new('POLY'); s.points.add(len(pts)-1); s.use_cyclic_u=True
        for q,(x,y) in zip(s.points,pts): q.co=(x,y,0,1)
    if mat: c.materials.append(mat)
    return link(bpy.data.objects.new(name,c),parent)
def circ(R,cx=0,cy=0,n=180): return [(cx+R*cos(a),cy+R*sin(a)) for a in np.linspace(0,tau,n,endpoint=False)]
def light(kind,loc,target,power,color=WHITE,size=1.,sy=None,parent=None,spread=None):
    l=bpy.data.lights.new('l',kind); l.energy=power; l.color=color
    if kind=='AREA':
        l.size=size; 
        if sy: l.shape='RECTANGLE'; l.size_y=sy
        if spread: l.spread=spread
    elif kind=='SUN': l.angle=size
    else: l.shadow_soft_size=size
    o=link(bpy.data.objects.new('l',l),parent); o.location=loc; o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
def softbox(loc,target,w,h,c,st,parent=None):
    """panel emisivo visible sólo en reflejos, con caída suave en los bordes"""
    g=G('sb'); uv=g.n('SeparateXYZ',{0:g.n('TexCoord').outputs['UV']})
    e=1.
    for i in (0,1): e=g.math('MULTIPLY',e,g.math('SMOOTH_MIN',g.math('MULTIPLY',g.math('SUBTRACT',.5,g.math('ABSOLUTE',g.math('SUBTRACT',uv.outputs[i],.5))),5.),1.,.3))
    m=g.done(g.n('Emission',{0:c,1:g.math('MULTIPLY',e,st)}).outputs[0])
    bpy.ops.mesh.primitive_plane_add(size=1); o=bpy.context.object; o.scale=(w,h,1); o.location=loc; o.parent=parent
    o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('Z','Y').to_euler(); o.data.materials.append(m); o.visible_camera=False; o.select_set(False); return o

# ---------- texto 3D ----------
def textmat(name,front=(1,1,1),fst=1.15,edge=BLUE,est=5.,side=(.02,.05,.16),fog=None,dissolve=False):
    """cara blanca, bisel luminoso azul y costados metálicos; opcional: disolución por barrido (valor 'k')"""
    g=G(name); geo=g.n('TexCoord'); nz=g.n('SeparateXYZ',{0:geo.outputs['Normal']}).outputs[2]
    isf=g.math('GREATER_THAN',nz,.98); isb=g.math('MULTIPLY',g.math('GREATER_THAN',nz,.1),g.math('SUBTRACT',1.,isf))
    sh=g.pbr(side,.22,1.)
    sh=g.mixs(isb,sh,g.n('Emission',{0:edge,1:est}).outputs[0])
    sh=g.mixs(isf,sh,g.pbr(front,.35,0.,emit=front,est=fst))
    k=None
    if dissolve:
        k=g.n('Value'); k.outputs[0].default_value=-9
        x=g.n('SeparateXYZ',{0:geo.outputs['Object']}).outputs[0]
        nn=g.noise(5.,5,.7,vec=geo.outputs['Object'])
        d=g.math('SUBTRACT',g.math('ADD',x,g.math('MULTIPLY',g.math('SUBTRACT',nn,.5),2.2)),k)
        gone=g.math('LESS_THAN',d,0.); hot=g.math('MULTIPLY',g.math('LESS_THAN',d,.09),1.)
        sh=g.mixs(hot,sh,g.n('Emission',{0:(.12,.4,1.),1:22.}).outputs[0]); sh=g.mixs(gone,sh,g.n('BsdfTransparent').outputs[0])
    m=g.done(sh,fog); return (m,k.outputs[0]) if dissolve else m
def text(s,mat,size=1.,ext=.17,bev=.014,font='ArchivoXB',parent=None,align='CENTER',track=.96,line=.82):
    c=bpy.data.curves.new('t','FONT'); c.body=s; c.font=bpy.data.fonts.load(f'{A}/fonts/{font}.ttf',check_existing=True)
    c.size=size; c.extrude=ext*size; c.bevel_depth=bev*size; c.bevel_resolution=2; c.align_x=align; c.align_y='CENTER'; c.space_character=track; c.space_line=line; c.offset=-bev*size*.6; c.resolution_u=8
    if mat: c.materials.append(mat)
    o=link(bpy.data.objects.new('t',c),parent)
    dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); 
    q=bpy.data.objects.new('tx',me); link(q,parent); bpy.data.objects.remove(o)
    # centrar ópticamente
    v=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',v); v=v.reshape(-1,3); cc=(v.max(0)+v.min(0))/2; v-=cc if align=='CENTER' else (0,cc[1],0); me.vertices.foreach_set('co',v.ravel()); me.update()
    q['w']=float(np.ptp(v[:,0])); q['h']=float(np.ptp(v[:,1])); return q
def fitw(o,w): s=w/o['w']; o.scale=(s,s,s); return s

# ---------- cámara ----------
class Cam:
    def __init__(s,f0,f1,pos,look,lens=35,roll=0,focus=None,fstop=None,shake=0.):
        c=bpy.data.cameras.new('c'); s.o=o=link(bpy.data.objects.new('c',c)); bpy.context.scene.camera=o; c.clip_start=.01; c.clip_end=20000; c.sensor_width=36
        F=lambda v,f:v(f) if callable(v) else v
        rs=np.random.RandomState(f0+7); ph=rs.rand(6,3)*tau
        prev=None
        for f in range(f0-1,f1+2):
            p=Vector(F(pos,f)); l=Vector(F(look,f)); q=(l-p).to_track_quat('-Z','Y'); 
            sh=F(shake,f)
            n=[sum(sin(f*w+ph[i][j])*a for j,(w,a) in enumerate(((.9,.5),(2.1,.35),(4.3,.2)))) for i in range(3)]
            e=(q.to_matrix()@Matrix.Rotation(radians(F(roll,f))+n[2]*sh*.02,3,'Z')@Matrix.Rotation(n[0]*sh*.012,3,'X')@Matrix.Rotation(n[1]*sh*.012,3,'Y')).to_quaternion()
            if prev and prev.dot(e)<0: e.negate()
            prev=e.copy(); o.rotation_mode='QUATERNION'; o.location=p; o.rotation_quaternion=e; c.lens=F(lens,f)
            o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f); c.keyframe_insert('lens',frame=f)
            if fstop:
                c.dof.use_dof=True; c.dof.aperture_fstop=F(fstop,f); fc=F(focus,f); c.dof.focus_distance=(Vector(fc)-p).length if hasattr(fc,'__len__') else fc
                c.dof.keyframe_insert('focus_distance',frame=f); c.dof.keyframe_insert('aperture_fstop',frame=f)
def linearize():
    for a in bpy.data.actions:
        for l in a.layers:
            for st in l.strips:
                for cb in st.channelbags:
                    for fc in cb.fcurves:
                        for k in fc.keyframe_points: k.interpolation='LINEAR'
def camjson(path,f0,f1):
    """exporta la cámara (con subcuadros) para que el posproceso proyecte partículas en 3D"""
    s=bpy.context.scene; out={}
    for f in range(f0,f1+1):
        r=[]
        for sf in (-.25,.25):
            t=f+sf; b=math.floor(t); s.frame_set(b,subframe=t-b); c=s.camera; d=c.data
            r.append(dict(m=[list(x) for x in c.matrix_world.inverted()],lens=d.lens,foc=d.dof.focus_distance if d.dof.use_dof else 0,fs=d.dof.aperture_fstop))
        out[f]=r
    json.dump(out,open(path,'w'))

# ---------- PRODUCTOS ----------
def moon(R,phase,n=40):
    """glifo propio: fase lunar. phase -1..1"""
    a=np.linspace(-pi/2,pi/2,n); p=[(R*cos(t),R*sin(t)) for t in a]; q=[(R*cos(t)*phase,R*sin(t)) for t in a[::-1]][1:-1]; return p+q
def pulso(light_=1.):
    """mando PULSO: media luna de grafito con disco táctil, glifos de fases lunares"""
    k=.1; root=empty(); S=lambda *v:tuple(k*x for x in v)
    shell=G('pad'); m=shell.attr('seam'); tc=shell.n('TexCoord').outputs['Object']
    micro=shell.noise(900,2,vec=tc); vor=shell.n('TexVoronoi',{'Scale':62.,'Vector':tc},feature='DISTANCE_TO_EDGE').outputs[0]
    back=shell.math('LESS_THAN',m,0.)
    hb=shell.math('ADD',shell.math('MULTIPLY',micro,.25),shell.math('MULTIPLY',shell.math('MULTIPLY',shell.math('MINIMUM',vor,.12),9.),back))
    nn=shell.bump(hb,.35,.0012)
    col=shell.mix(back,(.70,.75,.84),(.012,.02,.055)); ro=shell.ramp(back,[(0,.27),(1,.42)]); me=shell.math('MULTIPLY',shell.math('SUBTRACT',1.,back),.3)
    body=shell.pbr(col,ro,me,normal=nn)
    glow=shell.math('LESS_THAN',shell.math('ABSOLUTE',m),.07)
    root['glow']=0; em=shell.n('Emission',{0:BLUE,1:16.*light_})
    shell.done(shell.mixs(glow,body,em.outputs[0]))
    sdfmesh('pad',shell.m,k,root)
    g=G('trg'); g.done(g.pbr((.02,.021,.026),.3,.6,coat=.3,normal=g.bump(g.noise(700,2,vec=g.n('TexCoord').outputs['Object']),.12,.001))); sdfmesh('trig',g.m,k,root)
    cop=simple('copper',(.95,.36,.14),.2,1.); blk=simple('blk',(.008,.009,.012),.42,0,bump=.25,bs=500); gl=simple('glass',(.004,.005,.008),.05,0,coat=1.)
    ring=emis('ring',BLUE,20*light_); ice=emis('ice',(.45,.68,1.),5.*light_)
    ZF=1.45-.36
    # disco táctil
    e=empty(root); e.location=S(0,CY_+4.95,.93)
    gg=G('touch'); t=gg.n('TexCoord').outputs['Object']; sp=gg.n('SeparateXYZ',{0:t}); r=gg.math('SQRT',gg.math('ADD',gg.math('POWER',sp.outputs[0],2.),gg.math('POWER',sp.outputs[1],2.)))
    rings=gg.math('LESS_THAN',gg.math('ABSOLUTE',gg.math('SUBTRACT',gg.math('FRACT',gg.math('MULTIPLY',r,42.)),.5)),.045)
    fall=gg.math('MULTIPLY',rings,gg.math('POWER',gg.math('MULTIPLY',r,3.7),3.))
    gg.done(gg.pbr((.004,.005,.009),.06,0,emit=BLUE,est=gg.math('MULTIPLY',fall,3.*light_),coat=1.))
    lathe('touch',[(x*k,z*k) for x,z in rprof(2.62,0,.52,.09)],gg.m,160,e)
    tr=torus(2.73*k,.045*k,ring,e); tr.location=S(0,0,.36)
    lg=logo2d(1.0*k,ice,.002,0.,e); lg.location=S(0,0,.525)
    for sx in (-1,1):
        # palancas
        ang=.66; e=empty(root); e.location=S(sx*R0_*sin(ang),CY_+R0_*cos(ang),ZF+zc_(ang)-.55); e['stick']=sx
        lathe('dome',[(x*k,z*k) for x,z in [(1.15*sin(t),-.55+1.15*cos(t)*.75) for t in np.linspace(0,1.45,16)]],blk,64,e)
        st=empty(e); STICKS.append(st); st.rotation_euler=(radians(-7),radians(6*sx),0)
        lathe('neck',[(x*k,z*k) for x,z in [(.42,.1),(.38,.6),(.5,.95),(.9,1.12)]],blk,64,st)
        cap=[(0,1.27),(.3,1.275),(.6,1.32),(.74,1.40),(.80,1.42),(.86,1.41),(.9,1.38)]; 
        lathe('cap',[(x*k,z*k) for x,z in cap],blk,96,st)
        lathe('rim',[(x*k,z*k) for x,z in [(.9,1.385),(.955,1.36),(.975,1.31),(.975,1.17),(.95,1.12),(.9,1.1)]],cop,128,st)
        for i in range(56):
            a=i*tau/56; b=box((.05*k,.035*k,.17*k),blk,S(.98*cos(a),.98*sin(a),1.24),0,st); b.rotation_euler=(0,0,a)
        tr=torus(1.13*k,.03*k,ring,e,96); tr.location=S(0,0,.47)
        # racimo
        ang=1.17; e=empty(root); e.location=S(sx*R0_*sin(ang),CY_+R0_*cos(ang),ZF+zc_(ang)-.16); e.rotation_euler=(0,radians(5*sx),0)
        lathe('well',[(x*k,z*k) for x,z in rprof(1.58,-.05,.02,.01)],blk,96,e)
        if sx>0:
            for i,ph in enumerate((-.999,-.45,.0,.55)):
                a=pi/2-i*pi/2; b=empty(e); b.location=S(.88*cos(a),.88*sin(a),0)
                lathe('btn',[(x*k,z*k) for x,z in [(.43,0),(.43,.26),(.415,.31),(.37,.345),(.25,.375),(.12,.388),(0,.392)]],gl,96,b)
                tr=torus(.455*k,.018*k,ring if i else emis('eb',EMBER,14),b,64); tr.location=S(0,0,.05)
                g2=shape2d('moon',[moon(.2*k,ph)],.0006,0,ice if i else emis('ei',(1.,.5,.2),6),b); g2.location=S(0,0,.392)
        else:
            for i in range(4):
                a0=i*pi/2; pts=[(1.36*k*cos(t),1.36*k*sin(t)) for t in np.linspace(a0-.62,a0+.62,24)]+[(.62*k*cos(t),.62*k*sin(t)) for t in np.linspace(a0+.42,a0-.42,14)]
                p=shape2d('dk',[pts],.13*k,.05*k,gl,e); p.location=S(0,0,.16)
                q=shape2d('dm',[[(1.2*k*cos(t),1.2*k*sin(t)) for t in np.linspace(a0-.3,a0+.3,16)]+[(1.13*k*cos(t),1.13*k*sin(t)) for t in np.linspace(a0+.3,a0-.3,16)]],.0006,0,ice,e); q.location=S(0,0,.342)
            lathe('nub',[(x*k,z*k) for x,z in rprof(.42,0,.3,.08)],cop,64,e)
    return root
STICKS=[]
CY_=-4.3;R0_=7.6
def zc_(a): return -1.7*ss(.8,1.9,a)
def logo2d(R,mat,ext=0.,bev=0.,parent=None,dot=None):
    """marca LUMBRA: anillo de eclipse de grosor variable + punto de brasa"""
    e=empty(parent); shape2d('eclipse',[circ(R),circ(R*.80,R*.115,R*.115)],ext,bev,mat,e)
    d=shape2d('spark',[circ(R*.115,R*.985*cos(pi/4),R*.985*sin(pi/4),64)],ext+R*.004,bev,dot or mat,e); return e
def lumbra(light_=1.):
    """consola LUMBRA ONE: eclipse vertical (1u=10cm). Cara mira a -Y; eje del disco = Y"""
    root=empty(); d=empty(root); d.location=(0,0,1.72); d.rotation_euler=(pi/2,0,0)
    g=G('ti'); tc=g.n('TexCoord').outputs['Object']; mp=g.n('Mapping',{0:tc,'Scale':(1.,60.,1.)})
    br=g.noise(9,4,vec=mp.outputs[0]); g.done(g.pbr((.10,.112,.135),g.ramp(br,[(.3,.24),(.7,.36)]),.95,normal=g.bump(g.noise(420,2,vec=tc),.06,.001)))
    gg=G('lens'); t=gg.n('TexCoord').outputs['Object']; sp=gg.n('SeparateXYZ',{0:t}); r=gg.math('SQRT',gg.math('ADD',gg.math('POWER',sp.outputs[0],2.),gg.math('POWER',sp.outputs[1],2.)))
    rg=gg.math('LESS_THAN',gg.math('ABSOLUTE',gg.math('SUBTRACT',gg.math('FRACT',gg.math('MULTIPLY',r,30.)),.5)),.025)
    gg.done(gg.pbr((.003,.004,.007),.07,0,emit=BLUE,est=gg.math('MULTIPLY',rg,gg.math('MULTIPLY',gg.math('POWER',gg.math('DIVIDE',r,1.3),8.),1.4*light_)),coat=1.))
    glow=emis('cg',BLUE,26*light_); emb=emis('ce',EMBER,60*light_); fin=simple('fin',(.03,.032,.04),.3,.9); dark=simple('dk',(.006,.007,.01),.5)
    off=.075
    inner=empty(d); inner.location=(off,off,0)
    prof=[(0,.335)]+[(1.27*x,.335-.075*x**2.6) for x in np.linspace(.1,.97,16)]+[(1.262,.235),(1.27,.2),(1.27,-.2),(1.262,-.235)]+[(1.27*x,-.335+.075*x**2.6) for x in np.linspace(.97,.1,16)]+[(0,-.335)]
    lathe('lens',prof,gg.m,256,inner)
    for z in (.232,-.232): t=torus(1.312,.016,glow,inner,256); t.location=(0,0,z)
    for z in (.21,-.21):
        c=shape2d('shell',[circ(1.55,n=300),circ(1.355,off,off,300)],.075,.028,g.m,d); c.location=(0,0,z)
    lathe('core',[(1.34,-.13),(1.44,-.13),(1.44,.13),(1.34,.13)],dark,200,d,True)
    t=torus(1.452,.008,glow,d,256)
    v=[];f=[]
    for i in range(260):
        a=i*tau/260; n=len(v)
        for rr,tt,zz in ((1.38,-1,-.125),(1.545,-1,-.125),(1.545,1,-.125),(1.38,1,-.125),(1.38,-1,.125),(1.545,-1,.125),(1.545,1,.125),(1.38,1,.125)):
            v.append((rr*cos(a)-tt*.0085*sin(a),rr*sin(a)+tt*.0085*cos(a),zz))
        f+=[tuple(n+q for q in w) for w in ((0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0))]
    mesh('fins',v,f,fin,False,parent=d)
    for z in (.31,-.31):
        a=pi/4; e=empty(d); e.location=(1.49*cos(a),1.49*sin(a),z)
        lathe('emb',rprof(.024,-.02,.008,.008),emb,48,e)
    b=box((1.5,.86,.17),g.m,(0,0,.085),.05,root,5); box((1.1,.6,.2),dark,(0,0,.2),.03,root)
    s=box((1.36,.004,.012),glow,(0,-.43,.055),0,root)
    lt=text('LUMBRA',emis('wl',(.75,.85,1.),1.6*light_),.06,.01,.0,'ArchivoXB',root,track=1.25); lt.location=(0,-.4315,.105); lt.rotation_euler=(pi/2,0,0)
    for x in (-.52,-.4): box((.07,.02,.024),dark,(x,-.425,.1),.008,root)
    return root

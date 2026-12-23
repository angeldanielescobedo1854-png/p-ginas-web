import bpy, math, random, numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion
W='/tmp/claude-0/s/286039422077/scratchpad/w/'
GREEN=(.010,.68,.075); FPS=24
def lin(h): h=h.lstrip('#'); return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 if int(h[i:i+2],16)>10 else int(h[i:i+2],16)/255/12.92 for i in(0,2,4))
def beat(f,div=12,k=5.): return math.exp(-k*((f%div)/div))           # golpe exponencial en cada negra
def ss(a,b,x): x=min(1,max(0,(x-a)/(b-a))); return x*x*(3-2*x)
def eo(a,b,x,p=3): x=min(1,max(0,(x-a)/(b-a))); return 1-(1-x)**p
def ei(a,b,x,p=3): x=min(1,max(0,(x-a)/(b-a))); return x**p
def back(a,b,x,s=1.7): x=min(1,max(0,(x-a)/(b-a)))-1; return 1+x*x*((s+1)*x+s)
def mix(a,b,t): return a+(b-a)*t
sc=None; F0=F1=0; FOG=None
def reset(f0,f1,world=(0,0,0),strength=1.,transparent=False,fog=None):
    global sc,F0,F1,FOG
    bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; F0,F1,FOG=f0,f1,fog
    sc.render.engine='CYCLES'; sc.frame_start,sc.frame_end=f0-2,f1+2; sc.render.fps=24
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; b=w.node_tree.nodes['Background']; b.inputs[0].default_value=(*world,1); b.inputs[1].default_value=strength
    c=sc.cycles; c.max_bounces=5; c.diffuse_bounces=1; c.glossy_bounces=3; c.transmission_bounces=3; c.transparent_max_bounces=6; c.use_adaptive_sampling=False
    c.caustics_reflective=c.caustics_refractive=False; c.sample_clamp_indirect=4; c.sample_clamp_direct=40; c.blur_glossy=.4
    c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'; c.denoising_prefilter='FAST'
    sc.render.film_transparent=transparent; sc.render.use_motion_blur=True; sc.render.motion_blur_shutter=.5; sc.render.use_persistent_data=True
    sc.view_settings.view_transform='Raw'; i=sc.render.image_settings; i.file_format='OPEN_EXR'; i.color_mode='RGBA'; i.color_depth='16'; i.exr_codec='ZIP'
    return sc
def link(o): sc.collection.objects.link(o); return o
FR=lambda: list(range(F0-2,F1+3))
def keys(idb,path,vals,frames=None):
    """vals: array (n,) o (n,k); un fotograma-clave por frame, interpolación lineal"""
    frames=frames or FR(); v=np.asarray(vals,float); v=v[:,None] if v.ndim==1 else v; scalar=np.asarray(vals).ndim==1
    ad=idb.animation_data or idb.animation_data_create()
    if not ad.action:
        a=bpy.data.actions.new(idb.name); s=a.slots.new(id_type=idb.id_type,name='s'); ad.action=a; ad.action_slot=s; a.layers.new('L').strips.new(type='KEYFRAME')
    cb=ad.action.layers[0].strips[0].channelbag(ad.action_slot,ensure=True)
    for i in range(v.shape[1]):
        if not scalar and np.ptp(v[:,i])<1e-7:
            getattr(idb,path)[i]=v[0,i]; continue
        fc=cb.fcurves.new(path,index=0 if scalar else i); k=fc.keyframe_points; k.add(len(frames))
        co=np.empty(2*len(frames),np.float32); co[0::2]=frames; co[1::2]=v[:,i]; k.foreach_set('co',co); k.foreach_set('interpolation',np.ones(len(frames),np.int32)); fc.update()
def anim(o,loc=None,rot=None,scale=None,vis=None):
    fr=FR()
    if loc: keys(o,'location',[loc(f) for f in fr])
    if rot: keys(o,'rotation_euler',[rot(f) for f in fr])
    if scale:
        v=[scale(f) for f in fr]; keys(o,'scale',[(x,x,x) if np.isscalar(x) else x for x in v])
    return o
def nval(M,name,fn): keys(M.node_tree,f'nodes["{name}"].outputs[0].default_value',np.array([fn(f) for f in FR()]))
def mat(name,col=(.8,.8,.8),rough=.35,metal=0,emit=0,ecol=None,coat=0,img=None,scale=None,bump=0,trans=0,fog=True,eimg=0,anim_e=None):
    M=bpy.data.materials.new(name); M.use_nodes=True; nt=M.node_tree; b=nt.nodes['Principled BSDF']; I=b.inputs
    I['Base Color'].default_value=(*col,1); I['Roughness'].default_value=rough; I['Metallic'].default_value=metal; I['Emission Color'].default_value=(*(ecol or col),1)
    I['Emission Strength'].default_value=emit; I['Coat Weight'].default_value=coat; I['Coat Roughness'].default_value=.04; I['Transmission Weight'].default_value=trans
    if anim_e: v=nt.nodes.new('ShaderNodeValue'); v.name='E'; nt.links.new(v.outputs[0],I['Emission Strength']); nval(M,'E',anim_e)
    if img:
        t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(W+'assets/'+img,check_existing=True); t.extension='EXTEND'
        tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); sx,sy=scale or (1,1)
        mp.inputs['Scale'].default_value=(1/sx,1/sy,1); mp.inputs['Location'].default_value=(.5,.5,0)
        nt.links.new(tc.outputs['Object'],mp.inputs[0]); nt.links.new(mp.outputs[0],t.inputs[0]); nt.links.new(t.outputs[0],I['Base Color'])
        if eimg: nt.links.new(t.outputs[0],I['Emission Color']); I['Emission Strength'].default_value=eimg
    if bump:
        n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=bump; r=nt.nodes.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value=.02; r.inputs['To Max'].default_value=.42; r.inputs['From Min'].default_value=.35; r.inputs['From Max'].default_value=.7
        tc=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'],n.inputs[0]); nt.links.new(n.outputs[0],r.inputs[0]); nt.links.new(r.outputs[0],I['Roughness'])
    if FOG and fog: addfog(M)
    return M
def addfog(M,k=1.):
    nt=M.node_tree; out=nt.nodes['Material Output']; src=out.inputs[0].links[0].from_socket; col,den,mx=FOG
    cd=nt.nodes.new('ShaderNodeCameraData'); m1=nt.nodes.new('ShaderNodeMath'); m1.operation='MULTIPLY'; m1.inputs[1].default_value=-den*k
    m2=nt.nodes.new('ShaderNodeMath'); m2.operation='EXPONENT'; m3=nt.nodes.new('ShaderNodeMath'); m3.operation='MULTIPLY_ADD'; m3.inputs[1].default_value=-mx; m3.inputs[2].default_value=mx
    e=nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value=(*col,1); x=nt.nodes.new('ShaderNodeMixShader')
    L=nt.links.new; L(cd.outputs['View Distance'],m1.inputs[0]); L(m1.outputs[0],m2.inputs[0]); L(m2.outputs[0],m3.inputs[0]); L(m3.outputs[0],x.inputs[0]); L(src,x.inputs[1]); L(e.outputs[0],x.inputs[2]); L(x.outputs[0],out.inputs[0])
def meshob(name,v,f,mats=(),smooth=False,mi=None):
    m=bpy.data.meshes.new(name); m.from_pydata(np.asarray(v).tolist(),[],np.asarray(f).tolist() if isinstance(f,np.ndarray) else f); m.update()
    for q in mats: m.materials.append(q)
    if mi is not None: m.polygons.foreach_set('material_index',np.asarray(mi,np.int32))
    if smooth: m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),bool))
    return link(bpy.data.objects.new(name,m))
def box(name,size,m,loc=(0,0,0),rot=(0,0,0)):
    x,y,z=[s/2 for s in size]; v=[(a*x,b*y,c*z) for a in(-1,1) for b in(-1,1) for c in(-1,1)]
    o=meshob(name,v,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],[m]); o.location=loc; o.rotation_euler=rot; return o
def curvemesh(cu,name,m,smooth=True):
    t=bpy.data.objects.new('t',cu); sc.collection.objects.link(t); dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(t.evaluated_get(dg)); bpy.data.objects.remove(t)
    me.name=name; me.materials.clear(); me.materials.append(m); o=link(bpy.data.objects.new(name,me)); 
    if smooth: me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool)); me.set_sharp_from_angle(angle=math.radians(40))
    return o
def rrect(name,w,h,d,r,m,bev=.02,n=10,res=3):
    """placa redondeada en el plano XY, grosor d en Z"""
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='2D'; cu.fill_mode='BOTH'; cu.extrude=max(0,d/2-bev); cu.bevel_depth=bev; cu.bevel_resolution=res; cu.offset=-bev
    pts=[(sx*(w/2-r)+r*math.cos(a0+math.pi/2*i/n),sy*(h/2-r)+r*math.sin(a0+math.pi/2*i/n)) for sx,sy,a0 in((1,1,0),(-1,1,math.pi/2),(-1,-1,math.pi),(1,-1,1.5*math.pi)) for i in range(n+1)]
    s=cu.splines.new('POLY'); s.points.add(len(pts)-1); s.use_cyclic_u=True
    for p,q in zip(s.points,pts): p.co=(*q,0,1)
    return curvemesh(cu,name,m)
def text(s,m,size=1,ext=.1,bev=.012,font='Wide',align='CENTER',sp=.95):
    cu=bpy.data.curves.new(s,'FONT'); cu.body=s; cu.font=bpy.data.fonts.load(W+f'fonts/Archivo{font}.ttf',check_existing=True); cu.size=size; cu.extrude=ext; cu.bevel_depth=bev; cu.bevel_resolution=2; cu.align_x=align; cu.space_character=sp; cu.resolution_u=6
    return curvemesh(cu,s,m)
def tube(pts,r,m,cyc=False,name='tube'):
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; cu.bevel_resolution=4; s=cu.splines.new('POLY'); s.points.add(len(pts)-1); s.use_cyclic_u=cyc
    for p,q in zip(s.points,pts): p.co=(*q,1)
    return curvemesh(cu,name,m)
def ring(R,r,m,n=96,name='ring'): return tube([(R*math.cos(i/n*2*math.pi),R*math.sin(i/n*2*math.pi),0) for i in range(n)],r,m,True,name)
def lathe(prof,m,n=96,name='lathe'):
    v=[(r*math.cos(j/n*2*math.pi),r*math.sin(j/n*2*math.pi),z) for r,z in prof for j in range(n)]; k=len(prof)
    f=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(k-1) for j in range(n)]
    o=meshob(name,v,f,[m],True); o.data.set_sharp_from_angle(angle=math.radians(40)); return o
def ball(r,m,sub=4,name='ball'):
    import bmesh; b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=sub,radius=r); me=bpy.data.meshes.new(name); b.to_mesh(me); b.free(); me.materials.append(m); me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool)); return link(bpy.data.objects.new(name,me))
def inst(o): return link(bpy.data.objects.new(o.name+'i',o.data))
def group(objs,name='g'):
    e=link(bpy.data.objects.new(name,None))
    for o in objs: o.parent=e
    return e
def area(loc,tgt,size,power,col=(1,1,1),sy=None,cam=False,e=None):
    l=bpy.data.lights.new('a','AREA'); l.size=size; l.energy=power; l.color=col
    if sy: l.shape='RECTANGLE'; l.size_y=sy
    o=link(bpy.data.objects.new('a',l)); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=cam
    if e: keys(l,'energy',np.array([power*e(f) for f in FR()]))
    return o
def camera(pos,tgt,lens=lambda f:35,roll=lambda f:0,focus=None,fstop=2.8,shake=0,ortho=None):
    c=bpy.data.cameras.new('cam'); o=link(bpy.data.objects.new('cam',c)); sc.camera=o; c.clip_end=2000; c.clip_start=.01; o.rotation_mode='QUATERNION'; L=[];Q=[];D=[];pq=None
    for f in FR():
        p=Vector(pos(f)); t=Vector(tgt(f)); 
        if shake: s=shake*beat(f,12,6); p=p+Vector((math.sin(f*2.1)*s,0,math.cos(f*2.7)*s))
        q=(t-p).to_track_quat('-Z','Y')@Quaternion((0,0,1),roll(f)); 
        if pq and q.dot(pq)<0: q.negate()
        pq=q.copy(); L.append(p); Q.append(q); D.append((Vector(focus(f))-p).length if focus else (t-p).length)
    keys(o,'location',np.array(L)); keys(o,'rotation_quaternion',np.array(Q)); keys(c,'lens',np.array([lens(f) for f in FR()],float))
    if ortho: c.type='ORTHO'; keys(c,'ortho_scale',np.array([ortho(f) for f in FR()],float))
    if fstop: c.dof.use_dof=True; c.dof.aperture_fstop=fstop; keys(c.dof.id_data,'dof.focus_distance',np.array(D))
    return o
def dot(r=.3,e=9): return ball(r,mat('dot',GREEN,.3,emit=e*.45,fog=False),4,"dot")

def island_x(o,k):
    """centro (x,y local) del k-ésimo glifo por orden horizontal"""
    me=o.data; n=len(me.vertices); pa=list(range(n))
    def fd(a):
        while pa[a]!=a: pa[a]=pa[pa[a]]; a=pa[a]
        return a
    for e in me.edges: a,b=fd(e.vertices[0]),fd(e.vertices[1]); pa[a]=b
    G={}
    for v in me.vertices: G.setdefault(fd(v.index),[]).append(v.co)
    B=sorted((min(c.x for c in g),max(c.x for c in g),min(c.y for c in g),max(c.y for c in g)) for g in G.values())
    return (B[k][0]+B[k][1])/2,(B[k][2]+B[k][3])/2

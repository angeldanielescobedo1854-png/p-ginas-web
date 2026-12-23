import bpy,math,json,os,sys
from mathutils import Vector,Matrix,Euler
import addon_utils
from config import *; from anim import *; import glyphs
def reset(world=(0,0,0),strength=1):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable('cycles')
    s=bpy.context.scene;s.render.engine='CYCLES'
    w=bpy.data.worlds.new('w');s.world=w;w.use_nodes=True
    b=w.node_tree.nodes['Background'];b.inputs[0].default_value=(*world,1);b.inputs[1].default_value=strength
    s.render.fps=FPS;s.frame_start=0;s.frame_end=FRAMES
    c=s.cycles;c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE'
    c.use_adaptive_sampling=True;c.adaptive_threshold=.02
    c.max_bounces=7;c.diffuse_bounces=2;c.glossy_bounces=4;c.transmission_bounces=6;c.transparent_max_bounces=8
    c.caustics_reflective=False;c.caustics_refractive=False;c.sample_clamp_indirect=6;c.blur_glossy=.6
    s.render.use_persistent_data=True
    s.render.use_motion_blur=True;s.render.motion_blur_shutter=.5
    s.view_settings.view_transform='Raw'
    return s
def link(o): bpy.context.scene.collection.objects.link(o);return o
def empty(n,loc=(0,0,0),parent=None):
    o=link(bpy.data.objects.new(n,None));o.location=loc;o.parent=parent;return o
def pr(name,base=(.8,.8,.8),metal=0,rough=.5,coat=0,coatr=.03,emis=None,es=0,trans=0,ior=1.45,alpha=1,spec=.5):
    m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];i=b.inputs
    i['Base Color'].default_value=(*base,1);i['Metallic'].default_value=metal;i['Roughness'].default_value=rough
    i['Coat Weight'].default_value=coat;i['Coat Roughness'].default_value=coatr;i['IOR'].default_value=ior
    i['Transmission Weight'].default_value=trans;i['Alpha'].default_value=alpha;i['Specular IOR Level'].default_value=spec
    if emis: i['Emission Color'].default_value=(*emis,1)
    i['Emission Strength'].default_value=es
    return m
def emit(name,col=(1,1,1),st=1,sample=True):
    m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree;n.nodes.clear()
    e=n.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(*col,1);e.inputs[1].default_value=st
    o=n.nodes.new('ShaderNodeOutputMaterial');n.links.new(e.outputs[0],o.inputs[0])
    if not sample: m.cycles.emission_sampling='NONE'
    return m
def setem(m,v,f=None):
    for n in m.node_tree.nodes:
        if n.type in('EMISSION','BSDF_PRINCIPLED'):
            s=n.inputs['Strength' if n.type=='EMISSION' else 'Emission Strength'];s.default_value=v
            if f is not None: s.keyframe_insert('default_value',frame=f)
def tinted(name,col,al):
    """cristal arquitectónico: barato y sin ruido"""
    m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree;n.nodes.clear()
    t=n.nodes.new('ShaderNodeBsdfTransparent');t.inputs[0].default_value=(*col,1)
    g=n.nodes.new('ShaderNodeBsdfGlossy');g.inputs['Roughness'].default_value=.01
    f=n.nodes.new('ShaderNodeFresnel');f.inputs[0].default_value=1.5
    mx=n.nodes.new('ShaderNodeMixShader');o=n.nodes.new('ShaderNodeOutputMaterial')
    n.links.new(f.outputs[0],mx.inputs[0]);n.links.new(t.outputs[0],mx.inputs[1]);n.links.new(g.outputs[0],mx.inputs[2]);n.links.new(mx.outputs[0],o.inputs[0])
    return m
def bbox(o):
    v=[o.matrix_world@Vector(c) for c in o.bound_box]
    return [min(p[i] for p in v) for i in range(3)],[max(p[i] for p in v) for i in range(3)]
class Car: pass
def _import(name,scale,z0,yc,subdiv):
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f'{MODELS}/{name}/scene.gltf')
    new=[o for o in bpy.data.objects if o not in before];bpy.context.view_layer.update()
    root=empty('CAR');ms=[]
    T=Matrix.Translation((0,0,z0))@Matrix.Scale(scale,4)@Matrix.Translation((0,-yc,0))
    for o in new:
        if o.type=='MESH':
            mw=T@o.matrix_world;o.parent=None;o.data.transform(mw);o.matrix_world=Matrix.Identity(4);ms.append(o)
            if mw.determinant()<0:o.data.flip_normals()
    for o in new:
        if o.type!='MESH': bpy.data.objects.remove(o)
    bpy.context.view_layer.update()
    c=Car();c.root=root;c.meshes=ms;c.wheels=[]
    return c
def _wheels(c,centers,r,skip=()):
    for k,ce in enumerate(centers):
        w=empty(f'W{k}',ce,c.root);w.rotation_mode='XYZ';c.wheels.append(w)
        for o in c.meshes:
            if o.parent or any(m.name.split('.')[0] in skip for m in o.data.materials if m): continue
            a,b=bbox(o)
            if a[1]>=ce[1]-r and b[1]<=ce[1]+r and a[2]>=ce[2]-r and b[2]<=ce[2]+r and (a[0]+b[0])*ce[0]>0 and min(abs(a[0]),abs(b[0]))>.5*abs(ce[0]):
                o.data.transform(Matrix.Translation(-Vector(ce)));o.parent=w
    for o in c.meshes:
        if not o.parent:o.parent=c.root
def repl(c,mp):
    for o in c.meshes:
        for i,m in enumerate(o.data.materials):
            if m and m.name in mp:o.data.materials[i]=mp[m.name]
def paint(name,col,metal=.35,rough=.28):
    return pr(name,col,metal,rough,coat=1,coatr=.015)
def roadster(col=(.42,.002,.006)):
    c=_import('tesla_roadster_2020',1.0,0,0,0)
    _wheels(c,[(.79,-1.535,.32),(-.79,-1.535,.32),(.80,1.385,.345),(-.80,1.385,.345)],.37,skip=('calipers',))
    M=c.m={}
    M['drl']=pr('drl',(.8,.8,.8),0,.2,emis=(.85,.93,1),es=0)
    M['main']=pr('main',(.8,.8,.8),0,.15,emis=(.9,.95,1),es=0)
    M['tail']=pr('tail',(.25,.0,.002),0,.15,coat=1,emis=(1,.012,.01),es=0)
    M['paint']=paint('rpaint',col)
    M['rim']=pr('rim',(.16,.16,.17),1,.2,coat=.6)
    M['blk']=pr('blk',(.008,.008,.009),0,.32)
    M['chrome']=pr('chr',(.75,.76,.78),1,.12)
    M['int']=pr('intm',(.018,.018,.02),0,.55)
    M['seat']=pr('seatm',(.62,.62,.62),0,.45)
    M['gl']=tinted('gl',(.5,.52,.55),0);M['gd']=tinted('gd',(.06,.06,.07),0);M['gc']=tinted('gc',(.93,.95,.97),0)
    M['cal']=pr('cal',(.5,.005,.008),.1,.25,coat=1)
    M['off']=pr('off',(.25,.08,.01),0,.2)
    repl(c,{'headlights_AHO':M['drl'],'headlights_main':M['main'],'Glass_rear_lights_main':M['tail'],'Glass_rear_lights_DHO':M['tail'],
     'car_main_paint':M['paint'],'Rims':M['rim'],'Metal_-_Black_rough':M['blk'],'chrome':M['chrome'],'interior':M['int'],'seats':M['seat'],
     'Glass_mid_tint':M['gl'],'Glass_Tint_max':M['gd'],'Glass_Clear':M['gc'],'calipers':M['cal'],'Glass_Amber':M['off'],'indicator_left':M['off'],'indicator_right':M['off']})
    for o in c.meshes:
        if o.data.materials and o.data.materials[0]==M['seat']:
            d=o.modifiers.new('s','SUBSURF');d.levels=d.render_levels=1
    return c
def model_s(col=(.006,.0065,.008)):
    import bmesh
    c=_import('tesla_model_s',.00912,16.316*.00912,19,0)
    k=.00912
    _wheels(c,[(95*k,(-154-19)*k,(24.6+16.3)*k),(-95*k,(-153-19)*k,(24.6+16.3)*k),(94*k,(179-19)*k,(24.6+16.3)*k),(-94*k,(179-19)*k,(24.6+16.3)*k)],.45)
    M=c.m={}
    M['paint']=pr('spaint',(.004,.0042,.005),0,.35,coat=1,coatr=.012,spec=.18)
    M['chrome']=pr('schr',(.8,.81,.83),1,.1);M['rim']=pr('srim',(.32,.33,.35),1,.2,coat=.5)
    M['gl']=tinted('sgl',(.035,.037,.04),0);M['gc']=tinted('sgc',(.9,.93,.96),0)
    M['blk']=pr('sblk',(.006,.006,.007),0,.3);M['int']=pr('sint',(.03,.03,.03),0,.6)
    M['drl']=pr('sdrl',(.8,.8,.8),0,.2,emis=(.85,.93,1),es=0)
    M['tail']=pr('stail',(.3,.002,.004),0,.12,coat=1,emis=(1,.012,.01),es=0)
    M['disc']=pr('sdisc',(.35,.35,.36),1,.3);M['cal']=pr('scal',(.5,.005,.008),.1,.25,coat=1)
    repl(c,{'material_9':M['paint'],'material_10':M['chrome'],'Rims':M['rim'],'glack':M['blk'] ,'flack':M['blk'],'emit':M['drl'],
      'material_6':M['tail'],'Material.006':M['disc'],'Material.008':M['cal'],'glass':M['gc'],'material':M['int'],'Material.003':M['tail']})
    for o in c.meshes:
        bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.0004);bm.to_mesh(o.data);bm.free()
        if o.data.has_custom_normals:
            bpy.context.view_layer.objects.active=o
            with bpy.context.temp_override(object=o,active_object=o):
                bpy.ops.mesh.customdata_custom_splitnormals_clear()
        o.data.shade_smooth()
        nm=o.data.materials[0].name if o.data.materials else ''
        body=nm in('spaint','schr','sgl','sgc','srim','sblk')
        o.data.set_sharp_from_angle(angle=math.radians(50 if nm=='spaint' else 38))
        if body or 'Material.007' in nm:
            # superficie de subdivisión con pliegues en las aristas vivas: siluetas y reflejos continuos
            cr=o.data.attributes.new('crease_edge','FLOAT','EDGE');sh=o.data.attributes.get('sharp_edge')
            if sh:
                import numpy as np
                b=np.zeros(len(o.data.edges),bool);sh.data.foreach_get('value',b);cr.data.foreach_set('value',(b*.85).astype(np.float32))
            d=o.modifiers.new('s','SUBSURF');d.levels=d.render_levels=2;d.boundary_smooth='PRESERVE_CORNERS'
    return c
def box(n,size,loc,mat,parent=None):
    x,y,z=[a/2 for a in size]
    me=bpy.data.meshes.new(n);v=[(i*x,j*y,k*z) for i in(-1,1) for j in(-1,1) for k in(-1,1)]
    me.from_pydata(v,[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]);me.materials.append(mat)
    o=link(bpy.data.objects.new(n,me));o.location=loc;o.parent=parent;return o
def plane(n,w,h,loc,rot,mat,parent=None):
    me=bpy.data.meshes.new(n);me.from_pydata([(-w/2,-h/2,0),(w/2,-h/2,0),(w/2,h/2,0),(-w/2,h/2,0)],[],[(0,1,2,3)])
    u=me.uv_layers.new();
    for l,c in zip(u.data,[(0,0),(1,0),(1,1),(0,1)]):l.uv=c
    me.materials.append(mat);o=link(bpy.data.objects.new(n,me));o.location=loc;o.rotation_euler=rot;o.parent=parent;return o
def softbox(n,w,h,loc,look,col=(1,1,1),power=100,cam=False):
    d=bpy.data.lights.new(n,'AREA');d.shape='RECTANGLE';d.size=w;d.size_y=h;d.color=col;d.energy=power
    o=link(bpy.data.objects.new(n,d));o.location=loc;aim(o,look);o.visible_camera=cam;return o
def aim(o,tgt): o.rotation_euler=(Vector(tgt)-Vector(o.location)).to_track_quat('-Z','Y').to_euler()
def camera():
    s=bpy.context.scene;d=bpy.data.cameras.new('cam');o=link(bpy.data.objects.new('cam',d));s.camera=o
    d.sensor_width=36;d.clip_start=.02;d.clip_end=3000;o.rotation_mode='QUATERNION';return o
def setcam(o,loc,tgt,lens,roll=0):
    o.location=loc;q=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y');o.rotation_quaternion=q@Euler((0,0,math.radians(roll))).to_quaternion();o.data.lens=lens
def dof(o,dist,f): o.data.dof.use_dof=True;o.data.dof.focus_distance=dist;o.data.dof.aperture_fstop=f
def bake(t0,t1,update,objs,cam,extra=(),pad=1):
    """fija claves por fotograma para que Cycles calcule motion blur real"""
    last=None
    for f in range(int(round(t0*FPS))-pad,int(round(t1*FPS))+pad+1):
        update(f/FPS)
        q=cam.rotation_quaternion
        if last and last.dot(q)<0: cam.rotation_quaternion=-q
        last=cam.rotation_quaternion.copy()
        cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f)
        cam.data.keyframe_insert('lens',frame=f)
        if cam.data.dof.use_dof: cam.data.dof.keyframe_insert('focus_distance',frame=f)
        for o in objs:
            for p in('location','rotation_euler','scale'):o.keyframe_insert(p,frame=f)
        for idb,path in extra: idb.keyframe_insert(path,frame=f)
def _acts():
    for a in bpy.data.actions:
        for l in a.layers:
            for st in l.strips:
                for cb in st.channelbags:yield from cb.fcurves
def linearize():
    for fc in _acts():
        for k in fc.keyframe_points:k.interpolation='LINEAR'
def camjson(shot,t0,t1):
    s=bpy.context.scene;cam=s.camera;out={}
    for f in range(int(round(t0*FPS)),int(round(t1*FPS))):
        r=[]
        for sub in(-.25,0,.25):
            g=f+sub;s.frame_set(math.floor(g),subframe=g-math.floor(g))
            r.append(dict(M=[list(x) for x in cam.matrix_world.inverted()],lens=cam.data.lens))
        out[f]=r
    os.makedirs(BASE+'/cam',exist_ok=True);json.dump(out,open(f'{BASE}/cam/{shot}.json','w'))
def text_reflectors(shot,strength=1.0):
    """copias emisivas de las letras, invisibles a cámara, que iluminan y se reflejan en carrocería y suelo"""
    from PIL import Image
    import numpy as np
    tx=TEXTS[shot];ls,W,H=glyphs.layout(tx);ya=math.radians(tx['yaw'])
    R=Vector((math.cos(ya),math.sin(ya),0));N=Vector((math.sin(ya),-math.cos(ya),0));res=[]
    for l in ls:
        im,rc=glyphs.mask(l['ch'],300);k=1000/300
        a=np.asarray(im,dtype=np.float32)/255;a=a[::-1]
        px=np.ones((*a.shape,4),np.float32);px[...,:3]=a[...,None]
        img=bpy.data.images.new('g_'+l['ch'],a.shape[1],a.shape[0],float_buffer=True);img.colorspace_settings.name='Non-Color';img.pixels.foreach_set(px.ravel())
        m=bpy.data.materials.new('L');m.use_nodes=True;n=m.node_tree;n.nodes.clear();m.cycles.emission_sampling='NONE'
        ti=n.nodes.new('ShaderNodeTexImage');ti.image=img;ti.extension='CLIP'
        e=n.nodes.new('ShaderNodeEmission');e.inputs[1].default_value=strength
        t=n.nodes.new('ShaderNodeBsdfTransparent');mx=n.nodes.new('ShaderNodeMixShader');o=n.nodes.new('ShaderNodeOutputMaterial')
        n.links.new(ti.outputs[0],mx.inputs[0]);n.links.new(t.outputs[0],mx.inputs[1]);n.links.new(e.outputs[0],mx.inputs[2]);n.links.new(mx.outputs[0],o.inputs[0])
        x0=l['x']+rc[0]*k*l['m'];x1=l['x']+rc[2]*k*l['m'];z0=l['z']+rc[1]*k*l['m'];z1=l['z']+rc[3]*k*l['m']
        ob=plane('T_'+l['ch'],x1-x0,z1-z0,(0,0,0),(math.pi/2,0,ya),m);ob.visible_camera=False
        ob['c']=((x0+x1)/2,(z0+z1)/2);ob['i']=l['i'];res.append(ob)
    O=Vector(tx['origin'])
    def upd(t):
        for ob in res:
            (dx,dn,dz),sc,al=letter_state(tx,ob['i'],len(ls),t);c=ob['c']
            ob.location=O+R*(c[0]+dx)+N*dn+Vector((0,0,c[1]+dz));k=al if al>0 else .0001;ob.scale=(k,k,k)
    return res,upd

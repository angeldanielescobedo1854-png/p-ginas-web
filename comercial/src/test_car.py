import sys,os; sys.path.insert(0,os.path.dirname(__file__))
import bpy,time,math; from tz_mat import *; import tz_car; from mathutils import Vector
import glob
for n in sys.argv[1].split(','):
  for f in glob.glob(S+f'/car_{n}_*'): os.remove(f)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
names=sys.argv[1].split(',')
sc.render.engine='CYCLES'; sc.cycles.samples=12; sc.cycles.use_denoising=True; sc.render.resolution_x=640; sc.render.resolution_y=360; sc.view_settings.view_transform='AgX'
w=bpy.data.worlds.new('w'); sc.world=w; t=w.node_tree; w.use_nodes=True; t=w.node_tree
e=t.nodes.new('ShaderNodeTexEnvironment'); e.image=img(TEX+'photo_studio_loft_hall_2k.hdr',False); e.image.colorspace_settings.name='Linear Rec.709'; t.links.new(e.outputs[0],t.nodes['Background'].inputs[0])
import bmesh
fl=tz_car.box('floor',(0,0,-.05),(60,60,.1),pbr('fl',(.05,.05,.06),.25),0)
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.lens=50
def look(p,q): cam.location=p; cam.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler()
for n in names:
    t0=time.time(); c=tz_car.build(n); print('build',n,time.time()-t0)
    for i,(p,q,l) in enumerate([((5.5,-4.6,1.7),(.1,0,.5),50),((-5.6,-4.4,2.2),(-.1,0,.55),50),((5.2,.6,2.0),(.6,0,.5),50)] if len(names)<3 else [((5.5,-4.6,1.7),(.1,0,.5),50)]):
        look(p,q); cam.data.lens=l; sc.render.filepath=f'{S}/t_{n}_{i}.png'; t0=time.time(); bpy.ops.render.render(write_still=True); print('r',time.time()-t0)
    for o in list(sc.collection.objects):
        if o not in (cam,fl): bpy.data.objects.remove(o)

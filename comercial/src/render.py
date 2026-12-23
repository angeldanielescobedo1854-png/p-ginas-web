"""uso: render.py TOMA [--still t1,t2] [--w 1920] [--spp 48] [--out dir]"""
import sys,argparse,os,time
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy
from config import *; import shots; from ioexr import compact; from lib import bake,linearize,camjson
a=argparse.ArgumentParser();a.add_argument('shot');a.add_argument('--still');a.add_argument('--w',type=int,default=1920);a.add_argument('--spp',type=int,default=48);a.add_argument('--out',default=BASE+'/frames');a.add_argument('--thr',type=float,default=.03);a.add_argument('--step',type=int,default=1);a.add_argument('--budget',type=float,default=1e9)
a=a.parse_args();T0=time.time()
t0,t1=SHOTS[a.shot];cam,up,objs,ex=shots.BUILD[a.shot]()
bake(t0,t1,up,objs,cam,ex);linearize()
s=bpy.context.scene;r=s.render;r.resolution_x=a.w;r.resolution_y=a.w*9//16;s.cycles.samples=a.spp;s.cycles.adaptive_threshold=a.thr;s.cycles.adaptive_min_samples=8
for o in objs:
    if o.name.startswith('W') and o.name[1:2].isdigit():
        o.cycles.motion_steps=4;
        for ch in o.children: ch.cycles.use_motion_blur=True;ch.cycles.motion_steps=4
s.cycles.use_light_tree=False;s.cycles.light_sampling_threshold=.03
if a.shot[:2] in('s3',) or a.shot=='s5a':
    s.cycles.max_bounces=5;s.cycles.diffuse_bounces=1;s.cycles.glossy_bounces=3
    for m in bpy.data.materials:m.cycles.emission_sampling='NONE'
vl=s.view_layers[0];vl.use_pass_cryptomatte_asset=True;vl.pass_cryptomatte_depth=4
vl.cycles.denoising_store_passes=False
r.image_settings.media_type='MULTI_LAYER_IMAGE';r.image_settings.file_format='OPEN_EXR_MULTILAYER';r.image_settings.color_depth='32';r.image_settings.exr_codec='ZIP'
os.makedirs(a.out,exist_ok=True);camjson(a.shot,t0,t1)
F=[int(round(float(x)*FPS)) for x in a.still.split(',')] if a.still else range(int(round(t0*FPS)),int(round(t1*FPS)),a.step)
print('BUILD',time.time()-T0,flush=True)
for f in F:
    p=f'{a.out}/{f:04d}.npz'
    if os.path.exists(p) and not a.still: continue
    if time.time()-T0>a.budget: print('BUDGET');sys.exit(3)
    t=time.time();s.frame_set(f);r.filepath=p[:-4]+'.tmp.exr';bpy.ops.render.render(write_still=True);compact(r.filepath,p);print('FRAME',a.shot,f,'%.1f'%(time.time()-t),flush=True)
print('DONE',a.shot,flush=True)

"""Uso: python render.py PLANO --out DIR [--frames a:b:paso] [--res 1600x900] [--spp 32] [--threads 2] [--exr]"""
import sys, os, argparse, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, scenes as S
a = argparse.ArgumentParser(); a.add_argument('shot'); a.add_argument('--out', required=True); a.add_argument('--frames'); a.add_argument('--res', default='1600x900'); a.add_argument('--spp', type=int, default=32); a.add_argument('--threads', type=int, default=2); a.add_argument('--noise', type=float, default=.04); a.add_argument('--fmt', default='PNG16'); a = a.parse_args()
t = time.time(); f0, n = S.build(a.shot); print(f'BUILD {a.shot} {time.time()-t:.1f}s', flush=True)
s = bpy.context.scene; r = s.render; c = s.cycles; r.engine = 'CYCLES'; c.device = 'CPU'; c.samples = a.spp; c.use_adaptive_sampling = True; c.adaptive_threshold = a.noise; c.adaptive_min_samples = 8
c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'FAST'
c.max_bounces = 8; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transmission_bounces = 8; c.transparent_max_bounces = 12; c.caustics_reflective = False; c.caustics_refractive = False; c.sample_clamp_indirect = 6; c.sample_clamp_direct = 0; c.use_light_tree = True
r.use_motion_blur = True; r.motion_blur_shutter = .5; r.use_persistent_data = True; r.threads_mode = 'FIXED'; r.threads = a.threads; r.fps = 24
r.resolution_x, r.resolution_y = map(int, a.res.split('x')); r.resolution_percentage = 100; s.view_settings.view_transform = 'Khronos PBR Neutral'; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'; r.image_settings.color_depth = '16' if a.fmt == 'PNG16' else '8'; r.image_settings.compression = 15
fr = range(n)
if a.frames: p = [int(x) if x else None for x in a.frames.split(':')]; fr = range(n)[slice(*p)] if len(p) > 1 else [p[0]]
os.makedirs(a.out, exist_ok=True)
for i in fr:
    p = os.path.abspath(f'{a.out}/{f0+i:04d}.png')
    if os.path.exists(p): continue
    t = time.time(); s.frame_set(f0+i+1); r.filepath = p+'.tmp.png'; bpy.ops.render.render(write_still=True); os.rename(p+'.tmp.png', p); print(f'F {a.shot} {f0+i} {time.time()-t:.1f}s', flush=True)

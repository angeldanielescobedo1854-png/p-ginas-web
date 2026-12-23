"""python render.py TOMA [--frames a,b,c] [--pct 100] [--spp 24] [--out dir]"""
import sys,argparse,time,os; from shots import *
ap=argparse.ArgumentParser(); ap.add_argument('shot'); ap.add_argument('--frames'); ap.add_argument('--pct',type=int,default=100); ap.add_argument('--spp',type=int,default=24); ap.add_argument('--out',default='frames'); ap.add_argument('--png',action='store_true'); ap.add_argument('--threads',type=int,default=0); a=ap.parse_args()
f0,f1,fn=SHOTS[a.shot]; s=reset(f0,f1); t=time.time(); fn(f0,f1); linearize(); os.makedirs(a.out,exist_ok=True); camjson(f'{a.out}/cam_{a.shot}.json',f0,f1)
s.render.resolution_percentage=a.pct; s.cycles.samples=a.spp
if a.threads: s.render.threads_mode='FIXED'; s.render.threads=a.threads
if a.png: s.render.image_settings.file_format='PNG'; s.view_settings.view_transform='AgX'
print('BUILD',a.shot,round(time.time()-t,1),flush=True)
for f in ([int(x) for x in a.frames.split(',')] if a.frames else range(f0,f1+1)):
    p=f'{a.out}/{f:04d}.'+('png' if a.png else 'exr')
    if os.path.exists(p) and not a.frames: continue
    t=time.time(); s.frame_set(f); s.render.filepath=p+'.tmp.'+p[-3:]; bpy.ops.render.render(write_still=True); os.replace(p+'.tmp.'+p[-3:],p); print('FRAME',f,round(time.time()-t,1),flush=True)

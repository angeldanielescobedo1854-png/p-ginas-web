import sys,os,time; sys.path.insert(0,os.path.dirname(__file__))
from shots import *
# uso: render.py preview|final carpeta ancho spp_mult hilos plano[:f1,f2,..] ...
mode,out,w,k,th=sys.argv[1],sys.argv[2],int(sys.argv[3]),float(sys.argv[4]),int(sys.argv[5]); os.makedirs(out,exist_ok=True)
for a in sys.argv[6:]:
    n,_,fs=a.partition(':'); f0,f1,spp,fn=SHOTS[n]; t=time.time(); hook=fn(f0,f1); s=L.sc; s.render.resolution_x,s.render.resolution_y=w,w*9//16; s.render.resolution_percentage=100; s.cycles.samples=max(1,int(spp*k)); s.render.threads_mode='FIXED'; s.render.threads=th
    print('BUILD',n,len(s.objects),round(time.time()-t,1),flush=True)
    for f in ([int(x) for x in fs.split(',')] if fs else range(f0,f1)):
        p=f'{out}/{f:04d}.exr'
        if mode=='final' and os.path.exists(p): continue
        t=time.time(); s.frame_set(f)
        if hook: hook(f)
        s.render.filepath=p+'.tmp.exr'; bpy.ops.render.render(write_still=True); os.replace(p+'.tmp.exr',p); print('F',n,f,round(time.time()-t,1),flush=True)

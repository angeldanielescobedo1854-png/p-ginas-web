"""Montaje y etalonaje. Uso: python post.py <frames 1440p> <still 4K png> <audio.wav> <salida.mp4> [ancho] [crf] [maxrate]"""
import sys, os, subprocess, math, numpy as np
from PIL import Image
fr, still, wav, out = sys.argv[1:5]; W = int(sys.argv[5]) if len(sys.argv) > 5 else 3840; crf = sys.argv[6] if len(sys.argv) > 6 else '17'; mr = sys.argv[7] if len(sys.argv) > 7 else '60M'; H = W*9//16; CUT, END = 664, 708
end = os.path.join(fr, f'end_{W}'); os.makedirs(end, exist_ok=True); im = Image.open(still).convert('RGB'); w, h = im.size
Y, X = np.mgrid[0:H, 0:W]; d = (X-Y*.45)/W
for f in range(CUT, END):   # acercamiento lento 2D sobre el still nativo + barrido de luz sobre la placa
    p = os.path.join(end, f'{f:04d}.png')
    if os.path.exists(p): continue
    t = (f-CUT)/(END-CUT); z = 1+.022*t*t*(1.5-.5*t); cw, ch = w/z, h/z; a = np.asarray(im.resize((W, H), Image.LANCZOS, box=((w-cw)/2, (h-ch)*.46, (w+cw)/2, (h-ch)*.46+ch))).astype(np.float32)
    c = -.25+1.35*((f-(CUT+4))/30.); a += (255-a)*(.16*np.exp(-((d-c)/.045)**2))[:, :, None]; Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(p, compress_level=1)
g = (f"[0:v]scale={W}:{H}:flags=lanczos+accurate_rnd,cas=0.35,format=gbrp[a];[1:v]format=gbrp[b];[a][b]concat=n=2:v=1[v];"
     f"[v]split[m][s];[s]scale={W//4}:{H//4},curves=all='0/0 0.62/0 1/1',gblur=sigma={W//160},scale={W}:{H}:flags=bicubic[bl];"
     f"[m][bl]blend=all_mode=screen:all_opacity=0.20,vignette=angle=PI/7.5:eval=init,eq=contrast=1.03:saturation=1.05,noise=alls=3:allf=t,fade=t=in:st=0:d=0.35,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[o]")
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-stats', '-framerate', '24', '-start_number', '0', '-t', str(CUT/24), '-i', os.path.join(fr, '%04d.png'), '-framerate', '24', '-start_number', str(CUT), '-i', os.path.join(end, '%04d.png'), '-i', wav,
    '-filter_complex', g, '-map', '[o]', '-map', '2:a', '-r', '24', '-frames:v', str(END), '-c:v', 'libx264', '-preset', 'medium', '-crf', crf, '-maxrate', mr, '-bufsize', '120M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '320k', '-movflags', '+faststart', out], check=True)

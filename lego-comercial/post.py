"""Montaje y etalonaje. Uso: python post.py <frames 1440p> <still 4K png> <audio.wav> <salida.mp4> [ancho] [crf] [maxrate]
Los fotogramas CUT..FIN se componen sobre el still nativo 4K: hasta LET siguen el temblor de camara y conservan las letras en movimiento del render; despues, acercamiento lento."""
import sys, os, subprocess, numpy as np
from multiprocessing import Pool
from PIL import Image
from scipy.ndimage import gaussian_filter, shift as nshift
fr, still, wav, out = sys.argv[1:5]; W = int(sys.argv[5]) if len(sys.argv) > 5 else 3840; crf = sys.argv[6] if len(sys.argv) > 6 else '17'; mr = sys.argv[7] if len(sys.argv) > 7 else '60M'; H = W*9//16
CUT, LET, END = 621, 664, 708; F32 = np.float32
end = os.path.join(fr, f'end_{W}')
load = lambda p, w=W, h=H: np.asarray(Image.open(p).convert('RGB').resize((w, h), Image.LANCZOS)).astype(F32)
ren = lambda f: load(os.path.join(fr, f'{f:04d}.png'))
smooth = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))

def offset(a, b):   # desplazamiento subpixel (dy, dx) de a respecto de b por correlacion de fase, solo zona sin letras
    n, m = int(H*.75), W; w = np.hanning(n)[:, None]*np.hanning(m)[None]; a, b = a[:n].mean(2), b[:n].mean(2)
    R = np.fft.rfft2((a-a.mean())*w)*np.fft.rfft2((b-b.mean())*w).conj(); k = abs(R); r = np.fft.irfft2(R/(k+1e-6*k.max()), (n, m)); y, x = np.unravel_index(r.argmax(), r.shape)
    g = lambda p, c, q: .5*(p-q)/(p-2*c+q); return (y+g(r[y-1, x], r[y, x], r[(y+1) % n, x])+n/2) % n-n/2, (x+g(r[y, x-1], r[y, x], r[y, (x+1) % m])+m/2) % m-m/2
def mover(a, o): return a if max(map(abs, o)) < .05 else np.stack([nshift(a[:, :, c], o, order=1, mode='nearest') for c in range(3)], 2)

def fondo(_=0):   # placa sin letras: franja inferior de los fotogramas previos a la entrada del texto
    p = os.path.join(end, 'fondo.npy')
    if not os.path.exists(p):
        S = load(still); B = np.mean([mover(a, tuple(-v for v in offset(a, S))) for a in map(ren, (618, 619, 620))], 0); k = smooth(.78, .80, np.arange(H)/H)[:, None, None].astype(F32); np.save(p, (S*(1-k)+B*k).astype(F32))
    return np.load(p)

def cuadro(f):
    p = os.path.join(end, f'{f:04d}.png')
    if os.path.exists(p): return
    S = load(still)
    if f < LET:
        a = ren(f); o = offset(a, S); res = a; yy = np.arange(H)/H; arriba = 1-smooth(.78, .80, yy)[:, None]
        for P in (fondo(), S):   # donde el render coincide con una placa limpia se usa la placa; donde hay letras en vuelo, el render
            P = mover(P, o); d = gaussian_filter(np.abs(a-P).max(2), W/640); k = np.maximum(1-smooth(14, 30, d), arriba)[:, :, None]; res = res*(1-k)+P*k
        a = res
    else:
        im = Image.open(still).convert('RGB'); w, h = im.size; Y, X = np.mgrid[0:H, 0:W]; d = (X-Y*.45)/W
        t = (f-LET)/(END-LET); z = 1+.022*t*t*(1.5-.5*t); cw, ch = w/z, h/z; a = np.asarray(im.resize((W, H), Image.LANCZOS, box=((w-cw)/2, (h-ch)*.46, (w+cw)/2, (h-ch)*.46+ch))).astype(F32)
        c = -.25+1.35*((f-(LET+4))/30.); a += (255-a)*(.16*np.exp(-((d-c)/.045)**2))[:, :, None]
    Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(p, compress_level=1)

if __name__ == '__main__':
    os.makedirs(end, exist_ok=True); fondo()
    with Pool(3) as p: p.map(cuadro, range(CUT, END), chunksize=1)
    if out == '-': sys.exit()
    g = (f"[0:v]scale={W}:{H}:flags=lanczos+accurate_rnd,cas=0.35,format=gbrp[a];[1:v]format=gbrp[b];[a][b]concat=n=2:v=1[v];"
         f"[v]split[m][s];[s]scale={W//4}:{H//4},curves=all='0/0 0.62/0 1/1',gblur=sigma={W/160},scale={W}:{H}:flags=bicubic[bl];"
         f"[m][bl]blend=all_mode=screen:all_opacity=0.20,format=gbrp,vignette=angle=PI/13:eval=init,eq=contrast=1.03:saturation=1.05,noise=alls=3:allf=t,fade=t=in:st=0:d=0.35,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[o]")
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '24', '-start_number', '0', '-t', str(CUT/24), '-i', os.path.join(fr, '%04d.png'), '-framerate', '24', '-start_number', str(CUT), '-i', os.path.join(end, '%04d.png'), '-i', wav,
        '-filter_complex', g, '-map', '[o]', '-map', '2:a', '-r', '24', '-frames:v', str(END), '-c:v', 'libx264', '-preset', 'medium', '-crf', crf, '-maxrate', mr, '-bufsize', '120M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '320k', '-movflags', '+faststart', out], check=True)

"""Etalonaje y master 4K: python post.py FRAMES audio.wav salida.mp4 [--res 3840x2160] [--crf 17] [--range a:b]"""
import sys, os, argparse, subprocess, numpy as np, cv2
from concurrent.futures import ThreadPoolExecutor
p = argparse.ArgumentParser(); p.add_argument('src'); p.add_argument('audio'); p.add_argument('out'); p.add_argument('--res', default='3840x2160'); p.add_argument('--crf', default='17'); p.add_argument('--preset', default='medium'); p.add_argument('--range', default='0:696'); p.add_argument('--nota', default='', help='aviso fijo al pie, p. ej. proyecto conceptual no oficial'); a = p.parse_args()
W, H = map(int, a.res.split('x')); f0, f1 = map(int, a.range.split(':')); cv2.setNumThreads(1)
FLASH = {24: (.75, 3.2, (1, .72, .30)), 96: (1.0, 2.6, (1, .86, .62)), 216: (.38, 2.2, (1, .92, .8)), 244: (.15, 2, (1, 1, 1)), 336: (.45, 2, (1, .8, .6)), 444: (.35, 2, (1, .7, .5)), 462: (.40, 2, (1, .9, .8)), 576: (.55, 2.4, (1, .75, .5)), 648: (1.0, 2.8, (1, .88, .6)), 678: (.14, 3, (1, .9, .7))}
HIT = {24: 1., 66: .7, 72: 1., 96: .9, 216: 1., 300: .5, 312: .8, 336: .7, 354: .5, 384: .6, 402: .5, 432: .6, 444: .5, 462: .8, 576: .8, 648: 1., 678: .5}     # aberracion + zoom blur
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); cx, cy = (W-1)/2, (H-1)/2; rr = np.sqrt(((xx-cx)/cx)**2+((yy-cy)/cy)**2)/1.414; VIG = (1-.20*np.clip(rr-.25, 0, 1)**1.7)[..., None].astype(np.float32); del yy, xx, rr
G = [cv2.resize(np.random.RandomState(i).normal(0, 1, (H//2, W//2)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC) for i in range(5)]
NOTA = None
if a.nota:   # aviso permanente, con sombra suave para leerse sobre cualquier fondo
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    ft = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', round(H*.0215)); m = Image.new('L', (W, H)); ImageDraw.Draw(m).text((W/2, H*.955), a.nota, 255, font=ft, anchor='mm')
    y0, y1 = int(H*.91), H; sh = np.asarray(m.filter(ImageFilter.GaussianBlur(H*.006)), np.float32)[y0:y1, :, None]/255; NOTA = (y0, y1, np.asarray(m, np.float32)[y0:y1, :, None]/255, np.clip(sh*1.6, 0, 1)*.6)
def zoom(im, s): return cv2.warpAffine(im, np.float32([[s, 0, cx*(1-s)], [0, s, cy*(1-s)]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
def frame(f):
    im = cv2.imread(f'{a.src}/{f:04d}.png', cv2.IMREAD_UNCHANGED); assert im is not None, f; im = im[..., ::-1].astype(np.float32)/(65535. if im.dtype == np.uint16 else 255.)
    lo = cv2.resize(im, (480, 270), interpolation=cv2.INTER_AREA); l = lo.max(2, keepdims=True); hi = lo*np.clip((l-.80)/.2, 0, 1)**1.5; gl = cv2.GaussianBlur(hi, (0, 0), 5)*.16+cv2.GaussianBlur(hi, (0, 0), 20)*.16
    im = np.clip(cv2.resize(im, (W, H), interpolation=cv2.INTER_LANCZOS4), 0, 1); im += .55*(im-cv2.GaussianBlur(im, (0, 0), W/1920*1.0))   # nitidez tras escalar
    h = sum(k*np.exp(-(f-t)/2.) for t, k in HIT.items() if 0 <= f-t < 8)
    if h > .06:
        z = sum(zoom(im, 1+.010*h*i) for i in range(5))/5; im = im*(1-min(1, h)*.55)+z*min(1, h)*.55; im[..., 0] = zoom(im[..., 0], 1+.0035*h); im[..., 2] = zoom(im[..., 2], 1-.0035*h+.0035*h*0+.0)
    im = np.clip(im, 0, 1.2); g = cv2.resize(gl, (W, H), interpolation=cv2.INTER_CUBIC); im = 1-(1-np.clip(im, 0, 1))*(1-np.clip(g, 0, 1))
    im = im+.10*(im*im*(3-2*im)-im)*1.6; lum = im@np.float32([.2126, .7152, .0722]); im = lum[..., None]+(im-lum[..., None])*1.07; im *= VIG
    for t, (k, d, c) in FLASH.items():
        if 0 <= f-t < d*4: q = k*np.exp(-(f-t)/d*1.4); im = im*(1-q)+np.float32(c)*q
    im += (G[f % 5]*.011)[..., None]*(1-.5*lum[..., None])
    if NOTA: y0, y1, tx, sh = NOTA; q = im[y0:y1]*(1-sh); im[y0:y1] = q*(1-tx*.92)+tx*.92
    return (np.clip(im, 0, 1)*255+.5).astype(np.uint8).tobytes()
if __name__ == '__main__':
    c = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '24', '-i', '-', '-ss', str(f0/24), '-t', str((f1-f0)/24), '-i', a.audio, '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', a.preset, '-crf', a.crf, '-profile:v', 'high', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-af', 'loudnorm=I=-14:TP=-1:LRA=11', '-ar', '48000', '-c:a', 'aac', '-b:a', '320k', '-movflags', '+faststart', a.out]
    P = subprocess.Popen(c, stdin=subprocess.PIPE)
    with ThreadPoolExecutor(3) as ex:
        for s in range(f0, f1, 6):
            for b in ex.map(frame, range(s, min(f1, s+6))): P.stdin.write(b)
    P.stdin.close(); sys.exit(P.wait())

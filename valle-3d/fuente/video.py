"""Une los cuadros de escena.py --cuadros en un video en bucle:

python video.py carpeta_de_cuadros ../viento.mp4 [portada.jpg]
"""
import glob
import os
import subprocess
import sys

import bpy
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from color import revelar
from terreno import FPS


def leer(ruta):
    img = bpy.data.images.load(os.path.abspath(ruta))
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    a = revelar(a.reshape(h, w, 4)[::-1, :, :3])
    a = np.clip((a - 0.025) / 0.965, 0, 1)              # mismo contraste que revelado.py
    return a + 0.45 * a * (1 - a) * (a - 0.42)


rutas = sorted(glob.glob(os.path.join(sys.argv[1], "*.exr")))
base = leer(rutas.pop(0))                                # 0000.exr: toma completa con el cielo
H, W = base.shape[:2]
yy, xx = np.mgrid[-1:1:H * 1j, -1:1:W * 1j]
vin = (1 - 0.10 * np.clip(xx ** 2 + yy ** 2 - 0.6, 0, None))[..., None]
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                       "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "slow",
                       "-crf", "16", "-bf", "0", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                       "-movflags", "+faststart", sys.argv[2]], stdin=subprocess.PIPE)
for n, ruta in enumerate(rutas):
    c = base.copy()
    f = leer(ruta)
    h = f.shape[0]
    if h == H:
        c = f
    else:                                                # franja inferior, con unión difuminada sobre el cielo
        m = np.clip(np.arange(h) / 14, 0, 1)[:, None, None]
        c[H - h:] = c[H - h:] * (1 - m) + f * m
    q = (np.clip(c * vin, 0, 1) * 255 + 0.5).astype(np.uint8)
    if n == 0 and len(sys.argv) > 3:
        Image.fromarray(q).save(sys.argv[3], quality=91)
    ff.stdin.write(q.tobytes())
ff.stdin.close()
sys.exit(ff.wait())

"""Revela el EXR a imagen final:  python revelado.py render.exr salida.png [ancho]"""
import os
import sys

import bpy
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from color import revelar

img = bpy.data.images.load(os.path.abspath(sys.argv[1]))
W, H = img.size
px = np.empty(W * H * 4, np.float32)
img.pixels.foreach_get(px)
a = revelar(px.reshape(H, W, 4)[::-1, :, :3])
a = np.clip((a - 0.025) / 0.965, 0, 1)
a = a + 0.45 * a * (1 - a) * (a - 0.42)                                          # contraste suave
yy, xx = np.mgrid[-1:1:H * 1j, -1:1:W * 1j]
a = a * (1 - 0.10 * np.clip((xx ** 2 + yy ** 2) - 0.6, 0, None))[..., None]      # viñeta leve
a = a + np.random.default_rng(1).normal(0, 0.004, (H, W, 1))                     # grano de cámara
out = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
if len(sys.argv) > 3:
    w = int(sys.argv[3])
    out = out.resize((w, round(w * H / W)), Image.LANCZOS)
out.save(sys.argv[2], quality=94)

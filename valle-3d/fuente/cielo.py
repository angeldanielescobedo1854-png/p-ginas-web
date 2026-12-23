"""Prepara el cielo:  python cielo.py panorama.jpg[,tono.jpg] cielo_8k.jpg [../cielo.jpg]

panorama.jpg: https://polyhaven.com/a/scythian_tombs (Sergej Majboroda, CC0), JPG de 8K.
tono.jpg: versión pequeña y más contrastada de la misma toma (Wikimedia Commons);
de ahí sale el color y del grande sale el detalle fino.

Quita el suelo original, gradúa el azul para acercarlo a la foto de referencia
y orienta el sol a la izquierda de la cámara.
"""
import sys

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
rutas = sys.argv[1].split(",")
im = Image.open(rutas[0]).convert("RGB")
W = min(im.width, 8192)
im = im.resize((W, W // 2), Image.LANCZOS)
a = np.asarray(im, np.float32) / 255
if len(rutas) > 1:
    tono = Image.open(rutas[1]).convert("RGB")
    suave = np.asarray(im.resize(tono.size, Image.BOX).resize(im.size, Image.BICUBIC), np.float32) / 255
    a = np.asarray(tono.resize(im.size, Image.BICUBIC), np.float32) / 255 + 1.7 * (a - suave)
    a = np.clip(a, 0, 1)
H = W // 2
SOL_U, AZ_SOL = 0.600, -112 / 360                 # columna del sol y acimut deseado
CENTRO = SOL_U - AZ_SOL                           # columna que queda al frente
a = np.roll(a, int(round((0.5 - CENTRO) * W)), axis=1)

# Estira el cielo hacia abajo para tapar los árboles del horizonte.
el = 90 - (np.arange(H) + 0.5) * 180 / H          # elevación de cada fila de salida
CORTE = 5.6
src = np.where(el > 30, el, CORTE + (np.maximum(el, -1.0) + 1.0) * (30 - CORTE) / 31.0)
fila = np.clip((90 - src) * H / 180 - 0.5, 0, H - 1.001)
i0 = fila.astype(int)
f = (fila - i0)[:, None, None].astype(np.float32)
s = a[i0] * (1 - f) + a[i0 + 1] * f

# Gradación: más contraste, azules profundos, nubes neutras.
lum = s @ np.array([0.2126, 0.7152, 0.0722], np.float32)
calido = np.clip((s[..., 0] - s[..., 2]) * 1.5, -1, 1)       # nubes cálidas (+) o cielo azul (-)
m = np.clip((lum - 0.47) / 0.58 + 0.42 * calido, 0, 1)
m = 0.45 * m + 0.55 * m * m * (3 - 2 * m)
tonos = np.array([[0.21, 0.335, 0.525], [0.31, 0.45, 0.635], [0.47, 0.575, 0.725], [0.68, 0.74, 0.825], [0.955, 0.945, 0.925]], np.float32)
q = m * 4
k = np.minimum(q.astype(int), 3)
fr = (q - k)[..., None]
g = tonos[k] * (1 - fr) + tonos[k + 1] * fr
s = 0.24 * s + 0.76 * g
bajo = np.clip((-0.5 - el) / 1.0, 0, 1)[:, None, None]        # bajo el horizonte: verde de rebote
s = s * (1 - bajo) + np.array([0.20, 0.27, 0.13], np.float32) * bajo
subir = np.clip((np.maximum(el, 0) - 8) / 60, 0, 1)[:, None, None]
s = np.clip(s * (1 - 0.16 * subir), 0, 1)
Image.fromarray((s * 255 + 0.5).astype(np.uint8)).save(sys.argv[2], quality=95, subsampling=0)
if len(sys.argv) > 3:                              # textura para el visor web: de -4° al cenit
    w = Image.fromarray((s[: round(H * 94 / 180)] * 255 + 0.5).astype(np.uint8))
    w.resize((4096, 1070), Image.LANCZOS).save(sys.argv[3], quality=88)

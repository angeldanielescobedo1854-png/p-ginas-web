"""Finishing: bloom, anamorphic flare, filmic curve, grade, chromatic aberration, vignette, grain."""
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
import cv2
def blur(a, s): return cv2.GaussianBlur(a, (0, 0), s, borderType=cv2.BORDER_REPLICATE)
def tone(x, exposure=1.0):
    x = np.maximum(x, 0) * exposure
    lum = (x * (.2126, .7152, .0722)).sum(-1, keepdims=True).astype(np.float32); f = lambda v: (v * (2.51 * v + .03)) / (v * (2.43 * v + .59) + .14)
    pc = f(x * .72); sc = x * (f(lum * .72) / np.maximum(lum, 1e-5)); sc = np.minimum(sc, 1.0)      # hue-preserving blend keeps the brand orange pure
    return np.clip(.62 * pc + .38 * sc, 0, 1)
def finish(x, frame=0, exposure=1., bloom=.10, flare=.03, vig=.28, grain=.014, ca=.0012, sat=1.06, lift=(.004, .004, .012), k=None):
    h, w = x.shape[:2]; x = np.nan_to_num(x[..., :3]).astype(np.float32); x = np.minimum(x, 60); S = w / 1280
    hi = np.maximum(x - .8, 0); hi = np.minimum(hi, 12)
    small = cv2.resize(hi, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    b = sum(blur(small, s * S / 2) * q for s, q in ((5, .5), (18, .3), (60, .2))); b = cv2.resize(b, (w, h)); x = x + b * bloom * 2.2
    if flare:
        st = cv2.GaussianBlur(np.maximum(small - 2, 0), (0, 0), sigmaX=70 * S / 2, sigmaY=.8 * S); x = x + cv2.resize(st, (w, h)) * np.array([1., .55, .28], np.float32) * flare * 6
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); u = (xx - w / 2) / (w / 2); v = (yy - h / 2) / (h / 2); r2 = u * u + v * v * .6
    if ca:
        for c, q in ((0, 1 + ca), (2, 1 - ca)): x[..., c] = cv2.remap(x[..., c], (xx - w / 2) * q + w / 2, (yy - h / 2) * q + h / 2, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    x = x * (1 - vig * np.clip(r2 / 1.6, 0, 1)**1.3)[..., None]
    y = tone(x, exposure); y = np.where(y <= .0031308, y * 12.92, 1.055 * np.maximum(y, 1e-6)**(1 / 2.4) - .055)
    g = y.mean(-1, keepdims=True); y = g + (y - g) * sat; y = y + np.array(lift, np.float32) * (1 - y); y = y + .035 * np.sin((np.clip(y, 0, 1) - .5) * 2 * np.pi) * 1.0
    if grain:
        rng = np.random.default_rng(frame); n = blur(rng.normal(0, 1, (h, w, 1)).astype(np.float32), .6 * max(1, S))[..., None] if False else cv2.GaussianBlur(rng.normal(0, 1, (h, w)).astype(np.float32), (0, 0), .55 * max(1, S / 2))[..., None]
        y = y + n * grain * (1.1 - g) * 1.4
    return np.clip(y, 0, 1)
def read_exr(p):
    import OpenEXR
    c = OpenEXR.File(p).channels(); k = 'RGB' if 'RGB' in c else 'RGBA' if 'RGBA' in c else None
    return c[k].pixels[..., :3].astype(np.float32) if k else np.stack([c[q].pixels for q in 'RGB'], -1).astype(np.float32)

"""lectura de EXR multiparte de Blender: color + máscara Cryptomatte del coche"""
import numpy as np,OpenEXR,mmh3
def read(path):
    g={}
    for p in OpenEXR.File(path,separate_channels=True).parts: g.update({k:v.pixels for k,v in p.channels.items()})
    pre=[k[:-2] for k in g if k.endswith('Combined.R')][0]
    im=np.nan_to_num(np.stack([g[f'{pre}.{c}'] for c in 'RGB'],-1).astype(np.float32),posinf=60)
    h=mmh3.hash('CAR',0,signed=False);e=(h>>23)&255
    if e in(0,255):h^=1<<23
    want=np.array([h],np.uint32).view(np.float32)[0];m=np.zeros(im.shape[:2],np.float32)
    for k in g:
        if 'CryptoAsset' in k and k[-1] in 'rb': m+=np.where(g[k]==want,g[k[:-1]+('g' if k[-1]=='r' else 'a')],0)
    return im,np.clip(m,0,1)
def compact(src,dst):
    im,m=read(src);np.savez_compressed(dst+'.tmp.npz',rgb=np.clip(im,0,6e4).astype(np.float16),m=(m*255+.5).astype(np.uint8))
    import os;os.replace(dst+'.tmp.npz',dst);os.remove(src)

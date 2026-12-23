"""Descarga texturas y cielos CC0 (Poly Haven) y la tipografía Archivo (OFL) en assets/."""
import json,subprocess,sys,os
for d in ("assets/tex","assets/hdri","assets/fonts"): os.makedirs(d,exist_ok=True)
from concurrent.futures import ThreadPoolExecutor as T
def get(u): return subprocess.run(['curl','-sSf','--max-time','50',u],capture_output=True).stdout
def dl(u,p): 
    r=subprocess.run(['curl','-sSf','--max-time','55','-o',p,u]); return p,r.returncode
jobs=[]
def tex(n):
    j=json.loads(get('https://api.polyhaven.com/files/'+n)); o=[]
    for k,s in (('Diffuse','d'),('nor_gl','n'),('Rough','r'),('Displacement','h')):
        if k in j: o.append((j[k]['2k']['jpg']['url'],f'assets/tex/{n}_{s}.jpg'))
    return o
def hd(n):
    j=json.loads(get('https://api.polyhaven.com/files/'+n)); return [(j['hdri']['2k']['hdr']['url'],f'assets/hdri/{n}.hdr')]
with T(8) as ex:
    a=list(ex.map(tex,['rock_face_03','rock_wall_02','castle_wall_slates','asphalt_02','monastery_stone_floor','aerial_grass_rock']))
    b=list(ex.map(hd,['belfast_sunset_puresky','drackenstein_quarry_puresky','kloppenheim_07_puresky']))
    for r in ex.map(lambda x:dl(*x),sum(a+b,[])): print(r)
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont as inst
v="assets/fonts/Archivo.ttf"; dl("https://raw.githubusercontent.com/google/fonts/main/ofl/archivo/Archivo%5Bwdth%2Cwght%5D.ttf",v)
inst(TTFont(v),{"wght":900,"wdth":125}).save("assets/fonts/ArchivoXB.ttf")

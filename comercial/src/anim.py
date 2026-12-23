"""Matemática de animación compartida por Blender y el compositor."""
import math
def clamp(x,a=0.,b=1.): return max(a,min(b,x))
def lerp(a,b,k): return a+(b-a)*k
def vl(a,b,k): return tuple(lerp(x,y,k) for x,y in zip(a,b))
def seg(t,a,b): return clamp((t-a)/(b-a))
def smooth(k): return k*k*(3-2*k)
def out(k,p=3): return 1-(1-k)**p
def inn(k,p=3): return k**p
def io(k,p=3): return .5*(2*k)**p if k<.5 else 1-.5*(2-2*k)**p
def expo(k): return 1 if k>=1 else 1-2**(-10*k)

# Textos anclados en el mundo 3D de cada toma.
# lines: lista de (texto, x_izq/centro, z_base). cap = altura de mayúscula en metros.
# axis: vector unitario horizontal de lectura; normal apunta a cámara.
TEXTS={
 's1' :dict(lines=['THE','FUTURE...'],cap=1.02,gap=.26,origin=(0,3.2,1.22),yaw=0,depth=.22,t0=2.45,stag=.035,dur=.5,mode='deep',occ=True,refl=True),
 's2e':dict(lines=['PURE','DESIGN.'],cap=1.3,gap=.30,origin=(-3.4,0,1.66),yaw=90,depth=.25,t0=7.12,stag=.035,dur=.5,mode='deep',occ=True,refl=True),
 's3e':dict(lines=['INSTANT','POWER.'],cap=1.95,gap=.36,origin=(0,6.5,1.35),yaw=0,depth=.35,t0=13.0,stag=.022,dur=.38,mode='rush',occ=True,refl=True),
 's4e':dict(lines=['BEYOND','EXPECTATIONS.'],cap=.70,gap=.22,origin=(0,-1.2,1.42),yaw=0,depth=.25,t0=19.0,stag=.02,dur=.5,mode='deep',occ=False,refl=False),
}
def letter_state(tx,i,n,t):
    """offset (derecha, normal hacia cámara, arriba), escala, opacidad"""
    k=seg(t,tx['t0']+i*tx['stag'],tx['t0']+i*tx['stag']+tx['dur'])
    a=clamp(k*5)
    e=expo(k)
    drift=(t-tx['t0'])*.05
    if tx['mode']=='deep':   # nace en el fondo y avanza
        return (0,(1-e)*-9.0+drift,0),1.0,a
    if tx['mode']=='rush':   # llega desde detrás de cámara
        return ((1-e)*(-2.5),(1-e)*-14.0+drift,0),1.0,a
    return (0,0,0),1.0,a

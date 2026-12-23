"""Modelos orgánicos por SDF (mando PULSO, auto, leviatán) -> npz con malla y normales analíticas."""
import numpy as np, sys, os, math
from numba import njit, prange
from skimage.measure import marching_cubes
CACHE=os.environ.get('LUMBRA_CACHE','cache'); os.makedirs(CACHE,exist_ok=True)

@njit(cache=True)
def smin(a,b,k):
    h=max(k-abs(a-b),0.)/k
    return min(a,b)-h*h*k*.25
@njit(cache=True)
def smax(a,b,k): return -smin(-a,-b,k)
@njit(cache=True)
def rbox(x,y,z,a,b,c,r):
    qx=abs(x)-a+r; qy=abs(y)-b+r; qz=abs(z)-c+r
    return math.sqrt(max(qx,0.)**2+max(qy,0.)**2+max(qz,0.)**2)+min(max(qx,max(qy,qz)),0.)-r
@njit(cache=True)
def cyl(d,h,R,H,r):
    a=d-R+r; b=abs(h)-H+r
    return min(max(a,b),0.)+math.sqrt(max(a,0.)**2+max(b,0.)**2)-r
@njit(cache=True)
def ell(x,y,z,a,b,c):
    k0=math.sqrt((x/a)**2+(y/b)**2+(z/c)**2); k1=math.sqrt((x/a**2)**2+(y/b**2)**2+(z/c**2)**2)
    return k0*(k0-1.)/max(k1,1e-6)
@njit(cache=True)
def sstep(a,b,x):
    t=min(max((x-a)/(b-a),0.),1.); return t*t*(3-2*t)

# ---------- mando PULSO (cm). x derecha, y arriba, z hacia el jugador ----------
CY=-4.3; R0=7.6
@njit(cache=True)
def arc(x,y):
    a=math.atan2(abs(x),y-CY); r=math.sqrt(x*x+(y-CY)**2); return a,r
@njit(cache=True)
def zc(a): return -1.7*sstep(.8,1.9,a)
@njit(cache=True)
def pad(x,y,z):
    a,r=arc(x,y); A=1.6
    aa=smin(a,A,.55); w=2.5+.1*math.sin(aa*1.6)-.45*sstep(1.15,1.62,aa); h=1.45+.42*sstep(.7,1.5,aa)
    dr=r-(R0+.1*sstep(.9,1.6,aa)); dz=z-zc(aa); s=(a-aa)*R0*.62
    p=2.5
    k=(abs(dr/w)**p+abs(dz/h)**p+(s/(w*1.15))**p)**(1/p)
    d=(k-1.)*min(w,h)
    d=smax(d,dz-(h-.36),.7)                          # cara frontal plana
    y1=y-(CY+4.95)
    dd=cyl(math.sqrt(x*x+y1*y1),z+.12,3.35,1.2,.55)
    d=smin(d,dd,1.7)
    d=smax(d,-(cyl(math.sqrt(x*x+y1*y1),z-1.35,2.82,.42,.05)),.08)   # alojamiento del disco táctil
    for ang,rad,dep in ((.66,1.22,.75),(1.17,1.62,.16)):  # pozos: palancas / botones
        cx=R0*math.sin(ang); cyy=CY+R0*math.cos(ang)
        q=math.sqrt((abs(x)-cx)**2+(y-cyy)**2)
        d=smax(d,-cyl(q,z-(h-.36+zc(ang)),rad,dep,.05),.12)
    m=dz-.32                                           # junta luminosa
    d=smax(d,-(max(abs(m)-.045,-d-.13)),.03)
    return d
@njit(cache=True)
def padmask(x,y,z):
    a,r=arc(x,y); return z-zc(smin(a,1.6,.55))-.32
@njit(cache=True)
def trig(x,y,z):
    a,r=arc(x,y); a0=.66
    s=(a-a0)*R0; 
    u=r-(R0+2.3); v=z+1.15
    lip=.55*sstep(-.2,1.4,s)*0+ .25*math.cos(s*.55)
    d=rbox(s,u-lip,v+.25*(u),1.75,.95,.82,.42)
    rid=.035*max(0.,math.cos(s*9.))*sstep(.25,.6,u-lip)
    d2=rbox(s,u+.02-.06*math.cos(s*.5),z-.02,1.95,.42,.24,.18)
    return min(d+rid,d2)

# ---------- auto prototipo (m). x lateral, y adelante, z arriba ----------
@njit(cache=True)
def car(x,y,z):
    ax=abs(x)
    t=(y+2.35)/4.8
    top=.60+.16*math.sin(min(max(t,0.),1.)*2.4+.5)-.34*sstep(.55,1.05,t)+.05*sstep(.25,0.,t)
    wid=1.0-.16*sstep(.7,1.,t)-.05*sstep(.35,.5,t)*sstep(.7,.55,t)
    d=rbox(x,y,z-(top*.5+.06),wid,2.4,top*.5,.16)
    can=ell(x,y+.25,z-.58,.62,1.55,.56); can=smax(can,-(z-.4),.1)
    d=smin(d,can,.22)
    fen=ell(ax-.8,y-1.42,z-.42,.24,.62,.36); d=smin(d,fen,.12)
    fen=ell(ax-.82,y+1.42,z-.46,.25,.72,.42); d=smin(d,fen,.14)
    for yy,rr in ((1.42,.39),(-1.42,.41)):
        q=math.sqrt((y-yy)**2+(z-.35)**2); d=smax(d,-cyl(q,ax-.98,rr,.36,.05),.03)
    ch=ell(ax-1.08,y+.15,z-.36,.2,.95,.17); d=smax(d,-ch,.1)          # toma lateral
    d=smax(d,-rbox(ax-.45,y-2.35,z-.23,.3,.35,.07,.05),.05)          # tomas frontales
    d=smax(d,-rbox(x,y+2.45,z-.3,.72,.25,.12,.05),.05)               # difusor
    fin=rbox(x,y+1.6,z-.95,.018,.72,.2,.015); fin=max(fin,(z-1.02)+.35*(y+1.3)); d=smin(d,fin,.06)
    return d
@njit(cache=True)
def carextra(x,y,z):
    ax=abs(x)
    w=rbox(x,y+2.25-.02,z-1.0-.05*sstep(.5,.95,ax),.98,.2,.022,.02)
    w=min(w,rbox(ax-.55,y+2.1,z-.82,.015,.14,.2,.012)); w=min(w,rbox(ax-.98,y+2.22,z-.94,.014,.26,.12,.012))
    s=rbox(x,y-2.35,z-.09,.98,.22,.018,.015); s=min(s,rbox(ax-1.0,y,z-.11,.03,1.05,.035,.02))
    return min(w,s)

# ---------- leviatán celeste (m) ----------
@njit(cache=True)
def levi(x,y,z):
    ax=abs(x)
    t=(y+9)/14.
    zc_=.5*math.sin(y*.22)
    rad=1.75*math.sin(min(max(t,0.),1.)**.62*3.1)**.75+.1 if 0<t<1 else .1
    d=math.sqrt((x/1.25)**2+((z-zc_)/.85)**2)-rad
    d=max(d,max(y-5.0,-y-16)) if True else d
    d=smin(d,ell(x,y-3.6,z-.1,1.7,2.0,.95),1.2)
    ch=2.9-.14*ax-.018*ax*ax; yc=1.2-.055*ax*ax*.75+.22*ax
    th=.62*math.exp(-ax*.28)+.035
    w=ell(0.,y-yc,z+.012*ax*ax-.15,max(ch,.25),max(ch,.25),th)
    w=max(w,ax-9.6); d=smin(d,w*.8,.9)
    tl=(-y-7)/11.; 
    if -y>6: d=smin(d,math.sqrt(x*x+(z-zc_)**2)-max(.05,.42*(1-tl)),.5)
    f=ell(x*.55,y+17.5,z-zc_-.0,1.35,1.4,.1); d=smin(d,f,.5)
    for i in range(3):
        d=smin(d,ell(ax-.75-.28*i,y-5.0+.5*i,z-.35-.15*i,.07,1.5-.2*i,.1),.3)
    # surcos ventrales y dorsales
    d+=.05*math.cos(ax*9.)*sstep(0.,-.6,z)*sstep(6,3,ax)*sstep(-4,1,y)
    dors=ell(x,y+2.2,z-1.75,.07,1.6,.75); d=smin(d,dors,.4)
    return d

FN={}
def make(name,f,lo,hi,h,masks=()):
    lo=np.array(lo,float);hi=np.array(hi,float); n=np.ceil((hi-lo)/h).astype(int)+1
    @njit(parallel=True)
    def grid(nx,ny,nz,l0,l1,l2):
        o=np.empty((nx,ny,nz),np.float32)
        for i in prange(nx):
            for j in range(ny):
                for k in range(nz): o[i,j,k]=f(l0+i*h,l1+j*h,l2+k*h)
        return o
    @njit(parallel=True)
    def refine(v):
        N=np.empty_like(v); e=h*.35
        for i in prange(len(v)):
            for it in range(3):
                x,y,z=v[i]; g0=f(x+e,y,z)-f(x-e,y,z); g1=f(x,y+e,z)-f(x,y-e,z); g2=f(x,y,z+e)-f(x,y,z-e)
                L=math.sqrt(g0*g0+g1*g1+g2*g2)+1e-9
                N[i,0]=g0/L;N[i,1]=g1/L;N[i,2]=g2/L
                if it<2:
                    s=min(max(f(x,y,z)/(L/(2*e)),-h*.5),h*.5)
                    for q in range(3): v[i,q]-=s*N[i,q]
        return N
    g=grid(*n,*lo); V,F,_,_=marching_cubes(g,0.,spacing=(h,h,h)); V=V.astype(np.float64)+lo
    N=refine(V); F=F[:,::-1]
    a=V[F[0]];nn=np.cross(a[1]-a[0],a[2]-a[0])
    fn=np.einsum('ij,ij->i',np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),N[F[:,0]])
    if fn.mean()<0: F=F[:,::-1]
    d=dict(v=V.astype(np.float32),f=F.astype(np.int32),n=N.astype(np.float32))
    for nm,mf in masks: d['m_'+nm]=np.array([mf(*p) for p in V],np.float32)
    np.savez(f'{CACHE}/{name}.npz',**d); print(name,len(V),len(F),V.min(0),V.max(0),flush=True)

M={'pad':lambda:make('pad',pad,(-11,-9.5,-5),(11,7,2.6),.055,[('seam',padmask)]),
'trig':lambda:make('trig',trig,(-9.6,-1,-3.2),(9.6,8,1.),.04),
'car':lambda:make('car',car,(-1.3,-2.7,-.05),(1.3,2.7,1.5),.014),
'carx':lambda:make('carx',carextra,(-1.1,-2.7,0),(1.1,2.7,1.3),.0075),
'levi':lambda:make('levi',levi,(-10.2,-19.5,-3),(10.2,7,3.5),.075)}
if __name__=='__main__':
    for k in (sys.argv[1:] or M): M[k]()

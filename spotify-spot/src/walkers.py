# Personajes caminando: SDF -> marching cubes. 12 fases x 4 variantes, malla con id de material por cara
import numpy as np, sys
from skimage.measure import marching_cubes
H=.016
gx,gy,gz=[np.arange(a,b,H) for a,b in((-.85,.85),(-.42,.42),(-.06,1.98))]
P=np.stack(np.meshgrid(gx,gy,gz,indexing='ij'),-1).astype(np.float32)
def cap(a,b,r1,r2,sy=1.,P=P):
    a=np.array(a,np.float32);b=np.array(b,np.float32); s=np.array([1,1/sy,1],np.float32)
    p=P*s-a*s; d=(b-a)*s; h=np.clip((p@d)/(d@d+1e-9),0,1)[...,None]
    return np.linalg.norm(p-h*d,axis=-1)-(r1+(r2-r1)*h[...,0])
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b+(a-b)*h-k*h*(1-h)
def U(L,k): 
    r=L[0]
    for q in L[1:]: r=smin(r,q,k)
    return r
def dirv(t): return np.array([np.sin(t),0,-np.cos(t)])
def person(ph,var):
    coat,hat,bulk=[(0,0,1.),(1,0,1.),(0,1,1.12),(1,1,.95)][var]
    bob=.018*np.cos(2*ph); hip=np.array([0,0,.93+bob]); legs=[];shoes=[];arms=[];hands=[]
    for s,p in((1,ph),(-1,ph+np.pi)):
        t=.42*np.sin(p)+.04; k=.1+.85*max(0,np.cos(p))**1.4
        h=hip+[0,.09*s,0]; kn=h+dirv(t)*.43; an=kn+dirv(t-k)*.42
        legs+= [cap(h,kn,.092*bulk,.066*bulk),cap(kn,an,.066*bulk,.052*bulk)]
        fa=.15*np.sin(p)-.5*max(0,np.cos(p))**2; f=np.array([np.cos(fa),0,np.sin(fa)])
        shoes+=[cap(an+[-.03,0,-.03],an+f*.17+[0,0,-.045],.05,.04)]
        sh=hip+[.01,.205*s*bulk,.505]; q=.52*np.sin(p+np.pi); e=sh+dirv(q)*.28+[0,.03*s,0]; w=e+dirv(q+.45)*.25
        arms+=[cap(sh,e,.062*bulk,.052*bulk),cap(e,w,.05*bulk,.04*bulk)]; hands+=[cap(w,w+dirv(q+.5)*.07,.036,.03)]
    ch=hip+[.02,0,.47]
    tor=[cap(hip+[0,0,.02],ch,.125*bulk,.155*bulk,1.32),cap(ch+[0,-.15,.035],ch+[0,.15,.035],.09*bulk,.09*bulk)]
    if coat: tor+=[np.maximum(cap(hip+[0,0,.12],hip+[-.03,0,-.5],.13,.215,1.2),(hip[2]-.36)-P[...,2])]
    nk=ch+[.01,0,.08]; hd=nk+[.035,0,.2]
    skin=U([cap(nk,hd,.055,.06),cap(hd,hd+[.012,0,.045],.088,.095,.85)]+hands,.03)
    hair=cap(hd+[-.03,0,.03],hd+[-.012,0,.085],.092,.1,.9) if not hat else U([cap(hd+[-.01,0,.09],hd+[-.01,0,.1],.108,.1),cap(hd+[.02,0,.075],hd+[.14,0,.07],.05,.03,1.6)],.02)
    hood=cap(nk+[-.07,0,.0],nk+[-.05,0,.05],.075,.07,1.4)
    cloth=U(tor+arms+[hood],.045)
    parts=[U(legs,.03),cloth,skin,np.minimum.reduce(shoes),hair]
    vol=U(parts[:5],.012)
    v,f,_,_=marching_cubes(vol,0,spacing=(H,H,H)); 
    c=v[f].mean(1)/H; i=np.clip(np.round(c).astype(int),0,np.array(vol.shape)-1)
    m=np.argmin(np.stack([p[i[:,0],i[:,1],i[:,2]] for p in parts]),0)
    v=v+[gx[0],gy[0],gz[0]]; f=f[:,::-1]; c0=hd+[.0,0,.03]; V=[v];F=[f];M=[m]; n0=len(v)
    def add(vv,ff):
        nonlocal n0; V.append(np.array(vv)); F.append(np.array(ff)+n0); M.append(np.full(len(ff),5)); n0+=len(vv)
    na,nb=20,8   # diadema
    vv=[c0+[.013*np.cos(b),(.118+.013*np.sin(b))*np.cos(a),(.122+.013*np.sin(b))*np.sin(a)] for a in np.linspace(0,np.pi,na) for b in np.arange(nb)/nb*2*np.pi]
    q=[(i*nb+j,i*nb+(j+1)%nb,(i+1)*nb+(j+1)%nb,(i+1)*nb+j) for i in range(na-1) for j in range(nb)]; add(vv,[t for a,b,c,d in q for t in((a,b,c),(a,c,d))])
    for s in(1,-1):   # copas
        k=24; pr=[(.0,.135),(.040,.135),(.052,.125),(.052,.088),(.0,.088)]; vv=[c0+[r*np.cos(a),s*y,r*np.sin(a)-.012] for r,y in pr for a in np.arange(k)/k*2*np.pi]
        q=[(i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j) for i in range(4) for j in range(k)]; add(vv,[t for a,b,c,d in q for t in((a,b,c),(a,c,d))])
    return np.concatenate(V).astype(np.float32),np.concatenate(F).astype(np.int32),np.concatenate(M).astype(np.int32)
d={}
for v in range(4):
    for i in range(12):
        a,b,c=person(i/12*2*np.pi,v); d[f'v{v}_{i}'],d[f'f{v}_{i}'],d[f'm{v}_{i}']=a,b,c
np.savez('assets/walkers.npz',**d); print('walkers ok',len(a))

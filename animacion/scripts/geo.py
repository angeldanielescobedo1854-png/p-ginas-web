"""Geometria compartida: camara final (ajustada a la referencia), terreno y recorrido."""
import numpy as np
W,H=600.,617.; F=1067.; PITCH=np.radians(8.)
CP,SP=np.cos(PITCH),np.sin(PITCH)
# base de la camara final: x derecha, y adelante, z arriba
R=np.array([1,0,0.]); FW=np.array([0,CP,SP]); UP=np.array([0,-SP,CP])
def ray(u,v):
    d=(u-W/2)/F*R-(v-H/2)/F*UP+FW
    return d/np.linalg.norm(d) if np.ndim(d)==1 else d
def proj(P):
    P=np.asarray(P,float); z=P@FW
    return np.stack([W/2+F*(P@R)/z,H/2-F*(P@UP)/z],-1)
CORN=np.array([[74.1,212.1],[314.7,229.9],[347.0,369.6],[81.6,361.6]])
TW=.30
def tablet_pose():
    from scipy.optimize import least_squares
    from scipy.spatial.transform import Rotation as Ro
    def pts(p):
        h=TW/p[6]; q=np.array([[0,0,0],[TW,0,0],[TW,0,-h],[0,0,-h]])-[TW/2,0,-h/2]
        return Ro.from_rotvec(p[:3]).apply(q)+p[3:6]
    r=least_squares(lambda p:(proj(pts(p))-CORN).ravel(),[0,0,0,-.1,1.25,.15,1.4])
    M=Ro.from_rotvec(r.x[:3]).as_matrix()   # columnas: x ancho, y hacia atras (normal=-y), z alto
    return M,r.x[3:6],TW/r.x[6],np.abs(r.fun).max()
sm=lambda e0,e1,x:(lambda t:t*t*(3-2*t))(np.clip((x-e0)/(e1-e0),0,1))
FLOOR=-1.35
def _n(x,y,s,k):  # ruido suave barato
    r=np.random.RandomState(k); o=0
    for i in range(7):
        a=r.uniform(0,2*np.pi); f=r.uniform(.6,1.6)/s; o=o+np.sin((x*np.cos(a)+y*np.sin(a))*f*2*np.pi+r.uniform(0,6.28))
    return o/7
# silueta de la cresta (pixeles ref) -> perfil del terreno en y=YC
YC=1.42
_px=np.array([-260,-120,0,40,90,200,300,345,400,450,500,550,600,720,900]); 
_py=np.array([ 395, 378,372,366,361,352,348,347,356,374,393,411,427,475,560])
def crest(x):
    v=[]; 
    for u,p in zip(_px,_py):
        d=(u-W/2)/F*R-(p-H/2)/F*UP+FW; d=d*YC/d[1]; v.append((d[0],d[2]))
    v=np.array(v)
    from scipy.interpolate import PchipInterpolator as P
    f=P(v[:,0],v[:,1]); x0,x1=v[0,0],v[-1,0]
    c=f(np.clip(x,x0,x1))
    c=c-np.maximum(x-x1,0)*.52-np.maximum(x0-x,0)*.35
    return c
def height(x,y):
    x=np.asarray(x,float);y=np.asarray(y,float)
    # loma final
    c=crest(x); s=y-YC
    front=np.where(s<0,-(np.sqrt(s*s*.55**2+.13**2)-.13)*1.0,0)
    back=np.where(s>=0,-(np.sqrt(s*s*.5**2+.16**2)-.16),0)
    k1=c+front+back
    # hombro izquierdo que oculta la tableta durante la aproximacion
    rr=((x+2.05)/1.85)**2+((y-1.05)/1.75)**2; k2=.50-rr/(1+.42*rr)+.07*_n(x,y,2.6,9)
    # valle
    r=np.hypot(x,y)
    ax=.25   # el eje del valle va de oeste-suroeste a este-noreste
    p=-x*np.sin(ax)+y*np.cos(ax); q=x*np.cos(ax)+y*np.sin(ax)
    north=sm(9,30,p); south=sm(8,30,-p-1.5)
    az=np.degrees(np.arctan2(x,y)); far=1-np.exp(-(az/27)**6)   # detras del encuadre final el terreno queda bajo
    val=FLOOR+.10*_n(x,y,7,1)+.035*_n(x,y,2.1,2)+north*(1.7+.7*_n(x,y,26,3))+south*(3.6+1.2*_n(x,y,22,4))
    val=val+sm(24,60,-q)*2.5+sm(13,50,r)*(3.0+3.6*_n(x,y,44,5))*far+sm(45,95,r)*(1.0+3.6*far+4.5*far*_n(x,y,70,6))+sm(4,9,r)*.26*_n(x,y,11,8)
    # union suave
    k=.16; m=np.logaddexp(np.logaddexp(k1/k,k2/k),val/k)*k
    loc=np.exp(-((x/.7)**2+((y-1.1)/.8)**2)**2)  # zona visible final: exacta
    return m*(1-loc)+k1*loc+.012*_n(x,y,.55,7)*(1-loc)
def hit(u,v,off=0.,tmax=4):
    d=(u-W/2)/F*R-(v-H/2)/F*UP+FW; d/=np.linalg.norm(d)
    t=np.linspace(.3,tmax,8000); P=d[None]*t[:,None]; g=P[:,2]-height(P[:,0],P[:,1])-off
    i=np.argmax(g<0); return P[i] if g.min()<0 else None
if __name__=='__main__':
    M,T,h,e=tablet_pose(); print('M',M.round(3),'\nT',T.round(3),'h',h,'err',e,'normal',-M[:,1])
    B=M@np.array([[-TW/2,0,-h/2],[TW/2,0,-h/2]]).T+T[:,None]; print('esquinas inf',B.T.round(3),'suelo',height(B[0],B[1]).round(3))
    for v in (600,560,500,450,400): print(v,hit(300,v))
    print('punta',hit(404,383,.01)); 
    # silueta final
    xs=np.linspace(-.6,.6,400);ys=np.linspace(.3,40,6000);X,Y=np.meshgrid(xs/1.4,ys);X=X*Y;Z=height(X,Y)
    pr=proj(np.stack([X,Y,Z],-1)); s=pr[...,1].argmin(0)
    for u in range(0,601,60):
        i=np.argmin(abs(pr[s,np.arange(400),0]-u)); print(u,round(pr[s[i],i,1]),'prof',round(ys[s[i]],2))

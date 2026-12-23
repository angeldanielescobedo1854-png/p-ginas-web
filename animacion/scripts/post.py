"""Posproceso: desenfoque de movimiento analitico (trayectoria + profundidad del terreno), escala, gradacion suave y grano."""
import sys,os,cv2,numpy as np,math
sys.path.insert(0,'scripts'); import geo
src=open('scripts/scene.py').read(); a=src.index('from scipy.interpolate import CubicSpline'); b=src.index('cd = bpy.data.cameras')
N=312; exec(src[a:b])
OW,OH=1080,1110; SH=.42
def basis(f):
    p,y,pt,l=cam(np.clip(f,1-PRE,N)); fw=np.array([math.sin(y)*math.cos(pt),math.cos(y)*math.cos(pt),math.sin(pt)]); r=np.array([math.cos(y),-math.sin(y),0]); return p,r,np.cross(r,fw),fw,l
def flow(f):
    """px de salida por obturador, en rejilla gruesa"""
    gw,gh=108,111; p,r,u,fw,l=basis(f); F=l/36*OW
    X,Y=np.meshgrid((np.arange(gw)+.5)*OW/gw,(np.arange(gh)+.5)*OH/gh); d=((X-OW/2)/F)[...,None]*r-((Y-OH/2)/F)[...,None]*u+fw
    t=np.geomspace(.15,90,170); z=np.full(X.shape,1e4); done=np.zeros(X.shape,bool)
    for s in t:
        q=p+d*s; h=(q[...,2]<geo.height(q[...,0],q[...,1])+.03)&~done; z[h]=s; done|=h
    P=p+d*z[...,None]; o=[]
    for ff in(f-SH/2,f+SH/2):
        p2,r2,u2,w2,l2=basis(ff); v=P-p2; zz=np.maximum(v@w2,.05); F2=l2/36*OW; o.append(np.stack([OW/2+F2*(v@r2)/zz,OH/2-F2*(v@u2)/zz],-1))
    fl=np.clip(o[1]-o[0],-70,70).astype(np.float32); return cv2.resize(cv2.GaussianBlur(fl,(0,0),1.0),(OW,OH),interpolation=cv2.INTER_LINEAR)
YY,XX=np.mgrid[0:OH,0:OW].astype(np.float32); VG=1-.10*np.clip((np.hypot((XX/OW-.5)*1.1,(YY/OH-.5)*1.1)-.32)/.5,0,1)**2
def proc(i,o,f):
    im=cv2.imread(i).astype(np.float32)/255
    im=cv2.resize(im,(OW,OH),interpolation=cv2.INTER_CUBIC if im.shape[1]<=OW else cv2.INTER_AREA)
    im=np.clip(im+.55*(im-cv2.GaussianBlur(im,(0,0),1.15)),0,1)
    fl=flow(f); m=np.abs(fl).max()
    if m>.6:
        lin=im**2.2; n=int(np.clip(m*.7,5,31)); acc=0; rs=np.random.RandomState(f%2**32); jit=(rs.rand(OH,OW).astype(np.float32)-.5)/n
        for k in range(n): s=(k+.5)/n-.5+jit; acc=acc+cv2.remap(lin,XX+fl[...,0]*s,YY+fl[...,1]*s,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
        im=(acc/n)**(1/2.2)
    g=cv2.GaussianBlur(np.random.RandomState(1000+f).randn(OH,OW).astype(np.float32),(0,0),.7)*.011
    L=im.mean(2,keepdims=True); im=im*VG[...,None]+(g[...,None]*(1-.6*np.abs(2*L-1)))
    cv2.imwrite(o,np.round(np.clip(im,0,1)*255).astype(np.uint8),[cv2.IMWRITE_PNG_COMPRESSION,1])
if __name__=='__main__':
    from multiprocessing import Pool; import glob
    cv2.setNumThreads(1); ind,out=sys.argv[1:3]; OFF=PRE if ind.endswith('_pre') else 0; os.makedirs(out,exist_ok=True); fs=sorted(x for x in glob.glob(ind+'/[0-9]*.png') if 'tmp' not in x)
    J=[(x,out+'/'+os.path.basename(x),int(os.path.basename(x)[:4])-OFF) for x in fs]
    with Pool(4) as p: p.starmap(proc,J)
    print(len(J))

"""Etalonaje: exposición, bloom, destello anamórfico, tonemapping, viñeta. BGR lineal -> BGR 0..1"""
import cv2,numpy as np
def tonemap(x):
    # curva fílmica (Hable-ACES) mezclando luminancia y canal para conservar color saturado
    a,b,c,d,e=2.51,.03,2.43,.59,.14; g=lambda v:np.clip(v*(a*v+b)/(v*(c*v+d)+e),0,1)
    l=x.max(-1,keepdims=True)+1e-6; h=x/l*g(l); p=g(x); y=h*.45+p*.55; return np.clip(y,0,1)
EXP=[(0,60,1.15),(60,100,1.05),(100,220,.60),(220,260,1.2),(260,300,.78),(300,330,.95),(330,370,1.30),(370,391,.95),(391,410,1.25),(410,560,.60),(560,570,.95),(570,580,.60),(580,590,1.2),(590,600,.78),(600,610,1.3),(610,620,.95),(620,654,1.05),(654,720,1.0)]
def expo(f): return next((e for a,b,e in EXP if a<=f<b),1.)
def look(x,f,bloom=.16,streak=.05):
    x=np.nan_to_num(np.clip(x,0,200))*expo(f); h,w=x.shape[:2]; s=w/1920
    q=cv2.resize(x,(w//4,h//4),interpolation=cv2.INTER_AREA); br=np.maximum(q-1.0,0); br=br/(1+br*.10); g=sum(k*cv2.GaussianBlur(br,(0,0),r*s/4+.5) for k,r in ((.5,10),(.3,34),(.2,110)))
    st=cv2.GaussianBlur(np.maximum(q-3.0,0)/(1+.05*np.maximum(q-3.0,0)),(0,0),sigmaX=150*s/4,sigmaY=.8)*np.array([1.3,.75,.7],np.float32)
    x=x+cv2.resize((g*bloom*1.6+st*streak*6).astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC); x=np.maximum(x,0)
    y=tonemap(x*.92); yy,xx=np.mgrid[0:h,0:w].astype(np.float32); r2=((xx/w-.5)**2*1.1+(yy/h-.5)**2*1.2); y=y*(1-.75*r2)[...,None]
    y=np.where(y<=.0031308,y*12.92,1.055*np.clip(y,1e-6,None)**(1/2.4)-.055); m=y.mean(-1,keepdims=True); y=m+(y-m)*1.10; return np.clip((y-.5)*1.05+.495,0,1).astype(np.float32)
def read(p):
    import OpenEXR
    with OpenEXR.File(p) as f:
        c=f.channels(); k=next(iter(c)); a=c[k].pixels if len(c)==1 else np.stack([c[x].pixels for x in c],-1)
    return a[...,:3][...,::-1].astype(np.float32)   # RGB -> BGR

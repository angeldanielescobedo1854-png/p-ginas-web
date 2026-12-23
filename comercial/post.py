"""Posproceso: EXR lineal -> partículas 3D, bloom, destellos, color, grano -> PNG/crudo 4K.
python post.py f0 f1 --frames DIR --out DIR [--w 3840]"""
import os; os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'
import cv2,numpy as np,json,sys,argparse,math
from numba import njit
import OpenEXR
cv2.setNumThreads(1)
def readexr(p):
    c=OpenEXR.File(p).channels(); c=next((v for k,v in c.items() if k.endswith('RGB') or k.endswith('RGBA')),None) or c; return np.ascontiguousarray(c.pixels[...,:3]).astype(np.float32) if hasattr(c,'pixels') else np.stack([c[k].pixels for k in 'RGB'],-1).astype(np.float32)
ap=argparse.ArgumentParser(); ap.add_argument('f0',type=int); ap.add_argument('f1',type=int); ap.add_argument('--frames',required=True); ap.add_argument('--out',required=True); ap.add_argument('--w',type=int,default=3840); ap.add_argument('--step',type=int,default=1); ap.add_argument('--list'); a=ap.parse_args()
W=a.w; H=W*9//16; os.makedirs(a.out,exist_ok=True)
CUT=[('s1a',0,47),('s1b',48,95),('s2a',96,119),('s2b',120,131),('s2c',132,143),('s2d',144,155),('s2e',156,167),('s2f',168,191),('city',192,227),('fantasy',228,263),('space',264,287),('race',288,311),('ruins',312,335),('portal',336,359),('s4a',360,383),('s4b',384,395),('s4c',396,407),('s4d',408,455),('s4e',456,479),('s5a',480,551),('s5b',552,647)]
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
BL=np.array((.06,.32,1.)); IC=np.array((.45,.72,1.)); EM=np.array((1.,.36,.07))
# ---------- partículas proyectadas con la cámara real ----------
@njit(cache=True)
def splat(img,x0,y0,x1,y1,r,I,col):
    h,w,_=img.shape
    for i in range(len(x0)):
        dx=x1[i]-x0[i]; dy=y1[i]-y0[i]; L=math.sqrt(dx*dx+dy*dy); R=r[i]
        if L>w: continue
        n=int(min(L/max(R*.6,.5)+1,90)); e=I[i]/(n*R*R); m=int(R*1.2+1.5)
        for k in range(n):
            t=(k+.5)/n; cx=x0[i]+dx*t; cy=y0[i]+dy*t
            if cx<-m or cy<-m or cx>w+m or cy>h+m: continue
            for yy in range(max(0,int(cy)-m),min(h,int(cy)+m+1)):
                for xx in range(max(0,int(cx)-m),min(w,int(cx)+m+1)):
                    d=math.sqrt((xx-cx)**2+(yy-cy)**2); v=min(max(R+.5-d,0.),1.)
                    if v>0:
                        for c in range(3): img[yy,xx,c]+=e*v*col[i,c]
PW=1920; PH=1080
def proj(P,cam):
    m=np.array(cam['m']); q=P@m[:3,:3].T+m[:3,3]; z=-q[:,2]; ok=z>.05; zz=np.where(ok,z,1); s=cam['lens']/36*PW; return PW/2+q[:,0]/zz*s,PH/2-q[:,1]/zz*s,z,ok
def draw(img,P0,P1,I,col,size,cams):
    x0,y0,z0,o0=proj(P0,cams[0]); x1,y1,z1,o1=proj(P1,cams[1]); ok=o0&o1&(I>1e-4); c=cams[0]; s=c['lens']/36*PW; z=(z0+z1)/2
    r=np.maximum(size*s/np.maximum(z,.05),.55)
    if c['foc']>0: r=r+np.abs(1/np.maximum(z,.05)-1/c['foc'])*(c['lens']*.1/c['fs'])*s*.004
    r=np.minimum(r,46); near=np.clip(z/.5,0,1)
    splat(img,x0[ok],y0[ok],x1[ok],y1[ok],r[ok],(I*near)[ok],np.asarray(col)[ok])
CAM={}
def cams(shot,f):
    if shot not in CAM: CAM[shot]=json.load(open(f'{a.frames}/cam_{shot}.json'))
    return CAM[shot][str(f)]
_c={}
def cache(k,fn):
    if k not in _c: _c[k]=fn()
    return _c[k]
def field(seed,n,lo,hi,mix=.12):
    r=np.random.RandomState(seed); P=r.uniform(lo,hi,(n,3)); I=r.gamma(1.1,1.,n); c=np.where(r.rand(n)[:,None]<mix,EM,np.where(r.rand(n)[:,None]<.5,BL,IC)); return P,I,c,r.normal(size=(n,3)),r.uniform(0,6.28,(n,3))
def dust(img,shot,f,box,n,size,I,drift=.01,mix=.1,vel=(0,0,0)):
    P,g,c,d,ph=cache(shot,lambda:field(sum(map(ord,shot)),n,*box,mix)); q=lambda t:P+np.array(vel)*t+drift*(d*t*.35+3*np.sin(ph+t*.06)); tw=.6+.4*np.sin(ph[:,0]+f*.35); draw(img,q(f-.25),q(f+.25),g*I*tw,c,size,cams(shot,f))
def textpts(body,h=None,w=None,line=.8,n=90000):
    """puntos dentro de las letras, misma tipografía y encuadre que el texto 3D"""
    from PIL import Image,ImageDraw,ImageFont
    here=os.path.dirname(os.path.abspath(__file__)); F=ImageFont.truetype(here+'/assets/fonts/ArchivoXB.ttf',300); L=body.split('\n'); M=Image.new('L',(3400,300*len(L)+400)); D=ImageDraw.Draw(M)
    for i,s in enumerate(L): D.text((1700,300+i*270),s,font=F,fill=255,anchor='ms')
    m=np.array(M)>128; ys,xs=np.where(m); x0,x1,y0,y1=xs.min(),xs.max(),ys.min(),ys.max(); r=np.random.RandomState(3); k=r.randint(len(xs),size=n); s=h/(y1-y0) if h else w/(x1-x0)
    return np.stack([(xs[k]-(x0+x1)/2)*s,np.zeros(n),-(ys[k]-(y0+y1)/2)*s],1),s*(x1-x0)
def shatter(img,shot,f,body,h,size,f0,f1,push):
    """las letras se deshacen: cada punto nace cuando pasa el barrido de disolución"""
    def mk():
        P,w=textpts(body,h=h); r=np.random.RandomState(5); s=h/ {1:.7,2:1.55,3:2.35}[body.count('\n')+1]; W=w/2/s; x=P[:,0]/s+r.normal(0,.35,len(P)); u=np.clip((x+W+1.6)/(2*W+3.2),0,1); t=.5-np.sin(np.arcsin(1-2*u)/3); return P,f0+(f1-f0)*t,r.normal(size=(len(P),3)),r.gamma(1.2,1.,len(P)),np.where(r.rand(len(P))[:,None]<.10,EM,np.where(r.rand(len(P))[:,None]<.6,BL,IC)),r.uniform(0,6.28,(len(P),3))
    P,tb,v,g,c,ph=cache('sh'+shot,mk)
    def pos(t):
        q=np.maximum(t-tb,0)[:,None]; k=1-np.exp(-q*.10); return P+(v*np.array([.9,1.6,.75])+np.array(push))*k*1.5+.22*np.sin(ph+q*.16+P[:,[2,0,1]]*1.6)*np.minimum(q*.12,1)
    age=f-tb; I=np.where(age>0,np.exp(-np.maximum(age,0)/11.)*g,0); draw(img,pos(f-.25),pos(f+.25),I*2.0,c,size,cams(shot,f))
def particles(img,shot,f):
    if shot=='s1a':
        dust(img,shot,f,((-14,-12,-7),(14,16,7)),5200,.007,1.5,.05); shatter(img,shot,f,'EL\nMUNDO...',3.65,.008,31,47,(.5,-1.6,.1))
        P,g,c,d,ph=cache('tr',lambda:field(77,9000,(-17,-1.6,-.1),(17,-1.4,.1),.06)); tb=1+8*(P[:,0]+26)/52; q=np.maximum(f-tb,0)[:,None]; pos=P+d*(1-np.exp(-q*.12))*np.array([.35,.8,.8]); draw(img,pos,pos+d*.02,np.where(f>tb,np.exp(-(f-tb)/9.)*g*3,0),c,.007,cams(shot,f))
    elif shot=='s1b': dust(img,shot,f,((-12,-9,-6),(12,40,6)),9000,.007,1.5,.05); shatter(img,shot,f,'...ESTÁ\nEN TUS\nMANOS.',4.75,.008,69,86,(.3,1.6,.1))
    elif shot in('s2a','s2f'): dust(img,shot,f,((-4,-4,-2.5),(4,5,2.5)),2600,.0035,1.1,.02)
    elif shot in('s2b','s2c','s2d','s2e'): dust(img,shot,f,((-1.6,-1.4,-1.2),(1.6,.6,1.6)),420,.0012,.9,.006)
    elif shot=='city': dust(img,shot,f,((-5,-14,0),(5,60,22)),3500,.008,.5,.08)
    elif shot=='fantasy': dust(img,shot,f,((-14,-4,0),(14,60,18)),2200,.012,.5,.12,.5)
    elif shot=='ruins': dust(img,shot,f,((-14,4,0),(14,60,18)),3200,.010,.55,.06,.75)
    elif shot=='race': dust(img,shot,f,((-7,-30,0),(7,100,5)),2600,.010,1.4,.0,.45,(0,-3.3,0))
    elif shot=='portal': dust(img,shot,f,((-6,-8,-6),(6,60,6)),5200,.010,1.6,.0,.2,(0,-1.2,0)) if 0 else dust(img,shot,f,((-6,400,-6),(6,470,6)),5200,.010,1.6,.0,.2,(0,-1.2,0))
    elif shot in('s4a','s4d','s4e'): dust(img,shot,f,((-8,-8,0),(8,6,6)),3000,.005,1.1,.03)
    elif shot in('s4b','s4c'): dust(img,shot,f,((-2.5,-3,0),(2.5,1,4)),700,.0018,.9,.01)
    elif shot=='s5a': dust(img,shot,f,((-7,-7,0),(7,6,5.5)),6500,.005,1.5,.05)
    elif shot=='s5b':
        P,g,c,d,ph=cache('lb',lambda:field(31,14000,-1,1,.16)); q=max(f-564,0); dr=d/np.linalg.norm(d,axis=1)[:,None]; R=lambda t:(np.array([0,0,1.78])+dr*np.array([1.25,1.,1.])*((.8+(g[:,None]*2.6+.6)*(1-math.exp(-max(t-564,0)*.085))))); 
        if q>0: draw(img,R(f-.25),R(f+.25),g*2.6*math.exp(-q/15.),c,.0055,cams(shot,f))
        dust(img,shot,f,((-9,-9,-5),(9,6,5)),1500,.005,.55*float(ss(566,600,f)),.03)
# ---------- óptica y color ----------
def up(x,w,h): return cv2.resize(x,(w,h),interpolation=cv2.INTER_CUBIC)
def bloom(x,amt,streak):
    y=cv2.resize(x,(960,540),interpolation=cv2.INTER_AREA); b=np.maximum(y-.85,0); b=b/(1+b.max(2,keepdims=True)*.05); out=np.zeros_like(y)
    for s,w in ((3,.42),(9,.28),(26,.18),(70,.12)):
        k=max(1,int(s//4)); z=cv2.resize(b,(960//k,540//k),interpolation=cv2.INTER_AREA); z=cv2.GaussianBlur(z,(0,0),s/k); out+=w*cv2.resize(z,(960,540),interpolation=cv2.INTER_LINEAR)
    if streak: st=cv2.GaussianBlur(np.maximum(y-3.,0),(0,0),sigmaX=70,sigmaY=.9); out+=st.mean(2,keepdims=True)*np.float32((.08,.35,1.))*streak
    out[...,1]+=out[...,2]*.10; return out*amt
def rays(x,sx,sy,amt,col):
    y=cv2.resize(x,(480,270),interpolation=cv2.INTER_AREA); y=np.maximum(y.mean(2)-.75,0); acc=np.zeros_like(y); 
    for i in range(28): s=1+i*.022; M=np.float32([[s,0,sx*480*(1-s)],[0,s,sy*270*(1-s)]]); acc+=cv2.warpAffine(y,M,(480,270))*(.93**i)
    return cv2.GaussianBlur(acc/14,(0,0),2)[...,None]*np.float32(col)*amt
def tone(x):
    """curva fílmica con conservación parcial de tono: el azul sigue siendo azul"""
    x=np.maximum(x,0); f=lambda v:np.clip((v*(2.51*v+.03))/(v*(2.43*v+.59)+.14),0,1); p=f(x*.72); m=np.maximum(x.max(2,keepdims=True),1e-5); q=x/m*f(m*.72); d=np.clip((m-3)/14,0,1)*.75; q=q+(1-q)*d*f(m*.72); return .42*p+.58*q
GR={'city':(1.1,1.12,1.15,(.92,1.,1.12)),'fantasy':(1.12,1.2,1.25,(1.,1.,1.03)),'space':(1.2,1.1,1.1,(1.,1.,1.05)),'race':(1.2,1.1,1.12,(.98,1.,1.06)),'ruins':(1.25,1.2,1.15,(1.02,1.,1.)),'portal':(1.05,1.05,1.05,(1,1,1))}
FL={96:(1.,BL),120:(.35,IC),132:(.35,IC),144:(.35,IC),156:(.35,IC),168:(.7,BL),192:(1.6,IC),228:(.9,IC),264:(.8,BL),288:(.9,IC),312:(.8,EM),336:(.8,BL),360:(1.3,IC),384:(.35,BL),396:(.35,BL),408:(.45,BL),456:(.5,BL),480:(1.6,IC),564:(1.5,IC),12:(.5,BL),51:(.5,BL)}
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); rad2=((xx/W-.5)**2*1.15+(yy/H-.5)**2)
def frame(f):
    shot=next(s for s,p,q in CUT if p<=f<=q); src=readexr(f'{a.frames}/{f:04d}.exr'); src=np.nan_to_num(np.clip(src,0,400)); src[...,1]=np.maximum(src[...,1],np.minimum(src[...,2]*.24,src[...,2]))
    if f==0: src*=0
    pl=np.zeros((PH,PW,3),np.float64); particles(pl,shot,f); pl=pl.astype(np.float32)
    x=up(src,PW,PH) if src.shape[1]!=PW else src
    bl=bloom(x+pl,.50 if shot not in('fantasy','ruins','race') else .34,.05 if shot not in('fantasy','ruins') else 0)
    if shot=='ruins': bl+=rays(x,.62,.12,.35,(1.,.72,.42))
    if shot=='fantasy': bl+=rays(x,.52,.2,.30,(1.,.85,.68))
    g=0.
    for k,(v,c) in FL.items():               # destellos en el golpe (y anticipación breve)
        d=f-k; e=v*(math.exp(-d/2.1) if d>=0 else (.45*v if d==-1 and k in(96,192,360,480) else 0))
        if e>.01: g=g+e*np.float32(c)
    # barrido de luz diagonal en transiciones
    big=np.clip(up(src,W,H),0,None)+up(pl,W,H).clip(0)+cv2.resize(bl,(W,H),interpolation=cv2.INTER_LINEAR)
    sh=cv2.GaussianBlur(big,(0,0),W/1700); big=np.clip(big+(np.clip(big,0,2)-np.clip(sh,0,2))*.55,0,None)       # nitidez de salida
    if np.ndim(g):
        big=big*(1+g.max()*.45)+g*(.05+.42*np.exp(-rad2*7))[...,None]
        q=[k for k in FL if 0<=f-k<9 and FL[k][0]>=.7]
        if q: t=(f-q[-1])/9; band=np.exp(-((xx/W+.35*(yy/H)-(-.2+1.9*t))/.05)**2)*(1-t); big+=band[...,None]*np.float32(BL)*.55
    if shot=='s5b' and f<566: pass
    ex,con,sat,wb=GR.get(shot,(1.15,1.08,1.08,(1,1,1.02))); big*=ex*np.float32(wb); big*=(1-1.05*rad2[...,None]); y=tone(big)
    l=y@np.float32((.2126,.7152,.0722)); y=l[...,None]+(y-l[...,None])*sat; y=np.clip(y,0,1)**(1/2.2); y=np.clip(.5+(y-.5)*con-(con-1)*.02,0,1)
    ca=.0011*W/2                                   # aberración cromática leve en bordes
    mx=lambda s:(xx+(xx/W-.5)*2*ca*s,yy+(yy/H-.5)*2*ca*s*.56); y=np.stack([cv2.remap(y[...,0],*mx(-1),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE),y[...,1],cv2.remap(y[...,2],*mx(1),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)],2)
    r=np.random.RandomState(f); gn=r.standard_normal((H//2,W//2)).astype(np.float32); gn=cv2.resize(gn,(W,H),interpolation=cv2.INTER_CUBIC); y+=gn[...,None]*.0065*(.35+1.3*np.sqrt(np.clip(l,0,1))*(1-np.clip(l,0,1)))[...,None]
    if f>=640: y*=1-.0*((f-640)/8)
    return (np.clip(y,0,1)*255+r.rand(H,W,1).astype(np.float32)*.99).astype(np.uint8)
for f in ([int(q) for q in a.list.split(',')] if a.list else range(a.f0,a.f1+1,a.step)):
    p=f'{a.out}/{f:04d}.png'
    if os.path.exists(f'{a.frames}/{f:04d}.exr') and not os.path.exists(p): cv2.imwrite(p+'.t.png',frame(f)[...,::-1],[cv2.IMWRITE_PNG_COMPRESSION,1]); os.replace(p+'.t.png',p); print('POST',f,flush=True)

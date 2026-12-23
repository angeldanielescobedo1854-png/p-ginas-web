"""Compositor 4K: python comp.py f0 f1 [--w 3840] [--src dir] [--out dir] [--list a,b,c]"""
import sys,os,json,math,argparse
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,cv2
cv2.setNumThreads(1)
from config import *; from anim import *; import glyphs
from PIL import Image
ap=argparse.ArgumentParser();ap.add_argument('f0',type=int);ap.add_argument('f1',type=int);ap.add_argument('--w',type=int,default=3840);ap.add_argument('--src',default=BASE+'/frames');ap.add_argument('--out',default=BASE+'/png');ap.add_argument('--list');ap.add_argument('--ext',default='png')
a=ap.parse_args();W=a.w;H=W*9//16;S=W/3840
def shot_of(f):
    for n,(x,y) in SHOTS.items():
        if round(x*FPS)<=f<round(y*FPS):return n
def load(f):
    p=f'{a.src}/{f:04d}.npz'
    if os.path.exists(p):
        d=np.load(p);return d['rgb'].astype(np.float32),d['m'].astype(np.float32)/255
    from ioexr import read;return read(p[:-4]+'.exr')
_g={}
def glyph(ch,px):
    k=(ch,px)
    if k not in _g:
        im,rc=glyphs.mask(ch,px,pad=max(8,px//25));m=np.asarray(im,np.float32)/255
        b=cv2.GaussianBlur(m,(0,0),px*.012);gx=cv2.Sobel(b,cv2.CV_32F,1,0,ksize=3);gy=cv2.Sobel(b,cv2.CV_32F,0,1,ksize=3)
        ed=np.clip((gx*.35+gy*1.0)*px*.010,-1,1)
        _g[k]=(m,ed,rc)
    return _g[k]
def proj(M,lens,P):
    c=(M[:3,:3]@P.T+M[:3,3:4]).T;z=-c[:,2]
    f=lens/36*W
    return np.stack([W/2+f*c[:,0]/z,H/2-f*c[:,1]/z],-1),z
def text_layer(tx,mats,t,span=.5,tint=(1,1,1)):
    """mats: [(t_rel_fotograma, M4x4, lens)]; devuelve color premultiplicado y alfa"""
    acc=np.zeros((H,W,4),np.float32);ls,_,_=glyphs.layout(tx);n=len(ls);ya=math.radians(tx['yaw'])
    R=np.array([math.cos(ya),math.sin(ya),0]);N=np.array([math.sin(ya),-math.cos(ya),0]);O=np.array(tx['origin'],float)
    T=np.array([m[0] for m in mats])
    # nº de submuestras según el recorrido real en pantalla durante la obturación
    dm=0
    for l in ls[::max(1,n//6)]+ls[-1:]:
        P2=[]
        for q in(-.25,.25):
            w=_lag(T,q);M=sum(m[1]*x for m,x in zip(mats,w));L_=sum(m[2]*x for m,x in zip(mats,w));(dx,dn,dz),_s,al=letter_state(tx,l['i'],n,t+q/FPS)
            pp,z=proj(M,L_,np.array([O+R*(l['x']+dx)+N*dn+np.array([0,0,l['z']+dz])]));P2.append(pp[0] if al>0 and z[0]>.5 else None)
        if P2[0] is not None and P2[1] is not None:dm=max(dm,float(np.abs(P2[0]-P2[1]).max()))
    ns=int(np.clip(math.ceil(dm/(9*S)),3,28))
    for q in np.linspace(-.25,.25,ns):
        M=sum(m[1]*w for m,w in zip(mats,_lag(T,q)));lens=sum(m[2]*w for m,w in zip(mats,_lag(T,q)));tt=t+q/FPS
        lay=np.zeros((H,W,4),np.float32)
        items=[]
        for l in ls:
            (dx,dn,dz),sc,al=letter_state(tx,l['i'],n,tt)
            if al<=0:continue
            C=O+R*(l['x']+dx)+N*dn+np.array([0,0,l['z']+dz]);p,z=proj(M,lens,np.array([C]))
            if z[0]<.3:continue
            items.append((z[0],l,C,al))
        for z,l,C,al in sorted(items,key=lambda x:-x[0]):
            pxm=lens/36*W/max(z,.3);want=pxm*l['m']*glyphs.PX
            px=int(min(2400,max(60,2**math.ceil(math.log2(max(want,60))*4)**1 if False else want*1.15)))
            px=int(np.clip(2**(math.ceil(math.log2(px)*3)/3),64,2400))
            m,ed,rc=glyph(l['ch'],px);k=glyphs.PX/px*l['m'];h,w=m.shape
            NL=int(np.clip(tx['depth']*pxm/max(z,1)*1.4*S**0/ (6*S),6,22))
            for d in range(NL,-1,-1):
                D=-N*tx['depth']*d/NL
                q3=np.array([C+D+R*(x*k)+np.array([0,0,y*k]) for x,y in((rc[0],rc[3]),(rc[2],rc[3]),(rc[2],rc[1]),(rc[0],rc[1]))]);p,zz=proj(M,lens,q3)
                if zz.min()<.15:continue
                x0,y0=np.floor(p.min(0)).astype(int)-1;x1,y1=np.ceil(p.max(0)).astype(int)+2;x0,y0=max(x0,0),max(y0,0);x1,y1=min(x1,W),min(y1,H)
                if x1<=x0 or y1<=y0:continue
                A=cv2.getPerspectiveTransform(np.float32([(0,0),(w,0),(w,h),(0,h)]),np.float32(p-[x0,y0]))
                mm=cv2.warpPerspective(m,A,(x1-x0,y1-y0),flags=cv2.INTER_LINEAR)*al;v=lay[y0:y1,x0:x1]
                if d==0:
                    e=cv2.warpPerspective(ed,A,(x1-x0,y1-y0),flags=cv2.INTER_LINEAR)
                    yy=np.linspace(y0,y1,y1-y0)[:,None]/H;xx=np.linspace(x0,x1,x1-x0)[None]/W
                    s=(xx+.25*yy-.1);c=1.02+.16*np.exp(-((s-((tt*.55)%1.8-.3))/.09)**2)-.22*np.clip(yy-.2,0,1)
                    c=np.clip(c+e*.55,0.05,2.2);col=c[...,None]*np.array(tint,np.float32)
                else:
                    f=1-d/NL;col=np.array([.030+.10*f**2,.028+.075*f**2,.030+.08*f**2],np.float32)*np.array([1.25,1,1],np.float32)
                v[...,:3]=v[...,:3]*(1-mm[...,None])+col*mm[...,None];v[...,3]=v[...,3]*(1-mm)+mm
        acc+=lay
    acc/=ns;return acc[...,:3],acc[...,3]
def _lag(T,q):
    if len(T)==1:return [1.]
    a_,b_,c_=T
    return [(q-b_)*(q-c_)/((a_-b_)*(a_-c_)),(q-a_)*(q-c_)/((b_-a_)*(b_-c_)),(q-a_)*(q-b_)/((c_-a_)*(c_-b_))]
CAMS={}
def cammats(n,f):
    if n not in CAMS:CAMS[n]=json.load(open(f'{BASE}/cam/{n}.json'))
    return [(q,np.array(r['M']),r['lens']) for q,r in zip((-.25,0,.25),CAMS[n][str(f)])]
def blur(im,s):
    """gaussiano rápido por reducción"""
    k=max(1,int(s/4));h,w=im.shape[:2]
    if k>1:im=cv2.resize(im,(max(w//k,2),max(h//k,2)),interpolation=cv2.INTER_AREA)
    im=cv2.GaussianBlur(im,(0,0),s/k)
    return cv2.resize(im,(w,h),interpolation=cv2.INTER_CUBIC) if k>1 else im
def finish(im,f,bloom=1.):
    sm=cv2.resize(im,(W//4,H//4),interpolation=cv2.INTER_AREA);w4=W//4
    br=np.clip(sm-.85,0,14);g=.42*blur(br,w4*.004)+.24*blur(br,w4*.014)+.12*blur(br,w4*.045)+.05*blur(br,w4*.12)
    hot=np.clip(sm-3.2,0,14);hh=cv2.resize(hot,(w4,H//4//2),interpolation=cv2.INTER_AREA)
    st=cv2.blur(cv2.blur(hh,(w4//5|1,1)),(w4//7|1,1));st=cv2.GaussianBlur(st,(0,0),1);st=cv2.resize(st,(w4,H//4))
    g=g+.30*st*np.array([1.,.93,.95],np.float32)
    im=im+bloom*cv2.resize(g,(W,H),interpolation=cv2.INTER_CUBIC)
    x=np.maximum(im,0)*.92;y=(x*(2.51*x+.03))/(x*(2.43*x+.59)+.14)
    y=np.clip(y,0,1);l=y@np.array([.2126,.7152,.0722],np.float32);y=l[...,None]+(y-l[...,None])*1.06
    yy,xx=np.mgrid[-1:1:H*1j,-1:1:W*1j].astype(np.float32);y*=(1-.20*np.clip((xx**2*.8+yy**2*.5),0,1.3)**1.5)[...,None]
    y=np.clip(y,0,1)**(1/2.2)
    rg=np.random.RandomState(f);gr=cv2.resize(rg.normal(0,1,(H//2,W//2)).astype(np.float32),(W,H),interpolation=cv2.INTER_LINEAR)
    y+=(gr*.0085*(.25+.75*np.sqrt(np.clip(l,0,1))))[...,None]+(rg.random_sample((H,W,1)).astype(np.float32)-.5)/255
    return (np.clip(y,0,1)*255+.5).astype(np.uint8)
def redline(im,t):
    k=seg(t,.42,.92);fo=1-smooth(seg(t,.86,1.25))
    if k<=0 or fo<=0:return im
    hd=lerp(-.1,1.45,io(k,1.6));tl=lerp(-.6,1.0,inn(seg(t,.5,1.1),1.7));x=np.linspace(0,1,W,dtype=np.float32);y=np.arange(H,dtype=np.float32)-H*.5
    e=np.clip((x-tl)/max(hd-tl,1e-3),0,1)**1.4*(x<hd)*np.clip((hd-x)*90,0,1)
    th=2.6*S*(1+.8*math.sin(math.pi*k));pr=np.exp(-(y/th)**2)+.022*np.exp(-np.abs(y)/(70*S))
    v=(pr[:,None]*e[None])*fo;hot=np.exp(-((x-hd+.012)/.03)**2)[None]*pr[:,None]*fo
    return im+v[...,None]*np.array([11,.12,.10],np.float32)+hot[...,None]*np.array([14,5,4.5],np.float32)
def sweep(im,t,tc,col,dur=.26,ang=.35,gain=2.2):
    """barrido de luz en el corte"""
    k=seg(t,tc-dur*.45,tc+dur*.55)
    if k<=0 or k>=1:return im
    y,x=np.mgrid[0:1:(H//8)*1j,0:1:(W//8)*1j].astype(np.float32);p=x+ang*(y-.5)*.6;c=lerp(-.35,1.35,k)
    b=np.exp(-((p-c)/.13)**2)+.35*np.exp(-((p-c)/.32)**2);e=math.sin(math.pi*k)
    return im+cv2.resize(b*e*gain,(W,H),interpolation=cv2.INTER_CUBIC)[...,None]*np.array(col,np.float32)
WH=(1,.97,.96);RD=(1.25,.07,.06)
SWEEPS=[(4.0,WH,1.6),(5.5,RD,.8),(7.0,WH,1.0),(9.0,RD,2.0),(12.0,WH,.8),(13.0,WH,1.2),(18.25,RD,1.7),(21.0,WH,2.0),(23.5,WH,2.0)]
END=dict(lines=['ACCELERATE','THE FUTURE.'],cap=.80,gap=.25,origin=(0,0,-.10),yaw=0,depth=.20,t0=27.0,stag=.022,dur=.55,mode='deep')
_logo=None
def logo():
    global _logo
    if _logo is None:
        im=np.asarray(Image.open(ASSETS+'/logo/Tesla_logo.png').convert('RGB')).astype(np.float32)/255
        m=np.clip((1-im[...,1])/(1-im[...,1].min()),0,1);ys=np.where(m.max(1)>.5)[0];cut=1850
        def crop(q):
            y=np.where(q.max(1)>.5)[0];x=np.where(q.max(0)>.5)[0];return q[y[0]-6:y[-1]+7,x[0]-6:x[-1]+7]
        _logo=(crop(m[:cut]),crop(m[cut:]))
    return _logo
def put(im,m,cx,cy,h,col,al):
    w=h*m.shape[1]/m.shape[0];A=np.float32([[w/m.shape[1],0,cx-w/2],[0,h/m.shape[0],cy-h/2]])
    src=m if h>m.shape[0]*.5 else cv2.resize(m,None,fx=max(h*1.5/m.shape[0],.05),fy=max(h*1.5/m.shape[0],.05),interpolation=cv2.INTER_AREA)
    A=np.float32([[w/src.shape[1],0,cx-w/2],[0,h/src.shape[0],cy-h/2]]);k=cv2.warpAffine(src,A,(W,H),flags=cv2.INTER_LINEAR)[...,None]*al
    return im*(1-k)+k*col
def endcard(t):
    im=np.zeros((H,W,3),np.float32);sym,wm=logo();k=smooth(seg(t,26.5,30));zoom=1+.018*k
    a1=smooth(seg(t,26.62,26.95));y=np.linspace(0,1,H,dtype=np.float32)[:,None,None];x=np.linspace(0,1,W,dtype=np.float32)[None,:,None]
    if a1>0:
        sc=lerp(1.35,1,expo(seg(t,26.58,27.0)));flash=3.2*math.exp(-max(t-26.72,0)*6)
        col=np.array([.93,.018,.03],np.float32)*(1.0+flash)+np.array([1.4,1.3,1.3],np.float32)*np.exp(-((x+.3*y-lerp(.1,1.1,seg(t,27.5,28.5)))/.035)**2)*.5
        im=put(im,sym,W/2,H*.5-H*.305*zoom,H*.215*zoom*sc,col,a1)
    d=12.6-.22*k;M=np.eye(4);M[:3,:3]=np.array([[1,0,0],[0,0,1],[0,-1,0]]);M[:3,3]=M[:3,:3]@-np.array([0,-d,1.10])
    mats=[(0,M,49.)]
    if t>=END['t0']:
        c,al=text_layer(END,mats,t);im=im*(1-al[...,None])+c
    a2=smooth(seg(t,27.75,28.2))
    if a2>0:im=put(im,wm,W/2,H*.5+H*.405*zoom,H*.050*zoom,np.array([.86,.87,.89],np.float32),a2)
    return im
def frame(f):
    t=f/FPS;n=shot_of(f);bl=1.
    if n is None:
        im=np.zeros((H,W,3),np.float32) if t<SHOTS['s1'][0] else endcard(t)
        if t>5:bl=.75
    else:
        lo,m=load(f);lo=np.minimum(lo,60)
        im=np.maximum(cv2.resize(lo,(W,H),interpolation=cv2.INTER_LANCZOS4),0)
        if W>lo.shape[1]:
            b=cv2.GaussianBlur(im,(0,0),1.6*S*2);d=np.clip(im-b,-.25,.25);im=np.maximum(im+.55*d,0)
        if n in TEXTS and t>=TEXTS[n]['t0']-.03:
            tx=TEXTS[n];c,al=text_layer(tx,cammats(n,f),t)
            if tx['occ']:
                mk=1-cv2.resize(m,(W,H),interpolation=cv2.INTER_CUBIC).clip(0,1);c=c*mk[...,None];al=al*mk
            if n=='s3e':im=im*(1-.45*smooth(seg(t,13.0,13.35))*(1-cv2.resize(m,(W,H)))[...,None])
            im=im*(1-al[...,None])+c
        if n=='s4a': # la luz invade el encuadre al cruzar el parabrisas
            k=inn(seg(t,15.38,15.75),1.7);yy,xx=np.mgrid[-.56:.56:(H//8)*1j,-1:1:(W//8)*1j].astype(np.float32)
            g=np.exp(-(xx**2+yy**2)/(2*(.05+.75*k)**2))*k*3.0;im=im+cv2.resize(g,(W,H),interpolation=cv2.INTER_CUBIC)[...,None]*np.array(WH,np.float32)
        if n=='s4b':im=im+(1-expo(seg(t,15.75,16.05)))*1.6*np.array(WH,np.float32)
        if n=='s1':im=im*smooth(seg(t,.75,1.1)) if t<1.1 else im
        if n=='s5b':im=im*(1-smooth(seg(t,26.3,26.5)))
    if t<1.3:im=redline(im.astype(np.float32),t)
    for tc,c,g in SWEEPS:im=sweep(im,t,tc,c,gain=g)
    if 26.6<t<27.0:pass
    return finish(im.astype(np.float32),f,bl)
if __name__=='__main__':
    os.makedirs(a.out,exist_ok=True)
    for f in([int(x) for x in a.list.split(',')] if a.list else range(a.f0,a.f1)):
        p=f'{a.out}/{f:04d}.{a.ext}'
        if os.path.exists(p) and not a.list:continue
        o=frame(f)[...,::-1];cv2.imwrite(p+'.tmp.'+a.ext,o,[cv2.IMWRITE_PNG_COMPRESSION,1] if a.ext=='png' else [cv2.IMWRITE_JPEG_QUALITY,93]);os.replace(p+'.tmp.'+a.ext,p)

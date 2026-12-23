# Acabado 4K: etalonaje, bloom, tipografía cinética nativa, transiciones, grano. uso: post.py salida ancho f0 f1 [frames sueltos]
import os,sys,math,subprocess,functools,numpy as np,cv2,OpenEXR
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(1); W0='/tmp/claude-0/s/286039422077/scratchpad/w/'; W=int(sys.argv[2]); H=W*9//16; Z=W/3840
GR=np.array([30,215,96],np.float32)/255; WH=np.array([1,1,1],np.float32); BK=np.array([.02,.025,.022],np.float32)
def hx(h): return np.array([int(h[i:i+2],16) for i in(0,2,4)],np.float32)/255
def ss(a,b,x): x=min(1,max(0,(x-a)/(b-a))); return x*x*(3-2*x)
def eo(a,b,x,p=3): x=min(1,max(0,(x-a)/(b-a))); return 1-(1-x)**p
def ei(a,b,x,p=3): x=min(1,max(0,(x-a)/(b-a))); return x**p
def back(a,b,x,s=1.7): x=min(1,max(0,(x-a)/(b-a)))-1; return 1+x*x*((s+1)*x+s)
def beat(f,d=12,k=5.): return math.exp(-k*((f%d)/d))
def mix(a,b,t): return a+(b-a)*t
CUTS=[0,28,96,144,192,240,288,336,384,408,432,450,474,492,528,552,576,624,720]
# ---------- tipografía
@functools.lru_cache(400)
def mask(s,wd,cap,track=0):
    """máscara recortada; cap = altura de mayúscula en px, wd = eje de anchura 62–125"""
    F=ImageFont.truetype(W0+'fonts/ArchivoVar.ttf',int(round(cap/.686))); F.set_variation_by_axes([900,wd]); 
    xs=[];x=0.
    for i,c in enumerate(s): xs.append(x); x+=F.getlength(s[i:i+2])-(F.getlength(s[i+1]) if i+1<len(s) else 0)+track
    im=Image.new('L',(int(x+cap),int(cap*1.7))); d=ImageDraw.Draw(im)
    for c,q in zip(s,xs): d.text((q+cap*.3,cap*1.25),c,font=F,fill=255,anchor='ls')
    a=np.array(im); c=np.where(a.max(0)>8)[0]; return a[int(cap*.05):int(cap*1.45),c[0]:c[-1]+1]   # línea base en .~1.03cap
def fitw(s,w,cap):
    """elige la anchura de la fuente que llena w px"""
    lo,hi=62,125
    for _ in range(6): m=(lo+hi)/2; lo,hi=(m,hi) if mask(s,int(m),int(cap)).shape[1]<w else (lo,m)
    return mask(s,int(lo),int(cap))
def lay(cv,m,cx,cy,sx,sy,col,al=1.,rot=0.,n=1):
    """cx,cy,sx,sy,rot pueden ser funciones de t∈[0,1] (obturador) para motion blur"""
    g=lambda v,t:v(t) if callable(v) else v; h,w=m.shape; acc=None; k=n
    for i in range(k):
        t=i/max(1,k); c,s=math.cos(g(rot,t)),math.sin(g(rot,t)); X,Y=g(sx,t),g(sy,t)
        M=np.array([[c*X,-s*Y,0],[s*X,c*Y,0]],np.float32); M[:,2]=[g(cx,t)-M[0,0]*w/2-M[0,1]*h/2,g(cy,t)-M[1,0]*w/2-M[1,1]*h/2]
        a=cv2.warpAffine(m,M,(W,H),flags=cv2.INTER_AREA if X<.7 else cv2.INTER_LINEAR); acc=a.astype(np.float32) if acc is None else acc+a
    a=(acc*(al/255/k))[...,None]; cv*=1-a; cv+=a*col; return a
def rows(a): return lambda: None
def flat(c): return np.ones((H,W,3),np.float32)*c
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); U=(xx-W/2)/H; V=(yy-H/2)/H; RAD=np.sqrt(U*U+V*V)
def aa(d,w=1.2): return np.clip(.5-d*H/w,0,1)[...,None]
def shape(cv,d,col,al=1.): a=aa(d)*al; cv*=1-a; cv+=a*col
# ---------- lectura + etalonaje
EXP=dict(zip(CUTS,(1.05,1.05,.92,.78,.95,1.0,1.0,1.0,1.0,.85,.95,1.0,.74,1,1.0,.9,1.0,1.1)))
def tone(c,ex):
    c=np.maximum(c,0)*ex; m=c.max(-1,keepdims=True)+1e-6; t=m*(2.51*m+.03)/(m*(2.43*m+.59)+.14); t=np.clip(t,0,1); r=c/m; dz=np.clip((m-1.4)/9,0,1)**.7*.62; r=r+(1-r)*dz; o=r*t
    return np.where(o<=.0031308,o*12.92,1.055*np.maximum(o,1e-6)**(1/2.4)-.055)
def load(f,ex):
    p=f'{SRC}/{f:04d}.exr'
    if not os.path.exists(p): return np.zeros((270,480,3),np.float32),np.ones((270,480),np.float32),False
    a=OpenEXR.File(p).channels()['RGBA'].pixels.astype(np.float32); a=np.nan_to_num(a); c,al=a[...,:3],np.clip(a[...,3],0,1); h,w=al.shape
    s=cv2.resize(np.minimum(c,14),(w//4,h//4),interpolation=cv2.INTER_AREA); b=np.maximum(s-.85,0); gl=sum(cv2.GaussianBlur(b,(0,0),r*w/1920)*q for r,q in((2.5,.16),(8,.10),(26,.075)))
    st=cv2.GaussianBlur(b,(0,0),sigmaX=55*w/1920,sigmaY=.8)*.05*np.array([.5,.9,1],np.float32)     # destello anamórfico
    c=c+cv2.resize(gl+st,(w,h),interpolation=cv2.INTER_LINEAR); return c,al,True
SRC=W0+'out/fin'
def up(x): 
    y=cv2.resize(x,(W,H),interpolation=cv2.INTER_LANCZOS4 if W>x.shape[1] else cv2.INTER_AREA); 
    if W>x.shape[1]: y=y+.55*(y-cv2.GaussianBlur(y,(0,0),1.5*W/x.shape[1]*.6))
    return y
# ---------- fondos 2D + texto detrás del 3D
def word2(cv,ln,y,cap,f,ts,out=None,cols=(WH,WH),gap=70,wid=3660):
    """dos palabras que se reparten el ancho: la que entra se ensancha y empuja a la otra"""
    a,b=ln; t1,t2=ts
    if f<t1-3: return
    sh=mix(.985,{'EVERY':.44,'HAS A':.45}[a],back(t2-2,t2+5,f,1.4)); x0=90*Z; tot=wid*Z
    k=1+.0*f; oz=lambda t:1+5*ei(83,95,f+t*.5,2.2); cxo=lambda t,x:W/2+(x-W/2)*oz(t); cyo=lambda t:H/2+(y*Z-H/2)*oz(t); al=1-ss(90,95,f)
    w1=(tot-gap*Z)*sh; m=fitw(a,min(w1,tot),int(cap*Z)); sx=w1/m.shape[1]; pz=lambda t:1+1.5*(1-eo(t1-3,t1+3,f+t*.5)); lay(cv,m,lambda t:cxo(t,x0+w1/2),cyo,lambda t:sx*oz(t)*pz(t),lambda t:oz(t)*pz(t),cols[0],al*eo(t1-3,t1,f),n=7 if f<t1+4 or f>82 else 1)
    if f>=t2-3:
        w2=(tot-gap*Z)*(1-sh); m=fitw(b,w2,int(cap*Z)); sx=w2/m.shape[1]; pz=lambda t:1+1.5*(1-eo(t2-3,t2+3,f+t*.5)); lay(cv,m,lambda t:cxo(t,x0+tot-w2/2)+(1-eo(t2-3,t2+3,f+t*.5))*W*.4,cyo,lambda t:sx*oz(t)*pz(t),lambda t:oz(t)*pz(t),cols[1],al,n=7 if f<t2+4 or f>82 else 1)
def side(cv,s,y,cap,f,t0,frm,col,t1=None,wid=3680,drift=0):
    """palabra a sangre que entra lateral, con rebote y ensanchamiento elástico, y sale acelerando"""
    if f<t0-6: return
    st=.72+.28*back(t0,t0+7,f,2.6); m=fitw(s,wid*Z*st,int(cap*Z)); sx=wid*Z*st/m.shape[1]
    X=lambda t:W/2+frm*W*1.15*(1-eo(t0-6,t0+1,f+t*.5,2.4))+drift*(f-t0)*Z-(frm*W*1.25*ei(t1-7,t1,f+t*.5,2.2) if t1 else 0)
    lay(cv,m,X,y*Z,sx,1,col,n=26 if f<t0+2 or(t1 and f>t1-8) else 1)
def words3(cv,f,front):
    # el texto nace detrás del objeto y, con el golpe, salta por delante
    if (f>=(276 if f<300 else 354))!=bool(front): return
    if 258<=f<288: side(cv,'YOUR',610,860,f,264,-1,WH,289); side(cv,'MUSIC.',1590,860,f,270,1,GR,290)
    if 331<=f<384: side(cv,'YOUR',610,860,f,337,1,WH,380); side(cv,'WORLD.',1590,860,f,343,-1,WH,381)
def under(f):
    if f<28: cv=flat(0.); cv+=np.exp(-RAD*2.6)[...,None]*GR*.05*ss(4,26,f); return cv
    if f<96:
        cv=flat(0.); cv+=(np.exp(-(RAD*2.4)**2)*(.10+.10*beat(f)+.5*ei(84,96,f)))[...,None]*GR
        for i in range(4):    # ondas concéntricas que salen del emblema en cada golpe
            t0=36+12*i
            if f>=t0: r=.12+1.25*eo(t0,t0+26,f,2); shape(cv,np.abs(RAD-r)-.0022,GR,.55*(1-eo(t0,t0+24,f,1.4)))
        word2(cv,('EVERY','MOMENT'),325,410,f,(36,48)); word2(cv,('HAS A','SOUND.'),1835,410,f,(60,72),cols=(WH,GR)); return cv
    if f<288:
        c1,c2=hx('5a1fff'),hx('ff4fd0'); g=np.clip(.5+U*.45*math.cos(f*.05)+V*.9,0,1)[...,None]; cv=(c1*(1-g)+c2*g).astype(np.float32)
        an=.6+f*.012; q=(U*math.cos(an)+V*math.sin(an))*3.2+f*.055; w=np.abs((q%1)-.5)-.25*(.35+.6*beat(f,12,3)); shape(cv,w/3.2,hx('3a08c8'),.55)
        words3(cv,f,0); return cv
    if f<336:
        cv=flat(hx('ff6a1a')); an=-.35
        u=U*math.cos(an)+V*math.sin(an)+.02; v=-U*math.sin(an)+V*math.cos(an); pal=[hx('ff3d5a'),hx('ff9d1c'),hx('ffd23d'),hx('ff6a1a')]
        L=sorted([(.12+((i+(f-288)/12)%10)/10*1.75,i) for i in range(10)],reverse=True)
        for k,i in L: qx,qy=np.abs(u)-k*.42+.07,np.abs(v)-k*.80+.07; d=np.hypot(np.maximum(qx,0),np.maximum(qy,0))+np.minimum(np.maximum(qx,qy),0)-.07; shape(cv,d,pal[i%4])
        return cv
    if f<384:
        a0=f*.035; th=np.arctan2(V,U)+a0; cv=flat(hx('0fd8b4')); w=((th/(2*math.pi)*14)%1); m=np.clip((np.abs(w-.5)-.25)*RAD*H*.45*2,0,1)[...,None]; cv=cv*(1-m)+m*hx('0abf9e')
        shape(cv,RAD-(.43+.05*beat(f)),hx('ffe14a')); shape(cv,RAD-(.33+.05*beat(f+6)),hx('ff5a8a'))
        words3(cv,f,0); return cv
    cv=flat(0.); cv+=(np.exp(-((U/1.0)**2+((V+.17)/.45)**2)*2)*(.05+.10*ss(652,662,f)))[...,None]*GR; return cv
# ---------- plano tipográfico 492–528, 100 % 4K nativo
def typo(f):
    if f<510:
        s,a,b,t0=(('DISCOVER',GR,BK,492),('SOMETHING',BK,WH,498),('NEW.',hx('ff4fd0'),BK,504))[(f-492)//6]; cv=flat(a); m=fitw(s,3700*Z,int(900*Z)); u=f-t0
        z=lambda t:1+1.3*(1-eo(-1,2.2,u+t*.5))+.035*u; sx=3720*Z/m.shape[1]; sy=1.72; w=np.zeros((H,W,1),np.float32); tmp=np.zeros((H,W,3),np.float32); lay(tmp,m,W/2,H/2,lambda t:sx*z(t),lambda t:sy*z(t),np.ones(3,np.float32),n=6)
        A=tmp[...,0]; n=18; amp=(.13*math.exp(-u*1.5)+.0025)*W   # lamas que se deforman y recomponen
        mx=xx+amp*np.sin(np.floor(yy/H*n)*2.1+u*1.7+t0).astype(np.float32)*(1 if u<3 else .4); my=yy+H*.012*np.sin(xx/W*9+u*1.3).astype(np.float32); A=cv2.remap(A,mx.astype(np.float32),my.astype(np.float32),cv2.INTER_LINEAR)[...,None]; return cv*(1-A)+A*b
    cv=flat(0.)+BK; k=.62*eo(519,531,f,1.8) if f>=520 else 0.; Q=np.zeros((H,W,3),np.float32)
    for s,y,t0,fr,c in(('DISCOVER',395,510,-1,WH),('SOMETHING',1085,511,1,WH),('NEW.',1775,512,-1,GR)):
        m=fitw(s,3680*Z,int(590*Z)); sx=3680*Z/m.shape[1]; lay(Q,m,lambda t:W/2+fr*W*(1-eo(t0-3,t0+2,f+t*.5,2)),y*Z,sx*(1+.02*beat(f,6)),1+.03*beat(f,6),c,n=26 if f<t0+2 else 1)
    if k<=0: return np.maximum(cv,Q)
    nx,ny=16,9; bw,bh=W/nx,H/ny; rg=np.random.default_rng(3); out=cv      # fragmentación en teselas
    for i in range(nx):
        for j in range(ny):
            x0,y0=int(i*bw),int(j*bh); t=Q[y0:int(y0+bh),x0:int(x0+bw)]; 
            if t.max()<.05: continue
            cx,cy=(i+.5)*bw,(j+.5)*bh; d=np.array([cx-W/2,cy-H/2]); d/=np.linalg.norm(d)+1; v=rg.uniform(.5,1.6); an=rg.uniform(-2.4,2.4)*k; z=1+rg.uniform(-.5,1.6)*k; px,py=cx+d[0]*W*.55*v*k,cy+d[1]*W*.55*v*k; c,s=math.cos(an)*z,math.sin(an)*z; h,w=t.shape[:2]
            M=np.array([[c,-s,px-c*w/2+s*h/2],[s,c,py-s*w/2-c*h/2]],np.float32); R=math.hypot(w,h)*z/2+4; X0,Y0,X1,Y1=[int(q) for q in(max(0,px-R),max(0,py-R),min(W,px+R),min(H,py+R))]
            if X1<=X0 or Y1<=Y0: continue
            M[:,2]-=[X0,Y0]; q=cv2.warpAffine(t,M,(X1-X0,Y1-Y0),flags=cv2.INTER_LINEAR); out[Y0:Y1,X0:X1]=np.maximum(out[Y0:Y1,X0:X1],q)
    return out
# ---------- gráficos por delante
def over(cv,f):
    if 276<=f<288 or 354<=f<384: words3(cv,f,1)
    if 392<=f<408:
        for i in range(3): r=2.0*eo(392+i*2,412+i*3,f,2.2); shape(cv,np.abs(RAD-r)-.006*(1-eo(392,408,f)),WH if i==1 else GR,.8*(1-eo(392+i*2,407,f,1.5)))
    if 96<=f<384 or 528<=f<624:     # marcas gráficas mínimas al golpe
        b=beat(f,24,4); q=int(f//24)%4; col=WH
        for sx,sy in((-1,-1),(1,1)) if q%2 else ((1,-1),(-1,1)):
            cx,cy=W/2+sx*W*.455,H/2+sy*H*.42; l=(18+46*b)*Z; t=3.2*Z; 
            for (a,c) in((l,t),(t,l)): cv[int(cy-c):int(cy+c)+1,int(cx-a):int(cx+a)+1]=col
    if f>=655:
        y=1560
        for i,(s,t0) in enumerate((('LISTEN',660),('TO',666),('EVERYTHING.',672))):
            if f<t0-4: continue
            tw=[mask(q,112,int(262*Z)).shape[1] for q in('LISTEN','TO','EVERYTHING.')]; gp=130*Z; tot=sum(tw)+2*gp; k=min(1,3480*Z/tot); x=W/2-tot*k/2+(sum(tw[:i])+gp*i+tw[i]/2)*k
            st=back(t0-1,t0+7,f,.7); m=mask(s,int(62+50*max(0,min(1,st))),int(262*Z)); fr=(-1,0,1)[i]; sx=tw[i]*k*(.55+.45*st)/m.shape[1]
            lay(cv,m,lambda t:x+fr*W*.8*(1-eo(t0-4,t0+2,f+t*.5,2.4)),lambda t:y*Z+(H*.4*(1-eo(t0-4,t0+2,f+t*.5,2.4)) if fr==0 else 0),sx,k,WH,n=20 if f<t0+3 else 1)
        F='SPOTIFY'; cap=int(118*Z); ws=[mask(c,125,cap).shape[1] for c in F]; tr=mix(150,64,eo(684,712,f,2.6))*Z; tot=sum(ws)+tr*6; x=W/2-tot/2
        for i,c in enumerate(F):
            t0=683+i*1.5
            if f>=t0-1: m=mask(c,125,cap); lay(cv,m,x+ws[i]/2,lambda t:1905*Z+90*Z*(1-eo(t0-1,t0+7,f+t*.5)),1,1,GR,eo(t0-1,t0+4,f),n=5 if f<t0+8 else 1)
            x+=ws[i]+tr
    return cv
# ---------- transiciones: whip pan / zoom / aberración / glitch
WHIP={28:(1,.0),144:(1,0),192:(0,1),240:(-1,0),288:(0,-1),336:(1,0),408:(-1,.25),432:(0,1),450:(1,0),474:(-.7,.7),528:(0,-1),552:(1,0),576:(-1,0)}
ZOOM={96:1.,240:.5,384:1.,392:.8,492:.5,624:.7}
def trans(img,f):
    dx=dy=0.; zb=0.
    for c,(a,b) in WHIP.items():
        u=f-c
        if -3<=u<0: k=((u+4)/3)**2*.20; dx+=a*k; dy+=b*k
        elif 0<=u<3: k=((3-u)/3)**2*.22; dx+=a*k; dy+=b*k
    for c,s in ZOOM.items():
        u=f-c
        if -3<=u<0: zb+=s*.16*((u+4)/3)**2
        elif 0<=u<4: zb+=s*.20*((4-u)/4)**2
    p=1+.014*beat(f,12,6)*(96<=f<624); ab=(.0011+.0035*beat(f,12,7)*(96<=f<624)+.006*zb*4)
    n=1 if abs(dx)+abs(dy)+zb<.004 else 14; acc=0
    for i in range(n):
        t=(i+.5)/n-.5; z=1/(p*(1+zb*(t+.5))); ch=[]
        for q in((0,) if n>1 and False else (0,1,2)):
            s=z*(1+ab*(q-1)); M=np.array([[s,0,W/2*(1-s)-dx*W*t],[0,s,H/2*(1-s)-dy*H*t]],np.float32); ch.append(cv2.warpAffine(img[...,q],M,(W,H),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REFLECT))
        acc=acc+np.stack(ch,-1)
    img=(acc/n).astype(np.float32)
    if n>1:      # segunda pasada fina: rellena el hueco entre muestras y elimina el bandeado
        acc=0; m=9
        for i in range(m):
            t=((i+.5)/m-.5)/n*1.15; s=1/(1+zb*t); M=np.array([[s,0,W/2*(1-s)-dx*W*t],[0,s,H/2*(1-s)-dy*H*t]],np.float32); acc=acc+cv2.warpAffine(img,M,(W,H),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REFLECT)
        img=acc/m
    if f in(407,408,431,432,449,450,473,474,491,519,520): 
        rg=np.random.default_rng(f)
        for _ in range(9): y=int(rg.integers(0,H-10)); h=int(rg.integers(H//60,H//9)); s=int(rg.normal(0,.05)*W); img[y:y+h]=np.roll(img[y:y+h],s,1); 
        y=int(rg.integers(0,H-H//8)); img[y:y+H//14]=img[y:y+H//14][...,[1,0,2]]
    return img
VIG=(1-.30*np.clip(RAD/1.02,0,1)**2.6)[...,None]; GN=[cv2.GaussianBlur(np.random.default_rng(i).normal(0,1,(H+64,W+64)).astype(np.float32),(0,0),max(.4,.85*Z)) for i in range(3)]
def frame(f):
    if 492<=f<528: img=typo(f); lit=1
    else:
        c0=max(c for c in CUTS if c<=f); c,al,ok=load(f,1); d=tone(c,EXP[c0]).astype(np.float32); tr=(f<96 or 240<=f<384 or f>=624); d=up(d)
        if tr: A=np.clip(up(al),0,1)[...,None]; img=under(f)*(1-A)+d
        else: img=d
    if 450<=f<474: k=np.clip((img.min(-1,keepdims=True)-.50)/.22,0,1); img=img+(np.array([.97,.96,.95],np.float32)-img)*k*k*(3-2*k)
    img=over(np.clip(img,0,1).astype(np.float32),f); img=np.clip(trans(img,f),0,1)
    cin=1. if (96<=f<240 or 384<=f<432 or 528<=f<624) else .35       # curva + sombras frías / luces cálidas
    img=img+cin*.10*(img*img*(3-2*img)-img)*2; l=img.mean(-1,keepdims=True); img=img+cin*(.018*(1-l)*np.array([-.4,.1,.7],np.float32)*l*4+.012*l*np.array([1,.3,-.8],np.float32))
    l=img@np.array([.25,.6,.15],np.float32); img=np.clip(l[...,None]+(img-l[...,None])*1.12,0,1); v=1-(1-VIG)*(1. if cin==1 else .35); img=img*v
    fl={96:.55,97:.25,392:.85,393:.10,528:.35,660:.10}.get(f,0); img=img+(1-img)*fl*(np.array([.7,1,.8],np.float32))
    if f>=712: img=img*(1-ss(712,720,f))
    if f<4: img=img*ss(-1,4,f)
    rg=np.random.default_rng(f); a,b=rg.integers(0,64,2); g=GN[f%3][a:a+H,b:b+W,None]; l=img.mean(-1,keepdims=True); img=img+g*(.012+.016*(1-np.abs(2*l-1)))*(l>.004)
    return (np.clip(img,0,1)*255+rg.random((H,W,1),np.float32)).clip(0,255).astype(np.uint8)
if __name__=='__main__':
    out=sys.argv[1]; fs=[int(x) for x in sys.argv[5:]] or range(int(sys.argv[3]),int(sys.argv[4]))
    if out.endswith('.jpg'):
        T=[]
        for f in fs: i=frame(f)[...,::-1].copy(); i=cv2.resize(i,(640,360),interpolation=cv2.INTER_AREA) if W!=640 else i; cv2.putText(i,str(f),(6,18),0,.5,(255,255,255),2); cv2.putText(i,str(f),(6,18),0,.5,(0,0,0),1); T.append(i)
        while len(T)%3: T.append(T[0]*0)
        cv2.imwrite(out,np.vstack([np.hstack(T[i:i+3]) for i in range(0,len(T),3)]))
    else:
        p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-c:v','libx264','-preset','veryfast','-crf','8','-threads','2','-pix_fmt','yuv444p',out],stdin=subprocess.PIPE)
        for f in fs: p.stdin.write(frame(f).tobytes()); print(f,flush=True)
        p.stdin.close(); assert p.wait()==0

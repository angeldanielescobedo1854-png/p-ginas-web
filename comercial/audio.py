"""Banda sonora original (síntesis pura, sin voces). 120 BPM: 1 golpe = 0.5 s = 12 cuadros."""
import numpy as np, soundfile as sf, sys
from scipy.signal import butter,sosfilt,fftconvolve
SR=48000; D=27.; N=int(SR*D); rs=np.random.RandomState(9); tau=2*np.pi
bus={k:np.zeros((N+SR*6,2)) for k in ('drum','bass','syn','fx')}
F=lambda f:f/24.                                    # cuadro -> segundos
def add(b,t,x,g=1.,pan=0.):
    i=int(t*SR); 
    if i<0: x=x[-i:]; i=0
    if x.ndim==1: a=(pan+1)*np.pi/4; x=np.stack([x*np.cos(a),x*np.sin(a)],1)*1.2
    n=min(len(x),len(bus[b])-i); bus[b][i:i+n]+=x[:n]*g
T=lambda d:np.arange(int(d*SR))/SR
def flt(x,typ,f,o=2): return sosfilt(butter(o,np.array(f)/(SR/2),typ,output='sos'),x,axis=0)
def sweep(x,f0,f1,typ='low',n=48):
    """filtro con barrido por tramos con fundido"""
    L=len(x); out=np.zeros_like(x); h=L//n+1; w=np.hanning(2*h+1)[:2*h]
    for k in range(n+1):
        a=(k-1)*h; f=f0*(f1/f0)**(k/n); s=max(a-2000,0); e=min(a+2*h,L)
        if e<=max(a,0): continue
        y=flt(x[s:e],typ,min(f,20000)); q=np.arange(max(a,0),e); out[q]+=y[q-s]*(w[q-a] if x.ndim==1 else w[q-a][:,None])
    return out
mid=lambda m:440*2**((m-69)/12)
def saw(f,d,det=.12,v=7,seed=0):
    t=T(d); r=np.random.RandomState(seed); L=np.zeros((len(t),2))
    for i in range(v):
        c=(i/(v-1)-.5)*2 if v>1 else 0; ff=f*2**(c*det/12); x=2*((t*ff+r.rand())%1)-1; p=(c*.8+1)*np.pi/4; L[:,0]+=x*np.cos(p); L[:,1]+=x*np.sin(p)
    return L/v**.6
def env(d,a,r,hold=None): t=T(d); return np.clip(t/a,0,1)*np.exp(-np.clip(t-(hold or a),0,None)/r)
def kick(g=1.): t=T(.45); return np.tanh(2.2*np.sin(tau*(46*t+(170/38)*(1-np.exp(-38*t))))*np.exp(-t*7.5))*.9+flt(rs.randn(len(t)),'high',3000)*np.exp(-t*220)*.35
def snare(): t=T(.4); return np.tanh((flt(rs.randn(len(t)),'band',(900,9500))*np.exp(-t*15)*.9+np.sin(tau*(185*t+5*(1-np.exp(-60*t))))*np.exp(-t*22)*.8)*1.5)
def hat(o=0): t=T(.25 if o else .06); return flt(rs.randn(len(t)),'high',7500)*np.exp(-t*(16 if o else 80))
def tom(f): t=T(.6); return np.tanh(1.8*np.sin(tau*(f*t+f*.02*(1-np.exp(-30*t))*2))*np.exp(-t*7)+flt(rs.randn(len(t)),'band',(150,900))*np.exp(-t*20)*.7)
def boom(d=2.6,f=38):
    t=T(d); return np.tanh(2.4*np.sin(tau*(f*t+(95/9)*(1-np.exp(-9*t))))*np.exp(-t*1.7))
def impact(big=1.):
    t=T(2.8*big); n=rs.randn(len(t),2); m=sum(np.sin(tau*f*t+i)*np.exp(-t*(2.5+i*.8))*a for i,(f,a) in enumerate(((73.4,.6),(146.8,.4),(311,.16),(523,.1),(1187,.05),(2093,.03))))
    x=flt(n,'low',5200)*np.exp(-t*11)[:,None]*1.1+flt(n,'low',420)*np.exp(-t*3.2)[:,None]*1.3; x+=(m+boom(2.8*big)[:len(t)])[:,None]; return np.tanh(x*.9)
def whoosh(d,up=True,lo=250,hi=9000):
    t=T(d); n=rs.randn(len(t),2); x=sweep(n,lo if up else hi,hi if up else lo,'low'); x=flt(x,'high',160); u=t/d; e=(u**2.6 if up else (1-u)**2.2)*np.clip((1-u)*40,0,1); pan=np.stack([np.cos(u*np.pi/2),np.sin(u*np.pi/2)],1)*.6+.5; return x*e[:,None]*pan
def riser(d,m0=38,m1=62):
    t=T(d); u=t/d; f=mid(m0+(m1-m0)*u**1.7); ph=np.cumsum(f)/SR; x=sum(2*((ph*k+p)%1)-1 for k,p in ((1,0),(1.006,.3),(2.01,.6),(.995,.8)))/3; x=sweep(x,250,9000); n=sweep(rs.randn(len(t),2),500,12000,'low'); g=(.5+.5*np.sign(np.sin(tau*np.cumsum(np.where(u<.5,4,np.where(u<.8,8,16)))/SR))*.6)
    return (x[:,None]*.6+n*.35)*(u**2)[:,None]*g[:,None]*np.clip((1-u)*200,0,1)[:,None]
def zap(d=.35): t=T(d); return np.sin(tau*np.cumsum(5200*np.exp(-t*17)+110)/SR)*np.exp(-t*11)
def glass(f,d=1.6): t=T(d); return sum(np.sin(tau*f*r*t)*np.exp(-t*k)*a for r,k,a in ((1,3,.6),(2.76,5,.3),(5.4,8,.2),(8.9,13,.1)))
# ---- armonía original en re menor: Rem | Sib | Solm | La(sus) ----
CH=[(38,(62,65,69,76)),(34,(58,62,65,74)),(31,(58,62,67,72)),(33,(57,62,64,71))]
def pad(t,d,ch,f0,f1,g,a=.05):
    x=sum(saw(mid(n),d,.16,7,n)*.5 for n in ch); x=sweep(x,f0,f1); e=np.clip(T(d)/a,0,1)*np.clip((d-T(d))/.08,0,1); add('syn',t,x*e[:,None],g)
def bassn(t,d,m,cut,g=1.):
    x=saw(mid(m),d,.10,3,m)*.8+saw(mid(m-12),d,.02,1,1)*.7; x=sweep(x,cut,cut*.25,n=8); x+=np.sin(tau*mid(m-12 if m>36 else m)*T(d))[:,None]*.6; e=np.clip(T(d)/.004,0,1)*np.clip((d-T(d))/.02,0,1); add('bass',t,np.tanh(x*1.5)*e[:,None],g)
def pluck(t,m,cut,g,pan=0.,d=.32): x=saw(mid(m),d,.09,3,m); x=sweep(x,cut,300,n=8)*np.exp(-T(d)*9)[:,None]; add('syn',t,x*np.array([1-pan*.5,1+pan*.5]),g)
def stab(t,ch,g): x=sum(saw(mid(n+k),.5,.2,7,n) for n in ch for k in (0,-12))*.22; add('syn',t,sweep(x,7000,500,n=12)*np.exp(-T(.5)*6)[:,None],g)
# 0-4 s: oscuridad, línea, dos golpes de texto
t=T(4.); dr=np.sin(tau*36.7*t)*.6+np.sin(tau*73.4*t+2*np.sin(tau*.25*t))*.25; add('bass',0,dr*np.clip(t/.3,0,1)*np.clip((4-t)/.1,0,1),.55); pad(0,4.,(38,45,50,57),90,1500,.30,1.5)
add('fx',F(0),whoosh(.5),1.2); add('fx',F(5),whoosh(.45,False),1.); add('fx',F(1),zap(.5),.25)
add('fx',F(12),impact(1.1),1.); add('fx',F(34),whoosh(.6),.7)
for i in range(60): add('fx',F(33)+rs.rand()*.75,glass(mid(rs.choice((86,89,93,98,101))),.5),.03,rs.uniform(-.9,.9))
add('fx',F(51),impact(1.1),1.); add('fx',F(72),whoosh(1.0),1.3); add('fx',F(48),riser(2.),.55)
for b in (0,1,4,5): add('drum',.5*b+1 if b<4 else .5*b+.0,boom(.7,41),.5)
for b in range(16,32): pluck(b*.125,(62,69,74,65)[b%4],600+b*60,.12+.006*(b-16),(-1)**b*.7)
# 4-8 s: medio tiempo mecánico
for bar in range(2):
    m,ch=CH[bar]; t0=4+bar*2; pad(t0,2.,ch,500+900*bar,1600+1800*bar,.20)
    for s in range(16): 
        if s%8 not in (6,): bassn(t0+s*.125,.115,m if s%4 else m,700+bar*700,.38)
        pluck(t0+s*.125,ch[(s*3)%4]+12*(s%8>4),2200+s*150,.17,(-1)**s*.8)
        add('drum',t0+s*.125,hat(),.16+.08*(s%2==0),.3)
    for b in (0,.75,1.5,): add('drum',t0+b,kick(),.95)
    add('drum',t0+1.,snare(),.7)
add('fx',F(96),impact(.9),.9)
for f in (120,132,144,156): add('fx',F(f),impact(.35),.5); add('fx',F(f)-.22,whoosh(.22),.6); add('fx',F(f),glass(mid(98),.7),.10)
for k in range(4): add('fx',F(133)+k*.12,tom(420+90*k)[:3000],.18,(-1)**k*.6)
add('fx',F(145),zap(.3),.18); add('fx',F(171),impact(1.),1.); add('fx',7.,riser(1.),.8)
for i in range(8): add('drum',7.5+i*.0625,snare(),.18+.06*i)
# 8-15 s: DROP a través de los mundos
def groove(t0,beats,full=1.):
    for b in range(beats):
        t=t0+b*.5; add('drum',t,kick(),1.05*full)
        if b%2: add('drum',t,snare(),.8*full)
        for q in range(4): add('drum',t+q*.125,hat(q==2),(.3 if q==2 else .17)*full,(-1)**q*.3)
        if b%4==3: add('drum',t+.375,kick(),.7*full); add('drum',t+.25,tom(95),.4); add('drum',t+.375,tom(75),.45)
def drive(t0,beats,cut,g=.5,arp=1):
    for s in range(beats*4):
        m,ch=CH[int((t0+s*.125)//2)%4]; bassn(t0+s*.125,.112,m if s%4!=3 else m+12,cut*(1.4 if s%4==0 else 1),g*(1 if s%4 else .55))
        if arp: pluck(t0+s*.125,ch[(0,2,1,3,2,0,3,1)[s%8]]+12+12*(s%8==7),3600,.20,(-1)**s*.8)
groove(8,14); drive(8,14,1500)
for k in range(4): pad(8+2*k,2. if k<3 else 1.,CH[k][1],2600,6000,.27)
LEAD=[(8,74,.75),(8.75,77,.25),(9,81,.5),(9.5,79,1.),(10.5,74,.5),(11,72,1.),(12,79,.5),(12.5,77,.5),(13,81,1.),(14,86,.75),(14.75,84,.25)]
for t0,m,d in LEAD: x=saw(mid(m),d+.12,.14,7,m); x=sweep(x,5200,1800,n=10); e=np.clip(T(d+.12)/.006,0,1)*np.clip((d+.12-T(d+.12))/.12,0,1); add('syn',t0,x*e[:,None],.24)
for f in (192,228,264,288,312,336): add('fx',F(f),impact(.8),.85 if f!=192 else 1.2); add('fx',F(f)-.35,whoosh(.35),.8); stab(F(f),CH[int(F(f)//2)%4][1],.5)
for f in (342,348): add('fx',F(f),impact(.5),.8); stab(F(f),(62,65,69),.5)
for i,p in enumerate((-.8,.9,-.6)): # paso de autos
    d=.55;t=T(d);u=t/d; ff=np.where(1,230*(1.35-.6/(1+np.exp(-(u-.5)*14))),0); x=np.tanh(3*np.sin(tau*np.cumsum(ff)/SR)+1.5*np.sin(tau*np.cumsum(ff*1.5)/SR))*np.exp(-((u-.5)*4)**2); add('fx',F(289)+i*.27,x,.2,p)
add('fx',F(264),boom(1.2,30),.6); add('fx',F(352),whoosh(.35),1.2); add('fx',14.,riser(1.),.6)
# 15-20 s: la consola, espacio y peso
add('fx',15,impact(1.2),1.25)
for k,(t0,d) in enumerate(((15,1),(16,2),(18,1),(19,1))): m,ch=CH[(0,1,2,3)[k]]; pad(t0,float(d),ch,500+k*300,1100+k*900,.30); bassn(t0,d*.96,m,420,.55)
for t0 in (15,16,17,18): add('drum',t0,boom(.9,44),.75); add('drum',t0+.5,snare(),.45); add('drum',t0+.75,kick(),.5)
for s in range(32): pluck(15+s*.125,CH[(0,1,1,2)[s//8]][1][s%4]+12,900+s*70,.13,(-1)**s*.9)
for f in (384,396): add('fx',F(f),impact(.4),.6); add('fx',F(f)-.25,whoosh(.25),.6)
add('fx',F(411),impact(.9),1.); add('fx',F(423),impact(.9),1.05); add('fx',F(459),impact(1.),1.15); add('fx',F(462),riser(.74,45,74),1.); add('fx',F(464),whoosh(.66),1.4)
for i in range(16): add('drum',19+i*.0625,tom(70+i*5),.2+.03*i)
# 20-23 s: clímax
add('fx',20,impact(1.2),1.3); groove(20,6,1.08); drive(20,6,2300,.52)
for t0,d,k in ((20,1.,0),(21,1.,1),(22,1.,3)): pad(t0,d,CH[k][1]+tuple(n+12 for n in CH[k][1][:3]),5000,9000,.30); stab(t0,CH[k][1],.5)
for t0,m,d in ((20,86,.75),(20.75,84,.25),(21,81,.5),(21.5,82,.5),(22,88,.5),(22.5,89,.5)): x=sweep(saw(mid(m),d+.05,.16,7,m),7500,3000,n=8); e=np.clip(T(d+.05)/.006,0,1)*np.clip((d+.05-T(d+.05))/.05,0,1); add('syn',t0,x*e[:,None],.28)
add('fx',21.5,riser(1.5,50,86),.7)
# 23-23.5 vacío; 23.5 = impacto del logotipo
rv=impact(1.)[:int(.62*SR)][::-1]*np.linspace(0,1,int(.62*SR))[:,None]**2; add('fx',F(564)-.62,rv,.8)
add('fx',F(564),impact(1.25),1.7); add('fx',F(564),boom(3.4,31),1.1); add('fx',F(576),impact(.6),1.); add('fx',F(582),impact(.7),1.1)
pad(F(564),3.5,(38,50,57,62,69,74),6000,500,.30,.01)
for i,m in enumerate((86,81,89,93,98,101)): add('fx',F(600)+i*F(2),glass(mid(m),1.4),.16,(-1)**i*.5)
# mezcla: compresión lateral con el bombo, reverberación, limitador
side=np.ones(len(bus['drum'])); 
for t0 in [8+b*.5 for b in range(14)]+[20+b*.5 for b in range(6)]+[15,16,17,18]: i=int(t0*SR); n=int(.28*SR); side[i:i+n]=np.minimum(side[i:i+n],.25+.75*np.linspace(0,1,n)**.8)
ir=rs.randn(int(2.6*SR),2)*np.exp(-T(2.6)*2.6)[:,None]; ir=flt(flt(ir,'low',6000),'high',220); ir/=np.sqrt((ir**2).sum(0)); 
sil=np.ones(len(side)); a,b=int(22.98*SR),int(F(564)*SR); 
wet=lambda x:np.stack([fftconvolve(x[:,c],ir[:,c])[:len(x)] for c in (0,1)],1)
mus=(bus['syn']*.62+bus['bass']*.62)*side[:,None]; mus[a:b]*=np.linspace(1,0,b-a)[:,None]**8
mix=mus+bus['drum']*.72+bus['fx']*.62+wet(bus['syn']*.5*side[:,None]+bus['fx']*.5+bus['drum']*.10)*.30
mix=flt(mix,'high',26)[:N]; low=flt(mix,'low',120); mix=mix-low+np.repeat(low.mean(1)[:,None],2,1)
mix/=np.sqrt((mix[int(8*SR):int(15*SR)]**2).mean())/.21; mix=np.tanh(mix*1.05)/np.tanh(1.05)*.0+np.tanh(mix)
t=np.arange(N)/SR; mix*=np.interp(t,[0,3.9,4,7.4,7.95,8,15,15.5,19,20,27],[.60,.66,.74,.86,.70,1.,1.,.88,.88,1.,1.])[:,None]; mix*=np.clip((D-t)/.6,0,1)[:,None]**1.5; mix*=.89/abs(mix).max()
sf.write(sys.argv[1],mix,SR,subtype='PCM_24'); 
for a in range(0,27,3): print(a,'-',a+3,'RMS dB',round(20*np.log10(np.sqrt((mix[a*SR:(a+3)*SR]**2).mean())),1))

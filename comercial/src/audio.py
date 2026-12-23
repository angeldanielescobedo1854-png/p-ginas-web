"""Banda sonora original sintetizada (sin muestras ni voz). 144 BPM: 1 golpe = 10 cuadros a 24 fps."""
import numpy as np, sys
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.io import wavfile
SR=48000; N=SR*30; F=SR//24; B=F*10; r=np.random.default_rng(7)
def flt(x,kind,fc,o=2): return sosfilt(butter(o,fc,kind,fs=SR,output='sos'),x,axis=0)
def T(n): return np.arange(n)/SR
def add(bus,x,at,g=1.,pan=0.):
    at=int(at)
    if at<0: x=x[-at:]; at=0
    n=min(len(x),N-at)
    if n<=0: return
    x=x[:n]
    if x.ndim==1: p=(np.asarray(pan)+1)*np.pi/4; p=p[:n] if np.ndim(p) else p; bus[at:at+n,0]+=x*np.cos(p)*g*1.2; bus[at:at+n,1]+=x*np.sin(p)*g*1.2
    else: bus[at:at+n]+=x*g
nz=lambda n: r.normal(0,1,n)
saw=lambda ph: 2*(ph%1)-1
def sweepf(x,f0,f1,q=.7,kind='low',blk=512):
    """filtro móvil (SVF por muestra, vectorizado por bloques)"""
    y=np.zeros_like(x); fc=np.geomspace(f0,f1,-(-len(x)//blk)); zi=None
    for i,f in enumerate(fc):
        s=butter(2,min(f,SR*.45),kind,fs=SR,output='sos'); zi=np.zeros((s.shape[0],2)) if zi is None else zi; y[i*blk:(i+1)*blk],zi=sosfilt(s,x[i*blk:(i+1)*blk],zi=zi)
    return y
def kick(g=1): n=int(.34*SR); t=T(n); p=np.cumsum(48+190*np.exp(-t*38)+900*np.exp(-t*260))/SR; return np.tanh(2.6*np.sin(2*np.pi*p)*np.exp(-t*8.5))*g+flt(nz(n),'high',3000)*np.exp(-t*300)*.25
def snare(): n=int(.30*SR); t=T(n); return np.tanh(1.8*(np.sin(2*np.pi*(188*t+3*np.exp(-t*60)))*np.exp(-t*24)*.8+flt(nz(n),'band',[900,9000])*np.exp(-t*15)*.9))
def clap(): 
    n=int(.25*SR); t=T(n); e=sum(np.exp(-np.maximum(t-d,0)*(120 if d<.025 else 22))*(t>=d) for d in (0,.011,.021,.030)); return flt(nz(n),'band',[1000,6000])*e*.6
def hat(d=60): n=int(.16*SR); t=T(n); return flt(nz(n),'high',7500,4)*np.exp(-t*d)*.5
def tom(f): n=int(.4*SR); t=T(n); return np.tanh(2*np.sin(2*np.pi*(f*t+f*.02*(1-np.exp(-t*30))*2))*np.exp(-t*8))
IR=np.stack([flt(nz(int(2.6*SR))*np.exp(-T(int(2.6*SR))*2.6),'low',6500) for _ in (0,1)],-1); IR/=np.sqrt((IR**2).sum(0))
def rev(x): return np.stack([fftconvolve(x[:,c],IR[:,c])[:len(x)] for c in (0,1)],-1)
def impact(sz=1.):
    n=int(2.4*SR); t=T(n); sub=np.sin(2*np.pi*np.cumsum(30+70*np.exp(-t*7))/SR)*np.exp(-t*2.0); cr=flt(nz(n),'low',2600)*np.exp(-t*9); me=sum(np.sin(2*np.pi*f*t+i)*np.exp(-t*(3+i*.8)) for i,f in enumerate((211,347,523,811,1290)))*.10; return np.tanh(1.8*(sub*1.1+cr*.9*sz+me))
def braam(f=41.2,d=2.0):
    n=int(d*SR); t=T(n); o=sum(saw(f*m*(1+dt)*t+i*.31) for i,(m,dt) in enumerate([(1,0),(1,.006),(1,-.007),(2,.004),(2,-.005),(3,.002),(1.5,.003)])); e=np.minimum(t/.015,1)*np.exp(-t*1.5); return np.tanh(sweepf(o,2600,160)*.42)*e
def riser(nf,f0=250,f1=9000): n=int(nf*F); t=np.linspace(0,1,n); x=sweepf(nz(n),f0,f1,kind='low'); x=flt(x,'high',200); s=saw(np.cumsum(np.geomspace(110,880,n))/SR)+saw(np.cumsum(np.geomspace(111,893,n))/SR); return (x*.7+flt(s,'band',[300,5000])*.35)*t**2.4*(.75+.25*np.sin(2*np.pi*np.cumsum(np.geomspace(3,28,n))/SR))
def whoosh(nf,peak=.5,lo=300,hi=5000): n=int(nf*F); t=np.linspace(0,1,n); e=np.where(t<peak,(t/peak)**2.2,((1-t)/(1-peak))**1.6); x=nz(n); h=int(n*peak); return np.concatenate([sweepf(x[:h],lo,hi),sweepf(x[h:],hi,lo)])*e
def engine(nf,f0,f1,curve=1.,gears=0,rough=.4):
    """motor: tren de encendidos con subarmónicos, admisión y escape; gears = cambios de marcha"""
    n=int(nf*F); u=np.linspace(0,1,n); k=u**curve
    if gears: g=np.minimum((u*gears).astype(int),gears-1); fr=u*gears-g; f=(f0+(f1-f0)*(g+1)/gears*.35)+(f1-f0)*.65*(fr**.8)
    else: f=f0+(f1-f0)*k
    f=sweepf(f-f[0],14,14)+f[0]; f=f*(1+.006*sweepf(nz(n),20,20)*8); ph=np.cumsum(f)/SR
    x=saw(ph)*.8+saw(ph*.5+.2)*.7+saw(ph*1.5+.4)*.28+np.sign(np.sin(2*np.pi*ph*.25))*.16+np.sin(2*np.pi*ph*2)*.4; am=1+rough*np.sin(2*np.pi*ph*.5); x=x*am
    a=flt(x,'band',[70,420])*1.2+flt(x,'band',[600,1500])*.9+flt(x,'band',[2200,4200])*.45; a+=flt(nz(n),'band',[400,3500])*(.10+.16*k)*(.5+.5*np.maximum(np.sin(2*np.pi*ph),0))
    return np.tanh(a*1.7)*.8*np.minimum(1,np.minimum(np.arange(n)/600,(n-np.arange(n))/900))
def clank(): n=int(.5*SR); t=T(n); return sum(np.sin(2*np.pi*q*t)*np.exp(-t*d) for q,d in ((420,14),(873,18),(1560,22),(2741,30),(3920,38)))*.3+flt(nz(n),'band',[500,5000])*np.exp(-t*60)*.7
def click(): n=int(.06*SR); t=T(n); return (np.sin(2*np.pi*1900*t)*np.exp(-t*110)+flt(nz(n),'high',2500)*np.exp(-t*180))*.7
dr,mu,fx,wet,eng=[np.zeros((N,2)) for _ in range(5)]
def hit(f,g=1.,sz=1.): x=impact(sz); add(fx,x,f*F,g); add(wet,x,f*F,g*.35)
# --- armonía original: Mi menor, i-VI-III-VII por bloques de 40 cuadros
mt=lambda m:440*2**((m-69)/12); ROOT=[28,24,31,26]; ARP=[0,12,7,15,12,19,7,24]; CH={28:(52,59,64,67),24:(48,55,64,67),31:(55,59,62,67),26:(50,57,62,66)}
def bassnote(m,n,cut): t=T(n); f=mt(m); x=saw(f*t)+saw(f*1.008*t+.3)+.8*saw(f*2*t+.1); return np.tanh(sweepf(x,cut,170,blk=256)*1.1+np.sin(2*np.pi*f*t)*.9)*np.minimum(1,(n-np.arange(n))/300)
S16=B//4
def section(a,b,lvl=1.,arp=True,four=True,cutbase=1500):
    q0=0
    for f in range(a,b,10):
        i=(f-a)//10; rt=ROOT[((f-100)//40)%4]
        if four: add(dr,K,f*F,.95); kicks.append(f*F)
        if i%2==1: add(dr,SN,f*F,.55); add(dr,CL,f*F,.5); add(wet,SN,f*F,.12)
        for s in range(4):
            at=f*F+s*S16; add(dr,HH[0 if s!=2 else 1],at,(.22,.16,.42,.18)[s],(.3,-.3,.1,-.5)[s])
            if s: m=rt+(12 if (i*4+s)%7==0 else 0); add(mu,bassnote(m,S16,cutbase*(1+.8*((i+s)%3))),at,.50*lvl)
            if arp:
                n=int(S16*1.7); t=T(n); fq=mt(rt+36+ARP[(i*4+s)%8]); x=flt(saw(fq*t)+saw(fq*1.006*t+.5),'low',2600+2600*((f-a)/(b-a)))*np.exp(-t*17); add(mu,x,at,.15*lvl,.6*(-1)**s); add(wet,x,at,.10*lvl,-.6*(-1)**s)
        if i%4==0:
            n=min(40,b-f)*F; t=T(n); x=sum(saw(mt(c)*(1+d)*t+c*.17) for c in CH[rt] for d in (-.005,.005)); x=flt(x,'low',3200)*np.minimum(1,t/.01)*np.exp(-t*1.3); add(mu,x*.07*lvl,f*F,1); add(wet,x*.05*lvl,f*F,1)
def roll(a,b,g=.5):
    f=a
    while f<b: k=(f-a)/(b-a); add(dr,SN,f*F,g*(.25+.75*k)); f+= 5 if k<.4 else (2.5 if k<.8 else 1.25)
K,SN,CL,HH=kick(),snare(),clap(),(hat(75),hat(22)); kicks=[]
# --- ESCENA 1
t=T(100*F); dn=np.sin(2*np.pi*41.2*t)*.5+flt(saw(41.2*t)+saw(41.5*t),'low',190)*.5; add(mu,dn*np.linspace(0,1,len(dn))**1.3,0,.55)
add(eng,engine(26,34,95,2.0),0,.55); add(eng,engine(5,120,60),20,.0)
w=whoosh(17,.62,400,9000); add(fx,w,6*F,.95,np.linspace(-1,1,len(w))); add(wet,w,6*F,.4); hit(26,.55)
for i in range(26): f=34+26*(1-(1-i/26)**.45)*1.0; add(fx,click(),f*F,.10+.012*i,.2)
add(eng,engine(36,48,170,1.6),26,.0); add(eng,engine(34,48,185,1.5),26*F,.55); add(eng,engine(22,62,66,rough=.9),62*F,.50)
for f in (66,72,77): add(eng,engine(5,70,165,.6),f*F,.40)
hit(64,1.0); add(mu,braam(41.2,1.6),64*F,.55); add(fx,riser(34),66*F,.42)
for f in (74,79): add(dr,tom(70),f*F,.7)
add(eng,engine(17,85,265,.7),84*F,.95); w=whoosh(12,.6,300,7000); add(fx,w,89*F,1.0,np.linspace(-.6,1,len(w))); add(fx,flt(nz(14*F),'band',[1500,3800])*np.linspace(1,0,14*F),84*F,.16)
# --- ESCENA 2 y 3
hit(100,1.); section(100,220,1.,arp=True); hit(140,.8); hit(180,.8); hit(200,.8)
for f in (140,180,200): add(mu,braam(mt(ROOT[((f-100)//40)%4]),1.0),f*F,.40)
section(220,410,1.05,True,True,2100); roll(212,220,.5); add(fx,riser(20),200*F,.30)
for f in (220,260,300,330,370): hit(f,.72); w=whoosh(9,.7); add(fx,w,(f-6)*F,.8,np.linspace(-1,1,len(w)))
for f in (115,135,160,177,240,281,316,350,391): w=whoosh(8,.6,500,8000); add(fx,w,(f-5)*F,.55,np.linspace(1,-1,len(w)))
for f in range(222,244,2): add(fx,click(),f*F,.45,.5*(-1)**(f//2)); add(fx,clank(),f*F,.10,-.5*(-1)**(f//2))   # la pista se arma
for f in range(330,370,5): add(fx,clank(),f*F+F*0,.26 if f%10==0 else .14,.5 if f%10 else -.4); add(wet,clank(),f*F,.12)
for k in range(300,330,2): x=whoosh(2.4,.5,300,2400); add(fx,x,k*F,.35,.7*(-1)**(k//2))                                # aros del túnel
E=[(100,15,120,190),(115,20,150,215),(135,25,130,235),(160,17,150,240),(177,19,160,215),(196,24,150,250),(220,20,95,170),(240,20,120,180),(260,21,170,265),(281,19,190,280),(300,16,140,220),(316,14,160,235),(330,20,120,200),(350,20,140,215),(370,21,90,165),(391,19,100,170)]
for i,(f,n,a,b) in enumerate(E): add(eng,engine(n,a,b,1,2 if n>18 else 0),f*F,.42,(-.25,.25)[i%2])
wd=lambda nf,lo,hi:flt(nz(nf*F),'band',[lo,hi])*np.hanning(nf*F)
add(fx,wd(18,250,1800),373*F,.55)
# --- ESCENA 4: rampa, silencio, viento, aterrizaje
hit(410,.8); add(fx,riser(40,200,11000),410*F,.62); add(eng,engine(41,95,275,1,3),410*F,.80); roll(420,450,.6)
for f in range(410,440,10): add(dr,K,f*F,.9); kicks.append(f*F)
hit(450,1.1); n=84*F; t=T(n); g=np.minimum(1,t/.4)*np.minimum(1,(n-np.arange(n))/(6*F)); wn=flt(nz(n),'band',[180,900])*(.6+.4*np.sin(2*np.pi*.33*t))+flt(nz(n),'band',[900,3500])*.35*(.5+.5*np.sin(2*np.pi*.21*t+1)); add(fx,wn*g,451*F,.55,.7*np.sin(2*np.pi*.28*t))
pad=sum(saw(mt(c)*(1+d)*t+c*.3) for c in (40,52,59,64,67,71) for d in (-.004,.004)); pad=sweepf(pad,300,2600)*g; add(mu,pad,451*F,.060); add(wet,pad,451*F,.07); add(eng,engine(78,58,64,rough=.7),453*F,.16)
for f in (460,464,472,476): add(dr,tom(44),f*F,.75 if f%8==4 else .5)
hit(480,1.15); add(mu,braam(41.2,2.0),480*F,.75); add(fx,riser(30,250,10000),506*F,.62); w=whoosh(14,.85,200,6000); add(fx,w,523*F,1.0); hit(536,1.2,1.4); add(fx,flt(nz(12*F),'band',[2500,7500])*np.linspace(1,0,12*F)**2,536*F,.35); add(fx,clank(),536*F,.7); add(eng,engine(13,150,235),537*F,.6)
# --- ESCENA 5: montaje, llegada, negro, logotipo
section(540,620,1.15,True,True,2800)
for i,f in enumerate(range(550,620,10)): hit(f,.5); w=whoosh(6,.7,500,9000); add(fx,w,(f-4)*F,.6,np.linspace(-1,1,len(w))*(-1)**i); add(eng,engine(10,150+12*i,215+12*i),f*F,.45,.3*(-1)**i)
hit(620,.9); add(fx,riser(34,200,12000),620*F,.60); roll(620,650,.62); add(eng,engine(14,120,260),620*F,.7); add(eng,engine(16,250,70,.7),634*F,.7)
n=13*F; t=T(n); sq=sum(np.sin(2*np.pi*np.cumsum(q*(1-.12*t/t[-1])+18*np.sin(2*np.pi*31*t))/SR) for q in (980,1310,1987))*np.hanning(n); add(fx,flt(sq,'high',700)+flt(nz(n),'band',[900,2600])*np.hanning(n),630*F,.11,.2)
for f in range(620,650,10): add(dr,K,f*F,.9); kicks.append(f*F)
hit(660,1.35,1.3); add(mu,braam(41.2,2.4),660*F,.95); hit(680,1.0); add(mu,braam(mt(31),1.6),680*F,.6); n=58*F; t=T(n); x=sum(saw(mt(c)*(1+d)*t+c*.3) for c in (40,47,52,59,64,68) for d in (-.004,.004)); add(mu,flt(x,'low',2400)*np.exp(-t*1.1),661*F,.055); add(wet,flt(x,'low',2400)*np.exp(-t*1.1),661*F,.06); add(eng,engine(11,90,210,.6),694*F,.22); add(eng,engine(11,200,80,.7),704*F,.18)
# --- mezcla
sc=np.ones(N); nn=int(.26*SR); dk=1-.72*np.exp(-T(nn)*13)
for k in kicks: e=min(N,k+nn); sc[k:e]=np.minimum(sc[k:e],dk[:e-k])
gate=np.ones(N); a,b=int(654.5*F),659*F; gate[a:b]=0; gate[a-900:a]=np.linspace(1,0,900)
mix=(dr*.95+mu*sc[:,None]*.95+eng*(.35+.65*sc[:,None])*.62+fx*.78+rev(wet)*.55*(.4+.6*sc[:,None]))*gate[:,None]
mid=mix.mean(1); low=flt(mid,'low',110); mix=flt(mix,'high',110)+low[:,None]; mix=flt(mix,'high',26)
mix/=np.percentile(np.abs(mix),99.5); mix=np.tanh(mix*1.05); from scipy.ndimage import maximum_filter1d,uniform_filter1d
pk=uniform_filter1d(maximum_filter1d(np.abs(mix).max(1),480),480); mix*=np.minimum(1,.80/np.maximum(pk,1e-6))[:,None]*1.08
fo=np.ones(N); m=int(.45*SR); fo[-m:]=np.linspace(1,0,m)**1.5; mix*=fo[:,None]; mix=np.clip(mix,-.89,.89)
wavfile.write(sys.argv[1],SR,(mix*32767).astype(np.int16))

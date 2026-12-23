# Pista instrumental original + diseño sonoro, 120 BPM (1 negra = 12 fotogramas), Fa menor. Síntesis pura, sin voces ni samples.
import numpy as np, soundfile as sf
from scipy.signal import butter,sosfilt,fftconvolve
SR=48000; N=SR*30; R=np.random.default_rng(7); FT=SR//24
def T(d): return np.arange(int(d*SR))/SR
def nz(d): return R.standard_normal(int(d*SR))
def flt(x,lo=None,hi=None,o=2):
    if lo: x=sosfilt(butter(o,lo,'hp',fs=SR,output='sos'),x)
    if hi: x=sosfilt(butter(o,min(hi,23000),'lp',fs=SR,output='sos'),x)
    return x
def sweep(x,fc,typ='lp',q=1.0,B=256):   # filtro con corte variable (biquad por bloques)
    y=np.empty_like(x); z=np.zeros((1,2)); fc=np.broadcast_to(fc,x.shape)
    for i in range(0,len(x),B):
        w=2*np.pi*min(fc[i],20000)/SR; al=np.sin(w)/(2*q); c=np.cos(w); a0=1+al
        b={'lp':((1-c)/2,1-c,(1-c)/2),'bp':(al,0,-al),'hp':((1+c)/2,-(1+c),(1+c)/2)}[typ]
        y[i:i+B],z=sosfilt([[b[0]/a0,b[1]/a0,b[2]/a0,1,-2*c/a0,(1-al)/a0]],x[i:i+B],zi=z)
    return y
def saw(f,d,ph=0): t=T(d); f=np.broadcast_to(f,t.shape); p=(np.cumsum(f)/SR+ph)%1; dt=f/SR; y=2*p-1; a=p<dt; b=p>1-dt; u=p/dt; y=y-np.where(a,2*u-u*u-1,0); v=(p-1)/dt; return y-np.where(b,v*v+2*v+1,0)
def sine(f,d): t=T(d); return np.sin(2*np.pi*np.cumsum(np.broadcast_to(f,t.shape))/SR)
def adsr(d,a=.005,r=.05): t=T(d); return np.minimum(1,t/a)*np.minimum(1,np.maximum(0,(d-t)/r))
hz=lambda m:440*2**((m-69)/12)
buses={k:np.zeros((N+SR*4,2)) for k in('drum','bass','synth','fx','rev')}
def put(b,x,f,g=1.,pan=0.,rev=0.):
    """f = fotograma en que empieza"""
    i=int(round(f*FT)); 
    if i<0: x=x[-i:]; i=0
    if x.ndim==1: x=np.stack([x*np.cos((pan+1)*np.pi/4),x*np.sin((pan+1)*np.pi/4)],1)*1.2
    x=x[:N+SR*4-i]; buses[b][i:i+len(x)]+=x*g
    if rev: buses['rev'][i:i+len(x)]+=x*g*rev
# --- instrumentos
def kick(d=.42): t=T(d); f=47+190*np.exp(-t*38)+40*np.exp(-t*9); return np.tanh(2.1*sine(f,d)*np.exp(-t*6.5))*adsr(d,.0008,.05)+.35*flt(nz(d),2500)*np.exp(-t*260)
def snare(d=.32): t=T(d); return np.tanh(1.7*(sine(195+90*np.exp(-t*40),d)*np.exp(-t*20)*.8+flt(nz(d),900,11000)*np.exp(-t*15)*.55))
def clap(d=.35): t=T(d); e=sum(np.where(t>=q,np.exp(-(t-q)*(90 if q<.03 else 17)),0) for q in(0,.011,.022,.033)); return flt(nz(d),850,7500)*e*.5
def hat(d=.06,op=0): d=.24 if op else d; t=T(d); return flt(nz(d),7500,None,4)*np.exp(-t*(16 if op else 75))
def tom(m,d=.4): t=T(d); return np.tanh(1.8*sine(hz(m)*(1+1.1*np.exp(-t*22)),d)*np.exp(-t*8))
def crash(d=2.8): t=T(d); return np.stack([flt(nz(d),3800,15000)*np.exp(-t*2.0) for _ in'lr'],1)*.45
def sub(m,d): return np.tanh(1.5*sine(hz(m),d))*adsr(d,.006,.04)
def bassn(m,d,op=1.,gr=0):
    x=sum(saw(hz(m)*(1+c),d,R.random()) for c in(-.006,0,.0065))/3+.5*np.sign(sine(hz(m),d))*.5; t=T(d); fc=90+(2600*op)*np.exp(-t*9)*(1+gr*.9*np.sin(2*np.pi*8*t)); return np.tanh(2.2*sweep(x,np.maximum(fc,80),'lp',2.2))*adsr(d,.003,.03)
def supers(ms,d,fc,a=.004,r=.08):
    o=[]
    for _ in'lr': o.append(sweep(sum(saw(hz(m)*(1+c),d,R.random()) for m in ms for c in(-.011,-.006,-.002,.002,.0065,.0115))/(2.2*len(ms)),fc,'lp',.9)*adsr(d,a,r))
    return np.stack(o,1)
def pluck(m,d=.45,b=1.): t=T(d); x=sweep(saw(hz(m),d)*.6+saw(hz(m)*1.004,d,.3)*.6,200+6500*b*np.exp(-t*14),'lp',1.6); return x*np.exp(-t*7)*adsr(d,.002,.05)
def bell(m,d=2.2): t=T(d); f=hz(m); return (np.sin(2*np.pi*f*t+1.7*np.exp(-t*6)*np.sin(2*np.pi*f*2.01*t))*np.exp(-t*2.6)+.35*np.sin(2*np.pi*f*3.0*t)*np.exp(-t*6))*adsr(d,.002,.2)
# --- efectos
def whoosh(d=.5,pk=.6,lo=300,hi=7000,p0=-1,p1=1): t=T(d)/d; e=np.where(t<pk,(t/pk)**2.6,((1-t)/(1-pk))**1.8); x=sweep(nz(d),lo+(hi-lo)*e,'bp',1.1)*e*2.6; p=(p0+(p1-p0)*t+1)*np.pi/4; return np.stack([x*np.cos(p),x*np.sin(p)],1)
def riser(d): t=T(d)/d; x=sweep(nz(d),250+8500*t**2,'bp',2.)*t**1.7*2.2+sweep(saw(hz(41)*2**(2*t**1.6),d)+saw(hz(48)*2**(2*t**1.6)*1.005,d),300+7000*t**2)*.22*t**1.5; return x*(1-.45*(np.sin(2*np.pi*np.cumsum(4+20*t**2)/SR)>0)*t)
def impact(d=2.2,m=29): t=T(d); return np.tanh(2.6*sine(hz(m)*(1+2.8*np.exp(-t*13)),d)*np.exp(-t*2.6))*.9+flt(nz(d),None,1800)*np.exp(-t*9)*.7+flt(nz(d),3000)*np.exp(-t*28)*.4
def hit(m=41,d=.5): t=T(d); return np.tanh(3*sine(hz(m)*(1+3*np.exp(-t*45)),d)*np.exp(-t*10))*.7+flt(nz(d),1200,9000)*np.exp(-t*42)*.6+sweep(saw(hz(m+12),d),200+5000*np.exp(-t*20))*np.exp(-t*12)*.35
def glitch(d=.25): x=np.repeat(R.uniform(-1,1,64),int(d*SR/64)+1)[:int(d*SR)]; g=np.repeat(R.integers(0,2,12),int(d*SR/12)+1)[:int(d*SR)]; return flt(x*g,500,9000)*.6*adsr(d,.001,.02)
def pop(m): t=T(.13); return np.sin(2*np.pi*np.cumsum(hz(m)*(1+.7*np.exp(-t*55)))/SR)*np.exp(-t*32)
def rev_cym(d): return crash(d)[::-1]
KICKS=[]
def K(f,g=1.): KICKS.append(f); put('drum',kick(),f,.95*g)
# ===== 1 · INTRO (0–96): latido, luz, palabras
t=T(4); pad=supers([41,48,53,56,60],4,np.linspace(120,2600,len(t))**1.0,1.2,.1); put('synth',pad*np.linspace(.12,.75,len(t))[:,None],0,.42,rev=.35)
for f in(0,6,24,30): put('drum',kick(.5)*.8,f,.55); put('fx',sub(29,.35),f,.35)
for i in range(16): put('fx',hat(.03),12+i*3,.05+.006*i,(-1)**i*.6,.3)
put('fx',whoosh(1.1,.7,200,3500,-1,.6),8,.35,rev=.4)
for f,m in((36,41),(48,44),(60,48),(72,53)): put('fx',hit(m,.7),f,.85,rev=.35); put('fx',whoosh(.28,.85),f-6,.4); put('fx',impact(1.2,m-12),f,.35)
for i,m in enumerate((65,68,72,77,72,75,80,84)): put('synth',pluck(m,.5,.6),36+i*6,.22,(-1)**i*.5,.6)
put('fx',riser(1.5),60,.55); put('fx',rev_cym(1.),72,.6); put('fx',whoosh(.55,.93,300,9000,0,0),83,.9)
# ===== 2 · CIUDAD (96–240)
CH=[[53,56,60,63,67],[49,56,60,63,65],[56,60,63,67,70],[51,58,61,65,67]]; RT=[29,25,32,27]
put('fx',impact(2.6),96,.95,rev=.3); put('drum',crash(),96,.7,rev=.2)
def groove(f0,f1,ch0=0,br=1.,hats=1,arp=1):
    for b in range(f0,f1,12):
        q=(b-f0)//12; K(b); 
        if q%2: put('drum',clap(),b,.75,rev=.18); put('drum',snare(),b,.35)
        if hats:
            for s in range(4): put('drum',hat(),b+s*3,(.13,.09,.20,.10)[s],.25*(-1)**s)
            put('drum',hat(op=1),b+6,.17,-.2)
    for bar in range(f0,f1,48):
        c=((bar-f0)//48+ch0)%4; r=RT[c]
        for s,l,o in((0,3,0),(6,3,0),(9,3,12),(15,3,0),(18,5,0),(24,3,0),(30,3,12),(33,3,0),(39,3,7),(42,5,0)):
            if bar+s<f1: put('bass',bassn(r+12+o,l/24*1.0,.75*br),bar+s,.42); put('bass',sub(r+(12 if r<28 else 0),l/24),bar+s,.38)
        for s,l in((0,8),(9,5),(18,8),(27,4),(33,12)):
            if bar+s<f1: put('synth',supers(CH[c],l/24,1000+4800*br*np.exp(-T(l/24)*6)),bar+s,.50,rev=.22)
        if arp:
            for s in range(16):
                if bar+s*3<f1: put('synth',pluck(CH[c][(s*3)%5]+12+12*(s%4==3),.3,.8),bar+s*3,.15,.7*(-1)**s,.35)
groove(96,144,0)
# cámara lenta: todo se abre
t=T(2.0); put('synth',supers([49,56,60,63,68],2.0,700+2400*np.sin(np.pi*t/2.0),.05,.25),144,.62,rev=.5); K(144); put('bass',sub(37,1.9),144,.5); put('fx',impact(2.,25),144,.7,rev=.4); put('drum',snare(.5),168,.6,rev=.5)
for i,m in enumerate((72,75,80,79,75,72,68,75)): put('synth',bell(m,1.2),144+i*6,.16,(-1)**i*.5,.7)
for i in range(4): put('drum',tom(41+i*3),180+i*3,.6,-.6+.4*i,.15)
put('fx',riser(.9),170.4,.4); put('fx',whoosh(.4,.8),184,.7)
groove(192,240,2)
for f,m in((108,41),(150,37),(192,44),(198,48),(204,53)): put('fx',hit(m,.6),f,.7,rev=.25); put('fx',whoosh(.3,.85),f-6.5,.45)
put('drum',crash(),192,.55); put('fx',whoosh(.8,.93,200,9000,0,0),222,.95)
# ===== 3 · MÓVIL (240–384): funk brillante
put('fx',impact(1.6,32),240,.6); put('drum',crash(),240,.5)
def funk(f0,f1,c0):
    for b in range(f0,f1,12):
        q=(b-f0)//12; K(b); 
        if q%2: put('drum',clap(),b,.85,rev=.15); put('drum',snare(),b,.4)
        for s in range(4): put('drum',hat(),b+s*3,(.10,.07,.22,.09)[s],-.3*(-1)**s)
    for bar in range(f0,f1,48):
        c=((bar-f0)//48+c0)%4; r=RT[c]+12
        for s,l,o in((0,4,0),(6,2,12),(9,2,12),(12,3,0),(18,2,10),(21,2,12),(24,4,0),(30,2,12),(36,3,7),(39,2,10),(42,2,12),(45,2,14)):
            if bar+s<f1: put('bass',bassn(r+o,l/24,1.25,.4),bar+s,.46); put('bass',sub(r+(0 if o<12 else 0),l/24),bar+s,.33)
        for s in(6,15,21,30,39,45):
            if bar+s<f1: put('synth',supers([m+12 for m in CH[c]],.13,5200),bar+s,.5,rev=.3)
        for s,m in zip((0,3,6,12,15,18,24,27,33,36,42),(84,87,84,80,82,84,87,91,87,84,82)):
            if bar+s<f1: put('synth',pluck(m,.35,1.),bar+s,.22,.4*(-1)**s,.4)
funk(240,384,2)
put('fx',whoosh(.9,.5,250,5000,-1,1),238,.7); put('fx',whoosh(.5,.5,400,6000,1,-1),252,.5)
for f,m in((264,44),(270,48),(288,41),(336,44),(342,49)): put('fx',hit(m,.55),f,.65,rev=.25); put('fx',whoosh(.28,.85),f-6,.45)
for i in range(34): put('fx',pop([72,75,77,80,84,87][i%6]),288+i*1.15,.20,R.uniform(-.8,.8),.35)
put('fx',riser(1.),360,.55); put('fx',whoosh(.7,.93,200,9000,0,0),368,.85)
# ===== 4 · EXPERIMENTAL (384–528): cortes
put('fx',riser(.36)[::1],383,.4); K(384)
put('fx',impact(2.8,24),392,1.1,rev=.45); put('drum',crash(),392,.8,rev=.3); put('fx',whoosh(.9,.12,300,9000,0,0),391,.8)
for i in range(46): put('fx',bell(84+[0,3,7,10,12,15][i%6],.5),394+R.random()*14,.035,R.uniform(-1,1),.8)
for b,g in((396,.6),(402,.8),(408,1),(417,.9),(420,1),(429,.8),(432,1),(441,1),(444,.8),(450,1),(456,.7),(462,1),(471,.8),(474,1),(480,1),(486,1),(492,1),(498,1),(504,1),(510,1),(519,.8)): K(b,g)
for b in(420,444,468,480,489,498,510): put('drum',snare(),b,.75,rev=.2); put('drum',clap(),b,.5)
for i in range(408,522,3): put('drum',hat(),i,.17 if i%6 else .10,.5*(-1)**(i//3))
for i in range(504,510): put('drum',hat(),i,.18); put('drum',snare(.12),i,.12+.05*(i-504))
for f0,ln,r,g in((408,24,29,0),(432,18,32,1),(450,24,27,.6),(474,18,25,1),(492,30,29,1)):   # bajo con wobble, cada plano con su timbre
    for s in range(0,ln,3):
        if (s//3)%8 not in(3,6): put('bass',bassn(r+12+(12 if s%9==6 else 0),.125,1.5,g),f0+s,.52); put('bass',sub(r+12,.12),f0+s,.36)
    c=RT.index(r); put('synth',supers(CH[c],.3,6000*np.exp(-T(.3)*5)+500),f0,.75,rev=.35); put('synth',supers([m+12 for m in CH[c]],.12,7000),f0+9,.45,rev=.3)
for f in(408,432,450,474,492): put('fx',whoosh(.3,.8,400,9000,*(1,-1) if f%4 else (-1,1)),f-5.5,.75); put('fx',glitch(.2),f-3,.22); put('fx',hit(45,.5),f,.6,rev=.2)
put('fx',whoosh(.35,.7,200,3000),436,.5)
for i in range(9): put('fx',pop(60+i*2),440+i*.7,.25,-.6+.15*i,.2)
for f,m in((498,44),(504,48),(510,53)): put('fx',hit(m,.5),f,.8,rev=.3)
for i in range(3): put('drum',tom(50-i*4),474+i*6,.6,-.4+.4*i,.2)
put('fx',glitch(.3),519,.4); put('fx',riser(.75),510,.5); put('fx',rev_cym(.5),516,.6)
# ===== 5 · MONUMENTO (528–624): medio tiempo, épico
for f0,c,g in((528,1,1),(552,3,1),(576,0,1.12),(600,2,1.0)):
    d=1.02; put('synth',supers([CH[c][0]-12]+CH[c]+[CH[c][2]+12,CH[c][4]+12],d,900+7000*np.exp(-T(d)*1.1),.004,.06),f0,1.0*g,rev=.4); put('bass',bassn(RT[c]+12,d,1.1,.25),f0,.5); put('bass',sub(RT[c]+(12 if RT[c]<28 else 0),d),f0,.62); K(f0); K(f0+9,.7); K(f0+15,.5); put('drum',snare(.5),f0+12,.95,rev=.45); put('drum',clap(),f0+12,.7,rev=.3)
    for s in range(8): put('drum',hat(),f0+s*3,.13,.4*(-1)**s)
    for s,m in zip((0,6,9,15,18),CH[c][::-1]): put('synth',pluck(m+24,.5,1.2),f0+s,.26,.5*(-1)**s,.6)
for f in(528,576): put('fx',impact(2.6,29),f,.9,rev=.4); put('drum',crash(),f,.75,rev=.2)
put('fx',whoosh(.4,.8),544,.7); put('fx',whoosh(1.,.5,200,4000,1,-1),552,.5)
for f,m in((576,41),(582,44),(588,48)): put('fx',hit(m,.7),f,.85,rev=.3); put('fx',whoosh(.28,.85),f-6,.5)
put('fx',rev_cym(.9),602.4,.75); put('fx',whoosh(.7,.85,200,8000,0,0),609,.7)
# ===== 6 · CIERRE (624–720): silencio y firma sonora (4 barras + punto)
for i,m in enumerate((60,63,68,70)): f=634+i*4; put('synth',bell(m+12,2.4),f,.42,-.6+.35*i,.8); put('synth',pluck(m,.5,.9),f,.30,-.6+.35*i,.5); put('fx',sub(m-24,.18),f,.35); put('fx',whoosh(.25,.8,400,5000),f-5,.22)
for f,g in((652,1),(660,.45),(668,.2)): put('synth',bell(84,2.8),f,.45*g,.5,.8); put('fx',pop(72),f,.5*g,.5,.4)
put('fx',sub(29,1.6)*np.exp(-T(1.6)*2),652,.55)
fin=supers([41,48,53,56,60,63,68,72],2.3,600+5200*np.exp(-T(2.3)*1.5),.004,1.6)*np.exp(-T(2.3)*.9)[:,None]; put('synth',fin,660,1.0,rev=.6); put('fx',impact(2.4,29),660,.85,rev=.4); put('drum',crash(),660,.4,rev=.3)
for f,m in((666,44),(672,48)): put('fx',hit(m,.5),f,.5,rev=.4)
for i,m in enumerate((72,75,80,82,84,87,92)): put('synth',bell(m,1.4),684+i*1.5,.13,-.7+.23*i,.8)
put('fx',hit(41,.6),684,.5,rev=.4)
# ===== MEZCLA
sc=np.ones(N+SR*4)
for f in KICKS: i=int(f*FT); d=T(.30); e=1-.78*np.exp(-(d/.13)**2); sc[i:i+len(d)]=np.minimum(sc[i:i+len(d)],e[:len(sc)-i])
ir=np.stack([flt(nz(2.4),250,7500)*np.exp(-T(2.4)*2.9) for _ in'lr'],1); ir/=np.sqrt((ir**2).sum(0)); rv=np.stack([fftconvolve(buses['rev'][:,c],ir[:,c])[:N+SR*4] for c in(0,1)],1)
for c in(0,1): buses['synth'][:,c]=flt(buses['synth'][:,c],150); rv[:,c]=flt(rv[:,c],220)
S=sc[:,None]; mixd=buses['drum']*.62+buses['bass']*S*.40+buses['synth']*(.25+.75*S)*.80+rv*(.4+.6*S)*.62+buses['fx']*.50
mixd=mixd[:N]; lowm=np.stack([flt(mixd[:,c],None,120) for c in(0,1)],1); mixd=mixd-lowm+lowm.mean(1,keepdims=True)   # graves en mono
env=np.sqrt(np.maximum(1e-9,fftconvolve((mixd**2).mean(1),np.hanning(4800)/np.hanning(4800).sum(),'same'))); g=np.minimum(1,(.24/np.maximum(env,1e-6))**.35); mixd*=g[:,None]
auto=np.interp(np.arange(N)/FT,[0,60,90,95,96,143,145,190,192,383,385,391,392,521,528,622,626,720],[.55,.72,.80,.80,1,1,.70,.78,1,1,.75,.75,1,1,1.08,1.08,.75,.80]); mixd*=auto[:,None]
air=np.stack([flt(mixd[:,c],3500) for c in(0,1)],1); mixd=mixd+.55*air
mixd=np.tanh(mixd*1.05); mixd[:240]*=np.linspace(0,1,240)[:,None]; mixd[-SR//3:]*=(np.linspace(1,0,SR//3)**1.5)[:,None]; mixd*=.89/np.abs(mixd).max()
sf.write('out/music.wav',mixd,SR,subtype='PCM_24')
for a in range(0,30,2): x=mixd[a*SR:(a+2)*SR]; X=np.abs(np.fft.rfft(x.mean(1)))**2; F=np.fft.rfftfreq(len(x),1/SR); t_=X.sum(); print(f'{a:2d}s rms {20*np.log10(np.sqrt((x**2).mean())):6.1f} dB | sub<120 {X[F<120].sum()/t_:.2f} mid {X[(F>=120)&(F<2000)].sum()/t_:.2f} agudos {X[F>=2000].sum()/t_:.2f}')

"""Banda sonora original sintetizada (sin muestras ni voces). 120 BPM = 12 fotogramas por pulso."""
import numpy as np,sys
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.io import wavfile
from config import BASE
SR=48000;D=30.0;N=int(SR*D);rng=np.random.RandomState(7)
bus={k:np.zeros((N,2)) for k in('drum','bass','syn','fx','sub')}
def tt(d):return np.arange(int(d*SR))/SR
def filt(x,fc,kind='low',o=2):
    fc=np.clip(np.array(fc)/(SR/2),1e-4,.99);return sosfilt(butter(o,fc,kind,output='sos'),x,axis=0)
def add(b,x,t,g=1,pan=0):
    i=int(t*SR);
    if x.ndim==1:a=(pan+1)*np.pi/4;x=np.stack([x*np.cos(a),x*np.sin(a)],1)*1.2
    j=max(-i,0);e=min(N,i+len(x))
    if e>max(i,0):bus[b][max(i,0):e]+=g*x[j:j+e-max(i,0)]
def mv(x,fa,fb,kind='low',n=64):
    """filtro barrido por bloques solapados"""
    L=len(x);h=max(L//n,256);w=np.hanning(2*h+1)[:-1];o=np.zeros(L+4*h);x=np.concatenate([np.zeros(h),x,np.zeros(3*h)])
    for i in range(0,L+h,h):
        k=min(i/L,1);fc=fa*(fb/fa)**k;b=x[max(i-2048,0):i+2*h];y=filt(b,fc if kind!='band' else [fc*.75,min(fc*1.35,22000)],kind)[-2*h:];o[i:i+2*h]+=y*w[:len(y)]
    return o[h:h+L]
def saw(f,d,det=(0,),ph=True):
    t=tt(d);o=0
    for c in det:
        ff=f*2**(c/1200);p=(t*ff+(rng.rand() if ph else 0))%1;dt=ff/SR;s=2*p-1
        m=p<dt;x=p[m]/dt;s[m]-=x+x-x*x-1;m=p>1-dt;x=(p[m]-1)/dt;s[m]-=x*x+x+x+1;o=o+s
    return o/len(det)**.6
def env(d,a,r,p=2):
    t=tt(d);return np.minimum(t/max(a,1e-4),1)*np.clip((d-t)/max(r,1e-4),0,1)**p
mt=lambda n:440*2**((n-69)/12)
def kick(g=1):
    t=tt(.42);f=44+150*np.exp(-t*42)+260*np.exp(-t*190);x=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*7.5);x+=.35*filt(rng.randn(len(t)),3500,'high')*np.exp(-t*260)
    return np.tanh(x*2.1)*.8*g
def clap():
    t=tt(.32);n=filt(rng.randn(len(t)),[900,6500],'band');e=sum(np.where(t>=o,np.exp(-(t-o)*q),0) for o,q in((0,220),(.011,220),(.022,17)));return n*e*.75
def hat(o=False):
    d=.22 if o else .05;t=tt(d);return filt(rng.randn(len(t)),8200,'high')*np.exp(-t*(16 if o else 85))*.4
def tom(f):
    t=tt(.5);ph=np.cumsum(f*(1+1.3*np.exp(-t*24)))/SR;return np.tanh(np.sin(2*np.pi*ph)*np.exp(-t*7)*1.8+.2*filt(rng.randn(len(t)),1500)*np.exp(-t*50))
def impact(d=3.2,g=1,lo=36):
    t=tt(d);x=np.sin(2*np.pi*np.cumsum(lo+90*np.exp(-t*14))/SR)*np.exp(-t*1.7)*1.25;n=filt(rng.randn(len(t)),2600)*np.exp(-t*7)*.9+filt(rng.randn(len(t)),6000,'high')*np.exp(-t*26)*.5
    m=sum(np.sin(2*np.pi*f*t+p)*np.exp(-t*q) for f,p,q in((173,0,5),(311,1,6),(467,2,7),(739,.5,9)))*.13
    return np.tanh((x+n+m)*1.5)*g
def braam(n,d=1.6,g=1):
    x=saw(mt(n),d,(-14,-5,0,6,13))+.8*saw(mt(n+12),d,(-9,0,8))+.55*saw(mt(n+7),d,(-7,7));x=mv(x,3200,240)*env(d,.012,d*.9,1.6);return np.tanh(x*1.7)*.6*g
def riser(d,g=1,f0=220,f1=2200):
    t=tt(d);n=mv(rng.randn(len(t)),300,9500,'band')*(t/d)**2.2;s=saw(1,d)*0;p=np.cumsum(f0*(f1/f0)**(t/d))/SR;s=(2*(p%1)-1)+(2*((p*1.007)%1)-1);s=mv(s,500,6000)*(t/d)**2.4*.22
    return (n*1.1+s)*g
def whoosh(d=.7,g=1,lo=350,hi=5200,rev=False):
    n=mv(rng.randn(int(d*SR)),lo,hi,'band');t=tt(d)/d;e=np.sin(np.pi*t**(1.7 if not rev else .6))**2;x=n*e*g;a=t*np.pi/2;return np.stack([x*np.cos(a),x*np.sin(a)],1)*1.6
def pad(ns,d,fa=500,fb=1800,g=1,a=.5,r=.8):
    L=sum(saw(mt(n),d,(-11,-3,5)) for n in ns);R=sum(saw(mt(n),d,(-6,4,12)) for n in ns);e=env(d,a,r,1.3);return np.stack([mv(L,fa,fb)*e,mv(R,fa,fb)*e],1)/len(ns)*g
def pluck(n,d=.2,fc=2600,g=1):
    x=saw(mt(n),d,(-6,6));return mv(x,fc,240,n=16)*np.exp(-tt(d)*13)*g
def blip(f,d=.07,g=.3):
    t=tt(d);return np.sin(2*np.pi*f*t+1.6*np.sin(2*np.pi*f*2.01*t)*np.exp(-t*60))*np.exp(-t*48)*g
def hit(t,g=1,n=26,d=1.6):add('fx',impact(3.0,.85*g),t);add('syn',braam(n,d,.75*g),t)
# --- 0-4 s: oscuridad, línea roja, faros
t=tt(4.1);dr=(np.sin(2*np.pi*36.7*t)+.5*np.sin(2*np.pi*55.1*t+.6*np.sin(2*np.pi*.7*t)))*np.minimum(t/.12,1)*np.clip((4.05-t)/.05,0,1)*(.45+.35*t/4);add('sub',dr*.55,0)
g_=mv(saw(mt(26),4.0,(-9,0,9)),90,900)*(tt(4.0)/4)**1.3;add('syn',g_*.5,0)
add('fx',whoosh(.95,1.5,250,7000),.34);tz=tt(.7);add('fx',filt(np.sign(np.sin(2*np.pi*98*tz))*np.exp(-tz*5)+rng.randn(len(tz))*.4*np.exp(-tz*9),2600)*.35,.46)
for x in(1.0,1.5,2.0):add('drum',tom(48)*.55,x);add('drum',tom(41)*.35,x+.17)
for x in(1.92,1.99,2.08):add('fx',blip(2900,.05,.22),x,pan=.3)
add('fx',riser(.75,.55),1.72);hit(2.45,1.15,26,1.55);add('fx',riser(1.15,.8,180,2600),2.85);add('fx',whoosh(.5,1.0,600,8000),3.7)
# --- 4-9 s: diseño. golpes en cada corte (0.75 s)
R=[38,38,34,36]
for i,x in enumerate((4,4.75,5.5,6.25)):
    add('fx',impact(1.3,.62),x);add('syn',braam(26+[0,0,-4,-2][i],.7,.55),x);add('fx',whoosh(.34,.7,900,9000),x-.22)
    for j,o in enumerate((.25,.375,.5)):add('fx',blip([1760,2093,2637][j],.06,.16),x+o,pan=[-.5,.5,0][j])
for i in range(8):add('drum',kick(.75),4+i*.5) if i not in(1,) else None
for i in range(24):add('drum',hat(i%4==2)*(.55+.25*(i%2)),4+i*.125,pan=.25*(-1)**i)
add('syn',pad([50,57,62,65],3.0,300,1500,.55,.3,.4),4);add('fx',riser(.5,.55),6.5)
hit(7.0,1.0,22,1.9);add('syn',pad([46,53,58,62,65],2.05,700,2600,.8,.02,.3),7)
for i in range(4):add('drum',kick(.9),7+i*.5)
for i in(1,3):add('drum',clap()*.8,7+i*.5)
for i in range(16):add('syn',pluck([58,65,70,74][i%4],.2,1500+i*170,.32),7+i*.125,pan=.5*(-1)**i)
for i in range(16):add('drum',hat(i%4==2)*.7,7+i*.125)
add('fx',riser(1.0,.95,200,3200),8.0);add('fx',whoosh(.5,1.1,500,9000),8.72)
# --- 9-15 s: velocidad. bajo a semicorcheas y percusión completa
prog=[26,26,22,24]
for i in range(48):
    x=9+i*.125;r=prog[int((i//8)%4)] if i<32 else [26,29][(i-32)//8];n=r+[0,0,12,0,0,12,0,7][i%8]
    b=mv(saw(mt(n+12),.13,(-5,5)),900+i*55,260,n=8)*np.exp(-tt(.13)*7)+.7*np.sin(2*np.pi*mt(n)*tt(.13))*env(.13,.004,.03,1);add('bass',np.tanh(b*1.5)*.62,x)
    add('syn',pluck(r+36+[0,7,12,15,12,7,19,12][i%8],.18,1400+i*70,.28),x,pan=.6*(-1)**i)
    add('drum',hat(i%4==2)*(.95 if i%2==0 else .6),x,pan=.2*(-1)**i)
for i in range(12):add('drum',kick(1.05),9+i*.5)
for i in range(1,12,2):add('drum',clap(),9+i*.5)
for x in(11.875,12.875,14.625,14.75,14.875):add('drum',tom(70 if x<14.7 else 60)*.6,x)
add('fx',impact(2.2,1.0),9);
for x in(10.25,11.25,12.0):add('fx',impact(1.1,.5),x);add('fx',whoosh(.4,.85,700,9500),x-.26)
te=tt(6.0);f=np.interp(te,[0,2.2,3.9,4.1,6],[210,640,880,560,1500]);w=np.sin(2*np.pi*np.cumsum(f)/SR+.8*np.sin(2*np.pi*np.cumsum(f*2.51)/SR))*(.04+.03*te/6);add('fx',w*np.minimum(te/.1,1)*np.clip((6-te)/.05,0,1),9)
hit(13.0,1.2,26,2.0);add('syn',pad([50,57,62,65,69],2.0,900,3800,.85,.02,.15),13);add('fx',riser(1.25,1.05,220,4200),13.75)
# --- 15-21 s: tecnología
add('fx',impact(1.6,.75),15);add('fx',whoosh(.95,1.5,200,9000,True),14.98);add('fx',impact(2.6,.8,33),15.75)
add('syn',pad([46,53,60,62,69],2.7,350,1500,.95,.15,.5),15.7)
for i in range(20):add('fx',blip([1175,1760,1397,2349,2093][i%5]*(1 if i%3 else 2),.08,.13+.07*(i%4==0)),15.75+i*.125,pan=.75*np.sin(i*2.1))
for x in(15.75,16.5,16.75,17.5,18.0):add('drum',kick(.7),x)
for x in(16.75,17.5):add('fx',whoosh(.3,.6,1200,9000),x-.18);add('drum',clap()*.45,x)
add('fx',riser(.55,.7,400,3000),17.7);hit(18.25,.9,24,.8);hit(19.0,1.15,26,1.9)
for i in range(22):
    x=18.25+i*.125;n=[62,69,74,77,81,77,74,69][i%8];add('syn',pluck(n,.22,2200+i*130,.34),x,pan=.7*(-1)**i);b=np.sin(2*np.pi*mt([24,24,26,26,22,24][min(i//4,5)]+12)*tt(.12))*env(.12,.004,.04,1);add('bass',np.tanh(b*2)*.4,x)
    add('drum',hat(i%4==2)*.75,x)
for i in range(4):add('drum',kick(.95),19+i*.5);
for i in(1,3):add('drum',clap()*.9,19+i*.5)
add('syn',pad([50,57,62,65,69],2.0,700,3600,.7,.03,.1),19.0)
for i in range(16):add('drum',clap()*(.18+.045*i),20+i*.0625,pan=.2*(-1)**i)
add('fx',riser(1.0,1.15,220,4600),20.0)
# --- 21-26.5 s: final épico
hit(21.0,1.2,22,2.2)
for x,ns in((21,[46,53,58,62,65,70]),(22.25,[48,55,60,64,67,72])):add('syn',pad(ns,1.32,1600,5200,1.15,.01,.12),x)
mel=[(21,74),(21.5,77),(21.75,81),(22.25,79),(22.75,76),(23.0,84)]
for x,n in mel:
    v=saw(mt(n),.7,(-9,0,9));v=mv(v,4200,1200)*env(.7,.01,.6,1.4);add('syn',v*.34,x);add('syn',v*.12,x+.25,pan=-.7);add('syn',v*.08,x+.375,pan=.7)
for i in range(20):
    x=21+i*.125;r=22 if i<10 else 24;b=saw(mt(r+12+[0,0,12,0][i%4]),.13,(-6,6));add('bass',np.tanh(filt(b,1500)*np.exp(-tt(.13)*6)*1.6)*.55,x);add('drum',hat(i%4==2),x,pan=.2*(-1)**i)
for i in range(5):add('drum',kick(1.05),21+i*.5)
for i in(1,3):add('drum',clap(),21+i*.5)
add('fx',whoosh(.5,1.2,500,9500),23.2)
hit(23.5,1.1,26,2.0);add('syn',pad([50,57,62,65,69],2.05,350,3000,.85,.05,.05),23.5)
for i in range(16):add('syn',pluck([62,69,74,77][i%4]+(12 if i>7 else 0),.2,900+i*260,.3+.012*i),23.5+i*.125,pan=.7*(-1)**i)
for i in range(4):add('drum',kick(.9),23.5+i*.5)
for i in range(12):add('drum',tom(58+i*2)*(.25+.04*i),24.75+i*.0625 if i<12 else 0)
add('fx',riser(1.95,1.2,150,5200),23.5);hit(25.45,1.3,29,1.0);add('syn',pad([53,60,65,69,72,77],1.05,2500,7000,1.2,.01,.04),25.45)
for i in range(8):add('drum',clap()*.5,25.5+i*.125);add('drum',kick(1.0) if i%2==0 else hat(),25.5+i*.125)
# --- 26.5-30 s: logotipo y cierre
sil=np.ones(N);a,b=int(26.46*SR),int(26.58*SR)
for k in('drum','bass','syn','fx','sub'):bus[k][a:]=bus[k][a:]*np.concatenate([np.linspace(1,0,480),np.zeros(N-a-480)])[:,None]
add('fx',impact(2.6,.85,40),26.62);add('fx',blip(1175,.5,.0),26.62)
hit(27.0,1.35,26,3.0);add('syn',pad([38,50,57,62,66,69,74],3.0,3800,500,1.35,.01,2.6),27.0)
add('sub',np.sin(2*np.pi*36.7*tt(3.0))*env(3.0,.01,2.9,1.6)*.75,27.0)
for i,(x,n) in enumerate(((27.75,74),(27.875,81),(28.0,86))):
    tb=tt(1.9);add('syn',(np.sin(2*np.pi*mt(n)*tb)+.4*np.sin(2*np.pi*mt(n)*2.76*tb)*np.exp(-tb*6))*np.exp(-tb*2.6)*.16,x,pan=[-.4,.4,0][i])
# --- mezcla
kt=[4+i*.5 for i in range(8)]+[7+i*.5 for i in range(4)]+[9+i*.5 for i in range(12)]+[19+i*.5 for i in range(4)]+[21+i*.5 for i in range(9)]+[2.45,13,18.25,25.45]
duck=np.ones(N)
for x in kt:
    i=int(x*SR);t=tt(.3);d=1-.62*np.exp(-t*11);n=min(len(d),N-i);duck[i:i+n]=np.minimum(duck[i:i+n],d[:n])
L=int(2.4*SR);ir=rng.randn(L,2)*np.exp(-np.arange(L)/SR*2.9)[:,None];ir=filt(filt(ir,6500),260,'high');ir/=np.sqrt((ir**2).sum(0))
rv=lambda x,g:np.stack([fftconvolve(x[:,c],ir[:,c])[:N] for c in(0,1)],1)*g
syn=filt(bus['syn'],70,'high')*duck[:,None];syn=syn+rv(syn,.34)
drum=bus['drum']+rv(filt(bus['drum'],400,'high'),.16);fx=bus['fx']+rv(filt(bus['fx'],180,'high'),.28)
bass=filt(bus['bass'],32,'high')*(duck**1.3)[:,None]
mx=.82*drum+.78*bass+.62*syn+.60*fx+.75*bus['sub'];mx=filt(mx,26,'high')
# limitador con anticipación
AUT=[(0,.40),(1.0,.36),(2.40,.50),(2.45,.95),(3.3,.62),(4.0,.62),(6.9,.66),(7.0,.85),(8.9,.80),(9.0,.80),(12.9,.92),(13.0,1.05),(14.95,1.0),(15.0,.75),(15.75,.55),(18.2,.62),(18.25,.80),(19.0,.95),(20.95,1.0),(21.0,1.08),(23.45,1.08),(23.5,.72),(25.40,.98),(25.45,1.15),(26.6,.9),(27.0,1.2),(30,1.2)]
aut=np.interp(np.arange(N)/SR,*zip(*AUT))[:,None];mx=mx*aut
from scipy.ndimage import maximum_filter1d,uniform_filter1d
pk=np.abs(mx).max(1);ref=np.percentile(maximum_filter1d(pk,2400)[::240],88);mx*=.80/ref
pk=np.abs(mx).max(1);g=np.minimum(1,.90/np.maximum(uniform_filter1d(maximum_filter1d(pk,1200),1200),1e-6));print('GR max dB %.1f  medio %.2f'%(-20*np.log10(g.min()),-20*np.log10(g).mean()))
mx=np.clip(mx*g[:,None],-.94,.94)*.92
fd=int(.25*SR);mx[-fd:]*=np.linspace(1,0,fd)[:,None]**1.5
wavfile.write(BASE+'/music.wav',SR,(mx*32767).astype(np.int16))
for i in range(30):print(i,'%.1f'%(20*np.log10(np.sqrt((mx[i*SR:(i+1)*SR]**2).mean())+1e-9)),end=' | ')

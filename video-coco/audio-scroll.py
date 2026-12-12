# Música (120 BPM) y efectos de sonido sincronizados con la animación. Salida: audio.wav
import numpy as np, wave, sys
from scipy.signal import butter, sosfilt, fftconvolve

SR = 48000; DUR = 18.0; N = int(SR*DUR)
rng = np.random.default_rng(3)
BPM = 120; BEAT = 60/BPM
t_all = np.arange(N)/SR

def buf(): return np.zeros((N,2))
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x, axis=0)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x, axis=0)
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo,hi], 'band', fs=SR, output='sos'), x, axis=0)
def mtof(m): return 440*2**((m-69)/12)
def put(dst, sig, at, gain=1.0, pan=0.0):
    i = int(at*SR)
    if i >= N: return
    if sig.ndim == 1: sig = np.stack([sig*np.sqrt((1-pan)/2)*1.414, sig*np.sqrt((1+pan)/2)*1.414], 1)
    n = min(len(sig), N-i)
    if i < 0: sig = sig[-i:]; n = min(len(sig), N); i = 0
    dst[i:i+n] += sig[:n]*gain
def env(n, a, d, s=0.0, r=0.0, sus=None):
    tt = np.arange(n)/SR
    e = np.where(tt < a, tt/max(a,1e-4), 1.0)
    dec = np.exp(-(tt-a)/max(d,1e-4))
    e = np.where(tt >= a, s + (1-s)*dec, e)
    return e
def saw(f, n, ph=0.0):
    p = (np.arange(n)*f/SR + ph) % 1.0
    return 2*p - 1

def reverb(x, sec=2.2, wet=0.35):
    n = int(sec*SR); tt = np.arange(n)/SR
    ir = np.stack([rng.standard_normal(n), rng.standard_normal(n)],1) * np.exp(-tt/ (sec/6))[:,None]
    ir = lp(ir, 6000); ir /= np.sqrt((ir**2).sum(0))
    y = np.stack([fftconvolve(x[:,c], ir[:,c])[:len(x)] for c in range(2)],1)
    return x*(1-wet) + y*wet*1.6

# ---------------- Estructura ----------------
DROPS = [(3.0, 9.5), (10.0, 12.9), (13.0, 15.0), (15.5, 17.5)]
def in_drop(t): return any(a <= t < b for a,b in DROPS)

# Acordes por compás (2 s): Am9, Fmaj7, Cadd9, G6
CH = [[57,60,64,67,71],[53,57,60,64,69],[48,55,60,62,64],[55,59,62,64,67]]
ROOT = [45, 41, 48, 43]

# sidechain (bombeo con el bombo)
side = np.ones(N)
for k in range(int(DUR/BEAT)):
    tb = k*BEAT
    if in_drop(tb):
        i = int(tb*SR); n = int(.42*SR); tt = np.arange(n)/SR
        side[i:i+n] = np.minimum(side[i:i+n], 1 - .75*np.exp(-tt/.09))

music = buf()
# Pad
pad = buf()
for bar in range(9):
    t0 = bar*2.0; ch = CH[bar%4] if bar < 8 else CH[0]
    L = 2.6 if bar < 8 else 3.2
    n = int(L*SR)
    for j,m in enumerate(ch):
        for dt,pn in [(-0.08,-.6),(0.0,0),(0.09,.6)]:
            s = saw(mtof(m+dt), n, rng.random())
            e = env(n, .35, 1.0, s=.85) * np.clip((L - np.arange(n)/SR)/.6, 0, 1)
            put(pad, s*e*0.035, t0, pan=pn)
pad = lp(pad, 1800)
# el filtro se abre en la intro
sweep = np.clip(t_all/3.0, .25, 1)[:,None]
pad = pad*sweep + lp(pad, 500)*(1-sweep)
music += pad*side[:,None]*1.0

# Arpegio pluck en corcheas
arp = buf()
pat = [0,2,4,1,3,2,4,3]
for k in range(int(DUR/(BEAT/2))):
    tb = k*BEAT/2
    if tb < 1.0 or tb > 17.5: continue
    if 9.5 <= tb < 10.0 or 15.0 <= tb < 15.5: continue
    bar = int(tb//2); ch = CH[bar%4]
    m = ch[pat[k%8]] + 12
    n = int(.5*SR)
    s = saw(mtof(m), n) + .5*saw(mtof(m+12.04), n)
    s = lp(s*env(n,.003,.16), 3200)
    g = .07 if tb < 3 else .085
    put(arp, s, tb, g, pan=.35*np.sin(k*.9))
music += reverb(arp, 1.6, .4)

# Bajo
bass = buf()
for k in range(int(DUR/(BEAT/2))):
    tb = k*BEAT/2
    if not in_drop(tb): continue
    bar = int(tb//2); r = ROOT[bar%4]
    n = int(.24*SR); tt = np.arange(n)/SR
    s = np.sin(2*np.pi*mtof(r)*tt) + .35*np.sin(2*np.pi*mtof(r+12)*tt) + .25*lp(saw(mtof(r),n), 900)
    put(bass, s*env(n,.005,.18,s=.4)*np.clip((.24-tt)/.03,0,1), tb, .22)
music += bass*side[:,None]

# Batería
def kick():
    n = int(.45*SR); tt = np.arange(n)/SR
    f = 48 + 120*np.exp(-tt/.035)
    s = np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt/.16)
    s += .3*lp(rng.standard_normal(n),3000)*np.exp(-tt/.006)
    return np.tanh(s*1.6)
def clap():
    n = int(.3*SR); tt = np.arange(n)/SR
    nz = bp(rng.standard_normal(n), 900, 4500)
    e = np.exp(-tt/.06) + .6*np.exp(-np.maximum(tt-.012,0)/.01)*(tt>.012)
    return nz*e
def hat(open_=False):
    n = int((.25 if open_ else .06)*SR); tt = np.arange(n)/SR
    return hp(rng.standard_normal(n), 7500)*np.exp(-tt/(.08 if open_ else .015))
drums = buf()
K = kick(); C = clap()
for k in range(int(DUR/(BEAT/4))):
    tb = k*BEAT/4
    if not in_drop(tb): continue
    q = k % 16
    if q % 4 == 0: put(drums, K, tb, .55)
    if q in (4,12): put(drums, C, tb, .22, pan=.05)
    if q % 4 == 2: put(drums, hat(True), tb, .07, pan=.25)
    elif q % 2 == 1: put(drums, hat(), tb, .045, pan=-.3)
# fill de caja antes de cada drop
for st in [2.5, 9.5, 15.0]:
    for j in range(8):
        put(drums, C, st + j*BEAT/8 + (BEAT/8 if st==2.5 else 0)*0, .05 + .02*j)
music += reverb(drums*np.array([1,1]), .9, .12)

# ---------------- Efectos de sonido ----------------
sfx = buf()
def whoosh(dur, f0, f1, rev=False):
    n = int(dur*SR); tt = np.arange(n)/SR
    nz = rng.standard_normal(n); out = np.zeros(n)
    seg = 256
    for i in range(0, n, seg):
        x = i/n; f = f0*(f1/f0)**x
        out[i:i+seg] = bp(nz[max(0,i-1024):i+seg], f*.7, min(f*1.4, 20000))[-len(nz[i:i+seg]):]
    e = np.sin(np.pi*np.clip(tt/dur,0,1))**(1.6)
    if rev: e = (tt/dur)**2.5
    return out*e
def riser(dur):
    n = int(dur*SR); tt = np.arange(n)/SR
    w = whoosh(dur, 300, 9000, rev=True)
    tone = sum(np.sin(2*np.pi*np.cumsum(220*h*(1+tt/dur*1.0))/SR) for h in (1,1.5,2))*(tt/dur)**3*.12
    return w + tone
def impact():
    n = int(2.4*SR); tt = np.arange(n)/SR
    f = 38 + 70*np.exp(-tt/.08)
    s = np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt/.7)
    s += .5*lp(rng.standard_normal(n), 1200)*np.exp(-tt/.25)
    s += .25*hp(rng.standard_normal(n), 5000)*np.exp(-tt/.5)
    return np.tanh(s*1.4)
def chime(notes, spread=.06, dec=1.4):
    n = int(2.5*SR); tt = np.arange(n)/SR; out = np.zeros(n)
    for j,m in enumerate(notes):
        d = int(j*spread*SR); f = mtof(m)
        s = (np.sin(2*np.pi*f*tt) + .4*np.sin(2*np.pi*f*2.76*tt)*np.exp(-tt/.2) + .2*np.sin(2*np.pi*f*5.4*tt)*np.exp(-tt/.08))*np.exp(-tt/dec)
        out[d:] += s[:n-d]
    return out*.25
def sparkle(dur=1.2, cnt=18):
    n = int(dur*SR); out = np.zeros(n)
    for j in range(cnt):
        st = int(rng.random()*dur*.7*SR); f = mtof(84 + rng.integers(0,20)); m = int(.35*SR); tt = np.arange(m)/SR
        s = np.sin(2*np.pi*f*tt)*np.exp(-tt/.08)*(.4+.6*rng.random())
        e = min(m, n-st); out[st:st+e] += s[:e]
    return out*.12
def pop(f=900):
    n = int(.16*SR); tt = np.arange(n)/SR
    fr = f*(1+1.2*np.exp(-tt/.012))
    return np.sin(2*np.pi*np.cumsum(fr)/SR)*np.exp(-tt/.04)*.5
def click():
    n = int(.05*SR); tt = np.arange(n)/SR
    return (hp(rng.standard_normal(n), 2000)*np.exp(-tt/.004) + np.sin(2*np.pi*2400*tt)*np.exp(-tt/.01))*.4
def thud():
    n = int(.6*SR); tt = np.arange(n)/SR
    f = 70 + 140*np.exp(-tt/.03)
    return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt/.18)

# Intro: el logo entra con un barrido
put(sfx, impact(), 0.0, .5)
put(sfx, whoosh(1.2, 400, 3500), 0.15, .2, pan=-.3)
put(sfx, sparkle(1.0, 10), 0.2, .5)
put(sfx, pop(520), 0.95, .4, pan=.6); put(sfx, thud(), 0.95, .25, pan=.6)
put(sfx, whoosh(.5, 2000, 6000), 1.1, .12)
put(sfx, chime([81,85,88,93], .05, 1.6), 1.5, .55)
put(sfx, sparkle(1.2, 22), 1.55, 1.0)
put(sfx, riser(.8), 2.2, .28)
put(sfx, whoosh(.5, 800, 6000, rev=True), 2.55, .22)
put(sfx, impact(), 3.0, .85)
# Escena 2: teléfono, texto, cubo y CTA
put(sfx, whoosh(.9, 2500, 300), 3.0, .32, pan=.5)
put(sfx, whoosh(.7, 600, 3000), 3.7, .14, pan=-.2)
put(sfx, pop(1100), 4.05, .55, pan=-.4); put(sfx, chime([88], dec=.4), 4.05, .25, pan=-.4)
put(sfx, whoosh(.6, 1500, 7000), 4.3, .08, pan=-.4)
for j in range(4): put(sfx, click(), 3.3 + j*.11, .1, pan=-.5)
for tt in [4.22, 4.84, 5.46]: put(sfx, whoosh(.35, 1200, 5000), tt, .1, pan=.6)
put(sfx, whoosh(.6, 300, 4000), 6.05, .34, pan=.6)
put(sfx, sparkle(.7, 10), 6.15, .4, pan=.6)
# Escena 3: luz crema, frases y precio
for i,tt in enumerate([7.5, 8.3, 9.1]): put(sfx, whoosh(.45, 3000, 600), tt, .16, pan=[-.6,-.5,-.6][i])
put(sfx, pop(950), 7.9, .55, pan=.3); put(sfx, chime([93], dec=.5), 7.9, .25, pan=.3)
put(sfx, whoosh(.9, 500, 2500), 8.25, .14, pan=.7)
put(sfx, riser(.9), 9.0, .3)
put(sfx, whoosh(.55, 300, 5000), 9.6, .3)
put(sfx, impact(), 10.0, .75)
# Escena 4: carrusel
put(sfx, whoosh(.8, 4000, 500), 10.0, .3)
put(sfx, pop(700), 11.0, .45, pan=.5)
put(sfx, whoosh(.4, 1500, 6000), 11.25, .2, pan=.5)
put(sfx, pop(1400), 11.8, .4, pan=.6)
put(sfx, pop(1200), 11.7, .5); put(sfx, chime([84, 91], .07, .5), 11.72, .3)
put(sfx, chime([86], dec=.4), 12.0, .25, pan=-.4)
put(sfx, whoosh(.65, 400, 4500), 12.55, .38, pan=.4)
# Escena 5: agenda
put(sfx, whoosh(.6, 300, 3500), 12.65, .25, pan=.4)
for j in range(14): put(sfx, click(), 13.78 + j*.07, .08, pan=-.4)
for tt in [13.75, 14.1, 14.42]: put(sfx, click(), tt, .9, pan=.4); put(sfx, pop(1500), tt, .15, pan=.4)
put(sfx, chime([84,88,91,96], .06, 1.2), 14.5, .6, pan=.3)
put(sfx, sparkle(1.0, 14), 14.52, .7, pan=.3)
put(sfx, thud(), 14.6, .4, pan=-.5); put(sfx, pop(800), 14.6, .25, pan=-.5)
put(sfx, riser(.75), 14.75, .3)
put(sfx, whoosh(.45, 500, 7000, rev=True), 15.05, .3)
put(sfx, impact(), 15.5, .9)
put(sfx, sparkle(1.4, 30), 15.5, 1.1)
# Escena 6: cierre
put(sfx, pop(600), 15.9, .35, pan=.6)
put(sfx, pop(800), 16.45, .5); put(sfx, chime([93], dec=.6), 16.45, .25)
for i,tt in enumerate([16.65, 16.8, 16.95]): put(sfx, pop(1000+i*180), tt, .35, pan=[-.5,0,.5][i])
put(sfx, sparkle(.9, 14), 17.0, .8)
put(sfx, whoosh(.6, 1500, 9000), 17.0, .12)
put(sfx, chime([69,76,81,84,88], .04, 2.0), 17.5, .5)

sfx = reverb(sfx, 1.8, .22)

mix = music*0.9 + sfx*0.9
# fundido final
fade = np.clip((DUR - t_all)/0.45, 0, 1)[:,None]
mix *= fade
# limitador suave
mix = hp(mix, 25)
peak = np.max(np.abs(mix)); mix = mix/peak*1.25
mix = np.tanh(mix)*0.89
pcm = (mix*32767).astype(np.int16)
with wave.open(sys.argv[1] if len(sys.argv)>1 else 'audio.wav','wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('ok', peak)

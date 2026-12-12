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
DROPS = [(3.0, 6.0), (6.5, 9.6), (10.0, 12.5), (13.0, 15.0), (15.5, 17.5)]
def in_drop(t): return any(a <= t < b for a,b in DROPS)

# Acordes por compás (2 s): Dmaj9, Bm11, Gmaj9, A6/9
CH = [[50,54,57,61,64],[47,50,54,57,64],[43,50,54,57,59],[45,52,54,57,61]]
ROOT = [38, 35, 43, 45]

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
    if 6.0 <= tb < 6.5 or 9.6 <= tb < 10.0 or 12.5 <= tb < 13.0 or 15.0 <= tb < 15.5: continue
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

def glitch(dur=.3, seed=0):
    n = int(dur*SR); g = np.random.default_rng(seed)
    x = np.zeros(n); k = 0
    while k < n:
        L = int(g.uniform(.008,.04)*SR); f = g.uniform(300, 3000)
        seg = np.sign(np.sin(2*np.pi*f*np.arange(L)/SR)) * g.uniform(.3,1) if g.random() < .5 else g.standard_normal(L)*g.uniform(.2,.8)
        if g.random() < .25: seg = seg*0
        x[k:k+L] = seg[:max(0,min(L,n-k))]; k += L
    x = np.round(x*6)/6
    return hp(x, 200)*np.clip((dur - np.arange(n)/SR)/.04, 0, 1)

# Intro: logo de NUVO
put(sfx, impact(), 0.0, .45)
put(sfx, whoosh(1.6, 300, 4000), 0.05, .22, pan=-.5)
put(sfx, glitch(.25, 1), 0.35, .12)
put(sfx, chime([74,78,81,85,88], .05, 1.6), 1.15, .5)
put(sfx, sparkle(1.2, 22), 1.3, 1.0)
for i,tt in enumerate([1.0,1.09,1.18,1.27]): put(sfx, click(), tt, .35, pan=-.3+i*.2)
put(sfx, riser(.8), 2.2, .28)
put(sfx, whoosh(.5, 800, 6000, rev=True), 2.55, .22)
put(sfx, impact(), 3.0, .85)
# Escena 2: portada
put(sfx, whoosh(.9, 2500, 300), 3.0, .3, pan=.5)
put(sfx, sparkle(.9, 12), 3.3, .4, pan=-.4)
put(sfx, pop(1100), 4.25, .5, pan=-.4); put(sfx, chime([86], dec=.4), 4.25, .22, pan=-.4)
put(sfx, pop(1300), 4.4, .45, pan=-.2)
for j in range(9): put(sfx, click(), 4.65 + j*.075, .16, pan=-.3)
put(sfx, glitch(.45, 2), 6.05, .32)
put(sfx, whoosh(.5, 400, 5000), 6.1, .25)
# Escena 3: servicios que se arman solos
put(sfx, glitch(.25, 3), 6.32, .2)
for i in range(6):
    t0 = 6.75 + i*.27; pn = [-.5,0,.5][i%3]
    put(sfx, whoosh(.35, 1500, 5000), t0-.15, .07, pan=pn)
    put(sfx, glitch(.12, 10+i), t0+.28, .1, pan=pn)
    put(sfx, click(), t0+.45, .8, pan=pn); put(sfx, pop(900+i*120), t0+.45, .3, pan=pn)
put(sfx, whoosh(.6, 600, 7000), 9.0, .25)
put(sfx, riser(.6), 9.35, .25)
put(sfx, whoosh(.55, 300, 5000), 9.62, .3)
put(sfx, impact(), 10.0, .8)
# Escena 4: cerebro y ADN
put(sfx, glitch(.4, 4), 10.0, .3)
put(sfx, whoosh(.8, 5000, 500, rev=True), 10.15, .18)
put(sfx, pop(700), 10.9, .35, pan=-.6); put(sfx, pop(950), 11.0, .35, pan=.6)
put(sfx, glitch(.15, 5), 11.35, .22)
put(sfx, whoosh(1.0, 300, 2500), 11.85, .22)
put(sfx, glitch(.12, 6), 12.0, .18)
put(sfx, chime([62,69,74], .08, 1.0), 12.15, .3)
put(sfx, whoosh(.5, 600, 8000), 12.55, .35)
# Escena 5: precio y WhatsApp
put(sfx, whoosh(.6, 300, 3500), 12.65, .22, pan=-.3)
put(sfx, whoosh(.6, 300, 3500), 12.8, .2, pan=.5)
for tt in [13.4, 13.52, 13.64, 13.78]: put(sfx, click(), tt, .55, pan=-.1)
put(sfx, chime([81,85,88], .05, .7), 13.9, .35, pan=-.1)
put(sfx, click(), 14.42, .9, pan=-.1); put(sfx, pop(1500), 14.42, .15)
put(sfx, whoosh(.25, 2000, 7000), 14.48, .15, pan=.5); put(sfx, pop(1200), 14.52, .4, pan=.5)
put(sfx, pop(900), 15.0, .4, pan=.5); put(sfx, pop(1000), 15.22, .35, pan=.5)
put(sfx, riser(.75), 14.75, .28)
put(sfx, whoosh(.45, 500, 7000, rev=True), 15.05, .3)
put(sfx, impact(), 15.5, .9)
put(sfx, sparkle(1.4, 30), 15.5, 1.1)
# Escena 6: cierre en el cielo
put(sfx, chime([86], dec=.6), 15.65, .25)
put(sfx, pop(800), 16.5, .5); put(sfx, chime([90], dec=.6), 16.5, .25)
put(sfx, sparkle(.9, 14), 16.55, .7)
for i,tt in enumerate([16.75, 16.88, 17.01]): put(sfx, pop(1000+i*180), tt, .35, pan=[-.5,0,.5][i])
put(sfx, chime([62,69,74,78,81], .04, 2.0), 17.4, .5)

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

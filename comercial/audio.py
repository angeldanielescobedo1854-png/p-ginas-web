"""Musica original + diseno sonoro sintetizados. 120 BPM: 1 golpe = 12 fotogramas = 0.5 s. Sin voz."""
import sys, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve
SR = 48000; DUR = 29.; N = int(SR*DUR); rs = np.random.RandomState(3); FR = SR//24
B = {k: np.zeros((N+SR*4, 2)) for k in ('drums', 'bass', 'mus', 'fx', 'rev')}
t_ = lambda d: np.arange(int(d*SR))/SR
def filt(x, lo=None, hi=None, o=2):
    if lo and hi: s = butter(o, [lo, hi], 'band', fs=SR, output='sos')
    elif lo: s = butter(o, lo, 'high', fs=SR, output='sos')
    else: s = butter(o, hi, 'low', fs=SR, output='sos')
    return sosfilt(s, x)
def sweep(x, f0, f1, q=1.2, band=False):
    """Filtro con barrido (SVF por bloques)."""
    n = len(x); fc = np.geomspace(f0, f1, n) if np.isscalar(f1) else f1; g = np.tan(np.pi*np.minimum(fc, 20000)/SR); k = 1/q; y = np.empty(n); a = b = 0.
    for i in range(n):
        gi = g[i]; h = 1/(1+gi*(gi+k)); v1 = h*(a+gi*(x[i]-b)); v2 = b+gi*v1; a = 2*v1-a; b = 2*v2-b; y[i] = v1 if band else v2
    return y
def put(bus, x, f, g=1., pan=0., rev=0.):
    """f en fotogramas."""
    i = int(round(f*FR)); x = np.asarray(x)
    if x.ndim == 1: x = np.stack([x*np.cos((pan+1)*np.pi/4), x*np.sin((pan+1)*np.pi/4)], 1)*1.2
    if i < 0: x = x[-i:]; i = 0
    e = min(len(B[bus]), i+len(x)); B[bus][i:e] += x[:e-i]*g
    if rev: B['rev'][i:e] += x[:e-i]*g*rev
hz = lambda m: 440*2**((m-69)/12)
def adsr(n, a=.003, d=.2, s=0., r=.02):
    t = np.arange(n)/SR; e = np.minimum(t/a, 1)*(s+(1-s)*np.exp(-np.maximum(t-a, 0)/d)); k = min(n, int(r*SR)); e[-k:] *= np.linspace(1, 0, k); return e
saw = lambda f, t, ph=0.: sum(np.sin(2*np.pi*f*k*t+ph*k)/k for k in range(1, int(min(28, 15000/f))+1))*.6
# ---------------------------------------------------------------- instrumentos
def kick():
    t = t_(.38); f = 47+130*np.exp(-t/.022); return np.tanh(2.0*np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/.14))+.35*filt(rs.randn(len(t)), 2500)*np.exp(-t/.004)
def clap():
    t = t_(.30); e = sum(np.where(t >= d, np.exp(-(t-d)/.009), 0) for d in (0, .011, .022))*.6+np.where(t > .03, np.exp(-(t-.03)/.085), 0); return filt(rs.randn(len(t)), 900, 6500)*e*1.3
def hat(d=.03): t = t_(d*6); return filt(rs.randn(len(t)), 8200)*np.exp(-t/d)
def shaker(): t = t_(.09); return filt(rs.randn(len(t)), 5200, 12000)*np.sin(np.pi*t/.09)**2
def tom(f): t = t_(.35); return np.sin(2*np.pi*np.cumsum(f*(1+.6*np.exp(-t/.03)))/SR)*np.exp(-t/.13)
_c = {}
def bass(m, d=.2, br=1.):
    k = ('b', m, d, br)
    if k not in _c: t = t_(d); f = hz(m); x = saw(f, t)+.5*np.sign(np.sin(2*np.pi*f*t))*.5; _c[k] = np.tanh(1.7*sweep(x, 200, 200+(1700*br)*np.exp(-t/.07), 2.2))*.55*adsr(len(t), .002, .3, .5)+.65*np.sin(2*np.pi*f*t)*adsr(len(t), .002, .4, .6)
    return _c[k]
def stab(ms, d=.22, fc=4200):
    k = ('s', tuple(ms), d, fc)
    if k not in _c:
        t = t_(d); L = R = 0
        for m in ms:
            for j, c in enumerate((-.10, -.04, .05, .11)): x = saw(hz(m+c), t, j*1.7); L = L+x*(1 if j % 2 else .5); R = R+x*(.5 if j % 2 else 1)
        e = adsr(len(t), .003, d*.5, .15); _c[k] = np.stack([filt(L*e, hi=fc), filt(R*e, hi=fc)], 1)/len(ms)*.55
    return _c[k]
def marimba(m): 
    if ('m', m) not in _c: t = t_(.45); f = hz(m); _c[('m', m)] = np.sin(2*np.pi*f*t)*np.exp(-t/.16)+.35*np.sin(2*np.pi*f*3.93*t)*np.exp(-t/.035)+.12*np.sin(2*np.pi*f*9.2*t)*np.exp(-t/.012)
    return _c[('m', m)]
def keys(m, d=1.6): t = t_(d); f = hz(m); return np.sin(2*np.pi*f*t+1.4*np.exp(-t/.25)*np.sin(2*np.pi*f*t))*np.exp(-t/.7)*np.minimum(t/.004, 1)*(1+.15*np.sin(2*np.pi*5*t))
# ---------------------------------------------------------------- efectos
def whoosh(d=.5, f0=300, f1=5000, peak=.7):
    t = t_(d); u = t/d; e = np.where(u < peak, (u/peak)**2.2, np.maximum(0, 1-(u-peak)/(1-peak))**1.5); fc = f0*(f1/f0)**np.where(u < peak, u/peak, 1-.5*(u-peak)/(1-peak)); m = sweep(rs.randn(len(t)), 0, fc, 1.6, True)*e; p = np.linspace(-.8, .8, len(t)); return np.stack([m*np.cos((p+1)*np.pi/4), m*np.sin((p+1)*np.pi/4)], 1)*1.5
def impact(big=1.):
    t = t_(1.4*big); f = 36+95*np.exp(-t/.05); return np.tanh(1.8*np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/(.34*big)))+.5*filt(rs.randn(len(t)), 150, 3200)*np.exp(-t/.07)+.12*filt(rs.randn(len(t)), 5000)*np.exp(-t/(.35*big))
def riser(d, f0=200, f1=9000): t = t_(d); u = t/d; n = sweep(rs.randn(len(t)), f0, f1, 2.5, True)*u**2; return n*.9+.22*saw(1, t*0)*0+.18*np.sin(2*np.pi*np.cumsum(110*2**(u*2.5))/SR)*u**2*(.6+.4*np.sign(np.sin(2*np.pi*np.cumsum(8+20*u)/SR)))
def crunch(n=16, d=.16):
    x = np.zeros(int((d+.05)*SR))
    for _ in range(n): i = int(rs.uniform(0, d)**1.0*SR); k = int(rs.uniform(.002, .008)*SR); g = rs.randn(k)*np.exp(-np.arange(k)/k*4); x[i:i+k] += g[:len(x)-i]*rs.uniform(.3, 1)*np.exp(-i/SR/.09)
    return filt(x, 1100, 9500)*1.6
def sizzle(d): n = int(d*SR); x = filt(rs.randn(n), 4500, 13000)*.10; g = np.zeros(n); g[rs.randint(0, n, int(d*170))] = rs.uniform(.3, 1, int(d*170)); x += filt(fftconvolve(g, rs.randn(220)*np.exp(-np.arange(220)/40))[:n], 2800)*.33; return x*np.minimum(1, np.minimum(np.arange(n), n-np.arange(n))/(.08*SR))
def pour(d):
    n = int(d*SR); x = filt(rs.randn(n), 400, 2600)*.16*(.8+.2*np.sin(np.arange(n)/SR*60)); 
    for _ in range(int(d*75)): f = rs.uniform(420, 1500); tt = t_(.045); i = rs.randint(0, n-len(tt)); x[i:i+len(tt)] += np.sin(2*np.pi*np.cumsum(f*(1+9*tt))/SR)*np.sin(np.pi*tt/.045)*.14
    return x+filt(rs.randn(n), 7500)*.05*np.linspace(.3, 1, n)
def clink(f=2700): t = t_(.4); return sum(a*np.sin(2*np.pi*f*r*t)*np.exp(-t/dd) for r, a, dd in ((1, 1, .09), (1.51, .6, .06), (2.37, .5, .04), (3.9, .25, .02)))*.5
def spark(): t = t_(.9); return sum(np.sin(2*np.pi*hz(m)*t)*np.where(t > i*.045, np.exp(-(t-i*.045)/.12), 0) for i, m in enumerate((86, 90, 93, 98, 102)))*.2
def buzz(d=.3): t = t_(d); return filt(np.sign(np.sin(2*np.pi*120*t)), 300, 5000)*(rs.rand(len(t)//1200+1).repeat(1200)[:len(t)] > .45)*.25

# ================================================================ MUSICA — Re mayor, Em9 | A13 | Dmaj9 | Bm7
CH = [((52, 28+12), (64, 67, 71, 74, 78)), ((45, 33), (61, 64, 67, 71, 78)), ((50, 38), (61, 66, 69, 73, 76)), ((47, 35), (62, 66, 69, 74, 78))]
BL = [(0, 0, .20), (1.5, 0, .12), (2.5, 12, .10), (3, 0, .16), (4.5, 7, .12), (5.5, 10, .10), (6, 12, .14), (7, 7, .12)]   # corcheas, intervalo, duracion
ST = [0, 3, 6]                                                                                                            # corcheas del compas
RIFF = [(0, 78), (1, 81), (3, 83), (4, 81), (6, 78), (7, 76), (9, 78), (11, 74), (12, 76), (14, 78)]                        # semicorcheas
def bar(f0, i, drums=1., bs=1., st=1., riff=1., hats=1., br=1., fc=4200, end=48):
    (r, r2), c = CH[i % 4]; K = lambda f: f < end
    if drums:
        for b in range(4):
            if K(b*12): put('drums', kick(), f0+b*12, .95*drums); KT.append(f0+b*12)
            if b % 2 and K(b*12): put('drums', clap(), f0+b*12, .52*drums, rev=.18)
    if hats:
        for s in range(16):
            if K(s*3): put('drums', hat(.055 if s % 4 == 2 else .018), f0+s*3+(.35 if s % 2 else 0), (.30 if s % 4 == 2 else .15)*hats, .25 if s % 2 else -.2)
    if bs:
        for p, iv, d in BL:
            if K(p*6): put('bass', bass(r2+iv-(iv == 10)*0, d*1.25, br), f0+p*6, .62*bs)
    if st:
        for p in ST:
            if K(p*6): put('mus', stab(c, .26 if p else .34, fc), f0+p*6, .62*st, rev=.25)
    if riff:
        for p, m in RIFF:
            if K(p*3): put('mus', marimba(m+(-1 if i % 4 == 1 and m == 74 else 0)), f0+p*3, .27*riff, .4*np.sin(p), rev=.3)
KT = []
# E1: pulso y revelado
t = t_(4.0); put('mus', (np.sin(2*np.pi*36.7*t)+.5*np.sin(2*np.pi*55*t))*np.minimum(t/2, 1)*.20*np.minimum(1, (4-t)/.2), 0)
put('fx', tom(62), 12, .5, rev=.4); put('fx', riser(.95), 1, .28); put('fx', impact(1.), 24, .8, rev=.35); put('fx', spark(), 24, .5, rev=.6); put('mus', stab(CH[2][1], 1.6, 2200), 24, .55, rev=.5)
for f in (36, 48): put('drums', kick(), f, .8); put('mus', stab(CH[2][1], .4, 2600), f, .38, rev=.5)
for k in range(8): put('drums', hat(.02), 36+k*3, .06+.02*k)
put('fx', whoosh(.68, 200, 7000, .82), 51, .95, rev=.2); put('fx', impact(1.), 66, .85, rev=.3); put('fx', impact(1.3), 72, 1., rev=.35); put('mus', stab(CH[1][1], .3), 66, .7, rev=.4); put('mus', stab(CH[1][1], .9), 72, .8, rev=.4)
for k in range(8): put('drums', clap(), 84+k*1.5, .12+.045*k)
put('fx', riser(.5, 500, 11000), 84, .6)
# E2
bar(96, 0); bar(144, 1, end=12); put('fx', impact(1.), 96, .9, rev=.3)
put('fx', sizzle(1.5), 156, .85); put('fx', whoosh(.3), 150, .55); put('fx', whoosh(.3), 169, .5); put('fx', whoosh(.35), 186, .7)
for f, m in ((156, 33), (162, 45), (168, 33), (174, 33), (180, 43), (186, 45)): put('bass', bass(m, .22, .35), f, .6)
for f in (156, 174): put('drums', kick(), f, .85); KT.append(f)
for k in range(12): put('mus', marimba([78, 81, 83, 86][k % 4]), 156+k*3, .20, rev=.5, pan=.5*(-1)**k)
for i in range(11): put('fx', tom(95+i*12), 195+i*1.72, .34, pan=-.4+.08*i); put('fx', crunch(5, .05), 195+i*1.72, .22)
for f in (192, 204): put('drums', kick(), f, .9); KT.append(f)
put('bass', bass(38, .3), 192, .5); put('fx', impact(.8), 204, .5); put('fx', impact(.8), 210, .55); put('fx', impact(1.3), 216, 1., rev=.35); put('fx', crunch(26, .2), 216, .8); put('mus', stab(CH[2][1], .8), 216, .85, rev=.4); put('fx', riser(.5, 300, 6000), 204, .35)
for p in range(4): put('drums', kick() if p % 2 == 0 else clap(), 216+p*6, .8 if p % 2 == 0 else .45)
put('bass', bass(38, .35), 216, .6); put('bass', bass(45, .15), 228, .55); put('bass', bass(47, .15), 234, .55); put('fx', whoosh(.4), 231, .8)
# E3
bar(240, 0, hats=1.1); bar(288, 1, hats=1.1); put('fx', impact(.8), 244, .6); put('fx', whoosh(.5, 400, 9000, .35), 250, .8)
for k in range(20): put('fx', crunch(7, .06), 252+k*1.7+rs.uniform(-.4, .4), .22*np.exp(-k/14), pan=rs.uniform(-.8, .8))
for f in (289, 300, 312): put('fx', crunch(24, .17), f, .85); put('fx', impact(.7), f, .5)
for i in range(5): put('fx', whoosh(.30, 700, 5000, .5), 288+i*9, .32)
put('fx', whoosh(.4), 329, .8)
# E4
bar(336, 2, br=1.4); bar(384, 3, br=1.4); bar(432, 0, br=1.5, end=36)
for f in (336, 354, 384, 402, 432, 444, 462): put('fx', whoosh(.36, 400, 8000, .75), f-6.5, .62); put('fx', impact(.7), f, .55, rev=.2)
put('fx', sizzle(1.2), 354, .8); put('fx', pour(1.0), 402, 1.0)
for i in range(6): put('fx', clink(2300+260*(i % 4)), 407+i*2.4, .34, pan=rs.uniform(-.4, .5), rev=.3)
for i in range(16): put('fx', crunch(5, .05), 430+i*.85, .30, pan=rs.uniform(-.8, .8))
put('fx', riser(.42, 600, 10000), 444, .4); put('fx', spark(), 454, .55, rev=.5)
for k in range(6): put('drums', tom(90+22*k), 468+k*2, .4, pan=-.5+.2*k)
# E5: calido
for i, b0 in enumerate((480, 528)):
    bar(b0, i+2, drums=.72, st=0, riff=.8, hats=.0, bs=.8, br=.5)
    for s in range(16): put('drums', shaker(), b0+s*3, .16+.07*(s % 4 == 2), .3)
    for p in (0, 3, 6): [put('mus', keys(m, 1.2), b0+p*6, .085, pan=.3*np.sin(j*2), rev=.4) for j, m in enumerate(CH[(i+2) % 4][1])]
put('fx', whoosh(.5), 473, .7)
for f in (484, 488, 492, 497, 502, 507, 512, 517, 522): put('fx', tom(120), f, .24, pan=.5*(-1)**f)
for f, g in ((526, .55), (538, .6)): put('fx', buzz(.33), f, .5); put('fx', impact(.7), f+7, g, rev=.3); put('fx', spark(), f+7, .35, rev=.5)
# E6
put('fx', whoosh(.5), 568, .7); put('fx', impact(1.), 576, .9, rev=.3); bar(576, 0, hats=1.1, br=1.4); put('fx', whoosh(1.2, 300, 3500, .6), 582, .5)
for k in range(12): put('drums', clap(), 624+k*1.7, .08+.035*k)
for k in range(4): put('drums', kick(), 624+k*6, .8)
put('mus', stab(CH[1][1], 1.0, 3000), 624, .5, rev=.3); put('fx', riser(1.0, 250, 12000), 624, .75); put('bass', bass(33, .9, .8), 624, .5)
# firma sonora propia: mordida + "nom-bo" (dos notas) + acorde
put('fx', impact(1.5), 648, 1.05, rev=.4); put('fx', crunch(34, .24), 648, 1.); put('mus', stab(CH[2][1], .9), 648, .85, rev=.4)
for i, (f, m) in enumerate(((660, 69), (663, 73), (666, 76))): put('mus', marimba(m), f, .5, rev=.5)
for f, ms in ((672, (57, 69, 73)), (678, (50, 62, 66, 69, 74, 78, 81))):
    put('drums', kick(), f, .9); put('mus', stab(ms, .25 if f == 672 else 1.5, 5000), f, .8, rev=.5); [put('mus', marimba(m+12), f, .22, rev=.6) for m in ms]
put('bass', bass(45, .2), 672, .6); put('bass', bass(38, .8), 678, .7); put('fx', crunch(18, .12), 678, .55); put('fx', spark(), 678, .5, rev=.8)
# ================================================================ MEZCLA
duck = np.ones(N+SR*4)
for f in KT: i = int(f*FR); n = int(.24*SR); duck[i:i+n] = np.minimum(duck[i:i+n], .32+.68*np.linspace(0, 1, n)**.7)
ir = rs.randn(int(1.5*SR), 2)*np.exp(-np.arange(int(1.5*SR))/SR/.32)[:, None]; ir = np.stack([filt(ir[:, k], 300, 7000) for k in (0, 1)], 1); ir /= np.sqrt((ir**2).sum(0))
wet = np.stack([fftconvolve(B['rev'][:, k], ir[:, k])[:N+SR*4] for k in (0, 1)], 1)
x = B['drums']*.95+(B['bass']*.95+B['mus']*.85+wet*.45)*duck[:, None]+B['fx']*.62; x = x[:N]; x = np.stack([filt(x[:, k], 28) for k in (0, 1)], 1); x = np.tanh(x*.62)/np.tanh(1.)
fo = int(.35*SR); x[-fo:] *= np.linspace(1, 0, fo)[:, None]**1.5; x /= abs(x).max()/.92; sf.write(sys.argv[1], x, SR, subtype='PCM_24'); print('ok', x.shape, 'rms', np.sqrt((x**2).mean()))
for a in range(0, 29, 1): print(a, round(20*np.log10(np.sqrt((x[a*SR:(a+1)*SR]**2).mean())+1e-9), 1), end=' | ')

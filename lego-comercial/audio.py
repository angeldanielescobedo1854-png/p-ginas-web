"""Banda sonora original sintetizada (120 BPM, Re mayor) + foley de piezas sincronizado con events/*.json.
Uso: python audio.py <carpeta con ev_*.json> <salida.wav>"""
import numpy as np, sys, json, glob, os
from numba import njit
from scipy.signal import butter, sosfilt, fftconvolve
import soundfile as sf
SR = 48000; DUR = 708/24+.0; N = int(DUR*SR); rng = np.random.default_rng(1); FR = SR/24
T = lambda n: np.arange(n)/SR
def hz(m): return 440*2**((m-69)/12)
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, min(hi, SR*.49)], 'band', fs=SR, output='sos'), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
@njit(cache=True)
def svf(x, fc, q):
    y = np.empty_like(x); a = 0.; b = 0.
    for i in range(len(x)):
        g = np.tan(np.pi*min(fc[i], 21000.)/48000.); k = 1/q; h = 1/(1+g*(g+k)); v3 = x[i]-b; v1 = h*(a+g*v3); v2 = b+g*v1; a = 2*v1-a; b = 2*v2-b; y[i] = v2
    return y
def saw(f, n, ph=None):
    t = ((np.cumsum(np.full(n, f/SR)) if np.isscalar(f) else np.cumsum(f/SR))+(rng.random() if ph is None else ph)) % 1; d = (f if np.isscalar(f) else f)/SR; y = 2*t-1
    m = t < d; u = np.where(m, t/d, 0); y = y-np.where(m, u+u-u*u-1, 0); m = t > 1-d; u = np.where(m, (t-1)/d, 0); return y-np.where(m, u*u+u+u+1, 0)
def adsr(n, a, d, s, r):
    e = np.ones(n)*s; A = max(1, int(a*SR)); D = max(1, int(d*SR)); R = max(1, int(r*SR)); e[:A] = np.linspace(0, 1, A)[:n]; k = min(n, A+D)-A
    if k > 0: e[A:A+k] = s+(1-s)*np.exp(-4*np.arange(k)/D)
    R = min(R, n); e[-R:] *= np.linspace(1, 0, R)**1.5; return e
class Bus:
    def __init__(s): s.x = np.zeros((N+SR*4, 2))
    def add(s, t, y, g=1., pan=0.):
        i = int(round(t*SR));
        if y.ndim == 1: y = np.stack([y*np.cos((pan+1)*np.pi/4)*1.414, y*np.sin((pan+1)*np.pi/4)*1.414], 1)
        if i < 0: y = y[-i:]; i = 0
        n = min(len(y), len(s.x)-i)
        if n > 0: s.x[i:i+n] += y[:n]*g
def reverb(x, t=1.8, pre=.02, bright=7000, seed=3):
    r = np.random.default_rng(seed); n = int(t*SR); ir = r.standard_normal((n, 2))*np.exp(-6.9*np.arange(n)/n)[:, None]; ir = np.stack([hp(lp(ir[:, c], bright), 220) for c in (0, 1)], 1); ir /= np.sqrt((ir**2).sum(0)); ir = np.concatenate([np.zeros((int(pre*SR), 2)), ir])
    return np.stack([fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in (0, 1)], 1)

# ------------------------------------------------ batería
def kick(g=1): n = int(.42*SR); t = T(n); f = 46+150*np.exp(-t*38)+400*np.exp(-t*260); return np.tanh(1.7*np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*8.5))*g+.25*hp(rng.standard_normal(n), 3000)*np.exp(-t*420)
def clap():
    n = int(.32*SR); t = T(n); x = bp(rng.standard_normal(n), 900, 6500); e = sum(np.where(t >= d, np.exp(-(t-d)*(190 if d < .025 else 24)), 0) for d in (0, .011, .022, .03)); return x*e*.8
def snare(): n = int(.26*SR); t = T(n); return (hp(rng.standard_normal(n), 1400)*np.exp(-t*21)*.55+np.sin(2*np.pi*(185*t+18*np.exp(-t*60)*.1))*np.exp(-t*26)*.7)
def hat(d=.04): n = int(max(.05, d*5)*SR); t = T(n); return hp(rng.standard_normal(n), 8200, 4)*np.exp(-t/d)*.6
def taiko(f=68, d=1.1): n = int(d*2*SR); t = T(n); return np.tanh(1.8*(np.sin(2*np.pi*np.cumsum(f*(1+1.1*np.exp(-t*24)))/SR)*np.exp(-t*4.2/d)+.5*np.sin(2*np.pi*f*1.59*t)*np.exp(-t*9)+.45*lp(rng.standard_normal(n), 900)*np.exp(-t*30)))
def crash(d=2.2): n = int(d*SR); t = T(n); x = hp(rng.standard_normal((n, 2)).T, 4200).T; return x*(np.exp(-t*2.4)*.5+np.exp(-t*18)*.6)[:, None]
def boom(d=2.6): n = int(d*SR); t = T(n); return np.tanh(2.2*np.sin(2*np.pi*np.cumsum(34+70*np.exp(-t*7))/SR)*np.exp(-t*1.9))+.6*lp(rng.standard_normal(n), 420)*np.exp(-t*7)
def riser(d, f0=300, f1=9000): n = int(d*SR); u = np.linspace(0, 1, n); return np.stack([svf(rng.standard_normal(n), f0*(f1/f0)**u, 2.2) for _ in (0, 1)], 1)*(u**2.1)[:, None]*.5
def tone_rise(d, m0, m1): n = int(d*SR); u = np.linspace(0, 1, n); f = hz(m0+(m1-m0)*u**1.3); return sum(saw(f*k, n) for k in (.996, 1, 1.005))/3*u**1.6
def whoosh(d=.6, f0=300, f1=3500, pk=.55): n = int(d*SR); u = np.linspace(0, 1, n); e = np.where(u < pk, (u/pk)**2.2, ((1-u)/(1-pk))**1.6); f = f0+(f1-f0)*e; p = np.linspace(-.8, .8, n)*rng.choice([-1, 1]); x = svf(rng.standard_normal(n), f, 1.3)*e; return np.stack([x*np.sqrt((1-p)/2), x*np.sqrt((1+p)/2)], 1)*1.6
# ------------------------------------------------ foley de piezas (síntesis modal de ABS)
def click(size=1., hard=1.):
    n = int(.09*SR); t = T(n); k = rng.uniform(.9, 1.14)/size**.55; y = np.zeros(n)
    for f, a, d in ((1180, .8, .011), (1930, 1., .008), (3050, .8, .0055), (4720, .55, .004), (6900, .35, .003)): y += a*np.sin(2*np.pi*f*k*rng.uniform(.97, 1.03)*t+rng.uniform(0, 6))*np.exp(-t/(d*size**.5))
    y += 1.3*hp(rng.standard_normal(n), 2500)*np.exp(-t/.0011); return y*hard*.5
def snap(size=1., hard=1.):   # roce + encaje: dos transitorios
    a = click(size*.8, .45*hard); b = click(size, hard); g = int(.014*SR); y = np.zeros(len(b)+g); y[:len(a)] += a; y[g:g+len(b)] += b; return y
def clack(s=1.): n = int(.22*SR); t = T(n); y = .9*np.sin(2*np.pi*(210*t+5*(1-np.exp(-t*70))))*np.exp(-t*34); k = snap(1.9, 1.5); y[:len(k)] += k; return y*s
def thud(): n = int(.3*SR); t = T(n); y = np.sin(2*np.pi*np.cumsum(72+120*np.exp(-t*50))/SR)*np.exp(-t*15)*.9; k = clack(.8); y[:len(k)] += k; return y
# ------------------------------------------------ síntesis tonal
def supersaw(ms, d, cut=(900, 5200), a=.01, r=.12, det=.011, env=5.):
    n = int(d*SR); t = T(n); out = np.zeros((n, 2))
    for m in ms:
        for i, k in enumerate(np.linspace(-1, 1, 7)): v = saw(hz(m)*(1+det*k*.6), n); p = .85*k*(1 if m % 2 else -1); out[:, 0] += v*np.sqrt((1-p)/2); out[:, 1] += v*np.sqrt((1+p)/2)
    fc = cut[0]+(cut[1]-cut[0])*np.exp(-t*env) if env > 0 else cut[0]+(cut[1]-cut[0])*(t/d)**1.5; return np.stack([svf(out[:, c]/(len(ms)*3.), fc, .9) for c in (0, 1)], 1)*adsr(n, a, .1, .85, r)[:, None]
def mallet(m, d=.7, b=1.): n = int(d*SR); t = T(n); f = hz(m); return (np.sin(2*np.pi*f*t+1.1*b*np.sin(2*np.pi*f*3.98*t)*np.exp(-t*30))*np.exp(-t*6.5)+.35*np.sin(2*np.pi*f*2*t)*np.exp(-t*12)+.22*np.sin(2*np.pi*f*9.2*t)*np.exp(-t*70))*.7
def lead(m, d): n = int(d*SR); t = T(n); f = hz(m)*(1+.0045*np.sin(2*np.pi*5.6*t)*np.clip(t*5-.6, 0, 1)); x = .5*saw(f, n)+.5*saw(f*1.006, n)+.35*np.sign(np.sin(2*np.pi*np.cumsum(f/2)/SR)); return svf(x, 1300+4200*np.exp(-t*7), 1.4)*adsr(n, .006, .12, .7, .06)*.5
def bass(m, d): n = int(d*SR); t = T(n); f = hz(m); x = saw(f, n, 0)+.6*np.sign(np.sin(2*np.pi*f*t)); return np.tanh(1.5*svf(x, 160+1900*np.exp(-t*13), 1.6)*.7+.8*np.sin(2*np.pi*f*t))*adsr(n, .003, .1, .8, .03)
def brass(ms, d): return np.tanh(1.3*(supersaw(ms, d, (700, 4200), .012, .25, .006, 2.2)+.6*supersaw([m-12 for m in ms], d, (500, 2600), .012, .25, .004, 2.2)))

D, A_, Bm, G, Em = [62, 66, 69], [61, 64, 69], [62, 66, 71], [62, 67, 71], [64, 67, 71]
CH = [(4, 6, D, 38), (6, 8, Bm, 35), (8, 9, A_, 33), (9, 11, G, 31), (11, 13, D, 38), (13, 15, A_, 33), (15, 16, Bm, 35), (16, 17, A_, 33), (17, 19, G, 31), (19, 20.5, Bm, 35), (20.5, 22, D, 38), (22, 23, A_, 33), (23, 24, G, 31), (24, 25.5, A_, 33)]
def chord(t):
    for a, b, c, r in CH:
        if a <= t < b: return c, r
    return D, 38
def build(evdir, out):
    drm, mus, fx, clk, rv = Bus(), Bus(), Bus(), Bus(), Bus(); kicks = []
    def K(t, g=1.): drm.add(t, kick(), .95*g); kicks.append(t)
    # --- intro 0-2 s: vacío, notas sueltas, tensión
    n = int(2.05*SR); t = T(n); dr = sum(np.sin(2*np.pi*f*t+i) for i, f in enumerate((36.7, 73.6, 110.3)))/3*np.linspace(.15, 1, n)**1.4; mus.add(0, dr, .42); mus.add(0, supersaw([50, 57, 62], 2.0, (180, 2600), .8, .02, .008, 0), .5)
    for i, m in enumerate((74, 81, 78, 86)): mus.add(.25+i*.5, mallet(m, 1.4, .6), .22, (-1)**i*.4); rv.add(.25+i*.5, mallet(m, 1.4, .6), .3)
    fx.add(.9, riser(1.1, 250, 7000), .55); c = crash(1.2)[::-1]; fx.add(2.0-1.2, c, .4)
    # --- impacto 2 s
    drm.add(2., boom(3), .95); drm.add(2., taiko(60, 1.6), .8); drm.add(2., crash(2.6), .42); rv.add(2., taiko(80, .8), .5)
    mus.add(2.02, supersaw([50, 57, 62, 66, 69, 74], 2.0, (1200, 5200), .02, .1, .012, 0), .75)
    for i in range(16): m = (74, 78, 81, 86, 90, 86, 81, 78)[i % 8]; mus.add(2.+i*.125, mallet(m, .6), .3+.012*i, .5*np.sin(i)); rv.add(2.+i*.125, mallet(m, .6), .14)
    for tt in (2.5, 3.0, 3.25, 3.5): drm.add(tt, taiko(74, .6), .5)
    for i in range(8): drm.add(3.5+i*.0625, snare(), .16+.05*i)
    fx.add(2.9, riser(1.1, 600, 11000), .55)
    # --- groove 4-9 y estribillo 9-17
    beats = np.arange(4, 17, .5)
    for i, b in enumerate(beats):
        full = b >= 9
        if not (8.5 <= b < 9): K(b)
        if int(round(b*2)) % 2 == 1: drm.add(b, clap(), .5 if full else .4); drm.add(b, snare(), .32 if full else .2); rv.add(b, clap(), .1)
        drm.add(b+.25, hat(.09 if full else .05), .34, .2)
        for q in (0, .125, .25, .375): drm.add(b+q, hat(.018), .16 if q else .1, .35 if q in (.125, .375) else -.3)
        c, r = chord(b); 
        for q in ((.25, .22), (.125, .1), (.375, .11)) if not full else ((.125, .11), (.25, .11), (.375, .11)): mus.add(b+q[0], bass(r+(12 if q[0] == .375 and i % 2 else 0), q[1]), .5)
        if b < 9:
            mus.add(b+.25, supersaw(c, .17, (900, 6000), .003, .05, .01, 14), .62)
        else:
            for q, l in ((0, .2), (.1875 if i % 2 else .25, .16), (.375, .12)): mus.add(b+q, supersaw(c+[c[0]+12, c[2]-12], l, (1500, 8500), .003, .05, .013, 7), .62)
        for q in range(4): m = (c+[c[0]+12])[(q*3+i) % 4]+12; mus.add(b+q*.125, mallet(m, .4), .27 if b < 9 else .2, .55*(-1)**q); rv.add(b+q*.125, mallet(m, .4), .07)
    for i in range(8): drm.add(8.5+i*.0625, snare(), .18+.05*i)
    fx.add(7.7, riser(1.3, 400, 12000), .6); mus.add(8., tone_rise(1., 62, 74), .16)
    for b in (4, 9, 13, 17): drm.add(b, crash(2.2), .34); drm.add(b, boom(1.6), .5 if b != 9 else .7)
    for i in range(4): drm.add(16.5+i*.125, snare(), .3+.08*i); 
    fx.add(15.9, riser(1.1, 500, 11000), .5)
    # melodía: motivo de 2 compases, juguetón
    mel = [(4, 81, .24), (4.25, 78, .24), (4.5, 81, .24), (4.75, 86, .45), (5.25, 83, .24), (5.5, 81, .45), (6, 78, .24), (6.25, 81, .24), (6.5, 83, .24), (6.75, 86, .45), (7.25, 85, .24), (7.5, 83, .45), (8, 81, .24), (8.25, 85, .24)]
    for t0, m, d in mel: mus.add(t0, mallet(m, .7, 1.4), .5, -.1); mus.add(t0, lead(m, d), .16, .1); rv.add(t0, mallet(m, .7), .2)
    mel = [(9, 86, .36), (9.375, 83, .36), (9.75, 86, .24), (10, 90, .48), (10.5, 88, .24), (10.75, 86, .24), (11, 86, .36), (11.375, 81, .36), (11.75, 78, .24), (12, 81, .48), (12.5, 83, .24), (12.75, 86, .24), (13, 88, .36), (13.375, 85, .36), (13.75, 88, .24), (14, 93, .48), (14.5, 90, .24), (14.75, 88, .24), (15, 90, .36), (15.375, 86, .36), (15.75, 83, .24), (16, 85, .24), (16.25, 88, .24), (16.5, 93, .45)]
    for t0, m, d in mel: mus.add(t0, lead(m, d), .5); mus.add(t0, lead(m-12, d), .24, -.3); mus.add(t0, mallet(m, .5), .2, .3); rv.add(t0, lead(m, d), .16)
    # --- 17-23: apertura épica
    for a, b, c, r in CH:
        if 17 <= a < 23: mus.add(a, supersaw([c[0]-12]+c+[x+12 for x in c], b-a+.05, (900, 3600+500*(a-17)), .06, .1, .013, 0), .95); mus.add(a, bass(r, b-a), .5); mus.add(a, bass(r-12 if r > 33 else r, b-a), .35)
    for b in (17, 18, 18.75, 19, 20, 20.5, 21, 21.5, 21.75, 22, 22.25, 22.5, 22.75): drm.add(b, taiko(62 if b % 1 == 0 else 80, 1.), .72); rv.add(b, taiko(70, .7), .22)
    drm.add(20.5, crash(2.4), .4); drm.add(20.5, boom(2.4), .85)
    for i in range(48): b = 17+i*.125; c, _ = chord(b); m = (c+[c[0]+12, c[1]+12, c[2]+12])[(i*2) % 6]+12; mus.add(b, mallet(m, .5), .16+.1*(i/48), .6*np.sin(i*1.1)); rv.add(b, mallet(m, .5), .08)
    for t0, m, d in [(17, 83, .9), (18, 86, .9), (19, 90, .7), (19.75, 88, .7), (20.5, 90, .5), (21, 93, .9), (22, 88, .5), (22.5, 85, .45)]: mus.add(t0, lead(m, d), .4); mus.add(t0, lead(m-12, d), .24); rv.add(t0, lead(m, d), .3)
    for i in range(16): drm.add(22+i*.0625, snare(), .08+.022*i)
    fx.add(18.6, riser(1.9, 200, 9000), .45); fx.add(21.6, riser(1.4, 400, 12000), .55)
    # --- 23-25.5: vórtice
    drm.add(23, boom(1.6), .8); drm.add(23, crash(1.8), .35)
    for i, b in enumerate(np.arange(23, 25.25, .25)):
        K(b, .8) if b < 24.5 or i % 1 == 0 else None; c, r = chord(b); mus.add(b+.125, bass(r, .11), .5); mus.add(b, supersaw(c, .2, (900+250*i, 4000+700*i), .003, .05, .012, 6), .6)
    for i in range(20): b = 24+i*.0625; drm.add(b, snare(), .07+.02*i) if b < 25.25 else None
    mus.add(23, tone_rise(2.3, 57, 81), .2); fx.add(23.2, riser(2.15, 250, 13000), .75)
    # --- 25.5 logo · 26 BUILD · 26.5 YOUR · 27 WORLD
    drm.add(25.5, boom(3), 1.); drm.add(25.5, taiko(55, 1.6), .9); drm.add(25.5, crash(3), .5); K(25.5); rv.add(25.5, taiko(70, 1), .5)
    mus.add(25.5, brass([50, 57, 62, 66, 69], .42), .8)
    for b, c, l, m in ((26, [55, 59, 62, 67, 71], .4, 83), (26.5, [57, 61, 64, 69, 73], .4, 85), (27, [50, 57, 62, 66, 69, 74], 2.2, 86)): mus.add(b, brass(c, l), .85); K(b); drm.add(b, taiko(64, .9), .75); drm.add(b, clap(), .45); mus.add(b, lead(m, min(l, 1.4)), .3); rv.add(b, brass(c, min(l, .5)), .22)
    drm.add(27, boom(2.4), .9); drm.add(27, crash(2.6), .45)
    for i, m in enumerate((74, 78, 81, 86, 90, 93, 98)): mus.add(27.25+i*.125, mallet(m, 1.4), .34, -.6+.2*i); rv.add(27.25+i*.125, mallet(m, 1.4), .3)
    # ------------------------------------------------ eventos de imagen
    ev = []
    for f in sorted(glob.glob(os.path.join(evdir, 'ev_*.json'))): ev += json.load(open(f))
    for k, f, w in ev:
        t = f/24.; p = rng.uniform(-.7, .7)
        if k == 'clicks': clk.add(t, snap(rng.uniform(.6, 1.3), rng.uniform(.5, 1)), .17*w, p)
        elif k == 'bigclick': clk.add(t, clack(1.), .10*w, p)
        elif k == 'clack': clk.add(t, clack(1.), .75*w); rv.add(t, clack(1), .12)
        elif k == 'text': clk.add(t, thud(), .42*w, p*.6)
        elif k == 'impact': clk.add(t, clack(1.3), 1.)
        elif k == 'logo': clk.add(t, clack(1.4), 1.)
        elif k == 'whoosh': fx.add(t-.25, whoosh(.7), .5*w)
        elif k == 'fly': fx.add(t, whoosh(1.3, 200, 2600, .4), .45*w)
        elif k == 'wing': fx.add(t-.2, whoosh(.42, 90, 750, .5), 1.0)
        elif k == 'pass': [fx.add(t+q-.2, whoosh(.45, 250, 3000, .5), .55) for q in (0, .3)]
        elif k == 'rise': fx.add(t, whoosh(2.2, 120, 2200, .7), .5)
        elif k == 'space': fx.add(t, whoosh(1.5, 90, 500, .5), .5)
        elif k == 'swirl': fx.add(t, whoosh(2.4, 200, 4500, .8), .6)
        elif k == 'servo': n = int(.35*SR); x = T(n); y = np.sin(2*np.pi*np.cumsum(420+520*np.sin(np.pi*x/.35))/SR+2.2*np.sin(2*np.pi*97*x)); fx.add(t, lp(y, 3500)*np.sin(np.pi*x/.35), .1)
        elif k == 'engine':
            n = int((.75 if f < 200 else 1.0)*SR); u = np.linspace(0, 1, n); fr = 70+190*u**.8+(12*np.sin(u*70)); y = np.tanh(3*svf(saw(fr, n)+saw(fr*.5, n)+.4*rng.standard_normal(n), 500+2600*u, 1.5)); fx.add(t, y*np.sin(np.pi*np.clip(u*1.02, 0, 1))**.6, .15)
        elif k == 'jet': n = int(1.3*SR); u = np.linspace(0, 1, n); y = svf(rng.standard_normal(n), 200+3200*np.sin(np.pi*u**.7)**2, 1.1)*np.sin(np.pi*u**.7); fx.add(t, y+.6*lp(rng.standard_normal(n), 120)*np.sin(np.pi*u)*3, .4)
        elif k == 'fire': n = int(.95*SR); u = np.linspace(0, 1, n); y = lp(rng.standard_normal(n), 1300)*(1+.7*lp(rng.standard_normal(n), 25)*12)*np.sin(np.pi*u**.6)**.8; fx.add(t-.05, y, .42)
        elif k == 'waves': n = int(1.5*SR); u = np.linspace(0, 1, n); fx.add(t, hp(lp(rng.standard_normal(n), 2400), 250)*(.6+.4*np.sin(u*9))*np.sin(np.pi*u), .2)
        elif k == 'boom': drm.add(t, boom(1.6), .6); fx.add(t, lp(rng.standard_normal(int(1.2*SR)), 300)*np.exp(-T(int(1.2*SR))*3), .6)
        elif k == 'burst':
            drm.add(t, boom(1.4), .75); drm.add(t, crash(1.1), .25)
            for i in range(60): clk.add(t+rng.exponential(.09), snap(rng.uniform(.7, 1.6), 1), .16, rng.uniform(-.9, .9))
    # muros de piezas: cierre (clics convergentes) y apertura
    for f in (96, 216, 408, 552):
        for i in range(30): clk.add((f-1.5-5*rng.random())/24, snap(rng.uniform(1.1, 1.8), 1), .2, rng.uniform(-.9, .9))
        clk.add((f-1)/24, clack(1.2), .5); fx.add((f+.5)/24, whoosh(.5, 300, 4200, .25), .6)
        for i in range(16): clk.add((f+1.5+6*rng.random())/24, click(rng.uniform(1, 1.8)), .13, rng.uniform(-.9, .9))
    # ------------------------------------------------ mezcla
    sc = np.ones(len(mus.x)); L = int(.26*SR); cur = 1-.62*(1-np.linspace(0, 1, L)**.7)
    for t in kicks: i = int(t*SR); sc[i:i+L] = np.minimum(sc[i:i+L], cur)
    M = mus.x*sc[:, None]; dl = np.zeros_like(M); q = int(.375*SR); dl[q:] = M[:-q][:, ::-1]*.13; M = M+hp(dl.T, 500).T
    wet = reverb(rv.x+.10*M+.10*clk.x+.12*fx.x, 2.0)*.55
    mix = drm.x*.5+M*.60+fx.x*.42+clk.x*.95+wet; mix = hp(mix.T, 26).T[:N]
    au = np.interp(np.arange(N)/SR, [0, 8.9, 9, 16.9, 17, 22.9, 23, 29.5], [1, 1, 1.35, 1.35, .86, .86, 1, 1]); mix = mix*au[:, None]
    mix = mix-.38*lp(mix.T, 62, 1).T+.75*hp(mix.T, 2600, 1).T+.15*bp(mix.T, 350, 2400, 1).T
    env = np.sqrt(lp((mix**2).mean(1), 8, 1).clip(1e-9)); thr = .20; g = np.where(env > thr, (thr/env)**.26, 1.); mix = mix*g[:, None]*1.05; mix = np.tanh(mix)*.56  # deja -13 LUFS y pico real < -1 dBTP
   
    fo = int(.55*SR); mix[-fo:] *= (np.linspace(1, 0, fo)**1.4)[:, None]; mix[:240] *= np.linspace(0, 1, 240)[:, None]
    sf.write(out, mix, SR, subtype='PCM_24'); print('rms por segundo', [round(float(20*np.log10(np.sqrt((mix[i*SR:(i+1)*SR]**2).mean())+1e-9)), 1) for i in range(int(DUR))], 'pico', abs(mix).max())
if __name__ == '__main__': build(sys.argv[1], sys.argv[2])

"""Modelos y mundos construidos con bricklib."""
from bricklib import *

def box(m, x, y, z, w, l, h, col, kind='b', seed=0, **k):
    """caja w×l×h (h en ladrillos o placas) con esquina mínima en x,y,z"""
    r = legolize(np.ones((h, w, l), int), [None, col], kind, (x, y, z), seed=seed, **k); m._p += r._p; return m
def Q(ax, deg): return tuple(qaxis(ax, math.radians(deg)))
FWD = Q((1, 0, 0), 90)      # +z local -> -y (studs hacia la cámara)
BACK = Q((1, 0, 0), -90)    # +z local -> +y

# ================================================================== AUTO
def car(c1='red', c2='white', dark='black', driver=False):
    m = Model(); nx, ny = 8, 22; X0, Y0 = -4, -11
    g = np.zeros((5, nx, ny), int); g[0] = 2; g[1:] = 1
    ys = np.arange(ny)+.5+Y0
    for z in range(5):
        for j, y in enumerate(ys):
            if z > 0 and y > 7: g[z, :, j] = 0 if z > 1 else 1
            if z == 4 and y > 7: g[z, :, j] = 0
            for wy in (6.0, -6.5):
                if abs(y-wy) < 1.7: g[z, (0, 7), j] = 0
            if z >= 1 and y < 7 and g[z, 3, j] == 1: g[z, 3:5, j] = 3
            if z in (2,) and -4 < y < 3.5: g[z, (0, 7), j] = 2
    g[1, :, -1] = 2
    r = legolize(g, [None, c1, dark, c2], 'p', (X0, Y0, .6), seed=3, tiles_top=True); m._p += r._p
    # capó
    for x, c in ((-3, c1), (-1, None), (3, c1)):
        if c: m.add('c243', x, 9, 1.4, c)
    m.add('c143', -.5, 9, 1.4, c2) if 'c143' in PART else None; m.add('c143', .5, 9, 1.4, c2)
    m.add('c143', -1.5, 9, 1.4, c1); m.add('c143', 1.5, 9, 1.4, c1)
    # aletas sobre ruedas
    for sx in (-1, 1):
        for wy in (6.0, -6.5):
            m.add('c132', sx*3.5, wy+1.5, 2.6, c1); m.add('c132', sx*3.5, wy-1.5, 2.6, c1, 180)
        m.add('cheese', sx*3.5, 10.4, 1.4, 'gloww', fx=(0, 3, 0)); m.add('cheeseP', sx*2.5, 10.5, 1.0, 'gloww', fx=(0, 3, 0))
        m.add('t12', sx*2.6, -11.06, 1.5, 'glowr', q=tuple(qmul(BACK, qaxis((0, 0, 1), math.pi/2))), fx=(0, 2, 0))
        m.add('rp1', sx*1., -11.05, 1.15, 'chrome', q=BACK, fx=(0, 0, .95))
        m.add('cheeseP', sx*3.9, 1.6, 3.1, c1, 180, scl=1.1)
    # habitáculo
    m.add('wind', 0, 2, 2.6, 'navy', scl=(1.5, 1, 1)); box(m, -3, -3, 2.6, 6, 4, 1, 'navy', tiles_top=True)
    for x in (-3, 2): box(m, x, -3, 2.6, 1, 1, 1, c1)
    for x, c in ((-2.5, c1), (-1.5, c1), (-.5, c2), (.5, c2), (1.5, c1), (2.5, c1)):
        m.add('t14', x, -1, 3.8, c); m.add('c143', x, -5, 3.0, c if abs(x) < 2 else dark, 180)
    box(m, -3, -7, 2.6, 6, 4, 1, dark, 'p')
    # alerón
    for sx in (-1, 1): m.add('b11', sx*2.5, -9.5, 2.6, dark); m.add('t12', sx*4.1, -9.7, 3.6, c1, q=tuple(qmul(qaxis((0, 1, 0), sx*math.pi/2), (1, 0, 0, 0))))
    for x in (-2, 2): m.add('t24', x, -9.7, 3.8, dark, 90)
    n_body = len(m._p)
    for sx in (-1, 1):
        for wy in (6.0, -6.5):
            rz = 0 if sx > 0 else 180
            m.add('tyre', sx*3.5, wy, 1.25, 'black', rz); m.add('rim', sx*3.55, wy, 1.25, 'goldm', rz)
    m.done(); m.wheels = np.arange(n_body, len(m)); return m

# ================================================================== ROBOT
def robot(a='blue', b='yellow', c='lgray'):
    m = Model(); g = []
    def tag(n): g.extend([n]*(len(m._p)-len(g)))
    for s, nm in ((-1, 'legL'), (1, 'legR')):
        x = s*5
        box(m, x-3, -5, 0, 6, 9, 1, 'dgray', seed=1); box(m, x-2, -2, 1.2, 4, 5, 1, c)
        for i in (-2, 0, 2): m.add('s2', x+i, -3, 1.2, b, 180)
        box(m, x-2, -2, 2.4, 4, 4, 5, a, seed=2); box(m, x-1, -3, 3.6, 2, 1, 3, b)
        m.add('s2', x, -3.0+.5-0, 7.2, b, 180) if 0 else None
        box(m, x-1.0, -1, 8.4, 2, 2, 1, 'dgray'); m.add('r4', x, -2.2, 9.0, b, q=FWD, scl=(1, 1, .8)); m.add('dish2', x, -3.2, 9.0, 'chrome', q=FWD, fx=(0, 0, .95))
        box(m, x-2, -2, 9.6, 4, 4, 4, c, seed=5); tag(nm)
    box(m, -7, -2, 14.4, 14, 5, 1, 'dgray'); box(m, -3, -3, 13.2, 6, 6, 2, a); m.add('b24', 0, -3.4, 14.0, b, 90, scl=(1, 1, 1)); tag('hip')
    # torso trapezoidal
    z = 15.6
    for i, w in enumerate((8, 10, 12, 14, 14, 14, 12)):
        box(m, -w//2, -3, z+i*1.2, w, 7, 1, a if i not in (0,) else 'dgray', seed=i)
    box(m, -4, -4, z+2.4, 8, 1, 4, 'white', seed=9)
    m.add('rp4', 0, -4.05, z+4.8, 'dgray', q=FWD); m.add('dish4', 0, -4.3, z+4.8, 'chrome', q=FWD, fx=(0, 0, .95), scl=.85); m.add('dome2', 0, -4.6, z+4.8, 'glowb', q=FWD)
    for s in (-1, 1):
        for k in range(3): m.add('t12', s*5.4, -3.2, z+2.6+k*.9, 'black', q=tuple(qmul(FWD, qaxis((0, 0, 1), math.pi/2))))
        m.add('cone2', s*4.5, 3.4, z+5.5, 'dgray', q=Q((1, 0, 0), -120)); m.add('dome2', s*4.5, 5.2, z+4.6, 'glowo', q=Q((1, 0, 0), -120), scl=.8)
    tag('torso')
    zt = z+8.4
    box(m, -1, -1, zt, 2, 2, 1, 'dgray'); box(m, -3, -3, zt+1.2, 6, 6, 1, c); box(m, -3, -2, zt+2.4, 6, 5, 2, a); box(m, -3, -3, zt+3.6+.0, 6, 1, 1, a)
    box(m, -2, -3, zt+2.4, 4, 1, 1, 'glowb'); m.add('b11', -2.5, -2.5, zt+2.4, 'black'); m.add('b11', 2.5, -2.5, zt+2.4, 'black')
    for x in (-2, 0, 2): m.add('s2', x, -2, zt+4.8, b, 180); m.add('s2', x, 1, zt+4.8, a, 0)
    for s in (-1, 1): m.add('r2', s*3.1, .3, zt+3.4, b, q=Q((0, 1, 0), s*90)); m.add('spike', s*4.1, .3, zt+3.4, 'chrome', q=Q((0, 1, 0), s*20), scl=(1, 1, 2.2), fx=(0, 0, .95))
    tag('head')
    for s, nm in ((-1, 'armL'), (1, 'armR')):
        x = s*10
        box(m, x-3, -3, zt-4.8, 6, 6, 3, b, seed=4); m.add('s4', x-s*0, -2.0-0, zt-1.2, b, 180); m.add('s2', x-2, -2, zt-1.2, b, 180); m.add('s2', x+2, -2, zt-1.2, b, 180); 
        for i in (-2, 0, 2): m.add('s2', x+i, 2, zt-1.2, b, 0); box(m, int(x+i)-1, -1, zt-1.2, 2, 2, 1, b)
        box(m, x-1, -1, zt-9.6, 3, 3, 4, 'dgray'); m.add('r4', x+.5, -1.4, zt-9.6, c, q=FWD); m.add('dish2', x+.5, -2.5, zt-9.6, b, q=FWD)
        box(m, x-2, -2, zt-16.8, 5, 5, 5, a, seed=7); box(m, x-1, -3, zt-15.6, 3, 1, 3, 'white')
        box(m, x-1, -1, zt-18, 3, 3, 1, 'dgray'); box(m, x-2, -2, zt-20.4, 5, 4, 2, c, seed=8); tag(nm)
    m.done(); m.group = np.array(g); m.shoulder = zt-2.4; return m

# ================================================================== EDIFICIO
def tower(w=12, l=12, h=30, style='rib', pal=('white', 'glass', 'azure'), seed=0, lit=.3, litc='lit', base=1, spire=True):
    m = Model(); rng = np.random.default_rng(seed); g = np.zeros((h, w, l), int); cx, cy = (w-1)/2, (l-1)/2
    X, Y = np.meshgrid(np.arange(w), np.arange(l), indexing='ij')
    for z in range(h):
        t = z/h
        if style == 'round': mask = np.hypot(X-cx, Y-cy) < w/2*(1-.0*t)
        elif style == 'flare': r = w/2*(.62+.38*abs(math.cos(t*3.3))); mask = np.hypot(X-cx, Y-cy) < r
        elif style == 'twist':
            a = t*1.6; u = (X-cx)*math.cos(a)+(Y-cy)*math.sin(a); v = -(X-cx)*math.sin(a)+(Y-cy)*math.cos(a); s = w*.36*(1-.25*t); mask = (abs(u) < s+.2) & (abs(v) < s+.2)
        elif style == 'step': k = int(t*4); k = [0, 1, 2, 3][min(k, 3)]*max(1, w//10); mask = (X >= k) & (X < w-k) & (Y >= k*(w > 5)) & (Y < l-k*(w > 5))
        elif style == 'slant': mask = (Y <= l-1-t*l*.75) if z > h*.4 else np.ones((w, l), bool)
        else: mask = np.ones((w, l), bool)
        lay = np.where(mask, 2, 0)
        if style in ('rib', 'step', 'slant'): lay = np.where(mask & (((X+Y) % 3 == 0)), 1, lay)
        elif style in ('round', 'flare'): lay = np.where(mask & (z % 3 == 0), 1, lay)
        else: lay = np.where(mask & (z % 4 == 0), 1, lay)
        if z < base or z % 8 == 7: lay = np.where(mask, 3 if z % 8 == 7 else 1, 0)
        L = (lay == 2) & (rng.random((w, l)) < lit); lay[L] = 4; g[z] = lay
    r = legolize(g, [None, *pal, litc], 'b', (-w/2, -l/2, 0), seed=seed, maxlen=4); m._p += r._p
    if spire:
        z = h*BR; oy = -l*.3 if style == 'slant' else 0
        m.add('r2', 0, oy, z, pal[0]); m.add('cone2', 0, oy, z+1.2, pal[2]); m.add('bar', 0, oy, z+3.6, 'chrome', scl=(1.2, 1.2, 1.4)); m.add('rp1', 0, oy, z+9, 'glowr')
    return m.done()

# ================================================================== NAVE
def ship(a='white', b='blue', acc='yellow'):
    """morro hacia -y; 34 de largo; z=0 centro"""
    m = Model(); nx, ny = 36, 34; g = np.zeros((6, nx, ny), int)
    X = np.arange(nx)+.5-nx/2; Yv = np.arange(ny)+.5
    for j, y in enumerate(Yv):
        for i, x in enumerate(X):
            ax = abs(x)
            body = 1.0+min(4, y*.32) if y < 26 else 5
            if ax < body:
                g[1:4, i, j] = 1; g[0, i, j] = 3 if y > 3 else 0; g[4, i, j] = 1 if 9 < y < 32 and ax < 4 else 0; g[5, i, j] = 1 if 14 < y < 30 and ax < 3 else 0
                if ax > body-1.05 and y > 4: g[3, i, j] = 2
            y0 = 14+(ax-4)*.85
            if 4 <= ax < 17 and y0 < y < 27+(ax-4)*.22:
                g[1, i, j] = 1; g[2, i, j] = 2 if y < y0+2 else 1
                if 9 <= ax < 11: g[2, i, j] = 4
            if 15.9 < ax < 17.1 and 22 < y < 31: g[1:5, i, j] = 2
    r = legolize(g, [None, a, b, 'dgray', acc], 'p', (-nx/2, -17, -1.2), seed=2); m._p += r._p
    m.add('c242', 0, -17.6, -.8, a, 180, scl=(1, .5, 1)); m.add('dome4', 0, -6.6, .7, 'tblue', scl=(.62, 1.5, .85)); 
    figure(m, 0, -6.2, -.9, 'blue', 'blue', rz=180, k=.8)
    for s in (-1, 1):
        m.add('r4', s*3, 14, 0, 'dgray', q=BACK, scl=(1, 1, 3)); m.add('dish4', s*3, 17.2, 0, 'chrome', q=BACK, scl=.95, fx=(0, 0, .95)); m.add('dome4', s*3, 17.3, 0, 'glowb', q=BACK, scl=(.7, .7, .9))
        m.add('r2', s*16.5, 20, .1, 'glowr', q=FWD, scl=(.6, .6, 1)); m.add('bar', s*16.5, 7, .1, 'dgray', q=BACK, scl=(1.6, 1.6, 3.2)); m.add('cone', s*16.5, 7, .1, 'glowr', q=FWD, scl=.7)
        m.add('s2', s*1.5, 15, 1.2, b, 0); m.add('b14', s*3.5, 3, .8, acc)
        for k in range(4): m.add('t12', s*6.8, 4.5+k*1.2, .02, 'dgray', 90)
    for y in (4, 6, 8): m.add('t24', 0, y, 1.2, b, 90)
    return m.done()

# ================================================================== CIUDAD
def tree(m, x, y, z, k=1., c='green', rng=None):
    m.add('r1', x, y, z, 'brown', scl=k); m.add('leaf', x, y, z+1.2*k, c, 0, scl=1.1*k); m.add('leaf', x, y, z+1.75*k, c, 30, scl=.95*k); m.add('leaf', x, y, z+2.3*k, 'lime' if c == 'green' else c, 0, scl=.65*k)
def pine(m, x, y, z, k=1.):
    m.add('r1', x, y, z, 'brown', scl=k)
    for i, s in enumerate((1.5, 1.2, .9, .55)): m.add('leaf', x, y, z+(1.+i*.8)*k, 'dgreen', i*30, scl=s*k)
    m.add('cone', x, y, z+4*k, 'dgreen', scl=k*.7)

PALS = [('white', 'glass', 'azure'), ('lgray', 'navy', 'blue'), ('white', 'dblue', 'red'), ('dblue', 'glass', 'yellow'), ('lav', 'navy', 'magenta'), ('white', 'glass', 'orange'), ('azure', 'navy', 'white'), ('lgray', 'glass', 'lime')]
def city(R=64, seed=1, circ=False, maxh=40, density=1., avenue=True):
    """manzanas de 16 con calle de 4; avenida central libre a lo largo de y"""
    m = Model(); rng = np.random.default_rng(seed); st = ['rib', 'round', 'step', 'twist', 'flare', 'slant', 'rib', 'round']
    n = R//8; inside = lambda x, y, pad=0: (not circ) or math.hypot(x, y) < R-pad
    for i in range(-n, n):
        for j in range(-n, n):
            x, y = i*8+4, j*8+4
            if inside(x, y, 5): m.add('t88' if 0 else 'p88', x, y, -.4, 'dgray')
    P = 20; blocks = []
    for bx in np.arange(-R+P/2, R, P):
        for by in np.arange(-R+P/2, R, P): blocks.append((round(bx), round(by)))
    k = 0
    for bx, by in blocks:
        if not inside(bx, by, 9): continue
        g = np.ones((1, 16, 16), int); r = legolize(g, [None, 'lgray'], 'p', (bx-8, by-8, 0), hollow=False, big=True); m._p += r._p
        cen = math.hypot(bx, by)/R
        kind = rng.random()
        if kind < .12:   # plaza
            m._p += legolize(np.ones((1, 12, 12), int), [None, 'green'], 'p', (bx-6, by-6, .4), hollow=False)._p
            for _ in range(7): tree(m, bx+rng.integers(-5, 6), by+rng.integers(-5, 6), .8, 1.2)
            continue
        H = int(maxh*(1.05-.6*cen)*rng.uniform(.55, 1.1))
        if kind < .55:
            w = 12; T = [(0, 0, w, w, H)]
        else: T = [(-4, -4, 7, 7, H), (4, 4, 7, 7, int(H*.7)), (4, -4, 6, 6, int(H*.5)), (-4, 4, 6, 6, int(H*.35))]
        for tx, ty, w, l, h in T:
            t = tower(w, l, max(5, h), st[k % 8], PALS[rng.integers(len(PALS))], seed=seed*100+k, lit=.17, litc=['lit', 'litc', 'lit', 'litm'][k % 4], spire=h > 12); k += 1
            q = t.moved((bx+tx, by+ty, .4), rng.choice([0, 90, 180, 270])); m._p += [(q.part[i], q.pos[i], q.quat[i], q.col[i], q.fx[i], q.scl[i]) for i in range(len(q))]
    # líneas de calle
    for s in np.arange(-R+P, R-1, P):
        for v in np.arange(-R+2, R, 4):
            if inside(s, v, 3): m.add('t12', s, v, 0, 'yellow', 0, scl=(.5, 1, .6))
            if inside(v, s, 3): m.add('t12', v, s, 0, 'yellow', 90, scl=(.5, 1, .6))
    return m.done()
def minicar(c='red'):
    m = Model(); m.add('p24', 0, 0, .3, c); m.add('b22', 0, -.2, .7, 'navy', scl=(.9, .9, .6)); m.add('t22', 0, -.2, 1.42, c); m.add('cheeseP', -.5, 1.5, .7, c); m.add('cheeseP', .5, 1.5, .7, c)
    m.add('t12', 0, 2.05, .3, 'gloww', 90, scl=(.4, .8, 1)); m.add('t12', 0, -2.05, .3, 'glowr', 90, scl=(.4, .8, 1)); return m.done()

# ================================================================== FANTASÍA
def terrain(H, colf, R=None, seed=0, z0=0, big=True, kind='p'):
    """H[x,y] altura en placas; colf(x,y,h,top)->índice; sólo piel visible"""
    nx, ny = H.shape; m = Model(); top = H.max(); mn = H.copy()
    for ax in (0, 1):
        for d in (1, -1): mn = np.minimum(mn, np.roll(H, d, ax))
    mn[0] = mn[-1] = 0; mn[:, 0] = mn[:, -1] = 0; g = np.zeros((top+1, nx, ny), int)
    for x in range(nx):
        for y in range(ny):
            h = H[x, y]
            if h <= 0: continue
            lo = max(0, min(mn[x, y], h-1)-1)
            for z in range(lo, h): g[z, x, y] = colf(x, y, z, h)
    return g
def noise2(nx, ny, sc, seed=0):
    from scipy.ndimage import gaussian_filter
    n = np.random.default_rng(seed).standard_normal((nx, ny)); n = gaussian_filter(n, sc, mode='wrap'); return n/np.abs(n).max()

def castle_parts(m, z, a='lgray', roof='blue', roof2='red'):
    """castillo centrado en 0,0 con patio a z"""
    def twr(x, y, w, h, rf, z=z, win=True):
        r = w//2
        for i in range(h): m.add('r4' if w == 4 else 'r2', x, y, z+i*1.2, a if (i % 5) else 'dgray')
        zz = z+h*1.2; s = w/4
        for k in range(8):
            q = k*math.pi/4; m.add('b11', x+math.cos(q)*(r+.05), y+math.sin(q)*(r+.05), zz-.0, a, math.degrees(q), scl=.9)
        if w == 4: m.add('r4', x, y, zz, a); m.add('cone4', x, y, zz+1.2, rf, scl=(1.18, 1.18, 1.5)); m.add('cone', x, y, zz+4.7, rf); m.add('bar', x, y, zz+5.8, 'goldm', scl=(1, 1, .7), fx=(0, 0, .9)); m.add('t12', x+.95, y, zz+7.6, 'yellow', q=tuple(qmul(qaxis((1, 0, 0), math.pi/2), qaxis((0, 0, 1), math.pi/2))), scl=(1, .9, .4))
        else: m.add('cone2', x, y, zz+1.2*0+.4, rf, scl=(1.15, 1.15, 1.3))
        if win:
            for hh in (int(h*.45), int(h*.8)): m.add('t12', x, y-r-.02, z+hh*1.2, 'lit', q=FWD, scl=(.7, .7, .5)); m.add('t12', x+r+.02, y, z+hh*1.2, 'lit', q=Q((0, 1, 0), 90), scl=(.7, .7, .5))
    # muralla
    W = 13
    for s in (-1, 1):
        box(m, -W, s*W-1, z, 26, 2, 5, a, seed=11+s); box(m, s*W-1, -W+1, z, 2, 24, 5, a, seed=21+s)
        for i in range(-W, W, 2): m.add('b12', i+.5, s*W, z+6, a, 0); m.add('b12', s*W, i+.5, z+6, a, 90)
    for sx in (-1, 1):
        for sy in (-1, 1): twr(sx*W, sy*W, 4, 10, roof if sx*sy > 0 else roof2)
    # puerta
    box(m, -4, -W-2, z, 8, 3, 7, a, seed=31); 
    m.add('t44', 0, -W-2.05, z+2.2, 'brown', q=FWD, scl=(1, 1.2, .5)); m.add('arch', 0, -W-2.3, z+4.6, 'dgray', 90, scl=(1, 1.3, 1.2))
    for sx in (-1, 1): twr(sx*4.5, -W-1, 2, 9, roof2, win=False); m.add('t24', sx*7.5, -W-1.06, z+3.6, roof2, q=FWD)
    # torre del homenaje
    box(m, -6, -4, z, 12, 12, 9, a, seed=41); 
    for i in range(-6, 6, 2): m.add('b11', i+.5, -3.5, z+10.8, a); m.add('b11', i+.5, 7.5, z+10.8, a); m.add('b11', -5.5, i+2.5, z+10.8, a); m.add('b11', 5.5, i+2.5, z+10.8, a)
    box(m, -4, -2, z+10.8, 8, 8, 5, a, seed=43)
    for i, w in enumerate((10, 8, 6, 4, 2)): box(m, -w//2, 2-w//2, z+16.8+i*1.2, w, w, 1, roof, seed=50+i)
    m.add('cone2', 0, 2, z+22.8, 'yellow'); m.add('bar', 0, 2, z+25, 'goldm'); m.add('t24', 1.2, 2, z+28.2, roof2, q=tuple(qmul(qaxis((1, 0, 0), math.pi/2), qaxis((0, 0, 1), math.pi/2))), scl=(.8, .6, .4))
    for x in (-3, 0, 3): m.add('t12', x, -4.05, z+6, 'lit', q=FWD)
    for x in (-2, 2): m.add('t12', x, -2.05, z+13.4, 'lit', q=FWD)
    twr(-6, 7, 4, 17, roof2); twr(6, 7, 4, 14, roof); twr(6, -4, 2, 12, roof2, win=False); twr(-6, -4, 2, 12, roof, win=False)

def fantasy(R=32, seed=4, circ=True, wide=None):
    N = 2*R; X, Y = np.meshgrid(np.arange(N)-R+.5, np.arange(N)-R+.5, indexing='ij'); d = np.maximum(abs(X), abs(Y))*.55+np.hypot(X, Y)*.45
    n = noise2(N, N, 5, seed); hill = 14*(1-smooth((d-16)/12))
    H = (hill+3+4*n*(d > 17)).round().astype(int); H = np.maximum(H, 1)
    if R > 34:
        far = np.hypot(X, Y); mt = np.maximum(0, (far-40)/12)*(1+1.4*noise2(N, N, 7, seed+5))*5; H = H+np.clip(mt, 0, 44).astype(int)*(far > 38)*(Y > -20)
    path = (abs(X+3*np.sin(Y*.12)) < 2.2) & (Y < -14)
    riv = (abs(Y+27+4*np.sin(X*.1)) < 3)
    H[riv] = 1
    if circ: H[np.hypot(X, Y) > R-.3] = 0
    rng = np.random.default_rng(seed); rr = rng.random((N, N))
    def col(x, y, z, h):
        if riv[x, y]: return 5
        if path[x, y] and z == h-1: return 4
        if z == h-1 or (z == h-2): return (6 if h > 34 else 7 if h > 24 and rr[x, y] < .7 else 1 if rr[x, y] < .8 else 2)
        return 3 if (x+y+z) % 5 else 7
    m = legolize(terrain(H, col), [None, 'green', 'lime', 'brown', 'tan', 'azure', 'white', 'lgray'], 'p', (-R, -R, 0), seed=seed)
    z = H[R, R]*PL; castle_parts(m, z)
    k = 0
    while k < 46*(R/32)**2:
        x, y = rng.uniform(-R+2, R-2, 2); i, j = int(x+R), int(y+R)
        if H[i, j] == 0 or path[i, j] or riv[i, j] or max(abs(x), abs(y)) < 17 or (circ and math.hypot(x, y) > R-2) or H[i, j] > 36: k += .2; continue
        (pine if rng.random() < .6 else tree)(m, i-R+.5, j-R+.5, H[i, j]*PL, rng.uniform(1, 1.7)); k += 1
    m.done(); m.H = H; return m

class Dragon:
    """dragón articulado de piezas: pose(t, camino) -> pos, quat"""
    def __init__(s, c='red', c2='orange', n=30):
        m = Model(); g = []; s.n = n
        def tag(i): g.extend([i]*(len(m._p)-len(g)))
        for i in range(n):
            u = i/(n-1)
            r = float(np.interp(u, [0, .22, .48, .62, .8, 1], [.3, .8, 1.75, 1.8, 1.15, .95])); m.add('b22', 0, 0, -.6*r, c, 0, scl=(r, r*.92, r)); m.add('t22', 0, 0, -.72*r, c2, 0, scl=(r*.8, r*.92, r*.5)); m.add('cheese', 0, 0, .6*r+.05, c2, 180, scl=(.5*r+.1, r, r*.9)); tag(i)
        # cabeza (grupo n) mira a +y
        m.add('b24', 0, 1, -.5, c); m.add('c242', 0, 1.4, .7, c); m.add('p24', 0, 1.8, -.95, c2, scl=(.9, 1, .8))
        for sx in (-1, 1): m.add('spike', sx*.75, -.7, .8, 'white', q=Q((1, 0, 0), 55)); m.add('rp1', sx*.95, 1, .55, 'yellow', q=Q((0, 1, 0), sx*90), scl=.7); m.add('rp1', sx*1.02, 1.05, .55, 'black', q=Q((0, 1, 0), sx*90), scl=.35); m.add('cheeseP', sx*.5, 2.6, .55, c2, 180, scl=.7)
        for k in range(4): m.add('cheeseP', -.8 if k % 2 else .8, 2.+k*.4, -.62, 'white', scl=(.3, .4, .7))
        tag(n)
        # alas: 5 varillas de placas por ala (grupos n+1.. )
        for sx in (-1, 1):
            for j in range(7):
                L = [15, 16.5, 16, 14.5, 12.5, 10, 7.5][j]; k = 0
                while k < L: ll = min(4, L-k); m.add('p24', sx*(k+ll/2), 0, 0, c if k < 2 or j == 0 else (c2 if (j+int(k/4)) % 2 else 'yellow'), 90, scl=(1., ll/4, .7)); k += ll
                tag(n+1+(j if sx > 0 else 7+j))
        for sx in (-1, 1):   # patas
            for y in (0,): m.add('b12', sx*1.7, 0, -2.6, c); m.add('p22', sx*1.7, .3, -3., c2); m.add('cheeseP', sx*1.4, 1.5, -3, 'white', scl=.7); m.add('cheeseP', sx*2., 1.5, -3, 'white', scl=.7)
            tag(n+15)
        s.m = m.done(); s.g = np.array(g); s.scale = 1.
    def pose(s, path, u0, flap, spacing=1.35, k=1.):
        """path(u)->pos (u en unidades de longitud)"""
        n = s.n; P = np.zeros((n+16, 3)); QN = np.zeros((n+16, 4))
        def frame(u):
            p = np.array(path(u)); d = np.array(path(u+.4))-np.array(path(u-.4)); d /= np.linalg.norm(d); x = np.cross(d, (0, 0, 1)); x /= np.linalg.norm(x); z = np.cross(x, d)
            q = Matrix(np.stack([x, d, z], 1).tolist()).to_quaternion(); return p, np.array(q)
        for i in range(n): P[i], QN[i] = frame(u0-(n-1-i)*spacing*k)   # 0 = cola
        P[n], QN[n] = frame(u0+1.1*k); QN[n] = qmul(QN[n], qaxis((1, 0, 0), -.12))
        bi = int(n*.58); bp, bq = P[bi], QN[bi]
        for sx, o in ((1, 0), (-1, 7)):
            for j in range(7):
                a = flap-.12*j*math.cos(flap)*.6; q = qmul(bq, qmul(qaxis((0, 1, 0), -sx*a), qaxis((0, 0, 1), -sx*(.13*(j-1.2)))))
                P[n+1+o+j] = bp+qrot(bq, np.array((sx*1.2, 1.2-j*.62, 1.1-.03*j)))*k; QN[n+1+o+j] = q
        P[n+15], QN[n+15] = P[int(n*.6)], QN[int(n*.6)]
        q = QN[s.g]; return P[s.g]+qrot(q, s.m.pos*k), qmul(q, s.m.quat)

# ================================================================== ISLA
def island(R=32, seed=7, sea=0):
    N = 2*R; X, Y = np.meshgrid(np.arange(N)-R+.5, np.arange(N)-R+.5, indexing='ij'); r = np.hypot(X, Y)*(1+.13*np.sin(np.arctan2(Y, X)*3+1)+.07*np.sin(np.arctan2(Y, X)*7))
    vr = np.hypot(X-4, Y-6); n = noise2(N, N, 3, seed)
    H = np.where(r < 27, 2, 0); H = np.where(r < 23, 3+(n > .1), H); H = np.where(r < 19, 5+(2.4*n).round(), H)
    vol = np.clip(15-vr, 0, None)**1.42*1.05; vol = np.where(vr < 3.4, 33, vol); H = np.maximum(H, (H > 0)*(vol+5*(vr < 14)+n*2*(vr < 13)).round()).astype(int)
    ang = np.arctan2(Y-6, X-4); rr = np.random.default_rng(seed).random((N, N))
    lavaf = ((abs(np.angle(np.exp(1j*(ang+1.7+.25*np.sin(vr*.8))))) < .16+.5/np.maximum(vr, 1)) | (abs(np.angle(np.exp(1j*(ang-2.6+.2*np.sin(vr*.7))))) < .14+.4/np.maximum(vr, 1))) & (vr < 15.5)
    def col(x, y, z, h):
        if vr[x, y] < 3.4: return 6
        if lavaf[x, y]: return 6 if rr[x, y] < .6 else 7
        if vr[x, y] < 12 and H[x, y] > 9: return 4 if rr[x, y] < .55 else 5 if rr[x, y] < .85 else 8
        if h <= 4: return 1
        return 2 if rr[x, y] < .7 else 3
    m = legolize(terrain(H, col), [None, 'sand', 'green', 'lime', 'dgray', 'black', 'lava', 'lava2', 'brown'], 'p', (-R, -R, 0), seed=seed)
    rng = np.random.default_rng(seed); k = 0
    while k < 30:
        a = rng.uniform(0, 2*math.pi); d = rng.uniform(15, 25); x, y = d*math.cos(a), d*math.sin(a); i, j = int(x+R), int(y+R)
        if not (3 <= H[i, j] <= 8) or lavaf[i, j]: k += .1; continue
        if k < 20: palm(m, i-R+.5, j-R+.5, H[i, j]*PL, rng.uniform(.8, 1.25), rng)
        else: m.add('leaf', i-R+.5, j-R+.5, H[i, j]*PL, 'dgreen', rng.uniform(0, 60), scl=rng.uniform(.9, 1.3)); m.add('rp1', i-R+.5, j-R+.5, H[i, j]*PL+.4, rng.choice(['magenta', 'yellow', 'red']))
        k += 1
    # muelle y cabaña
    for i in range(8): m.add('t24', -6, -21-i*2, .8, 'brown', 90)
    for i in (0, 3, 6): m.add('r1', -8, -21-i*2, 0, 'brown'); m.add('r1', -4, -21-i*2, 0, 'brown')
    hx, hy = 9, -17; hz = H[hx+R, hy+R]*PL; box(m, hx-2, hy-2, hz, 4, 4, 2, 'tan'); 
    for i, w in enumerate((6, 4, 2)): box(m, hx-w//2, hy-w//2, hz+2.4+i*.8, w, w, 2, 'dtan', 'p')
    m.add('t12', hx, hy-2.05, hz+.7, 'brown', q=FWD); figure(m, 3, -21, 2*PL+.4, 'orange', 'azure', rz=170, arms=(2.6, 2.8)); figure(m, -5.5, -29, 1.2, 'white', 'red', rz=200, arms=(.3, 1.4))
    m.done(); m.H = H; m.crater = np.array((4., 6., 33*PL)); return m
def palm(m, x, y, z, k, rng):
    a = rng.uniform(0, 6.28); lean = rng.uniform(.05, .2); px, py, pz = x, y, z
    for i in range(6):
        q = qaxis((-math.sin(a), math.cos(a), 0), lean*i*.6); m.add('r1', px, py, pz, 'brown' if i % 2 else 'dtan', q=tuple(q), scl=(.75*k, .75*k, .8*k)); v = qrot(q, np.array((0, 0, .98*k))); px, py, pz = px+v[0], py+v[1], pz+v[2]
    for i in range(7): m.add('palm', px, py, pz, 'green' if i % 2 else 'lime', i*360/7+math.degrees(a), scl=.85*k)
    for i in range(3): m.add('rp1', px+.4*math.cos(i*2.1), py+.4*math.sin(i*2.1), pz-.5*k, 'brown', scl=.8)
def boat():
    m = Model(); box(m, -2, -4, 0, 4, 8, 1, 'brown'); m.add('si4', 0, 5, 0, 'brown', 0); box(m, -2, -4, 1.2, 4, 1, 1, 'red'); m.add('r1', 0, 1, 1.2, 'dtan', scl=(.6, .6, 6)); 
    for i in range(4): m.add('t24', 0, 1.1+.35*math.sin(i*.9), 3.2+i*1.9, 'white' if i % 2 else 'red', q=tuple(qmul(BACK, qaxis((0, 0, 1), math.pi/2))), scl=(.95, 1.4-.1*i, .6))
    m.add('t12', 0, 1.6, 10.4, 'black', q=Q((0, 1, 0), 90)); figure(m, 0, -2, 1.2, 'red', 'black', rz=0); return m.done()

# ================================================================== ESTACIÓN ESPACIAL
def planet(R=60, seed=3, hemi=(0, 0, 1), cut=.35, fr=1.):
    """esfera de ladrillos: cáscara a radio R orientando studs hacia fuera (4x4 y 2x4)"""
    m = Model(); rng = np.random.default_rng(seed); step = 4.05; hemi = np.array(hemi, float)/np.linalg.norm(hemi)
    f = rng.standard_normal((7, 3))*1.5*fr; ph = rng.uniform(0, 6, 7)
    f2 = rng.standard_normal((6, 3))*3.2*fr; ph2 = rng.uniform(0, 6, 6)
    nl = int(math.pi*R/step)
    for i in range(nl):
        th = math.pi*(i+.5)/nl; nn = max(1, int(2*math.pi*R*math.sin(th)/step))
        for j in range(nn):
            a = 2*math.pi*(j+.5*(i % 2))/nn; d = np.array((math.sin(th)*math.cos(a), math.sin(th)*math.sin(a), math.cos(th)))
            if d@hemi < cut: continue
            v = sum(math.sin(f[k]@d*1.3+ph[k]) for k in range(7))/3; c2 = sum(math.sin(f2[k]@d+ph2[k]) for k in range(6))/2.4
            land = v > .25; h = 0
            col = 'blue' if v < -.1 else 'azure' if v < .25 else 'sand' if v < .34 else 'green' if v < .8 else 'lime' if v < 1.05 else 'white'
            if land: h = .5
            if c2 > .85: col = 'white'; h = 2.6
            z = Vector(d); e = Vector((-math.sin(a), math.cos(a), 0)); n = z.cross(e); q = Matrix((e, n, z)).transposed().to_quaternion()
            m.add('p44', *(d*(R+h)), col, q=tuple(q))
    return m.done()
def station():
    """anillo + módulos; eje z"""
    m = Model(); R = 17
    for i in range(48):
        a = 2*math.pi*i/48; c = 'white' if i % 6 else 'red'; dg = math.degrees(a)
        m.add('b24', R*math.cos(a), R*math.sin(a), -.6, c, dg, scl=(1.2, .56, 1.3)); m.add('b12', (R+1.35)*math.cos(a), (R+1.35)*math.sin(a), -.4, 'lit' if i % 3 == 0 else 'glass', dg, scl=(.4, .95, .8)); m.add('t24', (R)*math.cos(a), (R)*math.sin(a), 1., 'lgray', dg, scl=(.8, .54, .8))
    for k in range(4):
        a = k*math.pi/2
        for i in range(2, 8): m.add('r2', (i*2)*math.cos(a), (i*2)*math.sin(a), 0, 'lgray' if i % 2 else 'white', q=tuple(qmul(qaxis((0, 0, 1), a), qaxis((0, 1, 0), math.pi/2))), scl=(.8, .8, 1.67))
    for i in range(-5, 8): m.add('r4', 0, 0, i*1.2, ('white', 'white', 'lgray', 'white', 'orange')[i % 5], scl=(1.3, 1.3, 1) if -2 < i < 3 else 1)
    m.add('dome4', 0, 0, 9.6, 'glass'); m.add('cone4', 0, 0, -6, 'dgray', q=Q((1, 0, 0), 180)); m.add('dish4', 0, 0, -8.6, 'goldm', q=Q((1, 0, 0), 180), scl=1.4)
    m.add('bar', 0, 0, 11.5, 'chrome', scl=(1.5, 1.5, 1.6)); m.add('rp1', 0, 0, 17.8, 'glowr')
    for s in (-1, 1):   # paneles solares
        m.add('bar', 0, s*2, 7.2, 'chrome', q=Q((1, 0, 0), -90*s), scl=(1.6, 1.6, 2.2))
        for i in range(5):
            for j in (-1, 1): m.add('p44', j*2.2, s*(10.5+i*4.05), 7.2, 'blue' if (i+j) % 2 else 'navy', scl=(1, .98, .6)); m.add('t14', j*4.35, s*(10.5+i*4.05), 7.2, 'goldm', scl=(.4, 1, .8))
    return m.done()

# ================================================================== PISTA
def track_path(s):
    """curva cerrada paramétrica (metros de stud)"""
    raise NotImplementedError

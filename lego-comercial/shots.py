"""LEGO — BUILD YOUR OWN WORLD. Planos del comercial (24 fps, 120 BPM = 12 fotogramas por pulso)."""
import sys, json, time
from models import *
D2R = math.pi/180
def lerp(a, b, t): return a+(b-a)*t
def vnoise(f, seed=0):
    return np.array([math.sin(f*.21+seed)+.5*math.sin(f*.53+seed*2.1), math.sin(f*.17+seed*1.7)+.5*math.sin(f*.47+seed), math.sin(f*.19+seed*.6)+.5*math.sin(f*.61+seed*3)])
def rvec(rng, n): v = rng.standard_normal((n, 3)); return v/np.linalg.norm(v, axis=1, keepdims=True)

# ------------------------------------------------------------------ ensamblaje
def assemble(M, f, land, start, spin_ax, spin, flight=10., snap=2.2, hover=1.3, pop=3., arc=0., idle=False, drift=None):
    """vuelo -> alineación sobre el destino -> encaje seco. land: fotograma del clic por pieza"""
    t0 = land-flight; u = inout((f-t0)/(flight-snap))[:, None]
    up = qrot(M.quat, np.array((0, 0, 1.)))*(hover*np.minimum(1, M.scl.max(1)))[:, None]; hp = M.pos+up
    st = start if drift is None else start+drift*f
    p = st+(hp-st)*u
    if arc: p[:, 2] += arc*np.sin(np.pi*u[:, 0])
    v = clamp01((f-(land-snap))/snap)[:, None]; p = np.where(f >= (land-snap)[:, None], hp-up*v*v, p)
    q = qmul(M.quat, qaxis(spin_ax, spin*(1-u[:, 0]) + (0 if not idle else 0)))
    s = np.ones(len(land)) if idle else out_back((f-t0)/pop)
    s = np.where((f < t0) & (not idle), 1e-4, np.maximum(s, 1e-4)); return p, q, s

class Scatter:
    """preparación de un ensamblaje: orden por altura + ruido"""
    def __init__(s, M, f0, f1, radius=30, up=(4, 26), key=None, seed=0, spin=5, flight=10, center=None, **k):
        rng = np.random.default_rng(seed); s.M = M; n = len(M); key = M.pos[:, 2]+M.pos[:, 1]*.12 if key is None else key
        r = np.argsort(np.argsort(key+rng.normal(0, .06*(np.ptp(key)+1e-6), n)))/max(1, n-1); s.land = f0+(f1-f0)*r
        a = rng.uniform(0, 2*math.pi, n); d = radius*rng.uniform(.7, 1.3, n); c = M.pos.mean(0) if center is None else np.array(center)
        s.start = np.stack([c[0]+d*np.cos(a), c[1]+d*np.sin(a), M.pos[:, 2]+rng.uniform(*up, n)], 1)
        s.ax = rvec(rng, n); s.sp = rng.uniform(.5, 1, n)*spin; s.k = dict(flight=flight, **k)
    def at(s, f): return assemble(s.M, f, s.land, s.start, s.ax, s.sp, **s.k)

# ------------------------------------------------------------------ texto cinético
_tm = {}
def textmat(front, side, emit=.32):
    k = (front, side, emit)
    m = bpy.data.materials.new('txt'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links; b = N['Principled BSDF']
    g = N.new('ShaderNodeTexCoord'); s = N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Normal'], s.inputs[0])
    r = N.new('ShaderNodeMath'); r.operation = 'GREATER_THAN'; r.inputs[1].default_value = .55; L.new(s.outputs[2], r.inputs[0])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; c = [i for i in mx.inputs if i.type == 'RGBA']; c[0].default_value = (*C[side], 1); c[1].default_value = (*C[front], 1); L.new(r.outputs[0], mx.inputs[0])
    o = [i for i in mx.outputs if i.type == 'RGBA'][0]; L.new(o, b.inputs['Base Color']); L.new(o, b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
    b.inputs['Roughness'].default_value = .14; b.inputs['IOR'].default_value = 1.5; m.cycles.emission_sampling = 'NONE'; return m
class Text:
    """texto 3D. land: fotograma en que golpea la 1.ª letra; step: escalón entre letras; out: salida"""
    def __init__(s, txt, land, size=1., step=1., front='white', side='red', out=None, pos=(0, 0, -10), world=None, extrude=.16, seed=1, mode='slam', emit=.32, tilt=(0, 0), spacing=1.0, line=.92, push=0.):
        s.L = text3d(txt, 'Rubik', size, size*extrude, size*.028, textmat(front, side, emit), spacing, line); s.land = land; s.step = step; s.size = size; s.out = out; s.pos = np.array(pos, float); s.world = world; s.mode = mode; s.push = push
        s.rng = np.random.default_rng(seed); n = len(s.L); s.ax = rvec(s.rng, n); s.tilt = qmul(qaxis((0, 1, 0), tilt[0]), qaxis((1, 0, 0), tilt[1])); s.lands = land+np.arange(n)*step
        s.dirs = rvec(s.rng, n)
    def pose(s, f, cam):
        """devuelve posición, cuaternión, escala por letra (mundo)"""
        if s.world: eye, qc = np.array(s.world[0], float), np.array(s.world[1], float)
        else: eye, qc = cam
        P = []
        for i, (o, c) in enumerate(s.L):
            l = s.lands[i]; u = float(clamp01((f-(l-6))/6)); e = u**2.2; sz = s.size
            off = np.array((0, 0, getattr(s, 'fly', 7)*sz*(1-e))) if s.mode == 'slam' else np.array((0, 5*sz*(1-e), 0))
            ang = (1-e)*1.5; k = 0.0001 if u <= 0 else min(1, .3+u)
            bump = 0 if f < l else .16*math.exp(-(f-l)/2.2)*math.cos((f-l)*1.3); sc = np.array((1+bump*.6, 1+bump*.6, 1-bump*1.5))*k
            p = np.array((c[0], c[1], 0))+off
            if s.out is not None and f > s.out+i*.25:
                w = (f-s.out-i*.25)/8.; p = p+s.dirs[i]*np.array((9, 7, 14))*sz*w**1.6+np.array((0, 0, 6*sz*w*w)); ang += w*4
            z = 1+s.push*(f-s.land)/40.
            q = qmul(qc, qmul(s.tilt, qaxis(s.ax[i], ang))); P.append((eye+qrot(qc, s.pos+qrot(s.tilt, p*z)), q, sc*z))
        return P
    def key(s, f, camf):
        A = s.pose(f-.5, camf(f-.5)); B = s.pose(f+.5, camf(f+.5))
        for (o, _), a, b in zip(s.L, A, B):
            o.animation_data_clear(); o.hide_render = bool(a[2].max() < .01 and b[2].max() < .01)
            qb = b[1] if np.dot(a[1], b[1]) > 0 else -b[1]
            for ff, (p, q, sc) in ((f-.5, a), (f+.5, (b[0], qb, b[2]))):
                o.location = p; o.rotation_quaternion = q; o.scale = sc
                for dp in ('location', 'rotation_quaternion', 'scale'): o.keyframe_insert(dp, frame=ff)
            linear(o)
def linear(o):
    act = o.animation_data.action
    for lay in act.layers:
        for st in lay.strips:
            for cb in st.channelbags:
                for fc in cb.fcurves:
                    for k in fc.keyframe_points: k.interpolation = 'LINEAR'

# ------------------------------------------------------------------ muro de transición (espacio de cámara)
class Wall:
    def __init__(s, colors, seed=0, k=.34, d=5., emit=.22, lens=35):
        if colors == ['white']: emit = .55
        rng = np.random.default_rng(seed); m = Model(); W, H = 5.9, 3.5; s.lens = lens
        nx = int(W/(4*k))+2; ny = int(H/(2*k))+1
        for j in range(ny):
            for i in range(nx):
                c = colors[rng.integers(len(colors))]; m.add('hb24', (i-(nx-1)/2+(.5 if j % 2 else 0)*1)*4*k, (j-(ny-1)/2)*2*k, 0, c, 90, scl=k, fx=(0, emit, 0))
        s.M = m.done(); n = len(m); s.d = d; s.sw = Swarm(m, 'wall'); r = np.hypot(m.pos[:, 0], m.pos[:, 1]*1.6)
        s.r = r/r.max(); s.rng = rng; s.ax = rvec(rng, n); s.j = rng.uniform(0, 1, n); s.ang = np.arctan2(m.pos[:, 1], m.pos[:, 0])+rng.normal(0, .3, n); s.sgn = rng.choice([-1, 1], n)
    def local(s, f, mode, f0):
        M = s.M; z = -s.d
        if mode == 'close':    # f0 = fotograma en que queda sellado; llegan de fuera hacia dentro
            land = f0-.5-(1-(1-s.r))*0-4.5*(s.r*.0+(1-s.r)*.0+s.j)*1.0; u = clamp01((f-(land-6))/6); e = (1-u)**1.7
            p = M.pos+np.stack([np.cos(s.ang)*7*e, np.sin(s.ang)*4.5*e, 3.2*e*(1 if True else 0)], 1); q = qmul(M.quat, qaxis(s.ax, e*3.5)); sc = np.where(u <= 0, 1e-4, 1.)
        else:                  # abre desde el centro
            t0 = f0+s.r*2.2+s.j*1.6; w = np.maximum(0, f-t0)/7.; e = w**1.25
            p = M.pos+np.stack([np.cos(s.ang)*8.5*e, np.sin(s.ang)*6*e, 2.6*e], 1); q = qmul(M.quat, qaxis(s.ax, w*5)); sc = np.where(w > 1.3, 1e-4, 1.)
        return p+np.array((0, 0, z)), q, sc
    def world(s, f, mode, f0, cam):
        p, q, sc = s.local(f, mode, f0); eye, qc = cam
        return eye+qrot(qc, p), qmul(np.broadcast_to(qc, q.shape), q), sc

# ------------------------------------------------------------------ base de plano
class Shot:
    n = 24; lens = 35; wallin = None; wallout = None; dof = None; samples = 1.
    def __init__(s): s.sc = reset(); s.texts = []; s.ev = []; s.build(); s.walls = []; s._wall()
    def _wall(s):
        if s.wallin: s.walls.append((Wall(s.wallin[0], s.wallin[1]), 'open', 0))
        if s.wallout: s.walls.append((Wall(s.wallout[0], s.wallout[1]), 'close', s.n-1))
    def cam(s, f): return (0, -30, 10), (0, 0, 5), 0, s.lens
    def camstate(s, f):
        e, t, r, l = s.cam(f); q = look_quat(e, t, r); return np.array(e, float), np.array(q)
    def upd(s, f): return []
    def render(s, f, path, w, h, spp, still=None):
        sc = s.sc; cam = sc.camera; cam.animation_data_clear(); cam.data.animation_data_clear(); qp = None
        for ff in (f-.5, f+.5):
            e, t, r, l = s.cam(ff); q = look_quat(e, t, r)
            if qp is not None and qp.dot(q) < 0: q.negate()
            qp = q; cam.location = e; cam.rotation_quaternion = q; cam.keyframe_insert('location', frame=ff); cam.keyframe_insert('rotation_quaternion', frame=ff)
        linear(cam); cam.data.lens = s.cam(f)[3]
        if s.dof:
            d, r = s.dof(f); cam.data.dof.use_dof = True; cam.data.dof.focus_distance = d; cam.data.dof.aperture_fstop = cam.data.lens/1000/(2*r)
        for T in s.texts: T.key(f, s.camstate)
        A = s.upd(f-.5); B = s.upd(f+.5)
        for (sw, a), (_, b) in zip(A, B): sw.set(f, a, b)
        for W, mode, f0 in s.walls:
            act = (f < 13) if mode == 'open' else (f > f0-13); W.sw.ob.hide_render = not bool(act)
            k = 35/cam.data.lens
            if act:
                W.d = 5/k; W.sw.set(f, W.world(f-.5, mode, f0, s.camstate(f-.5)), W.world(f+.5, mode, f0, s.camstate(f+.5)))
        for sw in SWARMS: sw.me.update()
        if hasattr(s, 'pre'): s.pre(f)
        r = sc.render; r.resolution_x = w; r.resolution_y = h; sc.cycles.samples = max(1, int(round(spp*s.samples))); r.filepath = path; r.image_settings.file_format = 'PNG'; r.image_settings.compression = 20
        sc.frame_set(f); sc.cycles.seed = f; bpy.ops.render.render(write_still=True)

def studfloor(col, n=10, z=-.4, m=None, cx=0, cy=0, part='p88', sz=8):
    m = m or Model()
    for i in range(-n, n):
        for j in range(-n, n): m.add(part, cx+i*sz+sz/2, cy+j*sz+sz/2, z, col)
    return m
def cyc(colA, colB):
    """fondo de color degradado"""
    return (tuple(np.array(C[colA])*.9), tuple(np.array(C[colB])), (-.15, .7))
MIX = ['red', 'yellow', 'blue', 'green', 'white', 'azure', 'orange']
MIXP = ['b24', 'b22', 'b23', 'b12', 'b14', 'p24', 'p22', 'b11', 's2', 'r2', 'cone', 't24', 'arch', 'cheese', 'r1', 'c242']

# ================================================================== 1 · UNA SOLA PIEZA
class S1(Shot):
    n = 96; wallout = (MIX, 3); lens = 40; IMP = 48
    def build(s):
        rng = np.random.default_rng(5); sc = s.sc; world('studio_small_09', .12, bg=(0, 0, 0))
        micro(plastic())
        s.key = area((-9, 7, 12), (0, 0, 2), 6, 4600, (1, .93, .85)); s.rim = area((10, 9, 5), (0, 0, 2), 5, 3600, (.75, .86, 1)); s.fill = area((0, -26, 26), (0, 0, 4), 18, 0)
        m = Model(); m.add('hb24', 0, 0, .2, 'red', 28); s.hero = Swarm(m, 'hero'); s.qf = m.quat[0]
        F = Model()
        for i in range(-22, 22):
            for j in range(-14, 30): F.add('b22', i*2+1, j*2+1, -1.2, 'black')
        F.done(); F.col[:] = np.array(C['black'])*.7; s.F = F; s.floor = Swarm(F, 'floor'); s.fr = np.hypot(F.pos[:, 0], F.pos[:, 1])
        P = Model()
        while len(P._p) < 380:
            x, y = rng.uniform(-24, 24), rng.uniform(-11, 24); r = math.hypot(x, y)
            if r < 3.2: continue
            z = rng.uniform(1.2, 15)
            t = 33.5/max(1, y+23.5); X, Z = x*t, 7.2+(z-7.2)*t
            if y < 11 and abs(X) < 17 and 2.2 < Z < 13.6: continue
            if y >= 11 and rng.random() < .35: continue
            if y < -4 and abs(x) < 9 or (y < 3 and z > 3.2 and abs(x) < 15): continue
            c = MIX[rng.integers(7)]; P.add(('hb24', 'hb22', 'hb12', 'hb23')[rng.integers(4)] if y < 3 and rng.random() < .6 else MIXP[rng.integers(len(MIXP))], x, y, z, c, fx=FXD['gloww'] if 0 else (0, 0, 0))
        s.P = P.done(); s.pieces = Swarm(P, 'pieces'); n = len(P); s.pr = np.hypot(P.pos[:, 0], P.pos[:, 1]); s.ax = rvec(rng, n); s.a0 = rng.uniform(0, 6, n); s.w = rng.uniform(.035, .1, n)*rng.choice([-1, 1], n)
        s.t = Text('TODO COMIENZA\nCON UNA PIEZA.', 52, 4.5, .4, 'white', 'red', None, (0, 0, 0), world=((0, 10, 8.1), qaxis((1, 0, 0), math.pi/2-.06)), emit=.42); s.texts = [s.t]
        s.ev = [('impact', s.IMP, 1)]+[('text', l, .5) for l in s.t.lands[::3]]
    def zh(s, f): u = clamp01(f/s.IMP); return .2+30*(1-u**1.55)
    def cam(s, f):
        z = s.zh(f); u = smooth(f/s.IMP); a = lerp(-2.35, -1.62, u); d = lerp(8.2, 10.5, u); h = lerp(3.2, 1.1, u)
        e = np.array((d*math.cos(a), d*math.sin(a), z+h)); t = np.array((0, 0, z+.5))
        if f > s.IMP:
            v = f-s.IMP; w = out_expo(v/26.); e = e+(np.array((0, -23, 6.5))-e)*w+np.array((0, .085*v, .012*v)); t = t+(np.array((0, 6, 7.))-t)*w
            sh = .5*math.exp(-v/4.); e = e+vnoise(f*9, 2)*sh*.35; t = t+vnoise(f*11, 5)*sh*.3
        return e, t, 0, 40
    dof = lambda s, f: (float(np.linalg.norm(np.array(s.cam(f)[0])-np.array((0, 0, s.zh(f)+.5)))) if f < 50 else lerp(12, 34, float(smooth((f-50)/10))), .035 if f < 54 else .045)
    def upd(s, f):
        u = clamp01(f/s.IMP); z = s.zh(f); q = qmul(s.qf, qmul(qaxis((.6, .75, .3), (1-u)**1.1*5.2), qaxis((1, .1, 0), (1-u)*1.6)))
        if f > s.IMP: v = f-s.IMP; z = .2+max(0, .55*math.sin(min(v/9, 1)*math.pi)*1.3)
        hero = (np.array([[0, 0, z]]), q[None], None)
        t = f-s.IMP; fp = s.F.pos.copy(); R = 1.75*t if t > 0 else -99
        h = 1.5*np.exp(-((s.fr-R)/2.0)**2)*np.exp(-s.fr/26)*(t > 0); fp[:, 2] += h; s.glow = h
        tt = s.IMP+s.pr/1.75; g = out_cubic((f-tt)/22.); p = s.P.pos.copy(); p[:, 2] = -1+(p[:, 2]+1)*g; p[:, 2] += (.35*np.sin(f*.09+s.a0)+.018*np.maximum(0, f-tt))*g
        q2 = qaxis(s.ax, s.a0+s.w*f+(1-g)*4); return [(s.hero, hero), (s.floor, (fp, s.F.quat, None)), (s.pieces, (p, q2, np.maximum(1e-4, out_back((f-tt)/7.))))]
    def pre(s, f):
        s.upd(f); fx = np.zeros((len(s.fr), 3)); fx[:, 1] = np.clip(s.glow*.6, 0, .42); s.floor.fx(fx)
        c = np.repeat((np.array(C['black'])*.7)[None], len(s.fr), 0); g = clamp01(s.glow*2.5)[:, None]; s.floor.color(c*(1-g)+np.array((1., .22, .02))*g)
        t = f-s.IMP; w = float(smooth(t/16)) if t > 0 else 0
        s.fill.data.energy = 9000*w; s.key.data.energy = lerp(4600, 6500, w); s.rim.data.energy = lerp(3600, 6000, w)
        for o, k in ((s.key, (-9, 7, 12)), (s.rim, (10, 9, 5))):
            z = 0 if t > 0 else s.zh(f); o.location = (k[0]*(1+w), k[1]*(1+w*1.2), k[2]*(1+w*.8)+z); o.rotation_quaternion = look_quat(o.location, (0, 0, z+1))

# ================================================================== 2 · CONSTRUCCIÓN
class S2a(Shot):
    """macro: encajes"""
    n = 12; wallin = (MIX, 3)
    def build(s):
        world('studio_small_09', .75, bg=cyc('red', 'red')); area((-8, -8, 14), (0, 0, 1), 6, 1500); area((9, 5, 6), (0, 0, 1), 5, 700, (.8, .9, 1)); area((2, -14, 3), (0, 0, 1.5), 6, 900); micro(plastic())
        m = Model(); m.add('hb24', 0, 0, 0, 'blue', 90); m.add('hb24', -4.02, 0, 0, 'white', 90); m.add('hb24', 4.02, 0, 0, 'green', 90); m.add('hb24', -2, 2, 0, 'orange', 90); m.add('hb24', 2.02, 2.02, 0, 'azure', 90)
        m.add('hb24', 1, 0, 1.2, 'yellow', 90); m.add('hb24', -3, 0, 1.2, 'red', 90); m.add('hb22', 0, 0, 2.4, 'white', 0); s.M = m.done(); s.sw = Swarm(m)
        s.land = np.array([-9.]*5+[3.5, 6., 9.]); n = len(m); rng = np.random.default_rng(2)
        s.st = m.pos+np.array((0, 0, 7.))+rng.uniform(-3, 3, (n, 3)); s.ax = rvec(rng, n); s.ev = [('clack', l, 1) for l in s.land[-3:]]
    def cam(s, f): u = f/12; a = lerp(-1.95, -1.65, u); d = lerp(9.6, 7.8, u); return (d*math.cos(a), d*math.sin(a), 3.6-.5*u), (0, 0, 1.55+.3*u), 0, 45
    dof = lambda s, f: (8.2-1.6*f/12, .045)
    def upd(s, f): return [(s.sw, assemble(s.M, f, s.land, s.st, s.ax, np.full(len(s.land), 2.2), flight=6, snap=1.8, hover=1.1, idle=True))]

class S2b(Shot):
    """automóvil"""
    n = 24
    def build(s):
        world('studio_small_09', .6, bg=cyc('yellow', 'yellow')); area((-25, -20, 40), (0, 0, 0), 22, 19000); area((25, 25, 18), (0, 0, 2), 14, 6500, (1, .95, .9))
        s.fl = Swarm(studfloor('yellow', 12)); s.M = car(); s.sw = Swarm(s.M); key = s.M.pos[:, 2]*1.+.04*s.M.pos[:, 1]; key[s.M.wheels] = 5.2+.4*(np.arange(8)//2); s.A = Scatter(s.M, 1, 13, 17, (2, 14), key, 3, 6, 9)
        s.ev = [('clicks', l, 1) for l in s.A.land]+[('clack', 13, 1), ('engine', 16, 1)]
    def cam(s, f): u = f/24; e = out_cubic(u); a = lerp(3.6, .95, e); d = lerp(46, 25, e); return (d*math.cos(a), d*math.sin(a), lerp(17, 6.5, e)), (0, lerp(0, 1.5, u)+max(0, f-18)*.35, 1.6), lerp(-.12, .05, u), lerp(34, 40, u)
    def upd(s, f):
        p, q, sc = s.A.at(f); g = max(0, f-18); d = .16*g**2.35; p = p.copy(); p[:, 1] += d-.5*math.sin(min(1, max(0, f-15)/3.)*math.pi)
        w = s.M.wheels; q = q.copy(); q[w] = qmul(qaxis((1, 0, 0), np.full(len(w), -d/1.25)), q[w]); return [(s.sw, (p, q, sc))]

class S2c(Shot):
    """robot gigante"""
    n = 24
    def build(s):
        world('studio_small_09', .75, bg=cyc('red', 'red')); area((-40, -45, 60), (0, 0, 15), 34, 90000); area((45, 20, 30), (0, 0, 18), 20, 36000, (.8, .9, 1)); s.fl = Swarm(studfloor('red', 12))
        s.M = robot(); s.sw = Swarm(s.M); s.A = Scatter(s.M, 1, 15, 30, (0, 22), s.M.pos[:, 2]+0, 4, 6, 9); s.ev = [('clicks', l, 1) for l in s.A.land]+[('clack', 15.5, 1), ('servo', 17, 1)]
    def cam(s, f): u = smooth(f/22); a = lerp(-2.45, -1.32, u); d = lerp(28, 60, u); return (d*math.cos(a), d*math.sin(a), lerp(3, 9.5, u)), (0, 0, lerp(3, 22, u)), lerp(.1, -.03, u), 28
    def upd(s, f): p, q, sc = s.A.at(f); p, q = robot_pose(s.M, p, q, float(out_back((f-16)/6.))); return [(s.sw, (p, q, sc))]
def robot_pose(M, p, q, k, walk=0):
    p = p.copy(); q = q.copy(); g = M.group
    def rot(mask, piv, Qr): p[mask] = qrot(Qr, p[mask]-piv)+piv; q[mask] = qmul(np.broadcast_to(Qr, q[mask].shape), q[mask])
    z = M.shoulder
    rot(g == 'armL', np.array((-9., 0, z)), qmul(qaxis((0, 1, 0), .5*k), qaxis((1, 0, 0), -.35*k))); rot(g == 'armR', np.array((9., 0, z)), qmul(qaxis((0, 1, 0), -.25*k), qaxis((1, 0, 0), -2.5*k))); rot(g == 'head', np.array((0, 0, z)), qaxis((0, 0, 1), .3*k)); return p, q

class S2d(Shot):
    """edificio futurista en time-lapse"""
    n = 24
    def build(s):
        world('studio_small_09', .75, bg=cyc('blue', 'azure')); area((-60, -40, 90), (0, 0, 25), 40, 160000); area((50, 40, 40), (0, 0, 30), 30, 60000, (1, .9, .8)); area((-10, -110, 40), (0, 0, 20), 50, 90000)
        m = studfloor('blue', 12); m._p += legolize(np.ones((2, 28, 28), int), [None, 'lgray'], 'p', (-14, -14, 0), hollow=False, big=True)._p
        rng = np.random.default_rng(4)
        for k in range(14): a = k/14*6.28+.2; tree(m, round(11.5*math.cos(a)), round(11.5*math.sin(a)), .8, 1.3)
        s.fl = Swarm(m); T = tower(16, 16, 36, 'twist', ('white', 'glass', 'azure'), 3, .2, 'lit').moved((0, 0, .8)); B = [tower(8, 8, h, st, pal, 5+i, .2, 'litc').moved((x, y, 0)) for i, (x, y, h, st, pal) in enumerate([(-26, 4, 16, 'round', PALS[5]), (25, 10, 21, 'step', PALS[2]), (6, 28, 25, 'rib', PALS[7]), (-20, 30, 20, 'flare', PALS[3]), (30, -16, 9, 'rib', PALS[6]), (-30, -20, 7, 'step', PALS[1]), (34, 34, 24, 'round', PALS[0])])]
        s.M = join(T, *B); s.sw = Swarm(s.M); s.A = Scatter(s.M, 1, 18, 11, (4, 18), s.M.pos[:, 2], 6, 5, 7, snap=1.8); s.ev = [('clicks', l, 1) for l in s.A.land]+[('clack', 18, 1), ('whoosh', 14, .7)]
    def cam(s, f): u = smooth(f/21); a = lerp(-2.6, -.75, u); d = lerp(54, 74, u); return (d*math.cos(a), d*math.sin(a), lerp(6, 46, u)), (0, 0, lerp(6, 25, u)), lerp(-.12, .04, u), lerp(26, 30, u)
    def upd(s, f): return [(s.sw, s.A.at(f))]

class S2e(Shot):
    """nave + IMAGINA."""
    n = 36; wallout = (MIX, 9)
    def build(s):
        world('studio_small_09', .8, bg=cyc('green', 'green')); area((-40, -50, 50), (0, 0, 5), 30, 75000); area((40, 10, 40), (0, 0, 5), 24, 36000, (.9, 1, .95))
        s.M = ship(); s.sw = Swarm(s.M); s.A = Scatter(s.M, 1, 12, 26, (-12, 18), s.M.pos[:, 1]*.6-abs(s.M.pos[:, 0])*.4*-1, 4, 6, 9, center=(0, 0, 0))
        s.t = Text('IMAGINA.', 13, 28, .7, 'white', 'dgreen', None, (0, 0, 0), world=((0, 30, 9), qaxis((1, 0, 0), math.pi/2)), emit=.42); s.t.fly = 1.6; s.texts = [s.t]
        rng = np.random.default_rng(3); D = Model()
        for _ in range(110): D.add(MIXP[rng.integers(len(MIXP))], rng.uniform(-70, 70), rng.uniform(34, 80), rng.uniform(-30, 45), 'green' if rng.random() < .6 else 'lime', scl=rng.uniform(1, 2.6))
        s.D = D.done(); s.d = Swarm(D); s.dax = rvec(rng, len(D)); s.ev = [('clicks', l, 1) for l in s.A.land]+[('clack', 12, 1), ('jet', 15, 1)]+[('text', l, .8) for l in s.t.lands]
    def cam(s, f): u = smooth(f/18); a = lerp(-2.3, -1.57, u); d = lerp(44, 62, u)+f*.12; return (d*math.cos(a), d*math.sin(a), lerp(18, 5, u)), (0, lerp(0, 6, u), lerp(0, 6.5, u)), lerp(.15, 0, u), 30
    def upd(s, f):
        p, q, sc = s.A.at(f); g = max(0, f-14); w = .055*g**2.75; roll = .5*float(smooth(g/10)); Qr = qmul(qaxis((1, 0, 0), -.22*float(smooth(g/7))), qaxis((0, 1, 0), roll*.7))
        c = np.array((0, -w+1.2*math.sin(f*.15), -5+.0026*g**3.35)); p = qrot(Qr, p)+c; q = qmul(np.broadcast_to(Qr, q.shape), q)
        return [(s.sw, (p, q, sc)), (s.d, (s.D.pos, qaxis(s.dax, .03*f+np.arange(len(s.D))), None))]

# ================================================================== 3 · MUNDOS
class S3a(Shot):
    """ciudad futurista — CREA."""
    n = 36; wallin = (MIX, 9)
    def build(s):
        world('studio_small_09', .42, bg=((1., .36, .12), (.05, .03, .16), (-.02, .42), (.55, .1, .34))); sun((-.55, .75, -.33), 3.2, (1, .62, .38), .02); area((0, -120, 90), (0, 0, 10), 90, 260000, (.55, .62, 1))
        M = city(84, 2, maxh=34, density=1); far = M.pos[:, 1]; s.static = Swarm(M.pick(far < 4)); s.M = M.pick((far >= 4) & (M.pos[:, 2] >= .3)); s.base = Swarm(M.pick((far >= 4) & (M.pos[:, 2] < .3)))
        s.sw = Swarm(s.M); rng = np.random.default_rng(1); m = s.M; n = len(m); s.land = 4+np.clip((m.pos[:, 1]-4)/80, 0, 1)*14+m.pos[:, 2]*.13+rng.uniform(0, 2, n); s.st = m.pos+np.stack([rng.normal(0, 3, n), rng.normal(0, 3, n), rng.uniform(16, 34, n)], 1); s.ax = rvec(rng, n); s.sp = rng.uniform(1, 4, n)
        s.cars = [];
        for i in range(16):
            sg = 1 if i % 2 else -1; c = minicar(MIX[i % 7]).moved(rz=0 if sg > 0 else 180); s.cars.append((Swarm(c), c, sg, rng.uniform(-70, 80), rng.choice([1, 7, 12, 17]), rng.uniform(1.2, 2.2)))
        s.t = Text('CREA.', 10, 1.3, 1., 'white', 'magenta', None, (0, .05, -3.6), emit=.5, push=.05); s.texts = [s.t]; s.ev = [('text', l, 1) for l in s.t.lands]+[('clicks', l, .3) for l in s.land[::12]]+[('fly', 0, 1)]
    X0 = -4
    def cam(s, f): u = f/36; y = lerp(-84, 2, 1-(1-u)**1.35); z = 12+9*math.sin(u*2.2); return (s.X0+.8*math.sin(u*4), y, z), (s.X0+1.*math.sin(u*4+.9), y+30, z+2.5+3*u), .16*math.sin(u*5), 27
    def upd(s, f):
        o = [(s.sw, assemble(s.M, f, s.land, s.st, s.ax, s.sp, flight=9, snap=2, hover=1))]
        for sw, c, sg, y0, z, v in s.cars: p = c.pos*1.1+np.array((s.X0+sg*3.4, y0+sg*v*f, z)); o.append((sw, (p, c.quat, np.full(len(c), 1.1))))
        return o

def fire(rng, n): return dict(ph=rng.uniform(0, 1, n), v=rvec(rng, n), ax=rvec(rng, n), k=rng.uniform(.6, 1.4, n))
class S3b(Shot):
    """mundo de fantasía: castillo + dragón"""
    n = 36
    def build(s):
        world('kloofendal_48d_partly_cloudy_puresky', .75, 1.2, bg=((.62, .83, .98), (.06, .3, .75), (.0, .5))); sun((-.6, .55, -.5), 4.2, (1, .86, .66), .02)
        s.M = fantasy(72, 4, circ=False); s.sw = Swarm(s.M); s.z = s.M.H[72, 72]*PL
        s.D = Dragon(); s.d = Swarm(s.D.m, 'dragon'); rng = np.random.default_rng(3)
        F = Model(); 
        for i in range(90): F.add('flame' if i % 3 else 'gem', 0, 0, 0, ('glowo', 'lit', 'tyel')[i % 3])
        s.F = F.done(); s.f = Swarm(F); s.fr = fire(rng, 90)
        W = Model()
        for _ in range(16):
            x, y, z = rng.uniform(-150, 150), rng.uniform(60, 190), rng.uniform(45, 85)
            for k in range(9): W.add('b24', x+rng.uniform(-9, 9), y+rng.uniform(-3, 3), z+rng.uniform(0, 3), 'white', scl=2.2, fx=(0, .25, 0))
        Swarm(W); s.ev = [('wing', 6, 1), ('wing', 15, 1), ('wing', 24, 1), ('fire', 13, 1), ('fly', 0, .8)]
    K = 1.25
    def path(s, u): a = -2.75+u*.0305; return (31*math.cos(a), 31*math.sin(a)-2, s.z+20+5*math.sin(a*2+.6))
    def cam(s, f): u = f/36; a = lerp(-2.02, -1.12, smooth(u)); d = lerp(74, 55, u); return (d*math.cos(a), d*math.sin(a), s.z+lerp(9, 22, smooth(u))), (0, -2, s.z+lerp(17, 13, u)), .07*math.sin(u*3), 28
    def upd(s, f):
        u0 = 2+f*1.75; p, q = s.D.pose(s.path, u0, .15+.7*math.sin(f*.36), k=s.K); o = [(s.d, (p, q, np.full(len(p), s.K)))]
        h = np.array(s.path(u0+3.5)); d = np.array(s.path(u0+5))-np.array(s.path(u0+2)); d /= np.linalg.norm(d); d = d*.8+np.array((0, 0, -.38))
        a = ((f/11.+s.fr['ph']) % 1); on = float(smooth((f-11)/3)*(1-smooth((f-31)/3)))
        P = h+d*(a*21)[:, None]+s.fr['v']*(a*4.2)[:, None]; Qd = np.array(Vector(d).to_track_quat('Z', 'Y')); o.append((s.f, (P, qmul(np.broadcast_to(Qd, (90, 4)), qaxis(s.fr['ax'], a*1.2)), np.maximum(1e-4, on*s.fr['k']*(.6+2.4*a)*np.clip((1-a)*3, 0, 1))))); return o

class S3c(Shot):
    """estación espacial — EXPLORA."""
    n = 36
    def build(s):
        world('studio_small_09', .09, bg=(.0015, .002, .008)); sun((.75, .45, -.42), 5.5, (1, .96, .9), .01); area((-60, -60, -10), (0, 0, 0), 60, 26000, (.25, .45, 1))
        P = planet(150, 11, hemi=(0, -.35, 1), cut=.45, fr=2.6); P = P.moved((20, 95, -172)); Swarm(P, 'planet')
        bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=149.6, location=(20, 95, -172)); bpy.context.object.data.materials.append(simple('mar', np.array(C['blue'])*.35, .4))
        rng = np.random.default_rng(8); S = Model(); n = 420; d = rvec(rng, n)
        for v in d: S.add('rp1', *(v*700), 'gloww' if rng.random() < .8 else 'glowb', scl=rng.uniform(2, 5))
        Swarm(S); s.M = station(); s.sw = Swarm(s.M); s.S = ship('white', 'red', 'yellow'); s.s = Swarm(s.S); A = Model(); figure(A, 0, 0, 0, 'white', 'white', 0, 'white', 'goldm', (1.9, .7)); box(A, -1, -1, .95, 2, 1, 1, 'lgray') if 0 else A.add('b12', 0, -.75, 1.1, 'lgray', 90, scl=(.9, .8, 1.1)); s.Am = A.done(); s.a = Swarm(A)
        s.t = Text('EXPLORA.', 8, 2.0, .8, 'white', 'blue', None, (0, -.95, -7.2), emit=.5, push=.05); s.texts = [s.t]; s.ev = [('text', l, 1) for l in s.t.lands]+[('jet', 2, 1), ('space', 0, 1)]
    def cam(s, f): u = f/36; a = lerp(-2.25, -1.45, smooth(u)); d = lerp(74, 47, out_cubic(u)); return (d*math.cos(a), d*math.sin(a), lerp(26, 9, u)), (0, 0, lerp(-3, -4, u)), lerp(-.2, .06, smooth(u)), 28
    def upd(s, f):
        Qt = qmul(qaxis((1, .25, 0), .42), qaxis((0, 0, 1), .022*f)); M = s.M; o = [(s.sw, (qrot(Qt, M.pos), qmul(np.broadcast_to(Qt, M.quat.shape), M.quat), None))]
        t = (f-2)/26.; a = np.array((-78, -30, 30.)); b = np.array((70, 6, 8.)); c = a+(b-a)*t; dr = (b-a)/np.linalg.norm(b-a); Qs = qmul(np.array(Vector(-dr).to_track_quat('Y', 'Z')), qaxis((0, 1, 0), -.7+t)); k = .62
        o.append((s.s, (qrot(Qs, s.S.pos*k)+c, qmul(np.broadcast_to(Qs, s.S.quat.shape), s.S.quat), np.full(len(s.S), k))))
        e, qc = s.camstate(f); Qa = qmul(qc, qmul(qaxis((1, 0, 0), -1.45), qmul(qaxis((0, 0, 1), math.pi-.35+.012*f), qaxis((1, .3, .2), .25+.01*f)))); cc = e+qrot(qc, np.array((4.7-.02*f, -.75+.02*f, -9.6))); k = .72
        o.append((s.a, (qrot(Qa, s.Am.pos*k)+cc, qmul(np.broadcast_to(Qa, s.Am.quat.shape), s.Am.quat), np.full(len(s.Am), k)))); return o

class Volcano:
    def __init__(s, crater, n=230, seed=2, k=1., g=.055):
        rng = np.random.default_rng(seed); s.c = np.array(crater); s.n = n; s.per = rng.uniform(26, 40, n); s.ph = rng.uniform(0, 40, n); a = rng.uniform(0, 6.283, n); r = rng.uniform(.05, .36, n); s.v = np.stack([r*np.cos(a), r*np.sin(a), rng.uniform(.85, 1.65, n)], 1)*k; s.g = g*k; s.ax = rvec(rng, n)
        m = Model()
        for i in range(n): m.add(('rp1', 'r1', 'b11', 'p22')[i % 4], 0, 0, 0, ('lava', 'glowo', 'lava2', 'dgray')[i % 4], scl=1.1*k)
        s.nS = 70; s.sm = Model(); s.sr = rng.uniform(0, 1, s.nS); s.sv = rvec(rng, s.nS)
        for i in range(s.nS): s.sm.add(('leaf', 'r2', 'b22')[i % 3], 0, 0, 0, ('lgray', 'dgray', 'white')[i % 3])
        s.m = m.done(); s.sm.done(); s.sw = Swarm(m); s.ss = Swarm(s.sm); s.k = k
    def at(s, f, d=np.zeros(3)):
        t = (f+s.ph) % s.per; p = s.c+d+s.v*t[:, None]; p[:, 2] -= .5*s.g*t*t*1.35; sc = np.where(t < .7, 1e-4, 1)*np.where(p[:, 2] < s.c[2]-26*s.k, 1e-4, 1.)
        a = (f/46.+s.sr) % 1; q = s.c+d+np.stack([a*17+s.sv[:, 0]*(2+7*a), a*5+s.sv[:, 1]*(2+7*a), 2+a*34+s.sv[:, 2]*3], 1)*s.k; return [(s.sw, (p, qaxis(s.ax, t*.35), sc)), (s.ss, (q, qaxis(s.sv, a*2+s.sr*6), np.maximum(1e-4, np.clip(a*8, 0, 1)*np.clip((1-a)*4, 0, 1)*(1.3+2.6*a)*s.k)))]
class S3d(Shot):
    """isla tropical con volcán"""
    n = 36
    def build(s):
        world('kloofendal_48d_partly_cloudy_puresky', .8, 2.4, bg=((.72, .9, .98), (.04, .38, .85), (.0, .45))); sun((.55, .5, -.62), 4.4, (1, .92, .78), .02)
        s.M = island(32, 7); s.M = s.M.moved((0, 0, -.5)); Swarm(s.M); s.V = Volcano((4, 6, 13.)); point((4, 6, 17), 9000, (1, .35, .08), 2.5)
        m = Model()
        for i in range(-34, 34):
            for j in range(-20, 52):
                x, y = i*4+2, j*4+2
                if math.hypot(x, y) > 13: m.add('p44', x, y, 0, 'azure')
        s.W = m.done(); s.w = Swarm(m); s.B = boat(); s.b = Swarm(s.B); W = Model(); rng = np.random.default_rng(3)
        for _ in range(14):
            x, y, z = rng.uniform(-170, 170), rng.uniform(110, 210), rng.uniform(30, 80)
            for k in range(9): W.add('b24', x+rng.uniform(-9, 9), y+rng.uniform(-3, 3), z+rng.uniform(0, 3), 'white', scl=2.2, fx=(0, .25, 0))
        Swarm(W); s.ev = [('boom', 1, 1), ('waves', 0, 1), ('fly', 6, .7)]
    def h(s, x, y, f): return .75*np.sin(x*.13+f*.28)+.55*np.sin(y*.17-x*.05+f*.23)+.3*np.sin((x+y)*.31+f*.4)
    def cam(s, f): u = f/36; a = lerp(-2.35, -1.2, smooth(u)); d = lerp(64, 47, u); return (d*math.cos(a), d*math.sin(a), lerp(3.2, 21, smooth(u))), (2, 3, lerp(9.5, 9.5, u)), lerp(-.1, .05, u), 28
    def upd(s, f):
        p = s.W.pos.copy(); r = np.hypot(p[:, 0], p[:, 1]); h = s.h(p[:, 0], p[:, 1], f)*clamp01((r-16)/22); p[:, 2] = -.75+h-.4; bx, by = lerp(27, 35, f/36), lerp(-27, -21, f/36); bz = s.h(bx, by, f)*.9-.5; Qb = qmul(qaxis((0, 0, 1), -1.2), qaxis((1, 0, 0), .1*math.sin(f*.25)))
        return [(s.w, (p, s.W.quat, None)), (s.b, (qrot(Qb, s.B.pos)+np.array((bx, by, bz)), qmul(np.broadcast_to(Qb, s.B.quat.shape), s.B.quat), None))]+s.V.at(f+30)
    def pre(s, f):
        p = s.W.pos; h = s.h(p[:, 0], p[:, 1], f)[:, None]; r = np.hypot(p[:, 0], p[:, 1])[:, None]; a = np.array(C['blue']); b = np.array(C['azure']); w = np.array(C['white']); c = a+(b-a)*clamp01((h+1.1)/1.7); c = np.where(h > 1.12, w, c); c = np.where((r < 31)&(h>-.3), b*.6+np.array(C['aqua'])*.5, c); s.w.color(c)

class S3e(Shot):
    """pista de carreras; el auto explota en piezas y se rearma como robot — TRANSFORMA."""
    n = 48; wallout = (['white'], 21); BO = 23
    def build(s):
        world('kloofendal_48d_partly_cloudy_puresky', .8, .5, bg=((.8, .92, 1), (.05, .33, .85), (.0, .45))); sun((.5, -.6, -.6), 4.2, (1, .93, .82), .02); rng = np.random.default_rng(6)
        m = Model(); 
        for j in range(-6, 48):
            y = j*8+4
            for i in range(-2, 2): m.add('p88', i*8+4, y, -.4, 'dgray')
            for sx in (-1, 1):
                for k in range(2): m.add('b14', sx*16.5, y-2+k*4, -.4, 'red' if (j*2+k) % 2 else 'white'); m.add('b14', sx*17.5, y-2+k*4, -.4, 'white' if (j*2+k) % 2 else 'red')
                for i in range(7): m.add('p88', sx*(22+i*8), y, -.6, 'green' if (i+j) % 2 else 'lime')
            for l in (-5.3, 5.3): m.add('t14', l, y, -.1, 'white', scl=(.6, 1, .6))
        for sx in (-1, 1):
            for blk in range(4):
                y0 = 10+blk*62
                for t in range(6):
                    box(m, int(min(sx*(24+t*3), sx*(27+t*3))), y0, -.4, 3, 40, 1+t*1, ('blue', 'dblue', 'red', 'azure')[blk % 4], seed=t, maxlen=6)
                    for k in range(13):
                        if rng.random() < .85: figure(m, sx*(25.5+t*3), y0+1.5+k*3+rng.uniform(-.4, .4), .8+t*1.2, MIX[rng.integers(7)], ['blue', 'black', 'dgray', 'red'][rng.integers(4)], 90*sx, arms=(rng.uniform(.2, 3), rng.uniform(.2, 3)))
                for k in range(5): m.add('bar', sx*21, y0+k*10, 0, 'chrome', scl=(2, 2, 2.4)); m.add('t24', sx*21, y0+k*10+2.1, 8, MIX[(k+blk) % 7], q=tuple(qmul(Q((0, 0, 1), 90), Q((1, 0, 0), 90))), scl=(1, 1, .4))
        for y0 in (62, 186):
            for sx in (-1, 1): box(m, sx*19-1, y0, 0, 2, 2, 12, 'white', seed=2)
            for i in range(20):
                for k in range(3): m.add('b22', -19+i*2, y0+1, 14.4+k*1.2, 'black' if (i+k) % 2 else 'white')
        Swarm(m); s.n0 = len(m)
        s.cars = [(car(*c), x, y, v) for c, x, y, v in ((('red', 'white'), 0, 0, 3.4), (('blue', 'yellow'), -10, 9, 3.32), (('yellow', 'black'), 10, -9, 3.6), (('green', 'white'), -10.5, -25, 3.62), (('white', 'red'), 10.5, 24, 3.3), (('orange', 'dblue'), 0, -34, 3.4))]; s.cs = [Swarm(c[0]) for c in s.cars]
        s.R = robot('red', 'white', 'lgray').moved((0, 0, 0), 180); s.R.group = robot('red', 'white').group; s.R.shoulder = robot().shoulder; s.r = Swarm(s.R); K = s.cars[0][0]; n = len(s.R); idx = rng.integers(0, len(K), n); s.from_ = K.pos[idx]; s.ax = rvec(rng, n); s.dir = rvec(rng, n)*np.array((1, .7, 1))+np.array((0, 0, .55)); s.dst = rng.uniform(5, 17, n)
        z = s.R.pos[:, 2]; s.land = s.BO+7+z/z.max()*7+rng.uniform(0, 2, n)
        s.t = Text('TRANSFORMA.', 29, 1.5, .5, 'white', 'red', None, (0, -1.32, -7.2), emit=.5, push=.04); s.texts = [s.t]
        s.ev = [('engine', 0, 1), ('pass', 8, 1), ('burst', s.BO, 1), ('clack', s.BO+16, 1)]+[('clicks', l, 1) for l in s.land]+[('text', l, 1) for l in s.t.lands[::2]]
    def y(s, f): return 3.4*f if f < s.BO else 3.4*s.BO+(1-math.exp(-(f-s.BO)/9.))*3.4*9
    def cam(s, f):
        y = s.y(f); u = smooth(f/s.BO); a = np.array((lerp(-4.9, 4.6, u), y+lerp(17, 31, u), lerp(1.5, 4.2, u))); t = np.array((0, y+lerp(6, 3, u), 2.2))
        if f > s.BO-1:
            w = smooth((f-s.BO+1)/14.); a = a+(np.array((-15, y+47, 5.5))-a)*w; t = t+(np.array((0, y, 15.5))-t)*w
        a = a+vnoise(f*2.5, 1)*.05*(1-.7*float(smooth((f-s.BO)/8))); return a, t, lerp(.09, 0, u), lerp(24, 27, u)
    def upd(s, f):
        o = []
        for i, ((c, x, y0, v), sw) in enumerate(zip(s.cars, s.cs)):
            yy = (s.y(f) if i == 0 else y0+v*f+(0 if f < s.BO else (f-s.BO)**2*.16)); xx = x+(0 if i == 0 else .5*math.sin(f*.1+i)); q = c.quat.copy(); w = c.wheels; q[w] = qmul(qaxis((1, 0, 0), np.full(len(w), -yy/1.25)), q[w]); sc = np.full(len(c), 1. if (i or f < s.BO) else 1e-4); o.append((sw, (c.pos+np.array((xx, yy, .05)), q, sc)))
        t = f-s.BO; R = s.R; y = np.array((0, s.y(f), 0)); b = out_cubic(t/7.); ex = s.from_+s.dir*(s.dst*b)[:, None]; ex[:, 2] = np.maximum(ex[:, 2], .3)
        P, Qq, sc = assemble(R, f, s.land, ex, s.ax, 1.+3*np.ones(len(R))*b, flight=9, snap=2, hover=1.2, idle=True); P, Qq = robot_pose2(R, P, Qq, float(out_back((f-s.BO-15.5)/5.))); o.append((s.r, (P+y, Qq, np.maximum(1e-4, clamp01(t/2.5)*np.ones(len(R)))))); return o
def robot_pose2(M, p, q, k):
    p = p.copy(); q = q.copy(); g = M.group; z = M.shoulder
    def rot(mask, piv, Qr): p[mask] = qrot(Qr, p[mask]-piv)+piv; q[mask] = qmul(np.broadcast_to(Qr, q[mask].shape), q[mask])
    rot(g == 'armL', np.array((9., 0, z)), qmul(qaxis((0, 1, 0), -.45*k), qaxis((1, 0, 0), 2.5*k))); rot(g == 'armR', np.array((-9., 0, z)), qmul(qaxis((0, 1, 0), .45*k), qaxis((1, 0, 0), 2.5*k))); return p, q

# ================================================================== 4 · TODO ES POSIBLE
class S4(Shot):
    """todos los mundos viven sobre un único ladrillo 2×4 monumental"""
    n = 144; wallin = (['white'], 21); wallout = (['red'], 33); A, B, H, RS = 220, 110, 132, 33
    def build(s):
        w1, _ = world('studio_small_09', .62, bg=(.95, .955, .96)); sun((-.5, .62, -.62), 2.3, (1, .97, .92), .06); area((0, -600, -300), (0, 0, -60), 500, 1.6e6)
        A, B, H = s.A, s.B, s.H; K = 5.5; rng = np.random.default_rng(12); g = Model(); h = 1.2*K; L = 4*K; T = 2*K
        big = (K, K*.985, K*.975)
        def row(half, odd):      # hilada a traba con medias piezas en los extremos
            if not odd: return [(v, 'b24') for v in np.arange(-half+L/2, half-L/2+.1, L)]
            return [(-half+T/2, 'b22'), (half-T/2, 'b22')]+[(v, 'b24') for v in np.arange(-half+L, half-L+.1, L)]
        for r in range(int(H/h)):
            z = -H+r*h
            for sy in (-1, 1):
                for x, pt in row(A, r % 2): g.add(pt, x, sy*(B-T/2), z, 'red', 90, scl=big)
            for sx in (-1, 1):
                for y, pt in row(B-T, r % 2): g.add(pt, sx*(A-T/2), y, z, 'red', 0, scl=big)
        for x in np.arange(-A+2*K, A, 4*K):
            for y in np.arange(-B+2*K, B, 4*K): g.add('p44', x, y, -.4*K, 'red', scl=K)
        CX = [(-165, -55), (-55, -55), (55, -55), (165, -55), (-165, 55), (-55, 55), (55, 55), (165, 55)]; k = 3.2; HS = 6*1.2*k; s.HS = HS
        for cx, cy in CX:
            nb = 32
            for r in range(6):
                for i in range(nb): a = 2*math.pi*(i+.5*(r % 2))/nb; g.add('b22', cx+(s.RS-k)*math.cos(a), cy+(s.RS-k)*math.sin(a), r*1.2*k, 'red', math.degrees(a), scl=(k, k*1.02, k))
            for i in range(-3, 3):
                for j in range(-3, 3):
                    x, y = (i+.5)*10.4, (j+.5)*10.4
                    if math.hypot(x, y) < 31: g.add('p88', cx+x, cy+y, HS-1.6, 'red', scl=1.3)
        g.done(); g.col *= rng.uniform(.8, 1.04, (len(g), 1)); s.G = g; s.g = Swarm(g); n = len(g)
        ang = np.arctan2(g.pos[:, 1]*2, g.pos[:, 0]); s.land = 24+36*((ang+math.pi*.5) % (2*math.pi))/(2*math.pi)+18*(g.pos[:, 2]+H)/(H+20)*.8+rng.uniform(0, 5, n); top = (g.pos[:, 2] > -5) & (np.hypot(g.pos[:, 0]+55, g.pos[:, 1]+55) < 75); s.land[top] = -30
        s.st = g.pos*np.array((1.25, 1.35, 1))+rvec(rng, n)*np.array((190, 190, 150))+np.array((0, -60, 40)); s.ax = rvec(rng, n); s.sp = rng.uniform(2, 6, n)
        z = HS; parts = [city(33, 3, circ=True, maxh=34).moved((-55, -55, z)), fantasy(32, 4).moved((-165, -55, z), 8), island(32, 7).moved((55, -55, z), -10), city(33, 8, circ=True, maxh=40).moved((-165, 55, z)), tower(24, 24, 52, 'twist', PALS[0], 9, .15).moved((55, 55, z)), tower(9, 9, 40, 'round', PALS[5], 9, .15).moved((36, 48, z)), tower(9, 9, 30, 'step', PALS[2], 19, .15).moved((74, 50, z)), tower(9, 9, 34, 'rib', PALS[3], 29, .15).moved((55, 74, z)), city(33, 5, circ=True, maxh=24).moved((-55, 55, z))]
        pad = Model(); 
        for i in range(24): a = i*math.pi/12; pad.add('b24', 22*math.cos(a), 22*math.sin(a), 0, 'yellow' if i % 2 else 'black', math.degrees(a), scl=1.3)
        for i in range(12): a = i*math.pi/6; pad.add('p44', 13*math.cos(a), 13*math.sin(a), 0, 'lgray', math.degrees(a), scl=1.3)
        parts.append(pad.moved((165, 55, z)))
        # carretera + coches que rodean los mundos
        rd = Model(); X, Y = A-12, B-12
        def seg(x, y, rz, i): rd.add('p88', x, y, .1, 'dgray', rz, scl=(1.7, 1, 1)); [rd.add('b14', x+math.cos(math.radians(rz))*7.4*q, y+math.sin(math.radians(rz))*7.4*q, .1, 'white' if i % 2 else 'yellow', rz, scl=(1.2, 2, .8)) for q in (-1, 1)]
        for i, x in enumerate(np.arange(-X, X+1, 8)): seg(x, -Y, 90, i); seg(x, Y, 90, i)
        for i, y in enumerate(np.arange(-Y, Y+1, 8)): seg(-X, y, 0, i); seg(X, y, 0, i)
        parts.append(rd); s.W = join(*parts); s.w = Swarm(s.W); s.XY = (X, Y); d = np.hypot(s.W.pos[:, 0]+55, s.W.pos[:, 1]+55); nw = len(s.W); s.wland = np.where(d < 36, -30, 12+d*.13+s.W.pos[:, 2]*.14+rng.uniform(0, 4, nw)); s.wst = s.W.pos+rvec(rng, nw)*np.array((22, 22, 10))+np.array((0, 0, 45)); s.wax = rvec(rng, nw); s.wsp = rng.uniform(1, 4, nw)
        s.Rb = robot(); s.rb = Swarm(s.Rb); s.cars = []
        for i in range(12): c = car(*((('red', 'white'), ('blue', 'yellow'), ('yellow', 'black'), ('white', 'red'), ('green', 'white'), ('orange', 'dblue'))[i % 6])); s.cars.append((Swarm(c), c, i/12))
        s.D = Dragon(); s.d = Swarm(s.D.m); s.St = station(); s.s = Swarm(s.St); s.Sh = ship(); s.sh = Swarm(s.Sh); s.V = Volcano((55+5, -55+5, z+13.4), 160)
        s.t = Text('TU IMAGINACIÓN\nNO TIENE LÍMITES.', 82, .93, .6, 'red', 'dred', None, (0, 1.19, -7.2), emit=.12, push=.02, line=.95, extrude=.09); s.texts = [s.t]
        s.ev = [('whoosh', 4, 1), ('rise', 10, 1)]+[('bigclick', l, 1) for l in s.land[s.land > 0][::3]]+[('text', l, 1) for l in s.t.lands[::2]]+[('boom', 80, .8)]
    def cam(s, f):
        u = float(inout((f-2)/80.))*.985+.015*f/144; d = 44*(715/44)**u; az = lerp(-2.2, -1.42, smooth(f/84.))+.0026*max(0, f-60); el = lerp(.12, .40, smooth(f/70.)); c = lerp(np.array((-55., -55, 40)), np.array((0, 0, 66.)), smooth((f-8)/66.))
        return c+d*np.array((math.cos(az)*math.cos(el), math.sin(az)*math.cos(el), math.sin(el))), c, .08*(1-float(smooth(f/60))), lerp(26, 35, smooth(f/80.))
    def road(s, u):
        X, Y = s.XY; P = 4*(X+Y); d = (u % 1)*P
        for x0, y0, x1, y1, rz in ((-X, -Y, X, -Y, -90), (X, -Y, X, Y, 0), (X, Y, -X, Y, 90), (-X, Y, -X, -Y, 180)):
            L = abs(x1-x0)+abs(y1-y0)
            if d <= L: return x0+(x1-x0)*d/L, y0+(y1-y0)*d/L, rz
            d -= L
    def upd(s, f):
        o = [(s.g, assemble(s.G, f, s.land, s.st, s.ax, s.sp, flight=22, snap=3, hover=1.2, pop=3)), (s.w, assemble(s.W, f, s.wland, s.wst, s.wax, s.wsp, flight=12, snap=2.5, hover=1.2))]
        z = s.HS; vis = lambda l: max(1e-4, float(out_back((f-l)/8.))); k = 1.32
        p, q = robot_pose(s.Rb, s.Rb.pos, s.Rb.quat, .75+.25*math.sin(f*.12)); o.append((s.rb, (p*k+np.array((165, -55, z)), q, np.full(len(p), k*vis(34)))))
        for sw, c, u in s.cars:
            x, y, rz = s.road(u+f*.0021); Qr = qaxis((0, 0, 1), rz*D2R); kk = 1.15; v = vis(40); q = c.quat.copy(); o.append((sw, (qrot(Qr, c.pos*kk)+np.array((x, y, .55)), qmul(np.broadcast_to(Qr, q.shape), q), np.full(len(c), kk*v))))
        k = 1.7; pa = lambda u: (-165+50*math.cos(u*.02), -55+50*math.sin(u*.02), z+62+7*math.sin(u*.05)); p, q = s.D.pose(pa, f*1.5+20, .15+.7*math.sin(f*.3), k=k); o.append((s.d, (p, q, np.full(len(p), k*vis(30)))))
        Qt = qmul(qaxis((1, .3, 0), .3), qaxis((0, 0, 1), .015*f)); k = 2.0; M = s.St; o.append((s.s, (qrot(Qt, M.pos*k)+np.array((-300, 10, 12)), qmul(np.broadcast_to(Qt, M.quat.shape), M.quat), np.full(len(M), k*vis(52)))))
        k = 1.5; g = max(0, f-78); Qs = qmul(qaxis((0, 0, 1), 1.1), qaxis((1, 0, 0), -.75)); M = s.Sh; o.append((s.sh, (qrot(Qs, M.pos*k)+np.array((165+1.5*g, 55-.5*g, z+40+.5*g)), qmul(np.broadcast_to(Qs, M.quat.shape), M.quat), np.full(len(M), k*vis(44)))))
        vv = s.V.at(f); a = vis(26); return o+[(sw, (p, q, sc*(1 if a > .5 else 1e-4))) for sw, (p, q, sc) in vv]

# ================================================================== 5 · CIERRE
LOGO = 58; LS = 22/58   # mosaico 44×44 placas de 1×1
def logo_pixels(N):
    from PIL import Image
    im = Image.open(os.path.join(ASSETS, 'logo_flat.png')).convert('RGB').resize((N*8, N*8), 1); a = np.asarray(im).reshape(N, 8, N, 8, 3).astype(float); pal = np.array([(227, 0, 11), (255, 237, 0), (0, 0, 0), (255, 255, 255)]); d = ((a[:, :, :, :, None]-pal)**2).sum(-1).argmin(-1); cnt = np.stack([(d == i).sum((1, 3)) for i in range(4)], -1); return cnt.argmax(-1)
def svg_shape(paths, z0, h, col, bev, scale, name, rough=.16):
    """extruye contornos SVG (par-impar)"""
    from svgelements import SVG, Path
    s = [e for e in SVG.parse(os.path.join(ASSETS, 'lego.svg')).elements() if isinstance(e, Path)]
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = h/2; cu.bevel_depth = bev; cu.bevel_resolution = 4; cu.offset = -bev
    for k, i in paths:
        sp = Path(list(s[k].as_subpaths())[i]); pts = []
        for sg in sp:
            nm = type(sg).__name__
            if nm in ('Move', 'Close'): continue
            m = 1 if nm == 'Line' else 14
            for t in range(m): p = sg.point(t/m); pts.append((float(p.x), float(p.y)))
        P = [pts[0]]
        for p in pts[1:]:
            if math.hypot(p[0]-P[-1][0], p[1]-P[-1][1]) > .02: P.append(p)
        if math.hypot(P[0][0]-P[-1][0], P[0][1]-P[-1][1]) < .02: P.pop()
        S = cu.splines.new('POLY'); S.points.add(len(P)-1); S.use_cyclic_u = True
        for q, (x, y) in zip(S.points, P): q.co = ((x-90)*scale, -(y-90)*scale, 0, 1)
    o = bpy.data.objects.new(name, cu); o.location = (0, 0, z0+h/2); bpy.context.scene.collection.objects.link(o); cu.materials.append(simple(name, col, rough)); return o
RED_BG = 'C4050B'; LOGO_Y = 3.1; TXT_Y = -12.2
class S5(Shot):
    """vórtice -> mosaico LEGO -> logotipo oficial + BUILD YOUR WORLD."""
    n = 156; wallin = (['red'], 33); LAND = 60; samples = 1.
    def build(s):
        world('studio_small_09', .62, bg=(.5, 0, .004)); area((-46, 50, 70), (0, 0, 0), 34, 46000); area((50, -40, 60), (0, 0, 0), 30, 8000, (1, .9, .85)); rng = np.random.default_rng(7)
        bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, -1.2)); b = bpy.context.object; b.data.materials.append(simple('fondo', srgb('C8040C'), .42))
        # retícula de studs del fondo
        F = Model()
        for i in range(-7, 7):
            for j in range(-5, 5): F.add('p88', i*8+4, j*8+4, -1.1, 'red', scl=(1, 1, 1))
        F.done(); F.col[:] = srgb('C8040C'); Swarm(F)
        px = logo_pixels(LOGO); m = Model(); pal = ['red', 'yellow', 'black', 'white']; hx = [srgb('E3000B'), srgb('FFED00'), (.004, .004, .004), srgb('FFFFFF')]
        for r in range(LOGO):
            for c in range(LOGO): m.add('p11', (c-LOGO/2+.5)*LS, (LOGO/2-.5-r)*LS+LOGO_Y, 0, hx[px[r, c]], scl=LS)
        s.M = m.done(); s.sw = Swarm(m); n = len(m); d = np.hypot(m.pos[:, 0], m.pos[:, 1]-LOGO_Y); s.land = 24+d/d.max()*26+rng.uniform(0, 5, n)
        a = rng.uniform(0, 6.283, n); s.va = a; s.vr = rng.uniform(9, 30, n); s.vz = rng.uniform(1, 30, n); s.vw = .085*(20/s.vr)**.8; s.ax = rvec(rng, n); s.sp = rng.uniform(3, 9, n)
        X = Model()
        for i in range(300): X.add(MIXP[rng.integers(len(MIXP))], 0, 0, 0, MIX[rng.integers(7)])
        s.X = X.done(); s.x = Swarm(X); s.xa = rng.uniform(0, 6.283, 300); s.xr = rng.uniform(10, 34, 300); s.xz = rng.uniform(1, 26, 300); s.xt = rng.uniform(20, 46, 300); s.xax = rvec(rng, 300)
        k = LOGO*LS/177.6; s.logo = [svg_shape([(0, 0)], 0, .55, srgb('E3000B'), .07, k, 'base'), svg_shape([(2, 1)], .55, .22, srgb('FFED00'), .04, k, 'amarillo'), svg_shape([(1, 1)], .77, .18, (.004, .004, .004), .03, k, 'negro')]+s.letters(k)
        s.t = Text('BUILD YOUR WORLD.', 72, 5.7, 1.2, 'white', 'dred', None, (0, 0, 0), world=((0, TXT_Y, .1), (1, 0, 0, 0)), emit=.32, extrude=.13)
        ln = [5, 4, 6]; L = []; st = [72, 84, 96]
        for w, c in enumerate(ln): L += [st[w]+i*.7 for i in range(c)]
        s.t.lands = np.array(L[:len(s.t.L)]); s.texts = [s.t]
        s.ev = [('swirl', 0, 1), ('logo', s.LAND, 1)]+[('clicks', l, 1) for l in s.land]+[('text', l, 1) for l in s.t.lands]
    def letters(s, k): return [svg_shape(LETTERS, .95, .3, srgb('FFFFFF'), .06, k, 'blanco'), svg_shape(REG, .55, .06, (.004, .004, .004), .0, k, 'reg')]
    def cam(s, f):
        d = lerp(76, 69, float(out_cubic(f/60.))); sh = .35*math.exp(-max(0, f-60)/3.) if f >= 60 else 0; sh += sum(.12*math.exp(-(f-l)/2.5) for l in (72, 84, 96) if f >= l); v = vnoise(f*8, 3)*sh; return (v[0], v[1]+.35, d+v[2]), (v[0], v[1]+.35, 0), 0, 40
    def camstate(s, f): e = s.cam(f)[0]; return np.array(e, float), np.array((1., 0, 0, 0))
    def upd(s, f):
        n = len(s.M); a = s.va+s.vw*f*1.7; r = s.vr*(1-.25*smooth(f/40.)); st = np.stack([r*np.cos(a), r*np.sin(a)*.75+LOGO_Y*.5, s.vz], 1)
        P, Qq, sc = assemble(s.M, f, s.land, st, s.ax, s.sp, flight=17, snap=2.4, hover=2.2, idle=True); sc = np.ones(n)*np.where(f >= s.LAND-.4, 1e-4, 1.)
        a = s.xa+.12*f; u = in_cubic((f-s.xt+16)/16.); r = s.xr*(1-u); p = np.stack([r*np.cos(a), r*np.sin(a)*.75+LOGO_Y, s.xz*(1-u)+.2], 1); return [(s.sw, (P, Qq, sc)), (s.x, (p, qaxis(s.xax, s.xa+f*.14), np.maximum(1e-4, .75*(1-u**3))))]
    def pre(s, f):
        t = f-s.LAND
        for i, o in enumerate(s.logo):
            o.hide_render = t < 0; b = .10*math.exp(-t/2.6)*math.cos(t*1.1) if t >= 0 else 0; o.location[1] = LOGO_Y; o.scale = (1+b, 1+b, 1+b*2)
LETTERS, REG = [(4, i) for i in (5, 6, 7, 8, 9)], [(4, i) for i in (0, 1, 2, 3)]
SHOTS = [('s1', S1, 0), ('s2a', S2a, 96), ('s2b', S2b, 108), ('s2c', S2c, 132), ('s2d', S2d, 156), ('s2e', S2e, 180), ('s3a', S3a, 216), ('s3b', S3b, 252), ('s3c', S3c, 288), ('s3d', S3d, 324), ('s3e', S3e, 360), ('s4', S4, 408), ('s5', S5, 552)]
TOTAL = 708
if __name__ == '__main__':
    import argparse; ap = argparse.ArgumentParser(); ap.add_argument('shot'); ap.add_argument('--frames', default=''); ap.add_argument('--res', type=int, default=360); ap.add_argument('--spp', type=float, default=4); ap.add_argument('--out', required=True); ap.add_argument('--th', type=float, default=.05); a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for nm in a.shot.split(','):
        K, off = [(k, o) for q, k, o in SHOTS if q == nm][0]; t0 = time.time(); s = K(); s.sc.cycles.adaptive_threshold = a.th; s.sc.cycles.adaptive_min_samples = 3
        fr = range(s.n) if not a.frames else [int(x) for x in a.frames.split(',')] if ':' not in a.frames else range(*[int(x) for x in a.frames.split(':')])
        json.dump([(k, float(off+f), float(w)) for k, f, w in s.ev], open(os.path.join(a.out, f'ev_{nm}.json'), 'w')); print(nm, 'setup', round(time.time()-t0, 1), flush=True)
        for f in [f for f in fr if f < s.n]:
            p = os.path.join(a.out, f'{off+f:04d}.png')
            if os.path.exists(p) and a.res > 700: continue
            t = time.time(); s.render(f, p+'.tmp.png', a.res*16//9, a.res, a.spp); os.replace(p+'.tmp.png', p); print(nm, f, round(time.time()-t, 1), flush=True)

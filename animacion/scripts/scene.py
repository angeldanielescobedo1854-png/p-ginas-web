"""Construye la escena del valle y renderiza con Cycles.
uso: python3 scene.py --frames 1,100,360 --res 600 --spp 32 --out dir   (frames: lista o a-b[:paso])"""
import sys, os, math, argparse, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import numpy as np
import bpy
from mathutils import Matrix, Vector
import geo
from geo import height, hit, ray, proj

ap = argparse.ArgumentParser()
ap.add_argument('--frames', default='360'); ap.add_argument('--res', type=int, default=600)
ap.add_argument('--spp', type=int, default=32); ap.add_argument('--out', default='out/test')
ap.add_argument('--blur', type=int, default=0); ap.add_argument('--bnc', type=int, default=3); ap.add_argument('--thr', type=float, default=.03); ap.add_argument('--tag', default=''); ap.add_argument('--crop', default=''); ap.add_argument('--pre', default='', help='cuadros del preludio, p. ej. --pre=-107:0'); ap.add_argument('--step', type=int, default=1)
A = ap.parse_args()
P = lambda *a: os.path.join(ROOT, *a)
FPS, N = 24, 312
T0 = time.time()
log = lambda *a: print('[%.1fs]' % (time.time() - T0), *a, flush=True)
RNG = np.random.RandomState(11)

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.fps = FPS; S.frame_start = 1; S.frame_end = N

# ------------------------------------------------------------------ camara
from scipy.interpolate import CubicSpline, PchipInterpolator
# x, y, z | punto de mira x,y,z | focal(mm)
KEYS = np.array([
    [-21.0, -7.2, 1.55,   -2.0,  1.6, -0.55, 38],
    [-17.0, -6.0, 0.75,   -1.8,  1.4, -0.45, 38],
    [-12.5, -4.6, -.55,   -1.7,  1.2, -0.30, 40],
    [ -8.0, -3.3, -.80,   -1.6,  1.0, -0.10, 43],
    [ -4.9, -2.4, -.50,   -1.5,  0.9,  0.06, 47],
    [ -2.9, -1.75, -.10,  -1.0,  0.95, 0.12, 52],
    [ -1.55, -1.12, .07,  -0.30, 1.12, 0.17, 57],
    [ -0.62, -0.62, .035,  0.00, 1.20, 0.172, 61.5],
    [ -0.15, -0.25, .006,  0.0, 1.216, 0.1705, 63.6],
    [  0.0,  0.0, 0.0,     0.0, 1.22, 1.22 * math.tan(geo.PITCH), geo.F / 600 * 36]])
# la mira se guarda como direccion para que la llegada sea exacta
chord = np.r_[0, np.cumsum(np.linalg.norm(np.diff(KEYS[:, :3], axis=0), axis=1) ** .62)]
posS = CubicSpline(chord, KEYS[:, :3])
dirs = KEYS[:, 3:6] - KEYS[:, :3]
yaw = np.arctan2(dirs[:, 0], dirs[:, 1]); pit = np.arctan2(dirs[:, 2], np.hypot(dirs[:, 0], dirs[:, 1]))
yawS, pitS, lenS = (CubicSpline(chord, v) for v in (yaw, pit, KEYS[:, 6]))
def speed(t):  # ritmo: arranque suave, crucero, larga desaceleracion
    a = geo.sm(-.35, .22, t); b = 1 - geo.sm(.50, .985, t)
    return a * (b * .94 + .0) + .00
_t = np.linspace(0, 1, 4001); _u = np.r_[0, np.cumsum((speed(_t[1:]) + speed(_t[:-1])) / 2)]; _u /= _u[-1]
PRE = 108   # preludio: cuadros 1-PRE..0, la camara mira al cielo y baja hasta enlazar con el cuadro 1
def cam_pre(frame):
    """misma posicion, velocidad y giro que la toma principal en el cuadro 1"""
    p1, y1, q1, l1 = cam(1); p2, y2, q2, l2 = cam(2); x = np.linspace(frame, 1, 200); a = .10 + .90 * geo.sm(1 - PRE, 1, x); s = -np.sum((a[1:] + a[:-1]) / 2) * (x[1] - x[0])
    ey = np.clip((-34 - frame) / (PRE - 40), 0, 1); ey = ey ** 3 * (ey * (6 * ey - 15) + 10)   # el giro lateral termina antes que la caida
    e = np.clip((1 - frame) / (PRE - 10), 0, 1); e = e ** 3 * (e * (6 * e - 15) + 10); drift = (1 - PRE - frame) * .02   # caida suave + leve deriva mientras mira arriba
    return p1 + (p2 - p1) * s, y1 + (y2 - y1) * s + math.radians(-9 - drift) * ey, q1 + (q2 - q1) * s + math.radians(44 + drift) * e, l1 * (1 + .06 * geo.sm(0, 24, 1 - frame))   # focal algo mas larga: el borde no sale de la zona sembrada
def cam(frame):
    if frame < 1: return cam_pre(frame)
    t = np.clip((frame - 1) / (N - 1), 0, 1); u = np.interp(t, _t, _u) * chord[-1]
    return posS(u), float(yawS(u)), float(pitS(u)), float(lenS(u))
cd = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cd); S.collection.objects.link(co); S.camera = co
cd.sensor_width = 36; cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = .01; cd.clip_end = 500
cd.dof.use_dof = True
M, TP, TH, _ = geo.tablet_pose()
TBL = np.array(TP)
CAMS = []
for f in range(0, N + 2):
    p, y, pt, ln = cam(max(f, 1)); CAMS.append((p, y, pt, ln))
    fw = np.array([math.sin(y) * math.cos(pt), math.cos(y) * math.cos(pt), math.sin(pt)])
    r = np.array([math.cos(y), -math.sin(y), 0]); up = np.cross(r, fw)
    m = Matrix([[*(r[i], up[i], -fw[i])] for i in range(3)]).to_4x4(); m.translation = Vector(p)
    co.matrix_world = m
    co.rotation_mode = 'QUATERNION'; co.keyframe_insert('location', frame=f); co.keyframe_insert('rotation_quaternion', frame=f)
    cd.lens = ln; cd.keyframe_insert('lens', frame=f)
    # foco: del paisaje medio a la tableta
    s = geo.sm(130, 247, f); d_t = max((TBL - p) @ fw, .3); d_far = 5.0
    d_far = np.interp(f, [1, 78, 147], [14, 6, 3.2]); cd.dof.focus_distance = d_far * (1 - s) + d_t * s; cd.dof.keyframe_insert('focus_distance', frame=f)
    cd.dof.aperture_fstop = 5.0 * (1 - geo.sm(234, 300, f)) + 13 * geo.sm(234, 300, f); cd.dof.keyframe_insert('aperture_fstop', frame=f)
CAMP = np.array([c[0] for c in CAMS]); PCAM = {f: cam(f) for f in range(1 - PRE, 1)}
FR = []
if A.pre: a_, b_ = map(int, A.pre.split(':')); FR = list(range(a_, b_ + 1, A.step))
PREMODE = bool(FR) and min(FR) < 1
if PREMODE:
    for f in range(1 - PRE, 1):
        p, y, pt, ln = cam(f); fw = np.array([math.sin(y) * math.cos(pt), math.cos(y) * math.cos(pt), math.sin(pt)]); r = np.array([math.cos(y), -math.sin(y), 0]); up = np.cross(r, fw)
        m = Matrix([[*(r[i], up[i], -fw[i])] for i in range(3)]).to_4x4(); m.translation = Vector(p); co.matrix_world = m
        co.keyframe_insert('location', frame=f); co.keyframe_insert('rotation_quaternion', frame=f); cd.lens = ln; cd.keyframe_insert('lens', frame=f)

# ------------------------------------------------------------------ utilidades de nodos
def mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); return m, nt, out
def nn(nt, t, **inp):
    n = nt.nodes.new(t)
    for k, v in inp.items():
        if k in ('operation', 'blend_type', 'data_type', 'attribute_type', 'attribute_name', 'noise_dimensions', 'mode', 'space', 'rotation_space', 'transform_space'): setattr(n, k, v)
        else: n.inputs[k.replace('_', ' ')].default_value = v
    return n
def principled(name, col, rough=.5, metal=0., spec=.5, **kw):
    m, nt, out = mat(name); b = nn(nt, 'ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Specular IOR Level'].default_value = spec
    for k, v in kw.items(): b.inputs[k.replace('_', ' ')].default_value = v
    nt.links.new(b.outputs[0], out.inputs[0]); return m
def haze(nt, sh, out):
    """perspectiva aerea muy suave, solo para rayos de camara"""
    L = nt.links.new; c = nn(nt, 'ShaderNodeCameraData'); e = nn(nt, 'ShaderNodeEmission'); e.inputs[0].default_value = (.36, .52, .70, 1); lp = nn(nt, 'ShaderNodeLightPath')
    a = nn(nt, 'ShaderNodeMath', operation='SUBTRACT'); L(c.outputs['View Distance'], a.inputs[0]); a.inputs[1].default_value = 9
    b = nn(nt, 'ShaderNodeMath', operation='DIVIDE'); L(a.outputs[0], b.inputs[0]); b.inputs[1].default_value = 340; b.use_clamp = True
    k = nn(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(b.outputs[0], k.inputs[0]); L(lp.outputs['Is Camera Ray'], k.inputs[1])
    m = nn(nt, 'ShaderNodeMixShader'); L(k.outputs[0], m.inputs[0]); L(sh, m.inputs[1]); L(e.outputs[0], m.inputs[2]); L(m.outputs[0], out.inputs[0])
def leafmat(name, c_lo, c_hi, trans, gloss=.10, rough=.38, tint=True):
    """hoja/petalo: difuso + translucido + brillo; atributo de vertice 'h' (0 base,1 punta) y color por instancia"""
    m, nt, out = mat(name); L = nt.links.new
    h = nn(nt, 'ShaderNodeAttribute', attribute_name='h')
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (*c_lo, 1); ramp.color_ramp.elements[1].color = (*c_hi, 1); L(h.outputs['Fac'], ramp.inputs[0])
    ramp.color_ramp.elements[1].position = .85
    col = ramp.outputs[0]
    if tint:
        at = nn(nt, 'ShaderNodeAttribute', attribute_name='tint', attribute_type='INSTANCER')
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
        L(col, mx.inputs[6]); L(at.outputs['Color'], mx.inputs[7]); col = mx.outputs[2]
        at2 = nn(nt, 'ShaderNodeAttribute', attribute_name='bt')
        mx2 = nt.nodes.new('ShaderNodeMix'); mx2.data_type = 'RGBA'; mx2.blend_type = 'MULTIPLY'; mx2.inputs[0].default_value = 1
        L(col, mx2.inputs[6]); L(at2.outputs['Color'], mx2.inputs[7]); col = mx2.outputs[2]
    d = nn(nt, 'ShaderNodeBsdfDiffuse'); t = nn(nt, 'ShaderNodeBsdfTranslucent'); L(col, d.inputs[0])
    g2 = nt.nodes.new('ShaderNodeMix'); g2.data_type = 'RGBA'; g2.blend_type = 'MULTIPLY'; g2.inputs[0].default_value = 1; L(col, g2.inputs[6]); g2.inputs[7].default_value = (*trans, 1); L(g2.outputs[2], t.inputs[0])
    a = nn(nt, 'ShaderNodeAddShader'); L(d.outputs[0], a.inputs[0]); L(t.outputs[0], a.inputs[1])
    gl = nn(nt, 'ShaderNodeBsdfAnisotropic') if 1 else nn(nt, 'ShaderNodeBsdfGlossy')
    gl.inputs['Roughness'].default_value = rough; gl.inputs[0].default_value = (1, 1, 1, 1)
    fr = nn(nt, 'ShaderNodeLayerWeight', Blend=.12)
    ml = nn(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(fr.outputs['Facing'], ml.inputs[0]); ml.inputs[1].default_value = gloss * .8; ml.inputs[2].default_value = gloss * .28
    mi = nn(nt, 'ShaderNodeMixShader'); L(ml.outputs[0], mi.inputs[0]); L(a.outputs[0], mi.inputs[1]); L(gl.outputs[0], mi.inputs[2]); haze(nt, mi.outputs[0], out)
    return m

# ------------------------------------------------------------------ mallas
def mesh_obj(name, V, F, mats=(), attrs=None, smooth=True, fm=None, coll=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(map(int, f)) for f in F]); me.update()
    for m in mats: me.materials.append(m)
    if fm is not None: me.polygons.foreach_set('material_index', np.asarray(fm, np.int32))
    if smooth: me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    for k, v in (attrs or {}).items():
        v = np.asarray(v, np.float32)
        if v.ndim == 1: me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', v)
        else: me.attributes.new(k, 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.c_[v, np.ones(len(v))].astype(np.float32).ravel())
    o = bpy.data.objects.new(name, me); (coll or S.collection).objects.link(o); return o
class Geo:
    def __init__(s): s.V, s.F, s.h, s.bt, s.fm = [], [], [], [], []; s.n = 0
    def add(s, V, F, h, bt=(1, 1, 1), m=0):
        V = np.asarray(V, float); s.V.append(V); s.F += [tuple(i + s.n for i in f) for f in F]; s.fm += [m] * len(F)
        s.h.append(np.broadcast_to(h, len(V)).astype(float)); s.bt.append(np.broadcast_to(bt, (len(V), 3)).astype(float)); s.n += len(V)
    def obj(s, name, mats, coll): return mesh_obj(name, np.vstack(s.V), s.F, mats, {'h': np.concatenate(s.h), 'bt': np.vstack(s.bt)}, fm=s.fm, coll=coll)
def blade(g, x, y, L, w, az, lean, curl, bt, seg=5, fold=.35, twist=0., m=0):
    """hoja con nervio plegado (3 vertices por seccion)"""
    s = np.linspace(0, 1, seg + 1); th = lean + curl * s ** 1.5
    ds = L / seg; r = np.r_[0, np.cumsum(np.sin((th[1:] + th[:-1]) / 2) * ds)]; z = np.r_[0, np.cumsum(np.cos((th[1:] + th[:-1]) / 2) * ds)]
    V = []; F = []
    for i in range(seg + 1):
        ww = w * (.72 + .5 * s[i] - 1.22 * s[i] ** 2.6) * .5; a = az + twist * s[i]
        cx, cy = x + r[i] * math.cos(az), y + r[i] * math.sin(az); px, py = -math.sin(a), math.cos(a)
        nx, ny, nz = -math.cos(th[i]) * math.cos(az), -math.cos(th[i]) * math.sin(az), math.sin(th[i])
        if i == seg: V.append((cx, cy, z[i]))
        else:
            for k in (-1, 0, 1):
                d = fold * ww * abs(k); V.append((cx + px * ww * k + nx * d, cy + py * ww * k + ny * d, z[i] + nz * d))
    for i in range(seg - 1):
        for k in (0, 1): b = i * 3 + k; F.append((b, b + 1, b + 4, b + 3))
    b = (seg - 1) * 3; F += [(b, b + 1, seg * 3), (b + 1, b + 2, seg * 3)]
    g.add(V, F, np.r_[np.repeat(s[:-1], 3), 1], bt, m)
def coll(name):
    c = bpy.data.collections.new(name); S.collection.children.link(c); return c

GRASS = leafmat('hierba', (.018, .036, .006), (.128, .212, .020), (1.9, 1.6, .8), gloss=.13, rough=.36)
def tint_blade():
    r = RNG.rand()
    if r < .06: return np.array([2.5, 1.5, 3.0]) * RNG.uniform(.6, 1.1)       # seca
    if r < .24: return np.array([1.38, 1.15, .8]) * RNG.uniform(.85, 1.25)      # amarillenta
    if r < .48: return np.array([.50, .66, 1.0]) * RNG.uniform(.55, 1.)         # verde oscura
    return np.array([1, 1, 1]) * RNG.uniform(.62, 1.25)
cG = coll('tuft_near'); cM = coll('tuft_far'); cT = coll('tuft_tall'); cF = coll('flowers'); cL = coll('leaves'); cB = coll('bushes'); cS = coll('spikes')
for k in range(9):
    g = Geo()
    for i in range(19):
        rr = .027 * math.sqrt(RNG.rand()); a = RNG.uniform(0, 6.283)
        blade(g, rr * math.cos(a), rr * math.sin(a), RNG.gamma(16, .046 / 16), RNG.uniform(.0012, .0025), RNG.uniform(0, 6.283), abs(RNG.normal(0, .14)), abs(RNG.normal(.25, .32)), tint_blade(), seg=5, twist=RNG.normal(0, .6))
    g.obj('g%02d' % k, [GRASS], cG)
for k in range(6):
    g = Geo()
    for i in range(62):
        rr = .056 * math.sqrt(RNG.rand()); a = RNG.uniform(0, 6.283)
        blade(g, rr * math.cos(a), rr * math.sin(a), RNG.gamma(12, .048 / 12), RNG.uniform(.0016, .0031), RNG.uniform(0, 6.283), abs(RNG.normal(0, .17)), abs(RNG.normal(.33, .36)), tint_blade(), seg=4)
    g.obj('m%02d' % k, [GRASS], cM)
for k in range(5):
    g = Geo()
    for i in range(20):
        rr = .014 * math.sqrt(RNG.rand()); a = RNG.uniform(0, 6.283)
        blade(g, rr * math.cos(a), rr * math.sin(a), RNG.uniform(.09, .19), RNG.uniform(.0028, .0048), RNG.uniform(0, 6.283), abs(RNG.normal(.06, .12)), abs(RNG.normal(.75, .4)), tint_blade() * [1.15, 1.08, .9], seg=9, twist=RNG.normal(0, .5))
    g.obj('t%02d' % k, [GRASS], cT)

# --- flores
PETAL = leafmat('petalo', (.50, .49, .40), (.60, .60, .61), (.5, .5, .5), gloss=.05, rough=.5, tint=False)
CENTER = principled('centro', (.72, .30, .015), .75); STEM = leafmat('tallo', (.05, .11, .015), (.10, .20, .03), (.5, .5, .4), tint=False)
ORANGE = leafmat('naranja', (.55, .16, .006), (.70, .33, .02), (.8, .7, .4), gloss=.06, rough=.45, tint=False)
PINK = leafmat('espiga', (.20, .10, .06), (.42, .20, .16), (.4, .4, .4), tint=False)
def tube(g, pts, r, m, h=.5, ns=5):
    pts = np.asarray(pts, float); V = []; F = []
    for i, p in enumerate(pts):
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]; d /= np.linalg.norm(d); a = np.cross(d, [.3, 1, 0]); a /= np.linalg.norm(a); b = np.cross(d, a)
        for k in range(ns): t = 2 * math.pi * k / ns; V.append(p + r * (a * math.cos(t) + b * math.sin(t)))
    for i in range(len(pts) - 1):
        for k in range(ns): F.append((i * ns + k, i * ns + (k + 1) % ns, (i + 1) * ns + (k + 1) % ns, (i + 1) * ns + k))
    g.add(V, F, h, m=m)
def head(g, c, N_, build):
    """transforma piezas locales (z=eje de la flor) a la punta del tallo"""
    N_ = N_ / np.linalg.norm(N_); a = np.cross([0, 1, .01], N_); a /= np.linalg.norm(a); b = np.cross(N_, a); R_ = np.stack([a, b, N_], 1)
    for V, F, h, m in build: g.add((R_ @ np.asarray(V).T).T + c, F, h, m=m)
def petal(az, L, w, lift, cup, r0, wob=0., tipn=.55, nu=6, nv=4):
    V = []; F = []; h = []
    for i in range(nu + 1):
        s = i / nu; ww = w * (.35 + 1.25 * s - .1 * s * s) if s < .55 else w * (.98) * math.sqrt(max(0, 1 - ((s - .55) / .45) ** 2.6)) ** tipn + w * .06
        zz = L * s * math.sin(lift) - cup * L * s * s; rr = r0 + L * s * math.cos(lift)
        for j in range(nv + 1):
            q = (j / nv - .5) * 2; x = rr; y = q * ww * .5; z = zz + .10 * w * q * q + wob * L * math.sin(3 * s + q)
            V.append((x * math.cos(az) - y * math.sin(az), x * math.sin(az) + y * math.cos(az), z)); h.append(s)
    for i in range(nu):
        for j in range(nv): b = i * (nv + 1) + j; F.append((b, b + 1, b + nv + 2, b + nv + 1))
    return V, F, h
def dome(r, hgt, m, n=14, rings=5):
    V = [(0, 0, hgt)]; F = [];
    for i in range(1, rings + 1):
        t = i / rings * math.pi / 2
        for k in range(n): a = 2 * math.pi * k / n; j = 1 + .10 * ((k + i) % 2); V.append((r * math.sin(t) * j * math.cos(a), r * math.sin(t) * j * math.sin(a), hgt * math.cos(t)))
    F += [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)]
    for i in range(rings - 1):
        for k in range(n): F.append((1 + i * n + k, 1 + (i + 1) * n + k, 1 + (i + 1) * n + (k + 1) % n, 1 + i * n + (k + 1) % n))
    return V, F, [.5] * len(V), m
def daisy(name, H_, tilt, np_, c):
    g = Geo(); top = np.array([math.sin(tilt) * .012, 0, H_]); tube(g, [(0, 0, -.01), (.001, .001, H_ * .5), top * [.8, 1, .97], top], .0007, 1)
    b = []
    off = RNG.uniform(0, 6)
    for i in range(np_):
        V, F, h = petal(off + 2 * math.pi * i / np_ + RNG.normal(0, .06), RNG.uniform(.0072, .0086), RNG.uniform(.0029, .0037), RNG.uniform(-.05, .28), RNG.uniform(.05, .35), .0016, RNG.normal(0, .03)); b.append((V, F, h, 0))
    b.append(dome(.0024, .0016, 2)); head(g, top, np.array([math.sin(tilt), 0, math.cos(tilt)]), b); return g.obj(name, [PETAL, STEM, CENTER], c)
def cupf(name, H_, tilt, c):
    g = Geo(); top = np.array([math.sin(tilt) * .012, 0, H_]); tube(g, [(0, 0, -.01), (.001, .001, H_ * .5), top * [.8, 1, .97], top], .0009, 1); b = []
    for i in range(6): V, F, h = petal(2 * math.pi * i / 6 + RNG.normal(0, .06), .0098, .0088, RNG.uniform(.95, 1.2), .16, .001, RNG.normal(0, .03)); b.append((V, F, h, 0))
    b.append(dome(.0022, .003, 2)); head(g, top, np.array([math.sin(tilt), 0, math.cos(tilt)]), b); return g.obj(name, [ORANGE, STEM, CENTER], c)
def spike(name, H_, c):
    g = Geo(); cv = RNG.uniform(.05, .2); pts = [(cv * (z / H_) ** 2 * H_, 0, z) for z in np.linspace(-.01, H_, 8)]; tube(g, pts, .0006, 1)
    for i in range(46):
        z = H_ * (.55 + .45 * i / 45); a = i * 2.4; w_ = .0022 * (1 - .55 * (i / 45)); x = cv * (z / H_) ** 2 * H_
        V, F, h = petal(a, .0050, w_, 1.0, .1, .0004, nu=3, nv=2); g.add(np.array(V) + [x, 0, z], F, h, m=0)
    g.obj(name, [PINK, STEM], c)
# indices de la coleccion: orden alfabetico
for k in range(7): daisy('f%02d' % k, .036 + .003 * k, [.15, .35, .6, .85, .25, .5, 1.0][k], [12, 14, 11, 15, 13, 10, 12][k], cF)
for k in range(3): cupf('f%02d' % (7 + k), .040 + .006 * k, [.35, .8, 1.05][k], cF)
for k in range(4): spike('s%02d' % k, .085 + .012 * k, cS)

# --- plantas fotogrametricas (Poly Haven, CC0)
def lib(asset, names, c, hue=None, scale=1., green=0.):
    with bpy.data.libraries.load(P('assets/models', asset, asset + '.blend')) as (a, b): b.objects = [n for n in a.objects if n in names]
    for o in sorted(b.objects, key=lambda o: o.name):
        o.parent = None; o.matrix_world.identity(); o.location = (0, 0, 0); o.rotation_euler = (0, 0, 0); o.scale = (scale,) * 3; o.hide_render = False
        for md in list(o.modifiers): o.modifiers.remove(md)
        c.objects.link(o)
        for sl in o.material_slots:
            m = sl.material
            if m and hue and not m.get('hx'):
                m['hx'] = 1; nt = m.node_tree
                for pb in [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED']:
                    bc = pb.inputs['Base Color']
                    hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Hue'].default_value, hs.inputs['Saturation'].default_value, hs.inputs['Value'].default_value = hue
                    if bc.links: nt.links.new(bc.links[0].from_socket, hs.inputs['Color']); nt.links.new(hs.outputs[0], bc)
                    if green and bc.links:   # reverdece el follaje conservando su textura
                        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(hs.outputs[0], bw.inputs[0]); vm = nt.nodes.new('ShaderNodeVectorMath'); vm.operation = 'SCALE'; vm.inputs[0].default_value = (.78, 1.18, .22); nt.links.new(bw.outputs[0], vm.inputs['Scale'])
                        mg = nt.nodes.new('ShaderNodeMix'); mg.data_type = 'RGBA'; mg.inputs[0].default_value = green; nt.links.new(hs.outputs[0], mg.inputs[6]); nt.links.new(vm.outputs[0], mg.inputs[7]); nt.links.new(mg.outputs[2], bc)
def foliage(c, gain):
    """material de follaje propio con las texturas originales: difuso + translucido, reverdecido"""
    done = {}
    for o in c.objects:
        for sl in o.material_slots:
            m0 = sl.material
            if not m0 or not (m0.name.startswith('sears') or 'tree' in m0.name): continue
            if m0.name not in done:
                im = {k: next((n.image for n in m0.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and ('_' + k) in n.image.name.lower()), None) for k in ('diff', 'alpha')}
                m, nt, out = mat('fol_' + m0.name); L = nt.links.new; t = nt.nodes.new('ShaderNodeTexImage'); t.image = im['diff']; print('follaje', m0.name, im)
                leafy = im['alpha'] is not None; bw = nn(nt, 'ShaderNodeRGBToBW'); L(t.outputs[0], bw.inputs[0]); v = nt.nodes.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; v.inputs[0].default_value = (.80 * gain, 1.22 * gain, .16 * gain) if leafy else (1.6, 1.4, 1.2); L(bw.outputs[0], v.inputs['Scale'])
                d = nn(nt, 'ShaderNodeBsdfDiffuse'); L(v.outputs[0], d.inputs[0]); sh = d.outputs[0]
                if leafy:
                    tr = nn(nt, 'ShaderNodeBsdfTranslucent'); L(v.outputs[0], tr.inputs[0]); ad = nn(nt, 'ShaderNodeAddShader'); L(d.outputs[0], ad.inputs[0]); L(tr.outputs[0], ad.inputs[1])
                    ta = nt.nodes.new('ShaderNodeTexImage'); ta.image = im['alpha']; tp = nn(nt, 'ShaderNodeBsdfTransparent'); mi = nn(nt, 'ShaderNodeMixShader'); L(ta.outputs[0], mi.inputs[0]); L(tp.outputs[0], mi.inputs[1]); L(ad.outputs[0], mi.inputs[2]); sh = mi.outputs[0]
                L(sh, out.inputs[0]); done[m0.name] = m
            sl.material = done[m0.name]
bpy.context.preferences.filepaths.use_relative_paths = False
lib('shrub_sorrel_01', ['shrub_sorrel_01_' + x for x in 'bcfghi'], cL, (.495, 1.05, .85))
lib('celandine_01', ['celandine_01_%s_LOD0' % x for x in 'abde'], cL, (.50, 1.05, .9), .35)
lib('shrub_02', ['shrub_02_%s_LOD1' % x for x in 'ad'], cB, (.515, 1.25, 1.0))
lib('searsia_burchellii', ['searsia_burchellii_%s_LOD2' % x for x in ('large', 'medium', 'small')], cB, (.50, 1.1, 1.9), green=.88)
cA = coll('trees'); lib('tree_small_02', ['tree_small_02_LOD1'], cA, (.50, 1.1, 1.8), green=.65); lib('island_tree_02', ['island_tree_02_LOD1'], cA, (.50, 1.1, 1.8), green=.65)
lib('periwinkle_plant', ['periwinkle_plant_0%d_LOD1' % i for i in (3, 4, 5)], cB, None)
foliage(cB, 2.0); foliage(cA, 2.0); nLeaf = len(cL.objects); BN = sorted(o.name for o in cB.objects); log('arbustos', BN, 'hojas', sorted(o.name for o in cL.objects))

# ------------------------------------------------------------------ terreno
def normals(x, y, e=.02):
    n = np.stack([-(height(x + e, y) - height(x - e, y)) / (2 * e), -(height(x, y + e) - height(x, y - e)) / (2 * e), np.ones_like(x)], -1); return n / np.linalg.norm(n, axis=1, keepdims=True)
def grid(x0, x1, y0, y1, st, name, hole=None, drop=0.):
    xs = np.arange(x0, x1 + st / 2, st); ys = np.arange(y0, y1 + st / 2, st); X, Y = np.meshgrid(xs, ys); Z = height(X, Y) - drop
    if hole: a, b, c_, d = hole; Z = np.where((X > a) & (X < b) & (Y > c_) & (Y < d), Z - .3, Z)
    nx = len(xs); I = np.arange((len(ys) - 1) * nx).reshape(-1, nx)[:, :-1].ravel()
    return mesh_obj(name, np.stack([X, Y, Z], -1).reshape(-1, 3), np.stack([I, I + 1, I + nx + 1, I + nx], 1), [SOIL])
m, nt, out = mat('suelo'); SOIL = m
b = nn(nt, 'ShaderNodeBsdfPrincipled', Roughness=.95); b.inputs['Specular IOR Level'].default_value = .1; tc = nn(nt, 'ShaderNodeNewGeometry')
n1 = nn(nt, 'ShaderNodeTexNoise', Scale=9., Detail=8.); rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = (.016, .030, .006, 1); rp.color_ramp.elements[1].color = (.045, .085, .012, 1); rp.color_ramp.elements[0].position = .3; rp.color_ramp.elements[1].position = .7
nt.links.new(tc.outputs['Position'], n1.inputs['Vector']); nt.links.new(n1.outputs[0], rp.inputs[0]); nt.links.new(rp.outputs[0], b.inputs['Base Color']); haze(nt, b.outputs[0], out)
grid(-2.6, 1.4, -.8, 2.6, .025, 'loma')
grid(-28, 14, -20, 16, .15, 'valle', hole=(-2.4, 1.2, -.6, 2.4), drop=.004)
grid(-110, 110, -110, 110, 1.25, 'lejos', hole=(-25, 11, -17, 13), drop=.02)
log('terreno')

# ------------------------------------------------------------------ siembra
def visible(p, marg=.12, need=None):
    """algun cuadro ve el punto (con margen angular)"""
    v = np.zeros(len(p), bool)
    for f in range(0, N + 1, 6):
        c, y, pt, ln = CAMS[f]; d = p - c; fx = d[:, 0] * math.sin(y) + d[:, 1] * math.cos(y); r = d[:, 0] * math.cos(y) - d[:, 1] * math.sin(y)
        t = 18 / ln + marg; v |= (np.abs(r) < fx * t + .25) & (fx > -.1)
    return v
COUNT = []
for t in [] if PREMODE else A.frames.split(','):
    if '-' in t: a_, b_ = t.split('-'); b_, st = (b_.split(':') + ['1'])[:2]; FR += range(int(a_), int(b_) + 1, int(st))
    else: FR.append(int(t))
def seg_visible(p):
    """solo lo que ven los cuadros de este tramo (margen amplio para sombras)"""
    v = np.zeros(len(p), bool); fs = sorted(set(FR[::3] + [FR[-1]]))
    for f in fs:
        c, y, pt, ln = CAMS[f] if f >= 1 else PCAM[f]; d = p - c; fx = d[:, 0] * math.sin(y) + d[:, 1] * math.cos(y); r = d[:, 0] * math.cos(y) - d[:, 1] * math.sin(y); dist = np.hypot(fx, r)
        v |= (np.abs(r) < fx * (18 / ln + .10) + .9) & (fx > -.5)
    return v
def dcam(p):
    from scipy.spatial import cKDTree
    return cKDTree(CAMP).query(p)[0]
def cand(n, R_):
    """puntos uniformes en anillos alrededor del recorrido"""
    return n
def euler_from(nrm, k, yaw_):
    """rotacion cuyo eje z mezcla vertical y normal"""
    z = nrm * k + np.array([0, 0, 1]) * (1 - k); z /= np.linalg.norm(z, axis=1, keepdims=True)
    from scipy.spatial.transform import Rotation as Ro
    ax = np.cross(np.tile([0, 0, 1.], (len(z), 1)), z); s = np.linalg.norm(ax, axis=1); an = np.arctan2(s, z[:, 2]); ax = ax / np.maximum(s, 1e-9)[:, None] * an[:, None]
    return (Ro.from_rotvec(ax) * Ro.from_euler('z', np.asarray(yaw_)[:, None])).as_euler('xyz')
from geo import _n
def macro_tint(x, y):
    a = _n(x, y, 5.5, 21); b_ = _n(x, y, 1.3, 22); c_ = _n(x, y, 17, 23)
    v = 1 + .24 * a + .26 * b_ + .24 * c_ + .16 * _n(x, y, .45, 24); w = .5 + .5 * np.clip(.9 * a + .7 * b_ + c_, -1, 1)
    return np.stack([v * (.74 + .46 * w), v * (.93 + .14 * w), v * (1.15 - .35 * w)], 1)
LOCAL = lambda x, y: (np.abs(x) < .85) & (y > .2) & (y < 1.9)
def in_tablet(p, hmax, pad=.004):
    bad = np.zeros(len(p), bool); Mi = M.T
    for s in np.linspace(0, hmax, 7):
        q = (p + [0, 0, s] - TBL) @ Mi.T; bad |= (np.abs(q[:, 0]) < TW2 + pad) & (np.abs(q[:, 2]) < TH / 2 + pad) & (q[:, 1] > -.006) & (q[:, 1] < .016)
    return bad
TW2 = geo.TW / 2
def scatter_field():
    out = []
    # (radio max de distancia a camara, densidad base, malla)
    DN = lambda d: 3300 * np.maximum(d / 2.1, 1.) ** -1.75   # densidad continua segun distancia
    for lo, hi in ((0, 2.1), (2.1, 4), (4, 9), (9, 20), (20, 45), (45, 95)):
        dens = DN(lo)
        a = CAMP.min(0)[:2] - hi; b_ = CAMP.max(0)[:2] + hi; a = np.maximum(a, -100); b_ = np.minimum(b_, 100)
        n = int((b_ - a).prod() * dens)
        for ch in range(0, n, 2000000):
            k = min(2000000, n - ch); p = RNG.rand(k, 2) * (b_ - a) + a
            p = np.c_[p, height(p[:, 0], p[:, 1])]; d = dcam(p); q = (d >= lo) & (d < hi) & (RNG.rand(k) * dens < DN(d)); p, d = p[q], d[q]; q = visible(p); p, d = p[q], d[q]
            out.append((p, np.maximum(d / 2.1, 1.)))
    return np.vstack([o[0] for o in out]), np.concatenate([o[1] for o in out])
pts, mul = scatter_field(); log('matas', len(pts))
nr = normals(pts[:, 0], pts[:, 1])
hs = RNG.uniform(.78, 1.25, len(pts)) * (1 + .22 * _n(pts[:, 0], pts[:, 1], .7, 31) + .25 * _n(pts[:, 0], pts[:, 1], 3.1, 32) * (~LOCAL(pts[:, 0], pts[:, 1])))
lw = np.exp(-(np.maximum(np.abs(pts[:, 0]) - .55, 0) / .35) ** 2 - (np.maximum(np.abs(pts[:, 1] - 1.0) - .75, 0) / .35) ** 2)
hs = hs * (1 - .47 * lw)   # cesped mas corto en la cima
scl = np.stack([mul, mul, hs * mul ** .55], 1); near = lw * np.exp(RNG.normal(0, .3, len(pts))) > .45
# despeja la punta del lapiz para que se vea apoyada en la hierba
_t = hit(404, 383, .012); _q = pts - _t; _w = (np.abs(_q[:, 0] - _q[:, 1] * _t[0] / _t[1]) < .026) & (_q[:, 1] > -.17) & (_q[:, 1] < .012); scl[_w, 2] *= np.interp(-_q[_w, 1], [0, .06, .17], [.25, .33, .9])
keep = ~in_tablet(pts, .055) & (near | (RNG.rand(len(pts)) < 1 / 2.75)); low = in_tablet(pts, .075)
scl[low, 2] *= .75

WIND = np.array([.93, -.37])
def gn_scatter(name, p, rot, scale, idx, tint, collection, amp):
    """nube de puntos + nodos: instancia con viento viajero (rafagas) segun posicion y tiempo"""
    ph_ = RNG.uniform(0, 6.283, len(p)).astype(np.float32); kp = seg_visible(p); p, rot, scale, idx, tint, ph_ = p[kp], rot[kp], scale[kp], np.asarray(idx)[kp], tint[kp], ph_[kp]; COUNT.append(len(p))
    me = bpy.data.meshes.new(name); me.vertices.add(len(p)); me.vertices.foreach_set('co', p.astype(np.float32).ravel())
    def av(k, v): me.attributes.new(k, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', v.astype(np.float32).ravel())
    av('rot', rot); av('scl', scale); me.attributes.new('idx', 'INT', 'POINT').data.foreach_set('value', idx.astype(np.int32))
    me.attributes.new('ph', 'FLOAT', 'POINT').data.foreach_set('value', ph_)
    me.attributes.new('tint', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.c_[tint, np.ones(len(p))].astype(np.float32).ravel())
    o = bpy.data.objects.new(name, me); S.collection.objects.link(o)
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree'); ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    L = ng.links.new; gi = ng.nodes.new('NodeGroupInput'); go = ng.nodes.new('NodeGroupOutput')
    m2p = ng.nodes.new('GeometryNodeMeshToPoints'); L(gi.outputs[0], m2p.inputs['Mesh'])
    ci = ng.nodes.new('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value = collection; ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
    io = ng.nodes.new('GeometryNodeInstanceOnPoints'); io.inputs['Pick Instance'].default_value = True
    def na(k, t):
        n = ng.nodes.new('GeometryNodeInputNamedAttribute'); n.data_type = t; n.inputs['Name'].default_value = k; return next(s for s in n.outputs if s.enabled)
    def ma(op, a, b_=None, c_=None):
        n = ng.nodes.new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, b_, c_)):
            if v is None: continue
            if hasattr(v, 'node'): L(v, n.inputs[i])
            else: n.inputs[i].default_value = v
        return n.outputs[0]
    T = ng.nodes.new('GeometryNodeInputSceneTime').outputs['Seconds']; pos = ng.nodes.new('GeometryNodeInputPosition').outputs[0]; ph = na('ph', 'FLOAT')
    def gust(sc, sp, det):
        mv = ng.nodes.new('ShaderNodeCombineXYZ'); L(ma('MULTIPLY', T, -WIND[0] * sp), mv.inputs[0]); L(ma('MULTIPLY', T, -WIND[1] * sp), mv.inputs[1]); L(ma('MULTIPLY', T, .15), mv.inputs[2])
        ad = ng.nodes.new('ShaderNodeVectorMath'); ad.operation = 'ADD'; L(pos, ad.inputs[0]); L(mv.outputs[0], ad.inputs[1])
        nz = ng.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = sc; nz.inputs['Detail'].default_value = det; L(ad.outputs[0], nz.inputs['Vector']); return nz.outputs[0]
    g1 = gust(.55, 1.5, 1.); g2 = gust(3.2, .55, 0.)
    base = ma('MULTIPLY', ma('SUBTRACT', g1, .30), .62 * amp)                              # rafaga grande
    fl = ma('MULTIPLY', ma('SINE', ma('MULTIPLY_ADD', T, 5.2, ph)), ma('MULTIPLY', g1, .075 * amp))  # vibracion
    along = ma('ADD', ma('ADD', base, fl), ma('MULTIPLY', ma('SUBTRACT', g2, .5), .30 * amp))
    side = ma('ADD', ma('MULTIPLY', ma('SINE', ma('MULTIPLY_ADD', T, 3.7, ma('MULTIPLY', ph, 1.7))), .035 * amp), ma('MULTIPLY', ma('SUBTRACT', g2, .5), .12 * amp))
    eu = ng.nodes.new('ShaderNodeCombineXYZ')   # inclinacion hacia WIND: eje = z x wind
    L(ma('ADD', ma('MULTIPLY', along, -WIND[1]), ma('MULTIPLY', side, WIND[0])), eu.inputs[0]); L(ma('ADD', ma('MULTIPLY', along, WIND[0]), ma('MULTIPLY', side, WIND[1])), eu.inputs[1])
    e1 = ng.nodes.new('FunctionNodeEulerToRotation'); L(na('rot', 'FLOAT_VECTOR'), e1.inputs[0]); e2 = ng.nodes.new('FunctionNodeEulerToRotation'); L(eu.outputs[0], e2.inputs[0])
    rr = ng.nodes.new('FunctionNodeRotateRotation'); rr.rotation_space = 'GLOBAL'; L(e1.outputs[0], rr.inputs[0]); L(e2.outputs[0], rr.inputs[1])
    L(m2p.outputs[0], io.inputs['Points']); L(ci.outputs[0], io.inputs['Instance']); L(na('idx', 'INT'), io.inputs['Instance Index']); L(rr.outputs[0], io.inputs['Rotation']); L(na('scl', 'FLOAT_VECTOR'), io.inputs['Scale']); L(io.outputs[0], go.inputs[0])
    md = o.modifiers.new('gn', 'NODES'); md.node_group = ng; return o
def hide(c):
    for lc in bpy.context.view_layer.layer_collection.children:
        if lc.name == c.name: lc.exclude = True
for c in (cA, cG, cM, cT, cF, cL, cB, cS): hide(c)
tn = macro_tint(pts[:, 0], pts[:, 1]) * (1 + .38 * lw * geo.sm(-.12, .30, pts[:, 0]))[:, None]; eu = euler_from(nr, .45, RNG.uniform(0, 6.283, len(pts)))
for nm, sel, c, k in (('hierba_cerca', near & keep, cG, 9), ('hierba_lejos', ~near & keep, cM, 6)):
    gn_scatter(nm, pts[sel], eu[sel], scl[sel], RNG.randint(0, k, sel.sum()), tn[sel], c, 1.0)
log('hierba', near.sum(), (~near).sum())

def place(xy, sink=0.): xy = np.asarray(xy, float); return np.c_[xy, height(xy[:, 0], xy[:, 1]) - sink]
def rnd_field(dens, dmax, marg=.1, clump=None, seed=0):
    a = np.maximum(CAMP.min(0)[:2] - dmax, -95); b_ = np.minimum(CAMP.max(0)[:2] + dmax, 95); n = int((b_ - a).prod() * dens); p = RNG.rand(n, 2) * (b_ - a) + a
    if clump: q = _n(p[:, 0], p[:, 1], clump[0], seed) + RNG.normal(0, .06, n) > clump[1]; p = p[q]
    p = p[~((np.abs(p[:, 0]) < .62) & (p[:, 1] > .3) & (p[:, 1] < 1.65))]  # la zona final se coloca a mano
    p = place(p); d = dcam(p); q = (d < dmax) & visible(p, marg) & (d > .22); return p[q], d[q]
def refpix(L_, hgt):  # pixeles de la referencia -> base de la planta en el terreno
    r = []
    for u, v in L_:
        q = hit(u, v, hgt)
        if q is not None: r.append(q[:2])
    return place(r)

# flores: manchones por el valle + posiciones de la referencia
P1, D1 = rnd_field(80, 8, clump=(2.6, .06), seed=41); P2, D2 = rnd_field(6.0, 24, clump=(5, .08), seed=42); q = D2 > 6; P2, D2 = P2[q], D2[q]
ref_d = [(74, 370), (66, 381), (72, 393), (298, 460), (310, 447), (299, 476), (443, 482), (474, 531), (411, 409), (408, 418), (377, 393), (318, 524), (106, 569), (57, 589), (152, 556), (2, 467), (420, 583), (454, 585), (454, 600), (443, 608), (427, 604), (470, 610), (541, 550), (557, 546), (511, 541), (517, 556), (304, 389), (122, 594), (500, 555)]
ref_o = [(361, 382), (527, 475), (53, 538)]
Pd = refpix(ref_d, .040); Po = refpix(ref_o, .042)
def fl_arrays(p, idx, sc, face=None):
    n = len(p); yw = RNG.uniform(0, 6.283, n) if face is None else face; return p, euler_from(normals(p[:, 0], p[:, 1]), .35, yw), np.repeat(sc[:, None], 3, 1), idx, np.ones((n, 3))
idx1 = np.where(RNG.rand(len(P1)) < .86, RNG.randint(0, 7, len(P1)), RNG.randint(7, 10, len(P1))); idx2 = np.where(RNG.rand(len(P2)) < .86, RNG.randint(0, 7, len(P2)), RNG.randint(7, 10, len(P2)))
sets = [fl_arrays(P1, idx1, RNG.uniform(1.25, 2.1, len(P1)) * np.maximum(D1 / 4, 1) ** .5), fl_arrays(P2, idx2, RNG.uniform(1.2, 1.7, len(P2)) * np.maximum(D2 / 4, 1) ** .72),
        fl_arrays(Pd, np.array([1, 3, 2, 2, 1, 3, 4, 1, 0, 1, 4, 0, 5, 1, 0, 2, 3, 1, 5, 2, 4, 1, 0, 1, 0, 4, 3, 2, 1]), RNG.uniform(.68, .84, len(Pd)), RNG.uniform(-2.6, -.5, len(Pd))),
        fl_arrays(Po, np.array([8, 7, 9]), np.full(3, .95), np.array([-1.2, -1.8, -1.5]))]
gn_scatter('flores', *[np.concatenate([s[i] for s in sets]) for i in range(5)], cF, .8); log('flores', sum(len(s[0]) for s in sets))

# trebol y hojas anchas entre la hierba
P1, D1 = rnd_field(26, 4.5, clump=(.8, .02), seed=43)
ref_c = [(125, 408), (145, 398), (112, 398), (190, 402), (275, 408), (450, 377), (485, 390), (490, 410), (480, 440), (210, 600), (170, 420), (325, 470), (100, 505), (500, 475), (440, 460), (350, 570), (225, 425)]
Pc = refpix(ref_c, .022); pc = np.vstack([P1, Pc]); n = len(pc); li = RNG.randint(4, nLeaf, n)
gn_scatter('trebol', pc, euler_from(normals(pc[:, 0], pc[:, 1]), .7, RNG.uniform(0, 6.283, n)), np.repeat(np.r_[RNG.uniform(.75, 1.15, len(P1)), RNG.uniform(.95, 1.3, len(Pc))][:, None], 3, 1), li, np.ones((n, 3)), cL, .35)
# espigas
P1, D1 = rnd_field(7, 6, clump=(1.2, .0), seed=44); Ps = refpix([(52, 330), (62, 345), (356, 415), (438, 402), (525, 440), (452, 415), (560, 430), (15, 410)], .01); Ps2 = place([[.235 * 1.36 + .0, 1.36], [-.31, 1.33]]); pc = np.vstack([P1, Ps, Ps2]); n = len(pc)
gn_scatter('espigas', pc, euler_from(normals(pc[:, 0], pc[:, 1]), .15, RNG.uniform(0, 6.283, n)), np.repeat(np.r_[RNG.uniform(.9, 1.7, len(P1)), RNG.uniform(.55, .75, len(Ps) + 2)][:, None], 3, 1), RNG.randint(0, 4, n), np.ones((n, 3)), cS, 1.1)
# matas altas: valle, hombro de la colina y esquina inferior derecha de la referencia
P1, D1 = rnd_field(9, 22, clump=(2.2, .02), seed=45); P1 = P1[D1 > .8]; D1 = dcam(P1)
Pt = refpix([(590, 600), (578, 612), (604, 580), (598, 560)], .0); q = RNG.normal(0, 1, (26, 2)) * [.34, .30] + [-1.62, .92]; q = place(q); pc = np.vstack([P1, Pt, q]); n = len(pc)
gn_scatter('altas', pc, euler_from(normals(pc[:, 0], pc[:, 1]), .3, RNG.uniform(0, 6.283, n)), np.repeat(np.r_[RNG.uniform(.8, 1.7, len(P1)) * np.maximum(D1 / 5, 1) ** .4, [.95, .85, 1.0, .8], RNG.uniform(.5, .9, len(q))][:, None], 3, 1), RNG.randint(0, 5, n), macro_tint(pc[:, 0], pc[:, 1]) * np.where((np.arange(n) >= len(P1)) & (np.arange(n) < len(P1) + 4), 1.3, .92)[:, None], cT, 1.15)
# matorral y arboles en las laderas (lejos del recorrido, de la loma y del encuadre final)
def thicket(ncl, rmin, rmax, per, spread, seed):
    rs = np.random.RandomState(seed); out = []
    while len(out) < ncl:
        c_ = rs.uniform(-70, 70, 2); 
        if rmin < np.hypot(c_[0] + 5, c_[1]) < rmax: out.append(c_)
    p = np.vstack([c_ + rs.normal(0, spread * rs.uniform(.5, 1.3), (rs.randint(*per), 2)) * [1.4, 1] for c_ in out])
    p = place(p); d = dcam(p); az = np.degrees(np.arctan2(p[:, 0], p[:, 1]))
    q = (d > max(6.5, rmin * .55)) & (np.hypot(p[:, 0] + 1.5, p[:, 1] - 1) > 8) & ~((p[:, 1] > 1) & (np.abs(az) < 24)) & visible(p, .3); return p[q], d[q]
P1, D1 = thicket(95, 15, 68, (3, 11), 2.2, 5); n = len(P1); i_s = [i for i, b_ in enumerate(BN) if b_.startswith('sears')]; i_w = [i for i, b_ in enumerate(BN) if b_.startswith('shrub')]
sc = RNG.uniform(.28, .75, n) * np.clip(D1 / 22, .6, 1.7)
gn_scatter('arbustos', P1 - np.c_[0 * sc, 0 * sc, .35 * sc], euler_from(normals(P1[:, 0], P1[:, 1]), .1, RNG.uniform(0, 6.283, n)), sc[:, None] * np.array([1.25, 1.25, .95]), np.where(RNG.rand(n) < .85, RNG.choice(i_s, n), RNG.choice(i_w, n)), np.ones((n, 3)), cB, .06)
P1, D1 = thicket(30, 30, 72, (1, 5), 3.2, 9); n2 = len(P1)
gn_scatter('arboles', P1 - [0, 0, .1], np.c_[np.zeros((n2, 2)), RNG.uniform(0, 6.283, n2)], np.repeat(RNG.uniform(.75, 1.35, n2)[:, None], 3, 1), RNG.randint(0, 2, n2), np.ones((n2, 3)), cA, .035); log('arbustos', n, 'arboles', n2)
i_p = [i for i, b_ in enumerate(BN) if b_.startswith('peri')]; P1, D1 = rnd_field(1.3, 12, clump=(2.2, .16), seed=47); q = D1 > .7; P1 = P1[q]; n = len(P1)
gn_scatter('vinca', P1, euler_from(normals(P1[:, 0], P1[:, 1]), .4, RNG.uniform(0, 6.283, n)), np.repeat(RNG.uniform(.5, .9, n)[:, None], 3, 1), RNG.choice(i_p, n), np.ones((n, 3)), cB, .5)
log('plantas', n)
if PREMODE:   # hierba en el borde que solo ve el preludio (azar propio: no altera la siembra de la toma)
    rs = np.random.RandomState(77); q = rs.rand(int(16 * 16 * 3300), 2) * 16 + [-27, -13]; q = np.c_[q, height(q[:, 0], q[:, 1])]; d = np.minimum(dcam(q), np.min([np.linalg.norm(q - PCAM[f][0], axis=1) for f in range(-50, 1, 5)], 0))
    v = np.zeros(len(q), bool)
    for f in range(-60, 1, 4):
        c, y, pt, ln = PCAM[f]; e = q - c; fx = e[:, 0] * math.sin(y) + e[:, 1] * math.cos(y); v |= (np.abs(e[:, 0] * math.cos(y) - e[:, 1] * math.sin(y)) < fx * (18 / ln + .15) + .4) & (fx > -.1)
    k = v & ~visible(q) & (rs.rand(len(q)) * 3300 * 2.75 < 3300 * np.maximum(d / 2.1, 1.) ** -1.75); q, d = q[k], d[k]; mu = np.maximum(d / 2.1, 1.); n = len(q)
    h_ = rs.uniform(.78, 1.25, n) * (1 + .22 * _n(q[:, 0], q[:, 1], .7, 31) + .25 * _n(q[:, 0], q[:, 1], 3.1, 32))
    gn_scatter('hierba_borde', q, euler_from(normals(q[:, 0], q[:, 1]), .45, rs.uniform(0, 6.283, n)), np.stack([mu, mu, h_ * mu ** .55], 1), rs.randint(0, 6, n), macro_tint(q[:, 0], q[:, 1]), cM, 1.0); log('hierba borde', n)

# ------------------------------------------------------------------ tableta
BLACK = principled('negro mate', (.0118, .0124, .0158), .50, spec=.22); EDGE = principled('canto', (.60, .62, .66), .36, .75); BACK = principled('trasera', (.012, .012, .014), .5)
GLASS = principled('vidrio', (.0125, .0165, .0225), .06, spec=.20); LINE = principled('linea', (.80, .66, .56), .25, 1.); BTN = principled('boton', (.0085, .0088, .010), .33, spec=.55)
m, nt, out = mat('pantalla'); SCREEN = m; b = nn(nt, 'ShaderNodeBsdfPrincipled', Roughness=.07); b.inputs['Base Color'].default_value = (.002, .002, .003, 1)
tx = nn(nt, 'ShaderNodeTexImage'); tx.image = bpy.data.images.load(P('work/screen.png')); tx.interpolation = 'Cubic'; nt.links.new(tx.outputs[0], b.inputs['Emission Color']); b.inputs['Specular IOR Level'].default_value = .26; b.inputs['Emission Strength'].default_value = 1.05; nt.links.new(b.outputs[0], out.inputs[0])
tab = bpy.data.objects.new('tableta', None); S.collection.objects.link(tab); mw = Matrix([list(map(float, M[i])) for i in range(3)]).to_4x4(); mw.translation = Vector(TP); tab.matrix_world = mw
def rrect(x0, x1, z0, z1, r, n=14):
    o = []
    for cx, cz, a0 in ((x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180), (x1 - r, z0 + r, 270)):
        for i in range(n + 1): a = math.radians(a0 + 90 * i / n); o.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return np.array(o)
def loft(name, rings, mats, ringmat, cap0=None, cap1=None, smooth=True):
    """rings: lista (contorno Nx2, y)"""
    n = len(rings[0][0]); V = np.vstack([np.c_[c_[:, 0], np.full(n, y), c_[:, 1]] for c_, y in rings]); F = []; fm = []
    for i in range(len(rings) - 1):
        for k in range(n): F.append((i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k)); fm.append(ringmat[i])
    if cap0 is not None: F.append(tuple(range(n))[::-1]); fm.append(cap0)
    if cap1 is not None: F.append(tuple((len(rings) - 1) * n + k for k in range(n))); fm.append(cap1)
    o = mesh_obj(name, V, F, mats, fm=fm, smooth=smooth); o.parent = tab
    if smooth:
        for i, p in enumerate(o.data.polygons):
            if len(p.vertices) > 4: p.use_smooth = False
    return o
X0, X1, Z0, Z1 = -TW2, TW2, -TH / 2, TH / 2; RC = .0285; ins = lambda d: rrect(X0 + d, X1 - d, Z0 + d, Z1 - d, RC - d)
def side(c_, d): c_ = c_.copy(); k_ = np.clip((X0 + RC - c_[:, 0]) / RC, 0, 1); c_[:, 0] -= d * k_; c_[:, 1] -= d * .55 * np.clip((Z0 + RC - c_[:, 1]) / RC, 0, 1); return c_
loft('cuerpo', [(ins(.0009), .0002), (side(ins(.0004), .0012), .0006), (side(ins(0), .0030), .0020), (side(ins(0), .0030), .0062), (ins(.0012), .0082), (ins(.004), .0092)], [EDGE, BACK], [0, 0, 0, 1, 1], None, 1)
U = lambda u: X0 + u * geo.TW; Vv = lambda v: Z1 - v * TH
xd = U(.1605); o = ins(.0009)
def clip(o, keep_left):
    r = []
    for i in range(len(o)):
        a, b_ = o[i], o[(i + 1) % len(o)]; ia, ib = ((a[0] < xd), (b_[0] < xd)); ia, ib = (ia, ib) if keep_left else (not ia, not ib)
        if ia: r.append(a)
        if ia != ib: t = (xd - a[0]) / (b_[0] - a[0]); r.append(a + t * (b_ - a))
    return np.array(r)
for nm, kl, mt in (('panel', True, BLACK), ('cristal', False, GLASS)):
    c_ = clip(o, kl); ob = mesh_obj(nm, np.c_[c_[:, 0], np.full(len(c_), .0002), c_[:, 1]], [tuple(range(len(c_)))], [mt], smooth=False); ob.parent = tab
ob = mesh_obj('linea', [(xd - .0004, -.0001, Z0 + .001), (xd + .0004, -.0001, Z0 + .001), (xd + .0004, -.0001, Z1 - .001), (xd - .0004, -.0001, Z1 - .001)], [(0, 1, 2, 3)], [LINE], smooth=False); ob.parent = tab
sx0, sx1, sz1, sz0 = U(.1855), U(.9533), Vv(.1455), Vv(.8385)
ob = mesh_obj('pantalla', [(sx0, 0, sz0), (sx1, 0, sz0), (sx1, 0, sz1), (sx0, 0, sz1)], [(0, 1, 2, 3)], [SCREEN], smooth=False); ob.parent = tab
uv = ob.data.uv_layers.new(name='uv'); uv.data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1])
def to_uv(zx, zy):  # pixel del recorte z1 -> coordenadas locales de la tableta
    d = ray(60 + zx / 6, 200 + zy / 6); n_ = M[:, 1]; p = d * ((TBL @ n_) / (d @ n_)); q = M.T @ (p - TBL); return q[0], q[2]
bx = [to_uv(*c_) for c_ in ((210, 212), (218, 283), (225, 347), (252, 654), (258, 724), (265, 801))]; xb = np.mean([b_[0] for b_ in bx])
for i, (x, z) in enumerate(bx):
    w, h_ = .0098, .0046; f = lambda d, x=x, z=z: rrect(xb - w + d, xb + w - d, z - h_ + d, z + h_ - d, .0014, 5)
    loft('btn%d' % i, [(f(-.0004), .0001), (f(0), -.0004), (f(0), -.0011), (f(.0005), -.0016), (f(.0009), -.0017)], [BTN], [0] * 4, None, 0)
    loft('jun%d' % i, [(f(-.0009), .00005), (f(-.0005), .00005)], [principled('junta', (.002, .002, .002), .9)], [0])
wx, wz = to_uv(240, 497); wx = xb; cir = lambda r, n=72: np.array([(wx + r * math.cos(2 * math.pi * k / n), wz + r * math.sin(2 * math.pi * k / n)) for k in range(n)])
R_ = .0148; loft('rueda', [(cir(R_ * 1.04), .0001), (cir(R_), -.0010), (cir(R_ * .965), -.0020), (cir(R_ * .90), -.0022), (cir(R_ * .60), -.0013), (cir(R_ * .50), -.0010), (cir(R_ * .47), -.0004), (cir(R_ * .45), -.0010), (cir(R_ * .42), -.0014)], [BTN], [0] * 8, None, 0)

# ------------------------------------------------------------------ lapiz
tip = hit(404, 383, .012); dE = ray(479, 248); E_ = dE * ((tip[1] + .02) / dE[1]); ax = E_ - tip; Lp = np.linalg.norm(ax); ax /= Lp; log('lapiz', Lp)
PEN = principled('lapiz', (.025, .025, .031), .50, spec=.30); NIB = principled('punta', (.004, .004, .005), .45); RING = principled('anillo', (.86, .87, .90), .25, .6); PB = principled('bot lapiz', (.012, .012, .014), .40, spec=.4)
r = .0053; prof = [(0, .0005, 1), (.004, .0009, 1), (.012, .0014, 1), (.0125, .0017, 0), (.120, r * .93, 0), (.135, r * .985, 0), (.155, r, 0), (.17, r, 0), (.50, r, 0), (.90, r, 0), (.921, r, 0), (.925, r, 0), (.9252, r * 1.015, 2), (.9262, r * 1.015, 2), (.9330, r * 1.015, 2), (.9340, r * 1.015, 2), (.9342, r * .995, 0), (.938, r * .995, 0), (.985, r * .985, 0), (.994, r * .90, 0), (1., r * .70, 0)]
ns = 48; V = []; F = []; fm = []
for i, (s, rr, mt) in enumerate(prof):
    for k in range(ns): a = 2 * math.pi * k / ns; V.append((rr * math.cos(a), rr * math.sin(a), s * Lp))
    if i:
        for k in range(ns): F.append(((i - 1) * ns + k, (i - 1) * ns + (k + 1) % ns, i * ns + (k + 1) % ns, i * ns + k)); fm.append(prof[i][2])
F.append(tuple((len(prof) - 1) * ns + k for k in range(ns))); fm.append(0); F.append(tuple(range(ns))[::-1]); fm.append(1)
pen = mesh_obj('lapiz', V, F, [PEN, NIB, RING], fm=fm);
f_ = -(tip + E_) / 2; f_ = f_ - (f_ @ ax) * ax; f_ /= np.linalg.norm(f_); sd = np.cross(ax, f_); f_ = f_ * math.cos(.35) + sd * math.sin(.35) * (1 if (sd @ np.array([1, 0, 0])) > 0 else -1); sd = np.cross(ax, f_)
mw = Matrix([[f_[i], sd[i], ax[i]] for i in range(3)]).to_4x4(); mw.translation = Vector(tip); pen.matrix_world = mw
for s0, s1 in ((.235, .315), (.345, .425)):
    g = []; nb = 20
    for d, y in ((0, r * .90), (0, r * 1.06), (.0004, r * 1.13), (.0011, r * 1.15)):
        g.append(np.array([(((s0 + s1) / 2 * Lp + ((s1 - s0) / 2 * Lp - .0017) * (1 if math.sin(t) >= 0 else -1) + (.0017 - d) * math.sin(t)), (.0017 - d) * math.cos(t), y) for t in np.linspace(0, 2 * math.pi, nb, endpoint=False)]))
    V = np.vstack([np.c_[q[:, 2], q[:, 1], q[:, 0]] for q in g]); F = [(i * nb + k, i * nb + (k + 1) % nb, (i + 1) * nb + (k + 1) % nb, (i + 1) * nb + k) for i in range(3) for k in range(nb)] + [tuple(3 * nb + k for k in range(nb))]
    q = mesh_obj('pb', V, F, [PB]); q.parent = pen

# ------------------------------------------------------------------ luz y cielo
w = bpy.data.worlds.new('cielo'); S.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); L = nt.links.new
out = nt.nodes.new('ShaderNodeOutputWorld'); env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(P('work/sky.png')); env.interpolation = 'Cubic'
tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); L(tc.outputs['Generated'], mp.inputs['Vector']); L(mp.outputs[0], env.inputs['Vector'])
# equirect de Blender: centro = -Y... giramos para que el centro de la imagen sea +Y; deriva lentisima de nubes que termina en 0
for f, a in ((1, .9), (N, 0.)): mp.inputs['Rotation'].default_value = (0, 0, math.radians(-90 + 0) + math.radians(a)); mp.inputs['Rotation'].keyframe_insert('default_value', frame=f)
if PREMODE:   # deriva de nubes que enlaza con el cuadro 1; cielo ampliado solo para rayos de camara
    for f in range(1 - PRE, 1): mp.inputs['Rotation'].default_value = (0, 0, math.radians(-90 + .9 + 1.1 * ((1 - f) / PRE) ** 2)); mp.inputs['Rotation'].keyframe_insert('default_value', frame=f)
    env0 = env; env2 = nt.nodes.new('ShaderNodeTexEnvironment'); env2.image = bpy.data.images.load(P('work/sky2.png')); env2.interpolation = 'Cubic'; L(mp.outputs[0], env2.inputs['Vector'])
    l2 = nt.nodes.new('ShaderNodeLightPath'); env = nt.nodes.new('ShaderNodeMixRGB'); L(l2.outputs['Is Camera Ray'], env.inputs[0]); L(env0.outputs[0], env.inputs[1]); L(env2.outputs[0], env.inputs[2])
bg = nt.nodes.new('ShaderNodeBackground'); lp = nt.nodes.new('ShaderNodeLightPath'); L(env.outputs[0], bg.inputs[0])
mx = nn(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(lp.outputs['Is Camera Ray'], mx.inputs[0]); mx.inputs[1].default_value = 1.0 - .95; mx.inputs[2].default_value = .95; L(mx.outputs[0], bg.inputs[1]); L(bg.outputs[0], out.inputs[0])
w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 1024
sl = bpy.data.lights.new('sol', 'SUN'); so = bpy.data.objects.new('sol', sl); S.collection.objects.link(so); sl.energy = 6.3; sl.angle = math.radians(.7); sl.color = (1., .945, .85)
sd = Vector((.66, -.62, .70)); so.rotation_euler = sd.to_track_quat('Z', 'Y').to_euler()

# ------------------------------------------------------------------ render
R = S.render; R.engine = 'CYCLES'; C = S.cycles; C.device = 'CPU'; C.samples = A.spp; C.use_adaptive_sampling = True; C.adaptive_threshold = A.thr; C.adaptive_min_samples = 6
C.use_denoising = True; C.denoiser = 'OPENIMAGEDENOISE'; C.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; C.denoising_prefilter = 'FAST'
C.max_bounces = A.bnc; C.diffuse_bounces = A.bnc - 1; C.glossy_bounces = 2; C.transmission_bounces = 2; C.transparent_max_bounces = 6; C.caustics_reflective = False; C.caustics_refractive = False; C.sample_clamp_indirect = 4; C.sample_clamp_direct = 12
C.use_animated_seed = True; C.use_light_tree = False
R.use_persistent_data = True; R.threads_mode = 'AUTO'
R.use_motion_blur = bool(A.blur); R.motion_blur_shutter = .45
R.resolution_x = A.res; R.resolution_y = int(round(A.res * 617 / 600 / 2)) * 2; R.resolution_percentage = 100
S.view_settings.view_transform = 'Khronos PBR Neutral'; S.view_settings.look = 'None'
R.image_settings.file_format = 'PNG'; R.image_settings.color_mode = 'RGB'; R.image_settings.color_depth = '8'; R.image_settings.compression = 20
os.makedirs(P(A.out), exist_ok=True)
print('altas', proj(Pt).round(), Pt.round(2), 'suelo tableta')
fr = FR
log('escena lista', len(fr), 'cuadros', 'instancias', sum(COUNT))
for f in fr:
    fn = P(A.out, '%s%04d.png' % (A.tag, f + PRE if PREMODE else f))
    if os.path.exists(fn) and A.out.startswith('frames'): continue
    t = time.time(); S.frame_set(f); R.filepath = fn + '.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(fn + '.tmp.png', fn); log('cuadro', f, '%.1fs' % (time.time() - t))

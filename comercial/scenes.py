"""Guion tecnico: 13 planos, 24 fps, 120 BPM (12 fotogramas = 1 golpe). Total 696 fotogramas = 29 s."""
import bpy, math, os, numpy as np
from mathutils import Vector, Euler, Matrix
import foodlib as F, brand as B
from brand import COL
ASSETS = os.environ.get('ASSETS', 'assets'); pi = math.pi
SHOTS = dict(s1=(0, 96), s2a=(96, 60), s2b=(156, 18), s2c=(174, 18), s2d=(192, 48), s3a=(240, 48), s3b=(288, 48), s4a=(336, 18), s4b=(354, 30), s4c=(384, 18), s4d=(402, 30), s4e=(432, 12), s4f=(444, 18), s4g=(462, 18), s5=(480, 96), s6a=(576, 72), s6b=(648, 48))

# ---------------------------------------------------------------- tiempo
def c01(x): return max(0., min(1., x))
def seg(f, a, b): return c01((f-a)/(b-a))
def eo(t, p=3): return 1-(1-t)**p
def ei(t, p=3): return t**p
def eio(t): return t*t*t*(t*(6*t-15)+10)
def back(t, s=1.9): t -= 1; return t*t*((s+1)*t+s)+1
def lerp(a, b, t): return a+(b-a)*t
def vl(a, b, t): return tuple(lerp(x, y, t) for x, y in zip(a, b))
def pulse(f, at, w): return math.exp(-((f-at)/w)) if f >= at else 0.
def shake(f, at, amp, dec=4.): 
    k = amp*pulse(f, at, dec); return (k*math.sin(f*2.9+1), k*math.sin(f*3.7+2), k*math.cos(f*3.1))

# ---------------------------------------------------------------- escena
class Ctx:
    def __init__(s): s.anim = []; s.props = []; s.cam = None
X = None
def A(*o):
    for q in o:
        if q not in X.anim: X.anim.append(q)
    return o[0]
def reset():
    global X; bpy.ops.wm.read_factory_settings(use_empty=True); F._M.clear(); B._f.clear(); X = Ctx()
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    c = bpy.data.cameras.new('cam'); o = bpy.data.objects.new('cam', c); bpy.context.scene.collection.objects.link(o); bpy.context.scene.camera = o; X.cam = A(o); c.clip_end = 2000; c.clip_start = .02
    X.props += [(c, 'lens'), (c.dof, 'focus_distance')]
def cam(loc, tgt, lens=50, roll=0., focus=None, sh=(0, 0, 0)):
    o = X.cam; l = Vector(loc)+Vector(sh); t = Vector(tgt)+Vector(sh)*.4; q = (t-l).to_track_quat('-Z', 'Y').to_matrix() @ Matrix.Rotation(roll, 3, 'Z'); e = q.to_euler('XYZ', o.rotation_euler); o.location = l; o.rotation_euler = e; o.data.lens = lens
    o.data.dof.focus_distance = focus if focus else (t-l).length
def face(u, prev):
    """Orienta +Z hacia u sin alabeo ni saltos de 180/360 grados (evita fallos del motion blur)."""
    z = math.atan2(u[0], -u[1]); z += 2*pi*round((prev[2]-z)/(2*pi)); return (math.acos(max(-1, min(1, u[2]))), 0, z)
def dof(fs):
    d = X.cam.data.dof; d.use_dof = True; d.aperture_fstop = fs; d.aperture_blades = 0
def area(loc, tgt, size, power, col=(1, .95, .87), name='key', spread=pi, sy=None):
    l = bpy.data.lights.new(name, 'AREA'); l.size = size; l.energy = power; l.color = col; l.spread = spread
    if sy: l.shape = 'RECTANGLE'; l.size_y = sy
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; return o
def animprop(id_, path): X.props.append((id_, path)); return id_
def world(c1, c2, amb=(1, .8, .6), k=.35, hdri=None, hk=.5, rad=.75, cy=.5):
    """Degradado radial en camara; la iluminacion viene del HDRI o color ambiente."""
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; nt = w.node_tree; N = nt.nodes; L = nt.links; bg = next(n for n in N if n.type == 'BACKGROUND'); out = next(n for n in N if n.type == 'OUTPUT_WORLD')
    if hdri: e = N.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(os.path.abspath(f'{ASSETS}/hdri/{hdri}.hdr')); L.new(e.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = hk
    else: bg.inputs[0].default_value = (*amb, 1); bg.inputs[1].default_value = k
    b2 = N.new('ShaderNodeBackground'); tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeVectorMath'); mp.operation = 'SUBTRACT'; mp.inputs[1].default_value = (.5, cy, 0); sc = N.new('ShaderNodeVectorMath'); sc.operation = 'MULTIPLY'; sc.inputs[1].default_value = (1.4, .9, 0); ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.interpolation = 'EASE'; cr.color_ramp.elements[0].color = (*c1, 1); cr.color_ramp.elements[1].color = (*c2, 1); cr.color_ramp.elements[1].position = rad
    L.new(tc.outputs['Window'], mp.inputs[0]); L.new(mp.outputs[0], sc.inputs[0]); L.new(sc.outputs[0], ln.inputs[0]); L.new(ln.outputs['Value'], cr.inputs[0]); L.new(cr.outputs[0], b2.inputs[0]); lp = N.new('ShaderNodeLightPath'); mx = N.new('ShaderNodeMixShader'); L.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); L.new(bg.outputs[0], mx.inputs[1]); L.new(b2.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0])
def studio(t=(0, 0, 1.), k=1., rim=(1, .72, .42)):
    """Luz de producto: ventana grande + dos contras calidos + relleno especular frontal."""
    x, y, z = t; area((x-4.2, y-3.6, z+4.6), t, 3.2, 520*k); area((x+4.2, y+2.6, z+3.), t, 2.2, 620*k, rim, 'rim'); area((x-4., y+3.4, z+1.), t, 1.6, 330*k, rim, 'rim2'); area((x+3., y-5., z+.6), t, 2.5, 130*k, (1, .9, .8), 'fill')
def cyc(col, y=9, rough=.55, r=5.):
    a = np.linspace(0, pi/2, 24); pr = [(-60, 0)]+[(y-r+r*math.sin(t), r-r*math.cos(t)) for t in a]+[(y, 60)]; xs = np.array([-90, 90]); P = np.array(pr); v = np.stack([np.repeat(xs, len(P)), np.tile(P[:, 0], 2), np.tile(P[:, 1], 2)], -1); n = len(P); f = [[j+1, j, n+j, n+j+1] for j in range(n-1)]
    return F.mesh_obj('cyc', v, f, None, F.plain('cyc', col, rough))
def inst(o, parent=None):
    q = bpy.data.objects.new(o.name+'i', o.data); bpy.context.scene.collection.objects.link(q); q.parent = parent
    for m in o.modifiers:
        if m.type == 'SOLIDIFY': d = q.modifiers.new('s', 'SOLIDIFY'); d.thickness = m.thickness; d.offset = m.offset; d.material_offset = m.material_offset
    return q
def hide(o): o.location = (0, 0, -500); return o
def group(o): return [o]+list(o.children_recursive)
def bits(n, kind='crumb', seed=0, size=(.015, .05), col=(.8, .42, .1), emit=0):
    """Fragmentos pequenos (migas, chispas, sal, gotas)."""
    rs = np.random.RandomState(seed); m = F.plain('bit_'+kind, col, .5, emit=emit) if kind != 'drop' else F.glass('bitdrop', col, ior=1.33); base = []
    for k in range(4):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1); o = bpy.context.object; bpy.ops.object.shade_smooth()
        if kind == 'crumb':
            for v in o.data.vertices: v.co *= 1+rs.uniform(-.28, .28)
        o.data.materials.append(m); base.append(hide(o))
    L = []
    for i in range(n): q = inst(base[i % 4]); s = rs.uniform(*size); q.scale = (s,)*3; q['s'] = s; A(q); L.append(q)
    return L
def sph(rs, n):
    v = rs.normal(size=(n, 3)); return v/np.linalg.norm(v, axis=1)[:, None]
def slam(letters, f, at, step=1.2, dur=7, dist=9., spin=.6, seed=0):
    """Las letras caen desde la camara y golpean en su sitio con rebote."""
    for i, o in enumerate(letters):
        t = seg(f, at+i*step-dur*.45, at+i*step+dur*.55); k = back(eo(t, 2), 1.6); s = 1e-4 if t <= 0 else 1.
        o.location = (o['x'], -dist*(1-k), o['z']); o.rotation_euler = (pi/2+spin*(1-k)*(-1)**i, 0, spin*.5*(1-k)*(-1)**i); o.scale = (s,)*3
def pop(letters, f, at, step=1., dur=7):
    for i, o in enumerate(letters):
        t = seg(f, at+i*step, at+i*step+dur); k = max(1e-4, back(t, 2.4)) if t > 0 else 1e-4; o.location = (o['x'], 0, o['z']-.35*(1-min(1, k))); o.rotation_euler = (pi/2, .35*(1-k), 0); o.scale = (k*(1+.5*(1-t)), k, k)
def txt(s, col, width, font='wide', **k):
    """Texto ajustado a un ancho objetivo, con material de plastico satinado."""
    m = F.plain('t_'+s[:5]+font, col, k.pop('rough', .28), coat=k.pop('coat', .6), emit=k.pop('emit', 0)); r, L, w = B.letters(s, m, font, 1., **k); sc = width/w; r.scale = (sc,)*3; r['s'] = sc
    A(*L); return r, L
def whip_in(f, amp, n=6): return amp*(1-eo(seg(f, 0, n), 3))
def whip_out(f, amp, end, n=5): return amp*ei(seg(f, end-n, end), 3)

# ================================================================ ESCENA 1
def s1():
    world((.030, .004, .006), (0, 0, 0), k=.25, amb=(.5, .12, .03), rad=.6); gold = F.plain('gold', (1., .55 if B.MCD else .43, .02), .27, metal=1.); nt = gold.node_tree; bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); bs.inputs['Emission Color'].default_value = (1, .36, .01, 1); em = bs.inputs['Emission Strength']; animprop(em, 'default_value')
    r, ring, til = B.mark(gold, scale=1.6, extrude=.16); A(r, til)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=160, ring_count=80, radius=1); dot = A(bpy.context.object); dot.data.materials.append(F.plain('dot', (1, .62, .16), emit=14))
    L = [area((-5, -5, 5), (0, 0, 0), 3, 0, (1, .85, .6)), area((5, -3, 2), (0, 0, 0), 2, 0, (1, .5, .2)), area((0, 4, 3), (0, 0, 0), 4, 0, (1, .35, .08))]
    for l in L: animprop(l.data, 'energy')
    sweep = A(area((-6, -2.4, 0), (0, 0, 0), .5, 900, (1, .9, .7), sy=6)); animprop(sweep.data, 'energy')
    rs = np.random.RandomState(1); sp = bits(170, 'spark', 1, (.012, .045), (1, .45, .05), 18); D = sph(rs, 170); D[:, 1] *= .5; sv = rs.uniform(1.5, 7., 170)
    # sala del texto detras del simbolo
    r1, l1 = txt("IT'S", COL['white'], 5.0, extrude=.16, bevel=.025); r2, l2 = txt('TIME.', COL['mango'], 8.2, extrude=.18, bevel=.025); r1.location = (0, 14, 1.45); r2.location = (0, 14, -1.2)
    K = [area((-7, 4, 6), (0, 14, 0), 5, 0), area((8, 9, 3), (0, 14, 0), 2.5, 0, (1, .4, .15)), area((0, 20, 5), (0, 14, 0), 5, 0, (1, .2, .08)), area((0, 5, -5), (0, 14, 0), 3, 0, (1, .3, .2))]
    for l in K: animprop(l.data, 'energy')
    em2 = bits(120, 'ember', 3, (.01, .035), (1, .4, .04), 14); E2 = rs.uniform((-7, 4, -4.5), (7, 16, 4.5), (120, 3)); Ed = sph(rs, 20)
    def up(f):
        s = .035*eo(seg(f, 3, 12))+.05*pulse(f, 12, 4)*(f >= 12); s = s*(1-seg(f, 24, 26))+1.3*seg(f, 22, 24.5)*(1-seg(f, 24.5, 27)); dot.scale = (max(s, 1e-4),)*3
        k = back(eo(seg(f, 23.5, 34), 2), 1.5) if f > 23.5 else 1e-4; r.scale = ((1.42 if B.MCD else 1.6)*max(k, 1e-4),)*3; r.rotation_euler = (0, 0, lerp(-1.5, 0, eo(seg(f, 23.5, 44), 3)))
        em.default_value = 5*pulse(f, 24, 4)+.05+.5*pulse(f, 36, 4)+.9*pulse(f, 48, 4)
        for l, p in zip(L, (130, 170, 420)): l.data.energy = p*seg(f, 24, 32)*(1+.9*pulse(f, 36, 4)+1.2*pulse(f, 48, 4))
        x = lerp(-7, 7, eio(seg(f, 30, 58))); sweep.location = (x, -3, 0); sweep.rotation_euler = (Vector((0, 0, 0))-Vector((x, -3, 0))).to_track_quat('-Z', 'Y').to_euler(); sweep.data.energy = 230*seg(f, 28, 34)
        t = ei(seg(f, 49, 58), 2); til.location = (0, -1.2*t, 3.2*t); til.rotation_euler = (pi/2, 3.6*t, 0); til.scale = (1+t*.6,)*3
        for i, o in enumerate(sp): q = sv[i]*(1-math.exp(-max(0, f-24)/9))*1.25; o.location = D[i]*q+np.array([0, 0, -.0012*max(0, f-24)**2]); o.scale = (o['s']*(0 if f < 24 else math.exp(-(f-24)/20))+1e-5,)*3
        for l, p in zip(K, (620, 520, 1500, 160)): l.data.energy = p*(seg(f, 60, 66)+1.1*pulse(f, 66, 3)+1.1*pulse(f, 72, 3))
        slam(l1, f, 66, .9, 7, 7/r1['s']); slam(l2, f, 72, .9, 7, 9/r2['s'], .8)
        q = ei(seg(f, 86, 96), 2)
        for j, o in enumerate(l1+l2): d = Vector((o['x']+.01*j, 0, .6 if o in l1 else -.6)); o.location = Vector(o.location)+Vector((d.x*.9, -2.6*(j % 3)*.6, d.z*2.2))*q; o.rotation_euler = (o.rotation_euler[0]+q*(1.2-(j % 3)), q*(.9 if j % 2 else -.9), 0)
        for i, o in enumerate(em2): o.location = E2[i]+np.array([.02*math.sin(f*.1+i), -.03*f, .012*f]); o.scale = (o['s']*seg(f, 58, 66)+1e-5,)*3
        y = lerp(-9.5, -6.2, eio(seg(f, 0, 50))); y = lerp(y, 5.0, ei(seg(f, 51, 66), 2.3)) if f < 66 else 5+.035*(f-66)+6.5*ei(seg(f, 85, 96), 2.2)
        dx = .67*eio(seg(f, 49, 58))*(1-eio(seg(f, 62.5, 70))) if B.MCD else 0   # con arcos se cruza por el hueco derecho
        cam((.25*math.sin(f*.05)+dx, y, .12*math.sin(f*.07)), (dx, y+10, 0), lerp(42, 27, eio(seg(f, 48, 64))), lerp(0, .5, eio(seg(f, 50, 60)))*(1-eo(seg(f, 60, 69)))+.7*ei(seg(f, 86, 96), 2), None, tuple(a+b for a, b in zip(shake(f, 66, .16), shake(f, 72, .24))))
    return up

# ================================================================ ESCENA 2
def redworld(): world((.86, .045, .022), (.20, .004, .012), hdri='studio_small_09', hk=.32, rad=.8)
SPREAD = dict(bun_bottom=-2.75, sauce_a=-2.15, lettuce_b=-1.72, patty_a=-1.28, cheese_a=-.62, patty_b=-.32, cheese_b=.28, pickles=.62, tomatoes=.95, lettuce_a=1.30, sauce_b=1.72, bun_top=2.12)
def s2a():
    redworld(); studio((0, 0, 0), 1.5); area((0, -3, -6), (0, 0, 0), 4, 260, (1, .5, .3)); root, P = B.F.burger(0); base = {k: (z, P[k].rotation_euler[2]) for k, z in F.STACK}; A(*P.values()); rs = np.random.RandomState(4); keys = list(P)
    cr = bits(90, 'crumb', 5, (.012, .04), (.75, .36, .08)); C = np.c_[rs.uniform(-3.4, 3.4, 90), rs.uniform(-3.4, 3.4, 90), rs.uniform(-3.4, 3.4, 90)]; dr = bits(26, 'sauce', 6, (.03, .085), (.90, .50, .25)); Dr = np.c_[sph(rs, 26)*np.array([2.2, 2.2, .6])]
    big = B.poly_obj('bigring', B.ring(1, .7, False), F.plain('bigr', (.62, .018, .016), .5), .03, .01); big.cycles.use_motion_blur = False; big.scale = (6.2,)*3; big.location = (0, 0, 0); A(big)
    def up(f):
        e = eo(seg(f, 0, 13), 4)
        for i, k in enumerate(keys): z, r0 = base[k]; o = P[k]; o.location = (.10*math.sin(i*1.9+f*.045)*e, .10*math.cos(i*2.3+f*.04)*e, lerp(z-1.15, SPREAD[k]+.05*math.sin(f*.09+i), e)); w = (-1)**i*(.010+.004*(i % 3)); o.rotation_euler = (.13*math.sin(i*1.7+f*.05)*e, .13*math.cos(i*1.3+f*.045)*e, r0+w*f+.5*e*(-1)**i)
        for i, o in enumerate(cr): o.location = C[i]*lerp(.35, 1, e)+np.array([0, 0, -.006*f]); o.rotation_euler = (f*.05+i, f*.03, 0)
        for i, o in enumerate(dr): o.location = Dr[i]*lerp(.3, 1+.004*f, e)+np.array([0, 0, 2 if i % 2 else -2.2])*e
        a = lerp(-2.45, -.85, eio(seg(f, -8, 66))); el = lerp(.10, .30, eio(seg(f, 0, 60))); d = lerp(4.4, 9.9, eo(seg(f, 0, 14), 3))-1.1*eio(seg(f, 16, 60))+whip_out(f, -3.5, 60)
        loc = (d*math.cos(a)*math.cos(el), d*math.sin(a)*math.cos(el), d*math.sin(el)); u = -Vector(loc).normalized(); big.location = u*7; big.rotation_euler = face(u, big.rotation_euler); cam(loc, (0, 0, -.05), 31, .10*math.sin(f*.04), sh=shake(f, 0, .12))
    dof(1.1); return up
def macro_burger(k=1.): redworld(); studio((0, 0, 1.1), k); root, P = F.burger(0); return root, P
def s2b():
    root, P = macro_burger(1.); dof(.32); area((-1.5, -4.5, .9), (0, -1, 1), .7, 60, (1, .9, .8)); A(root)
    js = bits(24, 'juice', 8, (.010, .026), (.62, .20, .05)); rs = np.random.RandomState(2); J = np.c_[rs.uniform(-1, 1, 24), rs.uniform(-1.6, -1.15, 24), rs.uniform(.6, 1.6, 24)]
    def up(f):
        a = lerp(-1.95, -1.32, f/18)+whip_out(f, .7, 18, 4)-whip_in(f, .5, 4); r = lerp(3.0, 2.72, f/18); cam((r*math.cos(a), r*math.sin(a), 1.22), (1.05*math.cos(a+.05), 1.05*math.sin(a+.05), 1.03), 58, lerp(-.10, .06, f/18))
        for i, o in enumerate(js): o.location = J[i]+np.array([.003*f, 0, .02*f-.0012*f*f])
    return up
def s2c():
    root, P = macro_burger(.85); dof(.26); rs = np.random.RandomState(5); sd = [x for x in bpy.data.objects if x.name.startswith('sesame')][0]
    n = 98; me = sd.data; v = np.array([me.vertices[i].co for i in range(n)]); v -= v.mean(0); fs = F.grid_faces(14, 7); m = [F.mesh_obj('seed', v, fs, np.tile((.9, .7, .4), (n, 1)), F.M('sesame'))]; hide(m[0]); L = [A(inst(m[0])) for _ in range(46)]; S = np.c_[rs.uniform(-.9, .9, 46), rs.uniform(-1.0, .5, 46), rs.uniform(2.25, 4.3, 46)]; R = rs.uniform(-3, 3, (46, 3))
    def up(f):
        for i, o in enumerate(L): z = S[i, 2]-.040*f; g = 1.47+.80*math.sqrt(max(0, 1-(S[i, 0]**2+S[i, 1]**2)/1.15)); o.location = (S[i, 0], S[i, 1], max(z, g)); o.rotation_euler = tuple(R[i]*(1+.05*f))
        t = f/18; cam((lerp(-1.25, .75, t)+whip_out(f, 2.2, 18, 4), -1.9+.2*t, lerp(3.02, 2.62, t)), (lerp(-.25, .30, t)+whip_out(f, 3.4, 18, 4), -.32, 2.12), 50, lerp(.14, -.08, t))
    return up
def s2d():
    redworld(); studio((1.75, 0, 1.2), 1.25); root, P = F.burger(0); root.location = (1.95, 0, -1.05); A(root, *P.values()); order = [k for k, _ in F.STACK]; base = dict(F.STACK); rz = {k: P[k].rotation_euler[2] for k in P}
    rows = [txt('MADE TO', COL['white'], 4.0, 'fat', extrude=.14), txt('MAKE YOU', COL['white'], 4.5, 'fat', extrude=.14), txt('CRAVE.', COL['mango'], 5.1, 'fat', extrude=.18)]
    for (r, _), x, z in zip(rows, (-2.25, -2.0, -1.7), (1.62, .66, -.62)): r.location = (x, 1.9, z)
    area((-5, -4, 3), (-2.5, 1.9, .3), 3, 420); rs = np.random.RandomState(9); cr = bits(110, 'crumb', 7, (.012, .045), (.78, .38, .09)); D = sph(rs, 110); D[:, 2] = abs(D[:, 2])*.7; sp = rs.uniform(1.2, 4.6, 110); dr = bits(30, 'sauce', 8, (.025, .07), (.90, .50, .25)); D2 = sph(rs, 30); D2[:, 2] *= .3
    def up(f):
        for i, k in enumerate(order):
            land = 3+i*1.72 if k != 'bun_top' else 24; t = seg(f, land-9, land); z = base[k]+(1-ei(t, 1.8))*(4.6+.3*i); imp = sum(.030*pulse(f, 3+j*1.72, 1.6)*math.cos((f-3-j*1.72)*1.3) for j in range(i+1, len(order)-1) if f >= 3+j*1.72)
            q = .10*pulse(f, 24, 3.2)*math.cos((f-24)*1.15)*(base[k]+.2)/1.6 if f >= 24 else 0; P[k].location = (0, 0, z-imp-q); w = (1-eo(t, 2))*(1.6 if i % 2 else -1.6); P[k].rotation_euler = (.25*(1-t)*(-1)**i, .2*(1-t), rz[k]+w); s = 1+.05*pulse(f, max(land, 1), 2)*(f >= land); P[k].scale = (s, s, 2-s)
        root.rotation_euler = (0, 0, -.35+.010*f)
        for (r, L), at in zip(rows, (12, 18, 24)): slam(L, f, at, .35, 6, 6/r['s'], .5)
        for i, o in enumerate(cr): u = (1-math.exp(-max(0, f-24)/7)); o.location = np.array([1.95, 0, .55])+D[i]*(1.05+sp[i]*u)+np.array([0, 0, -.0028*max(0, f-24)**2]); o.scale = (o['s'] if f >= 24 else 1e-5,)*3; o.rotation_euler = (f*.2+i, f*.13, 0)
        for i, o in enumerate(dr): u = (1-math.exp(-max(0, f-24)/8)); o.location = np.array([1.95, 0, .45])+D2[i]*(1.1+3.2*u*(.3+(i % 5)/5))+np.array([0, 0, .8*u-.004*max(0, f-24)**2]); o.scale = (o['s'] if f >= 24 else 1e-5,)*3
        d = lerp(9.4, 8.6, eo(seg(f, 0, 24)))-1.0*eo(seg(f, 24, 48), 2)-whip_out(f, 4, 48, 5); cam((lerp(-1.3, .35, eio(seg(f, 0, 48)))+whip_in(f, 7, 6), -d, lerp(-.5, .35, eio(seg(f, 0, 48)))), (.05+whip_in(f, 9, 6), .5, .12), 37, .05*math.sin(f*.06), Vector((1.95, 0, 0)).length*0+d-.6, shake(f, 24, .20, 4))
    dof(1.3); return up

# ================================================================ ESCENA 3
def fry_set(n=8): return [hide(F.fry(i)) for i in range(n)]
def mango_set():
    world(COL['mango'], (.8, .25, .0), amb=(1, .84, .62), k=.22); cyc((.92, .40, .006), 10, .7); area((-6, -5, 8), (0, 0, 1), 2.4, 1250, (1, .97, .92)); area((5.5, 1.5, 5), (0, 0, 1.2), 2.2, 420, (1, .84, .62)); area((2, -7, 1.6), (0, 0, 1), 3, 70)
def salt(n, seed=3): return bits(n, 'salt', seed, (.008, .020), (.98, .96, .92))
def s3a():
    mango_set(); V = fry_set(); box = A(B.fries_box()); inn = B.fries_in_box(box, V, 34); rs = np.random.RandomState(12); n = 64; L = [A(inst(V[i % 8])) for i in range(n)]; D = np.c_[rs.normal(0, .95, n), rs.normal(-.55, 1.0, n), rs.uniform(3.4, 8.2, n)]; W = rs.normal(0, .16, (n, 3)); T0 = rs.uniform(0, 9, n); R0 = np.c_[rs.normal(0, .2, n), rs.normal(0, .25, n), rs.uniform(0, 6, n)]
    for i in range(0, n, 7): D[i] = (rs.uniform(-1.4, 1.4), rs.uniform(-6.5, -4.6), rs.uniform(3.4, 4.8))
    sl = salt(120); S = np.c_[rs.uniform(-3, 3, 120), rs.uniform(-4, 2, 120), rs.uniform(.5, 6, 120)]
    def up(f):
        t = seg(f, -5, 4); q = .16*pulse(f, 4, 2.6)*math.cos((f-4)*1.2) if f >= 4 else 0; q2 = .12*pulse(f, 12, 3)*math.cos((f-12)*1.1) if f >= 12 else 0; g = .10*math.sin(pi*seg(f, 6, 12)); s = 1-q-q2-g; box.location = (0, 0, 7*(1-ei(t, 1.7))); box.scale = (2-s, 2-s, s); box.rotation_euler = (.5*(1-t), 0, .22-.004*f)
        for i, o in enumerate(L):
            u = max(0, f-12-T0[i]*.55); tau = .34*(1-math.exp(-u/3.2))+.0125*u; p = np.array([rs2[i, 0], rs2[i, 1], .75])+D[i]*tau*1.45+np.array([0, 0, -4.2*tau*tau]); o.location = p; o.rotation_euler = R0[i]+W[i]*u*.75+W[i]*7*(1-math.exp(-u/3.)); o.scale = (1 if u > 0 else 1e-4,)*3
        for i, o in enumerate(sl): u = max(0, f-12); o.location = S[i]*np.array([1, 1, min(1, .2+u*.09)])+np.array([0, 0, -.008*u]); o.scale = (o['s']*(u > 0)+1e-5,)*3
        a = -pi/2+lerp(-.55, .38, eio(seg(f, 0, 56))); d = lerp(7.4, 6.0, eo(seg(f, 0, 48), 2))-whip_out(f, 2.5, 48, 4); cam((d*math.cos(a), d*math.sin(a), lerp(.75, .5, f/48)), (0, 0, lerp(1.0, 2.55, eio(seg(f, 8, 30)))), 30, lerp(-.10, .10, f/48), d, shake(f, 4, .12))
    rs2 = np.c_[rs.uniform(-.5, .5, n), rs.uniform(-.1, .15, n)]; dof(.9); return up
def s3b():
    mango_set(); V = fry_set(); box = A(B.fries_box()); B.fries_in_box(box, V, 40); rs = np.random.RandomState(21); n = 58; L = [A(inst(V[i % 8])) for i in range(n)]; a0 = rs.uniform(0, 2*pi, n); rr = rs.uniform(1.7, 3.5, n); zz = np.where(np.arange(n) % 5 == 0, rs.uniform(4.5, 5.3, n), rs.uniform(.12, 1.45, n)); W = rs.normal(0, .05, (n, 3)); R0 = rs.uniform(-3, 3, (n, 3)); sp = rs.uniform(.030, .062, n)
    words = [txt('CRISPY.', COL['chile'], 8.6, extrude=.16), txt('GOLDEN.', COL['white'], 9.2, extrude=.16), txt('PERFECT.', COL['chile'], 9.4, extrude=.16)]
    for r, _ in words: r.location = (0, 2.6, 4.0)
    sl = salt(90, 5); S = np.c_[rs.uniform(-4, 4, 90), rs.uniform(-4, 2, 90), rs.uniform(-.5, 5, 90)]; fast = [A(inst(V[i])) for i in range(5)]
    def up(f):
        box.location = (0, 0, .18+.08*math.sin(f*.12)); box.rotation_euler = (.06*math.sin(f*.1), .05*math.cos(f*.09), -.5+.018*f+.25*sum(eo(seg(f, k, k+6)) for k in (12, 24)))
        for i, o in enumerate(L):
            a = a0[i]+sp[i]*f+.35*sum(eo(seg(f, k, k+7)) for k in (0, 12, 24)); o.location = (rr[i]*math.cos(a), rr[i]*.8*math.sin(a)-.4, zz[i]+.12*math.sin(f*.08+i)); o.rotation_euler = R0[i]+W[i]*f
            hidey = math.sin(a) > .55 and rr[i] > 2.4; o.scale = (.0001 if hidey and False else 1,)*3
        for i, o in enumerate(fast): t = (f-(2+i*9))/7; o.location = (lerp(-4, 4, t)*(-1)**i, -3.9+.12*i, 1.15+.25*(i % 3-1)+.5*t); o.rotation_euler = (1.2+t, .8*t+i, .6*t); o.scale = (1 if 0 <= t <= 1 else 1e-4,)*3
        for (r, W_), a, b in zip(words, (0, 12, 24), (12, 24, 60)):
            slam(W_, f, a+1.5, .28, 5, 5/r['s'], .5); k = 1 if f < b-1 else 1e-4; j = seg(f, b-3, b)
            for i, o in enumerate(W_): o.scale = (o.scale[0]*k*(1+.5*j), o.scale[1]*k*(1-.75*j), o.scale[2]*k)
        for i, o in enumerate(sl): o.location = S[i]+np.array([0, 0, -.012*f])
        a = -pi/2+lerp(.20, -.16, eio(seg(f, 0, 48)))-whip_in(f, .5, 5); d = 7.9-.5*eo(seg(f, 24, 48), 2)+.35*(pulse(f, 12, 3)+pulse(f, 24, 3)); cam((d*math.cos(a), d*math.sin(a), 1.75), (whip_out(f, 9, 48, 5), 0, 2.0), 27, lerp(-.05, .05, f/48), d-.3, shake(f, 24, .12))
    dof(1.1); return up

# ================================================================ ESCENA 4
def s4a():
    world((.42, .03, .10), (.045, .004, .02), hdri='studio_small_09', hk=.25); studio((0, 0, 0), 1.35, (1, .55, .2)); r = A(F.empty('spin')); b, P = F.burger(0, r); b.location = (0, 0, -1.15); big = A(B.poly_obj('bigr', B.arches() if B.MCD else B.ring(1, .68), F.plain('bigm', (1, .40, .008), .5, emit=.05), .12, .03)); big.rotation_euler = (pi/2, 0, 0); area((-3, 1.5, 4), (0, 6, 0), 3, 170, (1, .8, .6))
    def up(f):
        t = f/18; r.rotation_euler = (lerp(-.5, .55, t), lerp(.65, -.4, t), lerp(-1.6, 2.6, eio(seg(f, -4, 20)))); r.location = (0, 0, lerp(-.5, .12, eo(seg(f, 0, 8)))); big.location = (0, 5.5, 0); big.scale = (lerp(1.8, 4.1, eo(seg(f, 0, 14))),)*3; big.rotation_euler = (pi/2, .16*math.sin(f*.16-1.2) if B.MCD else .10*f, 0)
        d = lerp(8.5, 5.6, eo(seg(f, 0, 10)))-whip_out(f, 3., 18, 4); cam((.6-whip_in(f, 5, 5), -d, -.7+.05*f), (-whip_in(f, 9, 5), 0, 0), 36, lerp(-.35, .20, t), d)
    dof(1.1); return up
def s4b():
    world((.30, .07, .010), (.018, .002, .004), hdri='studio_small_09', hk=.20, cy=.62); area((-3.5, -3.4, 3.6), (0, 0, .3), 2.2, 300); area((3.2, 2.6, 2.6), (0, 0, .3), 1.8, 560, (1, .6, .25)); area((-3, 3, 1.6), (0, 0, .3), 1.4, 300, (1, .5, .2)); area((1.6, -4, .5), (0, -1, .2), 1, 40)
    p = F.patty(0); p2 = F.patty(3); p2.location = (.04, .05, -.36); p2.rotation_euler[2] = 1; c0 = F.cheese(1, side=1.92, flat=.62); c1 = F.cheese(1, side=1.92, melt=.4); c2 = F.cheese(1, side=2.14, melt=2.3); n = len(c0.data.vertices); c0.location = (0, 0, .325); c0.rotation_euler = (0, 0, .55); c0.shape_key_add(name='b')
    for i, c in enumerate((c1, c2)): a = np.empty(n*3, np.float32); c.data.vertices.foreach_get('co', a); k = c0.shape_key_add(name=f'k{i}'); k.data.foreach_set('co', a); k.value = 0; animprop(k, 'value'); hide(c)
    KB = c0.data.shape_keys.key_blocks; r, L = txt('THE TASTE.', COL['mango'], 5.5, 'fat', extrude=.10, emit=.12); r.location = (.05, 2.3, 1.24); area((0, -1, 5), (0, 2.3, 1.3), 3, 110, (1, .9, .8))
    em = bits(50, 'ember', 6, (.006, .016), (1, .4, .05), 9); rs = np.random.RandomState(3); E = np.c_[rs.uniform(-2.4, 2.4, 50), rs.uniform(-1.6, 2.6, 50), rs.uniform(-.6, 2, 50)]
    def up(f):
        a = eio(seg(f, -3, 11)); b = eo(seg(f, 7, 32), 1.6); KB['k0'].value = a*(1-b); KB['k1'].value = b; slam(L, f, 6, .3, 5, 2.5/r['s'], .4)
        for i, o in enumerate(em): o.location = E[i]+np.array([.03*math.sin(f*.2+i), 0, .018*f])
        an = lerp(-1.86, -1.47, eio(seg(f, 0, 30)))-whip_in(f, .7, 5); d = lerp(4.1, 3.7, f/30); cam((d*math.cos(an), d*math.sin(an), lerp(.95, .55, f/30)), (whip_out(f, 5, 30, 4), 0, .58), 32, lerp(.08, -.05, f/30), d-.95)
    dof(1.0); return up
def s4c():
    world((1., .42, .012), (.75, .10, .008), amb=(1, .7, .4), k=.5); studio((0, 0, 0), 1.5); V = [hide(F.nugget(i)) for i in range(4)]; n = 17; L = [A(inst(V[i % 4])) for i in range(n)]; rs = np.random.RandomState(8); R0 = rs.uniform(-3, 3, (n, 3)); sb = F.sdf_mesh(lambda p: np.linalg.norm(p, axis=1)-.5-.10*np.sin(p[:, 0]*7)*np.cos(p[:, 1]*6+1)*np.sin(p[:, 2]*7), (-.8,)*3, (.8,)*3, .025); cr = bits(110, 'crumb', 3, (.010, .035), (.72, .32, .06)); C = rs.uniform((-4, -4.5, -3), (4, 3, 3), (110, 3)); dr = bits(34, 'sauce', 2, (.03, .11), (.62, .05, .015)); Dd = sph(rs, 34)
    def up(f):
        for i, o in enumerate(L): a = i*.86+.045*f; r = 1.05+.20*i; o.location = (r*math.cos(a), -2.6+.52*i, r*.74*math.sin(a)); o.rotation_euler = R0[i]+np.array([.022, .018, .028])*f*(-1)**i; o.scale = (1.05,)*3
        for i, o in enumerate(cr): o.location = C[i]+np.array([0, 0, -.01*f]); o.rotation_euler = (i+f*.1, i, 0)
        for i, o in enumerate(dr): o.location = Dd[i]*(.7+.16*f*(.3+(i % 4)/4))+np.array([0, 1.5, 0])
        cam((0, lerp(-7.8, -5.9, eo(seg(f, 0, 18), 2))-whip_in(f, 3, 5)+whip_out(f, 5, 18, 5), .1), (0, 4, 0), 27, lerp(-.8, .25, eo(seg(f, 0, 18), 2)), 6.6-f*.06)
    dof(.8); return up
def s4d():
    world((1., .60, .10), (.95, .27, .006), amb=(1, .86, .66), k=.38, rad=.7); cyc((.95, .42, .008), 7, .8); area((-4, -4, 5), (0, 0, .9), 2., 230); area((3.6, 2.6, 2.4), (1, 0, .9), 1.6, 220, (1, .85, .6)); area((1, 4.5, 2.4), (1.1, 0, .9), 2., 200, (1, .9, .7)); area((-2, -3, 1.), (1.1, 0, .9), .4, 40, sy=3)
    P = B.drink(.84, straw=False, drops=620, ice=6); root = P['root']; A(root, *P['ice']); lv = P['level']; animprop(lv, 'value'); home = [Vector(o.location) for o in P['ice']]; rot = [Vector(o.rotation_euler) for o in P['ice']]; cm = P['cola'].data.materials[0]
    bpy.ops.mesh.primitive_cylinder_add(radius=1, depth=1, vertices=40, end_fill_type='NGON'); st = A(bpy.context.object); bpy.ops.object.shade_smooth(); st.data.materials.append(cm); dr = bits(70, 'cola', 4, (.012, .040), (.20, .035, .008)); rs = np.random.RandomState(6); D = sph(rs, 70); D[:, 2] = abs(D[:, 2])+.7; T0 = rs.choice([6, 9, 12, 15, 18], 70)
    r0_, L0 = txt('THE', COL['white'], 1.75, 'fat', extrude=.14); r0_.location = (-2.02, .9, 1.88); r, L = txt('MOMENT.', COL['chile'], 3.75, 'fat', extrude=.14); r.location = (-1.02, .9, 1.12); GX = 1.28; st.parent = root
    def up(f):
        k = eio(seg(f, -3, 21)); lv.value = 1-k; top = .11+(1.75*lerp(.075, .84, k)-.11); w = .10*(1-seg(f, 18, 21))*(1+.12*math.sin(f*1.7)); st.scale = (max(w, 1e-4), max(w*.9, 1e-4), 5-top); bot = top if f < 18 else lerp(top, 5, seg(f, 18, 22)); st.location = (.08, .05, (bot+5)/2+.0); st.scale[2] = max(1e-3, 5-bot)
        for i, o in enumerate(P['ice']):
            land = 5+i*2.4; t = seg(f, land-6, land); zf = min(home[i].z, max(.35+.2*(i//3), top-.05-.12*(i//3))); o.location = (home[i].x*lerp(.6, 1, t), home[i].y*lerp(.6, 1, t), lerp(4.6, zf, ei(t, 1.6))+.05*pulse(f, land, 3)*math.sin((f-land)*1.1)); o.rotation_euler = tuple(rot[i]+Vector((2, 3, 1))*(1-t)*1.2+Vector((.01, .012, .02))*f)
        for i, o in enumerate(dr): u = max(0, f-T0[i]); q = u/24; o.location = np.array([GX, 0, 1.45])+D[i]*np.array([2.0, 2.0, 2.6])*q*(1.4 if i % 3 else .9)+np.array([0, 0, -4.4*q*q]); o.scale = (o['s'] if 0 < u < 18 else 1e-5,)*3
        slam(L0, f, 6, .3, 6, 2.5/r0_['s'], .4); slam(L, f, 12, .3, 6, 2.5/r['s'], .4); root.rotation_euler = (0, 0, .01*f); root.location = (GX, 0, 0)
        a = -pi/2+lerp(-.16, .08, eio(seg(f, 0, 30)))+whip_in(f, .6, 5); d = lerp(5.7, 5.2, eo(f/30, 2)); cam((d*math.cos(a), d*math.sin(a), lerp(.55, 1.45, eio(seg(f, 0, 30)))), (-.1, 0, lerp(1.0, 1.15, f/30)+whip_out(f, 6, 30, 5)), 31, 0, d-.5)
    dof(.9); return up
def s4e():
    world(COL['chile'], (.2, 0, 0), amb=(1, .8, .6), k=.25); bpy.ops.mesh.primitive_plane_add(size=60); g = bpy.context.object; g.data.materials.append(F.plain('tab', (.62, .014, .012), .55)); area((-5, 3.5, 5.5), (0, 0, 0), 1.6, 560, (1, .95, .88)); area((5, -3, 4), (0, 0, 0), 2, 120, (1, .8, .6))
    V = fry_set(); rs = np.random.RandomState(31); n = 58; L = [A(inst(V[i % 8])) for i in range(n)]; T = np.sort(rs.uniform(-8, 6, n)); Pp = np.c_[rs.normal(0, 1.7, n), rs.normal(0, 1.0, n)]; yaw = rs.uniform(0, 6.3, n); lay = np.minimum(np.arange(n)*.011+.09, .55); tl = rs.normal(0, .10, n); sl = salt(200, 8); S = np.c_[rs.uniform(-3.4, 3.4, 200), rs.uniform(-2.2, 2.2, 200)]; st = rs.uniform(-6, 16, 200)
    big = B.mark(F.plain('mk', COL['mango'], .35), scale=2.6, extrude=.012)[0]; big.rotation_euler = (-pi/2, 0, 0); big.location = (0, 0, .02)
    def up(f):
        for i, o in enumerate(L):
            u = f-T[i]; t = c01(u/7); b = .32*abs(math.sin(min(max(u-7, 0)/5, 1)*pi)); o.location = (Pp[i, 0]*lerp(.75, 1, t)+.10*eo(c01((u-7)/6))*math.cos(yaw[i]), Pp[i, 1]*lerp(.75, 1, t), lay[i]+7.5*(1-t**1.7)+b); o.rotation_euler = (pi/2+tl[i]+(1-t)*2.6*(-1)**i+b*.8, (1-t)*1.4, yaw[i]+(1-t)*1.2); o.scale = (1 if u > 0 else 1e-4,)*3
        for i, o in enumerate(sl): o.location = (S[i, 0], S[i, 1], max(.012, .09*(st[i]-f)+.02)); 
        d = lerp(7.6, 5.8, eo(f/12, 2)); cam((0, -1.0-whip_in(f, 2, 4), d), (whip_out(f, 3, 12, 3), .1, 0), 34, lerp(-.55, .15, eo(f/12, 2)), d-.4)
    dof(1.0); return up
def s4f():
    world((.60, .03, .05), (.05, .003, .018), hdri='studio_small_09', hk=.25); studio((0, 0, 0), 1.3, (1, .6, .25)); root = A(F.empty('r')); b, P = F.burger(0, root); b.location = (0, 0, -1.15); bpy.context.view_layer.update(); rs = np.random.RandomState(44); Q = []; C = []
    for o in group(b):
        if o.type != 'MESH' or o.name.startswith('sesame'): continue
        k = min(520, len(o.data.vertices)); ix = rs.choice(len(o.data.vertices), 900 if 'bun' in o.name else k); co = np.array([o.matrix_world @ o.data.vertices[i].co for i in ix]); cc = np.array([o.data.color_attributes['Col'].data[i].color[:3] for i in ix]); m = np.hypot(co[:, 0], co[:, 1]) > .55; Q.append(co[m]); C.append(cc[m])
    Q = np.vstack(Q); C = np.vstack(C); n = len(Q); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1); ico = bpy.context.object; iv = np.array([v.co for v in ico.data.vertices]); fi = np.array([p.vertices for p in ico.data.polygons]); bpy.data.objects.remove(ico); G = []; mt = F.food('part', .35, 0, coat=.4)
    for g in range(4):
        ix = np.arange(g, n, 4); s = rs.uniform(.018, .042, len(ix))[:, None, None]; V = lambda pos: (iv[None]*s+pos[:, None]).reshape(-1, 3).astype(np.float32); dirn = Q[ix]/np.linalg.norm(Q[ix], axis=1)[:, None]; far = Q[ix]*.6+dirn*rs.uniform(2.2, 6.5, (len(ix), 1))+rs.normal(0, .5, (len(ix), 3))
        o = F.mesh_obj('pt', V(Q[ix]), (fi[None]+np.arange(len(ix))[:, None, None]*len(iv)).reshape(-1, 3), np.repeat(C[ix]*1.15, len(iv), 0), mt); o.shape_key_add(name='b'); k = o.shape_key_add(name='far'); k.data.foreach_set('co', V(far).ravel()); animprop(k, 'value'); o.parent = root; A(o); G.append((o, k))
    A(b)
    def up(f):
        for g, (o, k) in enumerate(G): k.value = 1-eio(seg(f, -3+g*1.1, 9+g*1.1)); o.rotation_euler = (0, 0, 1.5*k.value*(1 if g % 2 else -1)); o.scale = (1 if f < 13 else 1e-4,)*3
        t = seg(f, 7.5, 12.5); b.scale = (max(1e-4, .985*back(t, 1.2)) if t > 0 else 1e-4,)*3; b.location = (0, 0, -1.15*b.scale[0]); root.rotation_euler = (.12, .10, lerp(-.8, .5, f/18))
        d = lerp(7.8, 5.9, eo(f/18, 2))-whip_out(f, 2.6, 18, 4); cam((lerp(-1.3, .4, f/18), -d, .55), (0, 0, 0), 34, lerp(.18, -.05, f/18), d, shake(f, 12, .10))
    dof(1.2); return up
def s4g():
    world(COL['chile'], (.35, .006, .01), amb=(1, .75, .5), k=.6); area((-5, -7, 6), (0, 0, 0), 4, 850); area((6, -4, -2), (0, 0, 0), 3, 500, (1, .6, .3)); ms = [F.plain('ga', COL['mango'], .25, coat=.6), F.plain('gb', COL['white'], .25, coat=.6), F.plain('gc', COL['plum'], .25, coat=.6)]; T = []; a, t_ = B.mark_polys(); from shapely.geometry import Point
    hh = Point(0, 0).buffer(.95, 48).intersection(Point(0, 1).buffer(1.0, 4)); shapes = [a, B.tilde(1.7, .36, .22), B.ring(.95, .45, False), hh]
    if B.MCD: shapes = [a, B.ring(.95, .45, False), a, hh]
    for i in range(-4, 5):
        for j in range(-2, 3):
            if j == 0: continue
            k = (i*3+j*5) % 4; o = A(B.poly_obj('g', shapes[k], ms[(i+2*j) % 3], .14, .03)); T.append((o, i, j))
    r, L = txt('THE FEELING.', COL['white'], 7.5, 'fat', extrude=.16); r.location = (0, -1.0, 0); A(r)
    def up(f):
        for o, i, j in T: d = math.hypot(i, j*1.2); t = back(eo(seg(f, d*.55-1, d*.55+5), 2), 1.5); o.location = (i*2.15+(.25*f*(1 if j % 2 else -1))*.35, 1.2, j*2.0+(.35 if j > 0 else -.35)); o.rotation_euler = (pi/2, (1-t)*2.5+(.13*f)*(1 if (i+j) % 2 else -1), 0); s = max(1e-4, t*.92); o.scale = (s,)*3
        r.scale = (r['s']*(1+.12*pulse(f, 0, 3)+.004*f),)*3; cam((0, -10.2+.12*f+whip_out(f, 7, 18, 4), .0), (0, 0, 0), 33, lerp(.16, -.07, eo(f/18, 2)))
    return up

# ================================================================ ESCENA 5  (1 m = 20 unidades)
def box(size, loc, mat, bev=.4, rot=0, seg_=4):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.scale = size; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.rotation_euler[2] = rot
    if bev: b = o.modifiers.new('b', 'BEVEL'); b.width = min(bev, min(size)*.48); b.segments = seg_; bpy.ops.object.shade_smooth()
    o.data.materials.append(mat); return o
def texmat(name, tex, scale, rough=1., tint=(1, 1, 1), coat=0.):
    m, nt, b = F.nodes(name); N = nt.nodes; L = nt.links; tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale,)*3; L.new(tc.outputs['Object'], mp.inputs[0]); im = {}
    for k, cs in (('Diffuse', 'sRGB'), ('Rough', 'Non-Color'), ('nor_gl', 'Non-Color')):
        t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.abspath(f'{ASSETS}/tex/{tex}_{k}.jpg')); t.image.colorspace_settings.name = cs; t.projection = 'BOX'; t.projection_blend = .1; L.new(mp.outputs[0], t.inputs[0]); im[k] = t
    mx = N.new('ShaderNodeVectorMath'); mx.operation = 'MULTIPLY'; mx.inputs[1].default_value = tint; L.new(im['Diffuse'].outputs[0], mx.inputs[0]); L.new(mx.outputs[0], b.inputs['Base Color']); mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = rough; L.new(im['Rough'].outputs[0], mu.inputs[0]); L.new(mu.outputs[0], b.inputs['Roughness']); nm = N.new('ShaderNodeNormalMap'); nm.inputs[0].default_value = .6; L.new(im['nor_gl'].outputs[0], nm.inputs[1]); L.new(nm.outputs[0], b.inputs['Normal']); F.setp(b, Coat_Weight=coat, Coat_Roughness=.12); return m
def load_model(name):
    p = os.path.abspath(f'{ASSETS}/models/{name}/{name}.blend')
    with bpy.data.libraries.load(p, link=False) as (a, b): b.objects = a.objects
    L = [o for o in b.objects if o and o.type == 'MESH']
    for o in L: bpy.context.scene.collection.objects.link(o)
    for im in bpy.data.images:
        if im.filepath.startswith('//'): im.filepath = os.path.join(os.path.dirname(p), im.filepath[2:])
    return L
def s5():
    world((.02, .006, .01), (.01, .002, .006), amb=(1, .66, .42), k=.30); S = 20.; wood = texmat('wood', 'wood_table_001', .045, .75, (1.15, .92, .75), .25); floor = texmat('floor', 'terrazzo_tiles', .022, .55, (1., .86, .72), .35); lea = F.plain('leather', (.50, .016, .014), .34, coat=.25, bump=.25, bfreq=1.2); pl = F.plain('plumw', (.12, .018, .045), .6); cr = F.plain('creamw', COL['cream'], .55); mt = F.plain('brass', (.85, .48, .16), .22, metal=1); slat = F.plain('slat', (.40, .17, .055), .42, coat=.15); bulb = F.plain('bulb', (1, .66, .30), emit=4); strip = F.plain('strip', (1, .60, .22), emit=9)
    # arquitectura
    box((9*S, 19*S, 1), (0, 8*S, -.5), floor, 0); box((9*S, 19*S, 1), (0, 8*S, 3.3*S), pl, 0); box((1, 19*S, 4*S), (-4*S, 8*S, 1.5*S), cr, 0); box((1, 19*S, 4*S), (4*S, 8*S, 1.5*S), pl, 0); box((9*S, 1, 4*S), (0, 15.2*S, 1.5*S), pl, 0)
    for i in range(46): box((.05*S, .07*S, 3.3*S), (3.93*S, (-.5+i*.34)*S, 1.65*S), slat, .1)
    for i in range(15): box((.09*S, .06*S, 1.05*S), (-4.0*S+i*.57*S, 15.12*S, .52*S), slat, .1)
    for x in (-2.35, 2.35): box((.05*S, 17*S, .03*S), (x*S, 8*S, 3.24*S), strip, 0)
    arch = [A(B.poly_obj('wr', B.arches() if B.MCD else B.ring(1, .72, i % 2 == 0), F.plain(f'wr{i}', (COL['mango'], COL['mango' if B.MCD else 'chile'], COL['mango' if B.MCD else 'cream'])[i % 3], .4), .02, .008)) for i in range(5)]
    for i, o in enumerate(arch): o.rotation_euler = (pi/2, 0, pi/2); o.location = (-3.93*S, (2.2+i*2.7)*S, 1.95*S); o.scale = (.72*S,)*3
    # mesas y bancas
    V = fry_set(6); nug = [hide(F.nugget(i)) for i in range(3)]; bg, P = F.burger(0); fb = B.fries_box(); fi = B.fries_in_box(fb, V, 38); dk = B.drink(.84, drops=420, ice=6)['root']; bagg = B.bag(); ct = B.carton(); props = {'burger': bg, 'fries': fb, 'drink': dk, 'bag': bagg, 'carton': ct}
    def clone(o):
        mp = {}
        for q in group(o): n = q.copy(); bpy.context.scene.collection.objects.link(n); mp[q] = n
        for q, n in mp.items():
            if q.parent in mp: n.parent = mp[q.parent]; n.matrix_parent_inverse = q.matrix_parent_inverse
        return mp[o]
    TB = [(1.75, 1.0), (1.75, 4.0), (1.75, 7.0), (1.75, 10.0), (-1.95, 2.6), (-1.95, 5.6), (-1.95, 8.6), (-1.95, 11.6)]; H = .74*S; items = []
    for i, (x, y) in enumerate(TB):
        box((1.25*S, .82*S, .05*S), (x*S, y*S, H-.025*S), wood, .35); box((.09*S, .09*S, .70*S), (x*S, y*S, .35*S), mt, .2); box((.5*S, .5*S, .03*S), (x*S, y*S, .015*S), mt, .2)
        for d in (-1, 1): box((1.45*S, .46*S, .46*S), (x*S, (y+d*.86)*S, .23*S), lea, 2.2, seg_=6); box((1.45*S, .16*S, 1.02*S), (x*S, (y+d*1.10)*S, .53*S), lea, 1.5, seg_=6)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.15*S, segments=40, ring_count=20, location=(x*S, y*S, 1.92*S)); bpy.context.object.data.materials.append(bulb); bpy.ops.object.shade_smooth(); bpy.context.object.visible_shadow = False; box((.012*S, .012*S, 1.3*S), (x*S, y*S, 2.65*S), mt, 0); area((x*S, y*S, 1.74*S), (x*S, y*S, 0), .34*S, 5200, (1, .74, .44))
    box((.86*S, 9.6*S, .06*S), (0, 4.3*S, H-.03*S), wood, .5)
    for y in (0, 2.9, 5.8, 8.7): box((.10*S, .10*S, .7*S), (0, y*S, .35*S), mt, .2)
    for y in (1.2, 4., 6.8): area((0, y*S, 2.5*S), (0, y*S, 0), 1.0*S, 21000, (1, .80, .55)); 
    area((-2.5*S, 11*S, 2.8*S), (0, 14.5*S, 1.0*S), 1.5*S, 26000, (1, .75, .5)); area((0, -1.6*S, 1.9*S), (0, 3*S, H), 1.4*S, 9000, (1, .9, .8))
    def put(kind, t, dx, dy, s, rz, at, first=[set()]):
        o = props[kind] if kind not in first[0] else clone(props[kind]); first[0].add(kind); x, y = TB[t]; o.location = ((x+dx)*S, (y+dy)*S, H); o.scale = (s,)*3; A(o); items.append((o, Vector(o.location), s, rz, at, kind))
    first = put.__defaults__[0][0]; first.clear()
    TB += [(0, 0)]
    for k, x, y, sc, rz, at in [('burger', .20, .52, 1.75, .3, 4), ('drink', -.24, .86, 1.65, 0, 8), ('fries', .24, 1.62, 1.75, -.25, 12), ('burger', -.22, 2.25, 1.75, 1.2, 17), ('bag', .25, 2.95, 1.7, -.25, 22), ('fries', -.24, 3.7, 1.75, .3, 27), ('drink', .22, 4.4, 1.65, 0, 32), ('carton', -.21, 5.2, 1.5, .4, 37), ('burger', .20, 6.1, 1.75, 2., 42), ('fries', -.20, 7.1, 1.75, .2, 47), ('drink', .22, 7.9, 1.65, 0, 52)]: put(k, 8, x, y, sc, rz, at)
    put('bag', 0, -.2, .1, 1.5, -.7, -20); put('burger', 1, -.2, -.1, 1.5, 0, -20); put('drink', 4, .25, 0, 1.5, 0, -20); put('fries', 5, .3, 0, 1.5, .5, -20)
    for i, o in enumerate(load_model('bar_chair_round_01')): 
        for k, (x, y) in enumerate([(-1.0, 13.4), (0, 13.4), (1.0, 13.4)]): q = o if k == 0 else inst(o); q.location = (x*S, y*S, 0); q.scale = (S,)*3
    box((4.2*S, .55*S, 1.02*S), (0, 14.3*S, .51*S), lea, 1.2); box((4.4*S, .75*S, .06*S), (0, 14.25*S, 1.05*S), wood, .4)
    neA = F.plain('neonA', (1., .40, .03), emit=5.5); neB = F.plain('neonB', (1., .80, .55), emit=4.5); r1, l1, w1 = B.letters('GOOD TIMES', neB, 'wide', .50*S, .02*S, .012*S); r2, l2, w2 = B.letters('START HERE.', neA, 'wide', .50*S, .02*S, .012*S); r1.location = (0, 15.05*S, 2.42*S); r2.location = (0, 15.05*S, 1.70*S)
    for r, w in ((r1, w1), (r2, w2)): r.scale = (5.7*S/w,)*3
    nb = [next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Emission Strength'] for m in (neB, neA)]; [animprop(x, 'default_value') for x in nb]; ln = area((0, 14.6*S, 2.1*S), (0, 10*S, 1*S), 5*S, 0, (1, .5, .2)); animprop(ln.data, 'energy')
    fl = [A(inst(V[i % 6])) for i in range(26)]; rs = np.random.RandomState(3); FP = np.c_[rs.uniform(-.9, .9, 26)*S, rs.uniform(3, 12, 26)*S, rs.uniform(1.3, 2.3, 26)*S]; FR = rs.uniform(-3, 3, (26, 3))
    path = [(0, (-.10, -.42, .90), (.10, .9, .83)), (10, (-.10, .10, .90), (.04, 1.6, .84)), (20, (.02, 1.25, .92), (.02, 3.0, .86)), (31, (.02, 2.70, .95), (0, 5.0, .92)), (43, (0, 4.6, 1.04), (0, 9, 1.18)), (56, (0, 7.2, 1.28), (0, 14, 1.75)), (72, (0, 9.0, 1.55), (0, 15, 2.0)), (96, (0, 9.7, 1.72), (0, 15, 2.05))]
    from scipy.interpolate import PchipInterpolator; tt = [p[0] for p in path]; pc = PchipInterpolator(tt, np.array([p[1] for p in path])); pt = PchipInterpolator(tt, np.array([p[2] for p in path]))
    def up(f):
        for o, h, s, rz, at, kd in items:
            t = seg(f, at-7, at); q = .16*pulse(f, at, 3)*math.cos((f-at)*1.1) if f >= at else 0; o.location = h+Vector((0, 0, 15*(1-ei(t, 1.7)))); o.rotation_euler = (0, 0, rz+(1-t)*2.5+.006*f); sq = 1-q; o.scale = (s*(2-sq), s*(2-sq), s*sq)
        for i, o in enumerate(fl): o.location = FP[i]+np.array([0, -.10*f, .5*math.sin(f*.07+i)]); o.rotation_euler = FR[i]+np.array([.03, .02, .04])*f; o.scale = (1.35,)*3
        fk = lambda a: (0 if f < a else (1. if f > a+7 else (1 if int(f-a) % 3 else .12))); nb[0].default_value = .04+1.5*fk(46)*(1+.35*pulse(f, 48, 4)+.4*pulse(f, 72, 4)); nb[1].default_value = .04+2.1*fk(58)*(1+.35*pulse(f, 60, 4)+.4*pulse(f, 72, 4)); ln.data.energy = 26000*(fk(46)+fk(58))
        for i, o in enumerate(arch): o.rotation_euler = (pi/2, 0 if B.MCD else .02*f, pi/2)
        g = min(96, max(0, f)); l = pc(g)*S; t = pt(g)*S; cam((l[0]-whip_in(f, 14, 6), l[1], l[2]), (t[0]-whip_in(f, 40, 6), t[1]+.01, t[2]), lerp(27, 30, seg(f, 40, 96)), .10*math.sin(f*.07)*(1-seg(f, 50, 80)), None if f > 45 else lerp(1.0*S, 1.7*S, seg(f, 0, 40)))
    dof(.55); return up

# ================================================================ ESCENA 6
def s6a():
    redworld(); studio((0, 0, 0), 1.7); area((0, -7, 5), (0, 0, 0), 5, 300); root = A(F.empty('h')); b, P = F.burger(0, root); b.location = (0, 0, -1.15); V = fry_set(); nug = [hide(F.nugget(i)) for i in range(4)]; big = A(B.poly_obj('bigr', B.ring(1, .72, False), F.plain('bigr', (.62, .018, .016), .5), .03, .01)); big.cycles.use_motion_blur = False; IT = []
    fb = B.fries_box(); B.fries_in_box(fb, V, 40); dk = B.drink(.84, drops=420, ice=6)['root']; bg = B.bag(); ct = B.carton(); b2, _ = F.burger(6)
    for o, a, r, z, h, s in ((fb, 0, 3.3, .1, .95, 1.05), (dk, 1.26, 3.3, .2, .9, 1.1), (bg, 2.52, 3.6, .0, 1.05, 1.), (ct, 3.77, 3.3, -.3, .5, .85), (b2, 5.03, 3.4, .3, 1.15, .72)): e = A(F.empty('e')); o.parent = e; o.location = (0, 0, -h); IT.append((e, a, r, z, s, 0))
    rs = np.random.RandomState(17)
    for i in range(8): o = A(inst(nug[i % 4])); IT.append((o, i*.785+.35, 2.5+.35*(i % 2), 1.55*(-1)**i, .8, 1))
    for i in range(30): o = A(inst(V[i % 8])); IT.append((o, rs.uniform(0, 6.3), rs.uniform(2.2, 4.6), rs.uniform(-2.2, 2.3), .85, 1))
    R0 = rs.uniform(-3, 3, (len(IT), 3)); cr = bits(90, 'crumb', 9, (.012, .04), (.78, .38, .09)); C = rs.uniform(-4, 4, (90, 3))
    def up(f):
        k = back(eo(seg(f, 0, 11), 2), 1.3); out = ei(seg(f, 62, 72), 2)
        for i, (o, a, r, z, s, tumble) in enumerate(IT):
            q = a+.022*f; R = r*lerp(.2, 1, k)*(1+1.15*eio(seg(f, 44, 60))+out*1.6); o.location = (R*math.cos(q), R*math.sin(q), z+.12*math.sin(f*.09+i)); o.scale = (max(1e-4, s*min(1, max(0, k))*(1-out*.4)),)*3; o.rotation_euler = tuple(R0[i]+np.array([.04, .03, .05])*f) if tumble else (.22*math.sin(i*2+f*.06), .22*math.cos(i*1.7+f*.05), q+pi/2+.3*math.sin(f*.05+i))
        for i, o in enumerate(cr): o.location = C[i]*lerp(.3, 1, k)
        root.rotation_euler = (.07*math.sin(f*.08), .07*math.cos(f*.08), .012*f); root.location = (0, 0, .06*math.sin(f*.1)); th = -pi/2-2*pi*eio(seg(f, -7, 50))+.1; el = .20+.16*math.sin(pi*seg(f, 0, 48)); d = lerp(6, 9.4, eo(seg(f, 0, 12)))-5.7*eio(seg(f, 46, 66))-.9*ei(seg(f, 65, 72), 2); loc = Vector((d*math.cos(th)*math.cos(el), d*math.sin(th)*math.cos(el), d*math.sin(el)))
        u = -loc.normalized(); big.location = u*8.; big.scale = (5.6,)*3; big.rotation_euler = face(u, big.rotation_euler); cam(loc, (0, 0, .05*seg(f, 46, 66)), lerp(33, 42, eio(seg(f, 46, 68))), .16*math.sin(pi*seg(f, 0, 48)), max(.5, d-lerp(0, 1.05, seg(f, 46, 60))))
    dof(1.2); return up
def s6b():
    world((.80, .030, .020), (.42, .008, .012), amb=(1, .8, .6), k=.55, rad=.9); g = F.plain('mango', COL['mango'], .24, coat=.8, emit=.04); area((-6, -7, 6), (0, 0, 0), 4, 700); area((6, -5, 3), (0, 0, 0), 2.5, 240, (1, .8, .6)); area((0, 3, 5), (0, 0, 0), 4, 420, (1, .6, .3)); r, ring, til = B.mark(g, extrude=.14); A(r, til); r1, l1 = txt(B.SLOGAN, COL['white'], 7.0 if B.MCD else 8.0, 'wide', extrude=.12); r1.location = (0, 0, -.62); r2, l2 = txt(B.WORDMARK, COL['mango'], 2.9, 'wide', extrude=.12); r2.location = (0, 0, -1.60 if B.MCD else -1.72)
    rs = np.random.RandomState(2); cr = bits(120, 'conf', 2, (.02, .055), COL['mango']); D = sph(rs, 120); D[:, 1] = -abs(D[:, 1])*.6; sp = rs.uniform(2, 8, 120)
    for i in range(0, 0): pass
    def up(f):
        k = back(eo(seg(f, -2, 8), 2), 1.7); m = eio(seg(f, 8, 15)); s = lerp(2.05, 1.05 if B.MCD else 1.12, m)*max(k, 1e-3); r.scale = (s,)*3; r.location = (0, 0, lerp(0, 1.24 if B.MCD else 1.02, m)); r.rotation_euler = (0, 0, 2.4*(1-eo(seg(f, -2, 12), 3))); w = .22*pulse(f, 24, 4)*math.sin((f-24)*.9)+.16*pulse(f, 36, 5)*math.sin((f-36)*.9); til.rotation_euler = (pi/2, w, 0)
        pop(l1, f, 12, .55, 7); pop(l2, f, 24, .8, 7)
        for i, o in enumerate(cr): u = 1-math.exp(-max(0, f+1)/6); o.location = D[i]*sp[i]*u+np.array([0, 0, -.0022*f*f]); o.scale = (o['s']*(1-seg(f, 14, 26))+1e-5,)*3; o.rotation_euler = (i+f*.2, f*.15, 0)
        cam((lerp(.5, 0, eo(seg(f, 0, 30), 2)), -10.2-.9*(1-eo(seg(f, 0, 14)))+.012*f, .30), (0, 0, -.03), 37, 0, None, shake(f, 0, .14))
    return up

def build(name):
    """Construye el plano y hornea la animacion en fotogramas clave (Cycles los usa para el motion blur)."""
    reset(); up = globals()[name](); f0, n = SHOTS[name]; sc = bpy.context.scene; hidden = {}
    for f in range(-1, n+2):
        up(float(f)); fr = f0+f+1
        for o in X.anim:
            for p in ('location', 'rotation_euler', 'scale'): o.keyframe_insert(p, frame=fr)
        for i, p in X.props: i.keyframe_insert(p, frame=fr)
    return f0, n

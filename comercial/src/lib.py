"""Shared toolkit: models, PBR materials, lights and helpers. Scene unit = 1 dm (10 cm)."""
import bpy, math, os, json
import numpy as np
from mathutils import Vector, Matrix, Euler, noise
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = ROOT + '/assets'
WORK = os.environ.get('LUMBRA_WORK', '/tmp/lumbra')
ORANGE, INK, CREAM, SUN = (1.0, .10, .004), (.0035, .005, .03), (1.0, .88, .72), (1.0, .50, .015)
TAU = 2 * math.pi

# ---------- scene ----------
def reset(w=1280, h=720, spp=48):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'; c = s.cycles
    c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .02
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    c.max_bounces = 14; c.transmission_bounces = 14; c.glossy_bounces = 5; c.diffuse_bounces = 2
    c.volume_bounces = 0; c.transparent_max_bounces = 16
    c.sample_clamp_indirect = 6; c.sample_clamp_direct = 0; c.blur_glossy = .4
    c.caustics_reflective = False; c.caustics_refractive = False
    s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y = w, h; s.render.fps = 24
    s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_depth = '16'
    s.render.image_settings.exr_codec = 'DWAA'
    s.render.use_motion_blur = True; s.render.motion_blur_shutter = .5
    s.view_settings.view_transform = 'Raw'
    w_ = bpy.data.worlds.new('w'); s.world = w_
    return s

def link(o):
    bpy.context.scene.collection.objects.link(o); return o
def empty(name, loc=(0, 0, 0)):
    o = link(bpy.data.objects.new(name, None)); o.location = loc; return o
def mesh(name, V, F, mat=None, smooth=True, uv=None):
    me = bpy.data.meshes.new(name); V = np.asarray(V, dtype=np.float32)
    if isinstance(F, np.ndarray):
        k = F.shape[1]; me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel())
        me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel().astype(np.int32))
        me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, k, dtype=np.int32))
        me.update(calc_edges=True)
    else: me.from_pydata(V.tolist(), [], F); me.update()
    if uv is not None:
        l = me.uv_layers.new(name='UV'); l.uv.foreach_set('vector', np.asarray(uv, np.float32).ravel())
    if smooth: me.shade_smooth()
    if mat: me.materials.append(mat)
    return link(bpy.data.objects.new(name, me))

def key(o, path, frames, vals, interp='BEZIER', index=-1):
    for f, v in zip(frames, vals):
        setattr_path(o, path, v, index); o.keyframe_insert(path, frame=f, index=index)
    for fc in fcurves(o):
        if path.endswith(fc.data_path) or fc.data_path == path:
            for k in fc.keyframe_points: k.interpolation = interp
def setattr_path(o, path, v, index=-1):
    if '[' in path or '.' in path:
        base, _, last = path.rpartition('.'); t = o.path_resolve(base) if base else o
    else: t, last = o, path
    if index >= 0: getattr(t, last)[index] = v
    else: setattr(t, last, v)
def fcurves(o):
    a = o.animation_data and o.animation_data.action
    if not a: return []
    if hasattr(a, 'fcurves'): return list(a.fcurves)
    out = []
    for lay in a.layers:
        for st in lay.strips:
            for cb in st.channelbags: out += list(cb.fcurves)
    return out
def per_frame(o, f0, f1, fn):
    """Bake fn(frame)->dict(location, rotation_euler, scale...) with linear keys."""
    for f in range(f0 - 1, f1 + 2):
        for k, v in fn(f).items(): setattr_path(o, k, v); o.keyframe_insert(k, frame=f)
    for fc in fcurves(o):
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'

def ease(x, p=3):  # smooth in-out
    x = min(max(x, 0), 1); return x**p / (x**p + (1 - x)**p) if 0 < x < 1 else x
def out(x, p=3): return 1 - (1 - min(max(x, 0), 1))**p
def inn(x, p=3): return min(max(x, 0), 1)**p
def lerp(a, b, t): return a + (b - a) * t

# ---------- nodes / materials ----------
class NT:
    def __init__(s, tree): s.t = tree; s.n = tree.nodes; s.n.clear()
    def __call__(s, typ, ins=None, **props):
        n = s.n.new(typ)
        for k, v in props.items(): setattr(n, k, v)
        for k, v in (ins or {}).items():
            sock = n.inputs[k]
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
            elif isinstance(v, bpy.types.Node): s.t.links.new(v.outputs[0], sock)
            else: sock.default_value = v if not (isinstance(v, tuple) and len(v) == 3 and sock.type == 'RGBA') else (*v, 1)
        return n
def new_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; return m, NT(m.node_tree)
def principled(name, color, rough=.4, metal=0, **kw):
    m, N = new_mat(name)
    ins = {'Base Color': color, 'Roughness': rough, 'Metallic': metal}; ins.update(kw)
    b = N('ShaderNodeBsdfPrincipled', ins); N('ShaderNodeOutputMaterial', {'Surface': b}); return m, N, b
def emission(name, color, strength):
    m, N = new_mat(name); e = N('ShaderNodeEmission', {'Color': color, 'Strength': strength})
    N('ShaderNodeOutputMaterial', {'Surface': e}); return m
def shadow_pass(N, shader, tint=(1, 1, 1)):
    """Let light through refractive bodies for shadow rays (cheap stand-in for caustics)."""
    lp = N('ShaderNodeLightPath'); tr = N('ShaderNodeBsdfTransparent', {'Color': tint})
    return N('ShaderNodeMixShader', {0: lp.outputs['Is Shadow Ray'], 1: shader, 2: tr})
def glass(name='glass', color=(1, 1, 1), ior=1.5, rough=0., bump=None, tint=(.95, .97, .96)):
    m, N = new_mat(name); ins = {'Color': color, 'IOR': ior, 'Roughness': rough}
    if bump:
        sc, st = bump; tx = N('ShaderNodeTexCoord')
        nz = N('ShaderNodeTexNoise', {'Vector': tx.outputs['Object'], 'Scale': sc, 'Detail': 3})
        ins['Normal'] = N('ShaderNodeBump', {'Height': nz.outputs[0], 'Strength': st, 'Distance': .02})
    g = N('ShaderNodeBsdfGlass', ins); N('ShaderNodeOutputMaterial', {'Surface': shadow_pass(N, g, tint)}); return m
def cola(name='cola', density=5.0, color=(.93, .30, .035), shadow=(.75, .22, .03), glow=0.):
    """Amber-to-black cola: clear dielectric with coloured absorption."""
    m, N = new_mat(name); g = N('ShaderNodeBsdfGlass', {'Color': (1, 1, 1), 'IOR': 1.34, 'Roughness': 0.})
    v = N('ShaderNodeVolumeAbsorption', {'Color': color, 'Density': density})
    N('ShaderNodeOutputMaterial', {'Surface': shadow_pass(N, g, shadow), 'Volume': v}); return m
def water(name='water'): return glass(name, ior=1.333, tint=(.97, .98, 1))
def ice(name='ice'):
    m, N = new_mat(name); tx = N('ShaderNodeTexCoord'); ob = tx.outputs['Object']
    n1 = N('ShaderNodeTexNoise', {'Vector': ob, 'Scale': 3.2, 'Detail': 5, 'Roughness': .55})
    n2 = N('ShaderNodeTexVoronoi', {'Vector': ob, 'Scale': 7.}, feature='DISTANCE_TO_EDGE')
    r = N('ShaderNodeMapRange', {0: n1.outputs[0], 1: .42, 2: .68, 3: 0., 4: .22})
    b = N('ShaderNodeBump', {'Height': n1.outputs[0], 'Strength': .5, 'Distance': .06})
    g = N('ShaderNodeBsdfGlass', {'Color': (.97, .99, 1), 'IOR': 1.31, 'Roughness': r.outputs[0], 'Normal': b})
    N('ShaderNodeOutputMaterial', {'Surface': shadow_pass(N, g, (.93, .95, .97))}); return m
def img(N, path, uv, interp='Cubic', cs='sRGB'):
    i = bpy.data.images.load(path, check_existing=True); i.colorspace_settings.name = cs
    return N('ShaderNodeTexImage', {'Vector': uv}, image=i, interpolation=interp, extension='EXTEND')

# ---------- surfaces of revolution ----------
def spline(pts, n):
    from scipy.interpolate import PchipInterpolator
    p = np.array(pts, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    t = np.linspace(0, d[-1], n); return np.c_[PchipInterpolator(d, p[:, 0])(t), PchipInterpolator(d, p[:, 1])(t)]
def grid_faces(nz, nt, off=0, flip=False):
    i, j = np.meshgrid(np.arange(nz - 1), np.arange(nt), indexing='ij'); j2 = (j + 1) % nt
    F = np.stack([i * nt + j, i * nt + j2, (i + 1) * nt + j2, (i + 1) * nt + j], -1).reshape(-1, 4) + off
    return F[:, ::-1] if flip else F
def revolve(prof, nt=192, mod=None):
    th = np.linspace(0, TAU, nt, endpoint=False); r, z = prof[:, 0][:, None], prof[:, 1][:, None]
    R = r * np.ones((1, nt)) if mod is None else r * mod(z, th[None])
    return np.stack([R * np.cos(th), R * np.sin(th), z * np.ones((1, nt))], -1).reshape(-1, 3)

# ---------- LUMBRA bottle ----------
BOTTLE_H = 2.36
LAB0, LAB1, LABR = .66, 1.105, .3385
_body = [(.02, .035), (.20, .03), (.265, .0), (.305, .015), (.325, .07), (.33, .20), (.33, .50), (.335, .60), (.343, .625),
         (.336, .648), (.335, .66), (.335, 1.10), (.336, 1.115), (.345, 1.14), (.340, 1.17), (.318, 1.26), (.262, 1.40),
         (.200, 1.54), (.155, 1.68), (.134, 1.82), (.128, 1.98), (.127, 2.10), (.146, 2.13), (.148, 2.17), (.130, 2.20),
         (.130, 2.235), (.140, 2.25), (.142, 2.29), (.130, 2.315), (.110, 2.318), (.095, 2.30)]
def flute(z, th):
    """18 spiral flutes on the foot, 9 long ones fading up the shoulder."""
    a = np.clip((z - .06) / .10, 0, 1) * np.clip((.60 - z) / .10, 0, 1); a = a * a * (3 - 2 * a)
    b = np.clip((z - 1.18) / .12, 0, 1) * np.clip((1.80 - z) / .35, 0, 1); b = b * b * (3 - 2 * b)
    return 1 - .055 * a * np.abs(np.cos(9 * (th + 1.1 * z)))**1.6 - .045 * b * np.abs(np.cos(6 * (th - .8 * z)))**1.6
def outer_r(z, th):
    p = spline(_body, 900); k = p[:, 1].argmin(); p = p[k:]; p = p[:np.argmax(p[:, 1])]
    return np.interp(z, p[:, 1], p[:, 0]) * flute(z, th)
def inner_prof(top=2.30, grow=0.):
    z = np.r_[np.linspace(.085, .16, 12), np.linspace(.17, top, 120)]
    base = np.interp(z, *outer_xy()) - .034 - .012 * np.clip((.6 - z) / .5, 0, 1)
    k = np.clip((z - .085) / .075, 0, 1); base *= np.sqrt(1 - (1 - k)**2) * .999 + .001
    return np.c_[np.maximum(base + grow, .002), z]
def outer_xy():
    p = spline(_body, 900); k = p[:, 1].argmin(); p = p[k:]; p = p[:np.argmax(p[:, 1])]; return p[:, 1], p[:, 0]

def bottle(name='bottle', fill=1.86, cap=True, drops=2600, bubbles=350, seed=1, cola_mat=None, drop_mat=None, nt=288):
    root = empty(name)
    parts = []
    op = spline(_body, 420); V1 = revolve(op, nt, flute); ip = inner_prof()[::-1]; V2 = revolve(ip, nt)
    n1, n2 = len(op), len(ip)
    F = np.vstack([grid_faces(n1, nt), grid_faces(n2, nt, n1 * nt),
                   grid_faces(2, nt, (n1 - 1) * nt)])   # lip: outer end -> inner start (contiguous rows)
    g = mesh(name + '_glass', np.vstack([V1, V2]), F, glass(name + '_gl', color=(.985, 1, .99), ior=1.5)); parts.append(g)
    capF = [list(range(nt))[::-1], list(range((n1 + n2 - 1) * nt, (n1 + n2) * nt))]
    import bmesh; bm = bmesh.new(); bm.from_mesh(g.data); bm.verts.ensure_lookup_table()
    for f in capF: bm.faces.new([bm.verts[i] for i in f]).smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(g.data); bm.free()
    # liquid (overlaps the inner wall so the glass/cola interface refracts correctly)
    lp = inner_prof(fill, .004); rr = lp[-1, 0]
    men = np.array([(rr * q, fill - .018 * (1 - q**6)) for q in (.97, .9, .8, .6, .35, .02)]); lp = np.vstack([lp, men])
    V = revolve(lp, nt); FL = grid_faces(len(lp), nt)
    parts.append(mesh(name + '_liquid', V, FL, cola_mat or cola()))
    lq = parts[-1]; bm = bmesh.new(); bm.from_mesh(lq.data); bm.verts.ensure_lookup_table(); n = len(lp)
    bm.faces.new([bm.verts[i] for i in range(nt)]); bm.faces.new([bm.verts[i] for i in range((n - 1) * nt, n * nt)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(lq.data); bm.free()
    parts.append(label(name)); 
    if cap: parts.append(crown(name))
    if drops: parts.append(condensation(name + '_dew', drops, seed, mat=drop_mat))
    if bubbles: parts.append(bottle_bubbles(name, bubbles, fill, seed))
    for p in parts: p.parent = root
    return root

def label(name):
    nt, nz = 256, 24; th = np.linspace(0, TAU, nt + 1); z = np.linspace(LAB0, LAB1, nz)
    V = np.array([(LABR * math.cos(t), LABR * math.sin(t), zz) for zz in z for t in th])
    F, uv = [], []
    for i in range(nz - 1):
        for j in range(nt):
            a = i * (nt + 1) + j; F.append((a, a + 1, a + nt + 2, a + nt + 1))
            u0, u1, v0, v1 = j / nt, (j + 1) / nt, i / (nz - 1), (i + 1) / (nz - 1); uv += [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    m, N = new_mat(name + '_label'); tc = N('ShaderNodeUVMap', uv_map='UV'); t = img(N, ASSETS + '/label.png', tc.outputs[0])
    lum = N('ShaderNodeRGBToBW', {0: t.outputs[0]}); nz_ = N('ShaderNodeTexNoise', {'Scale': 260., 'Detail': 2})
    h = N('ShaderNodeMath', {0: lum, 1: N('ShaderNodeMath', {0: nz_.outputs[0], 1: .10}, operation='MULTIPLY')}, operation='ADD')
    bp = N('ShaderNodeBump', {'Height': h, 'Strength': .35, 'Distance': .004})
    b = N('ShaderNodeBsdfPrincipled', {'Base Color': t.outputs[0], 'Roughness': .34, 'Normal': bp, 'Coat Weight': .55, 'Coat Roughness': .12})
    N('ShaderNodeOutputMaterial', {'Surface': b}); return mesh(name + '_labelm', V, F, m, uv=uv)

def crown(name, z=2.215):
    nt, n = 252, 26; rows = []; th = np.linspace(0, TAU, nt, endpoint=False)
    for i in range(n):
        q = i / (n - 1)
        if q < .55: s = q / .55; r = .170 - .012 * s; zz = z + .085 * s; a = .010 * (1 - s)
        else: s = (q - .55) / .45; r = .158 * math.cos(s * 1.5)**.55; zz = z + .085 + .022 * math.sin(s * 1.57); a = 0
        R = r + a * np.cos(21 * th); rows.append(np.c_[R * np.cos(th), R * np.sin(th), np.full(nt, zz)])
    m, _, _ = principled(name + '_cap', ORANGE, .24, .55, **{'Coat Weight': 1., 'Coat Roughness': .06})
    o = mesh(name + '_capm', np.vstack(rows), grid_faces(n, nt), m)
    md = o.modifiers.new('s', 'SOLIDIFY'); md.thickness = .006; return o

# ---------- droplets ----------
def drop_shape(sub, squash, seed):
    """Half-dome water bead with an irregular contact line."""
    rng = np.random.default_rng(seed); nt, nr = sub; V, F = [(0, 0, squash)], []
    ph = rng.uniform(0, TAU, 3); am = rng.uniform(.0, .10, 3)
    for i in range(1, nr + 1):
        a = i / nr * math.pi * .60
        for j in range(nt):
            t = TAU * j / nt; k = 1 + sum(am[q] * math.cos((q + 2) * t + ph[q]) for q in range(3)) * min(1, a)
            V.append((math.sin(a) * k * math.cos(t), math.sin(a) * k * math.sin(t), squash * (math.cos(a) + .30) / 1.3))
    for j in range(nt): F.append((0, 1 + j, 1 + (j + 1) % nt, 1 + (j + 1) % nt))
    for i in range(nr - 1):
        for j in range(nt):
            a = 1 + i * nt; F.append((a + j, a + nt + j, a + nt + (j + 1) % nt, a + (j + 1) % nt))
    return np.array(V), np.array(F)
def beads(name, P, Nn, R, mat, seed=0, stretch=None):
    """Merge many oriented beads into one mesh (P,N,R arrays)."""
    shapes = [drop_shape((14, 5), s, i) for i, s in enumerate((.55, .62, .70, .5))]
    rng = np.random.default_rng(seed); Vs, Fs, off = [], [], 0
    for i, (p, n, r) in enumerate(zip(P, Nn, R)):
        V, F = shapes[i % 4]; n = n / np.linalg.norm(n); up = np.array([0, 0, 1.]) if abs(n[2]) < .9 else np.array([1., 0, 0])
        x = np.cross(up, n); x /= np.linalg.norm(x); y = np.cross(n, x); st = 1 + (rng.uniform(0, .35) if r > .008 else 0) if stretch is None else stretch
        W = p + r * (V[:, :1] * x + V[:, 1:2] * st * y + V[:, 2:] * n) - n * r * .02
        Vs.append(W); Fs.append(F + off); off += len(V)
    V, F = np.vstack(Vs), np.vstack(Fs); tri = F[:, 2] == F[:, 3]
    faces = [tuple(f[:3]) if t else tuple(f) for f, t in zip(F.tolist(), tri)]
    return mesh(name, V, faces, mat)
def scatter(n, rng, zr, rfun, rmin=.0028, rmax=.019, power=2.6, avoid=None):
    """Dart-throwing with radius-aware rejection; radii follow a power law."""
    u = rng.uniform(0, 1, n * 4); R = np.sort(rmin * (1 - u * (1 - (rmin / rmax)**power))**(-1 / power))[::-1]
    from scipy.spatial import cKDTree
    Z = rng.uniform(*zr, n * 4); T = rng.uniform(0, TAU, n * 4); rr = rfun(Z, T); P = np.c_[rr * np.cos(T), rr * np.sin(T), Z]
    tree = cKDTree(P); keep = np.ones(len(P), bool); cnt = 0; sel = []
    for i in range(len(P)):
        if not keep[i]: continue
        sel.append(i); cnt += 1
        for j in tree.query_ball_point(P[i], R[i] * 2.0): keep[j] = False
        if cnt >= n: break
    s = np.array(sel); e = 1e-3
    dz = (rfun(Z[s] + e, T[s]) - rfun(Z[s] - e, T[s])) / (2 * e); dt = (rfun(Z[s], T[s] + e) - rfun(Z[s], T[s] - e)) / (2 * e) / rr[s]
    c, si = np.cos(T[s]), np.sin(T[s]); N = np.c_[c + dt * si, si - dt * c, -dz]
    return P[s], N, R[s]
def condensation(name, n, seed, mat=None):
    rng = np.random.default_rng(seed)
    f = lambda z, t: np.where((z > LAB0) & (z < LAB1), LABR + .0005, outer_r(z, t))
    P, N, R = scatter(n, rng, (.06, 2.08), f); lab = (P[:, 2] > LAB0 - .01) & (P[:, 2] < LAB1 + .01)
    keep = ~lab | (rng.uniform(size=len(P)) < .42); return beads(name, P[keep], N[keep], R[keep], mat or water(name + '_w'), seed)
def spheres(name, P, R, mat, sub=2):
    """Many spheres merged into a single mesh."""
    import bmesh; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1); v = np.array([x.co[:] for x in bm.verts])
    f = np.array([[q.index for q in x.verts] for x in bm.faces]); bm.free()
    P, R = np.asarray(P), np.asarray(R); V = (P[:, None] + R[:, None, None] * v[None]).reshape(-1, 3)
    F = (f[None] + (np.arange(len(P)) * len(v))[:, None, None]).reshape(-1, 3); return mesh(name, V, F, mat)
def bubble_mat(): return glass('bubble', ior=1 / 1.34, tint=(1, 1, 1))
def bottle_bubbles(name, n, fill, seed):
    rng = np.random.default_rng(seed + 50); z = rng.uniform(.13, fill - .03, n); t = rng.uniform(0, TAU, n)
    ip = inner_prof(); ri = np.interp(z, ip[:, 1], ip[:, 0]); R = rng.uniform(.003, .0075, n) * (.7 + .5 * z / fill)
    r = np.where(rng.uniform(size=n) < .8, ri - R * 1.3, ri * np.sqrt(rng.uniform(size=n)) * .95)
    P = np.c_[r * np.cos(t), r * np.sin(t), z]
    m = 90; t2 = rng.uniform(0, TAU, m); rf = np.interp(fill, ip[:, 1], ip[:, 0]); R2 = rng.uniform(.006, .013, m)
    P = np.vstack([P, np.c_[(rf - R2 * 1.1) * np.cos(t2), (rf - R2 * 1.1) * np.sin(t2), np.full(m, fill - .012)]]); return spheres(name + '_bub', P, np.r_[R, R2], bubble_mat())

# ---------- can ----------
CAN_H, CAN_R = 1.22, .33
_can = [(.05, .05), (.15, .045), (.205, .03), (.225, .0), (.24, .0), (.262, .02), (.30, .06), (.325, .10), (.33, .14), (.33, .60), (.33, 1.03),
        (.327, 1.06), (.305, 1.115), (.277, 1.165), (.272, 1.18), (.280, 1.20)]
def can(name='can', drops=1800, seed=3, open_at=None):
    root = empty(name); nt = 256; p = spline(_can, 260); V = revolve(p, nt); th = np.linspace(0, 1, nt + 1)
    F = grid_faces(len(p), nt); uv = np.empty((len(F), 4, 2), np.float32); i, j = np.meshgrid(np.arange(len(p) - 1), np.arange(nt), indexing='ij')
    zv = np.clip((p[:, 1] - .05) / 1.12, 0, 1)
    for k, (a, b) in enumerate(((0, 0), (0, 1), (1, 1), (1, 0))): uv[:, k, 0] = ((j + b) / nt).ravel(); uv[:, k, 1] = zv[(i + a)].ravel()
    m, N = new_mat(name + '_body'); tc = N('ShaderNodeUVMap', uv_map='UV'); t = img(N, ASSETS + '/can.png', tc.outputs[0])
    sep = N('ShaderNodeSeparateXYZ', {0: tc.outputs[0]}); lum = N('ShaderNodeSeparateColor', {0: t.outputs[0]})
    bare = N('ShaderNodeMath', {0: sep.outputs[1], 1: .985}, operation='GREATER_THAN'); bare0 = N('ShaderNodeMath', {0: sep.outputs[1], 1: .012}, operation='LESS_THAN')
    bm_ = N('ShaderNodeMath', {0: bare, 1: bare0}, operation='MAXIMUM')
    col = N('ShaderNodeMix', {0: bm_, 6: t.outputs[0], 7: (.82, .82, .84, 1)}, data_type='RGBA')
    white = N('ShaderNodeMapRange', {0: lum.outputs[2], 1: .35, 2: .6, 3: .80, 4: .15}); met = N('ShaderNodeMath', {0: white.outputs[0], 1: bm_}, operation='MAXIMUM')
    fl = N('ShaderNodeTexNoise', {'Scale': 420., 'Detail': 1}); bp = N('ShaderNodeBump', {'Height': fl.outputs[0], 'Strength': .05, 'Distance': .002})
    b = N('ShaderNodeBsdfPrincipled', {'Base Color': col.outputs[2], 'Metallic': met, 'Roughness': .27, 'Normal': bp, 'Coat Weight': .6, 'Coat Roughness': .07})
    N('ShaderNodeOutputMaterial', {'Surface': b}); body = mesh(name + '_bodym', V, F, m, uv=uv.reshape(-1, 2))
    alu, _, _ = principled(name + '_alu', (.80, .80, .82), .22, 1.); parts = [body]
    rim = spline([(.279, 1.195), (.288, 1.215), (.283, 1.226), (.272, 1.222), (.262, 1.19), (.256, 1.150), (.248, 1.146), (.240, 1.165), (.236, 1.168)], 60)
    parts.append(mesh(name + '_rim', revolve(rim, nt), grid_faces(60, nt), alu))
    # lid disc with a real mouth
    def oval(cx, cy, a, b, n=48, e=1.): return [(cx + a * math.cos(TAU * i / n), cy + b * math.sin(TAU * i / n)) for i in range(n)]
    def plate(nm, loops, z, thick, mat, bev=.002):
        cu = bpy.data.curves.new(nm, 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = thick / 2; cu.bevel_depth = bev; cu.bevel_resolution = 3
        for lp in loops:
            s = cu.splines.new('POLY'); s.points.add(len(lp) - 1); s.use_cyclic_u = True
            for q, (x, y) in zip(s.points, lp): q.co = (x, y, 0, 1)
        cu.materials.append(mat); o = link(bpy.data.objects.new(nm, cu)); o.location.z = z; return o
    parts.append(plate(name + '_lid', [oval(0, 0, .2385, .2385, 128), oval(0, -.118, .082, .066)], 1.166, .004, alu))
    flap = plate(name + '_flap', [[(x, y + .066) for x, y in oval(0, 0 - .066, .080, .064)]], 0, .003, alu); hinge = empty(name + '_flaph', (0, -.054, 1.166)); flap.location = (0, -.064, 0); flap.parent = hinge
    tab = plate(name + '_tab', [[(.052 * math.copysign(abs(math.cos(a))**.7, math.cos(a)), .055 + .105 * math.copysign(abs(math.sin(a))**.8, math.sin(a))) for a in np.linspace(0, TAU, 64, endpoint=False)],
                                 oval(0, .098, .030, .036, 32)], 0, .010, alu, .005)
    tp = empty(name + '_tabp', (0, 0, 1.180)); tab.parent = tp
    riv = mesh(name + '_riv', revolve(spline([(.026, 1.168), (.024, 1.186), (.016, 1.192), (.001, 1.193)], 14), 32), grid_faces(14, 32), alu)
    parts += [hinge, tp, riv]
    dark = mesh(name + '_in', [(.23 * math.cos(a), .23 * math.sin(a), 1.10) for a in np.linspace(0, TAU, 48, endpoint=False)], [list(range(48))], principled(name + '_dk', (.02, .006, .002), .1)[0]); parts.append(dark)
    if drops:
        rf = lambda z, t: np.interp(z, p[40:, 1], p[40:, 0]); rng = np.random.default_rng(seed)
        P, Nn, R = scatter(drops, rng, (.10, 1.14), rf, .003, .020); parts.append(beads(name + '_dew', P, Nn, R, water(name + '_w'), seed))
    for o in parts: o.parent = root
    if open_at is not None:
        key(tp, 'rotation_euler', (open_at - 5, open_at, open_at + 5, open_at + 14), ((0, 0, 0), (math.radians(28), 0, 0), (math.radians(52), 0, 0), (math.radians(8), 0, 0)))
        key(hinge, 'rotation_euler', (open_at - 1, open_at + 2), ((0, 0, 0), (math.radians(78), 0, 0)))
    return root

# ---------- glass tumbler, ice ----------
TUM_H, TUM_R0, TUM_R1, TUM_T = 1.45, .36, .43, .028
def tumbler(name='tumbler', drops=1400, seed=9):
    ou = [(.002, .0), (.30, .0), (.345, .012), (TUM_R0, .05), (lerp(TUM_R0, TUM_R1, .5), TUM_H * .5), (TUM_R1, TUM_H - .012), (TUM_R1 - .006, TUM_H - .001)]
    inn_ = [(TUM_R1 - TUM_T + .006, TUM_H - .001), (TUM_R1 - TUM_T, TUM_H - .012), (lerp(TUM_R0, TUM_R1, .5) - TUM_T, TUM_H * .5), (TUM_R0 - TUM_T, .16), (.30, .125), (.002, .12)]
    p = np.vstack([spline(ou, 120), spline(inn_, 120)]); o = mesh(name, revolve(p, 224), grid_faces(len(p), 224), glass(name + 'g', ior=1.5))
    root = empty(name + '_root'); o.parent = root
    if drops:
        q = spline(ou, 200)[60:]; P, N, R = scatter(drops, np.random.default_rng(seed), (.08, 1.02), lambda z, t: np.interp(z, q[:, 1], q[:, 0]), .003, .017)
        d = beads(name + '_dew', P, N, R, water(name + '_w'), seed); d.parent = root
    return root
_ice = {}
def ice_mesh(seed, size=.24):
    """Rounded, slightly melted cube with uneven faces."""
    import bmesh; bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=13, use_grid_fill=True)
    rng = np.random.default_rng(seed); off = Vector(rng.uniform(-50, 50, 3)); asp = rng.uniform(.88, 1.1, 3)
    for v in bm.verts:
        c = v.co * 2; q = Vector([math.copysign(abs(a), a) for a in c]); n = (abs(q.x)**7 + abs(q.y)**7 + abs(q.z)**7)**(1 / 7); d = q / n
        d *= 1 + .10 * noise.noise(d * 1.1 + off) + .035 * noise.noise(d * 3.1 + off); v.co = Vector((d.x * asp[0], d.y * asp[1], d.z * asp[2])) * size / 2
    for f in bm.faces: f.smooth = True
    me = bpy.data.meshes.new('ice'); bm.to_mesh(me); bm.free(); return me
def ice_cube(seed, size=.24, mat=None, inclusions=True):
    o = link(bpy.data.objects.new(f'ice{seed}', ice_mesh(seed, size))); o.data.materials.append(mat or ice())
    if inclusions:
        rng = np.random.default_rng(seed + 7); n = 70; P = rng.normal(0, size * .13, (n, 3)); P[:, 2] *= 1.5
        b = spheres(f'iceb{seed}', P, rng.uniform(.0012, .0042, n) * size / .24, glass('icebub', ior=1 / 1.31, tint=(1, 1, 1)), 1); b.parent = o
    return o

# ---------- lights, camera, text ----------
def area(name, loc, target, size, power, color=(1, 1, 1), sy=None, cam=False, spread=180):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = power; l.color = color; l.size = size; l.spread = math.radians(spread)
    if sy: l.shape = 'RECTANGLE'; l.size_y = sy
    o = link(bpy.data.objects.new(name, l)); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = cam; return o
def softbox(name, loc, target, w, h, color, strength, cam=False, edge=.35, frame_keys=None):
    """Emissive card with feathered edges: gives the clean gradients seen in product photography."""
    m, N = new_mat(name); g = N('ShaderNodeTexCoord'); s = N('ShaderNodeSeparateXYZ', {0: g.outputs['UV']}); f = []
    for i in (0, 1):
        a = N('ShaderNodeMath', {0: s.outputs[i], 1: .5}, operation='SUBTRACT'); a = N('ShaderNodeMath', {0: a}, operation='ABSOLUTE')
        f.append(N('ShaderNodeMapRange', {0: a, 1: .5, 2: .5 - edge, 3: 0., 4: 1.}, interpolation_type='SMOOTHSTEP').outputs[0])
    k = N('ShaderNodeMath', {0: f[0], 1: f[1]}, operation='MULTIPLY'); st = N('ShaderNodeMath', {0: k, 1: strength}, operation='MULTIPLY'); st.name = 'gain'
    e = N('ShaderNodeEmission', {'Color': color, 'Strength': st}); lp = N('ShaderNodeLightPath'); tr = N('ShaderNodeBsdfTransparent')
    geo = N('ShaderNodeNewGeometry'); mx = N('ShaderNodeMixShader', {0: geo.outputs['Backfacing'], 1: e, 2: tr}); 
    N('ShaderNodeOutputMaterial', {'Surface': mx}); o = mesh(name, [(-w/2, -h/2, 0), (w/2, -h/2, 0), (w/2, h/2, 0), (-w/2, h/2, 0)], [(0, 1, 2, 3)], m, False, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('Z', 'Y').to_euler(); o.visible_camera = cam; o.visible_shadow = False
    if frame_keys: 
        inp = st.inputs[1]
        for fr, v in frame_keys: inp.default_value = v; inp.keyframe_insert('default_value', frame=fr)
    return o
def world(color=(0, 0, 0), strength=0., hdri=None, rot=0., cam_color=None):
    w = bpy.context.scene.world; w.use_nodes = True; N = NT(w.node_tree)
    if hdri:
        tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping', {'Vector': tc.outputs['Generated'], 'Rotation': (0, 0, rot)})
        e = N('ShaderNodeTexEnvironment', {'Vector': mp}, image=bpy.data.images.load(f'{WORK}/hdri/{hdri}.hdr')); bg = N('ShaderNodeBackground', {'Color': e, 'Strength': strength})
    else: bg = N('ShaderNodeBackground', {'Color': color, 'Strength': strength})
    if cam_color is not None:
        lp = N('ShaderNodeLightPath'); b2 = N('ShaderNodeBackground', {'Color': cam_color, 'Strength': 1.}); bg = N('ShaderNodeMixShader', {0: lp.outputs['Is Camera Ray'], 1: bg, 2: b2})
    N('ShaderNodeOutputWorld', {'Surface': bg})
def camera(lens=50, fstop=2.8, focus=None):
    c = bpy.data.cameras.new('cam'); c.lens = lens; c.sensor_width = 36; c.clip_start = .005; c.clip_end = 500
    o = link(bpy.data.objects.new('cam', c)); bpy.context.scene.camera = o
    if fstop: c.dof.use_dof = True; c.dof.aperture_fstop = fstop * 10; c.dof.aperture_blades = 0   # 1 BU = 1 dm -> scale f-stop
    return o
def look(cam, pos, tgt, roll=0.):
    q = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y'); q = q @ Euler((0, 0, roll)).to_quaternion(); return q
def fly(cam, f0, f1, fn):
    """fn(f) -> dict(pos, tgt, roll, lens, focus, fstop); baked every frame."""
    cam.rotation_mode = 'QUATERNION'; prev = None; d = cam.data
    for f in range(f0 - 1, f1 + 2):
        k = fn(f); cam.location = k['pos']; q = look(cam, k['pos'], k['tgt'], k.get('roll', 0))
        if prev and prev.dot(q) < 0: q.negate()
        cam.rotation_quaternion = q; prev = q; cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f)
        if 'lens' in k: d.lens = k['lens']; d.keyframe_insert('lens', frame=f)
        d.dof.focus_distance = k.get('focus', (Vector(k['pos']) - Vector(k['tgt'])).length); d.dof.keyframe_insert('focus_distance', frame=f)
        if 'fstop' in k: d.dof.aperture_fstop = k['fstop'] * 10; d.dof.keyframe_insert('aperture_fstop', frame=f)
    for o in (cam, d):
        for fc in fcurves(o):
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'
def text(s, size, mat, font='anton', extrude=.04, bevel=.006, track=1.0, align='CENTER'):
    cu = bpy.data.curves.new(s, 'FONT'); cu.body = s; cu.font = bpy.data.fonts.load(f'{ASSETS}/fonts/{font}.ttf', check_existing=True); cu.size = size
    cu.align_x = align; cu.align_y = 'CENTER'; cu.extrude = extrude; cu.bevel_depth = bevel; cu.bevel_resolution = 3; cu.space_character = track; cu.materials.append(mat)
    o = link(bpy.data.objects.new(s, cu)); o.rotation_euler = (math.pi / 2, 0, 0); return o
def hide(o, frames):
    for f, v in frames:
        for q in [o, *o.children_recursive]:
            q.hide_render = v; q.keyframe_insert('hide_render', frame=f)
def logo_mesh(width, extrude, mat_l, mat_d, bevel=.004):
    root = empty('logo'); J = json.load(open(ASSETS + '/logo.json')); s = width / J['w']
    for n, m in (('letters', mat_l), ('dot', mat_d)):
        before = set(bpy.data.objects); bpy.ops.import_curve.svg(filepath=f'{ASSETS}/mark_{n}.svg'); new = [o for o in bpy.data.objects if o not in before]
        for o in new: o.data.materials.clear(); o.data.materials.append(m)
        yield_ = new; 
        for o in new: o['part'] = n; o.parent = root
    return root

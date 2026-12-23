"""Biblioteca LEGO para Blender/Cycles: piezas, material PBR, enjambres instanciados.
Unidades: 1 = paso entre studs (8 mm). Alto de ladrillo 1.2, placa 0.4."""
import bpy, bmesh, math, numpy as np, os
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.environ.get('LEGO_ASSETS', os.path.join(HERE, 'assets'))
PL, BR = 0.4, 1.2
FXD = dict(tyel=(0, .7, 0), lit=(0, .75, 0), litc=(0, .7, 0), litm=(0, .6, 0), lava=(0, .28, 0), lava2=(0, .22, 0), glowb=(0, 1.1, 0), glowr=(0, .9, 0), gloww=(0, 1.1, 0), glowo=(0, .6, 0), chrome=(0, 0, .95), goldm=(0, 0, .9),
           tblue=(.85, 0, 0), tred=(.85, 0, 0), tyellow=(.85, 0, 0), tclear=(.9, 0, 0), torange=(.85, 0, 0), tgreen=(.85, 0, 0))

def srgb(h):
    c = np.array([int(h[i:i+2], 16) for i in (0, 2, 4)]) / 255.
    return tuple(np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4))
C = {k: srgb(v) for k, v in dict(
    red='D0100F', yellow='FFC908', blue='0A52B8', green='1F9A3C', white='F1F2EE', black='101215',
    lgray='A3A9AE', dgray='565C63', orange='F67A10', lime='A2CB1C', azure='2BA6DE', dblue='132C55',
    tan='E0CB95', dtan='9C8457', brown='5A2E17', dgreen='0B4A2B', purple='6A2C91', magenta='C4247F',
    dred='7A0E12', sand='EAD49A', nougat='D68A55', aqua='9BD9D2', gold='D9A02B', lav='A98CD0',
    tblue='3FA9F5', tred='FF2A1A', tyellow='FFE04A', tclear='E8F4FA', torange='FF7A18', tgreen='6BE05A', skin='FFC908', tyel='FFD21A', lit='FFC06A', litc='58D8FF', litm='FF5AC8', lava='FF7400', lava2='FF3A00', glowb='4CC8FF', glowr='FF2010', gloww='FFF4E0', glowo='FF7A20', chrome='C8CCD2', goldm='E0A83A', navy='0A1A3A', glass='17405E').items()}

# ------------------------------------------------------------------ mallas
def _mesh(name, bm, smooth=30):
    me = bpy.data.meshes.new(name); bm.normal_update(); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set('use_smooth', [True]*len(me.polygons))
    try: me.set_sharp_from_angle(angle=math.radians(smooth))
    except Exception: pass
    return me

def _box(bm, x0, x1, y0, y1, z0, z1, bev=.022, seg=2, hollow=False):
    b = bmesh.new(); bmesh.ops.create_cube(b, size=1)
    for v in b.verts:
        v.co = Vector((x0+(v.co.x+.5)*(x1-x0), y0+(v.co.y+.5)*(y1-y0), z0+(v.co.z+.5)*(z1-z0)))
    if bev: bmesh.ops.bevel(b, geom=b.edges[:], offset=bev, segments=seg, profile=.5, affect='EDGES')
    if hollow:
        b.normal_update()
        f = min(b.faces, key=lambda f: f.calc_center_median().z + (0 if f.calc_area() > .3 else 9))
        r = bmesh.ops.inset_region(b, faces=[f], thickness=.17)
        e = bmesh.ops.extrude_face_region(b, geom=[f])
        bmesh.ops.translate(b, verts=[v for v in e['geom'] if isinstance(v, bmesh.types.BMVert)], vec=(0, 0, (z1-z0)-.14))
        bmesh.ops.delete(b, geom=[f], context='FACES')
    _merge(bm, b)

def _merge(bm, b):
    me = bpy.data.meshes.new('tmp'); b.to_mesh(me); b.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)

def _lathe(bm, prof, n=24, cx=0, cy=0, cap=True):
    """prof: [(r,z)...] de abajo a arriba"""
    rings = []
    for r, z in prof:
        if r < 1e-5: rings.append([bm.verts.new((cx, cy, z))])
        else: rings.append([bm.verts.new((cx+r*math.cos(2*math.pi*i/n), cy+r*math.sin(2*math.pi*i/n), z)) for i in range(n)])
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            j = (i+1) % n
            if len(a) == 1 and len(b) == 1: continue
            if len(a) == 1: bm.faces.new((a[0], b[j], b[i]))
            elif len(b) == 1: bm.faces.new((a[i], a[j], b[0]))
            else: bm.faces.new((a[i], a[j], b[j], b[i]))
    if cap and len(rings[-1]) > 1: bm.faces.new(rings[-1])

_txt = {}
def _studtext(n=1):
    """relieve LEGO de cada stud"""
    if 'm' in _txt: return _txt['m']
    from svgelements import SVG, Path
    P = Path([e for e in SVG.parse(os.path.join(ASSETS, 'lego.svg')).elements() if isinstance(e, Path)][4]); sub = list(P.as_subpaths()); k = .47/146
    cu = bpy.data.curves.new('st', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'FRONT'; cu.extrude = .016; cu.bevel_depth = .005; cu.bevel_resolution = 1; cu.offset = -.002
    for i in (5, 6, 7, 8, 9):
        pts = []
        for sg in Path(sub[i]):
            if type(sg).__name__ in ('Move', 'Close'): continue
            for t in (0, .25, .5, .75) if type(sg).__name__ != 'Line' else (0,): q = sg.point(t); pts.append(((float(q.x)-90.1)*k, -(float(q.y)-89)*k, 0, 1))
        S = cu.splines.new('POLY'); S.points.add(len(pts)-1); S.use_cyclic_u = True
        for q, c in zip(S.points, pts): q.co = c
    o = bpy.data.objects.new('st', cu); bpy.context.scene.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o); _txt['m'] = me; return me

_fonts = {}
def font(n):
    if n not in _fonts: _fonts[n] = bpy.data.fonts.load(os.path.join(ASSETS, n+'.ttf'))
    return _fonts[n]

def stud(bm, x, y, z, hi=False, r=.3, h=.2):
    n = 40 if hi else 18
    b = .03
    p = [(r, z-.01), (r, z+h-b), (r-b*.3, z+h-b*.3), (r-b, z+h)]
    _lathe(bm, p, n, x, y)
    if hi:
        t = bmesh.new(); t.from_mesh(_studtext())
        bmesh.ops.translate(t, verts=t.verts[:], vec=(x, y, z+h+.006)); _merge(bm, t)

G = .012  # junta visible entre piezas
def brick(w, l, h, studs=True, hi=False):
    bm = bmesh.new()
    _box(bm, -w/2+G, w/2-G, -l/2+G, l/2-G, 0.004, h, .028 if hi else .035, 3 if hi else 1, hollow=hi)
    if studs:
        for i in range(w):
            for j in range(l): stud(bm, -w/2+.5+i, -l/2+.5+j, h, hi)
    if hi and w > 1 and l > 1:
        for i in range(w-1):
            for j in range(l-1):
                cx, cy = -w/2+1+i, -l/2+1+j
                _lathe(bm, [(.3, h-.1), (.3, .01), (.4, .01), (.4, h-.1)][::1], 32, cx, cy, cap=False)
    return _mesh(f'b{w}x{l}x{h:.1f}', bm)

def prism(pts, w, bev=.03, studs=(), seg=1):
    """perfil (y,z) extruido en x, centrado"""
    bm = bmesh.new()
    a = [bm.verts.new((-w/2+G, y, z)) for y, z in pts]; b = [bm.verts.new((w/2-G, y, z)) for y, z in pts]
    bm.faces.new(a[::-1]); bm.faces.new(b); n = len(pts)
    for i in range(n): bm.faces.new((a[i], a[(i+1) % n], b[(i+1) % n], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bev:
        es = [e for e in bm.edges if e.calc_face_angle(0) > .5]
        bmesh.ops.bevel(bm, geom=es, offset=bev, segments=seg, profile=.5, affect='EDGES')
    for s in studs: stud(bm, *s)
    return _mesh('prism', bm)

def curve_slope(w, l, h, base=.0):
    n = 9; g = G
    top = [(-l/2+g+(l-2*g)*t, base+(h-base)*math.sqrt(max(0, 1-t**2.2))) for t in np.linspace(0, 1, n)]
    pts = [(-l/2+g, 0.004)] + top[:-1] + ([(l/2-g, max(base, .08)), (l/2-g, .004)])
    return prism(pts, w, .02)

def lathe_mesh(prof, n=32):
    bm = bmesh.new(); _lathe(bm, prof, n)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return _mesh('lathe', bm)

def rotate_mesh(me, axis, ang):
    me.transform(Matrix.Rotation(ang, 4, axis)); return me

def tyre(r, w):
    bm = bmesh.new(); b = .12*r
    prof = [(r*.62, -w/2), (r-b, -w/2), (r, -w/2+b), (r, w/2-b), (r-b, w/2), (r*.62, w/2)]
    _lathe(bm, prof, 40, cap=False)
    # dibujo
    for i in range(22):
        a = 2*math.pi*i/22
        c = bmesh.new(); bmesh.ops.create_cube(c, size=1)
        M = Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((r, 0, 0)) @ Matrix.Diagonal((.07*r, .13*r, w*.92, 1)); bmesh.ops.transform(c, matrix=M, verts=c.verts[:]); _merge(bm, c)
    m = _mesh('tyre', bm); return rotate_mesh(m, 'Y', math.pi/2)

def rim(r, w):
    bm = bmesh.new(); rr = r*.64
    _lathe(bm, [(rr*.9, -w/2+.02), (rr, -w/2), (rr, w/2), (rr*.88, w/2), (rr*.84, w/2-.18), (rr*.2, w/2-.22), (rr*.2, w/2-.03), (0, w/2-.03)], 32)
    for i in range(5):
        a = 2*math.pi*i/5; c = bmesh.new(); bmesh.ops.create_cube(c, size=1)
        bmesh.ops.bevel(c, geom=c.edges[:], offset=.1, segments=1, affect='EDGES')
        M = Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((rr*.5, 0, w/2-.1)) @ Matrix.Diagonal((rr*.8, rr*.24, .16, 1))
        bmesh.ops.transform(c, matrix=M, verts=c.verts[:]); _merge(bm, c)
    m = _mesh('rim', bm); return rotate_mesh(m, 'Y', math.pi/2)

def minifig(kind):
    """minifigura en una sola malla con colores por vértice relativos: torso usa color de instancia"""
    raise NotImplementedError

# ------------------------------------------------------------------ catálogo
PART = {}      # nombre -> índice
_coll = None
BRICK_SIZES = [(1, 1), (1, 2), (1, 3), (1, 4), (1, 6), (2, 2), (2, 3), (2, 4), (2, 6), (4, 4), (8, 8)]
def add_part(name, me, mat):
    me.materials.clear(); me.materials.append(mat)
    i = len(PART); o = bpy.data.objects.new(f'P{i:03d}_{name}', me); _coll.objects.link(o); PART[name] = i; return i

def build_parts():
    global _coll
    _coll = bpy.data.collections.new('PARTS')
    m = plastic()
    for w, l in BRICK_SIZES:
        add_part(f'b{w}{l}', brick(w, l, BR), m)
        add_part(f'p{w}{l}', brick(w, l, PL), m)
        add_part(f't{w}{l}', brick(w, l, PL, studs=False), m)
    for w, l in [(1, 1), (1, 2), (2, 2), (2, 3), (2, 4)]:
        add_part(f'hb{w}{l}', brick(w, l, BR, hi=True), m)
        add_part(f'hp{w}{l}', brick(w, l, PL, hi=True), m)
    g = G
    # pendientes: bajan hacia +y
    add_part('cheese', prism([(-.5+g, .004), (.5-g, .004), (.5-g, .09), (-.5+g, .8)], 1), m)
    add_part('cheese2', prism([(-.5+g, .004), (.5-g, .004), (.5-g, .09), (-.5+g, .8)], 2), m)
    add_part('cheeseP', prism([(-.5+g, .004), (.5-g, .004), (.5-g, .06), (-.5+g, .4)], 1, .02), m)
    for w in (1, 2, 4):
        add_part(f's{w}', prism([(-1+g, .004), (1-g, .004), (1-g, .14), (0, BR), (-1+g, BR)], w, .03, [(-w/2+.5+i, -.5, BR) for i in range(w)]), m)
        add_part(f'si{w}', prism([(-1+g, .004), (0, .004), (1-g, BR-.14), (1-g, BR), (-1+g, BR)], w, .03, [(-w/2+.5+i, -.5+j, BR) for i in range(w) for j in (0, 1)]), m)
    for w, l, h in [(1, 2, .8), (2, 2, .8), (1, 3, .8), (2, 3, .8), (2, 4, .8), (1, 4, 1.2), (2, 4, 1.2), (4, 4, 1.2), (2, 2, .4), (4, 2, .8), (4, 3, .8), (4, 1, .4), (2, 1, .4)]:
        add_part(f'c{w}{l}{int(round(h/.4))}', curve_slope(w, l, h, .08), m)
    add_part('r1', lathe_mesh([(0, .004), (.36, .004), (.36, .12), (.47, .13), (.485, .15), (.485, 1.17), (.46, 1.2), (.3, 1.2), (.3, 1.38), (.27, 1.41), (0, 1.41)], 24), m)
    add_part('rp1', lathe_mesh([(0, .004), (.36, .004), (.36, .1), (.485, .11), (.485, .37), (.46, .4), (.3, .4), (.3, .58), (.27, .61), (0, .61)], 24), m)
    add_part('r2', _round2(BR), m); add_part('rp2', _round2(PL), m)
    add_part('r4', _round2(BR, 2), m); add_part('rp4', _round2(PL, 2), m)
    add_part('cone', lathe_mesh([(0, .004), (.36, .004), (.36, .1), (.485, .11), (.48, .2), (.31, 1.18), (.3, 1.2), (.3, 1.38), (.27, 1.41), (0, 1.41)], 24), m)
    add_part('cone2', lathe_mesh([(0, .004), (.96, .004), (.985, .03), (.98, .15), (.5, 2.36), (.48, 2.4), (.3, 2.4), (.3, 2.58), (.27, 2.61), (0, 2.61)], 32), m)
    add_part('cone4', lathe_mesh([(0, .004), (1.96, .004), (1.985, .03), (1.98, .15), (.7, 2.36), (.66, 2.4), (.3, 2.4), (.3, 2.58), (.27, 2.61), (0, 2.61)], 32), m)
    add_part('dish2', lathe_mesh([(0, .1), (.4, .1), (.8, .22), (.98, .36), (.96, .4), (.75, .28), (.35, .2), (.3, .2), (.3, .36), (0, .36)], 32), m)
    add_part('dish4', lathe_mesh([(0, .1), (.6, .1), (1.4, .4), (1.98, .82), (1.95, .87), (1.3, .5), (.5, .22), (.3, .2), (.3, .36), (0, .36)], 40), m)
    add_part('dome2', lathe_mesh([(0, 0), (.98, .004)] + [(.98*math.cos(a), .1+.98*math.sin(a)) for a in np.linspace(0, math.pi/2, 9)[:-1]] + [(0, 1.08)], 32), m)
    add_part('dome4', lathe_mesh([(0, 0), (1.98, .004)] + [(1.98*math.cos(a), .1+1.98*math.sin(a)) for a in np.linspace(0, math.pi/2, 12)[:-1]] + [(0, 2.08)], 40), m)
    add_part('bar', lathe_mesh([(0, 0), (.13, 0), (.15, .02), (.15, 3.98), (.13, 4), (0, 4)], 14), m)
    add_part('spike', lathe_mesh([(0, 0), (.3, 0), (.3, .1), (.18, .14), (.03, 1.6), (0, 1.62)], 16), m)
    add_part('tyre', tyre(1.25, 1.3), rubber()); add_part('rim', rim(1.25, 1.3), m)
    add_part('tyreS', tyre(.85, .9), rubber()); add_part('rimS', rim(.85, .9), m)
    add_part('wind', prism([(-1+g, .004), (1-g, .004), (1-g, .16), (-.35, BR), (-1+g, BR)], 4, .03), m)
    add_part('leaf', _leaf(), m); add_part('palm', _palm(), m); add_part('flame', _flame(), m)
    add_part('arch', _arch(), m)
    add_part('head', lathe_mesh([(0, 0), (.24, 0), (.26, .06), (.36, .1), (.41, .18), (.41, .72), (.36, .82), (.24, .86), (.24, 1.0), (.22, 1.03), (0, 1.03)], 24), m)
    add_part('torso', prism_x([(-.78, 0), (.78, 0), (.56, 1.28), (-.56, 1.28)], .78), m)
    add_part('hips', _hips(), m); add_part('leg', _leg(), m); add_part('arm', _arm(), m)
    add_part('helmet', _helmet(), m); add_part('visor', _visor(), m)
    add_part('face', _face(), m)
    add_part('gem', lathe_mesh([(0, 0), (.3, .35), (.42, .6), (.3, .85), (0, .85)], 8), m)
    return _coll

def prism_x(pts, d):
    """perfil (x,z) extruido en y"""
    m = prism(pts, d, .05, seg=2); return rotate_mesh(m, 'Z', math.pi/2)

def _round2(h, R=1):
    bm = bmesh.new(); r = R-.015
    _lathe(bm, [(0, .004), (r-.03, .004), (r, .03), (r, h-.03), (r-.03, h)], 32 if R == 1 else 44)
    n = 2*R
    for i in range(n):
        for j in range(n):
            x, y = -R+.5+i, -R+.5+j
            if math.hypot(x, y) < R-.25: stud(bm, x, y, h)
    return _mesh('round', bm)
def _leaf():
    bm = bmesh.new()
    for k in range(6):
        a = k*math.pi/3; c = bmesh.new(); bmesh.ops.create_cube(c, size=1)
        bmesh.ops.bevel(c, geom=c.edges[:], offset=.12, segments=1, affect='EDGES')
        M = Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((.62, 0, .16)) @ Matrix.Rotation(.18, 4, 'Y') @ Matrix.Diagonal((.9, .55, .26, 1)); bmesh.ops.transform(c, matrix=M, verts=c.verts[:]); _merge(bm, c)
    stud(bm, 0, 0, .3); _lathe(bm, [(.36, .02), (.36, .3)], 16); return _mesh('leaf', bm)
def _palm():
    bm = bmesh.new(); prev = None
    for i in range(9):
        t = i/8; y = 4.2*t; z = .5*math.sin(t*2.2)*1.5-1.5*t*t+.2; w = .55*math.sin(math.pi*min(1, t*.86+.14))**.7+.02
        ring = [bm.verts.new((-w, y, z-.18)), bm.verts.new((0, y, z)), bm.verts.new((w, y, z-.18)), bm.verts.new((0, y, z-.12))]
        if prev:
            for k in range(4): bm.faces.new((prev[k], prev[(k+1) % 4], ring[(k+1) % 4], ring[k]))
        prev = ring
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return _mesh('palm', bm)
def _flame():
    return lathe_mesh([(0, 0), (.25, .02), (.42, .4), (.38, .8), (.2, 1.3), (.06, 1.8), (0, 1.95)], 14)
def _arch():
    pts = [(-2+G, 0), (-1, 0)] + [(-1*math.cos(a), 1.0*math.sin(a)) for a in np.linspace(0, math.pi, 13)[1:-1]] + [(1, 0), (2-G, 0), (2-G, 1.2), (-2+G, 1.2)]
    return prism(pts, 1, 0, [(0, -1.5+i, 1.2) for i in range(4)])
def _hips():
    bm = bmesh.new(); _box(bm, -.76, .76, -.38, .38, .62, .86, .04, 2); return _mesh('hips', bm)
def _leg():
    bm = bmesh.new(); _box(bm, -.36, .36, -.38, .38, -.66, 0, .04, 2); _box(bm, -.36, .36, -.38, .6, -.86, -.55, .04, 2); return _mesh('leg', bm)
def _arm():
    bm = bmesh.new()
    _lathe(bm, [(0, .18), (.13, .16), (.2, .05), (.2, -.25), (.17, -.75), (.15, -.8), (0, -.8)][::-1], 14)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return _mesh('arm', bm)
def _helmet():
    return lathe_mesh([(.4, .05), (.5, .05), (.56, .2), (.58, .55), (.5, .9), (.3, 1.12), (0, 1.18)], 28)
def _visor():
    bm = bmesh.new(); n = 12
    a = [[bm.verts.new((.6*math.sin(t), .6*math.cos(t), z)) for t in np.linspace(-1.15, 1.15, n)] for z in (.25, .5, .74)]
    for r, s in zip(a, a[1:]):
        for i in range(n-1): bm.faces.new((r[i], r[i+1], s[i+1], s[i]))
    r = bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=.04); return _mesh('visor', bm)
def _face():
    bm = bmesh.new()
    def disc(x, z, rx, rz, n=14):
        c = []
        for i in range(n):
            t = 2*math.pi*i/n; X = x+rx*math.cos(t); Z = z+rz*math.sin(t); c.append(bm.verts.new((X, math.sqrt(max(0, .418**2-X*X)), Z)))
        bm.faces.new(c[::-1])
    disc(-.14, .54, .048, .06); disc(.14, .54, .048, .06)
    n = 12; A = []; B = []
    for i in range(n):
        x = -.17+.34*i/(n-1); z = .3+ (x/.17)**2*.09; w = .028*(1-.5*abs(x/.17))
        y = math.sqrt(.418**2-x*x); A.append(bm.verts.new((x, y, z-w))); B.append(bm.verts.new((x, y, z+w)))
    for i in range(n-1): bm.faces.new((A[i+1], A[i], B[i], B[i+1]))
    return _mesh('face', bm)

# ------------------------------------------------------------------ materiales
_mats = {}
def plastic():
    if 'pl' in _mats: return _mats['pl']
    m = bpy.data.materials.new('Plastico'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N['Principled BSDF']
    a = N.new('ShaderNodeAttribute'); a.attribute_type = 'INSTANCER'; a.attribute_name = 'col'
    f = N.new('ShaderNodeAttribute'); f.attribute_type = 'INSTANCER'; f.attribute_name = 'fx'   # x: transparencia, y: emisión, z: metal
    s = N.new('ShaderNodeSeparateXYZ'); L.new(f.outputs['Vector'], s.inputs[0])
    L.new(a.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .17
    b.inputs['IOR'].default_value = 1.53
    b.inputs['Coat Weight'].default_value = .0
    L.new(s.outputs[0], b.inputs['Transmission Weight']); L.new(s.outputs[2], b.inputs['Metallic'])
    L.new(a.outputs['Color'], b.inputs['Emission Color']); L.new(s.outputs[1], b.inputs['Emission Strength'])
    m.cycles.emission_sampling = 'NONE'; _mats['pl'] = m; return m
def micro(m, bump=.02, scale=9.):
    """micro-ondulación del plástico inyectado + micro-rayas en la rugosidad (primeros planos)"""
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord')
    n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 1; L.new(tc.outputs['Object'], n.inputs['Vector'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .12; bp.inputs['Distance'].default_value = bump
    L.new(n.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 3; n2.inputs['Detail'].default_value = 6; L.new(tc.outputs['Object'], n2.inputs['Vector'])
    r = N.new('ShaderNodeMapRange'); r.inputs[1].default_value = .35; r.inputs[2].default_value = .7; r.inputs[3].default_value = .1; r.inputs[4].default_value = .26
    L.new(n2.outputs[0], r.inputs[0]); L.new(r.outputs[0], b.inputs['Roughness'])
def rubber():
    if 'ru' in _mats: return _mats['ru']
    m = bpy.data.materials.new('Caucho'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (.012, .012, .013, 1); b.inputs['Roughness'].default_value = .55; _mats['ru'] = m; return m
def simple(name, col, rough=.2, metal=0, emit=0, **k):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col[:3], 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*col[:3], 1); b.inputs['Emission Strength'].default_value = emit
    for kk, v in k.items(): b.inputs[kk.replace('_', ' ')].default_value = v
    return m

# ------------------------------------------------------------------ enjambre (geometry nodes)
_ng = None
def _group():
    global _ng
    if _ng: return _ng
    ng = bpy.data.node_groups.new('Swarm', 'GeometryNodeTree'); _ng = ng
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = ng.nodes; L = ng.links
    gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    def attr(n, t):
        a = N.new('GeometryNodeInputNamedAttribute'); a.data_type = t; a.inputs[0].default_value = n; return a.outputs[0]
    tm = N.new('GeometryNodeInputSceneTime')
    sub = N.new('ShaderNodeMath'); sub.operation = 'SUBTRACT'; L.new(tm.outputs['Frame'], sub.inputs[0]); L.new(attr('f0', 'FLOAT'), sub.inputs[1])
    add = N.new('ShaderNodeMath'); add.operation = 'ADD'; add.inputs[1].default_value = .5; L.new(sub.outputs[0], add.inputs[0]); fac = add.outputs[0]
    # posición y escala: interpolación lineal dentro del obturador (pA en f-0.5, pB en f+0.5)
    def vmix(a, b):
        m = N.new('ShaderNodeMix'); m.data_type = 'VECTOR'; m.clamp_factor = False
        s = [i for i in m.inputs if i.type == 'VECTOR' and i.name in 'AB']; o = [i for i in m.outputs if i.type == 'VECTOR'][0]
        L.new(fac, m.inputs[0]); L.new(attr(a, 'FLOAT_VECTOR'), s[0]); L.new(attr(b, 'FLOAT_VECTOR'), s[1]); return o
    pos = vmix('pA', 'pB'); sca = vmix('sA', 'sB')
    r = N.new('ShaderNodeMix'); r.data_type = 'ROTATION'; r.clamp_factor = False
    ri = [i for i in r.inputs if i.type == 'ROTATION']; ro = [i for i in r.outputs if i.type == 'ROTATION'][0]
    L.new(fac, r.inputs[0]); L.new(attr('qA', 'QUATERNION'), ri[0]); L.new(attr('qB', 'QUATERNION'), ri[1])
    sp = N.new('GeometryNodeSetPosition'); L.new(gi.outputs[0], sp.inputs[0]); L.new(pos, sp.inputs['Position'])
    ci = N.new('GeometryNodeCollectionInfo'); ci.inputs[0].default_value = _coll; ci.inputs[1].default_value = True; ci.inputs[2].default_value = True
    ip = N.new('GeometryNodeInstanceOnPoints'); L.new(sp.outputs[0], ip.inputs['Points']); L.new(ci.outputs[0], ip.inputs['Instance'])
    ip.inputs['Pick Instance'].default_value = True; L.new(attr('part', 'INT'), ip.inputs['Instance Index'])
    L.new(ro, ip.inputs['Rotation']); L.new(sca, ip.inputs['Scale']); L.new(ip.outputs[0], go.inputs[0])
    return ng

SWARMS = []
class Swarm:
    """n piezas; set(frame,...) carga transformaciones de apertura/cierre del obturador"""
    def __init__(s, model, name='sw'):
        model.done(); s.n = n = len(model.part); s.m = model
        me = s.me = bpy.data.meshes.new(name); me.vertices.add(n)
        A = me.attributes
        for a, t in (('pA', 'FLOAT_VECTOR'), ('pB', 'FLOAT_VECTOR'), ('sA', 'FLOAT_VECTOR'), ('sB', 'FLOAT_VECTOR'), ('qA', 'QUATERNION'), ('qB', 'QUATERNION'), ('f0', 'FLOAT'), ('part', 'INT'), ('col', 'FLOAT_COLOR'), ('fx', 'FLOAT_VECTOR')):
            A.new(a, t, 'POINT')
        A['part'].data.foreach_set('value', model.part.astype(np.int32))
        A['fx'].data.foreach_set('vector', model.fx.astype(np.float32).ravel())
        s.color(model.col)
        s.ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(s.ob)
        md = s.ob.modifiers.new('S', 'NODES'); md.node_group = _group()
        s.set(0, (model.pos, model.quat, None)); SWARMS.append(s)
    def color(s, col):
        s.me.attributes['col'].data.foreach_set('color', np.c_[col, np.ones(len(col))].astype(np.float32).ravel())
    def fx(s, fx): s.me.attributes['fx'].data.foreach_set('vector', fx.astype(np.float32).ravel())
    def set(s, f, A, B=None):
        B = B or A; at = s.me.attributes
        for k, (p, q, sc) in (('A', A), ('B', B)):
            if sc is None: sc = np.ones(s.n)
            if np.ndim(sc) == 1: sc = np.repeat(np.asarray(sc)[:, None], 3, 1)
            at['p'+k].data.foreach_set('vector', np.asarray(p, np.float32).ravel())
            at['q'+k].data.foreach_set('value', np.asarray(q, np.float32).ravel())
            at['s'+k].data.foreach_set('vector', np.asarray(sc*s.m.scl, np.float32).ravel())
        at['f0'].data.foreach_set('value', np.full(s.n, f, np.float32)); s.me.update()

# ------------------------------------------------------------------ cuaterniones (w,x,y,z)
def qmul(a, b):
    w, x, y, z = np.moveaxis(np.asarray(a, float), -1, 0); W, X, Y, Z = np.moveaxis(np.asarray(b, float), -1, 0)
    return np.stack([w*W-x*X-y*Y-z*Z, w*X+x*W+y*Z-z*Y, w*Y-x*Z+y*W+z*X, w*Z+x*Y-y*X+z*W], -1)
def qaxis(ax, ang):
    ax = np.asarray(ax, float); ax = ax/np.linalg.norm(ax, axis=-1, keepdims=True); ang = np.asarray(ang, float)
    return np.concatenate([np.cos(ang/2)[..., None], np.sin(ang/2)[..., None]*ax], -1)
def qrot(q, v):
    q = np.asarray(q, float); u = q[..., 1:]; w = q[..., :1]; v = np.asarray(v, float)
    t = 2*np.cross(u, v); return v+w*t+np.cross(u, t)

# ------------------------------------------------------------------ modelo
class Model:
    def __init__(s): s._p = []; s._done = False
    def add(s, part, x, y, z, col='red', rz=0, q=None, fx=(0, 0, 0), scl=1.):
        if isinstance(col, str):
            if fx == (0, 0, 0): fx = FXD.get(col, fx)
            col = C[col]
        if q is None: a = math.radians(rz)/2; q = (math.cos(a), 0, 0, math.sin(a))
        s._p.append((PART[part], (x, y, z), q, col, fx, scl)); return s
    def done(s):
        if s._done: return s
        s.part = np.array([p[0] for p in s._p], int); s.pos = np.array([p[1] for p in s._p], float).reshape(-1, 3)
        s.quat = np.array([p[2] for p in s._p], float).reshape(-1, 4); s.col = np.array([p[3] for p in s._p], float).reshape(-1, 3)
        s.fx = np.array([p[4] for p in s._p], float).reshape(-1, 3)
        s.scl = np.array([np.ones(3)*p[5] for p in s._p], float).reshape(-1, 3); s._done = True; return s
    def __len__(s): return len(s.part) if s._done else len(s._p)
    def moved(s, d=(0, 0, 0), rz=0, k=1.):
        s.done(); m = Model(); m._done = True; q = qaxis((0, 0, 1), math.radians(rz))
        m.part = s.part.copy(); m.pos = qrot(q, s.pos*k)+np.array(d, float); m.quat = qmul(np.broadcast_to(q, s.quat.shape), s.quat)
        m.col = s.col.copy(); m.fx = s.fx.copy(); m.scl = s.scl*k; return m
    def pick(s, mask):
        s.done(); m = Model(); m._done = True
        for a in ('part', 'pos', 'quat', 'col', 'fx', 'scl'): setattr(m, a, getattr(s, a)[mask])
        return m
def join(*ms):
    m = Model(); m._done = True
    for x in ms: x.done()
    for a in ('part', 'pos', 'quat', 'col', 'fx', 'scl'): setattr(m, a, np.concatenate([getattr(x, a) for x in ms]))
    return m

def legolize(grid, colors, kind='b', origin=(0, 0, 0), seed=0, hollow=True, big=False, jitter=.035, tiles_top=False, maxlen=4):
    """grid[z,x,y] entero (0 vacío; k -> colors[k]). Fusión voraz a traba, alternando orientación por capa."""
    g = np.asarray(grid); nz, nx, ny = g.shape; h = BR if kind == 'b' else PL; rng = np.random.default_rng(seed); m = Model()
    pad = np.pad(g > 0, 1); inner = pad[2:, 1:-1, 1:-1] & pad[:-2, 1:-1, 1:-1] & pad[1:-1, 2:, 1:-1] & pad[1:-1, :-2, 1:-1] & pad[1:-1, 1:-1, 2:] & pad[1:-1, 1:-1, :-2]
    vis = (g > 0) & (~inner if hollow else True)
    sizes = [(2, 6), (2, 4), (2, 3), (2, 2), (1, 6), (1, 4), (1, 3), (1, 2), (1, 1)]
    if big: sizes = [(8, 8), (4, 4)]+sizes
    sizes = [s for s in sizes if s[1] <= maxlen or s[0] >= 4]
    for z in range(nz):
        used = ~vis[z]; lay = g[z]; flip = z % 2; up = g[z+1] > 0 if z+1 < nz else np.zeros_like(lay, bool)
        off = (z*2) % 4
        xs = range(nx); ys = range(ny)
        order = [(x, y) for x in xs for y in ys] if flip else [(x, y) for y in ys for x in xs]
        for x, y in order:
            if used[x, y]: continue
            c = lay[x, y]
            for w, l in sizes:
                if l > 2 and w < 4 and rng.random() < .22: continue
                ok = None
                for (a, b, r) in ([(w, l, 0), (l, w, 90)] if flip else [(l, w, 90), (w, l, 0)]):
                    if x+a <= nx and y+b <= ny and not used[x:x+a, y:y+b].any() and (lay[x:x+a, y:y+b] == c).all():
                        ok = (a, b, r); break
                if ok: break
            a, b, r = ok; used[x:x+a, y:y+b] = True
            col = np.array(C[colors[c]] if isinstance(colors[c], str) else colors[c]); 
            fx = FXD.get(colors[c], (0, 0, 0)) if isinstance(colors[c], str) else (0, 0, 0)
            col = col*(1+rng.uniform(-jitter, jitter))
            pre = ('t' if tiles_top and kind == 'p' and not up[x:x+a, y:y+b].any() else kind)
            m.add(f'{pre}{w}{l}', origin[0]+x+a/2, origin[1]+y+b/2, origin[2]+z*h, tuple(col), r, fx=fx)
    return m

def figure(m, x, y, z, torso='red', legs='blue', rz=0, helmet=None, visor=None, arms=(0, 0), k=1.):
    """minifigura: pies en z"""
    q0 = qaxis((0, 0, 1), math.radians(rz)); 
    def put(part, d, col, q=(1, 0, 0, 0), fx=(0, 0, 0)):
        p = qrot(q0, np.array(d)*k)+np.array((x, y, z)); m.add(part, *p, col, q=tuple(qmul(q0, np.array(q))), fx=fx, scl=k)
    put('leg', (-.39, 0, .86), legs); put('leg', (.39, 0, .86), legs); put('hips', (0, 0, .22), legs)
    put('torso', (0, 0, 1.09), torso); put('head', (0, 0, 2.37), 'skin'); put('face', (0, 0, 2.37), 'black')
    for sd, a in zip((-1, 1), arms): put('arm', (sd*.72, .02, 2.12), torso, qmul(qaxis((0, 1, 0), -sd*.22), qaxis((1, 0, 0), a+.25)))
    if helmet: put('helmet', (0, 0, 2.3), helmet)
    if visor: put('visor', (0, 0, 2.38), visor, fx=(.0, 0, .9))

# ------------------------------------------------------------------ escena / cámara / luz
def reset():
    global _ng, _coll
    SWARMS.clear(); bpy.ops.wm.read_factory_settings(use_empty=True); PART.clear(); _mats.clear(); _fonts.clear(); _txt.clear(); _ng = None
    build_parts(); sc = bpy.context.scene; r = sc.render
    r.engine = 'CYCLES'; r.fps = 24; r.use_motion_blur = True; r.motion_blur_shutter = .34; r.use_persistent_data = os.environ.get('PERSIST', '0') == '1'
    c = sc.cycles; c.device = 'CPU'; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'FAST'; c.denoising_quality = 'BALANCED'
    c.max_bounces = 4; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.transmission_bounces = 4; c.transparent_max_bounces = 4; c.caustics_reflective = False; c.caustics_refractive = False
    c.sample_clamp_indirect = 4; c.sample_clamp_direct = 0; c.use_adaptive_sampling = False; c.use_light_tree = False; c.blur_glossy = 1.
    sc.view_settings.view_transform = 'Khronos PBR Neutral'
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.rotation_mode = 'QUATERNION'
    cam.data.sensor_width = 36; cam.data.clip_end = 5000; cam.data.clip_start = .05
    return sc

def world(hdri=None, strength=1., rot=0, bg=None, sky=None):
    """hdri ilumina; bg = color sólido (o degradado (abajo, arriba)) que ve la cámara"""
    w = bpy.data.worlds.new('W'); bpy.context.scene.world = w; w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 512; w.use_nodes = True; N = w.node_tree.nodes; L = w.node_tree.links
    out = N['World Output']; b = N['Background']; b.inputs[1].default_value = strength
    if hdri:
        e = N.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(os.path.join(ASSETS, hdri+'.hdr'))
        mp = N.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value[2] = rot; tc = N.new('ShaderNodeTexCoord')
        L.new(tc.outputs['Generated'], mp.inputs[0]); L.new(mp.outputs[0], e.inputs[0]); L.new(e.outputs[0], b.inputs[0])
    elif sky: b.inputs[0].default_value = (*sky, 1)
    if bg is not None:
        b2 = N.new('ShaderNodeBackground'); mx = N.new('ShaderNodeMixShader'); lp = N.new('ShaderNodeLightPath')
        if np.ndim(bg[0]) > 0:
            tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sp.inputs[0])
            cr = N.new('ShaderNodeValToRGB'); mr = N.new('ShaderNodeMapRange'); mr.inputs[1].default_value = bg[2][0]; mr.inputs[2].default_value = bg[2][1]
            L.new(sp.outputs[2], mr.inputs[0]); L.new(mr.outputs[0], cr.inputs[0]); cr.color_ramp.elements[0].color = (*bg[0], 1); cr.color_ramp.elements[1].color = (*bg[1], 1)
            if len(bg) > 3: e = cr.color_ramp.elements.new(.45); e.color = (*bg[3], 1)
            L.new(cr.outputs[0], b2.inputs[0])
        else: b2.inputs[0].default_value = (*bg, 1)
        L.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); L.new(b.outputs[0], mx.inputs[1]); L.new(b2.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0]); w['bg'] = 1
        return b, b2
    return b, None

def look_quat(eye, tgt, roll=0):
    d = Vector(tgt)-Vector(eye); q = d.to_track_quat('-Z', 'Y'); return q @ __import__('mathutils').Quaternion((0, 0, 1), roll)
def area(loc, tgt, size, power, col=(1, 1, 1), size_y=None):
    l = bpy.data.lights.new('a', 'AREA'); l.energy = power; l.color = col; l.size = size
    if size_y: l.shape = 'RECTANGLE'; l.size_y = size_y
    o = bpy.data.objects.new('a', l); o.location = loc; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = look_quat(loc, tgt); bpy.context.scene.collection.objects.link(o); return o
def sun(direction, power, col=(1, 1, 1), ang=.03):
    l = bpy.data.lights.new('s', 'SUN'); l.energy = power; l.color = col; l.angle = ang
    o = bpy.data.objects.new('s', l); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = look_quat((0, 0, 0), direction); bpy.context.scene.collection.objects.link(o); return o
def point(loc, power, col=(1, 1, 1), r=.5):
    l = bpy.data.lights.new('p', 'POINT'); l.energy = power; l.color = col; l.shadow_soft_size = r
    o = bpy.data.objects.new('p', l); o.location = loc; bpy.context.scene.collection.objects.link(o); return o

# ------------------------------------------------------------------ texto 3D por letra
def text3d(txt, fnt='Rubik', size=1., extrude=.12, bevel=.03, mat=None, spacing=1.0, line=.95):
    """devuelve [(objeto, xy_centro)] letra por letra; origen de cada letra en su centro; plano XY mirando a +Z"""
    out = []; f = font(fnt); lines = txt.split('\n')
    dg = bpy.context.evaluated_depsgraph_get
    def width(s):
        cu = bpy.data.curves.new('w', 'FONT'); cu.body = s; cu.font = f; cu.size = size; cu.space_character = spacing
        o = bpy.data.objects.new('w', cu); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update()
        bb = [v.co.copy() for v in bpy.data.meshes.new_from_object(o.evaluated_get(dg())).vertices]; bpy.data.objects.remove(o)
        return (min(v.x for v in bb), max(v.x for v in bb)) if bb else (0, 0)
    for li, s in enumerate(lines):
        x0, x1 = width(s); cx = (x0+x1)/2; y = ((len(lines)-1)/2-li)*size*line
        for i, ch in enumerate(s):
            if ch == ' ': continue
            right = width(s[:i+1])[1]
            cu = bpy.data.curves.new('L', 'FONT'); cu.body = ch; cu.font = f; cu.size = size; cu.extrude = extrude; cu.bevel_depth = bevel; cu.bevel_resolution = 3; cu.resolution_u = 8; cu.offset = -bevel*.6
            o = bpy.data.objects.new('L', cu); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update()
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg())); bpy.data.objects.remove(o)
            vx = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get('co', vx); vx = vx.reshape(-1, 3)
            w0, w1 = vx[:, 0].min(), vx[:, 0].max(); c = np.array([(w0+w1)/2, size*.35, 0]); me.transform(Matrix.Translation(-Vector(c)))
            me.materials.clear(); me.materials.append(mat)
            ob = bpy.data.objects.new('L_'+ch, me); ob.rotation_mode = 'QUATERNION'; bpy.context.scene.collection.objects.link(ob)
            out.append((ob, np.array([right-(w1-w0)/2-cx, y])))
    return out

# ------------------------------------------------------------------ easing
def clamp01(t): return np.clip(t, 0, 1)
def smooth(t): t = clamp01(t); return t*t*(3-2*t)
def out_cubic(t): t = clamp01(t); return 1-(1-t)**3
def out_expo(t): t = clamp01(t); return np.where(t >= 1, 1, 1-2.**(-10*t))
def in_cubic(t): t = clamp01(t); return t**3
def inout(t): t = clamp01(t); return np.where(t < .5, 4*t**3, 1-(-2*t+2)**3/2)
def out_back(t, s=1.4): t = clamp01(t); return 1+(s+1)*(t-1)**3+s*(t-1)**2

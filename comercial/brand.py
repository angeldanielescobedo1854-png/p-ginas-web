"""Marca original NOMBO (con enie): simbolo, logotipo, letras 3D y empaques.
Para usar otra marca basta con sustituir mark_polys(), WORDMARK, SLOGAN y COL."""
import bpy, math, os, numpy as np
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union
from fontTools.ttLib import TTFont
import foodlib as F
D = os.path.dirname(os.path.abspath(__file__))
WORDMARK = 'ÑOMBO'; SLOGAN = 'ONE MORE BITE.'
COL = dict(chile=(.72, .022, .018), mango=(1., .46, .012), cream=(.95, .84, .66), plum=(.055, .008, .028), white=(.95, .93, .9))
MCD = os.environ.get('MARCA', 'nombo') == 'mcd'   # MARCA=mcd: pieza conceptual NO oficial para portafolio (post.py --nota agrega el aviso)
if MCD: WORDMARK = "McDonald's"; SLOGAN = "I'm lovin' it."; COL['mango'] = (1., .56, .020)
FONT = {'wide': D+'/fonts/Unbounded-Black.ttf', 'fat': D+'/fonts/DelaGothicOne-Regular.ttf'}
_f = {}

def tilde(w=1., th=.2, amp=.13):
    x = np.linspace(-w/2, w/2, 80); y = amp*np.sin(x/w*2*np.pi)*-1
    return LineString(np.c_[x, -y]).buffer(th/2, 24)
def ring(ro=1., ri=.66, bite=True):
    g = Point(0, 0).buffer(ro, 96).difference(Point(0, 0).buffer(ri, 96))
    if bite: g = g.difference(unary_union([Point(.98*math.cos(a), .98*math.sin(a)).buffer(r, 40) for a, r in ((.52, .17), (.80, .20), (1.10, .17))]))
    return g
def arches():
    """Dos arcos altos que comparten la pata central, centrados en el origen (ancho 2, alto 1.74)."""
    t = np.linspace(0, np.pi, 160); P = []
    for c in (-1, 1):
        e = lambda w, h, k: np.c_[c*.47+w*np.sign(np.cos(t))*abs(np.cos(t))**k, h*np.sin(t)**.92]
        o = Polygon(e(.53, 1.74, .86)); i = Polygon(np.r_[e(.305, 1.60, .92), [[c*.47-.305, -.1], [c*.47+.305, -.1]]]); P.append((o, i))
    g = unary_union([P[0][0], P[1][0]]).difference(unary_union([P[0][1], P[1][1]])); from shapely.affinity import translate
    return translate(g, 0, -.87)
def mark_polys(): return (arches(), Polygon()) if MCD else (ring(), tilde(.84, .17, .095))

def poly_obj(name, g, mat, extrude=.1, bevel=.025, res=4):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = extrude; cu.bevel_depth = bevel; cu.bevel_resolution = res
    for p in (g.geoms if hasattr(g, 'geoms') else [g]):
        p = p.buffer(-bevel, 16)
        for q in (p.geoms if hasattr(p, 'geoms') else [p]):
            for rr in [q.exterior, *q.interiors]:
                c = np.array(rr.coords)[:-1]; s = cu.splines.new('POLY'); s.points.add(len(c)-1); s.points.foreach_set('co', np.c_[c, np.zeros(len(c)), np.ones(len(c))].ravel()); s.use_cyclic_u = True
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o); cu.materials.append(mat); return o

def mark(mat, mat2=None, parent=None, extrude=.12, scale=1.):
    """Simbolo en el plano XZ mirando a -Y. Devuelve (raiz, aro, virgulilla)."""
    r = F.empty('mark', parent); a, b = mark_polys(); o = poly_obj('ring', a, mat, extrude); t = F.empty('tilde') if b.is_empty else poly_obj('tilde', b, mat2 or mat, extrude)
    for q in (o, t): q.parent = r; q.rotation_euler = (math.pi/2, 0, 0)
    r.scale = (scale,)*3; return r, o, t

def letters(txt, mat, font='wide', size=1., extrude=.12, bevel=.02, track=0., parent=None, align='C'):
    """Letras 3D independientes en el plano XZ. Devuelve (raiz, [objetos], ancho)."""
    p = FONT[font]
    if p not in _f: _f[p] = (bpy.data.fonts.load(p), TTFont(p))
    bf, tt = _f[p]; cm = tt.getBestCmap(); hm = tt['hmtx']; u = tt['head'].unitsPerEm; r = F.empty('txt_'+txt[:8], parent); x = 0; out = []
    # Blender normaliza la altura de la fuente: se mide el factor real con una letra de prueba
    key = p+'k'
    if key not in _f:
        c = bpy.data.curves.new('k', 'FONT'); c.font = bf; c.body = 'H'; o = bpy.data.objects.new('k', c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update()
        gs = tt.getGlyphSet(); from fontTools.pens.boundsPen import BoundsPen; bp = BoundsPen(gs); gs[cm[ord('H')]].draw(bp); _f[key] = (o.dimensions.x/(bp.bounds[2]-bp.bounds[0]), bp.bounds[3]-bp.bounds[1]); bpy.data.objects.remove(o)
    k, cap = _f[key]; sc = size/(k*cap)   # size = altura de mayuscula
    for ch in txt:
        adv = hm[cm[ord(ch)]][0]*k*sc+track*size
        if ch != ' ':
            c = bpy.data.curves.new('L_'+ch, 'FONT'); c.font = bf; c.body = ch; c.size = sc; c.extrude = extrude; c.bevel_depth = bevel; c.bevel_resolution = 3; c.offset = -bevel*.5; c.materials.append(mat)
            o = bpy.data.objects.new('L_'+ch, c); bpy.context.scene.collection.objects.link(o); o.parent = r; o.rotation_euler = (math.pi/2, 0, 0); o['x'] = x; o['w'] = adv; out.append(o)
        x += adv
    off = {'C': x/2, 'L': 0, 'R': x}[align]
    for o in out: o.location = (o['x']-off, 0, -size/2); o['x'] -= off; o['z'] = -size/2
    return r, out, x

def paint(poly, x, y, soft=.014):
    """Mascara antialias (distancia con signo al contorno) para imprimir formas en vertices."""
    import shapely
    x = np.asarray(x); y = np.asarray(y); r = np.zeros(len(x))
    if poly.is_empty: return r
    i = np.where((abs(x) < 1.1) & (abs(y) < 1.1))[0]; P = shapely.points(x[i], y[i])
    d = shapely.distance(P, poly.boundary)*np.where(shapely.contains_xy(poly, x[i], y[i]), 1, -1); r[i] = F.ss(-soft, soft, d); return r

def _pack(name, rough=.38, coat=.35):
    return F.food(name, rough, 0, coat=coat, coat_rough=.12, bump=.004, bfreq=90)

def fries_box(parent=None):
    """Caja propia: labio frontal con curva de virgulilla, respaldo redondeado y franjas."""
    nu, nv = 900, 320; u = np.linspace(0, 2*np.pi, nu, endpoint=False); s = np.linspace(0, 1, nv); e = .62
    lx = np.sign(np.cos(u))*abs(np.cos(u))**e; ly = np.sign(np.sin(u))*abs(np.sin(u))**1.0; front = F.ss(.15, -.15, ly); w = np.clip(lx, -1, 1)
    top = front*(.98+.28*w**2 if MCD else 1.12+.13*np.sin(w*np.pi)*-1-.02)+(1-front)*(1.75-.42*abs(w)**2.6)
    side = F.ss(.80, 1., abs(w)); top = top*(1-side)+1.28*side
    z = np.outer(top, s); k = .70+.30*z/1.6; x = lx[:, None]*.80*k; y = ly[:, None]*.34*(k*1.05-.05)*(1+.0*z)
    v = np.stack([x, y, z], -1).reshape(-1, 3); f = F.grid_faces(nu, nv); n = F.normals(v, f)
    if (n[:, :2]*v[:, :2]).sum() < 0: f = f[:, ::-1]
    c = np.tile(COL['chile'], (len(v), 1)); X = (lx[:, None]*.80*(.70+.30*z/1.6)).ravel(); Z = z.ravel(); fr = np.repeat(ly < 0, nv)
    a, b = mark_polys(); m = np.maximum(paint(a, X/.36, (Z-.56)/.36), paint(b, X/.36, (Z-.56)/.36))*fr; c = F.mix(c, COL['mango'], m)
    if not MCD: rim = F.ss(.962, .966, np.tile(s, nu)); c = F.mix(c, COL['mango'], rim); base = (Z < .10).astype(float); c = F.mix(c, COL['mango'], base)
    o = F.mesh_obj('fries_box', v, f, c, _pack('pack_fries')); o.data.materials.append(F.plain('pack_in', COL['cream'], .6)); md = o.modifiers.new('s', 'SOLIDIFY'); md.thickness = .022; md.offset = -1; md.material_offset = 1
    o.parent = parent; return o

def fries_in_box(box, variants, n=46, seed=1):
    rs = np.random.RandomState(seed); L = []
    for i in range(n):
        o = bpy.data.objects.new('bf', variants[i % len(variants)].data); bpy.context.scene.collection.objects.link(o); o.parent = box
        x = rs.uniform(-.49, .49); y = rs.uniform(-.03, .13); o.location = (x, y, 1.26+.30*(1-(x/.7)**2)+rs.uniform(-.12, .16)+.5*y); o.rotation_euler = (rs.normal(scale=.03)-y*.35, x*.34+rs.normal(scale=.07), rs.choice([0, math.pi/2, math.pi])+rs.normal(scale=.2)); L.append(o)
    return L

def drink(level=.86, straw=True, drops=750, seed=2, ice=7):
    """Vaso de vidrio con cola, hielo, popote y condensacion. Devuelve dict de objetos."""
    H = 1.75; r0, r1 = .42, .58; R = lambda z: r0+(r1-r0)*z/H; root = F.empty('drink'); P = {'root': root}; rs = np.random.RandomState(seed)
    t = .035; v, f, n = F.revolve([(0, 0), (r0*.9, 0), (r0, .04), (R(H*.5), H*.5), (r1, H-.02), (r1-t*.5, H), (r1-t, H-.02), (R(H*.5)-t, H*.5), (r0-t, .14), (r0*.8, .10), (0, .10)], 160, 260)
    P['glass'] = F.mesh_obj('glass', v, f, None, F.glass('glass_m', (.985, .99, .985)))
    nu, nv = 128, 60; g = .006; pr = np.array([(1e-4, 0.)]+[(R(.11+z*(H-.11))-t-g, z) for z in np.linspace(0, 1, nv-8)]+[(q*(r1-t), 1.) for q in np.linspace(.92, 1e-4, 7)]); th = np.linspace(0, 2*np.pi, nu, endpoint=False)
    def liq(lv):
        zz = .11+pr[:, 1]*(H*lv-.11); rr = pr[:, 0].copy(); rr[1:nv-7] = R(zz[1:nv-7])-t-g; rr[nv-7:] = np.linspace(.94, 1e-4, 7)*rr[nv-8]
        return np.stack([np.outer(np.cos(th), rr), np.outer(np.sin(th), rr), np.tile(zz, (nu, 1))], -1).reshape(-1, 3)
    f = F.grid_faces(nu, nv); v = liq(level); 
    if (F.normals(v, f)[:, :2]*v[:, :2]).sum() < 0: f = f[:, ::-1]
    o = P['cola'] = F.mesh_obj('cola', v, f, None, F.glass('cola_m', (.33, .062, .010), ior=1.33, shadow=.75)); o.shape_key_add(name='full'); kb = o.shape_key_add(name='empty'); kb.data.foreach_set('co', liq(.075).astype(np.float32).ravel()); kb.value = 0; P['level'] = kb
    P['ice'] = []; im = F.glass('ice_m', (.97, .99, 1.), .03, 1.31)
    for i in range(ice):
        bpy.ops.mesh.primitive_cube_add(size=.36); q = bpy.context.object; b = q.modifiers.new('b', 'BEVEL'); b.width = .06; b.segments = 5; sd = q.modifiers.new('sd', 'SUBSURF'); sd.levels = 2; sd.render_levels = 2
        tx = bpy.data.textures.get('icen') or bpy.data.textures.new('icen', 'CLOUDS'); tx.noise_scale = .22; dm = q.modifiers.new('d', 'DISPLACE'); dm.texture = tx; dm.strength = .05; dm.texture_coords = 'GLOBAL' if False else 'LOCAL'
        q.data.materials.append(im); bpy.ops.object.shade_smooth(); q.parent = root; a = i*2.4; q.location = (.23*math.cos(a), .23*math.sin(a), H*level-.02-.17*(i//3)+.10*(i % 2)); q.rotation_euler = rs.uniform(-1, 1, 3); P['ice'].append(q)
    if straw:
        bpy.ops.mesh.primitive_cylinder_add(radius=.055, depth=2.5, vertices=40, end_fill_type='NOTHING'); q = bpy.context.object; bpy.ops.object.shade_smooth(); m, nt, bs = F.nodes('straw_m'); w = nt.nodes.new('ShaderNodeTexWave'); w.bands_direction = 'DIAGONAL'; w.inputs['Scale'].default_value = 2.2; tc = nt.nodes.new('ShaderNodeTexCoord'); cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.interpolation = 'CONSTANT'; cr.color_ramp.elements[0].color = (*COL['cream'], 1); cr.color_ramp.elements[1].position = .5; cr.color_ramp.elements[1].color = (*COL['chile'], 1)
        nt.links.new(tc.outputs['Object'], w.inputs[0]); nt.links.new(w.outputs[1], cr.inputs[0]); nt.links.new(cr.outputs[0], bs.inputs['Base Color']); F.setp(bs, Roughness=.3); q.data.materials.append(m); sm = q.modifiers.new('s', 'SOLIDIFY'); sm.thickness = .008; q.parent = root; q.location = (.17, .10, 1.42); q.rotation_euler = (-.10, .20, 0); P['straw'] = q
    # condensacion
    if drops:
        sph = 10; a1 = np.linspace(0, 2*np.pi, sph, endpoint=False); pf = np.array([(1e-3, .55), (.45, .48), (.8, .28), (1., 0.), (.9, -.15), (1e-3, -.2)]); sv = np.stack([np.outer(np.cos(a1), pf[:, 0]), np.outer(np.sin(a1), pf[:, 0]), np.tile(pf[:, 1], (sph, 1))], -1).reshape(-1, 3); sf = F.grid_faces(sph, 6)
        if (F.normals(sv, sf)*sv).sum() < 0: sf = sf[:, ::-1]
        V = []; FF = []
        for i in range(drops):
            z = rs.uniform(.08, H*.93); th0 = rs.uniform(0, 2*np.pi); r = min(.034, .007+rs.exponential(.0075)); nn = np.array([math.cos(th0), math.sin(th0), -.09]); up = np.array([0, 0, 1.]); tt_ = np.cross(up, nn); tt_ /= np.linalg.norm(tt_); st = 1+rs.uniform(0, .35)+(rs.rand() < .05)*rs.uniform(1, 3.0)
            V.append((sv*r*np.array([1, st, 1]))@np.array([tt_, up, nn])+np.array([math.cos(th0)*(R(z)+.001), math.sin(th0)*(R(z)+.001), z])); FF.append(sf+i*len(sv))
        P['drops'] = F.mesh_obj('drops', np.vstack(V), np.vstack(FF), None, F.glass('drop_m', (1, 1, 1), ior=1.33)); P['drops'].parent = root
    # banda impresa: solo el simbolo, serigrafiado
    for k in ('glass', 'cola'): P[k].parent = root
    return P

def bag(parent=None):
    """Bolsa de papel crema con pliegues reales y simbolo impreso."""
    nu, nv = 520, 300; u = np.linspace(0, 1, nu, endpoint=False); s = np.linspace(0, 1, nv); W, Dp, H = .85, .48, 2.15; per = np.array([(-W, -Dp), (W, -Dp), (W, Dp), (-W, Dp), (-W, -Dp)]); q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(per, axis=0), axis=1))]; q /= q[-1]
    x = np.interp(u, q, per[:, 0]); y = np.interp(u, q, per[:, 1]); zz = np.outer(1+.012*np.sign(np.sin(u*2*np.pi*46)), s*H); pin = 1-.12*s**2*(abs(x)[:, None]/W < .99)
    v = np.stack([np.outer(x, 1+0*s), y[:, None]*pin, zz], -1).reshape(-1, 3); f = F.grid_faces(nu, nv); n = F.normals(v, f)
    if (n[:, :2]*v[:, :2]).sum() < 0: f = f[:, ::-1]; n = -n
    cr = abs(F.fbm(v, 1.7, 3))*.07+abs(F.fbm(v, 4.5, 2, 3))*.022; X, Z = v[:, 0].copy(), v[:, 2].copy(); fr = v[:, 1] < -Dp*.6; v = v-n*(cr*F.ss(0, .5, Z))[:, None]
    a, b = mark_polys(); m = np.maximum(paint(a, X/.52, (Z-1.12)/.52), paint(b, X/.52, (Z-1.12)/.52))*fr; c = np.tile(COL['cream'], (len(v), 1)); c = F.mix(c, COL['mango' if MCD else 'chile'], m); c = F.mix(c, COL['chile' if MCD else 'mango'], (Z < .28).astype(float))
    o = F.mesh_obj('bag', v, f, c, F.food('bag_m', .7, 0, bump=.02, bfreq=30)); md = o.modifiers.new('s', 'SOLIDIFY'); md.thickness = .012; o.parent = parent; return o

def carton(parent=None):
    """Caja de hamburguesa redondeada (superelipse) con tapa y simbolo."""
    v, f, n = F.revolve([(0, 1.02), (.7, 1.02), (.93, .96), (1.10, .62), (1.13, .54), (1.13, .50), (1.10, .46), (.92, .06), (.8, 0), (0, 0)], 480, 380); th = np.arctan2(v[:, 1], v[:, 0]); k = 1/(abs(np.cos(th))**7+abs(np.sin(th))**7)**(1/7); X, Y = v[:, 0]*k, v[:, 1]*k; p = np.c_[X, Y, v[:, 2]]
    c = np.tile(COL['chile'], (len(p), 1)); c = F.mix(c, COL['chile' if MCD else 'mango'], (v[:, 2] < .50).astype(float)); a, b = mark_polys(); m = np.maximum(paint(a, X/.56, Y/.56), paint(b, X/.56, Y/.56))*(v[:, 2] > .8); c = F.mix(c, COL['mango' if MCD else 'cream'], m)
    o = F.mesh_obj('carton', p, f, c, _pack('pack_carton', .42, .25)); o.parent = parent; return o

"""Biblioteca procedural de alimentos: geometria densa + color por vertice + materiales PBR (Cycles).
Unidad: 1.0 = radio de la hamburguesa (~5 cm)."""
import bpy, math, numpy as np
from mathutils import Vector
from scipy.spatial import cKDTree

# ------------------------------------------------------------------ ruido
_p = np.random.RandomState(7).permutation(256); _P = np.concatenate([_p, _p, _p])
_G = np.random.RandomState(8).normal(size=(256, 3)); _G /= np.linalg.norm(_G, axis=1)[:, None]

def perlin(p):
    i = np.floor(p).astype(int); f = p - i; i &= 255
    u = f*f*f*(f*(f*6-15)+10); r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = _P[_P[_P[(i[:, 0]+dx) & 255] + ((i[:, 1]+dy) & 255)] + ((i[:, 2]+dz) & 255)]
                g = (_G[h]*(f-np.array([dx, dy, dz]))).sum(1)
                w = np.where(dx, u[:, 0], 1-u[:, 0])*np.where(dy, u[:, 1], 1-u[:, 1])*np.where(dz, u[:, 2], 1-u[:, 2])
                r = r + g*w
    return r*1.6

def fbm(p, f=1., o=4, seed=0., gain=.5):
    r = 0; a = 1
    for k in range(o):
        r = r + a*perlin(p*f+seed*17.3+k*5.1); f *= 2.03; a *= gain
    return r

def worley(p, density, seed=0):
    """Distancias F1,F2 y aleatorio de celda, con puntos sembrados cerca de la superficie."""
    rs = np.random.RandomState(seed); s = 1/density
    sites = p[rs.choice(len(p), min(len(p), int(len(p)*.5)), replace=False)]
    key = np.floor(sites/s).astype(int); _, ix = np.unique(key, axis=0, return_index=True)
    sites = sites[ix]+rs.normal(scale=s*.18, size=(len(ix), 3))
    d, j = cKDTree(sites).query(p, k=2)
    return d[:, 0]/s, d[:, 1]/s, rs.rand(len(sites))[j[:, 0]]

def ss(a, b, x):
    t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)

def mix(a, b, t):
    a = np.atleast_2d(np.asarray(a, float)); b = np.atleast_2d(np.asarray(b, float)); t = np.asarray(t)[:, None]
    return a*(1-t)+b*t

# ------------------------------------------------------------------ mallas
def mesh_obj(name, v, faces, col=None, mat=None, uv=None):
    me = bpy.data.meshes.new(name); faces = np.asarray(faces); k = faces.shape[1]
    me.vertices.add(len(v)); me.vertices.foreach_set('co', np.asarray(v, np.float32).ravel())
    me.loops.add(faces.size); me.loops.foreach_set('vertex_index', faces.ravel().astype(np.int32))
    me.polygons.add(len(faces)); me.polygons.foreach_set('loop_start', np.arange(0, faces.size, k, dtype=np.int32))
    me.update(calc_edges=True); me.validate()
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    if col is not None:
        a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
        a.data.foreach_set('color', np.c_[np.clip(col, 0, 1), np.ones(len(col))].astype(np.float32).ravel())
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if mat: me.materials.append(mat)
    return o

def grid_faces(nu, nv, wrap=True):
    i = np.arange(nu if wrap else nu-1); j = np.arange(nv-1); I, J = np.meshgrid(i, j, indexing='ij'); I = I.ravel(); J = J.ravel(); I2 = (I+1) % nu
    return np.c_[I*nv+J, I*nv+J+1, I2*nv+J+1, I2*nv+J][:, ::-1]

def normals(v, f):
    a = v[f[:, 0]]; n = np.cross(v[f[:, 1]]-a, v[f[:, 2]]-a) + (np.cross(v[f[:, 2]]-a, v[f[:, 3]]-a) if f.shape[1] == 4 else 0)
    r = np.zeros_like(v)
    for k in range(f.shape[1]): np.add.at(r, f[:, k], n)
    return r/np.maximum(np.linalg.norm(r, axis=1), 1e-12)[:, None]

def resample(pts, n):
    """Catmull-Rom por los puntos y remuestreo uniforme por longitud de arco."""
    P = np.asarray(pts, float); Q = np.vstack([2*P[0]-P[1], P, 2*P[-1]-P[-2]]); out = []
    for k in range(1, len(Q)-2):
        t = np.linspace(0, 1, 40, endpoint=False)[:, None]; a, b, c, d = Q[k-1:k+3]
        out.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t**2+(-a+3*b-3*c+d)*t**3))
    C = np.vstack(out+[P[-1:]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
    q = np.linspace(0, s[-1], n); return np.c_[np.interp(q, s, C[:, 0]), np.interp(q, s, C[:, 1])]

def revolve(profile, nu, nv):
    pr = resample(profile, nv); pr[:, 0] = np.maximum(pr[:, 0], 1e-4); th = np.linspace(0, 2*np.pi, nu, endpoint=False)
    v = np.stack([np.outer(np.cos(th), pr[:, 0]), np.outer(np.sin(th), pr[:, 0]), np.tile(pr[:, 1], (nu, 1))], -1).reshape(-1, 3)
    f = grid_faces(nu, nv); n = normals(v, f)
    if (n[:, 2]*(v[:, 2]-v[:, 2].mean())).sum() < 0: f = f[:, ::-1]; n = -n
    return v, f, n

def sdf_mesh(fn, lo, hi, res):
    from skimage.measure import marching_cubes
    ax = [np.arange(l, h, res) for l, h in zip(lo, hi)]; G = np.stack(np.meshgrid(*ax, indexing='ij'), -1)
    d = fn(G.reshape(-1, 3)).reshape(G.shape[:3]); v, f, _, _ = marching_cubes(d, 0., spacing=(res,)*3)
    v = v+np.array(lo); n = normals(v, f)
    e = fn(v+n*res)-fn(v-n*res)
    if e.mean() < 0: f = f[:, ::-1]
    return v, f

def smin(a, b, k):
    h = np.clip(.5+.5*(b-a)/k, 0, 1); return b*(1-h)+a*h-k*h*(1-h)

# ------------------------------------------------------------------ materiales
def nodes(name):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); return m, nt, b

def setp(b, **k):
    for a, v in k.items():
        s = b.inputs[a.replace('_', ' ')]
        s.default_value = (*v, 1) if s.type == 'RGBA' and len(v) == 3 else v

def food(name, rough=.5, sss=0., rad=(1, .4, .15), scale=.08, coat=0., coat_rough=.15, bump=.0, bfreq=40., rvar=.0, rfreq=6., cvar=0., spec=.5, transl=0.):
    """Principled con color por vertice, micro-relieve, variacion de brillo y SSS."""
    m, nt, b = nodes(name); L = nt.links; N = nt.nodes
    at = N.new('ShaderNodeVertexColor'); at.layer_name = 'Col'; tc = N.new('ShaderNodeTexCoord'); cs = at.outputs[0]
    if cvar:
        n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = bfreq*.5; n.inputs['Detail'].default_value = 4; L.new(tc.outputs['Object'], n.inputs['Vector'])
        mr = N.new('ShaderNodeMapRange'); mr.inputs[1].default_value = .3; mr.inputs[2].default_value = .7; mr.inputs[3].default_value = 1-cvar; mr.inputs[4].default_value = 1+cvar
        L.new(n.outputs[0], mr.inputs[0]); vm = N.new('ShaderNodeVectorMath'); vm.operation = 'SCALE'; L.new(cs, vm.inputs[0]); L.new(mr.outputs[0], vm.inputs['Scale']); cs = vm.outputs[0]
    L.new(cs, b.inputs['Base Color'])
    setp(b, Roughness=rough, Subsurface_Weight=sss, Subsurface_Radius=rad, Subsurface_Scale=scale, Coat_Weight=coat, Coat_Roughness=coat_rough, Specular_IOR_Level=spec)
    if rvar:
        n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = rfreq; n.inputs['Detail'].default_value = 5; L.new(tc.outputs['Object'], n.inputs['Vector'])
        mr = N.new('ShaderNodeMapRange'); mr.inputs[1].default_value = .35; mr.inputs[2].default_value = .65; mr.inputs[3].default_value = max(.03, rough-rvar); mr.inputs[4].default_value = min(1, rough+rvar)
        L.new(n.outputs[0], mr.inputs[0]); L.new(mr.outputs[0], b.inputs['Roughness'])
    if bump:
        n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = bfreq; n.inputs['Detail'].default_value = 6; n.inputs['Roughness'].default_value = .6; L.new(tc.outputs['Object'], n.inputs['Vector'])
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = min(1, bump*8); bp.inputs['Distance'].default_value = bump*.12
        L.new(n.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
        if coat: L.new(bp.outputs[0], b.inputs['Coat Normal'])
    if transl:
        t = N.new('ShaderNodeBsdfTranslucent'); L.new(cs, t.inputs[0]); mx = N.new('ShaderNodeMixShader'); mx.inputs[0].default_value = transl
        out = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); L.new(b.outputs[0], mx.inputs[1]); L.new(t.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0])
    return m

def plain(name, col, rough=.4, metal=0., coat=0., emit=0., sss=0., bump=0., bfreq=200.):
    m, nt, b = nodes(name); setp(b, Base_Color=col, Roughness=rough, Metallic=metal, Coat_Weight=coat, Coat_Roughness=.08)
    if emit: setp(b, Emission_Color=col, Emission_Strength=emit)
    if sss: setp(b, Subsurface_Weight=sss, Subsurface_Radius=(1, .5, .3), Subsurface_Scale=.05)
    if bump:
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = bfreq; bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .01
        tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m

def glass(name, col=(1, 1, 1), rough=0., ior=1.45, shadow=.9):
    """Vidrio con sombra transparente: evita causticas ruidosas y mantiene el interior luminoso."""
    m, nt, b = nodes(name); N = nt.nodes; L = nt.links; out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
    g = N.new('ShaderNodeBsdfGlass'); g.inputs[0].default_value = (*col, 1); g.inputs['Roughness'].default_value = rough; g.inputs['IOR'].default_value = ior
    t = N.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value = (*[c*shadow for c in col], 1)
    lp = N.new('ShaderNodeLightPath'); mx = N.new('ShaderNodeMixShader'); ad = N.new('ShaderNodeMath'); ad.operation = 'MAXIMUM'
    L.new(lp.outputs['Is Shadow Ray'], ad.inputs[0]); L.new(lp.outputs['Is Diffuse Ray'], ad.inputs[1]); L.new(ad.outputs[0], mx.inputs[0]); L.new(g.outputs[0], mx.inputs[1]); L.new(t.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0]); N.remove(b)
    return m

_M = {}
def M(k):
    if k in _M: return _M[k]
    _M[k] = {
        'bun': lambda: food('bun', .42, .22, (1, .45, .18), .07, coat=.45, coat_rough=.28, bump=.035, bfreq=26, rvar=.1, cvar=.05),
        'sesame': lambda: food('sesame', .38, .4, (1, .7, .4), .03, coat=.2),
        'patty': lambda: food('patty', .46, .06, (1, .3, .15), .04, coat=.55, coat_rough=.18, bump=.10, bfreq=38, rvar=.24, rfreq=9, cvar=.22),
        'cheese': lambda: food('cheese', .34, .5, (1, .5, .08), .09, coat=.3, coat_rough=.2, bump=.008, bfreq=14, rvar=.06),
        'lettuce': lambda: food('lettuce', .36, 0, coat=.25, coat_rough=.15, bump=.05, bfreq=17, transl=.38, cvar=.10),
        'tomato': lambda: food('tomato', .16, .35, (1, .2, .1), .08, coat=.9, coat_rough=.05, bump=.02, bfreq=30, cvar=.08),
        'pickle': lambda: food('pickle', .2, .35, (.6, 1, .2), .06, coat=.8, coat_rough=.07, bump=.03, bfreq=24, cvar=.1),
        'sauce': lambda: food('sauce', .2, .4, (1, .6, .35), .07, coat=.6, coat_rough=.07),
        'fry': lambda: food('fry', .42, .16, (1, .55, .15), .05, coat=.18, coat_rough=.3, bump=.06, bfreq=55, rvar=.15, cvar=.08),
        'nugget': lambda: food('nugget', .5, .10, (1, .5, .15), .05, coat=.18, coat_rough=.3, bump=.05, bfreq=60, rvar=.18, cvar=.16),
    }[k]()
    return _M[k]

# ------------------------------------------------------------------ ingredientes
def bun_top(seed=0):
    v, f, n = revolve([(0, .80), (.28, .785), (.58, .70), (.84, .53), (1.02, .30), (1.06, .16), (1.02, .05), (.95, .01), (.7, 0), (.35, 0), (0, 0)], 420, 300)
    cut = ss(.03, .008, v[:, 2])*ss(-.6, -.95, n[:, 2]); q = v+seed*3.1
    d = .035*fbm(q, 1.1, 2)+.012*fbm(q, 3.2, 2)*(1-cut)
    w = fbm(q*np.array([1, 1, 2.6]), 5, 3); d += .006*w*(1-cut)*ss(.8, .2, n[:, 2])
    por = worley(v, 15, 3)[0]; d -= cut*.03*ss(.55, .1, por); d += cut*.012*fbm(q, 14, 3)
    p = v+n*d[:, None]; t = np.clip(v[:, 2]/.8+.16*fbm(q, 2, 4)+.05*fbm(q, 9, 3), 0, 1)
    c = mix((.76, .41, .13), (.53, .185, .030), ss(.10, .42, t)); c = mix(c, (.36, .092, .012), ss(.42, .92, t)*.9)
    c = mix(c, (.86, .62, .32), ss(.20, .04, t)); c = mix(c, (.33, .09, .015), ss(.25, .6, fbm(q, 6, 4, 3))*.35)
    ct = mix((.90, .72, .42), (.62, .32, .10), ss(-.2, .55, fbm(q, 5, 4))+.35*ss(.75, .95, np.hypot(v[:, 0], v[:, 1])))
    o = mesh_obj('bun_top', p, f, mix(c, ct, cut), M('bun')); sesame(o, p, f, seed); return o

def sesame(parent, p, f, seed, count=230):
    rs = np.random.RandomState(seed+5); nn = normals(p, f)
    th = np.linspace(0, 2*np.pi, 14, endpoint=False); prof = np.array([(1e-3, -1), (.42, -.8), (.62, -.35), (.55, .15), (.32, .62), (.1, .93), (1e-3, 1)])
    sv = np.stack([np.outer(np.cos(th), prof[:, 0]), np.tile(prof[:, 1], (14, 1)), np.outer(np.sin(th), prof[:, 0])*.5], -1).reshape(-1, 3)*.052; sf = grid_faces(14, 7)
    if (normals(sv, sf)*sv).sum() < 0: sf = sf[:, ::-1]
    cand = np.where((nn[:, 2] > .42) & (p[:, 2] > .3))[0]; w = 1/np.maximum(np.hypot(p[cand, 0], p[cand, 1]), .02)**-1; w = w*ss(.36, .62, nn[cand, 2]); w /= w.sum()
    pts = []
    for i in rs.choice(cand, 9000, p=w):
        if all(np.sum((p[i]-p[j])**2) > .080**2 for j in pts): pts.append(i)
        if len(pts) >= count: break
    V = []; F = []; C = []
    for k, i in enumerate(pts):
        z = nn[i]+rs.normal(scale=.12, size=3); z /= np.linalg.norm(z); x = np.cross(z, rs.normal(size=3)); x /= np.linalg.norm(x); y = np.cross(z, x)
        V.append((sv*rs.uniform(.85, 1.15))@np.array([x, y, z])+p[i]+z*.012); F.append(sf+k*len(sv))
        c = np.array((.88, .68, .38))*rs.uniform(.82, 1.06)*np.array([1, rs.uniform(.9, 1), rs.uniform(.75, 1)]); C.append(np.tile(c, (len(sv), 1)))
    o = mesh_obj('sesame', np.vstack(V), np.vstack(F), np.vstack(C), M('sesame')); o.parent = parent; return o

def bun_bottom(seed=0):
    v, f, n = revolve([(0, .34), (.5, .34), (.93, .33), (1.02, .27), (1.05, .17), (1.0, .06), (.9, .01), (.5, 0), (0, 0)], 420, 200)
    cut = ss(.31, .335, v[:, 2])*ss(.6, .95, n[:, 2]); q = v+9+seed
    d = .03*fbm(q, 1.2, 2)+.008*fbm(q*np.array([1, 1, 2.5]), 5, 3)*(1-cut); por = worley(v, 15, 4)[0]; d += -cut*.03*ss(.55, .1, por)+cut*.012*fbm(q, 14, 3)
    t = np.clip((.34-v[:, 2])/.34+.25*fbm(q, 2.5, 4), 0, 1); c = mix((.84, .56, .25), (.56, .22, .045), ss(.1, .85, t))
    ct = mix((.90, .72, .42), (.60, .30, .09), ss(-.2, .5, fbm(q, 5, 4)))
    return mesh_obj('bun_bottom', v+n*d[:, None], f, mix(c, ct, cut), M('bun'))

def patty(seed=0):
    v, f, n = revolve([(0, .27), (.5, .27), (.9, .265), (1.01, .22), (1.045, .135), (1.01, .05), (.9, .005), (.5, 0), (0, 0)], 620, 300)
    q = v+seed*5.7; side = ss(.75, 1., np.hypot(v[:, 0], v[:, 1])); d = .055*fbm(q, 1.7, 3)*(.4+side)
    f1, f2, r = worley(v+.05*np.c_[fbm(q, 4, 2), fbm(q, 4, 2, 4), fbm(q, 4, 2, 8)], 7.5, seed+1); e = f2-f1; keep = ss(-.25, .25, fbm(q, 2.6, 2, 6)); lump = 1-(1-ss(0, .30, e))*(.25+.75*keep); d += (.030*lump+.030*(r-.5)*keep)*(.35+.65*side)
    g1, g2, r2 = worley(v, 24, seed+2); lump2 = ss(0, .45, g2-g1); d += (.011*lump2+.012*(r2-.5))*(.4+.6*keep); d += .020*fbm(q, 9, 4)+.008*fbm(q, 26, 3)
    c = mix((.255, .098, .036), (.145, .049, .019), r); c = mix(c, (.30, .125, .050), .5*r2*lump2); c = mix(c, (.045, .014, .007), (1-lump)*.6); c = mix(c, (.04, .014, .008), (1-lump2)*.35)
    c = mix(c, (.035, .013, .008), ss(.1, .6, fbm(q, 3, 4, 2))*.7*(1-.5*side)); c = mix(c, (.33, .11, .05), side*.22*lump)
    return mesh_obj('patty', v+n*d[:, None], f, c, M('patty'))

def drape(x, y, R, rho=.07, stiff=1.45):
    r = np.hypot(x, y); s = np.maximum(r-R, 0); a = np.minimum(s/rho, stiff); rest = np.maximum(s-rho*stiff, 0)
    rr = np.minimum(r, R)+rho*np.sin(a)+rest*math.cos(stiff); return rr/np.maximum(r, 1e-6), -(rho*(1-np.cos(a))+rest*math.sin(stiff)), s

def cheese(seed=0, side=1.96, R=1.03, melt=0., flat=0.):
    """flat=1 -> loncha plana; melt=0..1 -> goteo progresivo por los bordes."""
    n = 190; a = np.linspace(-1, 1, n); X, Y = np.meshgrid(a, a, indexing='ij'); x = X.ravel()*side/2; y = Y.ravel()*side/2
    k = np.maximum(np.maximum(abs(x), abs(y)), 1e-6); lp = (abs(x)**14+abs(y)**14)**(1/14); x, y = x*k/np.maximum(lp, 1e-6), y*k/np.maximum(lp, 1e-6)
    r = np.hypot(x, y); th = np.arctan2(y, x); q = np.c_[x, y, x*0+seed*3.3]
    if melt:
        g = .5+.5*np.sin(th*7+2.1*np.sin(th*2+seed)+seed); g2 = np.clip(perlin(np.c_[np.cos(th)*2.4, np.sin(th)*2.4, th*0+seed])+.55, 0, 1.3)
        s = ss(.90, 1.15, r); x, y = x*(1+melt*.36*s*g**3*g2), y*(1+melt*.36*s*g**3*g2)
    m, z, s = drape(x, y, R); m = m*(1-flat)+flat; z = z*(1-flat); xx, yy = x*m, y*m
    z = z+.018*fbm(q, 1.5, 2)+.05*flat*np.sin(x*1.6+seed)*np.cos(y*1.3)
    ed = np.clip((side/2-np.maximum(abs(X.ravel()), abs(Y.ravel()))*side/2)/.035, 0, 1); T = .042*np.sqrt(1-(1-ed)**2)+.004+melt*.03*ss(.15, .5, s)
    top = np.c_[xx, yy, z]; f = grid_faces(n, n, False); nn = normals(top, f)
    if nn[:, 2].mean() < 0: f = f[:, ::-1]; nn = -nn
    v = np.vstack([top+nn*T[:, None], top-nn*(T*.6)[:, None]]); c = mix((.98, .50, .035), (.93, .36, .012), ss(-.4, .7, fbm(np.vstack([q, q]), 2, 3)))
    B = np.r_[np.arange(n)*n, (n-1)*n+np.arange(1, n), np.arange(n-2, -1, -1)*n+n-1, np.arange(n-2, 0, -1)]; B2 = np.roll(B, -1); N = n*n
    br = np.c_[B, B2, B2+N, B+N]; cen = v[br].mean(1); no = np.cross(v[br[:, 1]]-v[br[:, 0]], v[br[:, 3]]-v[br[:, 0]])
    if (no[:, :2]*cen[:, :2]).sum() < 0: br = br[:, ::-1]
    return mesh_obj('cheese', v, np.vstack([f, f[:, ::-1]+N, br]), c, M('cheese'))

def lettuce(seed=0, R=1.2, amp=1.):
    nu, nv = 900, 90; th = np.linspace(0, 2*np.pi, nu, endpoint=False); t = np.linspace(0, 1, nv); T, S = np.meshgrid(th, t, indexing='ij'); T = T.ravel(); S = S.ravel()
    circ = lambda f, s: perlin(np.c_[np.cos(T)*f, np.sin(T)*f, T*0+s+seed*7.7]); e = S**2.2
    edge = R*(1+.10*circ(1.3, 1)+.05*circ(4, 2)+.03*circ(12, 3)); r = .12+(edge-.12)*S
    z = e*amp*(.17*circ(2.6, 5)+.15*circ(5.5, 6)+.075*circ(12, 7)*S+.035*circ(27, 8)*S**3); z += .02*fbm(np.c_[r*np.cos(T), r*np.sin(T), T*0+seed], 4, 3)-.10*S**3*amp
    T2 = T+e*(.09*circ(6, 9)+.035*circ(18, 10)); r = r+e*.05*circ(9, 11)
    v = np.c_[r*np.cos(T2), r*np.sin(T2), z]; f = grid_faces(nu, nv); nn = normals(v, f)
    if nn[:, 2].mean() < 0: f = f[:, ::-1]
    ve = abs(np.sin(T*9+3*circ(2, 12)+2.5*S)); vein = ss(.16, 0, ve)*(1-S*.6)
    c = mix((.70, .80, .36), (.27, .52, .055), ss(.25, .85, S+.12*fbm(v, 5, 3))); c = mix(c, (.12, .33, .022), ss(.80, 1., S+.1*circ(14, 13))*.75); c = mix(c, (.80, .88, .52), vein*.6)
    o = mesh_obj('lettuce', v, f, c, M('lettuce')); md = o.modifiers.new('s', 'SOLIDIFY'); md.thickness = .012; return o

def tomato(seed=0, R=.62):
    v, f, n = revolve([(0, .10), (R*.6, .10), (R*.96, .098), (R*1.0, .05), (R*.96, .002), (R*.6, 0), (0, 0)], 300, 220)
    r = np.hypot(v[:, 0], v[:, 1])/R; th = np.arctan2(v[:, 1], v[:, 0]); k = 6; a = (th*k/(2*np.pi)+.12*np.sin(th*2+seed)+.5) % 1-.5
    loc = ss(.40, .30, abs(a)+.05*fbm(v, 6, 2, seed))*ss(.24, .34, r)*ss(.84, .76, r); flat = (abs(n[:, 2]) > .8)
    c = mix((.72, .085, .030), (.80, .17, .07), .5+.5*np.sin(r*30)*.3); c = mix(c, (.60, .10, .012), loc*.8); c = mix(c, (.55, .015, .008), ss(.90, .97, r)); c = mix(c, (.86, .35, .20), ss(.22, .05, r)*.6)
    w1, _, wr = worley(v, 13, seed); seed_m = loc*ss(.34, .24, w1)*(wr > .35); c = mix(c, (.88, .62, .25), seed_m*.9); d = (-.022*loc+.022*seed_m)*flat+.012*fbm(v+seed, 2, 3)
    return mesh_obj('tomato', v+n*d[:, None], f, c, M('tomato'))

def pickle(seed=0, R=.30):
    v, f, n = revolve([(0, .055), (R*.7, .055), (R*.97, .05), (R, .028), (R*.97, .004), (R*.7, 0), (0, 0)], 200, 90); r = np.hypot(v[:, 0], v[:, 1])/R; th = np.arctan2(v[:, 1], v[:, 0])
    c = mix((.50, .53, .13), (.36, .42, .06), ss(.2, .7, r)); c = mix(c, (.09, .17, .02), ss(.86, .97, r)); w1, _, _ = worley(v, 22, seed); c = mix(c, (.70, .70, .30), ss(.3, .15, w1)*(r < .6)*.7)
    v = v+n*(.012*fbm(v+seed, 5, 3))[:, None]; v[:, 2] += .018*np.sin(th*2+seed)*r**2+.010*np.sin(v[:, 0]*70)*(r < 1.1); return mesh_obj('pickle', v, f, c, M('pickle'))

def sauce(seed=0, R=.92, drips=7):
    rs = np.random.RandomState(seed+3); a = np.sort(rs.uniform(0, 2*np.pi, drips)); L = rs.uniform(.05, .26, drips); W = rs.uniform(.045, .075, drips); RR = 1.03
    def fn(p):
        th = np.arctan2(p[:, 1], p[:, 0]); r = np.hypot(p[:, 0], p[:, 1]); e = R*(1+.06*np.sin(th*3+seed)+.05*np.sin(th*7+1)); dx = r-e; dz = abs(p[:, 2])-.018
        d = np.hypot(np.maximum(dx, 0), np.maximum(dz, 0))+np.minimum(np.maximum(dx, dz), 0)-.028-.012*np.sin(p[:, 0]*6+1)*np.cos(p[:, 1]*5)
        for A, l, w in zip(a, L, W):
            u = np.array([math.cos(A), math.sin(A), 0]); P = np.array([u*(R-.1), u*RR, u*(RR+.03)-np.array([0, 0, .06]), u*(RR+.035)-np.array([0, 0, .06+l])])
            for i in range(3):
                pa = p-P[i]; ba = P[i+1]-P[i]; h = np.clip(pa@ba/(ba@ba), 0, 1); d = smin(d, np.linalg.norm(pa-h[:, None]*ba, axis=1)-w*(.8 if i < 2 else .62+.35*h**3), .05)
        return d
    v, f = sdf_mesh(fn, (-1.3, -1.3, -.5), (1.3, 1.3, .12), .016); q = v+seed
    return mesh_obj('sauce', v, f, mix((.93, .60, .34), (.88, .47, .22), ss(-.3, .5, fbm(q, 2, 3))), M('sauce'))

def fry(seed=0, L=None):
    rs = np.random.RandomState(seed+40); L = L or rs.uniform(1.35, 2.2); w = rs.uniform(.082, .10); nu, nv = 72, 150
    th = np.linspace(0, 2*np.pi, nu, endpoint=False); c, s = np.cos(th), np.sin(th); e = .30; X = np.sign(c)*abs(c)**e; Y = np.sign(s)*abs(s)**e; k = 1/np.maximum(1, (abs(X)**8+abs(Y)**8)**(1/8)); X *= k; Y *= k
    t = np.linspace(-1, 1, nv); cap = (1-abs(np.clip((abs(t)-.955)/.045, 0, 1))**3)**(1/2.5); cap[[0, -1]] = 1e-3
    v = np.stack([np.outer(X, cap)*w, np.outer(Y, cap)*w*rs.uniform(.9, 1.1), np.tile(t*L/2, (nu, 1))], -1).reshape(-1, 3); f = grid_faces(nu, nv); n = normals(v, f)
    if (n[:, :2]*v[:, :2]).sum() < 0: f = f[:, ::-1]; n = -n
    q = v+seed*2.7; b1, b2, br = worley(v, 11, seed); d = .007*fbm(q, 3, 3)+.005*fbm(q, 13, 3)+.007*ss(.5, .15, b1)*(br > .72); p = v+n*d[:, None]
    z = p[:, 2]/L; p[:, 0] += rs.uniform(-.16, .16)*(z*2)**2*L*.4+.02*np.sin(z*7+seed); p[:, 1] += rs.uniform(-.08, .08)*(z*2)**2*L*.4
    ed = np.repeat(ss(.72, 1., np.minimum(abs(X), abs(Y))), nv); tip = ss(.42, .5, abs(z)); br_ = np.clip(.55*ed*(.6+fbm(q, 5, 3))+.75*tip+.35*ss(.1, .6, fbm(q, 3, 4, 2)), 0, 1)
    col = mix((.92, .55, .10), (.84, .39, .040), ss(-.4, .4, fbm(q, 4, 3, 5))); col = mix(col, (.50, .165, .016), br_*.85)
    return mesh_obj('fry', p, f, col, M('fry'))

def nugget(seed=0):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=7, radius=1); o = bpy.context.object; me = o.data; v = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3).astype(float)
    f = np.empty(len(me.polygons)*3, np.int32); me.polygons.foreach_get('vertices', f); f = f.reshape(-1, 3); bpy.data.objects.remove(o)
    n0 = v.copy(); sc = [(.62, .46, .23), (.54, .50, .24), (.70, .40, .24), (.56, .44, .26)][seed % 4]; q = n0+seed*4.4; p = n0*(1+.20*fbm(q, 1.1, 2)+.05*fbm(q, 3, 2))[:, None]
    p = np.sign(p)*abs(p)**np.array([.92, .92, .8])*np.array(sc); n = normals(p, f)
    if (n*p).sum() < 0: n = -n
    f1, f2, r = worley(p, 17, seed); l = ss(0, .5, f2-f1); g1, g2, r2 = worley(p, 42, seed+9); l2 = ss(0, .5, g2-g1)
    f3, f4, r3 = worley(p, 26, seed+4); l3 = ss(0, .55, f4-f3); d = .016*l*r+.013*l3*r3+.007*l2*r2+.014*fbm(q, 2.2, 2)
    c = mix((.80, .40, .075), (.66, .265, .036), r); c = mix(c, (.90, .56, .17), l3*r3*.5); c = mix(c, (.42, .135, .016), (1-l)*.35+(1-l3)*.25); c = mix(c, (.50, .17, .02), ss(.0, .6, fbm(q, 2., 3, 2))*.45)
    return mesh_obj('nugget', p+n*d[:, None], f, c, M('nugget'))

def empty(name, parent=None, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(o); o.location = loc; o.parent = parent; return o

STACK = [('bun_bottom', 0), ('sauce_a', .37), ('lettuce_b', .43), ('patty_a', .50), ('cheese_a', .815), ('patty_b', .85), ('cheese_b', 1.165), ('pickles', 1.19), ('tomatoes', 1.24), ('lettuce_a', 1.36), ('sauce_b', 1.46), ('bun_top', 1.47)]
def burger(seed=0, parent=None):
    """Devuelve (raiz, {pieza: objeto}); cada pieza es animable por separado."""
    root = empty('burger', parent); P = {}
    P['bun_bottom'] = bun_bottom(seed); P['sauce_a'] = sauce(seed+1, .93, 6); P['lettuce_b'] = lettuce(seed+4, 1.13, .55); P['patty_a'] = patty(seed); P['cheese_a'] = cheese(seed); P['patty_b'] = patty(seed+3); P['cheese_b'] = cheese(seed+2)
    k = P['pickles'] = empty('pickles')
    for i, (x, y) in enumerate([(.55, .4), (-.5, .52), (-.45, -.5), (.6, -.42), (0, 0)]): o = pickle(i+seed); o.parent = k; o.location = (x, y, 0); o.rotation_euler[2] = i*1.3
    k = P['tomatoes'] = empty('tomatoes')
    for i, (x, y, a) in enumerate([(-.40, -.18, .03), (.42, -.12, -.03), (.02, .47, .05)]): o = tomato(i+seed, .60); o.parent = k; o.location = (x, y, .018*i); o.rotation_euler = (a, a*.7, i*1.1)
    P['lettuce_a'] = lettuce(seed+1, 1.24, .9); P['sauce_b'] = sauce(seed+5, .86, 5); P['bun_top'] = bun_top(seed)
    for (nme, z) in STACK: P[nme].parent = root; P[nme].location = (0, 0, z)
    P['cheese_a'].rotation_euler[2] = .35; P['cheese_b'].rotation_euler[2] = 1.05; P['patty_b'].rotation_euler[2] = 2.
    return root, P

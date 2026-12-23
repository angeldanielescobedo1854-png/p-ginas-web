"""Construye el valle en Blender y lo renderiza con Cycles.

Uso:  python escena.py --cielo cielo_8k.jpg --salida salida [--ancho 1280] [--muestras 48]
                       [--blend valle.blend] [--sin-render]
Requiere:  pip install bpy numpy
"""
import argparse
import math
import os
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from color import K
from terreno import DURACION, FPS, RAFAGAS, RUMBO, altura

ap = argparse.ArgumentParser()
ap.add_argument("--cielo", required=True)
ap.add_argument("--salida", default="salida")
ap.add_argument("--ancho", type=int, default=960)
ap.add_argument("--muestras", type=int, default=48)
ap.add_argument("--densidad", type=float, default=1.0)
ap.add_argument("--blend")
ap.add_argument("--cuadros", help="rango para la animación, p. ej. 1-120 o 1-120:10")
ap.add_argument("--recorte", action="store_true", help="omite el pasto que la cámara no ve (más rápido)")
ap.add_argument("--sin-render", action="store_true")
A = ap.parse_args()

rng = np.random.default_rng(7)
t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
esc = bpy.context.scene

# ------------------------------------------------------------------ utilidades


def malla(nombre, verts, caras, tinte=None, suave=True):
    """Crea una malla a partir de arreglos numpy. caras: (n, 3|4)."""
    me = bpy.data.meshes.new(nombre)
    n, k = caras.shape
    me.vertices.add(len(verts))
    me.vertices.foreach_set("co", np.asarray(verts, np.float32).ravel())
    me.loops.add(n * k)
    me.loops.foreach_set("vertex_index", caras.astype(np.int32).ravel())
    me.polygons.add(n)
    me.polygons.foreach_set("loop_start", np.arange(0, n * k, k, dtype=np.int32))
    if suave:
        me.shade_smooth()
    if tinte is not None:
        at = me.attributes.new("tinte", "FLOAT_COLOR", "POINT")
        at.data.foreach_set("color", np.asarray(tinte, np.float32).ravel())
    me.update()
    me.validate()
    return me


class Nodos:
    """Atajo para armar materiales."""

    def __init__(self, arbol):
        self.t = arbol
        self.t.nodes.clear()

    def __call__(self, tipo, ent=None, **props):
        n = self.t.nodes.new(tipo)
        for k, v in props.items():
            setattr(n, k, v)
        for k, v in (ent or {}).items():
            s = n.inputs[k]
            if isinstance(v, bpy.types.NodeSocket):
                self.t.links.new(v, s)
            else:
                s.default_value = v
        return n


def mezcla(N, fac, a, b, modo="MIX"):
    m = N("ShaderNodeMix", data_type="RGBA", blend_type=modo)
    for i, v in ((0, fac), (6, a), (7, b)):
        s = m.inputs[i]
        if isinstance(v, bpy.types.NodeSocket):
            N.t.links.new(v, s)
        else:
            s.default_value = v if i == 0 else (*v, 1)
    return m.outputs[2]


BRUMA = (0.50, 0.62, 0.80)


def con_bruma(N, shader, escala=5200):
    """Perspectiva aérea: lo lejano se tiñe del color del horizonte."""
    d = N("ShaderNodeCameraData").outputs["View Distance"]
    e = N("ShaderNodeMath", {0: d, 1: -1 / escala}, operation="MULTIPLY").outputs[0]
    f = N("ShaderNodeMath", {0: e}, operation="EXPONENT").outputs[0]
    f = N("ShaderNodeMath", {0: 1.0, 1: f}, operation="SUBTRACT").outputs[0]
    cam = N("ShaderNodeLightPath").outputs["Is Camera Ray"]
    f = N("ShaderNodeMath", {0: f, 1: cam}, operation="MULTIPLY").outputs[0]
    em = N("ShaderNodeEmission", {"Color": (*BRUMA, 1), "Strength": 0.62}).outputs[0]
    return N("ShaderNodeMixShader", {0: f, 1: shader, 2: em}).outputs[0]


def manchas(N, pos, escala, detalle=3.0):
    return N("ShaderNodeTexNoise", {"Vector": pos, "Scale": escala, "Detail": detalle}).outputs[0]


def rango(N, v, a, b, c=0.0, d=1.0):
    return N("ShaderNodeMapRange", {0: v, 1: a, 2: b, 3: c, 4: d}, interpolation_type="SMOOTHSTEP").outputs[0]


# ------------------------------------------------------------------ materiales

VERDE_BASE = (0.018, 0.050, 0.008)
VERDE_MEDIO = (0.060, 0.138, 0.018)
VERDE_PUNTA = (0.165, 0.275, 0.045)
VERDE_FRIO = (0.036, 0.108, 0.026)
VERDE_LUZ = (0.235, 0.325, 0.055)
PAJA = (0.42, 0.35, 0.15)

m_pasto = bpy.data.materials.new("Pasto")
m_pasto.use_nodes = True
N = Nodos(m_pasto.node_tree)
at = N("ShaderNodeAttribute", attribute_name="tinte").outputs["Color"]
sep = N("ShaderNodeSeparateColor", {0: at})
t_, azar, tipo = sep.outputs[0], sep.outputs[1], sep.outputs[2]
pos = N("ShaderNodeNewGeometry").outputs["Position"]
col = mezcla(N, rango(N, t_, 0.0, 0.45), VERDE_BASE, VERDE_MEDIO)
col = mezcla(N, rango(N, t_, 0.35, 1.0), col, VERDE_PUNTA)
fr = N("ShaderNodeMath", {0: rango(N, azar, 0.45, 1.0), 1: 0.65}, operation="MULTIPLY").outputs[0]
col = mezcla(N, fr, col, VERDE_FRIO)
gr = N("ShaderNodeMath", {0: rango(N, manchas(N, pos, 0.055), 0.42, 0.68), 1: 0.5}, operation="MULTIPLY").outputs[0]
gr = N("ShaderNodeMath", {0: gr, 1: rango(N, t_, 0.1, 0.8)}, operation="MULTIPLY").outputs[0]
col = mezcla(N, gr, col, VERDE_LUZ)
br = rango(N, manchas(N, pos, 0.31, 2.0), 0.3, 0.72, 0.72, 1.25)
hsv = N("ShaderNodeHueSaturation", {"Value": br, "Color": col}).outputs[0]
col = mezcla(N, tipo, hsv, PAJA)
p = N("ShaderNodeBsdfPrincipled", {"Base Color": col, "Roughness": 0.42, "Specular IOR Level": 0.38}).outputs[0]
ct = mezcla(N, 1.0, col, (1.25, 1.30, 0.55), "MULTIPLY")
tr = N("ShaderNodeBsdfTranslucent", {"Color": ct}).outputs[0]
sh = N("ShaderNodeMixShader", {0: 0.42, 1: p, 2: tr}).outputs[0]
N("ShaderNodeOutputMaterial", {0: con_bruma(N, sh)})

m_suelo = bpy.data.materials.new("Suelo")
m_suelo.use_nodes = True
N = Nodos(m_suelo.node_tree)
pos = N("ShaderNodeNewGeometry").outputs["Position"]
dist = N("ShaderNodeVectorMath", {0: pos}, operation="LENGTH").outputs["Value"]
cerca = mezcla(N, manchas(N, pos, 9.0, 6.0), (0.012, 0.022, 0.006), (0.040, 0.060, 0.016))
lejos = mezcla(N, rango(N, manchas(N, pos, 0.018, 8.0), 0.38, 0.64), (0.050, 0.118, 0.020), (0.125, 0.215, 0.042))
lejos = mezcla(N, rango(N, manchas(N, pos, 0.9, 6.0), 0.35, 0.75, 0.0, 0.55), lejos, (0.040, 0.095, 0.016))
monte = rango(N, manchas(N, pos, 0.0065, 10.0), 0.53, 0.60)          # manchones de arboleda
monte = N("ShaderNodeMath", {0: monte, 1: rango(N, dist, 420, 800, 0, 0.9)}, operation="MULTIPLY").outputs[0]
lejos = mezcla(N, monte, lejos, (0.018, 0.045, 0.014))
col = mezcla(N, rango(N, dist, 45, 190), cerca, lejos)
bh = N("ShaderNodeBump", {"Height": manchas(N, pos, 1.6, 8.0), "Strength": 0.7, "Distance": 0.35}).outputs[0]
p = N("ShaderNodeBsdfPrincipled", {"Base Color": col, "Roughness": 0.95, "Specular IOR Level": 0.1, "Normal": bh}).outputs[0]
N("ShaderNodeOutputMaterial", {0: con_bruma(N, p)})

# ------------------------------------------------------------------ terreno

R = np.concatenate([np.linspace(0.3, 12, 40), np.geomspace(12.4, 3200, 300)])
NA = 900
th = np.linspace(0, 2 * np.pi, NA, endpoint=False)
rr, tt = np.meshgrid(R, th, indexing="ij")
X, Y = rr * np.sin(tt), rr * np.cos(tt)
V = np.stack([X, Y, altura(X, Y)], -1).reshape(-1, 3)
V = np.vstack([V, [0, 0, float(altura(0, 0))]])
i, j = np.meshgrid(np.arange(len(R) - 1), np.arange(NA), indexing="ij")
j2 = (j + 1) % NA
F = np.stack([i * NA + j, i * NA + j2, (i + 1) * NA + j2, (i + 1) * NA + j], -1).reshape(-1, 4)[:, ::-1]
terreno = bpy.data.objects.new("Terreno", malla("Terreno", V, F))
tapa = bpy.data.objects.new("Terreno_centro", malla("Terreno_centro",
    np.vstack([V[:NA], V[-1:]]), np.stack([np.full(NA, NA), (np.arange(NA) + 1) % NA, np.arange(NA)], -1)))
for o in (terreno, tapa):
    o.data.materials.append(m_suelo)
    esc.collection.objects.link(o)

# ------------------------------------------------------------------ matas de pasto


def mata(nombre, hojas, radio, alto, ancho, segs, curva, secas=0.025, espigas=0):
    """Una mata: hojas curvas, afiladas y con pliegue central."""
    vs, fs, ts = [], [], []
    base = 0
    for h in range(hojas + espigas):
        espiga = h >= hojas
        a, r = rng.uniform(0, 2 * np.pi), radio * math.sqrt(rng.random())
        p0 = np.array([r * math.cos(a), r * math.sin(a), -0.02])
        L = rng.uniform(*alto) * (1.35 if espiga else 1)
        w = rng.uniform(*ancho) * (0.35 if espiga else 1)
        giro = a + rng.normal(0, 0.9)
        d = np.array([math.cos(giro), math.sin(giro), 0])
        lado = np.array([-d[1], d[0], 0])
        inc = abs(rng.normal(0.10, 0.12))
        cur = abs(rng.normal(curva, curva * 0.5)) * (0.45 if espiga else 1)
        s = np.linspace(0, 1, segs + 1)
        ang = inc + cur * s ** 1.6
        ds = L / segs
        px = np.concatenate([[0], np.cumsum(np.sin(ang[:-1]) * ds)])
        pz = np.concatenate([[0], np.cumsum(np.cos(ang[:-1]) * ds)])
        centro = p0 + px[:, None] * d + pz[:, None] * np.array([0, 0, 1])
        perfil = (0.55 + 0.45 * np.minimum(s / 0.3, 1)) * (1 - np.clip((s - 0.35) / 0.65, 0, 1) ** 1.7)
        torsion = rng.normal(0, 0.7) * s
        lat = np.cos(torsion)[:, None] * lado + np.sin(torsion)[:, None] * d
        if espiga:                              # la punta se ensancha en una espiga
            perfil = 0.8 + 2.4 * np.exp(-((s - 0.90) / 0.07) ** 2)
        an = (w * 0.5 * np.maximum(perfil, 0.04))[:, None] * lat
        nor = np.stack([-np.cos(ang)[:, None] * d + np.sin(ang)[:, None] * np.array([0, 0, 1])], 0)[0]
        fondo = centro - nor * (w * 0.22 * perfil)[:, None]
        vs.append(np.stack([centro - an, fondo, centro + an], 1).reshape(-1, 3))
        k = np.arange(segs)[:, None] * 3 + base
        fs.append(np.concatenate([k + [0, 1, 4, 3], k + [1, 2, 5, 4]]))
        seca = 1.0 if rng.random() < secas else 0.0
        tip = np.full(segs + 1, seca * rng.uniform(0.45, 0.9))
        tip = np.maximum(tip, np.clip((s - 0.88) / 0.12, 0, 1) * rng.uniform(0, 0.45))
        if espiga:
            tip = np.clip((s - 0.55) / 0.3, 0, 1) * 0.62
        q = np.stack([s, np.full_like(s, rng.random()), tip, np.ones_like(s)], -1)
        ts.append(np.repeat(q, 3, 0))
        base += 3 * (segs + 1)
    me = malla(nombre, np.vstack(vs), np.vstack(fs), np.vstack(ts))
    me.materials.append(m_pasto)
    return me


def coleccion(nombre, mallas):
    c = bpy.data.collections.new(nombre)
    for k, me in enumerate(mallas):
        c.objects.link(bpy.data.objects.new(f"{nombre}_{k:02d}", me))
    return c


cerca = coleccion("Mata_cerca", [
    mata(f"cerca{k}", 34, 0.10, (0.16, 0.44), (0.0035, 0.0075), 9, 1.15, espigas=(1 if k % 7 == 0 else 0)) for k in range(14)])
media = coleccion("Mata_media", [
    mata(f"media{k}", 60, 0.24, (0.18, 0.46), (0.006, 0.011), 5, 1.05, espigas=(1 if k % 4 == 0 else 0)) for k in range(10)])
lejana = coleccion("Mata_lejana", [
    mata(f"lejana{k}", 110, 0.75, (0.20, 0.50), (0.018, 0.034), 3, 0.95) for k in range(8)])


def ondulacion(x, y):
    """Variación suave de altura del pasto, como si el viento lo peinara."""
    return (np.sin(x * 0.9 + 1.7 * np.sin(y * 0.37)) * np.sin(y * 0.71 + 1.3 * np.sin(x * 0.43))
            + 0.6 * np.sin(x * 0.23 + y * 0.31 + 1.0))


def seno(M, fase):
    return M("ShaderNodeMath", {0: fase}, operation="SINE").outputs[0]


def op(M, tipo, a, b, c=None):
    return M("ShaderNodeMath", {0: a, 1: b, **({} if c is None else {2: c})}, operation=tipo).outputs[0]


def ciclo(M):
    """0 → 2π a lo largo del bucle."""
    cuadro = M("GeometryNodeInputSceneTime").outputs["Frame"]
    return op(M, "MULTIPLY", op(M, "SUBTRACT", cuadro, 1.0), 2 * math.pi / (DURACION * FPS))


def viento(M, azar_):
    """Inclinación (radianes) de cada mata: brisa constante + ráfagas que recorren el valle."""
    tau = ciclo(M)
    q = M("ShaderNodeSeparateXYZ", {0: M("GeometryNodeInputPosition").outputs[0]}).outputs
    # frentes de ráfaga curvos, no líneas rectas
    x = op(M, "MULTIPLY_ADD", seno(M, op(M, "MULTIPLY", q[1], 0.33)), 1.3, q[0])
    y = op(M, "MULTIPLY_ADD", seno(M, op(M, "MULTIPLY", q[0], 0.41)), 0.9, q[1])
    suma = 0.0
    for L, desvio, n, fase, amp in RAFAGAS:
        k, a = 2 * math.pi / L, RUMBO + desvio
        f = op(M, "ADD", op(M, "MULTIPLY", x, k * math.cos(a)), op(M, "MULTIPLY", y, k * math.sin(a)))
        f = op(M, "ADD", op(M, "SUBTRACT", f, op(M, "MULTIPLY", tau, float(n))), fase)
        suma = op(M, "MULTIPLY_ADD", seno(M, f), amp, suma)
    g = M("ShaderNodeMapRange", {0: suma, 1: -0.55, 2: 0.85, 3: 0.03, 4: 0.235}, interpolation_type="SMOOTHSTEP").outputs[0]
    # cada mata responde distinto y tiembla más cuando la ráfaga la dobla
    g = op(M, "MULTIPLY", g, op(M, "MULTIPLY_ADD", azar_, 0.5, 0.75))
    n = op(M, "ADD", M("ShaderNodeMath", {0: op(M, "MULTIPLY", azar_, 5.0)}, operation="FLOOR").outputs[0], 3.0)
    t = seno(M, op(M, "MULTIPLY_ADD", tau, n, op(M, "MULTIPLY", azar_, 97.0)))
    return op(M, "MULTIPLY_ADD", t, op(M, "MULTIPLY_ADD", g, 0.10, 0.006), g)


def aleteo(ob, amp):
    """Flexión propia de cada hoja: la punta se mueve, la base no."""
    g = bpy.data.node_groups.new("Aleteo", "GeometryNodeTree")
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    M = Nodos(g)
    ent = M("NodeGroupInput").outputs[0]
    c = M("FunctionNodeSeparateColor", {0: M("GeometryNodeInputNamedAttribute", {"Name": "tinte"}, data_type="FLOAT_COLOR").outputs[0]}).outputs
    tau = ciclo(M)
    n = op(M, "ADD", M("ShaderNodeMath", {0: op(M, "MULTIPLY", c[1], 4.0)}, operation="FLOOR").outputs[0], 2.0)
    f = op(M, "MULTIPLY_ADD", tau, n, op(M, "MULTIPLY", c[1], 211.0))
    a = op(M, "MULTIPLY", op(M, "POWER", c[0], 2.0), amp)
    dx = op(M, "MULTIPLY", seno(M, f), a)
    dy = op(M, "MULTIPLY", seno(M, op(M, "ADD", f, 1.9)), op(M, "MULTIPLY", a, 0.6))
    v = M("ShaderNodeCombineXYZ", {0: dx, 1: dy}).outputs[0]
    M("NodeGroupOutput", {0: M("GeometryNodeSetPosition", {"Geometry": ent, "Offset": v}).outputs[0]})
    ob.modifiers.new("Aleteo", "NODES").node_group = g


def plantar(x, y, col, nombre, s=None, mueve=True):
    """Coloca instancias de una colección sobre el terreno con nodos de geometría."""
    n = len(x)
    if s is None:
        s = rng.uniform(0.6, 1.25, n)
    # el azar se sortea antes de recortar: la imagen es idéntica con o sin --recorte
    rot = np.stack([rng.normal(0.05, 0.09, n), rng.normal(0.12, 0.09, n), rng.uniform(0, 2 * np.pi, n)], -1)
    cual = rng.integers(0, len(col.objects), n)
    az = np.random.default_rng(n).random(n)
    if A.recorte:
        ok = (y > -1.5) & (np.abs(x) < 0.74 * np.maximum(y, 0) + 2.5)
        x, y, s, rot, cual, az = x[ok], y[ok], s[ok], rot[ok], cual[ok], az[ok]
        n = len(x)
    me = bpy.data.meshes.new(nombre)
    me.vertices.add(n)
    me.vertices.foreach_set("co", np.stack([x, y, altura(x, y)], -1).astype(np.float32).ravel())
    me.attributes.new("giro", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", rot.astype(np.float32).ravel())
    me.attributes.new("escala", "FLOAT", "POINT").data.foreach_set("value", s.astype(np.float32))
    me.attributes.new("cual", "INT", "POINT").data.foreach_set("value", cual.astype(np.int32))
    me.attributes.new("azar", "FLOAT", "POINT").data.foreach_set("value", az.astype(np.float32))
    ob = bpy.data.objects.new(nombre, me)
    esc.collection.objects.link(ob)
    g = bpy.data.node_groups.new(nombre, "GeometryNodeTree")
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    M = Nodos(g)
    ent = M("NodeGroupInput").outputs[0]

    def atr(nm, tp):
        return M("GeometryNodeInputNamedAttribute", {"Name": nm}, data_type=tp).outputs[0]
    ci = M("GeometryNodeCollectionInfo", {"Collection": col, "Separate Children": True, "Reset Children": True}).outputs[0]
    pts = M("GeometryNodeMeshToPoints", {"Mesh": ent}).outputs[0]
    rt = M("FunctionNodeEulerToRotation", {0: atr("giro", "FLOAT_VECTOR")}).outputs[0]
    if mueve:
        eje = (-math.sin(RUMBO), math.cos(RUMBO), 0.0)
        giro_v = M("FunctionNodeAxisAngleToRotation", {"Axis": eje, "Angle": viento(M, atr("azar", "FLOAT"))}).outputs[0]
        rt = M("FunctionNodeRotateRotation", {0: rt, 1: giro_v}, rotation_space="GLOBAL").outputs[0]
    ins = M("GeometryNodeInstanceOnPoints", {"Points": pts, "Instance": ci, "Pick Instance": True,
            "Instance Index": atr("cual", "INT"), "Rotation": rt, "Scale": atr("escala", "FLOAT")}).outputs[0]
    M("NodeGroupOutput", {0: ins})
    ob.modifiers.new("Sembrar", "NODES").node_group = g
    print(f"  {nombre}: {n} instancias", flush=True)


def sembrar(nombre, col, r0, r1, dens, esc_, apertura=math.pi):
    area = apertura * (r1 ** 2 - r0 ** 2)
    n = int(area * dens * A.densidad)
    r = np.sqrt(rng.uniform(r0 ** 2, r1 ** 2, n))
    a = rng.uniform(-apertura, apertura, n)
    # transición gradual entre niveles de detalle
    x, y = r * np.sin(a), r * np.cos(a)
    s = rng.uniform(*esc_, n) * (1 + 0.17 * ondulacion(x, y))
    if r0 < 1:                                   # claro pequeño alrededor de la cámara
        ok = r > 0.55
        s = s * np.clip(0.55 + 0.45 * (r - 0.5) / 2.2, 0.5, 1)
        x, y, s = x[ok], y[ok], s[ok]
    plantar(x, y, col, nombre, s)


for ob in cerca.objects:
    aleteo(ob, 0.030)
for ob in media.objects:
    aleteo(ob, 0.030)

sembrar("Pasto_cerca", cerca, 0.0, 34, 70, (0.75, 1.25))
sembrar("Pasto_medio", media, 32, 100, 17, (0.8, 1.3))
sembrar("Pasto_lejano", lejana, 94, 330, 1.7, (0.8, 1.35), math.radians(62))

# ------------------------------------------------------------------ árboles lejanos

m_arbol = bpy.data.materials.new("Follaje")
m_arbol.use_nodes = True
N = Nodos(m_arbol.node_tree)
az = N("ShaderNodeObjectInfo").outputs["Random"]
col = mezcla(N, az, (0.022, 0.058, 0.014), (0.060, 0.115, 0.024))
sh = N("ShaderNodeMixShader", {0: 0.25, 1: N("ShaderNodeBsdfDiffuse", {"Color": col}).outputs[0],
                               2: N("ShaderNodeBsdfTranslucent", {"Color": col}).outputs[0]}).outputs[0]
N("ShaderNodeOutputMaterial", {0: con_bruma(N, sh)})


def arbol(nombre):
    """Copa formada por miles de hojitas repartidas en varios lóbulos."""
    alto = rng.uniform(6, 10)
    cen = np.stack([rng.normal(0, 0.20, 13) * alto, rng.normal(0, 0.20, 13) * alto, rng.uniform(0.22, 0.85, 13) * alto], -1)
    rad = rng.uniform(0.13, 0.23, 13) * alto * (1.15 - 0.5 * cen[:, 2] / alto)
    k = rng.integers(0, 13, 5200)
    d = rng.normal(size=(5200, 3))
    d /= np.linalg.norm(d, axis=1)[:, None]
    q = cen[k] + d * (rad[k] * rng.uniform(0.7, 1.08, 5200))[:, None]
    u = np.cross(d, rng.normal(size=(5200, 3)))
    u /= np.linalg.norm(u, axis=1)[:, None]
    v = np.cross(d, u) + d * rng.uniform(-0.6, 0.6, (5200, 1))
    e = rng.uniform(0.10, 0.24, (5200, 1))
    P = np.stack([q - u * e, q - v * e, q + u * e, q + v * e], 1).reshape(-1, 3)
    me = malla(nombre, P, np.arange(20800).reshape(-1, 4), suave=False)
    me.materials.append(m_arbol)
    return me


arboles = coleccion("Arbol", [arbol(f"arbol{k}") for k in range(6)])
ra, aa = np.sqrt(rng.uniform(330 ** 2, 1500 ** 2, 60000)), rng.uniform(-0.9, 0.9, 60000)
xa, ya = ra * np.sin(aa), ra * np.cos(aa)
grupo = (np.sin(xa * 0.021 + 2 * np.sin(ya * 0.008)) + np.sin(ya * 0.017 + 1.6 * np.sin(xa * 0.011) + 1) + 0.6 * np.sin(xa * 0.063 + ya * 0.05))
ok = (grupo > 1.35) | (rng.random(60000) < 0.004)
plantar(xa[ok], ya[ok], arboles, "Arboles", mueve=False)

# ------------------------------------------------------------------ luz, cielo, cámara

mundo = bpy.data.worlds.new("Cielo")
esc.world = mundo
mundo.use_nodes = True
N = Nodos(mundo.node_tree)
img = bpy.data.images.load(os.path.abspath(A.cielo))
img.colorspace_settings.name = "sRGB"
giro = N("ShaderNodeVectorRotate", {"Vector": N("ShaderNodeTexCoord").outputs["Generated"], "Angle": -math.pi / 2}, rotation_type="Z_AXIS").outputs[0]
env = N("ShaderNodeTexEnvironment", {"Vector": giro}, image=img, interpolation="Cubic").outputs[0]
# La foto ya está revelada: se le quita la curva de color.py (luz = -ln(1 - y) / K)
canal = N("ShaderNodeSeparateColor", {0: env})
luces = []
for k in range(3):
    y = N("ShaderNodeMath", {0: canal.outputs[k], 1: 0.965}, operation="MINIMUM").outputs[0]
    y = N("ShaderNodeMath", {0: 1.0, 1: y}, operation="SUBTRACT").outputs[0]
    y = N("ShaderNodeMath", {0: y, 1: math.e}, operation="LOGARITHM").outputs[0]
    luces.append(N("ShaderNodeMath", {0: y, 1: -1 / K}, operation="MULTIPLY").outputs[0])
env = N("ShaderNodeCombineColor", dict(enumerate(luces))).outputs[0]
fondo = N("ShaderNodeBackground", {"Color": env, "Strength": 1.0}).outputs[0]
luz = N("ShaderNodeBackground", {"Color": env, "Strength": 0.80}).outputs[0]
N("ShaderNodeOutputWorld", {0: N("ShaderNodeMixShader", {0: N("ShaderNodeLightPath").outputs["Is Camera Ray"], 1: luz, 2: fondo}).outputs[0]})

sol = bpy.data.lights.new("Sol", "SUN")
sol.energy, sol.angle, sol.color = 14.0, math.radians(0.7), (1.0, 0.84, 0.60)
o = bpy.data.objects.new("Sol", sol)
SOL_AZ, SOL_EL = math.radians(-100), math.radians(23)      # izquierda, algo por detrás
from mathutils import Vector
dirsol = Vector((math.sin(SOL_AZ) * math.cos(SOL_EL), math.cos(SOL_AZ) * math.cos(SOL_EL), math.sin(SOL_EL)))
o.rotation_euler = dirsol.to_track_quat("Z", "Y").to_euler()
esc.collection.objects.link(o)

# Sombras de nubes: un plano invisible que solo filtra la luz del sol.
m_nube = bpy.data.materials.new("Sombra_nubes")
m_nube.use_nodes = True
N = Nodos(m_nube.node_tree)
ps = N("ShaderNodeNewGeometry").outputs["Position"]
# proyecta sobre el suelo siguiendo al sol, para decidir qué zona queda iluminada
ps = N("ShaderNodeVectorMath", {0: ps, 1: tuple(-dirsol * (260 / dirsol.z))}, operation="ADD").outputs[0]
dc = N("ShaderNodeVectorMath", {0: ps, 1: (4.0, 18.0, 0.0)}, operation="DISTANCE").outputs["Value"]
nb = rango(N, manchas(N, ps, 0.0105, 4.0), 0.42, 0.58, 0.0, 0.80)
nb = N("ShaderNodeMath", {0: nb, 1: rango(N, dc, 28, 60)}, operation="MULTIPLY").outputs[0]
g = N("ShaderNodeMath", {0: 1.0, 1: nb}, operation="SUBTRACT").outputs[0]
N("ShaderNodeOutputMaterial", {0: N("ShaderNodeBsdfTransparent", {"Color": N("ShaderNodeCombineColor", {0: g, 1: g, 2: g}).outputs[0]}).outputs[0]})
q = 4000.0
nube = bpy.data.objects.new("Sombra_nubes", malla("Sombra_nubes", np.array([[-q, -q, 260], [q, -q, 260], [q, q, 260], [-q, q, 260]]), np.array([[0, 1, 2, 3]])))
nube.data.materials.append(m_nube)
nube.visible_camera = nube.visible_diffuse = nube.visible_glossy = nube.visible_transmission = False
nube.hide_viewport = False
nube.display_type = "WIRE"
esc.collection.objects.link(nube)

cam = bpy.data.cameras.new("Camara_baja")
cam.lens, cam.sensor_width = 28, 36
cam.clip_start, cam.clip_end = 0.02, 8000
cam.dof.use_dof, cam.dof.focus_distance, cam.dof.aperture_fstop = True, 13.0, 5.6
co = bpy.data.objects.new("Camara_baja", cam)
co.location = (0, 0, float(altura(0, 0)) + 0.44)          # a ras del pasto
co.rotation_euler = (math.radians(90 + 9.5), 0, 0)         # mirando un poco hacia arriba
esc.collection.objects.link(co)
esc.camera = co

r = esc.render
r.engine = "CYCLES"
r.resolution_x, r.resolution_y = A.ancho, round(A.ancho * 9 / 16)
c = esc.cycles
c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold = "CPU", A.muestras, True, 0.02
c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
c.max_bounces, c.diffuse_bounces, c.transmission_bounces, c.glossy_bounces = 6, 3, 4, 2
c.sample_clamp_indirect = 6
c.filter_width = 1.2
r.use_persistent_data = False
esc.view_settings.view_transform = "Standard"
r.image_settings.file_format = "OPEN_EXR"
r.image_settings.color_depth = "32"
r.filepath = os.path.abspath(A.salida) + ".exr"
r.fps = FPS
esc.frame_start, esc.frame_end = 1, round(DURACION * FPS)
esc.frame_set(1)
print(f"escena lista en {time.time() - t0:.1f}s", flush=True)
if A.blend:
    img.pack()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A.blend), compress=True)
if A.cuadros:
    # Tramas listas para video: si se interrumpe, continúa donde se quedó.
    os.makedirs(A.salida, exist_ok=True)
    rango_, _, paso = A.cuadros.partition(":")
    a, b = map(int, rango_.split("-"))
    # En movimiento no se distinguen los rebotes finos de luz; así cada cuadro tarda menos.
    c.max_bounces, c.diffuse_bounces, c.transmission_bounces, c.glossy_bounces = 3, 2, 2, 1
    c.use_light_tree = False
    # El cielo no cambia: 0000.exr es la toma completa y cada cuadro es solo la franja con pasto.
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = 0, 1, 0, 0.545
    r.use_crop_to_border = True
    r.image_settings.color_depth = "16"
    for f in [0, *range(a, b + 1, int(paso or 1))]:
        ruta = os.path.join(os.path.abspath(A.salida), f"{f:04d}.exr")
        if os.path.exists(ruta):
            continue
        esc.frame_set(f or 1)
        r.use_border = f > 0
        r.filepath = ruta
        t1 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"cuadro {f}: {time.time() - t1:.1f}s", flush=True)
elif not A.sin_render:
    bpy.ops.render.render(write_still=True)
    print(f"render listo en {time.time() - t0:.1f}s", flush=True)

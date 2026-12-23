"""Exporta el valle a un .glb ligero (terreno + pasto real, con color por vértice).

Uso:  python exportar_glb.py ../valle.glb
Se abre en Blender, el Visor 3D de Windows, Unity, Unreal, model-viewer, etc.
"""
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from terreno import COLINA, altura

rng = np.random.default_rng(3)
bpy.ops.wm.read_factory_settings(use_empty=True)


def objeto(nombre, V, F, col, rug):
    me = bpy.data.meshes.new(nombre)
    n, k = F.shape
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(n * k)
    me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
    me.polygons.add(n)
    me.polygons.foreach_set("loop_start", np.arange(0, n * k, k, dtype=np.int32))
    me.shade_smooth()
    a = me.color_attributes.new("Color", "BYTE_COLOR", "POINT")
    a.data.foreach_set("color", np.hstack([col, np.ones((len(col), 1))]).astype(np.float32).ravel())
    me.update()
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    t = m.node_tree
    p = next(x for x in t.nodes if x.type == "BSDF_PRINCIPLED")
    c = t.nodes.new("ShaderNodeVertexColor")
    c.layer_name = "Color"
    t.links.new(c.outputs[0], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = rug
    me.materials.append(m)
    o = bpy.data.objects.new(nombre, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def mancha(x, y):
    return 0.5 + 0.25 * np.sin(x * 0.21 + 1.9 * np.sin(y * 0.13)) + 0.25 * np.sin(y * 0.17 + 1.7 * np.sin(x * 0.11) + 1)


# Terreno hasta los montes del fondo
R = np.concatenate([np.linspace(0.4, 40, 100), np.geomspace(41, 2300, 110)])
NA = 360
rr, tt = np.meshgrid(R, np.linspace(0, 2 * np.pi, NA, endpoint=False), indexing="ij")
X, Y = (rr * np.sin(tt)).ravel(), (rr * np.cos(tt)).ravel()
i, j = np.meshgrid(np.arange(len(R) - 1), np.arange(NA), indexing="ij")
i, j = i.ravel(), j.ravel()
q = (j + 1) % NA
F = np.vstack([np.stack([i * NA + j, (i + 1) * NA + q, i * NA + q], -1), np.stack([i * NA + j, (i + 1) * NA + j, (i + 1) * NA + q], -1)])
m = mancha(X, Y)[:, None]
lej = np.clip((np.hypot(X, Y) - 24) / 14, 0, 1)[:, None]
C = (1 - lej) * np.array([0.042, 0.100, 0.016]) + lej * ((1 - m) * np.array([0.050, 0.120, 0.018]) + m * np.array([0.125, 0.205, 0.038]))
objeto("Terreno", np.stack([X, Y, altura(X, Y)], -1), F[:, ::-1], C, 1.0)

# Pasto: hojas de 5 vértices, más densas cerca de la cámara y sobre la colina
n = 85_000
a = rng.uniform(-np.pi, np.pi, n)
d = 0.6 + 33 * rng.random(n) ** 0.72
x, y = d * np.sin(a), d * np.cos(a)
k = n // 3
x[:k] = COLINA["x"] + rng.normal(0, 5.0, k)
y[:k] = COLINA["y"] - 2 + rng.normal(0, 5.5, k)
z = altura(x, y) - 0.02
L = rng.uniform(0.20, 0.46, n)
w = rng.uniform(0.010, 0.019, n) * 0.5
g = rng.uniform(0, 2 * np.pi, n)
dx, dy = np.cos(g), np.sin(g)
i1, i2 = np.abs(rng.normal(0.14, 0.12, n)), np.abs(rng.normal(0.75, 0.3, n))
P0 = np.stack([x, y, z], -1)
D = lambda an: np.stack([np.sin(an) * dx, np.sin(an) * dy, np.cos(an)], -1)
P1 = P0 + D(i1) * (L * 0.5)[:, None]
P2 = P1 + D(i1 + i2) * (L * 0.5)[:, None]
S = np.stack([-dy, dx, np.zeros(n)], -1) * w[:, None]
V = np.stack([P0 - S, P0 + S, P1 - S * 0.85, P1 + S * 0.85, P2], 1).reshape(-1, 3)
b = np.arange(n)[:, None] * 5
F = np.stack([b + [0, 1, 2], b + [1, 3, 2], b + [2, 3, 4]], 1).reshape(-1, 3)
v = (0.75 + 0.5 * rng.random(n))[:, None] * (0.8 + 0.4 * mancha(x, y))[:, None]
c0, c1, c2 = np.array([0.020, 0.052, 0.009]), np.array([0.075, 0.170, 0.022]), np.array([0.190, 0.310, 0.055])
C = np.stack([c0 * v, c0 * v, c1 * v, c1 * v, c2 * v], 1).reshape(-1, 3)
objeto("Pasto", V, F, np.clip(C, 0, 1), 0.6)

cam = bpy.data.cameras.new("Camara_baja")
cam.lens = 28
o = bpy.data.objects.new("Camara_baja", cam)
o.location = (0, 0, float(altura(0, 0)) + 0.44)
o.rotation_euler = (math.radians(99.5), 0, 0)
bpy.context.scene.collection.objects.link(o)

bpy.ops.export_scene.gltf(filepath=os.path.abspath(sys.argv[1]), export_format="GLB", export_cameras=True,
                          export_yup=True, export_normals=True, export_vertex_color="MATERIAL")
print(os.path.getsize(sys.argv[1]) / 1e6, "MB")

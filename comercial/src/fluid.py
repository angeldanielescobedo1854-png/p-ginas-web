"""Loads solver frames into Blender meshes (with a velocity attribute for motion blur)."""
from lib import *
def set_fluid(o, name, f, scale=1., off=(0, 0, 0), smooth=True):
    d = np.load(f'{WORK}/sim_{name}/{f:04d}.npz'); V, F, ve = d['V'], np.ascontiguousarray(d['F'][:, ::-1]), d['vel']; m = o.data; m.clear_geometry()
    if not len(V): return
    m.vertices.add(len(V)); m.vertices.foreach_set('co', (V * scale + np.array(off, np.float32)).astype(np.float32).ravel())
    m.loops.add(F.size); m.loops.foreach_set('vertex_index', F.ravel()); m.polygons.add(len(F)); m.polygons.foreach_set('loop_start', np.arange(0, F.size, 3, dtype=np.int32)); m.update(calc_edges=True); m.shade_smooth()
    a = m.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', (ve * scale).astype(np.float32).ravel())
def fluid(name, mat):
    m = bpy.data.meshes.new(name); m.materials.append(mat); return link(bpy.data.objects.new(name, m))

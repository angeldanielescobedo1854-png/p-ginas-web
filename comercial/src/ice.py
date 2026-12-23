"""Rigid-body ice drop (Blender/Bullet), shared by the fluid solver and the renderer.
usage: python ice.py"""
from lib import *
from ice_const import *
def sim_ice():
    reset(); s = bpy.context.scene; bpy.ops.rigidbody.world_add(); s.rigidbody_world.substeps_per_frame = 40; s.rigidbody_world.solver_iterations = 40; s.rigidbody_world.point_cache.frame_end = 110; s.gravity = (0, 0, -30)
    zs = np.linspace(.0, 1, 12); ri = [(TUM_R0 - TUM_T - .012) + (TUM_R1 - TUM_R0) * z for z in zs]
    walls = 40
    def passive(o, shape='BOX'):
        bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.rigidbody.object_add(type='PASSIVE'); o.rigid_body.collision_shape = shape; o.rigid_body.collision_margin = .001; o.rigid_body.friction = .15; o.rigid_body.restitution = .25; o.select_set(False)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, .04)); f = bpy.context.object; f.scale = (1.4, 1.4, .17); passive(f)
    tilt = math.atan((TUM_R1 - TUM_R0) / TUM_H)
    for i in range(walls):
        a = TAU * i / walls; r = (TUM_R0 + TUM_R1) / 2 - TUM_T + .046; bpy.ops.mesh.primitive_cube_add(size=1, location=(r * math.cos(a), r * math.sin(a), 1.2)); w = bpy.context.object
        w.scale = (.08, .09, 2.4); w.rotation_euler = (0, tilt, a); w.location += Vector((math.cos(a), math.sin(a), 0)) * (1.2 - TUM_H / 2) * math.tan(tilt); passive(w)
    rng = np.random.default_rng(5); obs = []
    pos = [(.10, .08), (-.12, -.10), (.13, -.12), (-.10, .12), (.08, .10), (-.12, -.06), (.05, -.10)]
    for k in range(ICE_N):
        o = link(bpy.data.objects.new('i', ice_mesh(20 + k, ICE_S[k]))); o.location = (*pos[k], 1.0 + .50 * k); o.rotation_euler = rng.uniform(0, 6, 3); bpy.context.view_layer.objects.active = o; o.select_set(True)
        bpy.ops.rigidbody.object_add(type='ACTIVE'); r = o.rigid_body; r.collision_shape = 'CONVEX_HULL'; r.friction = .12; r.restitution = .3; r.collision_margin = .001; r.mass = .1; r.linear_damping = .05; r.angular_damping = .2; o.select_set(False); obs.append(o)
    T = []
    for fr in range(1, 111):
        s.frame_set(fr); dg = bpy.context.evaluated_depsgraph_get(); T.append([np.r_[(m := o.evaluated_get(dg).matrix_world).to_translation()[:], m.to_quaternion()[:]] for o in obs])
    T = np.array(T); np.save(WORK + '/ice.npy', T); print('ice rest z', T[-1, :, 2].round(2), 'r', np.hypot(T[-1, :, 0], T[-1, :, 1]).round(2)); print('z frames', T[::10, :, 2].round(2))
def anim_ice(o, k, n, f0=1):
    T = np.load(WORK + '/ice.npy'); o.rotation_mode = 'QUATERNION'; pq = None
    for i in range(min(n + 2, len(T))):
        t = T[i, k]; o.location = t[:3]; q = t[3:].copy()
        if pq is not None and (pq * q).sum() < 0: q = -q
        pq = q; o.rotation_quaternion = q; o.keyframe_insert('location', frame=f0 + i); o.keyframe_insert('rotation_quaternion', frame=f0 + i)
    for fc in fcurves(o):
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

if __name__ == '__main__': sim_ice()

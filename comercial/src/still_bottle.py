"""Product still of the original LUMBRA bottle on a light studio sweep.
usage: python still_bottle.py <out.png> <width> <height> <samples>"""
import sys
from lib import *
import cv2
from post import finish, read_exr
out_, w, h, spp = sys.argv[1], *map(int, sys.argv[2:5])
s = reset(w, h, spp); s.render.use_motion_blur = False
world((.55, .56, .58), .25)
b = bottle(cola_mat=cola(density=17., color=(.70, .42, .12), shadow=(.30, .13, .05)), drops=2200)
b.rotation_euler.z = math.radians(-180)
# seamless sweep: floor curving into the backdrop
pr = [(-6., 0.), (3., 0.)] + [(3. + 2 * math.sin(a), 2 - 2 * math.cos(a)) for a in np.linspace(.1, math.pi / 2, 16)] + [(5., 9.)]
V = [(x, y, z) for y, z in pr for x in (-9., 9.)]
F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(pr) - 1)]
mesh('sweep', V, F, principled('sweep', (.50, .50, .51), .55)[0])
area('key', (-3.2, -2.2, 4.2), (0, 0, 1.1), 2.2, 260, (1, .95, .88))
area('back', (0, 3.2, 3.4), (0, 4.8, 1.6), 3.0, 210, (1, .97, .93))
softbox('L', (-2.3, -.7, 1.5), (0, 0, 1.2), .7, 3.6, (1, .96, .9), 7)
softbox('R', (2.4, -.2, 1.5), (0, 0, 1.2), .45, 3.6, (.9, .95, 1), 6)
softbox('F', (.9, -4.2, 3.0), (0, 0, 1.0), 1.6, 1.6, (1, .95, .9), 2.2)
c = camera(85, 8); fly(c, 1, 1, lambda f: dict(pos=(0, -7.6, 1.65), tgt=(0, 0, 1.17)))
s.frame_set(1); s.render.filepath = WORK + '/still_bottle.exr'; bpy.ops.render.render(write_still=True)
y = finish(read_exr(s.render.filepath), exposure=1.0, bloom=.05, flare=0, vig=.18, grain=.006)
cv2.imwrite(out_, (y[..., ::-1] * 255).astype(np.uint8))

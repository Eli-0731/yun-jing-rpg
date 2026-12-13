"""QB01 water mill greybox (work pack 2026-12-04 B, batch 1): silhouette only, to check against design view K4 before any material.

blender -b -P qb01_greybox.py -- out=<dir> tag=g1 [save=<file.blend>]
Lot (-61, 70), 8 x 6 m, one storey, skirt eave about 3.2 m; the front (door, red edge on the placement plan) faces (-72, 66): west-south-west.
Local frame as every house here: origin at the floor centre, z = 0 ground, front towards -Y. rot_z -70 deg puts local -Y on (-11, -4),
so world north is local -X: the north gable (the K4 face, lit lattice window and lantern) is the X0 end; the wheel stands outside the front
wall at that north end, axle along local Y into the wall, stone pier on its outer side (K4: pier to the right of the wheel = west).
"""
import sys, os, math, json
import bpy
from mathutils import Vector, Matrix

A = {a.split('=')[0]: a.split('=', 1)[1] for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []) if '=' in a}
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
CAMS = json.load(open(os.path.join(REPO, 'docs/execution/2026-12-01/a1_houses_cameras.json'), encoding='utf-8'))['cameras']
SLOT = dict(x=-61., y=70., rot_z_deg=-70.)

# ---- dimensions (m)
W, D = 6., 8.                       # along the front (local X), depth (local Y): the front is the 6 m gable, the 8 m eave wall faces K4
X0, X1, YF, YB = -W / 2, W / 2, -D / 2, D / 2
WALL_H = 3.9                        # wall top under the upper roof
SKIRT_Z, SKIRT_OUT, SKIRT_TOP = 3.15, .95, 3.62     # skirt eave: drip edge height, reach, where it meets the wall
UP_EAVE, UP_OUT, RIDGE = 3.88, .95, 6.85             # upper hip-gable roof: eave height, overhang, ridge height
GABLE_IN = .55                      # hip-gable: how far the small gable sits in from the end walls
FOOT_H = .9
WHEEL_R, WHEEL_W = 1.45, .6
WHEEL_X, WHEEL_GAP = X0 + 1.55, .25  # wheel centre along the front, gap to the wall
AXLE_Z = 1.75
DOOR_X, DOOR_W, DOOR_H = 1.55, 1.4, 2.3

for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
ROOT = bpy.data.objects.new('QB01_ROOT', None); sc.collection.objects.link(ROOT)


def mat(name, col):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = .9
    return m


M = dict(wall=mat('G_Wall', (.62, .58, .5)), foot=mat('G_Foot', (.3, .29, .27)), roof=mat('G_Roof', (.06, .055, .05)), wood=mat('G_Wood', (.16, .1, .06)),
         stone=mat('G_Stone', (.36, .35, .32)), glow=mat('G_Glow', (1., .6, .25)), rock=mat('G_Rock', (.25, .25, .23)))


def mesh(name, V, F, m):
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.parent = ROOT; me.materials.append(m); return o


def box(name, c, s, m, rz=0.):
    hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    V = [Vector((x, y, z)) for z in (-hz, hz) for y in (-hy, hy) for x in (-hx, hx)]
    R = Matrix.Rotation(rz, 3, 'Z'); V = [R @ v + Vector(c) for v in V]
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return mesh(name, V, F, m)


def prism(name, base, z0, z1, m):
    n = len(base); V = [(x, y, z0) for x, y in base] + [(x, y, z1) for x, y in base]
    F = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, V, F, m)


def cylinder(name, c, r, L, m, axis='Y', n=24):
    V, F = [], []
    for s in (-L / 2, L / 2):
        for i in range(n):
            a = 2 * math.pi * i / n; p = {'Y': (r * math.cos(a), s, r * math.sin(a)), 'X': (s, r * math.cos(a), r * math.sin(a)), 'Z': (r * math.cos(a), r * math.sin(a), s)}[axis]
            V.append(Vector(p) + Vector(c))
    F = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, V, F, m)


# ---- body
box('Foot', (0, 0, FOOT_H / 2), (W + .2, D + .2, FOOT_H), M['foot'])
box('Wall', (0, 0, (FOOT_H + WALL_H) / 2), (W, D, WALL_H - FOOT_H), M['wall'])
box('Door', (DOOR_X, YF - .02, .3 + DOOR_H / 2), (DOOR_W, .06, DOOR_H), M['wood'])
for i in range(2): box('Door_Step', (DOOR_X, YF - .25 - .3 * i, .08 + .08 * (1 - i)), (DOOR_W + .4, .3 + .3 * (1 - i), .16 + .16 * (1 - i)), M['stone'])
box('Window_North', (X0 - .02, YF + 2.3, 2.05), (.06, 1.1, 1.2), M['glow'])          # the lit lattice window, near the front (west) corner
box('Lantern', (X0 - .45, YF + 4.0, 2.75), (.32, .32, .45), M['glow'])
for y in (-1.8, 1.8): box('Window_South', (X1 + .02, y, 2.1), (.06, .8, .9), M['wood'])

# ---- skirt eave all round: a sloped band from the wall at SKIRT_TOP out to SKIRT_Z
def skirt():
    o, i = SKIRT_OUT, 0.
    out = [(X0 - o, YF - o), (X1 + o, YF - o), (X1 + o, YB + o), (X0 - o, YB + o)]
    inn = [(X0, YF), (X1, YF), (X1, YB), (X0, YB)]
    V = [(x, y, SKIRT_Z) for x, y in out] + [(x, y, SKIRT_TOP) for x, y in inn]
    V += [(x, y, SKIRT_Z + .12) for x, y in out] + [(x, y, SKIRT_TOP + .12) for x, y in inn]
    F = []
    for k in range(4):
        a, b = k, (k + 1) % 4
        F += [(a, b, 4 + b, 4 + a), (8 + a, 12 + a, 12 + b, 8 + b), (a, 8 + a, 8 + b, b)]
    mesh('Skirt_Eave', V, F, M['roof'])
skirt()

# ---- upper hip-gable roof (xieshan): hips at both ends up to the small gables set GABLE_IN in, then a gable triangle to the ridge
def xieshan():
    o = UP_OUT; ex0, ex1, ey0, ey1 = X0 - o, X1 + o, YF - o, YB + o
    gy0, gy1 = YF + GABLE_IN, YB - GABLE_IN                          # the small gables sit in from the front and back walls; ridge along Y
    zb = UP_EAVE + (RIDGE - UP_EAVE) * .45
    hx = (ex1 - ex0) / 2 * (1 - .45)
    V = [(ex0, ey0, UP_EAVE), (ex1, ey0, UP_EAVE), (ex1, ey1, UP_EAVE), (ex0, ey1, UP_EAVE),
         (-hx, gy0, zb), (hx, gy0, zb), (hx, gy1, zb), (-hx, gy1, zb), (0, gy0, RIDGE), (0, gy1, RIDGE)]
    F = [(0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7), (5, 6, 9, 8), (7, 4, 8, 9)]
    mesh('Upper_Roof', V, F, M['roof'])
    for y, sg in ((gy0, -1), (gy1, 1)): mesh('Gable_Tri', [(-hx, y, zb), (hx, y, zb), (0, y, RIDGE)], [(0, 2, 1) if sg > 0 else (0, 1, 2)], M['wood'])
    box('Ridge', (0, 0, RIDGE + .12), (.32, gy1 - gy0 + .3, .24), M['roof'])
    for y in (gy0 - .1, gy1 + .1): box('Ridge_End', (0, y, RIDGE + .35), (.3, .3, .7), M['roof'])
    box('Upper_Wall', (0, 0, (SKIRT_TOP + UP_EAVE) / 2), (W - .02, D - .02, UP_EAVE - SKIRT_TOP), M['wall'])
xieshan()

# ---- silhouette details: eave brackets, gable timber frame, ridge ornaments, the plank mill-room bay behind the wheel
def details():
    for z, o in ((SKIRT_TOP - .15, .55), (UP_EAVE - .12, .6)):
        for y in [YF + (YB - YF) * (i + .5) / 4 for i in range(4)]:
            for x, s in ((X0, -1), (X1, 1)): box('Bracket', (x + s * o / 2, y, z), (o, .14, .16), M['wood'])
        for x in [X0 + W * (i + .5) / 6 for i in range(6)]:
            for y, s in ((YF, -1), (YB, 1)): box('Bracket', (x, y + s * o / 2, z), (.14, o, .16), M['wood'])
    gy0 = YF + GABLE_IN; zb = UP_EAVE + (RIDGE - UP_EAVE) * .45
    for x in (-.8, 0., .8): box('Gable_Post', (x, gy0 - .06, (zb + RIDGE) / 2 - .2), (.12, .1, RIDGE - zb - .4 - abs(x) * .9), M['wood'])
    box('Gable_Beam', (0, gy0 - .08, zb + .05), (2.4, .12, .14), M['wood'])
    box('Ridge_Ornament', (0, gy0 - .12, RIDGE + .75), (.45, .45, .5), M['roof'])
    bx0, bx1 = X0 + .05, X0 + 2.7                                        # plank bay on the front wall where the axle goes in
    box('Plank_Bay', ((bx0 + bx1) / 2, YF - .04, (FOOT_H + SKIRT_TOP) / 2), (bx1 - bx0, .08, SKIRT_TOP - FOOT_H), M['wood'])
    box('Bay_Door', (bx1 - .5, YF - .1, FOOT_H + .9), (.7, .06, 1.6), mat('G_Dark', (.08, .05, .03)))
details()

# ---- wheel, pier, flume (QB01b, own object; here only for the silhouette)
wy = YF - WHEEL_GAP - WHEEL_W / 2
cylinder('Wheel', (WHEEL_X, wy, AXLE_Z), WHEEL_R, WHEEL_W, M['wood'])
cylinder('Axle', (WHEEL_X, wy - .2, AXLE_Z), .1, WHEEL_W + 1.3, M['wood'])
box('Pier', (WHEEL_X, wy - WHEEL_W / 2 - .55, (AXLE_Z + .1) / 2), (.8, .7, AXLE_Z + .1), M['stone'])
fz = AXLE_Z + WHEEL_R + .25
box('Flume', (WHEEL_X - 1.05, wy, fz), (2.3, .55, .4), M['wood'])          # short: from the wheel top back past the north corner (upstream)
box('Flume_Leg', (X0 - .55, wy, fz / 2), (.18, .18, fz), M['wood'])
box('Bank_Rock', (WHEEL_X - .4, wy - .6, .2), (4.5, 2.6, .5), M['rock'], rz=.15)

ROOT.location = (SLOT['x'], SLOT['y'], 0); ROOT.rotation_euler.z = math.radians(SLOT['rot_z_deg'])

# ---- render at K4 (full frame) and a three-quarter overview
bpy.ops.mesh.primitive_plane_add(size=200, location=(SLOT['x'], SLOT['y'], -.01)); bpy.context.object.data.materials.append(mat('G_Ground', (.3, .27, .2)))
bpy.ops.object.light_add(type='SUN'); s = bpy.context.object; s.data.energy = 4.; s.rotation_euler = (math.radians(55), 0, math.radians(200))
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs['Color'].default_value = (.55, .62, .72, 1); bg.inputs['Strength'].default_value = .9
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
sc.view_settings.view_transform = 'AgX'
out = A.get('out', '.'); tag = A.get('tag', 'g1'); os.makedirs(out, exist_ok=True)


def shoot(name, loc, target, lens, res=(1536, 1024)):
    bpy.ops.object.camera_add(location=loc); c = bpy.context.object; c.data.lens = lens; c.data.sensor_width = 36; c.data.clip_end = 2000
    c.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.camera = c
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = os.path.join(out, f'QB01_{name}_{tag}.png'); bpy.ops.render.render(write_still=True); print('RENDERED', sc.render.filepath)


k4 = CAMS['K4']; shoot('K4', k4['loc'], k4['target'], k4['lens_mm'])
cw = Matrix.Rotation(math.radians(SLOT['rot_z_deg']), 4, 'Z')
P = lambda v: tuple(Vector((SLOT['x'], SLOT['y'], 0)) + (cw @ Vector(v)))
m = Vector((SLOT['x'], SLOT['y'], 0)); k = Vector(k4['loc']); near = m + (k - m) * .72; near.z = 2.4
shoot('K4near', tuple(near), tuple(m + Vector((0, 0, 3.2)) + (Vector(k4['target']) - k).normalized() * 0 + Vector((-1.5, 0, 0))), k4['lens_mm'])
shoot('front', P((-9, -14, 4)), P((0, 0, 2.6)), 35); shoot('back', P((10, 13, 5)), P((0, 0, 2.6)), 35)
if 'save' in A: bpy.ops.wm.save_as_mainfile(filepath=A['save'])

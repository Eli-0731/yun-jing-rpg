# v002 review render: put an exported piece (LOD0 + Detail_) into the warm-daylight creek scene of the approved QW01 sample
#   and shoot player-height / front / close views (core method: judge in the scene at player height, not in a grey studio).
#   blender -b --factory-startup -P scene_v2.py -- <kit> <common> <model.glb> <outdir> <tag> [--mode=creek|dry] [--xa=1.25] [--cfg=json]
#   creek: creek along Y between x = -xa..xa, bank top z = 0, bed -0.7, water -0.4 (the QW frame); dry: flat ground at z = 0.
import bpy, bmesh, sys, os, math, json, random
from mathutils import Vector, noise
AV = sys.argv[sys.argv.index('--') + 1:]
KIT, COM, SRC, OUT, TAG = AV[:5]
OPT = {a[2:].split('=')[0]: a.split('=', 1)[1] for a in AV[5:] if a.startswith('--') and '=' in a}
CFG = json.loads(OPT.get('cfg', '{}')); MODE = OPT.get('mode', 'creek'); XA = float(OPT['xa']) if OPT.get('xa', 'x') not in ('x', 'auto') else 1.25
sys.path.insert(0, KIT); sys.path.insert(0, COM)
import ct_mats as K, qs_common as Q, look_v2 as V
BED, WATER = -.7, -.4
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=SRC)
for o in list(sc.objects):
    n = o.name.lower()
    if o.type != 'MESH' or any(k in n for k in ('lod1', 'lod2', 'collision')): bpy.data.objects.remove(o, do_unlink=True)
if OPT.get('bank'):                                                # bank piece going down towards -Y: turn it to face the channel and set its top on the +X bank edge
    import math
    from mathutils import Matrix
    M = Matrix.Translation((float(OPT['bank']), 0, 0)) @ Matrix.Rotation(-math.pi / 2, 4, 'Z')
    for o in sc.objects:
        if o.parent is None: o.matrix_world = M @ o.matrix_world
bpy.context.view_layer.update()
P = [o.matrix_world @ Vector(c) for o in sc.objects if o.type == 'MESH' and 'detail' not in o.name.lower() for c in o.bound_box]
mn = Vector([min(p[i] for p in P) for i in range(3)]); mx = Vector([max(p[i] for p in P) for i in range(3)]); ctr = (mn + mx) / 2; S = max((mx - mn).length, .4)
print('SIZE', [round(v, 2) for v in (mx - mn)])
if OPT.get('xa') == 'auto': XA = (mx.x - mn.x) / 2 + .15
for o in sc.objects:                                               # glTF materials of Detail objects: double sided, alpha clip
    for m in o.data.materials:
        if m: m.use_backface_culling = False
rr = random.Random(7)


def box(name, c, s, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.object; o.name = name; o.scale = s; Q.apply_all(o); o.data.materials.append(mat); return o


def ground_mat():
    m = bpy.data.materials.new('Ground'); N, L, B = K.nodes(m)
    tc = N.new('ShaderNodeTexCoord'); s_ = N.new('ShaderNodeVectorMath'); s_.operation = 'SCALE'; s_.inputs['Scale'].default_value = 1 / 2.2; L.new(tc.outputs['Object'], s_.inputs[0])
    td = V.img(N, 'brown_mud_02_diff_2k.png', s_.outputs[0]); tl = V.img(N, 'forest_leaves_02_diffuse_2k.png', s_.outputs[0]); tn = V.img(N, 'brown_mud_02_nor_gl_2k.png', s_.outputs[0], 'Non-Color')
    gr = K.mix(N, L, 1, td.outputs['Color'], (.55, .75, .35), 'MULTIPLY')
    c = K.mix(N, L, K.mask(N, L, K.nz(N, L, .6, 3, .5), .4, .6), gr, tl.outputs['Color'])
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, .08, 3, .5), .35, .65), .55), c, (.06, .09, .03))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, .25, 3, .5), .45, .7), .4), c, (.13, .1, .06))
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .95
    nm = N.new('ShaderNodeNormalMap'); L.new(tn.outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], B.inputs['Normal'])
    return m


def water_mat():
    m = bpy.data.materials.new('Water'); N, L, B = K.nodes(m)
    B.inputs['Base Color'].default_value = (.35, .5, .42, 1); B.inputs['Roughness'].default_value = .02; B.inputs['IOR'].default_value = 1.33
    B.inputs['Transmission Weight'].default_value = 1
    L.new(K.bump(N, L, K.nz(N, L, 4, 3, .5, (1, 1, 3)), .25, .01), B.inputs['Normal'])
    vol = N.new('ShaderNodeVolumeAbsorption'); vol.inputs['Color'].default_value = (.55, .75, .62, 1); vol.inputs['Density'].default_value = 1.6
    L.new(vol.outputs[0], next(n for n in N if n.type == 'OUTPUT_MATERIAL').inputs['Volume']); return m


def place(o, loc, rz=0.):
    o.location = loc; o.rotation_euler.z = rz; Q.apply_all(o); bpy.ops.object.transform_apply(location=True); K.set_tv(o, [rr.random()] * len(o.data.vertices)); return o


gm = ground_mat(); stone = V.stone('Scene_Stone', moss=.8, wl=WATER); L_ = 40
keep = lambda x, y: (mn.x - .6 < x < mx.x + .6 and mn.y - 3.5 < y < mx.y + .4)      # also keep the front camera's sight line clear      # no scene clutter inside the piece's footprint
if MODE == 'creek':
    for s in (-1, 1):
        box(f'Bank{s}', (s * (XA + 4), 0, -1.0), (8, L_, 2), gm)
        y = -L_ / 2
        while y < L_ / 2:
            sz = rr.uniform(.3, .6)
            if not keep(s * XA, y):
                place(K.rock(f'Edge{s}_{y:.1f}', (sz, sz * 1.3, sz * .9), stone, seed=rr.randint(1, 999), round_=.6, cuts=7, crack=.3, sub=3), (s * (XA + sz * .1), y, rr.uniform(-.45, -.15)), rr.uniform(0, 6))
            y += sz * 1.1
    for k, (c, sz) in enumerate((((0, 120, -.06), (400, 200, .1)), ((0, -120, -.06), (400, 200, .1)), ((110 + XA, 0, -.06), (200, 40, .1)), ((-110 - XA, 0, -.06), (200, 40, .1)))):
        box(f'Far{k}', c, sz, gm)
    box('Bed', (0, 0, BED - .1), (2 * XA + .4, L_, .2), stone)
    for i in range(320):
        sz = rr.uniform(.06, .22); x, y = rr.uniform(-XA + .1, XA - .1), rr.uniform(-L_ / 2, L_ / 2)
        if keep(x, y): continue
        place(K.rock(f'Pb{i}', (sz * 1.3, sz, sz * .55), stone, seed=rr.randint(1, 999), round_=.9, cuts=4, crack=0, sub=2), (x, y, BED + sz * .15), rr.uniform(0, 6))
    box('Water', (0, 0, (WATER + BED) / 2 - .05), (2 * XA + .1, L_, WATER - BED + .1), water_mat())
    gpts = lambda s: [(s * (XA + .15 + rr.uniform(0, 1) ** 1.8 * 5), rr.uniform(-L_ / 2, L_ / 2), 0) for _ in range(1500)]
elif MODE == 'channel':                                            # sunk channel pieces (QS04/QR03/QR09): ground at z = 0 everywhere except where
    from mathutils.bvhtree import BVHTree                          # looking straight down hits the piece below ground (the channel inside)
    dg = bpy.context.evaluated_depsgraph_get()
    trees = [BVHTree.FromObject(o, dg) for o in list(sc.objects) if o.type == 'MESH' and 'detail' not in o.name.lower()]
    tw = [o.matrix_world.copy() for o in list(sc.objects) if o.type == 'MESH' and 'detail' not in o.name.lower()]
    def hit_z(x, y):
        best = None
        for t, mw in zip(trees, tw):
            inv = mw.inverted(); r = t.ray_cast(inv @ Vector((x, y, 5)), (inv.to_3x3() @ Vector((0, 0, -1))).normalized())
            if r[0] is not None:
                z = (mw @ r[0]).z; best = z if best is None else max(best, z)
        return best
    g0, g1, res = mn - Vector((1, 1, 0)), mx + Vector((1, 1, 0)), .04
    bm = bmesh.new(); nx, ny = int((g1.x - g0.x) / res), int((g1.y - g0.y) / res)
    for i in range(nx):
        for j in range(ny):
            x, y = g0.x + (i + .5) * res, g0.y + (j + .5) * res; hz = hit_z(x, y)
            if hz is not None and hz < -.03: continue
            vs = [bm.verts.new((g0.x + (i + a) * res, g0.y + (j + b) * res, 0)) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]; bm.faces.new(vs)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.001)
    me = bpy.data.meshes.new('GroundCut'); bm.to_mesh(me); bm.free(); go = bpy.data.objects.new('GroundCut', me); sc.collection.objects.link(go); me.materials.append(gm)
    for k, (c, sz) in enumerate((((0, g1.y + 100, -.05), (400, 200, .1)), ((0, g0.y - 100, -.05), (400, 200, .1)), ((g1.x + 100, (g0.y + g1.y) / 2, -.05), (200, g1.y - g0.y, .1)), ((g0.x - 100, (g0.y + g1.y) / 2, -.05), (200, g1.y - g0.y, .1)))):
        box(f'Far{k}', c, sz, gm)
    gpts = lambda s: [(rr.uniform(-8, 8), s * rr.uniform(0, 8), 0) for _ in range(1500)]
else:
    box('Ground', (0, 0, -.05), (400, 400, .1), gm)
    gpts = lambda s: [(rr.uniform(-8, 8), s * rr.uniform(0, 8), 0) for _ in range(1500)]
atlas = os.path.join(OUT, 'QS_LeafAtlas.png')
if not os.path.exists(atlas): Q.leaf_atlas(atlas)
for s in (-1, 1):
    pts = [p for p in gpts(s) if not keep(p[0], p[1])]
    Q.ground_detail(f'Grass{s}', pts, rr, atlas, leaves=120, tufts=len(pts), h=.4, tuft_dry=.2, blades=(14, 24))

sc.render.engine = 'CYCLES'; Q.gpu(); sc.cycles.samples = CFG.get('spp', 96); sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
w = bpy.data.worlds.new('Sky'); sc.world = w; w.use_nodes = True; N = w.node_tree.nodes; bg = next(n for n in N if n.type == 'BACKGROUND')
sky = N.new('ShaderNodeTexSky')
try:
    sky.sky_type = 'NISHITA'
except TypeError: pass
try:
    sky.sun_disc = False; sky.sun_elevation = math.radians(32); sky.sun_rotation = math.radians(215)
except Exception: pass
w.node_tree.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .18
sun = bpy.data.lights.new('Sun', 'SUN'); sun.energy = 5.0; sun.color = (1, .82, .62); sun.angle = math.radians(6)
so = bpy.data.objects.new('Sun', sun); sc.collection.objects.link(so); so.rotation_euler = (math.radians(58), 0, math.radians(215))
sc.view_settings.view_transform = 'AgX'
try:
    sc.view_settings.look = 'AgX - Medium High Contrast'
except TypeError: pass
sc.view_settings.exposure = -.45
d = max(S, 1.2)
cams = [('player', ctr + Vector((-.62, -.72, 0)) * d * 1.25 + Vector((0, 0, 1.7 - ctr.z)), ctr, 28),
        ('front', ctr + Vector((0, -1, 0)) * d * 1.5 + Vector((0, 0, max(.25, mx.z * .6) - ctr.z)), ctr, 35),
        ('close', None, None, 30)]
ct = Vector((ctr.x - (mx.x - mn.x) * .22, mn.y + (mx.y - mn.y) * .25, max(mn.z, -.3) * .5 + mx.z * .5))
cams[2] = ('close', ct + Vector((-.55, -1.0, .55)).normalized() * min(d, 2.4) * .75, ct, 30)
for nm, loc, tgt, lens in cams:
    cd = bpy.data.cameras.new(nm); cd.lens = lens; co = bpy.data.objects.new(nm, cd); sc.collection.objects.link(co); co.location = loc
    co.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.camera = co
    sc.render.filepath = os.path.join(OUT, f'{TAG}_{nm}.png'); bpy.ops.render.render(write_still=True); print('RENDERED', sc.render.filepath)

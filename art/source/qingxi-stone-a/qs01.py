# QS01 creek-bank boulders (Johnnnny0823, 12/04 A package), built on core material-kit (ct_mats) + st08 wet-band method.
#   origin = bottom-centre at ground, z=0 is ground; each stone extends below ground (large .4 m) so it can sit in uneven soil.
#   WATERLINE: z = WL (.30 m above the stone's ground line) for every stone -> one shared old water level (core QR12 sits on it).
#   blender -b --factory-startup -P qs01.py -- out=<dir> tag=r1 [set=sample|all] [save] [scene]
import bpy, sys, math, random, bmesh, os, json
from mathutils import Vector
sys.path.insert(0, 'D:/AI-Workspace/qs01/kit')
import ct_mats as K

AV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
arg = lambda k, d: next((a.split('=', 1)[1] for a in AV if a.startswith(k + '=')), d)
OUT = arg('out', 'D:/AI-Workspace/qs01/out/r1'); TAG = arg('tag', 'r1'); SET = arg('set', 'sample')
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
WL = .30
CR = json.loads(arg('cfg', '{}') or '{}')        # per-round overrides


# ---------- material: grey-brown creek granite ----------
def creek_stone(name, tint=(1, 1, 1)):
    c0, c1 = CR.get('cols', ((.060, .056, .048), (.19, .175, .15)))
    cols = tuple(c0[i] * tint[i] for i in range(3)), tuple(c1[i] * tint[i] for i in range(3))
    m = K.stone(name, cols, speck=CR.get('speck', .11), moss=0, streak=.35, grain=CR.get('grain', 95))
    K.mossify(m, CR.get('moss', .9), reach=CR.get('reach', .12), lichen=CR.get('lichen', .35), **({'col': tuple(map(tuple, CR['mosscol']))} if 'mosscol' in CR else {}))
    N, L = m.node_tree.nodes, m.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    ob = N.new('ShaderNodeTexCoord').outputs['Object']; oz = K.obj_z(N, L)
    src = B.inputs['Base Color'].links[0].from_socket
    # wet band: below old water level + irregular upper edge (noise), soaked darker + glossy
    edge = K.mth(N, L, 'ADD', oz, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 4, 5, .6, None, ob), .10))
    wet = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, edge, WL + .02, WL + .16))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', wet, CR.get('wetk', .75)), src, (.30, .27, .22), 'MULTIPLY')
    # water stain line (brown) right at the band edge
    stain = K.mth(N, L, 'MULTIPLY', K.mask(N, L, edge, WL - .02, WL + .06), K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, edge, WL + .08, WL + .16)))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', stain, .45), c, (.16, .11, .06))
    # algae just under the waterline
    alg = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', oz, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 9, 5, .6, None, ob), .08)), WL - .04, WL + .03)),
                  K.mask(N, L, oz, WL - .30, WL - .14))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', alg, .85), c, K.ramp(N, L, K.nz(N, L, 40, 5, .6, None, ob), [(.3, (.022, .032, .010)), (.7, (.065, .085, .024))]))
    L.new(c, B.inputs['Base Color'])
    L.new(K.mth(N, L, 'SUBTRACT', .88, K.mth(N, L, 'MULTIPLY', wet, .55)), B.inputs['Roughness'])
    return m


# ---------- shape ----------
def boulder(name, L_, W_, H, seed, mat, bury, round_=.55, cuts=8, crack=.8):
    """visible height H above ground; mesh continues 'bury' m below ground"""
    full = H + bury
    o = K.rock(name, (L_, W_, full * 1.0), mat, seed=seed, round_=round_, cuts=cuts, crack=crack, sub=CR.get('sub', 6))
    me = o.data
    zs = [v.co.z for v in me.vertices]; z0 = min(zs); z1 = max(zs)
    sz = full / (z1 - z0)
    for v in me.vertices:
        v.co.z = (v.co.z - z0) * sz - bury
        if v.co.z < 0:                                   # below ground: taper inward a little so it never pokes out of the soil sideways
            k = 1 + CR.get('taper', .25) * v.co.z / max(bury, .01)
            v.co.x *= k; v.co.y *= k
    me.update()
    return o


SPEC = [  # id, L, W, H(visible), bury, seed, round, cuts, tint
    ('QS01_L1', 2.4, 1.7, 1.25, .40, 11, .55, 9, (1, 1, 1)),
    ('QS01_M1', 1.4, 1.05, .80, .30, 23, .60, 8, (1.05, 1.0, .95)),
    ('QS01_M2', 1.15, .95, .62, .26, 37, .5, 7, (.95, .97, 1.0)),
    ('QS01_S1', .75, .55, .40, .16, 41, .7, 7, (1, 1, 1)),
    ('QS01_S2', .55, .48, .30, .12, 53, .65, 6, (1.05, 1, .95)),
    ('QS01_S3', .45, .38, .24, .10, 67, .75, 6, (.95, .95, .97)),
]
PLACE = {'QS01_L1': (0, 0, 0), 'QS01_M1': (1.75, .35, 40), 'QS01_M2': (-1.6, .55, -25), 'QS01_S1': (1.2, 1.25, 70),
         'QS01_S2': (-.9, 1.35, 15), 'QS01_S3': (2.45, -.45, 100)}
def gz(x, y):                                       # viewing bank: dry bank at back (-Y), drops into the creek toward +Y
    return .22 - .62 * max(0, min(1, (y + .1) / 2.0)) + .04 * K.fb(Vector((x, y, 0)), .9, 3)
objs = []
mats = {}
for sid, l, w, h, b, seed, rd, cuts, tint in SPEC:
    if SET == 'large' and sid != 'QS01_L1':
        continue
    m = mats.get(tint) or creek_stone('QS01_Stone_' + str(len(mats)), tint); mats[tint] = m
    o = boulder(sid, l, w, h, seed, m, b, rd * CR.get('rdk', 1), cuts + CR.get('cuts_add', 0))
    x, y, r = PLACE[sid]; o.location = (x, y, min(gz(x + dx * l * .45, y + dy * w * .45) for dx in (-1, 0, 1) for dy in (-1, 0, 1)) if 'scene' in AV else 0); o.rotation_euler.z = math.radians(r)
    objs.append(o)

e = bpy.data.objects.new('Socket_Waterline', None); e.location = (0, 0, WL); e.empty_display_size = .3; sc.collection.objects.link(e)

dg = bpy.context.evaluated_depsgraph_get()
print('TRIS', sum(len(o.evaluated_get(dg).data.polygons) * 2 for o in objs))
if 'save' in AV:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f'QS01_{TAG}.blend'), compress=True)

# ---------- creek context render (ground + water only for viewing; not part of the asset) ----------
if 'scene' in AV:
    G = bpy.data.materials.new('REF_Soil'); N, L, B = K.nodes(G)
    L.new(K.ramp(N, L, K.nz(N, L, 6, 6, .7), [(.3, (.05, .045, .03)), (.7, (.13, .11, .07))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .95
    L.new(K.bump(N, L, K.nz(N, L, 30, 4, .7), .6, .01), B.inputs['Normal'])
    bb = bmesh.new(); bmesh.ops.create_grid(bb, x_segments=60, y_segments=60, size=7)
    for v in bb.verts:                               # bank slopes down toward +Y (creek)
        v.co.z = gz(v.co.x, v.co.y)
    K.mesh_obj(bb, 'REF_Bank', G)
    WA = bpy.data.materials.new('REF_Water'); N, L, B = K.nodes(WA)
    B.inputs['Base Color'].default_value = (.5, .6, .58, 1); B.inputs['Roughness'].default_value = .03; B.inputs['Transmission Weight'].default_value = 1; B.inputs['IOR'].default_value = 1.33
    L.new(K.bump(N, L, K.nz(N, L, 3, 4, .5), .15, .01), B.inputs['Normal'])
    bb = bmesh.new(); bmesh.ops.create_grid(bb, x_segments=2, y_segments=2, size=7); w = K.mesh_obj(bb, 'REF_Water', WA); w.location = (0, 0, .10)
    sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True
    bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.62, .72, .85, 1); bg.inputs[1].default_value = .8
    s = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); s.data.energy = 4; s.data.angle = .03; s.data.color = (1, .95, .86)
    s.rotation_euler = (math.radians(48), math.radians(8), math.radians(-38)); sc.collection.objects.link(s)
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 96; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'CUDA'; p.get_devices()
    for x in p.devices: x.use = True
    sc.cycles.device = 'GPU'
    cd = bpy.data.cameras.new('C'); c = bpy.data.objects.new('C', cd); sc.collection.objects.link(c); sc.camera = c
    sc.render.resolution_x, sc.render.resolution_y = 1536, 1024
    for nm, loc, tg, ln in (('creek', (1.0, 6.6, 1.2), (.3, .3, .35), 35), ('player', (-3.6, -3.4, 1.6), (.2, .3, .4), 32), ('close', (.9, 2.3, .75), (.2, .35, .5), 50)):
        c.location = loc; cd.lens = ln; c.rotation_euler = (Vector(tg) - c.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(OUT, f'QS01_{TAG}_{nm}.png'); bpy.ops.render.render(write_still=True)
print('QS01 DONE')

# ZN13 村邊水塘（核心組 12/15，村子缺「水塘」）：腰子形約 9×6 m，土岸緩坡、幾塊岸石、一角洗衣石板
# 水面深綠；靠岸一叢叢蘆葦和香蒲；一片荷葉、幾朵荷花和花苞
# blender -b --factory-startup -P zn13_pond.py -- <tag> [save] [norender]
import bpy, bmesh, math, random, sys
from mathutils import Vector
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
from ct_mats import *

AV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TAG = AV[0] if AV else 't0'
OUT = 'D:/chengtian/4-素材與快取/a1-scene/zones/'
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
rr = random.Random(1313)
RX, RY, DEEP = 4.6, 3.0, .8


def shore(a):
    """岸線半徑：腰子形＋一點雜訊"""
    return 1 + .12 * math.cos(2 * a + .6) - .1 * math.cos(a - .4) + .05 * fb(Vector((math.cos(a), math.sin(a), 0)) * 2, 1, 3)


def bank_mat():
    m = bpy.data.materials.new('ZN13_Bank'); N, L, B = nodes(m)
    z = obj_z(N, L); g = nz(N, L, 3, 6, .6)
    dry = ramp(N, L, g, [(.35, (.065, .05, .032)), (.65, (.13, .105, .068))])
    wet = ramp(N, L, g, [(.35, (.035, .03, .02)), (.65, (.07, .06, .04))])
    k = mask(N, L, mth(N, L, 'ADD', z, mth(N, L, 'MULTIPLY', g, .06)), .02, -.06)
    c = mix(N, L, k, dry, wet)
    gr = ramp(N, L, nz(N, L, 14, 6, .6), [(.35, (.035, .06, .015)), (.7, (.09, .13, .035))])
    c = mix(N, L, mth(N, L, 'MULTIPLY', mask(N, L, z, -.03, -.005), mask(N, L, nz(N, L, 2.5, 5), .32, .45)), c, gr)   # 離水遠的地方是草皮，邊界一塊塊
    L.new(c, B.inputs['Base Color']); L.new(mix(N, L, k, (.9, .9, .9), (.3, .3, .3)), B.inputs['Roughness'])
    L.new(bump(N, L, nz(N, L, 18, 6, .6), .5, .01), B.inputs['Normal'])
    return m


def water_mat():
    m = bpy.data.materials.new('ZN13_Water'); N, L, B = nodes(m)
    B.inputs['Base Color'].default_value = (.02, .035, .025, 1); B.inputs['Roughness'].default_value = .04
    B.inputs['IOR'].default_value = 1.33; B.inputs['Transmission Weight'].default_value = .0
    L.new(bump(N, L, nz(N, L, 6, 3, .5), .08, .01), B.inputs['Normal'])
    return m


# ---------- 塘底和土岸：極座標網格，外圈和地面平接、內圈往下凹 ----------
bm = bmesh.new(); NA, NR = 96, 34; rings = []
for j in range(NR + 1):
    t = j / NR; row = []
    for i in range(NA):
        a = 6.283 * i / NA; s_ = shore(a)
        r = t * 2.6                                                     # 0..1 塘內、1..2.6 岸外（外圈就是地面）
        x, y = RX * s_ * r * math.cos(a), RY * s_ * r * math.sin(a)
        if r <= 1: z = -DEEP * (1 - r ** 2.2) - .12
        else: z = -.12 * max(0, 1 - (r - 1) / .25) ** 2
        z += .03 * fb(Vector((x, y, 0)) * .8, 1, 3)
        row.append(bm.verts.new((x, y, z)))
    rings.append(row)
c0 = bm.verts.new((0, 0, -DEEP - .12))
for i in range(NA): bm.faces.new((c0, rings[0][(i + 1) % NA], rings[0][i]))
for j in range(NR):
    for i in range(NA):
        bm.faces.new((rings[j][i], rings[j][(i + 1) % NA], rings[j + 1][(i + 1) % NA], rings[j + 1][i]))
basin = mesh_obj(bm, 'ZN13_PondBank', bank_mat())

bm = bmesh.new(); vs = [bm.verts.new((RX * shore(6.283 * i / NA) * 1.0 * math.cos(6.283 * i / NA), RY * shore(6.283 * i / NA) * 1.0 * math.sin(6.283 * i / NA), -.17)) for i in range(NA)]
bm.faces.new(vs); water = mesh_obj(bm, 'ZN13_Water', water_mat())

objs = [basin, water]
# ---------- 岸石：一圈零星的、北邊一處洗衣石板 ----------
M_ST = stone('ZN13_Stone', ((.1, .08, .055), (.31, .26, .19)), moss=.5)
for k in range(16):
    a = rr.uniform(0, 6.283); s_ = shore(a) * rr.uniform(.98, 1.08); sz = rr.uniform(.2, .45)
    st = rock(f'ZN13_ShoreStone{k}', (sz, sz * rr.uniform(.7, 1), sz * rr.uniform(.4, .6)), M_ST, seed=rr.randrange(999), round_=.7, cuts=5, sub=4)
    st.location = (RX * s_ * math.cos(a), RY * s_ * math.sin(a), -.1); st.rotation_euler = (rr.uniform(-.2, .2), rr.uniform(-.2, .2), rr.uniform(0, 6.3)); objs.append(st)
for k in range(3):                                                        # 洗衣石板：三塊厚板從岸上斜伸進水裡
    a = math.radians(95 + k * 9); s_ = shore(a)
    st = cut_stone(f'ZN13_WashSlab{k}', (1.1, .55, .14), M_ST, seed=k + 5, res=.03)
    st.location = (RX * s_ * .93 * math.cos(a), RY * s_ * .93 * math.sin(a), -.06 - k * .015); st.rotation_euler = (0, -.08, a); objs.append(st)

# ---------- 蘆葦、香蒲：靠岸一叢一叢 ----------
M_REED = leaf_mat('ZN13_Reed', (.04, .08, .015), (.12, .18, .04), (.2, .26, .07), 0, .3, .5)
M_CAT = bpy.data.materials.new('ZN13_Cattail'); M_CAT.use_nodes = True
next(n for n in M_CAT.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.09, .045, .02, 1)
rb = LeafBuf(); cats = []
for cl in range(9):
    a = rr.uniform(0, 6.283)
    if 1.4 < a < 1.95: continue                                           # 洗衣石板那邊不長
    s_ = shore(a) * rr.uniform(.82, .95); cx, cy = RX * s_ * math.cos(a), RY * s_ * math.sin(a)
    for k in range(rr.randint(40, 70)):
        p = Vector((cx + rr.gauss(0, .3), cy + rr.gauss(0, .3), -.17)); az = rr.uniform(0, 6.283)
        d = (Vector((math.cos(az), math.sin(az), 0)) * rr.uniform(.05, .35) + Vector((0, 0, 1))).normalized()
        sd = Vector((-math.sin(az), math.cos(az), 0)); up = sd.cross(d).normalized()
        g = rr.uniform(.85, 1.2); dry = rr.random() < .15
        t0, t1 = ((2.8 * g, 2.2 * g, 1.5 * g), (3.3 * g, 2.6 * g, 1.8 * g)) if dry else ((.8 * g, .85 * g, .7 * g), (1.3 * g, 1.25 * g, .9 * g))
        rb.leaf(p, d, sd, up, rr.uniform(.9, 1.7), rr.uniform(.008, .014), BLADE, .4, 0, rr.uniform(.2, .6), t0, t1, 12, 2, rr.uniform(-1, 1))
        if rr.random() < .045:                                            # 香蒲的棒狀褐色穗
            top = p + Vector((0, 0, rr.uniform(1.2, 1.6)))
            rb.leaf(p, Vector((0, 0, 1)), Vector((1, 0, 0)), Vector((0, 1, 0)), top.z - p.z, .004, lambda u: 1, .9, 0, 0, (1, 1.1, .8), (1, 1.1, .8), 8, 2)
            bpy.ops.mesh.primitive_cylinder_add(radius=rr.uniform(.012, .018), depth=rr.uniform(.14, .2), vertices=10, location=top - Vector((0, 0, .12)))
            cats.append(bpy.context.object)
objs.append(rb.build('ZN13_Reeds', M_REED))
if cats:
    bpy.ops.object.select_all(action='DESELECT')
    for o in cats: o.select_set(True)
    bpy.context.view_layer.objects.active = cats[0]; bpy.ops.object.join(); cats[0].name = 'ZN13_Cattails'; cats[0].data.materials.append(M_CAT); objs.append(cats[0])

# ---------- 荷葉、荷花：一大片在東南角 ----------
M_LOTUS = leaf_mat('ZN13_LotusLeaf', (.035, .075, .02), (.09, .16, .045), (.16, .24, .08), 14, .15, .35)
M_PET = leaf_mat('ZN13_LotusPetal', (.75, .45, .55), (.95, .75, .8), (1, .85, .9), 4, .45, .4)
lb, pb = LeafBuf(), LeafBuf()
cx, cy = RX * .45, -RY * .35
for k in range(38):
    p = Vector((cx + rr.gauss(0, .8), cy + rr.gauss(0, .55), -.165)); r_ = rr.uniform(.14, .3)
    raised = rr.random() < .25
    if raised: p.z += rr.uniform(.15, .5)
    az = rr.uniform(0, 6.283)
    for q in range(10):                                                   # 一片圓葉＝10 片扇形拼起來，中間微凹、邊緣微翹
        a = az + 6.283 * q / 10
        d = Vector((math.cos(a), math.sin(a), .08 if raised else .02)).normalized(); sd = Vector((-math.sin(a), math.cos(a), 0)); up = sd.cross(d).normalized()
        lb.leaf(p, d, sd, up, r_, r_ * .33, lambda u: max(.05, u ** .6), .0, -.25 if raised else -.08, -.02, (1, 1, 1), (1.1, 1.1, 1.05), 5, 3)
    if raised or rr.random() < .1:
        lb.leaf(Vector((p.x, p.y, -.17)), Vector((0, 0, 1)), Vector((1, 0, 0)), Vector((0, 1, 0)), p.z + .17, .006, lambda u: 1, .9, 0, 0, (.9, 1, .8), (.9, 1, .8), 6, 2)
for k in range(5):                                                       # 荷花：三朵開、兩個花苞，花莖比葉高
    p = Vector((cx + rr.gauss(0, .6), cy + rr.gauss(0, .4), rr.uniform(.35, .7))); bud = k >= 3
    lb.leaf(Vector((p.x, p.y, -.17)), Vector((0, 0, 1)), Vector((1, 0, 0)), Vector((0, 1, 0)), p.z + .06, .006, lambda u: 1, .9, 0, 0, (.9, 1, .8), (.9, 1, .8), 6, 2)
    for ring, (n_, lift, ln) in enumerate(((8, .55, .11), (6, .75, .1))):
        for q in range(n_):
            a = 6.283 * q / n_ + ring * .3
            out = Vector((math.cos(a), math.sin(a), 0)); lift_ = .92 if bud else lift
            d = (out * (1 - lift_) + Vector((0, 0, 1)) * lift_).normalized()
            pb.leaf(p, d, out.cross(d).normalized(), out, ln, .05, OVAL, .35, -.3, 0, (1, .9, .95), (1.05, .8, .9), 6, 3)
objs += [lb.build('ZN13_LotusLeaves', M_LOTUS), pb.build('ZN13_LotusFlowers', M_PET)]

root = bpy.data.objects.new('ZN13_Pond', None); sc.collection.objects.link(root)
for o in objs: o.parent = root
print('TRIS', sum(len(o.data.polygons) * 2 for o in objs if o.type == 'MESH'))
if 'save' in AV:
    bpy.ops.wm.save_as_mainfile(filepath=OUT + f'ZN13_Pond_{TAG}.blend')
if 'norender' not in AV:
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.62, .76, .95, 1)
    sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); sc.collection.objects.link(sun)
    sun.data.energy = 4.5; sun.data.color = (1, .95, .86); sun.data.angle = .012; sun.rotation_euler = (math.radians(47), 0, math.radians(-34))
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 64; sc.cycles.use_denoising = True
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
        for d in pr.devices: d.use = True
        sc.cycles.device = 'GPU'
    except Exception: pass
    sc.view_settings.view_transform = 'AgX'; sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam
    for k, (loc, tg, lens) in {'A': ((2, -11, 5.5), (0, 0, -.3), 28), 'B': ((5.5, -4.8, 1.4), (2, -1, .1), 28)}.items():
        cam.location = loc; cam.data.lens = lens; cam.rotation_euler = (Vector(tg) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = OUT + f'zn13_{TAG}_{k}.png'; bpy.ops.render.render(write_still=True); print('SHOT', k, flush=True)
print('ZN13 DONE')

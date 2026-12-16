# QP01 開花灌木、花叢（核心組 12/15 接手）：五種 × 大小各一
# A 紫野菊  B 白粉花球  C 黃花叢  D 紫色長穗  E 粉紅花灌木（木質枝）
# 花瓣、葉都是一片片彎的小網格；花苞和盛開混在一起；枝條鬆散
# blender -b --factory-startup -P zn10_flowers.py -- <tag> [save] [norender]
import bpy, bmesh, math, random, sys
from mathutils import Vector, Matrix
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
from ct_mats import *

AV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TAG = AV[0] if AV else 't0'
OUT = 'D:/chengtian/4-素材與快取/a1-scene/zones/'
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene

M_PETAL = leaf_mat('QP01_Petal', (.62, .62, .62), (.8, .8, .8), (.85, .85, .85), 3, .4, .45)     # 白底，顏色由頂點色 Tint 給
M_LEAF = leaf_mat('QP01_Leaf', (.03, .065, .012), (.09, .15, .03), (.18, .24, .07), 6, .25, .5)
M_STEM = leaf_mat('QP01_Stem', (.06, .09, .03), (.12, .16, .05), (.14, .18, .06), 0, .1, .55)
M_WOOD = bark_mat('QP01_Twig', value=.55)


def basis(d):
    d = d.normalized()
    s = d.cross(Vector((0, 0, 1))); s = s.normalized() if s.length > 1e-4 else Vector((1, 0, 0))
    return d, s, s.cross(d).normalized()


def curve_pts(org, d0, L_, bend, rr, n=6):
    pts, p, d = [org], Vector(org), Vector(d0).normalized()
    for i in range(n):
        d = (d + Vector((rr.uniform(-.15, .15), rr.uniform(-.15, .15), 0)) + Vector((d.x, d.y, 0)) * bend).normalized()
        p = p + d * (L_ / n); pts.append(p.copy())
    return pts


def stem(buf, pts, w, tint):
    """細莖：沿點列一段段小葉片（對折成 V，從哪邊看都有寬度）"""
    for a, b in zip(pts, pts[1:]):
        d, s, u = basis(b - a)
        buf.leaf(a, d, s, u, (b - a).length, w, lambda q: 1, .9, 0, 0, tint, tint, 2, 2)


def leaves_on(buf, pts, rr, n, L_, W_, shape, tint, droop=.3, fold=.35):
    for k in range(n):
        t = rr.uniform(.05, .85); i = int(t * (len(pts) - 1)); a = pts[i].lerp(pts[i + 1], t * (len(pts) - 1) - i)
        az = rr.uniform(0, 6.283)
        d = (Vector((math.cos(az), math.sin(az), rr.uniform(.0, .6)))).normalized(); d, s, u = basis(d)
        g = rr.uniform(.8, 1.2)
        buf.leaf(a, d, s, u, L_ * rr.uniform(.7, 1.2), W_ * rr.uniform(.8, 1.2), shape, fold, .1, droop, (tint[0] * g, tint[1] * g, tint[2] * g),
                 (tint[0] * g * 1.15, tint[1] * g * 1.15, tint[2] * g * 1.1), 6, 3, rr.uniform(-.5, .5))


def flower(pb, c, face, n, L_, W_, col, rr, cup=.25, bud=False, center=None, cr=.0):
    """一朵花：n 片花瓣繞一圈、微微往上捲成杯；bud＝花苞（花瓣收攏）"""
    d0, s0, u0 = basis(face)
    for k in range(n):
        a = 6.283 * k / n + rr.uniform(-.1, .1)
        out = (s0 * math.cos(a) + u0 * math.sin(a))
        lift = .85 if bud else cup
        d = (out * (1 - lift) + d0 * lift).normalized(); dd, ss, uu = basis(d)
        g = rr.uniform(.9, 1.1)
        pb.leaf(c + out * cr, d, out.cross(d).normalized(), out, L_ * (.55 if bud else 1), W_, OVAL, .15, -.2, .0,
                (col[0] * g * .85, col[1] * g * .85, col[2] * g * .85), (col[0] * g, col[1] * g, col[2] * g), 5, 2)
    if center and not bud:                                  # 花心：一圈短小片疊成小圓丘
        for k in range(10):
            a = 6.283 * k / 10
            out = (s0 * math.cos(a) + u0 * math.sin(a))
            d = (out * .3 + d0).normalized()
            pb.leaf(c - d0 * .002, d, out.cross(d).normalized(), out, cr * 1.4 + .004, cr * 1.1 + .002, OVAL, .3, 0, 0, center, center, 3, 2)


def build(name, kind, size, rr):
    lb, pb, sb = LeafBuf(), LeafBuf(), LeafBuf()
    wood = []
    H = {'A': .6, 'B': .7, 'C': .5, 'D': .75, 'E': 1.0}[kind] * size
    R_ = {'A': .45, 'B': .55, 'C': .45, 'D': .3, 'E': .6}[kind] * size
    nst = {'A': 48, 'B': 15, 'C': 60, 'D': 26, 'E': 11}[kind]
    green = (1, 1, 1)
    if kind != 'E':                                          # 根部一圈貼地的葉，把叢底填滿
        for k in range(int(45 * size)):
            az = rr.uniform(0, 6.283); d, s_, u_ = basis(Vector((math.cos(az), math.sin(az), rr.uniform(.15, .7))))
            g = rr.uniform(.75, 1.15); W_ = {'A': .012, 'B': .05, 'C': .007, 'D': .014}[kind]
            lb.leaf(Vector((rr.uniform(-.06, .06), rr.uniform(-.06, .06), 0)) * size, d, s_, u_, rr.uniform(.08, .16) * (size + .3), W_ * rr.uniform(.8, 1.2) * (size + .3),
                    OVAL if kind == 'B' else BLADE, .3, .05, rr.uniform(.2, .5), (g * .8, g * .8, g * .8), (g, g, g), 8, 3, rr.uniform(-.4, .4))
    for k in range(int(nst * (.6 + .4 * size))):
        az = rr.uniform(0, 6.283); rad = rr.uniform(0, R_ * .25)
        org = Vector((rad * math.cos(az), rad * math.sin(az), 0))
        lean = rr.uniform(.15, .6) if kind != 'D' else rr.uniform(.0, .18)
        d0 = Vector((math.cos(az) * lean, math.sin(az) * lean, 1))
        L_ = H * rr.uniform(.65, 1.05)
        pts = curve_pts(org, d0, L_, .35 if kind in 'AC' else .15, rr)
        if kind == 'E':                                          # 木質枝：分叉，掃描樹皮
            wood.append(bark_tube(f'{name}_br{k}', pts, .014 * size + .006, .004, M_WOOD, seed=rr.uniform(0, 9), amp=.002, NU=12, step=.02, moss=0))
            for j in range(4):
                b0 = pts[rr.randint(2, len(pts) - 2)]; dd = (Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(.4, 1)))).normalized()
                p2 = curve_pts(b0, dd, H * rr.uniform(.2, .4), .3, rr, 3)
                wood.append(bark_tube(f'{name}_tw{k}_{j}', p2, .005, .002, M_WOOD, seed=rr.uniform(0, 9), amp=.001, NU=8, step=.015, moss=0))
                leaves_on(lb, p2, rr, 24, .045 * size + .02, .018 * size + .008, OVAL, green, .2)
                for q in range(rr.randint(3, 6)):
                    flower(pb, p2[-1] + Vector((rr.uniform(-.03, .03), rr.uniform(-.03, .03), .0)), Vector((rr.uniform(-.5, .5), rr.uniform(-.5, .5), 1)),
                           5, .022, .017, (1.0, .45, .6), rr, .3, rr.random() < .3, (1.4, 1.2, .5), .003)
            leaves_on(lb, pts, rr, 34, .05 * size + .02, .02 * size + .008, OVAL, green, .2)
            continue
        stem(sb, pts, .0035 if kind != 'B' else .005, (1, 1, 1))
        tip = pts[-1]; face = (pts[-1] - pts[-2]).normalized()
        if kind == 'A':
            leaves_on(lb, pts, rr, 12, .07, .008, BLADE, green, .4)
            for q in range(rr.randint(2, 5)):                    # 頂上分出幾朵
                c = tip + Vector((rr.uniform(-.04, .04), rr.uniform(-.04, .04), rr.uniform(-.03, .01)))
                flower(pb, c, face + Vector((rr.uniform(-.4, .4), rr.uniform(-.4, .4), 0)), 16, .022, .0045, (.72, .62, 1.0), rr, .12, rr.random() < .2, (1.5, 1.15, .2), .005)
        elif kind == 'B':
            leaves_on(lb, pts, rr, 10, .11 * size + .03, .07 * size + .02, OVAL, green, .35, .2)
            ball = tip + face * .04; rb = rr.uniform(.06, .09) * size + .02
            pink = rr.random() < .45
            for q in range(230):                                 # 花球：很多四瓣小花鋪滿、一層疊一層
                v = Vector((rr.gauss(0, 1), rr.gauss(0, 1), abs(rr.gauss(0, 1)) * 1.3 + .1)).normalized() * rr.uniform(.75, 1.0)
                col = (1.0, .78, .86) if pink else (1.0, .98, .95)
                col = tuple(c_ * rr.uniform(.88, 1.05) for c_ in col)
                flower(pb, ball + v * rb, v.normalized(), 4, .012, .01, col, rr, .05, rr.random() < .12)
        elif kind == 'C':
            leaves_on(lb, pts, rr, 22, .03, .006, BLADE, green, .3)
            for q in range(rr.randint(6, 12)):
                c = tip + Vector((rr.uniform(-.06, .06), rr.uniform(-.06, .06), rr.uniform(-.06, .02)))
                flower(pb, c, Vector((rr.uniform(-.5, .5), rr.uniform(-.5, .5), 1)), 5, .009, .006, (1.25, .95, .12), rr, .2, rr.random() < .25, (1.0, .55, .08), .002)
        elif kind == 'D':
            leaves_on(lb, pts[:4], rr, 6, .08, .014, BLADE, green, .25)
            sp_ = pts[-3:]
            for q in range(36):                                  # 長穗：上段一圈圈的小唇形花，越往上越小、頂上是花苞
                t = q / 35; i = min(int(t * 2), 1); a = sp_[i].lerp(sp_[i + 1], t * 2 - i)
                az = q * 2.4; v = (Vector((math.cos(az), math.sin(az), .5))).normalized()
                col = tuple(c_ * rr.uniform(.85, 1.05) for c_ in (.55, .32, 1.0))
                flower(pb, a + v * .006, v, 3, .011 * (1 - .5 * t), .006, col, rr, .3, t > .8)
    out = [lb.build(name + '_Leaves', M_LEAF), pb.build(name + '_Flowers', M_PETAL)]
    if len(sb.F): out.append(sb.build(name + '_Stems', M_STEM))
    if wood:
        bpy.ops.object.select_all(action='DESELECT')
        for o in wood: o.select_set(True)
        bpy.context.view_layer.objects.active = wood[0]; bpy.ops.object.join(); wood[0].name = name + '_Twigs'; out.append(wood[0])
    r = bpy.data.objects.new(name, None); sc.collection.objects.link(r)
    for o in out: o.parent = r
    return r


rr = random.Random(101)
X = 0
for kind, nm in (('A', 'PurpleAster'), ('B', 'FlowerBall'), ('C', 'YellowBush'), ('D', 'PurpleSpike'), ('E', 'PinkShrub')):
    big = build(f'QP01{kind.lower()}_{nm}_L', kind, 1.0, rr); big.location = (X, 0, 0)
    sm = build(f'QP01{kind.lower()}_{nm}_S', kind, .6, rr); sm.location = (X, -1.0, 0)
    X += 1.35

tot = {}
for o in sc.objects:
    if o.type == 'MESH': tot[o.parent.name] = tot.get(o.parent.name, 0) + len(o.data.polygons) * 2
print('TRIS', tot)
if 'save' in AV:
    bpy.ops.wm.save_as_mainfile(filepath=OUT + f'ZN10_Flowers_{TAG}.blend')

if 'norender' not in AV:
    bpy.ops.mesh.primitive_plane_add(size=40, location=(2.7, 0, 0)); gp = bpy.context.object; gp.name = 'Ground'
    gm = bpy.data.materials.new('G'); gm.use_nodes = True
    next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.12, .09, .065, 1)
    gp.data.materials.append(gm)
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.62, .76, .95, 1); bg.inputs[1].default_value = 1
    sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); sc.collection.objects.link(sun)
    sun.data.energy = 4.5; sun.data.color = (1, .95, .86); sun.data.angle = .012; sun.rotation_euler = (math.radians(47), 0, math.radians(-34))
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 64; sc.cycles.use_denoising = True
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
        for d in pr.devices: d.use = True
        sc.cycles.device = 'GPU'
    except Exception: pass
    sc.view_settings.view_transform = 'AgX'
    sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam
    for k, (loc, tg, lens) in {'A': ((2.7, -5.6, 2.4), (2.7, -.5, .35), 30), 'B': ((.9, -1.4, .9), (.7, 0, .55), 34),
                               'C': ((4.4, -1.6, 1.0), (4.0, 0, .6), 34)}.items():
        cam.location = loc; cam.data.lens = lens
        cam.rotation_euler = (Vector(tg) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = OUT + f'zn10_{TAG}_{k}.png'; bpy.ops.render.render(write_still=True); print('SHOT', k, flush=True)
print('ZN10 DONE')

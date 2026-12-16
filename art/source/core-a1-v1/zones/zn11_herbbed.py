# QP03 藥草花床的植物（核心組 12/15 接手）：每塊約 1×1 m、可以連著擺，四邊不切齊；高 0.3–0.5 m
# 六種：紫色長穗、白色小花密開、黃色花、粉紅花、深綠大葉結小紅果、嫩綠葉還沒開花
# blender -b --factory-startup -P zn11_herbbed.py -- <tag> [save] [norender]
import bpy, math, random, sys
from mathutils import Vector
OUT = 'D:/chengtian/4-素材與快取/a1-scene/zones/'
_s = open(OUT + 'zn10_flowers.py', encoding='utf-8').read()
_argv = sys.argv; sys.argv = ['x']
exec(_s[:_s.index("rr = random.Random(101)")])        # 用 QP01 的花、葉、莖做法
sys.argv = _argv
AV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TAG = AV[0] if AV else 't0'
M_BERRY = bpy.data.materials.new('QP03_Berry'); M_BERRY.use_nodes = True
_b = next(n for n in M_BERRY.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
_b.inputs['Base Color'].default_value = (.45, .02, .015, 1); _b.inputs['Roughness'].default_value = .25; _b.inputs['Coat Weight'].default_value = .4


def patch(name, kind, rr):
    """一塊 1×1 m：裡面種 9–16 株，外緣用雜訊讓邊不齊、越靠邊越矮"""
    lb, pb, sb = LeafBuf(), LeafBuf(), LeafBuf(); berries = []
    n = {'P': 14, 'W': 16, 'Y': 12, 'K': 12, 'R': 9, 'G': 12}[kind]
    for q in range(n):
        while True:
            x, y = rr.uniform(-.55, .55), rr.uniform(-.55, .55)
            edge = max(abs(x), abs(y))
            if edge < .42 + .1 * math.sin(math.atan2(y, x) * 3 + q): break
        sz = rr.uniform(.75, 1.0) * (1.05 - .4 * edge)
        org = Vector((x, y, 0))
        H = {'P': .45, 'W': .32, 'Y': .38, 'K': .35, 'R': .4, 'G': .3}[kind] * sz
        for k in range({'P': 7, 'W': 12, 'Y': 10, 'K': 8, 'R': 5, 'G': 9}[kind]):
            az = rr.uniform(0, 6.283); lean = rr.uniform(.1, .5) if kind != 'P' else rr.uniform(0, .15)
            pts = curve_pts(org + Vector((rr.uniform(-.03, .03), rr.uniform(-.03, .03), 0)), Vector((math.cos(az) * lean, math.sin(az) * lean, 1)), H * rr.uniform(.7, 1.05), .3, rr, 5)
            stem(sb, pts, .003, (1, 1, 1)); tip = pts[-1]; face = (pts[-1] - pts[-2]).normalized()
            if kind == 'P':
                leaves_on(lb, pts[:3], rr, 4, .06, .012, BLADE, (1, 1, 1), .25)
                for i in range(22):
                    t = i / 21; a = pts[-3].lerp(pts[-1], t); azz = i * 2.4; v = Vector((math.cos(azz), math.sin(azz), .5)).normalized()
                    flower(pb, a + v * .005, v, 3, .009 * (1 - .5 * t), .005, (.5, .28, .95), rr, .3, t > .8)
            elif kind == 'W':
                leaves_on(lb, pts, rr, 6, .03, .012, OVAL, (1, 1, 1), .2)
                for i in range(rr.randint(3, 6)):
                    flower(pb, tip + Vector((rr.uniform(-.03, .03), rr.uniform(-.03, .03), rr.uniform(-.02, .01))), Vector((rr.uniform(-.4, .4), rr.uniform(-.4, .4), 1)), 5, .006, .004, (1.05, 1.03, .98), rr, .15, rr.random() < .2, (1.3, 1.1, .4), .0015)
            elif kind == 'Y':
                leaves_on(lb, pts, rr, 6, .045, .02, OVAL, (1.05, 1.05, .9), .25)
                for i in range(rr.randint(1, 3)):
                    flower(pb, tip + Vector((rr.uniform(-.02, .02), rr.uniform(-.02, .02), 0)), face, 5, .014, .01, (1.3, .95, .1), rr, .25, rr.random() < .25, (.9, .45, .05), .003)
            elif kind == 'K':
                leaves_on(lb, pts, rr, 7, .04, .015, OVAL, (1, 1, 1), .25)
                for i in range(rr.randint(1, 3)):
                    flower(pb, tip + Vector((rr.uniform(-.02, .02), rr.uniform(-.02, .02), 0)), face, 5, .016, .012, (1.0, .5, .68), rr, .3, rr.random() < .3, (1.3, 1.1, .5), .003)
            elif kind == 'R':
                leaves_on(lb, pts, rr, 4, .1, .055, OVAL, (.7, .75, .7), .3, .2)
                for i in range(rr.randint(4, 8)):                    # 小紅果一串：沿莖頂往下、每顆短短一根果柄
                    a_ = tip - face * (i * .011); az_ = i * 2.4
                    c = a_ + Vector((math.cos(az_), math.sin(az_), -.3)).normalized() * .011
                    stem(sb, [a_, c], .0012, (1.1, 1.0, .9))
                    bpy.ops.mesh.primitive_uv_sphere_add(radius=rr.uniform(.006, .009), segments=10, ring_count=6, location=c)
                    berries.append(bpy.context.object)
            elif kind == 'G':
                leaves_on(lb, pts, rr, 9, .05, .022, OVAL, (1.25, 1.35, .95), .2)
    out = [lb.build(name + '_Leaves', M_LEAF), sb.build(name + '_Stems', M_STEM)]
    if len(pb.F): out.append(pb.build(name + '_Flowers', M_PETAL))
    if berries:
        bpy.ops.object.select_all(action='DESELECT')
        for o in berries: o.select_set(True)
        bpy.context.view_layer.objects.active = berries[0]; bpy.ops.object.join(); berries[0].name = name + '_Berries'
        berries[0].data.materials.append(M_BERRY); out.append(berries[0])
    r = bpy.data.objects.new(name, None); sc.collection.objects.link(r)
    for o in out: o.parent = r
    return r


rr = random.Random(303)
for i, (k, nm) in enumerate((('P', 'PurpleSpike'), ('W', 'WhiteDense'), ('Y', 'Yellow'), ('K', 'Pink'), ('R', 'RedBerry'), ('G', 'YoungGreen'))):
    patch(f'QP03{"abcdef"[i]}_{nm}', k, rr).location = ((i % 3) * 1.15, -(i // 3) * 1.15, 0)
tot = {}
for o in sc.objects:
    if o.type == 'MESH': tot[o.parent.name] = tot.get(o.parent.name, 0) + len(o.data.polygons) * 2
print('TRIS', tot)
if 'save' in AV:
    bpy.ops.wm.save_as_mainfile(filepath=OUT + f'ZN11_HerbBed_{TAG}.blend')
if 'norender' not in AV:
    bpy.ops.mesh.primitive_plane_add(size=40, location=(1.15, -.6, 0)); gp = bpy.context.object
    gm = bpy.data.materials.new('G'); gm.use_nodes = True
    next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.07, .05, .035, 1)
    gp.data.materials.append(gm)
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
    for k, (loc, tg, lens) in {'A': ((1.15, -4.6, 2.6), (1.15, -.55, .1), 30), 'B': ((1.0, -2.4, .8), (1.15, -1.1, .2), 34)}.items():
        cam.location = loc; cam.data.lens = lens; cam.rotation_euler = (Vector(tg) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = OUT + f'zn11_{TAG}_{k}.png'; bpy.ops.render.render(write_still=True); print('SHOT', k, flush=True)
print('ZN11 DONE')

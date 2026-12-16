# A1 攤位貨物與 MS04 竹架貨台（核心組自己做）
#   物件：Goods_Sack（敞口麻袋，裝穀物）、Goods_Tray_<豆名>（圓竹篩＋一堆豆／辣椒）、Goods_Herb（藥草束）、Goods_Chili（辣椒串）、
#         MS04_HerbRack（竹架，橫桿上掛藥草束與辣椒串）
#   blender -b --factory-startup -P a1_goods.py -- [render]   → a1_goods.blend（＋預覽 a1_goods_preview.png）
import bpy, bmesh, math, random, sys
from mathutils import Vector

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = 'D:/chengtian/4-素材與快取/a1-scene/'
R = random.Random(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; col = sc.collection


def pmat(name, c0, c1, scale=8, rough=.85, bump=.3, wave=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    tc = N.new('ShaderNodeTexCoord')
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 8
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*c0, 1); cr.color_ramp.elements[1].color = (*c1, 1)
    L.new(nz.outputs['Fac'], cr.inputs[0]); L.new(cr.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    h = nz.outputs['Fac']
    if wave:
        wv = N.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = wave; L.new(tc.outputs['Object'], wv.inputs['Vector']); h = wv.outputs['Fac']
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; L.new(h, bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    return m


def gmat(name, c0, c1, cell):
    """顆粒材質：Voronoi 每格一顆豆，顆顆顏色略不同、邊緣凹下去"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    tc = N.new('ShaderNodeTexCoord')
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 1 / cell; L.new(tc.outputs['Object'], vo.inputs['Vector'])
    ve = N.new('ShaderNodeTexVoronoi'); ve.feature = 'DISTANCE_TO_EDGE'; ve.inputs['Scale'].default_value = 1 / cell; L.new(tc.outputs['Object'], ve.inputs['Vector'])
    sep = N.new('ShaderNodeSeparateColor'); L.new(vo.outputs['Color'], sep.inputs[0])
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*c0, 1); cr.color_ramp.elements[1].color = (*c1, 1)
    L.new(sep.outputs[0], cr.inputs[0])
    ed = N.new('ShaderNodeMapRange'); ed.inputs['From Max'].default_value = .18; L.new(ve.outputs['Distance'], ed.inputs['Value'])
    mx = N.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
    L.new(cr.outputs[0], mx.inputs[1]); L.new(ed.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], b.inputs['Base Color'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1.0; bp.inputs['Distance'].default_value = cell * .6
    L.new(ed.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = .45
    return m


M_BURLAP = pmat('G_Burlap', (.24, .19, .12), (.46, .37, .24), 9, .95, .45, wave=420)
M_BAMBOO = pmat('G_Bamboo', (.38, .30, .16), (.62, .52, .32), 20, .6, .3, wave=160)
M_BEAN = {'red': gmat('G_RedBean', (.16, .025, .02), (.40, .07, .05), .0065),
          'soy': gmat('G_Soy', (.50, .38, .15), (.80, .66, .34), .0075),
          'chili': gmat('G_ChiliPile', (.26, .02, .015), (.66, .09, .04), .03),
          'grain': gmat('G_Grain', (.52, .40, .16), (.82, .70, .40), .004)}
M_HERB = pmat('G_Herb', (.12, .16, .05), (.33, .38, .14), 12, .75, .4)
M_HERBDRY = pmat('G_HerbDry', (.30, .28, .12), (.55, .50, .26), 12, .8, .4)
M_CHILI = pmat('G_Chili', (.35, .02, .02), (.70, .08, .04), 6, .35, .2)
M_ROPE = pmat('G_Rope', (.30, .24, .15), (.50, .42, .28), 40, .9, .2)


def obj(name, bm, mat, smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); col.objects.link(o); me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = smooth
    return o


def lathe(name, prof, mat, seg=28, noise=0.0, seed=0):
    """prof: [(r, z)] 由下到上；繞 Z 轉一圈"""
    bm = bmesh.new(); rings = []
    rr = random.Random(seed)
    ph = [rr.uniform(0, 6.28) for _ in range(4)]
    for r, z in prof:
        ring = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            k = 1 + noise * (math.sin(a * 3 + ph[0]) * .5 + math.sin(a * 5 + ph[1]) * .3 + math.sin(z * 9 + a * 2 + ph[2]) * .4)
            ring.append(bm.verts.new((r * k * math.cos(a), r * k * math.sin(a), z)))
        rings.append(ring)
    for j in range(len(rings) - 1):
        for i in range(seg):
            bm.faces.new((rings[j][i], rings[j][(i + 1) % seg], rings[j + 1][(i + 1) % seg], rings[j + 1][i]))
    if prof[0][0] > 0:
        bm.faces.new(rings[0][::-1])
    if prof[-1][0] > 0:
        bm.faces.new(rings[-1])
    return obj(name, bm, mat)


def tube(name, pts, r, mat, seg=8):
    bm = bmesh.new(); rings = []
    for k, p in enumerate(pts):
        p = Vector(p); d = (Vector(pts[min(k + 1, len(pts) - 1)]) - Vector(pts[max(k - 1, 0)])).normalized()
        x = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))).normalized(); y = d.cross(x)
        rk = r(k / (len(pts) - 1)) if callable(r) else r
        rings.append([bm.verts.new(p + (x * math.cos(2 * math.pi * i / seg) + y * math.sin(2 * math.pi * i / seg)) * rk) for i in range(seg)])
    for k in range(len(rings) - 1):
        for i in range(seg):
            bm.faces.new((rings[k][i], rings[k][(i + 1) % seg], rings[k + 1][(i + 1) % seg], rings[k + 1][i]))
    return obj(name, bm, mat)


def group(name, objs, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); col.objects.link(e)
    for o in objs:
        o.parent = e
    e.location = loc
    return e


# ---------- 麻袋：敞口、口緣往外捲、裡面一堆穀物 ----------
def sack(name, fill, h=.52, r=.21, seed=0):
    body = lathe(name + '_Bag', [(r * .9, 0), (r * 1.08, .05), (r * 1.12, h * .45), (r * 1.0, h * .85), (r * .92, h), (r * 1.05, h + .03), (r * 1.12, h - .02), (r * 1.08, h - .05)],
                 M_BURLAP, noise=.06, seed=seed)
    pile = lathe(name + '_Fill', [(r * .93, h - .04), (r * .8, h + .03), (r * .45, h + .08), (0.001, h + .1)], M_BEAN[fill], noise=.05, seed=seed + 1)
    return group(name, [body, pile])


# ---------- 圓竹篩：淺圓盤＋豆堆 ----------
def tray(name, fill, r=.32, seed=0):
    rim = lathe(name + '_Tray', [(r * .82, 0), (r * .9, .005), (r, .045), (r * 1.02, .055), (r * .97, .06), (r * .86, .018), (0.001, .012)], M_BAMBOO, seg=36, noise=.01, seed=seed)
    pile = lathe(name + '_Pile', [(r * .86, .02), (r * .7, .045), (r * .4, .075), (0.001, .085)], M_BEAN[fill], seg=32, noise=.08, seed=seed + 3)
    return group(name, [rim, pile])


# ---------- 藥草束、辣椒串 ----------
def herb(name, L=.45, dry=False, seed=0):
    rr = random.Random(seed); parts = []
    for k in range(26):
        a = rr.uniform(0, 6.28); sp = rr.uniform(.02, .09)
        tip = Vector((math.cos(a) * sp, math.sin(a) * sp, -L * rr.uniform(.75, 1.05)))
        mid = tip * .5 + Vector((0, 0, -.02))
        mt = M_HERBDRY if dry else M_HERB
        parts.append(tube(f'{name}_s{k}', [(0, 0, 0), tuple(mid * .6), tuple(tip)], .003, mt, seg=4))
        bm = bmesh.new()
        for q in range(5):                       # 每根莖 5 片葉，往下垂、往外翻
            t = rr.uniform(.3, 1.0); c = tip * t
            ang = rr.uniform(0, 6.28); out = Vector((math.cos(ang), math.sin(ang), 0))
            ln, wd = rr.uniform(.05, .09), rr.uniform(.015, .028)
            dn = Vector((0, 0, -1)).lerp(out, rr.uniform(.2, .6)).normalized(); sd = out.cross(Vector((0, 0, 1))).normalized()
            v = [bm.verts.new(c), bm.verts.new(c + dn * ln * .5 + sd * wd), bm.verts.new(c + dn * ln + out * .01 * (1 if dry else 0)), bm.verts.new(c + dn * ln * .5 - sd * wd)]
            bm.faces.new(v)
        lo = obj(f'{name}_l{k}', bm, mt); lo.modifiers.new('s', 'SOLIDIFY').thickness = .0015
        parts.append(lo)
    parts.append(tube(f'{name}_tie', [(0, 0, -.03), (0, 0, .06)], .016, M_ROPE, seg=8))
    return group(name, parts)


def chili(name, L=.5, seed=0):
    rr = random.Random(seed); parts = [tube(f'{name}_str', [(0, 0, .02), (0, 0, -L)], .003, M_ROPE, seg=5)]
    n = int(L / .035)
    for k in range(n):
        z = -k * .035 - .02; a = rr.uniform(0, 6.28)
        d = Vector((math.cos(a), math.sin(a), -1.6)).normalized()
        p0 = Vector((math.cos(a) * .01, math.sin(a) * .01, z))
        parts.append(tube(f'{name}_c{k}', [tuple(p0), tuple(p0 + d * .04), tuple(p0 + d * .085 + Vector((0, 0, -.01)))], lambda t: .011 * (1 - .8 * t ** 2) + .002, M_CHILI, seg=6))
    return group(name, parts)


# ---------- MS04 竹架貨台：兩根立柱＋兩根橫桿，掛藥草束和辣椒串，底下竹台 ----------
def rack(name, W=1.8, H=1.9, seed=0):
    rr = random.Random(seed); parts = []
    for s in (-1, 1):
        parts.append(tube(f'{name}_post{s}', [(s * W / 2, 0, 0), (s * W / 2 + rr.uniform(-.02, .02), 0, H)], .03, M_BAMBOO, seg=10))
        parts.append(tube(f'{name}_brace{s}', [(s * W / 2, .35, 0), (s * W / 2, 0, .9)], .018, M_BAMBOO, seg=8))
    for z in (H - .08, H - .55):
        parts.append(tube(f'{name}_bar{z:.2f}', [(-W / 2 - .06, 0, z), (W / 2 + .06, 0, z)], .02, M_BAMBOO, seg=8))
    g = group(name, parts)
    k = 0
    for z in (H - .08, H - .55):
        x = -W / 2 + .14
        while x < W / 2 - .1:
            if rr.random() < .3:
                c = chili(f'{name}_chili{k}', rr.uniform(.35, .55), seed=seed * 50 + k)
            else:
                c = herb(f'{name}_herb{k}', rr.uniform(.32, .5), dry=rr.random() < .45, seed=seed * 50 + k)
            c.parent = g; c.location = (x, 0, z - .02); c.rotation_euler = (rr.uniform(-.06, .06), rr.uniform(-.06, .06), rr.uniform(0, 6.28))
            x += rr.uniform(.16, .24); k += 1
    return g


items = []
for i, f in enumerate(['grain', 'soy', 'red', 'grain']):
    items.append(sack(f'Goods_Sack_{f}{i}', f, h=R.uniform(.45, .58), r=R.uniform(.19, .23), seed=10 + i))
for i, f in enumerate(['red', 'soy', 'chili', 'grain']):
    items.append(tray(f'Goods_Tray_{f}', f, r=R.uniform(.28, .36), seed=30 + i))
items.append(rack('MS04_HerbRack', seed=3))
# 預覽排開
for k, o in enumerate(items):
    o.location = ((k % 5) * .9 - 1.8, (k // 5) * 1.1, 0) if not o.name.startswith('MS04') else (0, 2.6, 0)

if 'render' in ARGS:
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.75, .78, .82, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .6
    sd = bpy.data.lights.new('S', 'SUN'); sd.energy = 3.5; sd.color = (1, .9, .75); so = bpy.data.objects.new('S', sd); col.objects.link(so)
    so.rotation_euler = (math.radians(50), 0, math.radians(-35))
    gp = bpy.data.meshes.new('G'); bmg = bmesh.new(); bmesh.ops.create_grid(bmg, x_segments=1, y_segments=1, size=6); bmg.to_mesh(gp); bmg.free()
    go = bpy.data.objects.new('G', gp); col.objects.link(go); gp.materials.append(pmat('G_Ground', (.3, .28, .26), (.4, .38, .35)))
    cam = bpy.data.cameras.new('C'); cam.lens = 30; co = bpy.data.objects.new('C', cam); col.objects.link(co); sc.camera = co
    co.location = (0, -3.6, 2.4); co.rotation_euler = (Vector((0, 1.1, .5)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.use_denoising = True
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
        for dv in pr.devices: dv.use = True
        sc.cycles.device = 'GPU'
    except Exception as e:
        print(e)
    sc.render.resolution_x, sc.render.resolution_y = 1200, 800
    sc.render.filepath = OUT + 'a1_goods_preview.png'
    bpy.ops.render.render(write_still=True)
    for o in (so, go, co):
        bpy.data.objects.remove(o, do_unlink=True)
for o in items:
    o.location = (0, 0, 0)
bpy.ops.wm.save_as_mainfile(filepath=OUT + 'a1_goods.blend')
print('GOODS DONE', [o.name for o in items], 'tris', sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'))

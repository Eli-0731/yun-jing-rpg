# WL01 溪邊垂柳：粗短歪斜的老樹幹（柳樹皮掃描）、5–7 根往上往外拱的主枝、細枝末端垂下一條條柳條（細長葉一片片）
#   blender -b --factory-startup -P wl01_willow.py -- [quick] [seed=N] [save]
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, noise

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
QUICK = 'quick' in argv
SEED = int(next((a[5:] for a in argv if a.startswith('seed=')), '1'))
OUT = 'D:/chengtian/4-素材與快取/a1-scene/wl01/'
os.makedirs(OUT, exist_ok=True)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
R = random.Random(SEED)
noise.seed_set(SEED)
BARK = 'D:/chengtian/4-素材與快取/polyhaven-bark/bark_willow_02_'


def nodes(m):
    m.use_nodes = True
    return m.node_tree.nodes, m.node_tree.links, next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')


def mat_bark():
    m = bpy.data.materials.new('WL01_Bark'); N, L, B = nodes(m)
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.6, 1.6, .8)
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    out = []
    for suf, cs in (('diff', 'sRGB'), ('rough', 'Non-Color'), ('nor_gl', 'Non-Color')):
        t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(BARK + f'{suf}_2k.png'); t.image.colorspace_settings.name = cs
        t.projection = 'BOX'; t.projection_blend = .3; L.new(mp.outputs[0], t.inputs['Vector']); out.append(t)
    hs = N.new('ShaderNodeHueSaturation'); hs.inputs['Value'].default_value = .5; hs.inputs['Saturation'].default_value = .7; L.new(out[0].outputs['Color'], hs.inputs['Color'])
    L.new(hs.outputs['Color'], B.inputs['Base Color']); L.new(out[1].outputs['Color'], B.inputs['Roughness'])
    nm = N.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.5; L.new(out[2].outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], B.inputs['Normal'])
    return m


def mat_leaf():
    m = bpy.data.materials.new('WL01_Leaf'); N, L, B = nodes(m)
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'lv'
    r = N.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].color = (.10, .17, .03, 1); r.color_ramp.elements[1].color = (.34, .40, .08, 1)
    e = r.color_ramp.elements.new(.6); e.color = (.20, .28, .05, 1)
    L.new(at.outputs['Fac'], r.inputs[0]); L.new(r.outputs['Color'], B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = .5; B.inputs['Transmission Weight'].default_value = .3
    m.use_backface_culling = False
    return m


M_BARK, M_LEAF = mat_bark(), mat_leaf()
M_TWIG = bpy.data.materials.new('WL01_Twig'); _n, _l, _b = nodes(M_TWIG); _b.inputs['Base Color'].default_value = (.22, .2, .1, 1); _b.inputs['Roughness'].default_value = .7


def tube(bm, pts, radii, seg=10, jag=0.0, seed=Vector((0, 0, 0))):
    rings = []
    for k, p in enumerate(pts):
        d = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]).normalized()
        x = d.cross(Vector((0, 0, 1)) if abs(d.z) < .95 else Vector((1, 0, 0))).normalized(); y = d.cross(x)
        ring = []
        for e in range(seg):
            th = 2 * math.pi * e / seg
            rr = radii[k] * (1 + jag * noise.noise(seed + p * 1.5 + Vector((math.cos(th), math.sin(th), 0)) * 1.2))
            ring.append(bm.verts.new(p + (x * math.cos(th) + y * math.sin(th)) * rr))
        rings.append(ring)
    for k in range(len(rings) - 1):
        for e in range(seg):
            bm.faces.new((rings[k][e], rings[k][(e + 1) % seg], rings[k + 1][(e + 1) % seg], rings[k + 1][e]))
    bm.faces.new(rings[0][::-1])


def curve(p0, d0, length, n, bend_up=0.0, wobble=.15, droop=0.0):
    pts = [p0.copy()]; d = d0.normalized(); p = p0.copy()
    for k in range(n):
        d = (d + Vector((R.uniform(-wobble, wobble), R.uniform(-wobble, wobble), bend_up - droop * k / n))).normalized()
        p = p + d * length / n; pts.append(p.copy())
    return pts


bmw = bmesh.new()
# 樹幹：2.8 m 高，粗、往一邊歪、扭
lean = Vector((R.uniform(-.25, .25), R.uniform(-.25, .25), 1)).normalized()
trunk = curve(Vector((0, 0, -.2)), lean, 3.6, 10, .05, .06)
tube(bmw, trunk, [.42 - .14 * (k / 10) + (.12 if k == 0 else 0) for k in range(11)], 16, .18, Vector((SEED, 0, 0)))
# 根部隆起
for k in range(5):
    a = k * 1.26 + R.uniform(-.2, .2)
    pts = [Vector((math.cos(a) * .2, math.sin(a) * .2, .3)), Vector((math.cos(a) * .55, math.sin(a) * .55, .05)), Vector((math.cos(a) * .85, math.sin(a) * .85, -.1))]
    tube(bmw, pts, [.16, .11, .05], 8, .2)
top = trunk[-1]
# 主枝：往上往外拱
tips = []
NB = R.randint(5, 7)
for b in range(NB):
    a = 2 * math.pi * b / NB + R.uniform(-.3, .3)
    d0 = Vector((math.cos(a) * .6, math.sin(a) * .6, 1.25))
    br = curve(top + Vector((math.cos(a) * .15, math.sin(a) * .15, -.2)), d0, R.uniform(4.5, 6.0), 12, -.07, .12)
    tube(bmw, br, [.17 * (1 - k / 13) ** 1.3 + .015 for k in range(13)], 10, .12)
    # 次枝
    for k in range(3, 12):
        for _r in range(2):
            if R.random() < .75:
                a2 = R.uniform(0, 6.28)
                d1 = Vector((math.cos(a2), math.sin(a2), .4)) + (br[k] - br[k - 1]).normalized()
                sb = curve(br[k], d1, R.uniform(1.2, 2.6), 7, -.14, .22)
                tube(bmw, sb, [.04 * (1 - j / 8) + .008 for j in range(8)], 6)
                tips += sb[1:]
                for j in range(2, 7, 2):   # 再分一層細枝
                    d2 = Vector((R.uniform(-1, 1), R.uniform(-1, 1), .2)) + (sb[j] - sb[j - 1]).normalized()
                    tb = curve(sb[j], d2, R.uniform(.6, 1.2), 4, -.2, .25)
                    tube(bmw, tb, [.012, .009, .007, .005, .004], 5)
                    tips += tb[1:]
    tips += br[4:]
wood = bpy.data.meshes.new('WL01_Wood'); bmw.to_mesh(wood); bmw.free()
wo = bpy.data.objects.new('WL01_Wood', wood); sc.collection.objects.link(wo); wood.materials.append(M_BARK)
for p in wood.polygons:
    p.use_smooth = True

# 柳條：從每個枝尖點垂下 1–4 條，長到離地 0.4–1.5 m；每 7 cm 一對細長葉
bms, bml = bmesh.new(), bmesh.new()
lv = bml.verts.layers.float.new('lv')
nstr = 0
for t in tips:
    if R.random() < .35:
        continue
    for _ in range(R.randint(1, 3)):
        L_ = max(.6, t.z - R.uniform(.5, 1.8)) * R.uniform(.3, 1.0) ** .7
        p = t + Vector((R.uniform(-.15, .15), R.uniform(-.15, .15), 0))
        sway = Vector((R.uniform(-.25, .25), R.uniform(-.25, .25), 0))
        n = int(L_ / .055)
        prev = p; col = R.random()
        pts = []
        for k in range(n + 1):
            u = k / n
            q = p + Vector((0, 0, -L_ * u)) + sway * u * u + Vector((0, 0, .2 * math.sin(math.pi * min(1, u * 3)) * (1 - u)))
            pts.append(q)
        # 細枝：三角稜柱
        for k in range(n):
            a_, b_ = pts[k], pts[k + 1]
            d = (b_ - a_).normalized(); x = d.cross(Vector((1, 0, 0))).normalized() * .004
            v = [bms.verts.new(a_ + x), bms.verts.new(a_ - x), bms.verts.new(b_ - x), bms.verts.new(b_ + x)]
            bms.faces.new(v)
        for k in range(1, n):
            for s_ in (-1, 1, 0):
                a = R.uniform(0, 6.28)
                base = pts[k]
                out = Vector((math.cos(a), math.sin(a), 0))
                ld = (out * .55 + Vector((0, 0, -1))).normalized()
                ln = R.uniform(.07, .11) * (.6 + .4 * (k / n)); wd = ln * .17
                side = ld.cross(Vector((0, 0, 1))).normalized() * wd if abs(ld.z) < .99 else Vector((wd, 0, 0))
                vs = [bml.verts.new(base), bml.verts.new(base + ld * ln * .5 + side), bml.verts.new(base + ld * ln), bml.verts.new(base + ld * ln * .5 - side)]
                f = bml.faces.new(vs)
                for vv in vs:
                    vv[lv] = min(1, max(0, col * .5 + R.uniform(0, .5)))
        nstr += 1
tw = bpy.data.meshes.new('WL01_Twigs'); bms.to_mesh(tw); bms.free()
to = bpy.data.objects.new('WL01_Twigs', tw); sc.collection.objects.link(to); tw.materials.append(M_TWIG)
lm = bpy.data.meshes.new('WL01_Leaves'); bml.to_mesh(lm); bml.free()
lo = bpy.data.objects.new('WL01_Leaves', lm); sc.collection.objects.link(lo); lm.materials.append(M_LEAF)
# 屬性轉成點屬性（材質讀 lv）
tris = sum(len(o.data.polygons) for o in (wo, to, lo))
print('WL01 strands', nstr, 'faces', tris)

if 'save' in argv:
    bpy.ops.wm.save_as_mainfile(filepath=OUT + f'WL01_Willow_s{SEED}.blend')
if 'render' in argv:
    bpy.ops.object.light_add(type='SUN'); sun = bpy.context.object; sun.data.energy = 5; sun.data.color = (1, .78, .55); sun.rotation_euler = (math.radians(55), 0, math.radians(-30))
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs['Color'].default_value = (.62, .66, .74, 1); bg.inputs['Strength'].default_value = .7
    bpy.ops.mesh.primitive_plane_add(size=40)
    sc.render.engine = 'CYCLES'
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
        for d in pr.devices:
            d.use = True
        sc.cycles.device = 'GPU'
    except Exception as e:
        print(e)
    sc.cycles.samples = 32; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'
    bpy.ops.object.camera_add(location=(0, -19, 3.5)); c = bpy.context.object; c.data.lens = 28
    c.rotation_euler = (Vector((0, 0, 4.5)) - c.location).to_track_quat('-Z', 'Y').to_euler(); sc.camera = c
    sc.render.resolution_x, sc.render.resolution_y = 1200, 1000
    sc.render.filepath = OUT + f'WL01_s{SEED}.png'; bpy.ops.render.render(write_still=True)
print('WL01 DONE')

# A1 竹叢（核心組自己做，物件清單「竹叢 30 叢」）——概念圖 3 房子後面一片竹林
#   一叢 22–36 根竹稈（高 7–13 m、往外微彎）、竹節、上半段小枝，枝端一簇簇披針形竹葉（葉片是真的薄片，不是貼圖）
#   blender -b --factory-startup -P a1_bamboo.py -- [render]  → a1_bamboo.blend（物件 Bamboo_Clump0..3）
import bpy, bmesh, math, random, sys
from mathutils import Vector, Matrix

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = 'D:/chengtian/4-素材與快取/a1-scene/'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; col = sc.collection


def mat(name, c0, c1, scale, rough, translucent=0.0, wave=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 6
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*c0, 1); cr.color_ramp.elements[1].color = (*c1, 1)
    L.new(nz.outputs['Fac'], cr.inputs[0]); L.new(cr.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    if translucent:
        try:
            b.inputs['Subsurface Weight'].default_value = translucent
        except KeyError:
            pass
    if wave:
        wv = N.new('ShaderNodeTexWave'); wv.bands_direction = 'Z'; wv.inputs['Scale'].default_value = wave
        L.new(tc.outputs['Object'], wv.inputs['Vector'])
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .25; L.new(wv.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    return m


M_CULM = mat('Bamboo_Culm', (.10, .16, .05), (.22, .30, .10), 3, .45, wave=1.4)
M_LEAF = mat('Bamboo_Leaf', (.06, .12, .03), (.20, .30, .07), 2, .55, translucent=.25)


def clump(name, seed):
    R = random.Random(seed)
    bc = bmesh.new(); bl = bmesh.new()
    n = R.randint(22, 36)
    for k in range(n):
        a = R.uniform(0, 6.28); d = R.uniform(0, 1.1) ** .7
        base = Vector((math.cos(a) * d, math.sin(a) * d, 0))
        H = R.uniform(7, 13) * (1 - .25 * d); r0 = R.uniform(.035, .07)
        lean = Vector((math.cos(a), math.sin(a), 0)) * R.uniform(.05, .18) + Vector((R.uniform(-.05, .05), R.uniform(-.05, .05), 0))
        NS = 18; seg = 7; rings = []
        pts = []
        for j in range(NS + 1):
            t = j / NS
            p = base + Vector((0, 0, H * t - H * .12 * max(0, t - .7) ** 2 / .09)) + lean * H * t * t * 1.6       # 越上面越往外彎，竹梢下垂
            pts.append(p)
            rr = r0 * (1 - .65 * t) * (1.08 if j % 2 == 0 and 0 < j < NS else 1)
            ring = [bc.verts.new(p + Vector((math.cos(2 * math.pi * i / seg), math.sin(2 * math.pi * i / seg), 0)) * rr) for i in range(seg)]
            rings.append(ring)
        for j in range(NS):
            for i in range(seg):
                bc.faces.new((rings[j][i], rings[j][(i + 1) % seg], rings[j + 1][(i + 1) % seg], rings[j + 1][i]))
        # 小枝＋葉簇：上 55% 的節上
        for j in range(int(NS * .4), NS + 1):
            for _b in range(R.randint(2, 4)):
                p = pts[j]; ba = R.uniform(0, 6.28)
                dirv = (Vector((math.cos(ba), math.sin(ba), 0)) * .9 + Vector((0, 0, .45))).normalized()
                ln = R.uniform(.6, 1.5) * (1.2 - .5 * j / NS)
                tip = p + dirv * ln + Vector((0, 0, -.15 * ln))
                # 枝（細三角管）
                v0 = [bc.verts.new(p + Vector((math.cos(2 * math.pi * i / 3), math.sin(2 * math.pi * i / 3), 0)) * .008) for i in range(3)]
                v1 = bc.verts.new(tip)
                for i in range(3):
                    bc.faces.new((v0[i], v0[(i + 1) % 3], v1))
                # 葉：沿枝末段一片片，往下垂
                for q in range(R.randint(18, 28)):
                    t = R.uniform(.2, 1.0); c = p.lerp(tip, t) + Vector((R.uniform(-.12, .12), R.uniform(-.12, .12), R.uniform(-.1, .06)))
                    la = R.uniform(0, 6.28)
                    out = Vector((math.cos(la), math.sin(la), 0))
                    dn = (out * .8 + Vector((0, 0, -R.uniform(.3, .9)))).normalized()
                    sd = dn.cross(Vector((0, 0, 1))).normalized()
                    L_, W_ = R.uniform(.15, .25), R.uniform(.02, .032)
                    tw = Vector((0, 0, R.uniform(-.02, .02)))
                    vs = [bl.verts.new(c), bl.verts.new(c + dn * L_ * .35 + sd * W_ + tw), bl.verts.new(c + dn * L_ * .7 + sd * W_ * .6), bl.verts.new(c + dn * L_ - tw * 2),
                          bl.verts.new(c + dn * L_ * .7 - sd * W_ * .6), bl.verts.new(c + dn * L_ * .35 - sd * W_ + tw)]
                    bl.faces.new(vs)
    mc = bpy.data.meshes.new(name + '_Culms'); bc.to_mesh(mc); bc.free()
    ml = bpy.data.meshes.new(name + '_Leaves'); bl.to_mesh(ml); bl.free()
    oc = bpy.data.objects.new(name + '_Culms', mc); col.objects.link(oc); mc.materials.append(M_CULM)
    ol = bpy.data.objects.new(name + '_Leaves', ml); col.objects.link(ol); ml.materials.append(M_LEAF)
    for p in mc.polygons:
        p.use_smooth = True
    e = bpy.data.objects.new(name, None); col.objects.link(e); oc.parent = e; ol.parent = e
    return e, len(mc.polygons) + len(ml.polygons)


cl = []
for i in range(4):
    e, nf = clump(f'Bamboo_Clump{i}', 40 + i)
    cl.append(e); print('CLUMP', i, 'faces', nf)

if 'render' in ARGS:
    for i, e in enumerate(cl):
        e.location = (i * 3.2 - 4.8, 0, 0)
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.75, .8, .88, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .8
    sd = bpy.data.lights.new('S', 'SUN'); sd.energy = 4; sd.color = (1, .85, .65); so = bpy.data.objects.new('S', sd); col.objects.link(so)
    so.rotation_euler = (math.radians(55), 0, math.radians(-40))
    cam = bpy.data.cameras.new('C'); cam.lens = 24; co = bpy.data.objects.new('C', cam); col.objects.link(co); sc.camera = co
    co.location = (0, -17, 3); co.rotation_euler = (Vector((0, 0, 5.5)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.use_denoising = True
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
        for dv in pr.devices: dv.use = True
        sc.cycles.device = 'GPU'
    except Exception as e:
        print(e)
    sc.render.resolution_x, sc.render.resolution_y = 1200, 800
    sc.render.filepath = OUT + 'a1_bamboo_preview.png'
    bpy.ops.render.render(write_still=True)
    for o in (so, co):
        bpy.data.objects.remove(o, do_unlink=True)
    for e in cl:
        e.location = (0, 0, 0)
bpy.ops.wm.save_as_mainfile(filepath=OUT + 'a1_bamboo.blend')
print('BAMBOO DONE')

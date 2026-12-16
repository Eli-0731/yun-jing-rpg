# QP02 芒草（核心組 12/15 接手）：溪邊、田埂邊、山坡的一叢叢芒草
# 細長的葉從根部往外拱、葉中間一條白中脈；秋天抽出銀白帶粉的芒花穗，穗是很多細枝往一邊垂
# blender -b --factory-startup -P zn09_miscanthus.py -- <tag> [save] [norender]
import bpy, bmesh, math, random, sys
from mathutils import Vector
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
from ct_mats import *

AV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TAG = AV[0] if AV else 't0'
OUT = 'D:/chengtian/4-素材與快取/a1-scene/zones/'
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene


def blade_mat(name, dark, light, rib=(.62, .62, .52), trans=.3):
    """芒草葉：平行脈＋中間一條明顯的白中脈"""
    m = leaf_mat(name, dark, light, (light[0] * 1.3, light[1] * 1.3, light[2] * 1.3), 0, trans, .55)
    N, L = m.node_tree.nodes, m.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    src = B.inputs['Base Color'].links[0].from_socket
    uv = N.new('ShaderNodeTexCoord').outputs['UV']; sp = N.new('ShaderNodeSeparateXYZ'); L.new(uv, sp.inputs[0])
    ab = mth(N, L, 'ABSOLUTE', mth(N, L, 'SUBTRACT', sp.outputs['Y'], .5))
    rb = mth(N, L, 'SUBTRACT', 1, mask(N, L, ab, .04, .09))
    L.new(mix(N, L, mth(N, L, 'MULTIPLY', rb, mth(N, L, 'SUBTRACT', 1, mask(N, L, sp.outputs['X'], .7, 1))), src, rib), B.inputs['Base Color'])
    return m


def plume_mat(name, base, tip):
    """芒花：細枝上一串小穗，帶絲毛，逆光會發亮"""
    m = bpy.data.materials.new(name)
    N, L, B = nodes(m)
    uv = N.new('ShaderNodeTexCoord').outputs['UV']; sp = N.new('ShaderNodeSeparateXYZ'); L.new(uv, sp.inputs[0])
    c = mix(N, L, sp.outputs['X'], base, tip)
    c = mix(N, L, mask(N, L, nz(N, L, 40, 4, .6, None, uv), .45, .7), c, (tip[0] * 1.2, tip[1] * 1.2, tip[2] * 1.2))
    vc = N.new('ShaderNodeVertexColor'); vc.layer_name = 'Tint'
    c = mix(N, L, 1, c, vc.outputs[0], 'MULTIPLY')
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .6
    out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
    tr = N.new('ShaderNodeBsdfTranslucent'); L.new(c, tr.inputs['Color'])
    mx = N.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = .45
    L.new(B.outputs[0], mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs['Surface'])
    return m


def STRAND(u):
    return .6 + .4 * math.sin(math.pi * min(1, u * 1.2))


def clump(name, rr, h=1.5, n_leaf=140, n_plume=12, base_r=.18, season='autumn'):
    lb, sb, pb = LeafBuf(), LeafBuf(), LeafBuf()
    if season == 'winter':
        t0, t1 = (2.6, 2.1, 1.5), (3.2, 2.6, 1.9)
    elif season == 'young':
        t0, t1 = (.75, .85, .7), (1.15, 1.25, .95)
    else:
        t0, t1 = (.8, .85, .7), (1.5, 1.4, 1.0)
    for _ in range(n_leaf):                                   # 葉：從根部往外拱，外圈彎得多、葉尖垂下
        az = rr.uniform(0, 6.283); rad = rr.uniform(0, base_r)
        org = Vector((rad * math.cos(az), rad * math.sin(az), 0))
        outer = rad / base_r
        lean = .15 + .75 * outer + rr.uniform(-.1, .2)
        d = (Vector((math.cos(az), math.sin(az), 0)) * lean + Vector((0, 0, 1))).normalized()
        side = Vector((-math.sin(az), math.cos(az), 0)); up = side.cross(d).normalized()
        Ln = h * rr.uniform(.55, 1.0) * (1.1 - .35 * outer)
        g = rr.uniform(.85, 1.2)
        dry = rr.random() < (.9 if season == 'winter' else .14)
        a, b = ((t0[0] * g * 3, t0[1] * g * 2.4, t0[2] * g * 1.9), (t1[0] * g * 2.3, t1[1] * g * 1.9, t1[2] * g * 1.6)) if dry and season != 'winter' else ((t0[0] * g, t0[1] * g, t0[2] * g), (t1[0] * g, t1[1] * g, t1[2] * g))
        lb.leaf(org, d, side, up, Ln, rr.uniform(.009, .015), BLADE, .35, 0, rr.uniform(.5, 1.0) * (.6 + outer), a, b, 16, 2, rr.uniform(-1.2, 1.2))
    if season != 'young':
        for k in range(n_plume):                              # 花莖：比葉高，直直上去、頂端一點點彎
            az = rr.uniform(0, 6.283); rad = rr.uniform(0, base_r * .6)
            org = Vector((rad * math.cos(az), rad * math.sin(az), 0))
            lean = rr.uniform(.04, .28)
            d = (Vector((math.cos(az), math.sin(az), 0)) * lean + Vector((0, 0, 1))).normalized()
            H = h * rr.uniform(1.05, 1.35)
            side = Vector((-math.sin(az), math.cos(az), 0)); up = side.cross(d).normalized()
            sb.leaf(org, d, side, up, H, .0035, lambda u: 1 - .5 * u, .0, 0, .04, (1.4, 1.35, 1.0), (2.2, 2.0, 1.5), 12, 1, 0)
            top = org + d * H - Vector((0, 0, .04))
            fall = Vector((math.cos(az + rr.uniform(-.5, .5)), math.sin(az + rr.uniform(-.5, .5)), 0))
            for j in range(rr.randint(22, 32)):               # 穗：一把細枝從莖頂往上散開，再往一邊垂
                t = j / 20
                ax = (d * 1.0 + fall * rr.uniform(.15, .55) + Vector((rr.uniform(-.25, .25), rr.uniform(-.25, .25), 0))).normalized()
                sd = ax.cross(Vector((0, 0, 1))).normalized() if abs(ax.z) < .99 else Vector((1, 0, 0)); u2 = sd.cross(ax).normalized()
                ln = rr.uniform(.16, .3) * (h / 1.5)
                tint = (rr.uniform(.9, 1.1),) * 3
                o0 = top - d * t * .1
                pb.leaf(o0, ax, sd, u2, ln, .0022, lambda u: 1 - .6 * u, .0, .0, rr.uniform(.15, .45), tint, tint, 6, 1, 0)   # 細枝
                dr = rr.uniform(.15, .45)
                for q in range(12):                           # 枝上一串帶絲毛的小穗，往外斜
                    uq = (q + .5) / 12
                    pq = o0 + ax * (uq * ln) - Vector((0, 0, dr * uq ** 2.2 * ln))
                    sgn = 1 if q % 2 else -1
                    dq = (ax + sd * sgn * rr.uniform(.25, .6) + u2 * rr.uniform(-.3, .3)).normalized()
                    sq = dq.cross(u2).normalized(); uq2 = sq.cross(dq).normalized()
                    pb.leaf(pq, dq, sq, uq2, rr.uniform(.018, .03) * (1.1 - .4 * uq), rr.uniform(.0035, .006), STRAND, .1, 0, .05,
                            tint, (tint[0] * 1.15,) * 3, 3, 1, rr.uniform(-1, 1))
    out = []
    out.append(lb.build(name + '_Leaves', M_LEAF if season != 'winter' else M_LEAF_W))
    if season != 'young':
        out.append(sb.build(name + '_Stems', M_STEM))
        out.append(pb.build(name + '_Plumes', M_PLUME if season == 'autumn' else M_PLUME_W))
    r = bpy.data.objects.new(name, None); sc.collection.objects.link(r)
    for o in out: o.parent = r
    return r


M_LEAF = blade_mat('QP02_Blade', (.05, .085, .025), (.14, .2, .06))
M_LEAF_W = blade_mat('QP02_BladeDry', (.08, .065, .035), (.16, .13, .075), (.3, .27, .2), .2)
M_STEM = leaf_mat('QP02_Stem', (.09, .08, .045), (.2, .17, .1), (.25, .22, .14), 0, .15, .5)
M_PLUME = plume_mat('QP02_Plume', (.32, .24, .22), (.72, .68, .62))           # 秋：銀白、根部帶一點紫粉
M_PLUME_W = plume_mat('QP02_PlumeWinter', (.26, .22, .17), (.5, .45, .37))   # 冬：灰褐、散了一半

rr = random.Random(202)
clump('QP02a_Clump_Large', rr, 1.6, 300, 14, .2).location = (0, 0, 0)
clump('QP02b_Clump_Mid', rr, 1.15, 200, 7, .15).location = (1.4, -.6, 0)
clump('QP02c_Clump_Young', rr, .8, 150, 0, .13, 'young').location = (2.5, .1, 0)
clump('QP02d_Clump_Winter', rr, 1.3, 210, 9, .17, 'winter').location = (-1.3, -.7, 0)

tot = {}
for o in sc.objects:
    if o.type == 'MESH': tot[o.parent.name] = tot.get(o.parent.name, 0) + len(o.data.polygons) * 2
print('TRIS', tot)
if 'save' in AV:
    bpy.ops.wm.save_as_mainfile(filepath=OUT + f'ZN09_Miscanthus_{TAG}.blend')

if 'norender' not in AV:
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0)); gp = bpy.context.object; gp.name = 'Ground'
    gm = bpy.data.materials.new('G'); gm.use_nodes = True
    next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.24, .2, .16, 1)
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
    for k, (loc, tg, lens) in {'A': ((.6, -5.5, 1.5), (.6, 0, .9), 30), 'B': ((.3, -1.9, 1.7), (0, 0, 1.5), 30),
                               'C': ((-3.5, 2.8, 1.2), (.4, -.3, 1.0), 30)}.items():
        cam.location = loc; cam.data.lens = lens
        cam.rotation_euler = (Vector(tg) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = OUT + f'zn09_{TAG}_{k}.png'; bpy.ops.render.render(write_still=True); print('SHOT', k, flush=True)
print('ZN09 DONE')

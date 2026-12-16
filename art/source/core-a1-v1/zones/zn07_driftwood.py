# QR02 倒木（核心組 12/15 接手）：被水沖來卡在溪床的倒木和斷枝
# 樹皮一塊塊剝掉、露出泡水曬白的木頭；下半段沾泥；斷口是撕裂的木刺；枝縫卡枯草和爛葉
# blender -b --factory-startup -P zn07_driftwood.py -- <tag> [save] [norender]
import bpy, bmesh, math, random, sys
from mathutils import Vector
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
from ct_mats import *

AV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TAG = AV[0] if AV else 't0'
OUT = 'D:/chengtian/4-素材與快取/a1-scene/zones/'
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene


def drift_mat(name, peel=.55, silt=.25):
    """bark_mat 的樹皮 + 剝掉處露出的灰白木（木紋順著 UV 的 v＝木頭長邊）＋ 下半段泥漬"""
    m = bpy.data.materials.new(name)
    N, L, B = nodes(m)
    t = {s: tex_img(N, f'bark_brown_02_{s}_1k.jpg', cs).outputs[0] for s, cs in (('diff', 'sRGB'), ('rough', 'Non-Color'), ('nor_gl', 'Non-Color'))}
    vc = N.new('ShaderNodeVertexColor'); vc.layer_name = 'Mask'
    sp = N.new('ShaderNodeSeparateColor'); L.new(vc.outputs[0], sp.inputs[0])
    hs = N.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = .55; hs.inputs['Value'].default_value = .55
    L.new(t['diff'], hs.inputs['Color'])
    bark = mix(N, L, 1, hs.outputs[0], ramp(N, L, sp.outputs[1], [(.15, (.4, .38, .35)), (.5, (1, 1, 1)), (.85, (1.35, 1.3, 1.25))]), 'MULTIPLY')
    uv = N.new('ShaderNodeTexCoord').outputs['UV']
    g1 = nz(N, L, 1, 8, .65, (34, 1.4, 1), uv)          # 細木紋（沿 v）
    g2 = nz(N, L, 1, 4, .5, (9, .6, 1), uv)             # 粗木紋
    g3 = nz(N, L, 2.0, 4, .6)                           # 整塊深淺
    s = mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', g1, .5), mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', g2, .3), mth(N, L, 'MULTIPLY', g3, .2)))
    wood = ramp(N, L, s, [(.36, (.16, .145, .12)), (.5, (.36, .34, .30)), (.66, (.55, .53, .48))])     # 泡水曬白：銀灰
    wood = mix(N, L, 1, wood, ramp(N, L, g1, [(.34, (.3, .27, .24)), (.41, (1, 1, 1))]), 'MULTIPLY')   # 乾裂細縫
    # 剝皮遮罩：一塊塊、邊緣銳利；朝上的面曬得多、剝得多
    pos = N.new('ShaderNodeNewGeometry').outputs['Position']
    pn = mth(N, L, 'ADD', nz(N, L, 1.3, 6, .62, None, pos), mth(N, L, 'MULTIPLY', normal_z(N, L), .12))
    pm = mask(N, L, pn, .62 - peel * .22, .64 - peel * .22)
    edge = mth(N, L, 'SUBTRACT', mask(N, L, pn, .60 - peel * .22, .62 - peel * .22), pm)                # 剝口一圈翹起的暗邊
    c = mix(N, L, pm, bark, wood)
    c = mix(N, L, edge, c, (.05, .04, .03))
    # 泥漬：物件低處偏黃褐，邊界有一條水線
    z = obj_z(N, L)
    sl = mask(N, L, mth(N, L, 'ADD', z, mth(N, L, 'MULTIPLY', nz(N, L, 3, 4, .5), .08)), silt, silt - .06)
    c = mix(N, L, mth(N, L, 'MULTIPLY', sl, .85), c, mix(N, L, 1, c, (.62, .5, .36), 'MULTIPLY'))
    c = mix(N, L, mth(N, L, 'MULTIPLY', mask(N, L, nz(N, L, 26, 5, .6, None, pos), .58, .68), pm), c, (.62, .6, .54))   # 木面曬白斑
    L.new(c, B.inputs['Base Color'])
    nm = N.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.3
    L.new(t['nor_gl'], nm.inputs['Color'])
    # 剝掉處比樹皮低一層，木紋有凹凸
    h = mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', pm, -1), mth(N, L, 'MULTIPLY', mth(N, L, 'MULTIPLY', g1, pm), .5))
    L.new(bump(N, L, h, .7, .012, nm.outputs[0]), B.inputs['Normal'])
    L.new(mix(N, L, pm, t['rough'], (.82, .82, .82)), B.inputs['Roughness'])
    return m


def splinter_caps(o, rr, depth=1.0, worn=.6):
    """把管子兩端的開口封起來，封口是撕裂的木刺（中心往外凸、刺高低不一）"""
    bm = bmesh.new(); bm.from_mesh(o.data); _axis = {}
    col = bm.loops.layers.color.get('Mask'); uvl = bm.loops.layers.uv.get('UV')
    bnd = [e for e in bm.edges if e.is_boundary]
    loops, seen = [], set()
    for e in bnd:
        if e in seen: continue
        lp, cur, v = [], e, e.verts[0]
        while cur and cur not in seen:
            seen.add(cur); lp.append(v); v = cur.other_vert(v)
            cur = next((x for x in v.link_edges if x.is_boundary and x not in seen), None)
        loops.append(lp)
    for lp in loops:
        if len(lp) < 6: continue
        c = sum((v.co for v in lp), Vector()) / len(lp)
        r = sum((v.co - c).length for v in lp) / len(lp)
        nrm = sum(((lp[i].co - c).cross(lp[(i + 1) % len(lp)].co - c) for i in range(len(lp))), Vector()).normalized()
        # 往外的方向：從管子內部指向開口外
        inner = sum((x.co for v in lp for x in (e.other_vert(v) for e in v.link_edges if not e.is_boundary)), Vector())
        k = sum(1 for v in lp for e in v.link_edges if not e.is_boundary)
        out = (c - inner / max(k, 1)).normalized()
        if nrm.dot(out) < 0: nrm = -nrm
        n_ = len(lp); e1 = (lp[0].co - c).normalized(); e2 = nrm.cross(e1).normalized()
        # 12/15 改：封口不再是一圈接到中心點的扇形（看起來像放射狀的車輪）。改成四圈同心環，
        # 每個點高低亂跳＝撕裂的木纖維；新斷的再挑兩三處拉高成長木刺；磨圓的整體圓頂、起伏小
        torn = rr.random() >= worn; seed_ = rr.uniform(0, 50)
        ks = [(rr.randrange(n_), rr.uniform(.6, 1.6) * depth, rr.uniform(.08, .2)) for _ in range(rr.randint(2, 4))] if torn else []
        def spike(i):
            return sum(hh * math.exp(-((min(abs(i - k0), n_ - abs(i - k0)) / n_) / wd) ** 2) for k0, hh, wd in ks)
        rings = [lp]
        # 12/16：撕裂的斷口＝一側斷得長、一側短（像折斷時一半先裂開），交界是鋸齒；整面再加細碎的纖維起伏
        tang = rr.uniform(0, 6.283); tdir = e1 * math.cos(tang) + e2 * math.sin(tang)
        tlen = rr.uniform(.28, .5) * depth; toff = rr.uniform(-.25, .2)
        FR = (.9, .8, .68, .56, .44, .32, .2, .1) if torn else (.78, .55, .32, .12)
        for ri, f_ in enumerate(FR):
            ring = []
            for i, v in enumerate(lp):
                if torn:
                    from mathutils import noise as _nz
                    q = (v.co - c) * f_ / max(r, 1e-4); qa, qb = q.dot(e1), q.dot(e2)
                    side = q.dot(tdir) - toff + .22 * _nz.noise(Vector((qa * 5 + seed_, qb * 5, 1.7)))     # 交界線歪歪扭扭
                    tk = max(0.0, min(1.0, side / .12 + .5)); tk = tk * tk * (3 - 2 * tk)
                    h = .06 + tlen * tk + .09 * _nz.noise(Vector((qa * 7 + seed_, qb * 7, 3.1))) \
                        + .05 * _nz.noise(Vector((qa * 16, qb * 16 + seed_, 5.3))) + spike(i) * max(0, f_ - .5) * 1.2
                else:
                    h = .32 * math.sqrt(max(0, 1 - f_ * f_)) + rr.uniform(-.03, .03)
                ring.append(bm.verts.new(c + (v.co - c) * f_ + out * r * h))
            rings.append(ring)
        tk0 = max(0.0, min(1.0, -toff / .12 + .5)); tk0 = tk0 * tk0 * (3 - 2 * tk0)
        cv = bm.verts.new(c + out * r * ((.06 + tlen * tk0) if torn else .33))
        for R0, R1 in zip(rings, rings[1:]):
            for i in range(n_):
                j = (i + 1) % n_
                f = bm.faces.new((R0[i], R0[j], R1[j], R1[i])); f.material_index = 1; f.smooth = True; _axis[id(f)] = out
                for l_ in f.loops:
                    if col: l_[col] = (0, .5, 0, 1)
                    if uvl: l_[uvl].uv = ((l_.vert.co - c).dot(e1) * .2 / r + .5, (l_.vert.co - c).dot(e2) * .2 / r + .5)
        for i in range(n_):
            j = (i + 1) % n_
            f = bm.faces.new((rings[-1][i], rings[-1][j], cv)); f.material_index = 1; f.smooth = True; _axis[id(f)] = out
            for l_ in f.loops:
                if col: l_[col] = (0, .5, 0, 1)
                if uvl: l_[uvl].uv = ((l_.vert.co - c).dot(e1) * .2 / r + .5, (l_.vert.co - c).dot(e2) * .2 / r + .5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:                         # 斷口上側立的面（木舌的側邊）是順紋的木頭，不是年輪橫切面
        if f.material_index == 1 and abs(f.normal.dot(_axis.get(id(f), f.normal))) < .55: f.material_index = 0
    bm.to_mesh(o.data); bm.free()


def wiggle(a, b, n, amp, rr, up=0.):
    a, b = Vector(a), Vector(b); d = b - a
    side = d.cross(Vector((0, 0, 1))).normalized() if abs(d.normalized().z) < .95 else Vector((1, 0, 0))
    pts = []
    for i in range(n + 1):
        t = i / n
        w = math.sin(t * math.pi) * (rr.uniform(-1, 1) * amp)
        pts.append(a + d * t + side * w + Vector((0, 0, up * math.sin(t * math.pi) + rr.uniform(-.3, .3) * amp)))
    return pts


_END = {}
def end_mat():
    """斷口／端面：泡水曬白的木頭橫切面——同心年輪（被雜訊扭歪）、幾道乾裂、邊緣一圈深色"""
    if 'm' in _END: return _END['m']
    m = bpy.data.materials.new('QR02_EndGrain'); N, L, B = nodes(m)
    uv = N.new('ShaderNodeTexCoord').outputs['UV']
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(uv, sep.inputs[0])
    dx = mth(N, L, 'SUBTRACT', sep.outputs[0], .5); dy = mth(N, L, 'SUBTRACT', sep.outputs[1], .5)
    d = mth(N, L, 'SQRT', mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', dx, dx), mth(N, L, 'MULTIPLY', dy, dy)))
    d = mth(N, L, 'ADD', d, mth(N, L, 'MULTIPLY', nz(N, L, 4, 3, .5, None, uv), .06))
    ring = mth(N, L, 'SINE', mth(N, L, 'MULTIPLY', d, 160))
    c = ramp(N, L, ring, [(-1, (.20, .185, .16)), (1, (.40, .38, .34))], math_in=True) if False else ramp(N, L, mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', ring, .5), .5), [(0, (.19, .175, .15)), (1, (.42, .40, .36))])
    c = mix(N, L, 1, c, ramp(N, L, nz(N, L, 7, 5, .6, None, uv), [(.35, (.6, .6, .6)), (.7, (1.15, 1.12, 1.08))]), 'MULTIPLY')
    vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 3.5; L.new(uv, vo.inputs['Vector'])
    crack = mask(N, L, vo.outputs['Distance'], .025, .0)
    c = mix(N, L, crack, c, (.04, .035, .03))
    c = mix(N, L, mask(N, L, d, .17, .21), c, (.09, .08, .065))        # 邊緣一圈比較暗（樹皮下的邊材）
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .85
    L.new(bump(N, L, mth(N, L, 'SUBTRACT', ring, mth(N, L, 'MULTIPLY', crack, 3)), .4, .004), B.inputs['Normal'])
    _END['m'] = m; return m


def limb(name, pts, r0, r1, mat, rr, amp=.03, step=.02, NU=64, worn=.6, flare=0.):
    o = bark_tube(name, pts, r0, r1, mat, seed=rr.uniform(0, 9), amp=amp, NU=NU, step=step, moss=0, flare=flare)
    o.data.materials.append(end_mat())
    splinter_caps(o, rr, depth=1.2, worn=worn)
    return o


def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); objs[0].name = name
    return objs[0]


def debris(name, spots, rr, mat_g, mat_l):
    """枝縫和根團裡卡的枯草、爛葉"""
    gb, lb = LeafBuf(), LeafBuf()
    for p, s in spots:
        p = Vector(p)
        for _ in range(int(60 * s)):                      # 被水沖成一束、順著水流倒伏的枯草
            az = rr.uniform(-.6, .6); d = Vector((math.cos(az), math.sin(az), rr.uniform(-.15, .25))).normalized()
            side = Vector((-d.y, d.x, 0)).normalized(); up = side.cross(d).normalized()
            g = rr.uniform(.8, 1.3)
            gb.leaf(p + Vector((rr.uniform(-.08, .08), rr.uniform(-.08, .08), rr.uniform(-.03, .05))) * s, d, side, up,
                    rr.uniform(.08, .24) * s, rr.uniform(.003, .006), BLADE, .5, 0, rr.uniform(.6, 1.4),
                    (2.6 * g, 2.0 * g, 1.4 * g), (3.2 * g, 2.5 * g, 1.8 * g), 8, 2, rr.uniform(-1, 1))
        for _ in range(int(22 * s)):                      # 爛葉：褐、黑、皺
            az = rr.uniform(0, 6.283); d = Vector((math.cos(az), math.sin(az), rr.uniform(-.3, .3))).normalized()
            side = Vector((-d.y, d.x, rr.uniform(-.4, .4))).normalized(); up = side.cross(d).normalized()
            k = rr.uniform(.5, 1.6)
            lb.leaf(p + Vector((rr.uniform(-.15, .15), rr.uniform(-.15, .15), rr.uniform(-.05, .06))) * s, d, side, up,
                    rr.uniform(.035, .065), rr.uniform(.014, .026), OVAL, rr.uniform(.5, 1.1), rr.uniform(-.6, .6), rr.uniform(0, .2),
                    (k * .7, k * .55, k * .4), (k * .5, k * .4, k * .3), 6, 3, rr.uniform(-1.5, 1.5))
    a = gb.build(name + '_Grass', mat_g); b = lb.build(name + '_Leaves', mat_l)
    return [a, b]


M_DW = drift_mat('QR02_Driftwood', peel=.6, silt=.22)
M_DW2 = drift_mat('QR02_DriftwoodBare', peel=1.0, silt=.18)        # 皮幾乎剝光的細枝
M_G = leaf_mat('QR02_DryGrass', (.16, .13, .07), (.30, .25, .14), (.34, .30, .2), 0, .2, .75)
M_L = leaf_mat('QR02_DeadLeaf', (.07, .045, .02), (.17, .11, .05), (.22, .15, .08), 6, .1, .7)


def lay(objs, root_name, loc, rz):
    r = bpy.data.objects.new(root_name, None); sc.collection.objects.link(r)
    for o in objs: o.parent = r
    r.location = loc; r.rotation_euler.z = math.radians(rz); return r


# ---------- a：大倒木 4.6 m（12/15 使用者：倒木不用根 → 兩端都是斷口，靠斷枝殘樁和剝皮看出是樹）----------
rr = random.Random(21)
parts = [limb('a_trunk', wiggle((0, 0, .24), (4.6, .3, .17), 6, .12, rr, .05), .24, .14, M_DW, rr, amp=.05, step=.02, NU=96, worn=0.0)]
for k, (t, side, L_) in enumerate(((.18, -1, .3), (.42, 1, .55), (.6, -1, .35), (.78, 1, .7))):     # 斷掉的枝椏殘樁
    a = Vector((4.6 * t, .3 * t, .24 - .07 * t)); d = Vector((rr.uniform(.3, .7), side, rr.uniform(.2, .8))).normalized()
    parts.append(limb(f'a_stub{k}', [a, a + d * L_ * .3, a + d * L_ * .55], .065, .04, M_DW, rr, amp=.012, step=.018, NU=40, worn=.2))
A = join(parts, 'QR02a_Log_L46')
DA = debris('QR02a', [((.4, -.25, .2), 1.1), ((2.0, .2, .4), .8)], rr, M_G, M_L)
lay([A] + DA, 'QR02a', (0, 0, 0), 0)

# ---------- b：分叉的倒木 3 m，一叉斷了 ----------
rr = random.Random(32)
tr = wiggle((0, 0, .16), (3.0, 0, .12), 5, .1, rr)
parts = [limb('b_trunk', tr, .15, .09, M_DW, rr, amp=.035, step=.02, NU=80)]
fa = tr[3]
parts.append(limb('b_fork', [fa, fa + Vector((.5, .35, .08)), fa + Vector((1.1, .62, .12)), fa + Vector((1.6, .72, .1))], .08, .04, M_DW, rr, amp=.012, step=.018, NU=48))
parts.append(limb('b_broken', [tr[1], tr[1] + Vector((.18, -.2, .22)), tr[1] + Vector((.3, -.34, .4))], .07, .055, M_DW, rr, amp=.012, step=.018, NU=40))
for k in range(5):
    t = rr.uniform(.2, .9); a = Vector(tr[0]).lerp(Vector(tr[-1]), t) + Vector((0, 0, .08)); d = Vector((rr.uniform(-.2, .6), rr.choice((-1, 1)), rr.uniform(.0, .7))).normalized()
    parts.append(limb(f'b_twig{k}', [a, a + d * .15, a + d * rr.uniform(.25, .4)], .022, .008, M_DW2, rr, amp=.003, step=.012, NU=20))
B_ = join(parts, 'QR02b_Log_Forked_L30')
DB = debris('QR02b', [((fa.x, fa.y + .1, .24), 1.1)], rr, M_G, M_L)
lay([B_] + DB, 'QR02b', (0, 1.6, 0), 4)

# ---------- c：彎曲的斷枝 2 m，皮剝光 ----------
rr = random.Random(43)
br = wiggle((0, 0, .07), (2.0, .1, .06), 5, .16, rr, .04)
parts = [limb('c_branch', br, .065, .025, M_DW2, rr, amp=.008, step=.016, NU=48)]
for k in range(6):
    a = Vector(br[1 + k % 4]) + Vector((rr.uniform(-.1, .1), 0, .02)); d = Vector((rr.uniform(.2, .9), rr.choice((-1, 1)) * rr.uniform(.4, 1), rr.uniform(-.1, .5))).normalized()
    L_ = rr.uniform(.2, .5)
    parts.append(limb(f'c_twig{k}', [a, a + d * L_ * .5 + Vector((0, 0, .03)), a + d * L_], .02, .006, M_DW2, rr, amp=.002, step=.012, NU=18))
C = join(parts, 'QR02c_Branch_Bare_L20')
lay([C], 'QR02c', (0, -1.3, 0), -6)

# ---------- d：一堆卡住的斷枝 1.6 m（三四根疊在一起，中間塞滿枯草爛葉）----------
rr = random.Random(54)
parts = []
for k, (ang, L_, r_, z0, z1) in enumerate(((.15, 1.5, .055, .055, .05), (-.35, 1.2, .045, .045, .045), (1.2, 1.1, .04, .04, .17), (.75, 1.4, .035, .035, .2), (-1.0, .9, .03, .03, .13))):
    d = Vector((math.cos(ang), math.sin(ang), 0)); c0 = Vector((rr.uniform(-.1, .1), rr.uniform(-.1, .1), 0))
    a, b = c0 - d * L_ * .5, c0 + d * L_ * .5; a.z, b.z = z0, z1                 # 上面兩根一頭著地、一頭架在下面的枝上
    parts.append(limb(f'd_stick{k}', wiggle(a, b, 3, .05, rr), r_, r_ * .5, M_DW if k % 2 else M_DW2, rr, amp=.008, step=.016, NU=36))
D = join(parts, 'QR02d_SnagPile_L16')
DD = debris('QR02d', [((0, 0, .1), 1.5), ((.3, .1, .07), 1.0), ((-.3, -.1, .06), .9)], rr, M_G, M_L)
lay([D] + DD, 'QR02d', (3.6, -1.6, 0), 0)

for o in sc.objects:
    if o.type == 'MESH':
        print('TRIS', o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))

if 'save' in AV:
    bpy.ops.wm.save_as_mainfile(filepath=OUT + f'ZN07_Driftwood_{TAG}.blend')

if 'norender' not in AV:
    bpy.ops.mesh.primitive_plane_add(size=40, location=(2, 0, 0)); gp = bpy.context.object; gp.name = 'Ground'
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
    for k, (loc, tg, lens) in {'A': ((8.5, -6.5, 3.6), (2.2, .1, .2), 30), 'B': ((-1.6, -1.6, 1.1), (.4, .1, .3), 30),
                               'C': ((5.4, -.6, .9), (3.6, -1.6, .15), 34)}.items():
        cam.location = loc; cam.data.lens = lens
        cam.rotation_euler = (Vector(tg) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = OUT + f'zn07_{TAG}_{k}.png'; bpy.ops.render.render(write_still=True); print('SHOT', k, flush=True)
print('ZN07 DONE')

# ---- 12/04 草地第三版（28 項之 20）：先做 24 種草叢／闊葉／三葉草／野花的原型，再用幾何節點大量擺 ----
#   舊版每加一片就呼叫 bmesh.ops，網格越大越慢（12 個鏡頭跑一小時還沒完）；新版是實例，幾十秒就好，也能更密。
#   單獨測試：blender -b --factory-startup -P village_ground.py  → village/ground_test.png
import bpy, math, random, sys
import numpy as np
from mathutils import Vector, noise
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
import ct_mats as K

_R = random.Random(4120)


def _zone_tint(m):
    """同一片草地大塊換色：有的地方偏黃、有的偏深綠（世界座標）"""
    N, L = m.node_tree.nodes, m.node_tree.links
    vc = next(n for n in N if n.type == 'VERTEX_COLOR')
    tgt = [l.to_socket for l in vc.outputs[0].links]
    pos = N.new('ShaderNodeNewGeometry').outputs['Position']
    z = K.ramp(N, L, K.nz(N, L, .22, 4, .6, None, pos), [(.3, (.78, .86, .6)), (.5, (1, 1, 1)), (.7, (1.55, 1.28, .85))])
    c = K.mix(N, L, 1, vc.outputs[0], z, 'MULTIPLY')
    for t in tgt:
        L.new(c, t)


G_BLADE = K.leaf_mat('VG_Blade', (.050, .085, .018), (.12, .165, .04), (.17, .2, .06), 0, .3, .55); _zone_tint(G_BLADE)
G_BROAD = K.leaf_mat('VG_Broad', (.035, .07, .014), (.09, .15, .03), (.2, .26, .08), 6, .22, .5); _zone_tint(G_BROAD)
G_PETAL = K.leaf_mat('VG_Petal', (.62, .6, .55), (.8, .78, .74), (.5, .48, .42), 0, .35, .6)


def _frame(az, lean):
    out = Vector((math.cos(az), math.sin(az), 0)); d = (out * lean + Vector((0, 0, 1))).normalized(); s = Vector((-math.sin(az), math.cos(az), 0))
    return out, d, s, s.cross(d).normalized()


def _finish(buf, name, mats, cut):
    """cut＝[(起始面, 材質序號)…]"""
    o = buf.build(name, mats[0])
    for m in mats[1:]:
        o.data.materials.append(m)
    mi = np.zeros(len(o.data.polygons), np.int32)
    for f0, k in cut:
        mi[f0:] = k
    o.data.polygons.foreach_set('material_index', mi)
    return o


def patch(name, h, n, rad, dry):              # 一片草：很多小叢擠在一起，高矮混
    b = K.LeafBuf(); left = n
    while left > 0:
        k = _R.randint(5, 13); a = _R.uniform(0, 6.28); r = rad * math.sqrt(_R.random())
        hh = h * _R.uniform(.45, 1.15) * (1.1 - .35 * r / rad)
        for _ in range(k):
            az = _R.uniform(0, 6.28); lay = _R.choice((1, .8, .55)); out, d, s, up = _frame(az, _R.uniform(.15, .95) * (1.3 - lay * .5))
            g = _R.uniform(.75, 1.25)
            t0, t1 = ((2.6 * g, 2.0 * g, 1.3 * g), (3.2 * g, 2.3 * g, 1.6 * g)) if _R.random() < dry else ((.6 * g, .6 * g, .55 * g), (1.35 * g, 1.2 * g, .85 * g))
            b.leaf(Vector((r * math.cos(a), r * math.sin(a), -.01)) + out * _R.uniform(0, .03), d, s, up, hh * lay * _R.uniform(.8, 1.15), _R.uniform(.0035, .0062) * (1 + h), K.BLADE, .5, 0, _R.uniform(.15, .6), t0, t1, 4, 2, _R.uniform(-.8, .8))
        left -= k
    return _finish(b, name, [G_BLADE], [])


def plantain(name, n, L, w):                   # 貼地的闊葉草（車前、蒲公英那種）
    b = K.LeafBuf()
    for k in range(n):
        out, d, s, up = _frame(k * 2.4 + _R.uniform(-.3, .3), _R.uniform(1.6, 4.5)); g = _R.uniform(.75, 1.2); q = _R.uniform(.6, 1.1)
        b.leaf(Vector((0, 0, .004 + .002 * k)), d, s, up, L * q, w * q, K.OVAL, .25, .1, _R.uniform(.05, .25), (.8 * g, .8 * g, .75 * g), (1.2 * g, 1.1 * g, .8 * g), 6, 4, _R.uniform(-.3, .3))
    return _finish(b, name, [G_BROAD], [])


def clover(name, n, rad):
    b = K.LeafBuf()
    for _ in range(n):
        a = _R.uniform(0, 6.28); r = rad * math.sqrt(_R.random()); top = Vector((r * math.cos(a), r * math.sin(a), _R.uniform(.025, .07))); g = _R.uniform(.7, 1.15); a0 = _R.uniform(0, 6.28)
        for k in range(3):
            out, d, s, up = _frame(a0 + k * 2.094, _R.uniform(3, 8)); sz = _R.uniform(.013, .021)
            b.leaf(top, d, s, up, sz, sz * .52, lambda u: max(.05, math.sin(math.pi * min(.93, u * .85 + .08)) ** .6), .18, 0, .1, (.75 * g, .85 * g, .8 * g), (1.05 * g, 1.1 * g, .9 * g), 3, 2)
    return _finish(b, name, [G_BROAD], [])


def wildflower(name, n, h, col, eye, petals, size, lf):
    b = K.LeafBuf(); heads = []
    for _ in range(n):
        out, d, s, up = _frame(_R.uniform(0, 6.28), _R.uniform(.05, .4)); L = h * _R.uniform(.6, 1.1); base = Vector((_R.uniform(-.07, .07), _R.uniform(-.07, .07), 0))
        for q in (0, 1.57):                    # 花莖：兩片交叉的細條
            s2 = (s * math.cos(q) + up * math.sin(q)).normalized()
            b.leaf(base, d, s2, d.cross(s2), L, .0018, lambda u: 1, 0, 0, 0, (.8, .9, .8), (1, 1.05, .8), 3, 1)
        heads.append((base + d * L, d))
        for k in range(lf):
            o2, d2, sd, u2 = _frame(_R.uniform(0, 6.28), _R.uniform(.7, 2)); b.leaf(base + d * L * _R.uniform(.02, .6), d2, sd, u2, _R.uniform(.03, .07), _R.uniform(.005, .011), K.OVAL, .3, 0, .3, (.8, .85, .8), (1.1, 1.1, .8), 4, 2)
    f0 = len(b.F)
    for c, d in heads:
        s = d.orthogonal().normalized(); t = d.cross(s); sz = size * _R.uniform(.7, 1.15); op = _R.uniform(.05, .5); g = _R.uniform(.85, 1.1)
        for k in range(petals):
            a = 6.283 * k / petals + _R.uniform(-.1, .1); o2 = s * math.cos(a) + t * math.sin(a); al = (o2 + d * op).normalized(); sd = d.cross(o2).normalized()
            b.leaf(c, al, sd, sd.cross(al) * -1, sz, sz * (1.5 / petals + .08), K.OVAL, .15, .1, .12, tuple(q * g * .8 for q in col), tuple(q * g for q in col), 4, 2)
        for k in range(7):                     # 花心
            a = k * .9; o2 = s * math.cos(a) + t * math.sin(a); al = (o2 * .6 + d).normalized(); sd = d.cross(o2).normalized()
            b.leaf(c + o2 * sz * .05, al, sd, sd.cross(al), sz * .22, sz * .07, K.OVAL, 0, 0, 0, eye, eye, 2, 1)
    return _finish(b, name, [G_BROAD, G_PETAL], [(f0, 1)])


def litter(name):                              # 幾片落葉
    b = K.LeafBuf()
    for _ in range(_R.randint(3, 7)):
        out, d, s, up = _frame(_R.uniform(0, 6.28), 9); g = _R.uniform(.7, 1.3); sz = _R.uniform(.03, .06)
        b.leaf(Vector((_R.uniform(-.25, .25), _R.uniform(-.25, .25), .012)), d, s, up, sz, sz * .28, K.OVAL, .3, .3, -.1, (3.0 * g, 1.2 * g, .9 * g), (3.6 * g, 1.6 * g, 1 * g), 5, 3, .3)
    return _finish(b, name, [G_BROAD], [])


def build_protos():
    P = {}
    P['low'] = [patch(f'p{k:02d}', _R.uniform(.07, .12), 120, .24, .07) for k in range(6)]
    P['mid'] = [patch(f'p{k:02d}', _R.uniform(.15, .24), 110, .2, .12) for k in range(6, 11)]
    P['tall'] = [patch(f'p{k:02d}', _R.uniform(.34, .5), 60, .10, .2) for k in range(11, 14)]
    P['broad'] = [plantain(f'p{k:02d}', _R.randint(7, 13), _R.uniform(.09, .16), _R.uniform(.018, .03)) for k in range(14, 17)]
    P['clover'] = [clover(f'p{k:02d}', 46, .16) for k in range(17, 19)]
    Y = (.85, .52, .02)
    P['flower'] = [wildflower('p19', 7, .2, (1.1, 1.1, 1.1), Y, 11, .012, 3), wildflower('p20', 6, .16, (1.2, .85, .06), Y, 6, .011, 3),
                   wildflower('p21', 6, .24, (.62, .42, .95), Y, 10, .013, 4), wildflower('p22', 6, .17, (1.1, .62, .72), (.9, .8, .4), 5, .011, 3)]
    P['litter'] = [litter('p23'), litter('p24')]
    coll = bpy.data.collections.new('VG_Protos'); ids = {}
    for k, obs in P.items():
        for o in obs:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            coll.objects.link(o); ids.setdefault(k, []).append(int(o.name[1:3]))
    return coll, ids                           # 集合不連到場景，只拿來當實例來源


def scatter(name, pts, coll):
    """pts＝[(x, y, z, 角度, 大小, 原型編號)]"""
    A = np.array(pts, np.float32); me = bpy.data.meshes.new(name); me.vertices.add(len(A)); me.vertices.foreach_set('co', A[:, :3].copy().ravel())
    at = me.attributes.new('rot', 'FLOAT_VECTOR', 'POINT'); rv = np.zeros((len(A), 3), np.float32); rv[:, 2] = A[:, 3]; at.data.foreach_set('vector', rv.ravel())
    me.attributes.new('siz', 'FLOAT', 'POINT').data.foreach_set('value', A[:, 4].copy()); me.attributes.new('pid', 'INT', 'POINT').data.foreach_set('value', A[:, 5].astype(np.int32))
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    g = bpy.data.node_groups.new(name, 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = g.nodes, g.links; gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput'); iop = N.new('GeometryNodeInstanceOnPoints'); ci = N.new('GeometryNodeCollectionInfo')
    ci.inputs['Collection'].default_value = coll; ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
    def na(nm, t):
        n = N.new('GeometryNodeInputNamedAttribute'); n.data_type = t; n.inputs['Name'].default_value = nm; return n.outputs['Attribute']
    L.new(gi.outputs[0], iop.inputs['Points']); L.new(ci.outputs[0], iop.inputs['Instance']); iop.inputs['Pick Instance'].default_value = True
    e2r = N.new('FunctionNodeEulerToRotation'); L.new(na('rot', 'FLOAT_VECTOR'), e2r.inputs[0])
    L.new(na('pid', 'INT'), iop.inputs['Instance Index']); L.new(e2r.outputs[0], iop.inputs['Rotation']); L.new(na('siz', 'FLOAT'), iop.inputs['Scale']); L.new(iop.outputs[0], go.inputs[0])
    o.modifiers.new('GN', 'NODES').node_group = g
    return o


def pick(x, y, ids):
    """看位置決定長什麼：疏密、高矮、花都一團一團，不平均"""
    cl = noise.noise(Vector((x * .35, y * .35, 1.7))); fl = noise.noise(Vector((x * .22, y * .22, 8.1))); hi = noise.noise(Vector((x * .16, y * .16, 4.4)))
    r = _R.random()
    if r < .012 + max(0, fl) * .16:
        k = 'flower'; j = int((noise.noise(Vector((x * .12, y * .12, 12.))) * .5 + .5) * 5.2) % 4; return ids[k][j if _R.random() < .75 else _R.randrange(4)], _R.uniform(.8, 1.3)
    if r < (.27 if cl > .3 else .10): return _R.choice(ids['clover' if cl > .12 else 'broad']), _R.uniform(.8, 1.35)
    if r < .31: return _R.choice(ids['litter']), 1
    if hi > .18 and r < .62: return _R.choice(ids['mid']), _R.uniform(.8, 1.25)
    if hi > .3 and r < .72: return _R.choice(ids['tall']), _R.uniform(.7, 1.1)
    return _R.choice(ids['low']), _R.uniform(.75, 1.3) * (1 + .35 * cl)


if 'VIEWS' not in globals():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
_coll, _ids = build_protos()
if 'VIEWS' in globals():
    _pts = []
    for code in ONLY:
        if code not in cams:
            continue
        _v = CAM_OVERRIDE.get(code, (cams[code][2], cams[code][3])); cp, ct = Vector(_v[0][:2]), Vector(_v[1][:2]); fwd = (ct - cp).normalized(); side = Vector((-fwd.y, fwd.x))
        for _ in range(30000 if not QUICK else 20000):
            dd = _R.uniform(.8, 55); p = cp + fwd * dd + side * _R.uniform(-.85, .85) * (dd + 1)
            if not is_grass(p.x, p.y) or _inside_house(p.x, p.y, .0):
                continue
            if noise.noise(Vector((p.x * .6, p.y * .6, 3.3))) < -.33 and _R.random() < .8:     # 偶爾露一塊土
                continue
            i_, s_ = pick(p.x, p.y, _ids); _pts.append((p.x, p.y, gh(p.x, p.y) - .005, _R.uniform(0, 6.28), s_ * (1 + max(0, dd - 18) * .012), i_))
    scatter('V_GroundCover', _pts, _coll); print('GROUNDCOVER', len(_pts), flush=True)
else:
    sc = bpy.context.scene
    bpy.ops.mesh.primitive_plane_add(size=60); gm = bpy.data.materials.new('g'); N, L, B = K.nodes(gm)
    L.new(K.ramp(N, L, K.nz(N, L, 3, 8, .7, None, N.new('ShaderNodeTexCoord').outputs['Object']), [(.35, (.09, .08, .035)), (.65, (.2, .18, .09))]), B.inputs['Base Color']); bpy.context.object.data.materials.append(gm)
    _pts = []
    for _ in range(26000):
        dd = _R.uniform(.8, 30); x = _R.uniform(-.8, .8) * (dd + 1); y = dd - 4
        if noise.noise(Vector((x * .6, y * .6, 3.3))) < -.33 and _R.random() < .8:
            continue
        i_, s_ = pick(x, y, _ids); _pts.append((x, y, 0, _R.uniform(0, 6.28), s_, i_))
    scatter('Test', _pts, _coll)
    bpy.ops.object.light_add(type='SUN'); s = bpy.context.object; s.data.energy = 5.5; s.data.color = (1, .95, .86); s.rotation_euler = (math.radians(40), 0, math.radians(25))
    sc.world = sc.world or bpy.data.worlds.new('w'); sc.world.use_nodes = True; bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.6, .75, .95, 1); bg.inputs[1].default_value = .9
    bpy.ops.object.camera_add(location=(0, -4, 1.65)); c = bpy.context.object; c.rotation_euler = (math.radians(76), 0, 0); c.data.lens = 26; sc.camera = c
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 64; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'
    try:
        p_ = bpy.context.preferences.addons['cycles'].preferences; p_.compute_device_type = 'OPTIX'; p_.get_devices()
        for d in p_.devices: d.use = True
        sc.cycles.device = 'GPU'
    except Exception as e: print('CPU', e)
    sc.render.resolution_x, sc.render.resolution_y = 1500, 1000; sc.render.filepath = 'D:/chengtian/4-素材與快取/a1-scene/village/ground_test.png'; bpy.ops.render.render(write_still=True); print('GROUND DONE')

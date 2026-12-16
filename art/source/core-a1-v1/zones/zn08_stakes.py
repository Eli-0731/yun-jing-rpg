# QR06 木樁護岸（核心組 12/15 接手）：溪邊一排打進土裡的木樁，樁間橫編樹枝，後面填石頭，樁頭被打得開花
# blender -b --factory-startup -P zn08_stakes.py -- <tag> [save] [norender]
import bpy, bmesh, math, random, sys
from mathutils import Vector
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
from ct_mats import *

AV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TAG = AV[0] if AV else 't0'
OUT = 'D:/chengtian/4-素材與快取/a1-scene/zones/'
_src = open(OUT + 'zn07_driftwood.py', encoding='utf-8').read()
exec(_src[_src.index('def drift_mat'):_src.index("M_DW = drift_mat")])      # 共用倒木的材質、封口、枝條函式
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene


def head_mat(name, old=False):
    """樁頭：新砍的木頭是淺黃，被槌打到纖維散開、邊上發黑；舊的發灰"""
    m = bpy.data.materials.new(name)
    N, L, B = nodes(m)
    g1 = nz(N, L, 1, 8, .65, (40, 40, 1.4)); g2 = nz(N, L, 3, 4, .55)
    cols = [(.3, (.06, .05, .04)), (.55, (.14, .125, .1)), (.75, (.22, .2, .17))] if old else [(.3, (.1, .06, .028)), (.55, (.21, .14, .07)), (.75, (.3, .22, .12))]
    c = ramp(N, L, mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', g1, .6), mth(N, L, 'MULTIPLY', g2, .4)), cols)
    pos = N.new('ShaderNodeNewGeometry').outputs['Position']
    rad = nz(N, L, 1, 3, .5, (60, 60, 60), pos)                                     # 槌裂的細縫
    c = mix(N, L, mask(N, L, rad, .62, .66), c, (.02, .015, .01))
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .9
    L.new(bump(N, L, g1, .8, .004), B.inputs['Normal'])
    return m


def stake(name, x, y, h, r, mat, mhead, rr, lean=.03):
    """一根樁：打進土 .35 m、露出 h；頂端被槌開花（纖維往外翻、一圈裂口）"""
    top = Vector((x + rr.uniform(-lean, lean), y + rr.uniform(-lean, lean), h))
    pts = [Vector((x, y, -.35)), Vector((x, y, 0)).lerp(top, .5) + Vector((rr.uniform(-.01, .01), rr.uniform(-.01, .01), 0)), top]
    o = bark_tube(name, pts, r, r * .92, mat, seed=rr.uniform(0, 9), amp=.012, NU=40, step=.016, moss=0)
    # 開花的頭：一圈往外翻的短木纖維，中間凹下去
    bm = bmesh.new(); vs = []
    n_ = 28
    for i in range(n_):
        a = 6.283 * i / n_
        o_ = Vector((math.cos(a), math.sin(a), 0))
        k = rr.uniform(.9, 1.6) if rr.random() < .7 else rr.uniform(1.6, 2.2)      # 有幾根纖維翻得特別開
        for j, (rad, dz) in enumerate(((r * .96, -.035), (r * (1.0 + .3 * (k - 1)), -.006 + .01 * k), (r * (.55 + .2 * rr.random()), .004 + .008 * rr.random()), (r * .1, -.008))):
            vs.append(bm.verts.new(top + o_ * rad + Vector((0, 0, dz + rr.uniform(-.004, .004)))))
    for i in range(n_):
        i2 = (i + 1) % n_
        for j in range(3):
            bm.faces.new((vs[i * 4 + j], vs[i2 * 4 + j], vs[i2 * 4 + j + 1], vs[i * 4 + j + 1]))
    hd = mesh_obj(bm, name + '_Head', mhead)
    return [o, hd]


def wattle(name, xs, y, z0, rows, mat, rr):
    """樁間橫編的樹枝：一排一排，在樁前樁後交錯穿過"""
    out = []
    for k in range(rows):
        z = z0 + k * .046 + rr.uniform(-.006, .006)
        ph = k % 2
        pts = []
        x0, x1 = xs[0] - rr.uniform(.05, .25), xs[-1] + rr.uniform(.05, .25)
        pts.append(Vector((x0, y + (.05 if ph else -.05), z)))
        for i, sx in enumerate(xs):
            pts.append(Vector((sx, y + (.07 if (i + ph) % 2 else -.07), z + rr.uniform(-.012, .012))))
        pts.append(Vector((x1, y + (.05 if (len(xs) + ph) % 2 else -.05), z)))
        out.append(limb(f'{name}_w{k}', pts, rr.uniform(.019, .026), rr.uniform(.012, .018), mat, rr, amp=.004, step=.016, NU=18, worn=.0))
        if rr.random() < .3:                              # 枝上留著的小側枝
            t = rr.uniform(.2, .8); a = pts[0].lerp(pts[-1], t); d = Vector((rr.uniform(-.4, .4), rr.choice((-1, 1)) * .5, rr.uniform(.2, .8))).normalized()
            out.append(limb(f'{name}_tw{k}', [a, a + d * .1, a + d * rr.uniform(.16, .26)], .009, .004, mat, rr, amp=.002, step=.01, NU=12, worn=.0))
    return out


def backfill(name, x0, x1, y, h, mat, rr):
    """樁後面填的溪石：堆到編枝的高度，上面高低不平"""
    out = []; n = 0; placed = []
    for _ in range(int((x1 - x0) * 90)):
        s_ = rr.uniform(.07, .17); px = rr.uniform(x0, x1); dy = rr.uniform(0, .55); py = y + .1 + s_ * .5 + dy
        top = h * (1 - dy / .75) ** 1.3                                     # 靠編枝那邊堆到最高，往後斜下去
        pz = s_ * .35                                                       # 從地上往上疊：找下面已經有的石頭
        for (qx, qy, qz, qs) in placed:
            if abs(qx - px) < (qs + s_) * .55 and abs(qy - py) < (qs + s_) * .55: pz = max(pz, qz + (qs + s_) * .33)
        if pz > top + .05: continue
        placed.append((px, py, pz, s_))
        st = rock(f'{name}_s{n}', (s_, s_ * rr.uniform(.7, 1), s_ * rr.uniform(.55, .8)), mat, seed=rr.randrange(999), round_=.85, cuts=4, crack=.3, sub=3)
        st.location = (px, py, pz); st.rotation_euler = (rr.uniform(0, 3), rr.uniform(0, 3), rr.uniform(0, 3)); out.append(st); n += 1
    return out


def bank(name, L_, nst, old, rr, loc, rz, broken=0):
    """一段護岸：L_ 長、nst 根樁；old＝舊的（灰、長苔、有一兩根斷掉歪掉）"""
    mb = bark_mat(f'{name}_Bark', value=.6 if old else .8, moss=(.03, .042, .011)) if True else None
    mh = head_mat(f'{name}_Head', old)
    mw = bark_mat(f'{name}_Wattle', value=.55 if old else .85, warm=(1.0, .9, .78))
    ms = stone(f'{name}_Stone', GRANITE, moss=.55 if old else .2)
    if old: mossify(mb, .9, .1); mossify(mw, .7, .05)
    xs = [L_ * i / (nst - 1) for i in range(nst)]
    objs = []
    for i, x in enumerate(xs):
        h = rr.uniform(.72, .86)
        if old and i in broken: h = rr.uniform(.35, .5)
        objs += stake(f'{name}_k{i}', x, 0, h, rr.uniform(.055, .075), mb, mh, rr, lean=.06 if old else .025)
    objs += wattle(name, xs, 0, .04, 14 if not old else 10, mw, rr)
    objs += backfill(name, -.1, L_ + .1, 0, .55 if not old else .4, ms, rr)
    root = bpy.data.objects.new(name, None); sc.collection.objects.link(root)
    for o in objs: o.parent = root
    root.location = loc; root.rotation_euler.z = math.radians(rz)
    return root


rr = random.Random(606)
bank('QR06a_StakeBank_L30', 3.0, 7, False, rr, (0, 0, 0), 0)
bank('QR06b_StakeBank_L20', 2.0, 5, False, rr, (0, -2.2, 0), 0)
bank('QR06c_StakeBank_Old_L30', 3.0, 7, True, rr, (3.8, -1.2, 0), 0, broken=(2, 5))

for o in sc.objects:
    if o.type == 'MESH' and o.parent and not o.parent.parent: pass
tot = {}
for o in sc.objects:
    if o.type == 'MESH': tot[o.parent.name] = tot.get(o.parent.name, 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
print('TRIS', tot)

if 'save' in AV:
    bpy.ops.wm.save_as_mainfile(filepath=OUT + f'ZN08_StakeBank_{TAG}.blend')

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
    for k, (loc, tg, lens) in {'A': ((5.5, -7.5, 3.0), (2.6, -.8, .3), 32), 'B': ((1.0, -1.6, .9), (1.4, .2, .5), 32),
                               'C': ((5.2, -3.6, 1.2), (5.0, -1.2, .4), 32)}.items():
        cam.location = loc; cam.data.lens = lens
        cam.rotation_euler = (Vector(tg) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = OUT + f'zn08_{TAG}_{k}.png'; bpy.ops.render.render(write_still=True); print('SHOT', k, flush=True)
print('ZN08 DONE')

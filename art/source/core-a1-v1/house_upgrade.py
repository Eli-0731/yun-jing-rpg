# 12/04 房子升級（28 項之 1 窗、2 門、4 牆和石腳、7 石階）：打開 gen/Hxx.blend，換掉窗、門、灰泥、石腳、石階、木頭材質 → gen2/Hxx.blend
#   blender -b --factory-startup -P house_upgrade.py -- slot=H03 [in=別的.blend] [out=別的.blend]
import bpy, bmesh, math, random, sys, os, json
from mathutils import Vector, Matrix, noise
argv = sys.argv[sys.argv.index('--') + 1:]; ARG = {a.split('=')[0]: a.split('=', 1)[1] for a in argv if '=' in a}
SLOT = ARG['slot']; P = SLOT + '_'; A1 = 'D:/chengtian/4-素材與快取/a1-scene/'; os.makedirs(A1 + 'gen2', exist_ok=True)
SRC = ARG.get('in', A1 + f'gen/{SLOT}.blend'); DST = ARG.get('out', A1 + f'gen2/{SLOT}.blend')
bpy.ops.wm.open_mainfile(filepath=SRC)
sc = bpy.context.scene
for o in list(bpy.data.objects):
    if o.type in ('LIGHT', 'CAMERA') or o.name.startswith('Plane'):
        bpy.data.objects.remove(o, do_unlink=True)
old_mats = {m.name: m for m in bpy.data.materials}
CFGALL = json.load(open(A1 + 'qx_house_configs.json', encoding='utf-8')); CFG = CFGALL[SLOT]
UP = json.load(open(A1 + 'house_upgrade.json', encoding='utf-8')).get(SLOT, {})
seed = int(SLOT[1:]) * 11 + 5; R = random.Random(seed)
exec(open(A1 + 'qx_house_lib.py', encoding='utf-8').read()); load_lib(globals(), seed=seed)
WINDOW_KIT_LIB = True
exec(open(A1 + 'qx_window_kit.py', encoding='utf-8').read())
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
import ct_mats as K
for im in bpy.data.images:
    if im.filepath and not os.path.exists(bpy.path.abspath(im.filepath)):
        q = 'D:/chengtian/4-素材與快取/polyhaven-village/' + os.path.basename(im.filepath.replace(chr(92), '/'))
        if os.path.exists(q): im.filepath = q; im.reload()
bpy.context.view_layer.update()
base = lambda o: o.name.split('.')[0][len(P):]


def bb(o):
    c = [o.matrix_world @ Vector(v) for v in o.bound_box]
    return Vector([min(p[i] for p in c) for i in range(3)]), Vector([max(p[i] for p in c) for i in range(3)])


def rm(pred):
    n = 0
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and o.name.startswith(P) and pred(base(o), o):
            bpy.data.objects.remove(o, do_unlink=True); n += 1
    return n


# ---- 牆：讀出每面牆的多邊形、平面、朝外方向 ----
WALL = []
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o.name.startswith(P) and base(o) in ('Front', 'Back', 'L', 'R', 'GableL', 'GableR'):
        o.modifiers.clear(); _p = [o.matrix_world @ v.co for v in o.data.vertices]; a = Vector([min(p[i] for p in _p) for i in range(3)]); b = Vector([max(p[i] for p in _p) for i in range(3)]); ax = 'y' if (b.y - a.y) < (b.x - a.x) else 'x'; k = 1 if ax == 'y' else 0
        out = 1 if (a[k] + b[k]) / 2 > 0 else -1; face = b[k] if out > 0 else a[k]
        vs = [o.matrix_world @ v.co for v in o.data.vertices]; vs = [v for v in vs if abs(v[k] - face) < 1e-3]
        u = 0 if ax == 'y' else 1; pts2 = [(v[u], v.z) for v in vs]; cx = sum(p[0] for p in pts2) / len(pts2); cz = sum(p[1] for p in pts2) / len(pts2)
        pts2.sort(key=lambda p: math.atan2(p[1] - cz, p[0] - cx))
        WALL.append(dict(o=o, ax=ax, out=out, face=face, poly=pts2, holes=[], thick=b[k] - a[k]))
W = max(max(p[0] for p in w['poly']) for w in WALL if w['ax'] == 'y') * 2; PLZ = min(p[1] for w in WALL for p in w['poly'])
print(SLOT, 'WALLS', len(WALL), 'W', round(W, 2), 'PL', round(PLZ, 2))


def wall_of(c, n):
    ax = 'y' if abs(n.y) > .5 else 'x'; s = n.y if ax == 'y' else n.x
    for w in WALL:
        if w['ax'] == ax and w['out'] * s > 0: return w


def faceof(n): return 'front' if n.y < -.5 else 'back' if n.y > .5 else 'left' if n.x < 0 else 'right'


# ---- 1. 窗 ----
WN = []
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o.name.startswith(P) and base(o).startswith('Win') and base(o).endswith('_glow'):
        a, b = bb(o); c = (a + b) / 2; d = b - a
        n = Vector((0, math.copysign(1, c.y), 0)) if d.y < d.x else Vector((math.copysign(1, c.x), 0, 0))
        dark = bool(o.data.materials and 'Dark' in o.data.materials[0].name)
        WN.append([c, n, max(d.x, d.y), d.z, dark])
rm(lambda k, o: k.startswith('Win') and '_eave' not in k)
CYC = ('W1', 'W2', 'W6', 'W4'); ci = seed % 4
WN.sort(key=lambda q: (faceof(q[1]), q[0].z, q[0].x, q[0].y)); cnt = {}
NM = 0
for c, n, ww, hh, dark in WN:
    fc = faceof(n); fl = 2 if c.z > 3.2 else 1; key = f'{fc}{fl}'; i = cnt.get(key, 0); cnt[key] = i + 1
    spec = UP.get('win', {}).get(key); kd = None; lit = not dark
    sh = UP.get('shift', {}).get(key, {}).get(str(i))      # 12/06 窗戶沿牆位移（例：H10 二樓中間兩扇對齊門）
    if sh: c = c + (Vector((sh, 0, 0)) if fc in ('front', 'back') else Vector((0, sh, 0)))
    if spec:
        e = spec[min(i, len(spec) - 1)]; kd = e if isinstance(e, str) else e[0]
        if not isinstance(e, str):
            ww, hh = e[1] or ww, e[2] or hh
            if len(e) > 3: lit = bool(e[3])
    if kd == 'x': continue
    if kd is None:
        if hh / ww > 1.55: kd = 'W5'
        elif ww >= 1.25: kd = 'W3'
        elif ww < .62: kd = 'W5'
        elif fc in ('left', 'right') and ww < .8: kd = 'W5'
        else: kd = CYC[ci % 4]; ci += 1
    w = wall_of(c, n); k = 1 if w['ax'] == 'y' else 0; loc = c.copy(); loc[k] = w['face'] + .0 * w['out']
    tw, th = ww + .17, hh + .06
    root = build_window(kd, tuple(loc), math.atan2(n.y, n.x) + math.pi / 2, tw, th, lit, name=f'{P}K{NM}'); NM += 1
    u = loc.x if k else loc.y; w['holes'].append((u - tw / 2, u + tw / 2, loc.z - th / 2, loc.z + th / 2))
    if kd == 'W7':      # 窗台上一小盆花：陶盆用房子自己的大陶盆縮小，花葉交給 house_upgrade2 換成真的葉子和花
        Mw = root.matrix_basis.copy(); zs = -th / 2 + .01; pb = bpy.data.objects.get(P + 'PotBig')
        tg = Mw @ Vector((0, -.04, zs))
        if pb:
            po = pb.copy(); sc.collection.objects.link(po); po.name = P + 'WinPot'; po.scale = pb.scale * .5; bpy.context.view_layer.update()
            qa, qb = bb(po); po.location += Vector((tg.x - (qa.x + qb.x) / 2, tg.y - (qa.y + qb.y) / 2, tg.z - qa.z)); bpy.context.view_layer.update(); top = bb(po)[1].z
        else: top = tg.z + .2
        bmp = bmesh.new(); bmf = bmesh.new(); rp = random.Random(seed * 13); c0 = Mw @ Vector((0, -.04, 0)); c0.z = top + .05
        for _ in range(9): bmesh.ops.create_icosphere(bmp, subdivisions=1, radius=.035, matrix=Matrix.Translation(c0 + Vector((rp.uniform(-.13, .13), rp.uniform(-.06, .06), rp.uniform(0, .16)))))
        for _ in range(6): bmesh.ops.create_icosphere(bmf, subdivisions=1, radius=.012, matrix=Matrix.Translation(c0 + Vector((rp.uniform(-.13, .13), rp.uniform(-.09, .0), rp.uniform(.08, .22)))))
        from_bm(bmp, P + 'Bush.901', M_DARK); from_bm(bmf, P + 'Bloom.901', M_DARK)
print(SLOT, 'WIN', NM)

# ---- 2. 門 ----
M_RING = M_IRON


def build_door(loc, rz, w, h, style, name, frame='wood'):
    """原點＝門洞底部中央（牆外皮），−Y 朝外；w×h 是門洞"""
    root = bpy.data.objects.new(name, None); sc.collection.objects.link(root); parts = []
    bm = Two(); pp = bmesh.new(); dk = bmesh.new(); I = Matrix.Identity(4); hw = w / 2
    if frame == 'stone':      # 12/06 石門框：兩側鑿過的方石一大一小交錯疊上去（設計圖 H3），石門檻
        M_DST = bpy.data.materials.get(P + 'DoorStone') or K.stone(P + 'DoorStone', K.GRANITE, moss=.3); sq = 0; RS = random.Random(seed * 7)      # 自己的亂數，不影響後面的擺設
        for s in (-1, 1):
            z = 0
            while z < h - .05:
                bh = min(RS.uniform(.34, .48), h - z); bh = h - z if h - z - bh < .2 else bh; bw = (.36, .26)[sq % 2] + RS.uniform(-.02, .02)
                st = K.cut_stone('djamb', (bw, .30, bh - .012), M_DST, seed=seed * 31 + sq, chip=.8); st.location = (s * (hw + bw / 2 - .015), .045, z + bh / 2); parts.append(st); z += bh; sq += 1
        st = K.cut_stone('dsill', (w + .16, .32, .12), M_DST, seed=seed * 31 + 99, chip=.6); st.location = (0, -.02, .05); parts.append(st)
    else:
        for s in (-1, 1):
            parts.append(hewn_box('djamb', (s * (hw + .02), .035, h / 2), (.14, .24, h), M_WIN))
        parts.append(hewn_box('dsill', (0, -.01, .045), (w + .10, .30, .11), M_WINH))
    parts.append(hewn_box('dhead', (0, .02, h + .07), (w + (.86 if frame == 'stone' else .56), .28, .19), M_WINH))
    for s in (-1, 1):       # 門簪：橫楣上兩顆方木頭
        parts.append(hewn_box('dpin', (s * w * .24, -.15, h + .07), (.085, .13, .085), M_WIN))
    zb, zt = .10, h - .02; x0 = -hw + .05; tot = w - .10; nl = 2 if w > 1.15 else 1
    for q in range(nl):
        lw = tot / nl; xa = x0 + q * lw
        if style == 'lattice':
            leaf(bm, pp, Matrix.Translation((xa + .004, .07, zb)), lw - .008, zt - zb, 'lamp' if nl == 2 else 'mix', .62, .07, .05, .02)
        else:
            x = xa + .004; k = 0
            while x < xa + lw - .02:
                pw = min(R.uniform(.13, .21), xa + lw - .004 - x)
                if xa + lw - .004 - x - pw < .06: pw = xa + lw - .004 - x
                _bar(bm, I, x + .002, x + pw - .002, zb + R.uniform(0, .012), zt - R.uniform(0, .01), .055 + R.uniform(-.006, .006), .10, .007, .001); x += pw
            for z in (zb + .22, zb + (zt - zb) * .52, zt - .22):
                _bar(bm, I, xa + .03, xa + lw - .03, z - .045, z + .045, .030, .058, .008, .002)
                for x in (xa + .09, xa + lw / 2, xa + lw - .09):      # 鐵釘帽
                    parts.append(cyl('dnail', (x, .032, z), (x, .020, z), .014, M_IRON, 10, .008))
        xr = xa + lw - .10 if q == 0 else xa + .10                    # 門環
        if style != 'lattice' or nl == 2:
            yr = .045 if style == 'lattice' else .050
            parts.append(cyl('dplate', (xr, yr, zb + .95), (xr, yr - .014, zb + .95), .045, M_IRON, 16, .038))
            bpy.ops.mesh.primitive_torus_add(major_radius=.052, minor_radius=.0075, major_segments=28, minor_segments=8, location=(xr, yr - .026, zb + .90), rotation=(math.radians(80), 0, 0)); t = bpy.context.object; t.data.materials.append(M_IRON); parts.append(t)
    _bar(dk, I, -hw, hw, 0, h, .19, .20, .001, 0)
    for (b_, m_, nm) in ((bm.v, M_WIN, 'dleaf'), (bm.h, M_WINH, 'dleafH'), (pp, M_PAPER, 'dpaper'), (dk, M_DARK, 'dinner')):
        if len(b_.verts): parts.append(from_bm(b_, nm, m_))
    for o in parts:
        o.name = f'{name}_{o.name}'; o.parent = root
    root.location = loc; root.rotation_euler.z = rz


grid = any(base(o).startswith('DoorGrid') for o in bpy.data.objects if o.name.startswith(P)); DR = []
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o.name.startswith(P) and base(o) in ('Door', 'DoorLeaf', 'RearDoor'):
        a, b = bb(o); c = (a + b) / 2; d = b - a; n = Vector((0, math.copysign(1, c.y), 0)) if d.y < d.x else Vector((math.copysign(1, c.x), 0, 0)); k = 0 if abs(n.y) > .5 else 1
        for q in DR:
            if (q[2] - n).length < .1 and min(abs(q[0][k] - b[k]), abs(q[1][k] - a[k])) < .12:
                q[0] = Vector([min(q[0][i], a[i]) for i in range(3)]); q[1] = Vector([max(q[1][i], b[i]) for i in range(3)]); break
        else: DR.append([a, b, n])
rm(lambda k, o: k in ('Door', 'DoorLeaf', 'DoorJamb', 'DoorHead', 'RearDoor', 'RearDoorHead', 'RearDoorJamb', 'DoorPlankJoint', 'DoorPull', 'DoorGridH', 'DoorGridV', 'DoorGridPost', 'DoorPanelRail'))
for i, (a, b, n) in enumerate(DR):
    k = 1 if abs(n.y) > .5 else 0; w = wall_of((a + b) / 2, n); u = (a[1 - k] + b[1 - k]) / 2; dw = b[1 - k] - a[1 - k]; fc = faceof(n)
    st = UP.get('door', {}).get(fc) or ('lattice' if dw > 1.2 and (grid or seed % 2) else 'plank')
    loc = [0, 0, PLZ]; loc[k] = w['face']; loc[1 - k] = u; h = 2.12
    build_door(tuple(loc), math.atan2(n.y, n.x) + math.pi / 2, dw, h, st, f'{P}D{i}', UP.get('doorframe', {}).get(fc, 'wood'))
    w['holes'].append((u - dw / 2 - .02, u + dw / 2 + .02, PLZ - .3, PLZ + h))
print(SLOT, 'DOORS', len(DR))
for o in list(bpy.data.objects):     # 空店面的洞
    if o.name.startswith(P) and base(o) == 'ShopHole':
        a, b = bb(o); wall_of((a + b) / 2, Vector((0, -1, 0)))['shop'] = (a.x, b.x, a.z, b.z)

# ---- 3. 牆身挖洞、灰泥重做 ----
tint = tuple(UP.get('tint', (.86, .81, .70))); M_PLS = K.plaster_mat(P + 'Plaster', tint); M_WST = K.wallstone_mat(P + 'WallStone')
rm(lambda k, o: k.endswith('_Plaster'))
peel = UP.get('peel', -.10); CELL = .04


def shell(w, i):
    sd = Vector((seed * 13.1 + i * 31, seed * 7.7, seed * 3.3)); poly = w['poly']; us = [p[0] for p in poly]; zs = [p[1] for p in poly]; u0, z0 = min(us), min(zs)
    nu, nz = math.ceil((max(us) - u0) / CELL), math.ceil((max(zs) - z0) / CELL); cu = (max(us) - u0) / nu; ax, out, face = w['ax'], w['out'], w['face']
    hol = [(a + .045, b - .045, c + .0, d - .02) for a, b, c, d in w['holes']] + ([w['shop']] if 'shop' in w else [])
    bm = bmesh.new(); vm = {}
    def V(a, k):
        if (a, k) not in vm: vm[(a, k)] = bm.verts.new((u0 + a * cu, 0, z0 + k * CELL))
        return vm[(a, k)]
    for a in range(nu):
        for k in range(nz):
            u, z = u0 + (a + .5) * cu, z0 + (k + .5) * CELL
            if not _pip(u, z, poly) or any(q[0] < u < q[1] and q[2] < z < q[3] for q in hol): continue
            p = Vector((u, 0, z)) + sd; hz = z - z0
            edge = .16 * max(0, 1 - min(abs(u - u0), abs(max(us) - u)) / .35) * max(0, 1 - hz / 1.6)     # 牆角下段剝得多
            nv = .5 + .5 * noise.noise(p * .8) + .22 * noise.noise(p * 4.5) + .10 * noise.noise(p * 11) + .05 * noise.noise(p * 23) + .14 - .30 * min(1, hz / 1.1) + peel + edge
            if nv < .62: bm.faces.new((V(a, k), V(a + 1, k), V(a + 1, k + 1), V(a, k + 1)))
    umx, zmx = max(us), max(zs)
    for _ in range(5):
        new = {}
        for v in bm.verts:
            nb = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
            if len(nb) == 2 and u0 + 1e-3 < v.co.x < umx - 1e-3 and z0 + 1e-3 < v.co.z: new[v] = (v.co * 2 + nb[0].co + nb[1].co) / 4
        for v, p in new.items(): v.co = p
    for v in bm.verts:
        v.co.y = -.016 - .010 * K.fb(v.co + sd, 1.5, 3) - .003 * noise.noise(v.co * 18) - (.006 * max(0, noise.noise(v.co * 6)) if v.is_boundary else 0)
    for v in bm.verts:        # 轉到牆面上
        u, y, z = v.co; v.co = Vector((u, face - out * y, z)) if ax == 'y' else Vector((face - out * y, u, z))
    if (ax == 'y' and out > 0) or (ax == 'x' and out < 0):
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    o = from_bm(bm, f'{P}{w["name"]}_Plaster', M_PLS); s = o.modifiers.new('t', 'SOLIDIFY'); s.thickness = .026; s.offset = 0
    e = o.modifiers.new('e', 'BEVEL'); e.width = .004; e.segments = 1; e.limit_method = 'ANGLE'
    for pl in o.data.polygons: pl.use_smooth = True
    return o


for i, w in enumerate(WALL):
    w['name'] = base(w['o']); o = w['o']; o.data.materials.clear(); o.data.materials.append(M_WST)
    if o.data.attributes.get('tv') is None:
        at = o.data.attributes.new('tv', 'FLOAT', 'POINT')
        for q in range(len(o.data.vertices)): at.data[q].value = .5
    if w['holes']:
        cb = bmesh.new()
        for (a, b, c, d) in w['holes']:
            ctr = [(a + b) / 2, w['face'], (c + d) / 2] if w['ax'] == 'y' else [w['face'], (a + b) / 2, (c + d) / 2]; sz = (b - a, .7, d - c) if w['ax'] == 'y' else (.7, b - a, d - c)
            bmesh.ops.create_cube(cb, size=1, matrix=Matrix.Translation(ctr) @ Matrix.Diagonal((*sz, 1)))
        co = from_bm(cb, 'CUT', M_WST); md = o.modifiers.new('cut', 'BOOLEAN'); md.object = co; md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me; bpy.data.objects.remove(co, do_unlink=True)
    shell(w, i)

# ---- 4. 石腳：不規則石塊，比牆面凸出 ----
rm(lambda k, o: k == 'Plinth')
gf = {faceof(Vector((0, w['out'], 0)) if w['ax'] == 'y' else Vector((w['out'], 0, 0))): w for w in WALL}; M_FT = K.wallstone_mat(P + 'Foot'); K.mossify(M_FT, .35, .05)
for i, (fc, w) in enumerate(gf.items()):
    us = [p[0] for p in w['poly']]; L_ = max(us) - min(us) + .16; h = PLZ + UP.get('foot', .16)
    o = K.rubble_wall(f'{P}Foot{i}', L_, h + .25, M_FT, seed + i, .30, .17, .36); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = .22; bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me
    rz = {'front': 0, 'back': math.pi, 'right': math.pi / 2, 'left': -math.pi / 2}[fc]; f = abs(w['face'])
    o.matrix_world = Matrix.Rotation(rz, 4, 'Z') @ Matrix.Translation((-L_ / 2, -f - .075, -.25))
    dr = [q for q in w['holes'] if q[2] < PLZ]       # 門口那段不擋
    if dr or 'shop' in w:
        sgn = {'front': 1, 'back': -1, 'right': 1, 'left': -1}[fc]; b2 = bmesh.new(); b2.from_mesh(o.data); b2.verts.ensure_lookup_table(); kill = []
        zones = [(q[0] - .04, q[1] + .04) for q in dr] + ([(w['shop'][0], w['shop'][1])] if 'shop' in w else [])
        for v in b2.verts:
            p = o.matrix_world @ v.co; u = p.x if w['ax'] == 'y' else p.y
            if p.z > PLZ - .01 and any(a < u < b for a, b in zones): v.co.z -= p.z - PLZ + .01
        b2.to_mesh(o.data); b2.free()

# ---- 5. 石階：鑿出來的整塊石頭 ----
M_STEP = K.stone(P + 'Step', K.GRANITE, moss=.4)
for i, o in enumerate([o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(P) and base(o) == 'Step']):
    a, b = bb(o); d = b - a; ctr = (a + b) / 2; mxx = max(d.x, d.y); rot = d.y > d.x
    n = K.cut_stone(f'{P}StepS{i}', (mxx, min(d.x, d.y) + .05, d.z), M_STEP, seed=seed + i)
    q = [n.matrix_world @ Vector(v) for v in n.bound_box]; nz = min(p.z for p in q); n.matrix_world = Matrix.Translation((ctr.x, ctr.y, a.z - nz)) @ Matrix.Rotation(math.pi / 2 if rot else 0, 4, 'Z')
    bpy.data.objects.remove(o, do_unlink=True)

# ---- 6. 木頭：照木料長邊給順向木紋；柱樑深褐、架子曬舊 ----
DKC = ((.030, .016, .008), (.115, .060, .029), (.21, .122, .062)); GRC = ((.055, .042, .030), (.17, .135, .10), (.30, .25, .19)); WM = {}


def wood(axis, grey):
    if (axis, grey) not in WM:
        m = mat_oldwood(f'{P}Wood{axis}{"G" if grey else ""}', 'X' if axis == 'X' else 'Z', GRC if grey else DKC)
        if axis == 'Y':
            for n in m.node_tree.nodes:
                if n.type == 'MAPPING':
                    s = n.inputs['Scale'].default_value; n.inputs['Scale'].default_value = (s[0], s[2], s[0])
        WM[(axis, grey)] = m
    return WM[(axis, grey)]


GREY = ('Shelf', 'ShelfLeg', 'RackPlank', 'RackLeg', 'PBench', 'PBLeg', 'Bench', 'BLeg', 'Counter', 'Shutter', 'RackPost', 'RackBar', 'ShedPost', 'Barrel')
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name.startswith(P) and o.data.materials and o.data.materials[0] and 'Wood' in o.data.materials[0].name and not o.data.materials[0].name.startswith((P, 'QX_WinWood')):
        lb = o.bound_box; d = [max(v[i] for v in lb) - min(v[i] for v in lb) for i in range(3)]; o.data.materials[0] = wood('XYZ'[d.index(max(d))], base(o) in GREY)

# ---- 7. 藤長到牆外面去的切掉 ----
bx = {k: max(abs(p[0]) for w in WALL if w['ax'] == k for p in w['poly']) + .15 for k in 'xy'}
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name.startswith(P) and base(o).startswith('Vine'):
        b2 = bmesh.new(); b2.from_mesh(o.data); mw = o.matrix_world
        kill = [v for v in b2.verts if abs((mw @ v.co).x) > bx['y'] + .12 or abs((mw @ v.co).y) > bx['x'] + .12]
        if kill: bmesh.ops.delete(b2, geom=kill, context='VERTS'); b2.to_mesh(o.data)
        b2.free()
exec(open(A1 + 'house_upgrade2.py', encoding='utf-8').read())
tri = 0; dg = bpy.context.evaluated_depsgraph_get()
for o in bpy.data.objects:
    if o.type == 'MESH': tri += sum(len(p.vertices) - 2 for p in o.evaluated_get(dg).data.polygons)
bpy.ops.outliner.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=DST); print(SLOT, 'UPGRADED TRIS', tri)

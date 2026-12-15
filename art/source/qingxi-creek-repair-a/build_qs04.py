# QS04 stone irrigation channel (A, Johnnnny0823) - docs/execution/2026-12-04/A-150h-stone-and-water.md batch 2.
#   Interface (QR03 / QR09 reuse it): inner width 0.8 m, inner depth 0.38 m, wall 0.3 m, segment 4 m (v002b, review #173).
#   Section: outer ground z = 0, bed top z = -0.14, wall top (capstones) z = +0.24 (walls stand above ground). Flow along +X. Ends are flat at x = -2 / +2.
#   Pieces: Straight_A, Straight_B, Bend30_L, Bend30_R, Outlet (2 m, wing walls + lip stone), Cover (straight with crossing slabs).
#   Socket_WaterSurface at bed + .20 (water itself is core team's). Waterline moss band inside the walls at the same height.
#   blender -b --factory-startup -P build_qs04.py -- <kit> <common> <out> [ID ...] [--force] [--cfg=json]
import bpy, sys, os, math, json, random
from mathutils import Vector
AV = sys.argv[sys.argv.index('--') + 1:]
KIT, COM, OUT = AV[:3]; ONLY = [a for a in AV[3:] if not a.startswith('--')]; FORCE = '--force' in AV
CFG = json.loads(next((a[6:] for a in AV if a.startswith('--cfg=')), '{}'))
sys.path.insert(0, KIT); sys.path.insert(0, COM)
import ct_mats as K, qs_common as Q
import look_v2 as V

IW, WT, BED, TOP, CAPH = .8, .3, -.14, .24, .13           # v002b (review #173): walls stand .24 above ground, inner depth .38
WL = BED + .2
WALL_TOP = TOP - CAPH                    # dressed-block body ends under the caps
FOUND = BED - .12                        # wall foundation course starts under the bed


def bend_obj(o, ang, L):
    mw = o.matrix_world.copy()
    for v in o.data.vertices:
        w = mw @ v.co
        if ang > 0:
            R = L / ang; t = (w.x + L / 2) / L * ang; r = R - w.y
            n = Vector((-L / 2 + r * math.sin(t), R - r * math.cos(t), w.z))
        else:
            a = -ang; R = L / a; t = (w.x + L / 2) / L * a; r = R + w.y
            n = Vector((-L / 2 + r * math.sin(t), -(R - r * math.cos(t)), w.z))
        v.co = mw.inverted() @ n
    o.data.update()


def wall(name, x0, x1, side, mat, rr):
    """one channel wall from x0 to x1 on side (+1 = +Y): two courses of dressed granite blocks through the wall
    (1-2 cm arrises, chisel faces, a chipped corner now and then; review K5) + a capstone row"""
    parts = []; z = FOUND; hs = [rr.uniform(.9, 1.1) for _ in range(2)]; hs = [(WALL_TOP - FOUND) * v / sum(hs) for v in hs]
    yc = side * (IW / 2 + WT / 2)
    for ci, ch in enumerate(hs):
        x = x0 - (rr.uniform(.12, .25) if ci % 2 else 0)
        while x < x1 - .02:
            ln = rr.uniform(.32, .6)
            if x1 - (x + ln) < .14: ln = x1 - x
            a, b = max(x0, x), min(x1, x + ln)
            if b - a > .08:
                ch_ = rr.uniform(.25, .45) if rr.random() > .15 else rr.uniform(1.2, 1.8)          # now and then a chipped block
                o = K.cut_stone(f'{name}_B{ci}_{len(parts)}', (b - a - .012, WT * rr.uniform(.94, 1.0), ch - .008), mat, seed=rr.randint(1, 999), chip=ch_, res=.025)
                o.location = ((a + b) / 2, yc - side * rr.uniform(-.008, .012), z + ch / 2); o.rotation_euler.z = rr.uniform(-.01, .01)
                Q.apply_all(o); K.set_tv(o, [rr.random()] * len(o.data.vertices)); parts.append(o)
            x += ln
        z += ch
    core = K.cut_stone(name + '_Core', (x1 - x0 - .01, WT * .5, WALL_TOP - FOUND - .03), Q.joint_mat(name + '_JointM', .6), seed=3, chip=0, res=.5)
    core.location = ((x0 + x1) / 2, yc, (FOUND + WALL_TOP) / 2); Q.apply_all(core); K.set_tv(core, [.5] * len(core.data.vertices)); core['keepmat'] = 1; parts.append(core)
    parts += Q.cap_row(name + '_Cap', x0, x1, yc, WALL_TOP + CAPH / 2, mat, rr, w=WT + .05, h=CAPH, lo=.4, hi=.8)
    for p in parts: Q.sel(p); bpy.ops.object.transform_apply(location=True)          # mesh space = world (QR03 / QR09 edit vertices)
    return parts


def bed(name, x0, x1, mat, rr):
    """channel floor: rows of thin dressed slabs across the width, a few loose cobbles on top"""
    parts = []; x = x0
    while x < x1 - .02:
        ln = min(rr.uniform(.35, .7), x1 - x)
        if x1 - (x + ln) < .15: ln = x1 - x
        o = K.cut_stone(f'{name}_S{len(parts)}', (ln - .012, IW + .04, .1), mat, seed=rr.randint(1, 99), chip=.5, res=.04)
        o.location = (x + ln / 2, 0, BED - .05 + rr.uniform(-.006, .006)); o.rotation_euler = (rr.uniform(-.01, .01), rr.uniform(-.01, .01), rr.uniform(-.015, .015))
        Q.apply_all(o); K.set_tv(o, [.4 + rr.random() * .6] * len(o.data.vertices)); parts.append(o); x += ln
    for i in range(int((x1 - x0) * CFG.get('cob', 9))):
        s = rr.uniform(.05, .12)
        c = K.rock(f'{name}_Cob{i}', (s * 1.3, s, s * .55), mat, seed=rr.randint(1, 999), round_=.85, cuts=5, crack=0, sub=2)
        c.location = (rr.uniform(x0 + .1, x1 - .1), rr.uniform(-IW / 2 + .08, IW / 2 - .08), BED + s * .12); c.rotation_euler.z = rr.uniform(0, 6.28)
        Q.apply_all(c); K.set_tv(c, [.5 + rr.random() * .5] * len(c.data.vertices)); parts.append(c)
    return parts


PIECES = {
    'QS04_Straight_A': dict(zh='石砌水渠 直段 A', L=4.0, ang=0, seed=401),
    'QS04_Straight_B': dict(zh='石砌水渠 直段 B（石塊排法不同、苔較多）', L=4.0, ang=0, seed=419, moss=1.1),
    'QS04_Bend30_L': dict(zh='石砌水渠 彎 30°（往左）', L=4.0, ang=math.radians(30), seed=433),
    'QS04_Bend30_R': dict(zh='石砌水渠 彎 30°（往右）', L=4.0, ang=-math.radians(30), seed=449),
    'QS04_Outlet': dict(zh='石砌水渠 出水口（兩側八字擋牆、渠口唇石往下一階）', L=2.0, ang=0, seed=457, outlet=True),
    'QS04_Cover': dict(zh='石砌水渠 過路石板蓋（直段，中間三塊厚石板跨過）', L=4.0, ang=0, seed=463, cover=True),
}


def build(pid, P):
    d = os.path.join(OUT, pid)
    if os.path.exists(os.path.join(d, f'{pid}_{Q.VER}.fbx')) and not FORCE: print('SKIP', pid); return
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.world = bpy.data.worlds.new('W')
    rr = random.Random(P['seed']); L = P['L']; x0, x1 = -L / 2, L / 2
    mat = Q.qs01_stone(pid + '_Proc', moss=CFG.get('moss', .45) * P.get('moss', 1), wl=WL, reach=CFG.get('reach', .05))   # v002c review: QS01's own warm material
    parts = []
    walls = {1: wall(pid + '_WallL', x0, x1, 1, mat, rr), -1: wall(pid + '_WallR', x0, x1, -1, mat, rr)}
    for s in walls.values(): parts += s
    parts += bed(pid + '_Bed', x0, x1, mat, rr)
    if P.get('outlet'):                                        # wing walls flaring out at the downstream end + lip stone one step down
        for side in (1, -1):
            ww = wall(f'{pid}_Wing{side}', 0, 1.0, side, mat, rr)
            ca, sa = math.cos(side * math.radians(35)), math.sin(side * math.radians(35)); py = side * IW / 2
            for o in ww:
                mw = o.matrix_world.copy(); inv = mw.inverted()
                for v in o.data.vertices:
                    w = mw @ v.co; dx, dy = w.x, w.y - py
                    v.co = inv @ Vector((x1 + dx * ca - dy * sa, py + dx * sa + dy * ca, w.z))
                o.data.update()
            parts += ww
        lip = K.cut_stone(pid + '_Lip', (.45, IW + 2 * WT, .14), mat, seed=5, chip=1.2, res=.03)
        lip.location = (x1 + .22, 0, BED - .12); Q.apply_all(lip); K.set_tv(lip, [.6] * len(lip.data.vertices)); parts.append(lip)
    if P.get('cover'):
        xs = -.85
        for i, ln in enumerate((.55, .62, .5)):
            sl = K.cut_stone(f'{pid}_Slab{i}', (ln - .015, IW + 2 * WT + .25, .18), mat, seed=20 + i, chip=1.0, res=.03)
            sl.location = (xs + ln / 2, 0, TOP + .09 - .02); sl.rotation_euler.z = rr.uniform(-.03, .03); Q.apply_all(sl)
            K.set_tv(sl, [rr.random()] * len(sl.data.vertices)); parts.append(sl); xs += ln
    for o in parts:
        if o.get('keepmat'): continue
        o.data.materials.clear(); o.data.materials.append(mat)
    if P['ang']:
        for o in parts: bend_obj(o, P['ang'], L)
    o = Q.join(parts, pid)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    Q.decimate(o, min(1, CFG.get('tris', 16000) * L / 4 / Q.tris(o))); Q.uv_unwrap(o, margin=.004, angle=50)
    Q.bake(o, os.path.join(d, 'Textures', pid), 2048, off=(P['seed'] % 37, P['seed'] % 23, 0))
    Ls = Q.lods(o, pid)
    # collision: two walls + bed as boxes (convex hulls of simple boxes, bent with the piece)
    cols = []
    for nm, cx, cy, sx, sy, z0, z1 in (('WallL', 0, IW / 2 + WT / 2, L, WT, BED, TOP), ('WallR', 0, -(IW / 2 + WT / 2), L, WT, BED, TOP), ('Bed', 0, 0, L, IW, BED - .12, BED)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(cx, cy, (z0 + z1) / 2)); b = bpy.context.object; b.scale = (sx, sy, z1 - z0); Q.apply_all(b)
        bpy.ops.object.transform_apply(location=True); b.name = f'{pid}_Collision_{nm}'
        if P['ang']:
            md = b.modifiers.new('s', 'SUBSURF'); md.subdivision_type = 'SIMPLE'; md.levels = 3; Q.apply_all(b); bend_obj(b, P['ang'], L)
        cols.append(b)
    socks = [Q.socket('Socket_WaterSurface', (0, 0, WL)), Q.socket('Socket_FlowIn', (x0, 0, BED)), Q.socket('Socket_FlowOut', (bend_end(P, L)[0], bend_end(P, L)[1], BED))]
    info = {'name_zh': P['zh'], 'package': 'docs/execution/2026-12-04/A-150h-stone-and-water.md', 'slot': 'A1_QingxiVillage_IrrigationChannel',
            'interface': {'inner_width_m': IW, 'inner_depth_m': round(TOP - BED, 2), 'wall_thickness_m': WT, 'segment_length_m': L,
                          'ground_z': 0, 'bed_top_z': BED, 'wall_top_z': TOP, 'water_surface_z': WL, 'flow': '+X; ends flat at x = -L/2 and the end socket'},
            'bend_deg': round(math.degrees(P['ang']), 1),
            'texture_resolution_px': {f'{pid}_{s}.png': [2048, 2048] for s in ('Albedo', 'Normal', 'ORM', 'MaskURP')}}
    Q.export(d, pid, info, Ls, cols, sockets=socks, blend_dir=os.path.join(OUT, '_blend'))


def bend_end(P, L):
    a = P['ang']
    if not a: return (L / 2, 0)
    R = L / abs(a); return (-L / 2 + R * math.sin(abs(a)), math.copysign(R - R * math.cos(abs(a)), a))


for pid, P in PIECES.items():
    if not ONLY or pid in ONLY: build(pid, P)
print('QS04 BUILD DONE')

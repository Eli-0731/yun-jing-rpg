"""QN04c 陶器店的貨 13 件：大缸 2、甕 3、碗盤一疊 3、油燈 2、小罐 3。釉色青、褐、黑三系。
對照 art/references/QN04c/pottery-three-view-cand-4.png 與 prompt.txt。

  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn04c.py     (十三件排一排，存 blend/QN04c_Lineup.blend)
  build(<件>) 在目前場景建好那一件（原點底部中心 z = 0、正面 -Y），回傳 (root, main_objs, detail_objs, meta)。

拉坯、釉（垂流、開片、露胎底足、口沿磨損）沿用 qn_ceramic 與 QN03c。破的兩件：Vat_B 口沿缺一角（真的缺口），
Stack_A 旁邊躺著一只破口青碗和三片碎片。疊放的碗盤用剖面算出剛好擱住的高度，互不穿插。
地上的大缸、甕有碰撞盒；碗盤、油燈、小罐擺在架上，沒有碰撞。
"""
from pathlib import Path
import math
import random
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import qn_furn as F         # noqa: E402
import qn_ceramic as C      # noqa: E402
from build_qn03c import GLAZES, glaze, thrown_pot, tube, link   # noqa: E402

BLEND_DIR = HERE / 'blend'
MM = 0.001
GLAZES.update({
    'green':  ((0.060, 0.085, 0.055), (0.140, 0.180, 0.115), (0.260, 0.300, 0.210), (0.38, 0.31, 0.22), 0.16, 0.38, 0.60, 0.70, 0.40),
    'soy':    ((0.030, 0.013, 0.005), (0.090, 0.040, 0.014), (0.200, 0.110, 0.045), (0.42, 0.34, 0.24), 0.14, 0.36, 0.20, 0.80, 0.40),
    'greyg':  ((0.110, 0.120, 0.100), (0.200, 0.215, 0.185), (0.310, 0.320, 0.280), (0.38, 0.31, 0.22), 0.20, 0.42, 0.75, 0.55, 0.45),
})


def smooth(wall, k=6):
    """Catmull-Rom through the wall points (mm): a thrown pot's outline has no corners between its control points."""
    P = [wall[0]] + list(wall) + [wall[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for j in range(k):
            t = j / k
            out.append(tuple(0.5 * ((2 * p1[d]) + (-p0[d] + p2[d]) * t + (2 * p0[d] - 5 * p1[d] + 4 * p2[d] - p3[d]) * t * t
                                    + (-p0[d] + 3 * p1[d] - 3 * p2[d] + p3[d]) * t ** 3) for d in (0, 1)))
    out.append(wall[-1])
    return out


def open_vessel(tag, root, mat, wall, t, rim_r, phase, foot_cut=14.0, chip=None, rib=0.5):
    """An open thrown vessel (mm): outside wall up to a rolled rim of radius rim_r, inside wall t thick, floor at t.
    chip = (angle, depth mm, half-width rad): a real piece knocked out of the rim, raw body on the break."""
    wall = [wall[0]] + smooth(wall[1:]) if len(wall) > 3 else wall
    foot = wall[0][0]
    h = wall[-1][1]
    out = [(0, 3), (foot - 6, 3), (foot - 5, 0), (foot - 1, 0), (foot + 1, 2)] + list(wall[1:])
    R = wall[-1][0]
    rim = [(R + rim_r * 0.6, h + rim_r * 0.4), (R + rim_r * 0.5, h + rim_r * 1.1), (R, h + rim_r * 1.5),
           (R - rim_r * 0.7, h + rim_r * 1.2), (R - t, h - rim_r * 0.2)]
    inner = [(max(r - t, 1.0), z) for r, z in reversed(wall[1:-1]) if z > t + 4]
    prof = C.densify_profile(out + rim + inner + [(foot - t, t), (0, t)], max_step_mm=8.0)
    top = h + rim_r * 1.5
    o = C.revolve(f'{tag}_Body', prof, root, mat, phase=phase, handthrown=True, mouth_z=top, foot_cutoff_mm=foot_cut,
                  rib_amp_mm=rib, chip_angle=chip[0] if chip else None, chip_z_mm=top if chip else None)
    if chip:
        a0, depth, half = chip
        me = o.data
        gc = me.attributes['glaze_chip'].data
        for v in me.vertices:
            a = math.atan2(v.co.y, v.co.x)
            da = abs(math.atan2(math.sin(a - a0), math.cos(a - a0)))
            if da < half and v.co.z > (top - depth - rim_r * 2) * MM:
                k = (1 - da / half) ** 0.8
                v.co.z = min(v.co.z, (top - depth * k) * MM)
                gc[v.index].value = max(gc[v.index].value, min(1.0, k * 1.8))
        me.update()
    return o, top


def nest_offset(prof_out, prof_in, gap=1.5):
    """Lift (mm) that rests a copy of a vessel inside itself with the closest approach between the upper one's outside
    and the lower one's inside equal to `gap` measured perpendicular to the walls (a vertical gap alone leaves steep
    walls touching): 1.5 mm is past the 1 mm coplanar test and inside the 2 mm contact tolerance."""
    def seg_d(p, a, b):
        ax, az = b[0] - a[0], b[1] - a[1]
        L2 = ax * ax + az * az
        t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, ((p[0] - a[0]) * ax + (p[1] - a[1]) * az) / L2))
        return math.hypot(p[0] - a[0] - t * ax, p[1] - a[1] - t * az)

    def clearance(dz):
        return min(seg_d((r, z + dz), a, b) for (r, z) in prof_out for a, b in zip(prof_in, prof_in[1:]))
    lo, hi = 0.0, 80.0
    for _ in range(40):   # clearance grows with the lift: bisect for the lift that gives exactly `gap`
        mid = (lo + hi) / 2
        if clearance(mid) < gap:
            lo = mid
        else:
            hi = mid
    return hi


def dish_profiles(D, H, foot_d, t, plate):
    R, Rf = D / 2, foot_d / 2
    out = [(0, 2.5), (Rf - 3, 2.5), (Rf - 2.5, 0), (Rf, 0), (Rf + 0.6, 4), (Rf + 2, 5)]
    if plate:
        wall = [(Rf + 2 + (R - Rf - 2) * s ** 0.6, 5 + (H - 6) * s ** 1.6) for s in (i / 8 for i in range(1, 9))]
    else:
        wall = [(Rf + 2 + (R - Rf - 2) * math.sin(s * math.pi / 2) ** 0.7, 5 + (H - 7) * s) for s in (i / 9 for i in range(1, 10))]
    rim = [(R + 0.3, H - 1), (R - 0.5, H), (R - t + 0.5, H - 0.4), (R - t, H - 1.6)]
    inner = [(max(r - t, 0.5), z - (0 if not plate else 0)) for r, z in reversed(wall) if 6.5 < z < H - 2.5]
    floor = [(Rf - 1.5, t + 3), (0, t + 3)]
    return out + wall + rim, rim[-1:] + inner + floor, out + wall + rim + inner + floor


def stack(tag, key, glaze_key, seed, n, D, H, foot_d, t, plate, broken=False):
    root = F.make_empty(f'QN04c_{tag}_Root')
    mat = glaze(f'M_QN04c_{tag}_Glaze', glaze_key, seed)
    po, pi, full = dish_profiles(D, H, foot_d, t, plate)
    dz = nest_offset(po, pi)
    rng = random.Random(int(seed * 10))
    parts = []
    z = 0.0
    for i in range(n):
        o = C.revolve(f'{tag}_{i}', C.densify_profile(full, max_step_mm=5.0), root, mat, phase=seed + i, handthrown=True,
                      mouth_z=H, foot_cutoff_mm=5.0, rib_amp_mm=0.2)
        o.location = (rng.uniform(-0.0008, 0.0008), rng.uniform(-0.0008, 0.0008), z * MM)
        o.rotation_euler.z = rng.uniform(0, 6.28)
        parts.append(o)
        z += dz
    if broken:   # one bowl of the batch broken, lying beside the stack, and three shards
        bk, _ = open_vessel(f'{tag}_Broken', root, mat, [(foot_d / 2, 0), (D / 2 * 0.8, H * 0.5), (D / 2 - 1, H - 2)], t, 1.5,
                            phase=seed + 9, foot_cut=5.0, chip=(0.0, H * 0.35, 0.55), rib=0.15)
        bk.rotation_euler = (0.0, 0.0, 0.6)   # standing on its foot beside the stack, the break toward the shop
        bk.location = ((D / 2 + 70) * MM, -40 * MM, 0.0)
        parts.append(bk)
        for k in range(3):
            bm = bmesh.new()
            rr = rng.uniform(11, 16) * MM
            pts = [Vector((rr * (0.6 + 0.4 * rng.random()) * math.cos(a), rr * (0.6 + 0.4 * rng.random()) * math.sin(a), 0))
                   for a in sorted(rng.uniform(0, 6.28) for _ in range(6))]
            top = [bm.verts.new(p + Vector((0, 0, t * MM * 0.9))) for p in pts]
            bot = [bm.verts.new(p + Vector((0, 0, 0.0005))) for p in pts]
            ct, cb = bm.verts.new((0, 0, t * MM * 0.9)), bm.verts.new((0, 0, 0.0005))
            for j in range(6):   # the outline is star-shaped round its centre: fan it (a concave n-gon triangulates inside out)
                j2 = (j + 1) % 6
                bm.faces.new((ct, top[j], top[j2]))
                bm.faces.new((cb, bot[j2], bot[j]))
                bm.faces.new((bot[j], bot[j2], top[j2], top[j]))
            sh = link(f'{tag}_Shard_{k}', bm, mat, root, attrs={'glaze_chip': 0.35}, recalc=False)
            # gathered up into the broken bowl: each tilted (never flat on the floor or on another shard), its lowest
            # point 0.5 mm into the bowl floor or the shard under it
            sh.rotation_euler = (0.20 + 0.07 * k, -0.12 + 0.05 * k, rng.uniform(0, 6.28))
            sh.location = (bk.location.x + (k - 1) * 0.008, bk.location.y + (k % 2) * 0.006, 0.0)
            bpy.context.view_layer.update()
            zmin = min((sh.matrix_world @ v.co).z for v in sh.data.vertices)
            sh.location.z += (t + 3.0 * k) * MM - 0.0005 - zmin
            parts.append(sh)
    return root, parts


def jar(tag, glaze_key, seed, wall, neck, h, cap, flow=None):
    root = F.make_empty(f'QN04c_{tag}_Root')
    mat = glaze(f'M_QN04c_{tag}_Glaze', glaze_key, seed, flow=flow)
    body, lid = thrown_pot(tag, root, mat, [wall[0]] + smooth(wall[1:]), neck, h, cap, phase=seed, foot_cutoff=16.0, rib=0.5)
    return root, [body, lid]


def lamp(tag, glaze_key, seed, kind):
    """A clay oil lamp: a shallow dish with a pinched wick lip, on a pedestal (A) or low with a loop handle (B)."""
    root = F.make_empty(f'QN04c_{tag}_Root')
    mat = glaze(f'M_QN04c_{tag}_Glaze', glaze_key, seed)
    parts = []
    if kind == 'A':
        stand = [(0, 2), (34, 2), (35, 0), (40, 0), (41, 4), (30, 10), (16, 22), (12, 60), (14, 74), (22, 80), (22, 86), (0, 86)]
        parts.append(C.revolve(f'{tag}_Stand', C.densify_profile(stand, 5.0), root, mat, phase=seed, handthrown=True,
                               mouth_z=86, foot_cutoff_mm=8.0, rib_amp_mm=0.2))
        base_z = 84.0
    else:
        base_z = 0.0
    dish = [(0, 2), (22, 2), (23, 0), (27, 0), (32, 4), (46, 10), (55, 18), (56, 21), (54, 22), (51, 19.5), (44, 12.5), (30, 7.5), (0, 7.5)]
    d = C.revolve(f'{tag}_Dish', C.densify_profile(dish, 4.0), root, mat, phase=seed + 1, handthrown=True, mouth_z=22,
                  foot_cutoff_mm=3.0 if kind == 'B' else 0.0, rib_amp_mm=0.15)
    for v in d.data.vertices:   # pinch a wick lip toward -X
        a = math.atan2(v.co.y, v.co.x)
        da = abs(math.atan2(math.sin(a - math.pi), math.cos(a - math.pi)))
        if da < 0.5 and v.co.z > 0.012:
            k = (1 - da / 0.5) ** 2
            v.co.x -= 0.010 * k
            v.co.y *= 1 - 0.55 * k
    d.location.z = base_z * MM
    parts.append(d)
    wick = [Vector((-0.040, 0, (base_z + 9) * MM)), Vector((-0.054, 0, (base_z + 15) * MM)), Vector((-0.064, 0, (base_z + 21) * MM))]
    parts.append(tube(f'{tag}_Wick', wick, [0.0028, 0.0028, 0.0024], C.make_hemp_cord_material(f'M_QN04c_{tag}_Wick'), root, sides=8))
    if kind == 'B':
        hp = [Vector((0.048, 0, 0.012)), Vector((0.066, 0, 0.026)), Vector((0.078, 0, 0.016)), Vector((0.072, 0, 0.004)), Vector((0.052, 0, 0.004))]
        parts.append(tube(f'{tag}_Handle', hp, [0.0042] * 5, mat, root, sides=10))
    return root, parts


# ---------------------------------------------------------------- the 13 items
def build_vat_a():
    root = F.make_empty('QN04c_Vat_A_Root')
    mat = glaze('M_QN04c_Vat_A_Glaze', 'green', 21.3, flow=((0.20, 0.26, 0.15), 0.80, 0.40, 0.90))
    o, top = open_vessel('Vat_A', root, mat, [(190, 0), (250, 60), (330, 260), (360, 480), (345, 700), (300, 820), (285, 862)], 13, 14, 1.1)
    return root, [o], [], {'name_zh': '大水缸 A（青釉）', 'note': '高約 0.9 m，青釉從口沿往下流、下半露胎，口沿捲邊。', 'collision': True}


def build_vat_b():
    root = F.make_empty('QN04c_Vat_B_Root')
    mat = glaze('M_QN04c_Vat_B_Glaze', 'brown', 23.9, flow=((0.055, 0.025, 0.010), 0.78, 0.35, 0.90))
    o, top = open_vessel('Vat_B', root, mat, [(200, 0), (265, 70), (345, 300), (355, 500), (330, 700), (275, 800), (262, 850)], 13, 15, 2.3,
                         chip=(math.radians(-60), 38.0, 0.22))
    return root, [o], [], {'name_zh': '大水缸 B（褐釉、口沿缺一角）', 'note': '高約 0.9 m，深褐釉、垂流明顯；口沿前右缺一角，缺口露出胎。', 'collision': True}


def build_jar_a():
    root, parts = jar('Jar_A', 'soy', 31.1, [(110, 6), (130, 20), (175, 110), (190, 210), (175, 320), (130, 380), (98, 400)], 90, 410,
                      [(1.08, 4), (1.02, 8), (0.62, 12), (0.30, 16), (0.24, 26), (0.30, 30), (0.22, 34), (0, 34)],
                      flow=((0.20, 0.14, 0.07), 0.36, 0.20, 0.40))
    return root, parts, [], {'name_zh': '甕 A（醬褐釉）', 'note': '高約 0.45 m，寬肩收口，醬褐釉、肩部垂流，帶蓋。', 'collision': True}


def build_jar_b():
    root, parts = jar('Jar_B', 'black', 33.7, [(100, 6), (125, 25), (160, 140), (165, 230), (140, 320), (100, 360), (80, 372)], 74, 380,
                      [(1.10, 4), (1.04, 8), (0.60, 12), (0.34, 15), (0.28, 22), (0.34, 26), (0.26, 30), (0, 30)],
                      flow=((0.075, 0.040, 0.018), 0.33, 0.21, 0.37))
    return root, parts, [], {'name_zh': '甕 B（黑釉）', 'note': '高約 0.41 m，黑釉、肩上釉薄處透褐，帶蓋。', 'collision': True}


def build_jar_c():
    root, parts = jar('Jar_C', 'greyg', 35.3, [(105, 6), (120, 20), (150, 120), (165, 250), (150, 330), (110, 380), (86, 392)], 78, 400,
                      [(1.08, 4), (1.02, 8), (0.66, 12), (0.38, 15), (0.20, 18), (0.24, 26), (0.28, 30), (0.20, 33), (0, 33)],
                      flow=((0.10, 0.13, 0.09), 0.34, 0.18, 0.39))
    return root, parts, [], {'name_zh': '甕 C（灰青釉）', 'note': '高約 0.43 m，灰青釉開片明顯，帶蓋。', 'collision': True}


def build_stack_a():
    root, parts = stack('Stack_A', 'A', 'green', 41.1, 5, 150, 62, 62, 4.0, False, broken=True)
    return root, parts, [], {'origin_axis': 'origin at the centre of the stack; the broken bowl stands beside it to +X', 'name_zh': '一疊青釉碗（旁邊一只破碗和碎片）', 'note': '五只青釉碗疊起，旁邊一只口沿破了一塊的青碗，三片碎片撿起來放在它裡面。'}


def build_stack_b():
    root, parts = stack('Stack_B', 'B', 'brown', 43.3, 6, 205, 34, 92, 4.5, True)
    return root, parts, [], {'name_zh': '一疊褐釉盤', 'note': '六只褐釉盤疊起，口沿磨出露胎小點。'}


def build_stack_c():
    root, parts = stack('Stack_C', 'C', 'black', 45.7, 6, 180, 30, 80, 4.2, True)
    return root, parts, [], {'name_zh': '一疊黑釉盤', 'note': '六只黑釉盤疊起。'}


def build_lamp_a():
    root, parts = lamp('Lamp_A', 'brown', 51.1, 'A')
    return root, parts, [], {'name_zh': '陶油燈 A（高座）', 'note': '淺燈盞坐在高約 9 公分的燈座上，口沿捏出燈嘴，一根燈芯。'}


def build_lamp_b():
    root, parts = lamp('Lamp_B', 'black', 53.3, 'B')
    return root, parts, [], {'name_zh': '陶油燈 B（矮盞帶把）', 'note': '矮燈盞，一側捏出燈嘴、另一側一個小把，一根燈芯。'}


def build_pot(key, glaze_key, seed, wall, neck, h, lidded, zh, note, flow=None):
    root = F.make_empty(f'QN04c_Pot_{key}_Root')
    mat = glaze(f'M_QN04c_Pot_{key}_Glaze', glaze_key, seed, flow=flow)
    if lidded:
        body, lid = thrown_pot(f'Pot_{key}', root, mat, wall, neck, h,
                               [(1.10, 3), (1.04, 6), (0.62, 9), (0.34, 11), (0.26, 16), (0.30, 19), (0.22, 21), (0, 21)],
                               phase=seed, foot_cutoff=9.0, rib=0.3)
        parts = [body, lid]
    else:
        o, top = open_vessel(f'Pot_{key}', root, mat, wall, 5, 4.5, seed, foot_cut=9.0, rib=0.3)
        parts = [o]
    return root, parts, [], {'name_zh': zh, 'note': note}


def build_pot_a():
    return build_pot('A', 'green', 61.1, [(42, 0), (55, 20), (68, 70), (62, 120), (46, 150), (42, 158)], 0, 0, False,
                     '小罐 A（青釉）', '高約 0.17 m，青釉小口罐，口沿捲邊。')


def build_pot_b():
    return build_pot('B', 'soy', 63.3, [(40, 6), (50, 14), (62, 50), (60, 100), (48, 128), (36, 136)], 30, 142, True,
                     '小罐 B（醬褐釉、帶蓋）', '高約 0.16 m，醬褐釉帶蓋小罐。')


def build_pot_c():
    return build_pot('C', 'black', 65.7, [(38, 0), (52, 24), (58, 64), (50, 100), (36, 118), (33, 124)], 0, 0, False,
                     '小罐 C（黑釉）', '高約 0.13 m，黑釉小罐，肩上釉薄透褐。')


# r3 (12-16, review: "the glaze repeats close up"): a second firing of the six pieces the shelves repeat most. Same
# shapes (same three-view), a different glaze seed, mid tone and pour: where the pour starts, how far it runs and how
# dark it is all move, so two neighbours on a board never carry the same runs. The layout alternates the two.
def build_pot_a2():
    return build_pot('A2', 'green', 161.7, [(42, 0), (55, 20), (68, 70), (62, 120), (46, 150), (42, 158)], 0, 0, False,
                     '小罐 A2（青釉，另一窯）', '同小罐 A 的器形；釉色略深，肩上一道淡青垂流從 0.13 m 流到 0.07 m。',
                     flow=((0.13, 0.17, 0.10), 0.13, 0.07, 0.158))


def build_pot_b2():
    return build_pot('B2', 'soy', 173.9, [(40, 6), (50, 14), (62, 50), (60, 100), (48, 128), (36, 136)], 30, 142, True,
                     '小罐 B2（醬褐釉、帶蓋，另一窯）', '同小罐 B 的器形；肩上淡褐垂流從 0.12 m 流到 0.05 m，比 B 長。',
                     flow=((0.21, 0.15, 0.08), 0.12, 0.05, 0.136))


def build_pot_c2():
    return build_pot('C2', 'black', 187.3, [(38, 0), (52, 24), (58, 64), (50, 100), (36, 118), (33, 124)], 0, 0, False,
                     '小罐 C2（黑釉，另一窯）', '同小罐 C 的器形；口沿下一圈褐色釉薄處，從 0.11 m 只流到 0.08 m。',
                     flow=((0.09, 0.05, 0.022), 0.11, 0.08, 0.124))


def build_stack_b2():
    root, parts = stack('Stack_B2', 'B', 'brown', 143.9, 5, 205, 34, 92, 4.5, True)
    return root, parts, [], {'name_zh': '一疊褐釉盤（另一窯，五只）', 'note': '同 Stack_B 的盤形，五只，另一個釉種子：露胎點和釉色深淺都換了位置。'}


def build_stack_c2():
    root, parts = stack('Stack_C2', 'C', 'black', 157.1, 7, 180, 30, 80, 4.2, True)
    return root, parts, [], {'name_zh': '一疊黑釉盤（另一窯，七只）', 'note': '同 Stack_C 的盤形，七只，另一個釉種子。'}


def build_jar_b2():
    root, parts = jar('Jar_B2', 'black', 133.3, [(100, 6), (125, 25), (160, 140), (165, 230), (140, 320), (100, 360), (80, 372)], 74, 380,
                      [(1.10, 4), (1.04, 8), (0.60, 12), (0.34, 15), (0.28, 22), (0.34, 26), (0.26, 30), (0, 30)],
                      flow=((0.11, 0.06, 0.028), 0.30, 0.13, 0.37))
    return root, parts, [], {'name_zh': '甕 B2（黑釉，另一窯）', 'note': '同甕 B 的器形；褐色釉薄處從肩下 0.30 m 一直流到 0.13 m，比 B 長一倍。', 'collision': True}


ITEMS = {'Vat_A': build_vat_a, 'Vat_B': build_vat_b, 'Jar_A': build_jar_a, 'Jar_B': build_jar_b, 'Jar_C': build_jar_c,
         'Stack_A': build_stack_a, 'Stack_B': build_stack_b, 'Stack_C': build_stack_c, 'Lamp_A': build_lamp_a,
         'Lamp_B': build_lamp_b, 'Pot_A': build_pot_a, 'Pot_B': build_pot_b, 'Pot_C': build_pot_c,
         'Pot_A2': build_pot_a2, 'Pot_B2': build_pot_b2, 'Pot_C2': build_pot_c2, 'Stack_B2': build_stack_b2,
         'Stack_C2': build_stack_c2, 'Jar_B2': build_jar_b2}


def build(item):
    return ITEMS[item]()


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    x = 0.0
    for name, fn in ITEMS.items():
        root, parts, det, meta = fn()
        bpy.context.view_layer.update()
        xs = [(o.matrix_world @ Vector(c)).x for o in parts for c in o.bound_box]
        w = max(xs) - min(xs)
        root.location.x = x - min(xs)
        x += w + 0.08
        zs = [(o.matrix_world @ Vector(c)).z for o in parts for c in o.bound_box]
        print('ITEM', name, 'w', round(w, 3), 'h', round(max(zs) - min(zs), 3), 'zmin', round(min(zs), 4),
              'tris', sum(len(o.data.polygons) for o in parts))
    for o in bpy.data.objects:
        if o.type == 'EMPTY' and o.parent is None:
            o.location.x -= x / 2
    BLEND_DIR.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / 'QN04c_Lineup.blend'))

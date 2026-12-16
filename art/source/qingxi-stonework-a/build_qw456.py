# QW04 stone steps down the bank, QW05 cobble path + kerbs, QW06 retaining wall (A, Johnnnny0823)
#   docs/execution/2026-12-12/A-104h-creek-stonework.md batch 2.
#   QW04: 1.2 m / 2 m wide flights, rise 0.18; treads are kerb-length dressed stones of mixed length, grass in the joints, wetter and greener
#         towards the bottom; cheek stones either side matching QS06 low walls. Straight wide / narrow, corner (landing + turn), top (meets a path).
#   QW05: 2 x 1 m cobble tiles, cobbles set on edge in herringbone, centre worn lower and polished; loose cobbles and grass at the edges.
#         Tiles: New, Old, Grassy, Missing. Kerb: 2 m straight x2, corner.
#   QW06: dry-laid retaining wall, bigger and squarer than QS06, battered back ~8 deg; grass on top, dark rain streaks, wet mossy foot.
#         4 m segments, 1.6 m high: Straight A/B (sample A), Corner, Stepped (steps up 0.4 m), End.
#   blender -b --factory-startup -P build_qw456.py -- <kit> <common> <out> [ID ...] [--force] [--cfg=json]
import bpy, bmesh, sys, os, math, json, random
from mathutils import Vector, noise
AV = sys.argv[sys.argv.index('--') + 1:]
KIT, COM, OUT = AV[:3]; ONLY = [a for a in AV[3:] if not a.startswith('--')]; FORCE = '--force' in AV
CFG = json.loads(next((a[6:] for a in AV if a.startswith('--cfg=')), '{}'))
sys.path.insert(0, KIT); sys.path.insert(0, COM)
import ct_mats as K, qs_common as Q
import look_v2 as V
PKG = 'docs/execution/2026-12-12/A-104h-creek-stonework.md'


def set_tv_obj(o, v): K.set_tv(o, [v] * len(o.data.vertices))


def place(o, loc, rz=0):
    o.location = loc; o.rotation_euler.z = rz; Q.apply_all(o); bpy.ops.object.transform_apply(location=True); return o


def wet_stone(name, moss, reach, zwet):
    """stone that gets wetter / greener below zwet (object z) - used for the steps (bottom = creek)"""
    m = Q.qs01_granite(name, moss=moss, reach=reach)                 # v002b review: QS01 granite grain
    N, L = m.node_tree.nodes, m.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    oz = K.obj_z(N, L); wet = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', oz, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 4, 4, .6), .12)), zwet - .3, zwet + .2))
    c = B.inputs['Base Color'].links[0].from_socket
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', wet, CFG.get('wetk', .8)), c, (.022, .03, .016), 'MULTIPLY')
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MULTIPLY', wet, K.mask(N, L, K.nz(N, L, 7, 5, .6), .45, .6)), .8), c, Q.MOSS_COL[1])
    L.new(c, B.inputs['Base Color'])
    r = B.inputs['Roughness'].links[0].from_socket if B.inputs['Roughness'].links else B.inputs['Roughness'].default_value
    L.new(K.mth(N, L, 'MAXIMUM', .18, K.mth(N, L, 'SUBTRACT', r, K.mth(N, L, 'MULTIPLY', wet, .45))), B.inputs['Roughness']); return m


def finish(pid, P, d, parts, mat, tgt, tex, cols, info, socks=(), details=()):
    for o in parts: o.data.materials.clear(); o.data.materials.append(mat)
    o = Q.join(parts, pid); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    Q.decimate(o, min(1, tgt / Q.tris(o))); Q.uv_unwrap(o, margin=.004, angle=50)
    Q.bake(o, os.path.join(d, 'Textures', pid), tex, off=(P['seed'] % 37, P['seed'] % 19, 0))
    Ls = Q.lods(o, pid)
    info.update({'package': PKG, 'texture_resolution_px': {f'{pid}_{s}.png': [tex, tex] for s in ('Albedo', 'Normal', 'ORM', 'MaskURP')}})
    Q.export(d, pid, info, Ls, cols, details=list(details), sockets=list(socks), blend_dir=os.path.join(OUT, '_blend'))


def atlas():
    a = os.path.join(OUT, '_shared', 'QS_LeafAtlas.png'); os.makedirs(os.path.dirname(a), exist_ok=True)
    if not os.path.exists(a): Q.leaf_atlas(a)
    return a


def box_col(pid, nm, c, s, rz=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); b = bpy.context.object; b.scale = s; b.rotation_euler.z = rz; Q.apply_all(b)
    bpy.ops.object.transform_apply(location=True); b.name = f'{pid}_Collision_{nm}'; return b


# ---------------- QW04 steps ----------------
RISE, RUN = .18, .32


def flight(pid, W, n, rr, mat, x0=0, y0=0, z0=0, turn=0):
    """n steps going DOWN towards -Y from (x0, y0, z0) (top tread top at z0). returns stones and joint points for grass"""
    parts, joints = [], []
    ca, sa = math.cos(turn), math.sin(turn)
    def T(x, y): return Vector((x0 + x * ca - y * sa, y0 + x * sa + y * ca))
    for i in range(n):
        zt = z0 - i * RISE; x = -W / 2
        while x < W / 2 - .08:
            ln = min(rr.uniform(.35, .85), W / 2 - x)
            if W / 2 - x - ln < .2: ln = W / 2 - x
            hb = zt - (z0 - n * RISE) + .15
            b = K.cut_stone(f'{pid}_T{i}_{len(parts)}', (ln - .012, RUN + .05, hb), mat, seed=rr.randint(1, 999), chip=.6, res=.035)   # v002b: hard edges
            p = T(x + ln / 2, -i * RUN - RUN / 2)
            parts.append(place(b, (p.x, p.y, zt - hb / 2 + rr.uniform(-.008, .008)), turn + rr.uniform(-.02, .02)))
            set_tv_obj(parts[-1], rr.random())
            j = T(x + ln, -i * RUN - RUN / 2); joints.append((j.x, j.y, zt)); x += ln
        jb = T(rr.uniform(-W / 2, W / 2), -i * RUN - .02); joints.append((jb.x, jb.y, zt))
    for sg in (-1, 1):                                                 # cheek blocks either side, stepping down with the treads (QS06 height above tread)
        for i in range(n):
            zt = z0 - i * RISE + CFG.get('cheek', .3); hb = zt - (z0 - n * RISE) + .15
            c = K.cut_stone(f'{pid}_Ch{sg}{i}', (.34, RUN + .02, hb), mat, seed=rr.randint(1, 999), chip=.9, res=.04)
            p = T(sg * (W / 2 + .18), -i * RUN - RUN / 2)
            parts.append(place(c, (p.x, p.y, zt - hb / 2 + rr.uniform(-.02, .02)), turn + rr.uniform(-.03, .03))); set_tv_obj(parts[-1], rr.random())
    return parts, joints


def steps(pid, P, d):
    rr = random.Random(P['seed']); n = P.get('n', 5); W = P['W']; zbot = -n * RISE
    mat = wet_stone(pid + '_Proc', moss=CFG.get('moss4', .9), reach=.12, zwet=zbot + 2 * RISE + .05)   # bottom two treads wet
    parts, joints = [], []
    if P.get('corner'):                                                # 3 steps down, square landing, turn 90 deg, 3 more steps
        a, j = flight(pid + 'a', W, 3, rr, mat); parts += a; joints += j
        lz = -3 * RISE; land = K.cut_stone(pid + '_Land', (W + .02, W + .02, RISE + .12), mat, seed=7, chip=1.2, res=.04)
        parts.append(place(land, (0, -3 * RUN - W / 2, lz - (RISE + .12) / 2))); set_tv_obj(land, .5)
        b, j = flight(pid + 'b', W, 3, rr, mat, x0=-W / 2, y0=-3 * RUN - W / 2, z0=lz - RISE, turn=-math.pi / 2); parts += b; joints += j
        zbot = lz - 3 * RISE
    else:
        a, j = flight(pid, W, n, rr, mat); parts += a; joints += j
    if P.get('top'):                                                   # top piece: a flat paved apron that meets the path (QW05 width 1 m)
        for k in range(3):
            ap = K.cut_stone(f'{pid}_Ap{k}', (W + .3, .32, .12), mat, seed=rr.randint(1, 999), chip=1.2, res=.04)
            parts.append(place(ap, (0, .17 + k * .33, -.06))); set_tv_obj(ap, rr.random())
    det = Q.ground_detail(pid + '_Detail_Grass', joints, rr, atlas(), leaves=int(len(joints) * .6), tufts=int(len(joints) * .5), h=.14, tuft_dry=.3, blades=(6, 12))
    fs = [((j[0], j[1], j[2] + .005), rr.uniform(.35, .55)) for j in rr.sample(joints, max(2, len(joints) // 5))]      # v002b: small ferns in the joints
    fern = V.ferns(pid + '_Detail_Fern', fs, rr, tex_dir=os.path.join(d, 'Textures'))
    cols = [box_col(pid, 'Ramp', (0, -n * RUN / 2, zbot / 2), (W + .7, n * RUN, -zbot))] if not P.get('corner') else \
        [box_col(pid, 'RampA', (0, -1.5 * RUN, -1.5 * RISE), (W + .7, 3 * RUN, 3 * RISE)), box_col(pid, 'RampB', (-W / 2 - 1.5 * RUN, -3 * RUN - W / 2, -4.5 * RISE), (3 * RUN, W + .7, 6 * RISE))]
    info = {'name_zh': P['zh'], 'slot': 'A1_QingxiCreek_BankSteps', 'size_m': {'width': W, 'rise': RISE, 'run': RUN, 'steps': n if not P.get('corner') else 6},
            'orientation': 'top at y = 0 / z = 0, going down towards -Y', 'cheeks': 'match QS06 low wall'}
    finish(pid, P, d, parts, mat, CFG.get('tris4', 12000) * (1.4 if P.get('corner') else 1), 2048, cols, info,
           [Q.socket('Socket_Top', (0, 0, 0)), Q.socket('Socket_Bottom', (0, -n * RUN, zbot) if not P.get('corner') else (-W / 2 - 3 * RUN, -3 * RUN - W / 2, zbot))], [det, fern])


# ---------------- QW05 cobble path ----------------
def cobble_mat(name, worn=1.0):
    m = Q.qs01_granite(name, moss=CFG.get('moss5', .25), reach=.04, cols=CFG.get('ccols', ((.2, .17, .115), (.5, .445, .32))), grain=110, speck=.04)   # v002b: pale grey-yellow
    N, L = m.node_tree.nodes, m.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    ob = N.new('ShaderNodeTexCoord').outputs['Object']; sp = N.new('ShaderNodeSeparateXYZ'); L.new(ob, sp.inputs[0])
    mid = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ABSOLUTE', sp.outputs['Y']), .15, .42))   # walking line down the middle
    w = K.mth(N, L, 'MULTIPLY', mid, worn)
    c = B.inputs['Base Color'].links[0].from_socket
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', w, .55), c, CFG.get('polish5', (.52, .47, .37)))
    # v002: packed pale earth between the cobbles (three-view option2), darker and damp in places
    earth = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', sp.outputs['Z'], K.mth(N, L, 'MULTIPLY', K.nz(N, L, 20, 3, .5, None, ob), .01)), .011, .02))
    ec = K.ramp(N, L, K.nz(N, L, 7, 5, .6, None, ob), [(.35, (.2, .155, .095)), (.65, (.34, .27, .165))])     # sandy soil
    L.new(K.mix(N, L, earth, c, ec), B.inputs['Base Color'])
    r = B.inputs['Roughness'].links[0].from_socket if B.inputs['Roughness'].links else B.inputs['Roughness'].default_value
    L.new(K.mth(N, L, 'ADD', K.mth(N, L, 'SUBTRACT', r, K.mth(N, L, 'MULTIPLY', w, .42)), K.mth(N, L, 'MULTIPLY', earth, .35)), B.inputs['Roughness']); return m


def path(pid, P, d):
    rr = random.Random(P['seed']); Lx, Wy = 2.0, 1.0; mat = cobble_mat(pid + '_Proc', worn=P.get('worn', 1))
    parts, gaps = [], []
    bed = K.cut_stone(pid + '_Bed', (Lx, Wy, .1), mat, seed=3, chip=0, res=.5); parts.append(place(bed, (0, 0, -.044)))   # v002b: bed raised so sand fills the joints; set_tv_obj(bed, .0)
    # herringbone: rows across Y, cobbles leaning alternately +-35 deg about X, chevron pointing +X
    # v002 herringbone: parallel diagonal lines (45 deg) meet at the centre line in chevrons pointing -X;
    # each line is 2-4 long thin cobbles laid end to end, set on edge (three-view option2)
    pitch = CFG.get('pitch', .082); c45 = math.sqrt(.5); xi = -Lx / 2 - Wy / 2
    while xi < Lx / 2 + Wy / 2:
        for side in (-1, 1):
            t = .015 + rr.uniform(0, .03)
            while t < (Wy / 2 - .035) / c45:
                s = rr.uniform(.13, .21); h = rr.uniform(.06, .08); th = rr.uniform(.05, .062)
                tc = t + s / 2; px, py = xi + tc * c45, side * tc * c45
                t += s + rr.uniform(.006, .016)
                if abs(px) > Lx / 2 - .035 - s * .36 or abs(py) > Wy / 2 - .03: continue
                if P.get('missing') and noise.noise(Vector((px * 1.3, py * 1.3, 7))) > .28: gaps.append((px, py, -.02)); continue
                loose = abs(py) > Wy / 2 - .12 and rr.random() < P.get('loose', .15)
                c = K.rock(f'{pid}_C', (s, th, h), mat, seed=rr.randint(1, 999), round_=.8, cuts=3, crack=0, sub=2)
                sink = -.018 * max(0, 1 - abs(py) / .38) * P.get('worn', 1)       # worn lower in the middle
                c.location = (px, py, CFG.get('stick', .03) - h * .5 + sink + (rr.uniform(.0, .03) if loose else 0))
                c.rotation_euler = (rr.uniform(-.05, .05), rr.uniform(-.05, .05), side * math.radians(45) + rr.uniform(-.06, .06) + (rr.uniform(-.5, .5) if loose else 0))
                Q.apply_all(c); bpy.ops.object.transform_apply(location=True); set_tv_obj(c, rr.random()); parts.append(c)
                if loose or rr.random() < .06: gaps.append((px, py, .0))
        xi += pitch
    if P.get('grass'): gaps += [(rr.uniform(-Lx / 2, Lx / 2), rr.choice((-1, 1)) * rr.uniform(.25, .48), 0) for _ in range(40)]
    det = Q.ground_detail(pid + '_Detail_Grass', gaps or [(Lx / 2 - .1, Wy / 2 - .1, 0)], rr, atlas(), leaves=int(len(gaps) * .5),
                          tufts=max(2, int(len(gaps) * (.8 if P.get('grass') else .4))), h=.1, tuft_dry=.25, blades=(5, 10))
    cols = [box_col(pid, 'Path', (0, 0, -.05), (Lx, Wy, .1))]
    info = {'name_zh': P['zh'], 'slot': 'A1_QingxiVillage_CobblePath', 'size_m': {'length': Lx, 'width': Wy}, 'tile': 'ends flat at x = +-1, tiles along X',
            'top_z': .05}
    finish(pid, P, d, parts, mat, CFG.get('tris5', 14000), 2048, cols, info, [Q.socket('Socket_PathA', (-1, 0, 0)), Q.socket('Socket_PathB', (1, 0, 0))], [det])


def kerb(pid, P, d):
    rr = random.Random(P['seed']); mat = Q.qs01_granite(pid + '_Proc', moss=.6, reach=.1, cols=CFG.get('ccols', ((.2, .17, .115), (.5, .445, .32))), speck=.04); parts = []
    def run(x0, x1, y, rz=0):
        x = x0
        while x < x1 - .05:
            ln = min(rr.uniform(.35, .6), x1 - x); b = K.cut_stone(f'{pid}_K{len(parts)}', (ln - .012, .14, .26), mat, seed=rr.randint(1, 999), chip=1.6, res=.03)
            c = Vector((x + ln / 2, y, .13 - .1 + rr.uniform(-.015, .01)))
            if rz: c = Vector((y, x + ln / 2, c.z))
            parts.append(place(b, c, rz + rr.uniform(-.03, .03))); set_tv_obj(parts[-1], rr.random()); x += ln
    if P.get('corner'):
        run(-1, 0, 0); run(0, 1, 0, rz=math.pi / 2)
    else: run(-1, 1, 0)
    cols = [box_col(pid, 'Kerb', (0, 0, .03), (2, .14, .26))] if not P.get('corner') else [box_col(pid, 'KerbA', (-.5, 0, .03), (1, .14, .26)), box_col(pid, 'KerbB', (0, .5, .03), (.14, 1, .26))]
    finish(pid, P, d, parts, mat, 3000, 1024, cols, {'name_zh': P['zh'], 'slot': 'A1_QingxiVillage_CobblePath', 'size_m': {'length': 2.0, 'height_above_path': .16}})


# ---------------- QW06 retaining wall ----------------
def wall_mat(name):
    m = Q.qs01_stone(name, moss=CFG.get('moss6', .35), reach=.04)                                   # v002d review: QS01's warm granite, moss only in joints / foot
    N, L = m.node_tree.nodes, m.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    oz6 = K.obj_z(N, L); gm6 = N.new('ShaderNodeNewGeometry')
    cav = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, gm6.outputs['Pointiness'], .45, .51))                   # joints / recesses
    foot = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', oz6, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 4, 4, .6), .12)), .05, .35))   # wall foot
    mz = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MAXIMUM', cav, foot), K.mask(N, L, K.nz(N, L, 9, 5, .6), .35, .55))
    L.new(K.mix(N, L, K.mth(N, L, 'MULTIPLY', mz, .85), B.inputs['Base Color'].links[0].from_socket, K.ramp(N, L, K.nz(N, L, 30, 4, .6), [(.3, Q.QS01_MOSS[0]), (.7, Q.QS01_MOSS[1])])), B.inputs['Base Color'])
    ob = N.new('ShaderNodeTexCoord').outputs['Object']; sp = N.new('ShaderNodeSeparateXYZ'); L.new(ob, sp.inputs[0])
    m4 = N.new('ShaderNodeMapping'); m4.inputs['Scale'].default_value = (11, 11, .55); L.new(ob, m4.inputs['Vector'])
    streak = K.mask(N, L, K.nz(N, L, 1, 3, .5, None, m4.outputs['Vector']), .5, .58)               # vertical rain streaks (v002b: darker, longer)
    streak = K.mth(N, L, 'MULTIPLY', streak, K.mask(N, L, sp.outputs['Z'], -.2, .9))
    c = B.inputs['Base Color'].links[0].from_socket
    L.new(K.mix(N, L, K.mth(N, L, 'MULTIPLY', streak, CFG.get('streak', .25)), c, (.03, .028, .024)), B.inputs['Base Color']); return m


def rwall(pid, P, d):
    rr = random.Random(P['seed']); H = P.get('H', 1.6); Lx = P.get('L', 4.0); bat = math.radians(8); mat = wall_mat(pid + '_Proc')
    parts, tops = [], []
    def course_run(x0, x1, zb, H_, y_face, rz=0):
        z = zb
        while z < zb + H_ - .05:
            h = min(rr.uniform(*CFG.get('hcourse', (.34, .58))), zb + H_ - z); x = x0 - rr.uniform(0, .2)
            while x < x1 - .05:
                ln = rr.uniform(*CFG.get('lstone', (.6, 1.45))) if rr.random() > .1 else rr.uniform(.14, .24); a, b = max(x0, x), min(x1, x + ln); x += ln + rr.uniform(.0, .05)
                if b - a < .12: continue
                hh = h if b - a > .3 else h * rr.uniform(.45, .6)              # v002b: small stones sit in the course, chinked above
                st = K.cut_stone(f'{pid}_S{len(parts)}', (b - a - .02, .5, hh - .02), mat, seed=rr.randint(1, 999), chip=rr.uniform(.8, 1.25), res=.04)       # v002c: big, squared (方整)
                if hh < h:
                    for k_ in range(2):
                        cs = min(h - hh - .02, (b - a) * .45)
                        if cs < .06: break
                        ch = K.cut_stone(f'{pid}_Ck{len(parts)}{k_}', (cs, .3, cs * .85), mat, seed=rr.randint(1, 999), chip=2.2, res=.03)
                        ccy = y_face + .15 + (z - zb + hh + cs / 2) * math.tan(bat) + rr.uniform(-.01, .02)
                        cc = Vector((a + (b - a) * (.27 + .46 * k_), ccy, z + hh + cs * .45))
                        if rz: cc = Vector((-ccy, cc.x, cc.z))
                        ch.location = cc; ch.rotation_euler = (bat * (1 if not rz else 0), (-bat if rz else 0), rz + rr.uniform(-.3, .3))
                        Q.apply_all(ch); bpy.ops.object.transform_apply(location=True); set_tv_obj(ch, rr.random()); parts.append(ch)
                for v in st.data.vertices: v.co += v.co.normalized() * .015 * noise.noise(v.co * 4 + Vector((len(parts), 0, 0)))
                st.data.update()
                yb = y_face + .25 + (z - zb + h / 2) * math.tan(bat) + rr.uniform(-CFG.get('proud', .025), CFG.get('proud', .025))
                c = Vector(((a + b) / 2, yb, z + h / 2))
                if rz: c = Vector((-yb + y_face * 0, (a + b) / 2, z + h / 2))
                c.z -= (h - hh) / 2; st.location = c; st.rotation_euler = (bat * (1 if not rz else 0), (-bat if rz else 0), rz + rr.uniform(-.05, .05))
                st.rotation_euler.y += rr.uniform(-.04, .04)
                Q.apply_all(st); bpy.ops.object.transform_apply(location=True); set_tv_obj(st, rr.random()); parts.append(st)
            z += h
        # hidden core behind every run so the joints read dark instead of letting light through
        cy = y_face + .6 + H_ * math.tan(bat) / 2
        core = K.cut_stone(f'{pid}_Core{len(parts)}', (x1 - x0 + .03, .45, H_), mat, seed=3, chip=0, res=.5)
        cc = ((x0 + x1) / 2, cy) if not rz else (-cy, (x0 + x1) / 2)
        core.location = (cc[0], cc[1], zb + H_ / 2); core.rotation_euler = (bat if not rz else 0, -bat if rz else 0, rz)
        Q.apply_all(core); bpy.ops.object.transform_apply(location=True); set_tv_obj(core, .05); parts.append(core)
    if P.get('corner'):
        course_run(-Lx / 2, 0, -.2, H + .2, 0); course_run(0, Lx / 2, -.2, H + .2, 0, rz=math.pi / 2)
        for i in range(30): tops.append((rr.uniform(-Lx / 2, 0), rr.uniform(.4, .7), H)); tops.append((rr.uniform(-.7, -.4), rr.uniform(0, Lx / 2), H))
    elif P.get('stepped'):
        for k, (a, b, h) in enumerate(((-Lx / 2, -Lx / 6, H), (-Lx / 6, Lx / 6, H + .3), (Lx / 6, Lx / 2, H + .6))):
            course_run(a, b, -.2, h + .2, 0)
            for i in range(10): tops.append((rr.uniform(a, b), rr.uniform(.4, .7), h))
    else:
        hh = H if not P.get('end') else None
        if P.get('end'):                                              # end: steps down towards +X and returns into the bank
            for k, (a, b, h) in enumerate(((-Lx / 2, 0, H), (0, Lx / 4, H * .6), (Lx / 4, Lx / 2, H * .3))):
                course_run(a, b, -.2, h + .2, 0)
                for i in range(10): tops.append((rr.uniform(a, b), rr.uniform(.4, .7), h))
        else:
            course_run(-Lx / 2, Lx / 2, -.2, H + .2, 0)
            for i in range(40): tops.append((rr.uniform(-Lx / 2, Lx / 2), rr.uniform(.4, .75), H))
    # earth cap on top (behind the face) so the grass has something to sit on
    soil = K.cut_stone(pid + '_Soil', (Lx, .7, .1), mat, seed=3, chip=.4, res=.08); parts.append(place(soil, (0, .4 + H * math.tan(bat), H - .02))); set_tv_obj(soil, 0)
    if P.get('corner') or P.get('stepped') or P.get('end'): bpy.data.objects.remove(parts.pop())
    edge = [(t[0], t[2] * math.tan(bat) + rr.uniform(.02, .12), t[2]) for t in tops if not P.get('corner')]   # v002b: ring of grass hanging over the face edge
    det = Q.ground_detail(pid + '_Detail_Grass', tops + edge, rr, atlas(), leaves=len(tops), tufts=int(len(tops) * 2.2), h=CFG.get('gh6', .42), tuft_dry=.3, blades=(12, 22))
    cols = [box_col(pid, 'Wall', (0, .3 + H * math.tan(bat) / 2, H / 2 - .1), (Lx, .6 + H * math.tan(bat), H + .2))] if not P.get('corner') else \
        [box_col(pid, 'WallA', (-Lx / 4, .4, H / 2 - .1), (Lx / 2, .8, H + .2)), box_col(pid, 'WallB', (-.4, Lx / 4, H / 2 - .1), (.8, Lx / 2, H + .2))]
    info = {'name_zh': P['zh'], 'slot': 'A1_QingxiVillage_RetainingWall', 'size_m': {'length': Lx, 'height': H, 'batter_deg': 8},
            'orientation': 'face looks -Y, bank behind at +Y, ground z = 0, ends flat at x = +-L/2'}
    finish(pid, P, d, parts, mat, CFG.get('tris6', 16000), 2048, cols, info, [], [det])


PIECES = {
    'QW04_Straight_Wide': (steps, dict(zh='下水石階 直段 寬（2 m、五級）', seed=4011, W=2.0)),
    'QW04_Straight_Narrow': (steps, dict(zh='下水石階 直段 窄（1.2 m、五級）', seed=4027, W=1.2)),
    'QW04_Corner': (steps, dict(zh='下水石階 轉角（三級、平台、轉 90° 再三級）', seed=4039, W=1.2, corner=True)),
    'QW04_Top': (steps, dict(zh='下水石階 頂端接路（上面一片鋪石接 QW05 小徑）', seed=4051, W=1.2, n=3, top=True)),
    'QW05_Path_New': (path, dict(zh='卵石小徑 新（排得整齊、中間還沒走低）', seed=5011, worn=.3, loose=.03)),
    'QW05_Path_Old': (path, dict(zh='卵石小徑 舊（中間走低走亮、路邊幾顆鬆了）', seed=5027, worn=1.0, loose=.18)),
    'QW05_Path_Grassy': (path, dict(zh='卵石小徑 長草（兩邊縫裡長滿草）', seed=5039, worn=.8, loose=.2, grass=True)),
    'QW05_Path_Missing': (path, dict(zh='卵石小徑 缺石頭（中間掉了一片、露出土）', seed=5051, worn=1.0, loose=.2, missing=True)),
    'QW05_Kerb_A': (kerb, dict(zh='路緣石 直段 A（2 m）', seed=5063)),
    'QW05_Kerb_B': (kerb, dict(zh='路緣石 直段 B（2 m、石塊長短不同）', seed=5077)),
    'QW05_Kerb_Corner': (kerb, dict(zh='路緣石 轉角', seed=5089, corner=True)),
    'QW06_Straight_A': (rwall, dict(zh='擋土石牆 直段 A（4 m、1.2 m 高：岸高出水面約 1 m）', seed=6011, H=1.2)),
    'QW06_Straight_B': (rwall, dict(zh='擋土石牆 直段 B（4 m、1.2 m 高、石塊排法不同）', seed=6029, H=1.2)),
    'QW06_Corner': (rwall, dict(zh='擋土石牆 轉角（往後轉 90°、1.2 m 高）', seed=6043, corner=True, H=1.2)),
    'QW06_Stepped': (rwall, dict(zh='擋土石牆 往上一階一階（1.0 m 起、每階高 0.3 m）', seed=6059, stepped=True, H=1.0)),
    'QW06_End': (rwall, dict(zh='擋土石牆 端頭（1.2 m、往 +X 一階一階收低）', seed=6071, end=True, H=1.2)),
}

for pid, (fn, P) in PIECES.items():
    if ONLY and pid not in ONLY: continue
    d = os.path.join(OUT, pid)
    if os.path.exists(os.path.join(d, f'{pid}_{Q.VER}.fbx')) and not FORCE: print('SKIP', pid); continue
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.world = bpy.data.worlds.new('W')
    fn(pid, P, d)
print('QW456 BUILD DONE')

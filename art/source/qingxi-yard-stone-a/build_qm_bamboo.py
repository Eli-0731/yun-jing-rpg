# QM06-QM11 yard bamboo / wood pieces (A, Johnnnny0823) - docs/execution/2026-12-15/A-150h-john.md batch 2.
#   QM06 eaves drip gutter, QM07 bamboo ladders, QM08 wheelbarrows, QM09 bamboo water pipes, QM10 hen cover + dog kennel,
#   QM11 carrying pole + buckets, broom, dustpan, sickle. Old bamboo (grey-yellow-brown), weathered wood, QS01 granite.
#   blender -b --factory-startup -P build_qm_bamboo.py -- <kit> <qs01 common> <qm common> <out> [ID ...] [--force] [--cfg=json]
import bpy, bmesh, sys, os, math, json, random
from mathutils import Vector, noise, Matrix
AV = sys.argv[sys.argv.index('--') + 1:]
KIT, COM, QMC, OUT = AV[:4]; ONLY = [a for a in AV[4:] if not a.startswith('--')]; FORCE = '--force' in AV
CFG = json.loads(next((a[6:] for a in AV if a.startswith('--cfg=')), '{}'))
for p in (KIT, COM, QMC): sys.path.insert(0, p)
import ct_mats as K, qs_common as Q, look_v2 as V
import qm_common as M
from qm_common import band, ocomp, lay, polish, wet, fix, tv, setmat, mesh_of


def bake(objs, pid, nm, tex, tgt, d, P, angle=60): return M.bake_group(objs, pid, nm, tex, tgt, d, P['seed'], angle)


def mud(pid, nm='MudProc', wetness=.45): return V.mud(f'{pid}_{nm}', wet=wetness, tint=(.85, .78, .7))


def M_box(pid, nm, c, s, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c, rotation=rot); b = bpy.context.object; b.scale = s; Q.apply_all(b)
    bpy.ops.object.transform_apply(location=True); b.name = f'{pid}_Collision_{nm}'; b.data.materials.clear(); return b


def rope_mat(pid): return M.rope_mat(pid + '_RopeProc', ((.09, .07, .045), (.27, .215, .14)))


# ======================= QM07 bamboo ladders =======================
def ladder(pid, P, d):
    """three-view option1: two thick old culms as rails (thicker at the foot), thin culm rungs pushed through holes beside
    the nodes with short stubs out the far side, each joint lashed with hemp in an X. Leans at 75 deg on a wall at +Y."""
    rr = random.Random(P['seed']); Ln = 3.0; ang = math.radians(P.get('lean', 75)); old = P.get('old', False)
    bm_ = M.bamboo_mat(pid + '_BambooProc', moss=.45 if old else .2, grey=.7 if old else .5,
                       lo=(.11, .095, .06) if old else M.BAM_LO, hi=(.24, .21, .15) if old else M.BAM_HI)
    N, L, B = M.bsdf(bm_); x, y, z = ocomp(N, L)
    lay(bm_, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, z, .1, .4)), .55), (.06, .07, .025))   # damp and moss at the feet
    rope = rope_mat(pid)
    up = Vector((0, math.cos(ang), math.sin(ang)))                       # along the rails, leaning towards +Y
    w0, w1 = .44, .36                                                    # rail spacing (centres) foot / top
    specs = []
    for s in (-1, 1):
        p0 = Vector((s * w0 / 2, 0, 0)); p1 = Vector((s * w1 / 2, 0, 0)) + up * Ln
        specs.append((p0, p1, .036, .028, None, rr.random()))
    rails = M.bamboo_obj(pid + '_Rails', bm_, specs, rr, node=.34, nu=14)
    rspecs = []; lash = bmesh.new(); rungs_t = [.32 + .34 * k for k in range(8)]
    miss = P.get('missing')
    for k, t in enumerate(rungs_t):
        if t > Ln - .2: break
        hw = (w0 + (w1 - w0) * t / Ln) / 2
        c = up * t
        if k == miss:                                                    # lost rung: frayed rope stubs left on the rails
            for s in (-1, 1):
                M.coil(lash, c + Vector((s * hw, 0, 0)), up, .04, -.03, .03, 2.5, rr, .005)
            continue
        rspecs.append((c + Vector((-hw - .07, 0, 0)), c + Vector((hw + .07, 0, 0)), .015, .014, None, rr.random()))
        for s in (-1, 1):                                                # lashing: wraps on the rail above / below + crossing diagonals
            rc = c + Vector((s * hw, 0, 0))
            M.coil(lash, rc, up, .041, -.045, -.022, 2.5, rr, .0045)
            M.coil(lash, rc, up, .041, .022, .045, 2.5, rr, .0045)
            for dz in (-1, 1):
                a0 = rc + up * (.035 * dz) + Vector((0, -.042, 0)); a1 = rc + Vector((-s * .03, -.018, -.0)) + up * (-.012 * dz)
                M.tube(lash, [a0.lerp(a1, i / 4) for i in range(5)], .0045, rr, seg=5)
    rungs = M.bamboo_obj(pid + '_Rungs', M.bamboo_mat(pid + '_RungProc', moss=.1, grey=1.0 if old else .5, axis='X'), rspecs, rr, node=.3, nu=10)
    if old:                                                              # top of one rail split open
        for v in rails.data.vertices:
            if v.co.z > Ln * math.sin(ang) - .25 and v.co.x > 0 and v.co.y > 0: v.co.x += .012 * (v.co.z - (Ln * math.sin(ang) - .25)) / .25
        rails.data.update()
    lo = mesh_of(lash, pid + '_Lashing', rope); tv(lo, .5)
    col = [M_box(pid, 'Ladder', up * (Ln / 2) + Vector((0, 0, 0)), (w0 + .1, .08, Ln), rot=(-(math.pi / 2 - ang), 0, 0))]
    parts = [bake([rails, rungs], pid, 'Bamboo', 1024, 9000, d, P, 66), bake([lo], pid, 'Rope', 512, 6000, d, P)]
    top = up * Ln
    return parts, col, {'length_m': Ln, 'lean_deg': P.get('lean', 75), 'top_contact': [0, round(top.y + .04, 3), round(top.z, 3)],
                        'note': 'feet at y=0, leans on a wall face at y≈%.2f; rotate about X to change the lean' % (top.y + .04),
                        'missing_rung': miss is not None}, [Q.socket('Socket_WallTop', (0, top.y + .04, top.z))]


PIECES = {
    'QM07_Ladder_New': (ladder, dict(zh='竹梯 新的（3 m，八根橫檔）', seed=701)),
    'QM07_Ladder_Old': (ladder, dict(zh='竹梯 舊的、少一根橫檔（邊竹頂端裂、苔多、灰）', seed=709, old=True, missing=3, lean=73)),
}

# ======================= QM09 bamboo water pipes =======================
SEAT = .9                                                                # pipe bottom sits on the forks at this height


def pipe(pid, P, d):
    """three-view option1: a big culm split in half, nodes cut out, laid open side up on the forks; a film of water inside,
    drips at the downstream end. Origin under the middle of the pipe on the ground (same frame as the supports)."""
    rr = random.Random(P['seed']); Ln = 2.0; r = .06; old = P.get('old', False); sag = P.get('sag', 0)
    bmat = M.bamboo_mat(pid + '_BambooProc', moss=.22 if old else .1, grey=1.0 if old else .8, axis='X')   # core v002: less green
    N, L, B = M.bsdf(bmat); x, y, z = ocomp(N, L)
    inside = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, z, SEAT + r * .55, SEAT + r * .8))
    wet(bmat, K.mth(N, L, 'MULTIPLY', inside, .9), .45, .2)                       # inside always wet, algae green
    lay(bmat, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MULTIPLY', inside, .55), K.mask(N, L, K.nz(N, L, 6, 4, .6), .55, .7)), (.06, .062, .03))   # core v002: thin brown-green slime in patches
    bm = bmesh.new(); nds = []
    rings = M.culm(bm, Vector((-Ln / 2, 0, SEAT + r)), Vector((Ln / 2, 0, SEAT + r)), r, r * .95, rr, .38, 14, nds, 'half')
    for ring in rings:                                                    # sag in the middle, slight fall towards +X
        for v in ring:
            t = (v.co.x + Ln / 2) / Ln; v.co.z -= sag * math.sin(math.pi * t) + .03 * t
    o = mesh_of(bm, pid + '_Pipe', bmat); M.set_attr(o, 'nd', nds); M.set_attr(o, 'tv', [rr.random()] * len(o.data.vertices))
    if old:                                                               # split along one rim
        for v in o.data.vertices:
            if v.co.y > r * .8 and -.3 < v.co.x < .4: v.co.y += .006 * math.sin((v.co.x + .3) / .7 * math.pi)
        o.data.update()
    wm = M.water_mat(pid + '_WaterProc', (.05, .065, .055))
    bm = bmesh.new(); seg = 40; vs = []
    for i in range(seg + 1):
        xx = -Ln / 2 + .03 + (Ln - .06) * i / seg; t = (xx + Ln / 2) / Ln; zz = SEAT + r - r * .7 - sag * math.sin(math.pi * t) - .03 * t
        vs.append((bm.verts.new((xx, -r * .55, zz)), bm.verts.new((xx, r * .55, zz))))
    for i in range(seg): bm.faces.new((vs[i][0], vs[i + 1][0], vs[i + 1][1], vs[i][1]))
    for k in range(4):                                                    # drips falling from the lip
        zc = SEAT + r * .2 - .05 - .07 * k
        M.tube(bm, [Vector((Ln / 2 + .01, rr.uniform(-.01, .01), zc + .02)), Vector((Ln / 2 + .012, 0, zc)), Vector((Ln / 2 + .01, 0, zc - .015))], [.002, .005, .001], rr, seg=6, wob=.1)
    water = mesh_of(bm, pid + '_Water', wm); tv(water, .5)
    col = [M_box(pid, 'Pipe', (0, 0, SEAT + r / 2), (Ln, 2 * r, r))]
    parts = [bake([o], pid, 'Bamboo', 1024, 4000, d, P, 66), bake([water], pid, 'Water', 128, 400, d, P)]
    return parts, col, {'length_m': Ln, 'outer_diameter_m': 2 * r, 'seat_height_m': SEAT, 'fall_m': .03,
                        'note': 'downstream end at +X (drips); overlap the next pipe ~10 cm; supports stand under each joint'}, [Q.socket('Socket_In', (-Ln / 2, 0, SEAT + r)), Q.socket('Socket_Out', (Ln / 2, 0, SEAT + r - .03))]


def support(pid, P, d):
    """three-view option1: a stout culm with a fork at the top (two short culms lashed on in a Y) - or, X, two culms crossed
    and lashed. Ground under the fork wet from the dripping joint above."""
    rr = random.Random(P['seed']); kind = P['kind']
    bmat = M.bamboo_mat(pid + '_BambooProc', moss=.5, grey=.8)
    N, L, B = M.bsdf(bmat); x, y, z = ocomp(N, L)
    lay(bmat, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, z, .08, .3)), .6), (.05, .06, .02))
    specs = []; lash = bmesh.new()
    if kind == 'Y':
        specs.append((Vector((0, 0, -.15)), Vector((0, 0, SEAT - .02)), .046, .04, None, rr.random()))
        for s in (-1, 1):
            specs.append((Vector((0, s * .005, SEAT - .25)), Vector((0, s * .12, SEAT + .12)), .03, .026, None, rr.random()))
        M.coil(lash, Vector((0, 0, 0)), Vector((0, 0, 1)), .06, SEAT - .24, SEAT - .14, 5, rr, .006)
        M.coil(lash, Vector((0, 0, 0)), Vector((0, 0, 1)), .05, SEAT - .06, SEAT - .02, 2, rr, .006)
    else:
        a0, a1 = Vector((0, .32, -.12)), Vector((0, -.14, SEAT + .1))
        for s in (-1, 1):
            specs.append((Vector((0, s * a0.y, a0.z)), Vector((0, s * a1.y, a1.z)), .036, .03, None, rr.random()))
        tcz = (SEAT - .12 - a0.z) / (a1.z - a0.z); c = Vector((0, 0, SEAT - .12))
        for s in (-1, 1):
            dv = Vector((0, s * (a1.y - a0.y), a1.z - a0.z)).normalized()
            M.coil(lash, c, dv, .04, -.03, .03, 3, rr, .005)
    o = M.bamboo_obj(pid + '_Culms', bmat, specs, rr, .32, 12)
    lo = mesh_of(lash, pid + '_Lashing', rope_mat(pid)); tv(lo, .5)
    md = M.mud_skirt(pid + '_Ground', .03, .3, rr, mud(pid, wetness=.55), ztop=.012, dents=3, rx=1.3, ry=1.0); tv(md, .5)
    col = [M_box(pid, 'Post', (0, 0, SEAT / 2), (.08, .3 if kind == 'X' else .08, SEAT))]
    parts = [bake([o], pid, 'Bamboo', 512, 3500, d, P, 66), bake([lo], pid, 'Rope', 256, 2500, d, P), bake([md], pid, 'Ground', 512, 2000, d, P)]
    return parts, col, {'seat_height_m': SEAT, 'fork': kind, 'buried_m': .15}, [Q.socket('Socket_Seat', (0, 0, SEAT))]


def basin(pid, P, d):
    """three-view option1: a rough-hewn granite trough with a thick rim, moss inside and on the foot, water 9 cm below the
    rim, wet ground round it"""
    rr = random.Random(P['seed']); Lx, Ly, H = .9, .58, .45; wt = .09
    sm = M.granite(pid + '_StoneProc', moss=1.2, reach=.25, lich=.6)
    N, L, B = M.bsdf(sm); x, y, z = ocomp(N, L)
    inner = K.mth(N, L, 'MULTIPLY', band(N, L, x, -Lx / 2 + wt - .01, Lx / 2 - wt + .01, .01), band(N, L, y, -Ly / 2 + wt - .01, Ly / 2 - wt + .01, .01))
    inner = K.mth(N, L, 'MULTIPLY', inner, K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, z, H - .02, H)))
    lay(sm, M.broken(N, L, inner, 8, .25), (.03, .05, .012), rough=.4)                      # slimy green moss on the inner walls
    wet(sm, K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, z, .05, .2)), .55, .4)                    # damp foot (overflow)
    s = M.dressed_block(pid + '_Trough', (Lx, Ly, H + .06), sm, seed=rr.randint(1, 99), bevel=.03, chip=1.4, noise_amp=.008, vs=.012)
    s.location = (0, 0, (H + .06) / 2 - .06); fix(s)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, H - .14 + .2)); c = bpy.context.object; c.scale = (Lx - 2 * wt, Ly - 2 * wt, .4); Q.apply_all(c)
    md_ = c.modifiers.new('bv', 'BEVEL'); md_.width = .04; md_.segments = 3; Q.sel(c); bpy.ops.object.modifier_apply(modifier='bv')
    M.boolean(s, c); M.remesh(s, .01); M.displace(s, .006, 6, P['seed']); setmat(s, sm); tv(s, .5)
    wm = M.water_mat(pid + '_WaterProc', (.03, .045, .035))
    bm = bmesh.new(); vv = [bm.verts.new((sx * (Lx / 2 - wt - .005), sy * (Ly / 2 - wt - .005), H - .09)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; bm.faces.new(vv)
    water = mesh_of(bm, pid + '_Water', wm); tv(water, .5)
    md = M.mud_skirt(pid + '_Ground', .3, .85, rr, mud(pid, wetness=1.0), ztop=.015, dents=4, rx=1.25, ry=1.0); tv(md, .5)
    col = [M_box(pid, 'Trough', (0, 0, H / 2), (Lx, Ly, H))]
    parts = [bake([s], pid, 'Stone', 1024, 6000, d, P), bake([water], pid, 'Water', 64, 2, d, P), bake([md], pid, 'Ground', 512, 2000, d, P)]
    return parts, col, {'size_m': [Lx, Ly, H], 'water_level_z_m': H - .09}, [Q.socket('Socket_Inflow', (0, 0, H))]


# ======================= QM10 hen cover + dog kennel =======================
def hen_cover(pid, P, d):
    """three-view option1: a hemisphere of coarse bamboo splints, square open weave (meridians over-under the rings), thick
    bound rim, a bent-splint loop handle on top. Old one: greyer, a torn hole on one side with broken ends."""
    rr = random.Random(P['seed']); R, Hh = .35, .34; old = P.get('old', False)
    mat = M.bamboo_mat(pid + '_SplintProc', lo=(.11, .09, .05) if old else M.BAM_LO, hi=(.25, .21, .14) if old else M.BAM_HI, moss=.4 if old else .15, grey=1.0 if old else .5)
    bm = bmesh.new(); nm = 22; rings_z = [.06, .12, .18, .235, .28, .315]
    hole = (rr.uniform(-2.4, -1.2), .55) if old else None

    def sph(a, h):
        rr_ = R * math.sqrt(max(0, 1 - (h / Hh) ** 2)); return Vector((rr_ * math.cos(a), rr_ * math.sin(a), h))

    def in_hole(a, h):
        if not hole: return False
        da = abs((a - hole[0] + math.pi) % 6.283 - math.pi); return da < hole[1] * (1 - h / .25) and h < .2

    def runs_of(flags):
        out, cur = [], []
        for i, f in enumerate(flags):
            if f: cur.append(i)
            elif cur: out.append(cur); cur = []
        if cur: out.append(cur)
        return [r for r in out if len(r) > 1]
    for k in range(nm):                                                   # meridians
        a = k / nm * 6.283 + rr.uniform(-.03, .03); pts = []; nr = []
        for i in range(26):
            h = .01 + (Hh - .03) * (i / 25) ** .9; p = sph(a, h)
            nb = sum(1 for rz in rings_z if rz < h)
            off = .004 * (1 if (k + nb) % 2 else -1)
            pts.append(p + p.normalized() * off); nr.append(p.normalized())
        for run in runs_of([not in_hole(a, p.z) for p in pts]):
            M.strip(bm, [pts[i] for i in run], [nr[i] for i in run], .022, .004)
    for j, rz in enumerate(rings_z):                                       # rings
        n = 80; pts = []; nr = []
        for i in range(n + 1):
            a = i / n * 6.283; p = sph(a, rz)
            k = int(round(a / 6.283 * nm)) % nm; off = .004 * (1 if (k + j) % 2 else -1)
            pts.append(p + p.normalized() * off); nr.append(p.normalized())
        for run in runs_of([not in_hole(i / n * 6.283, rz) for i in range(n + 1)]):
            M.strip(bm, [pts[q] for q in run], [nr[q] for q in run], .018, .004)
    rim = [Vector((R * math.cos(i / 60 * 6.283), R * math.sin(i / 60 * 6.283), .012)) for i in range(61)]
    M.tube(bm, rim, .013, rr, seg=8, wob=.08, cap=False)                  # bound rim
    ts = [i / 16 * math.pi for i in range(17)]
    M.strip(bm, [Vector((.055 * math.cos(t), 0, Hh - .01 + .07 * math.sin(t))) for t in ts], [Vector((math.cos(t), 0, math.sin(t))) for t in ts], .02, .006)   # loop handle
    o = mesh_of(bm, pid + '_Cover', mat); M.set_attr(o, 'tv', [rr.random() * .6 + .2 for _ in o.data.vertices]); M.set_attr(o, 'nd', [0] * len(o.data.vertices))
    col = [Q.collision([o], pid, faces=60)[0]]
    parts = [bake([o], pid, 'Bamboo', 1024, 14000, d, P, 66)]
    return parts, col, {'diameter_m': 2 * R, 'height_m': round(Hh + .07, 2), 'torn_hole': bool(hole)}, [Q.socket('Socket_Handle', (0, 0, Hh + .06))]


def kennel(pid, P, d):
    """three-view option1: plank kennel 0.8 x 0.6, gable roof of boards, arched doorway in the front (-Y), straw bedding
    spilling out, the ground in front trodden to bare mud"""
    rr = random.Random(P['seed']); W, D_, Hw, Hr = .8, .6, .45, .66
    wz = M.wood(pid + '_BoardProc', 'Z', crack=1.4); wx = M.wood(pid + '_BeamProc', 'X', crack=1.2); wy = M.wood(pid + '_RoofProc', 'Y', crack=1.4)
    parts_w = []; t = .022
    for face in ('front', 'back'):
        n = 8; w = W / n; yy = (-1 if face == 'front' else 1) * (D_ / 2 - t / 2)
        for i in range(n):
            xc = -W / 2 + w * (i + .5); top = Hw + (Hr - Hw) * max(0, 1 - abs(xc) / (W / 2)) - .01
            if face == 'front' and abs(xc) < .15:                        # doorway: boards stop above the arch
                h0 = .3 + .05 * math.sqrt(max(0, 1 - (xc / .15) ** 2))
                parts_w.append(K.hewn_box(f'{pid}_{face}{i}', (xc, yy, (h0 + top) / 2), (w - .006, t, top - h0), wz, wob=.5))
                continue
            parts_w.append(K.hewn_box(f'{pid}_{face}{i}', (xc, yy, top / 2 + .02), (w - .006, t, top - .02), wz, wob=.5))
    for face in ('left', 'right'):
        n = 4; xx = (-1 if face == 'left' else 1) * (W / 2 - t / 2)
        for i in range(n):                                                # side walls: horizontal boards
            parts_w.append(K.hewn_box(f'{pid}_{face}{i}', (xx, 0, .04 + (Hw - .04) / n * (i + .5)), (t, D_ - .01, (Hw - .04) / n - .006), wy, wob=.5))
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts_w.append(K.hewn_box(f'{pid}_P{sx}{sy}', (sx * (W / 2 - .03), sy * (D_ / 2 - .03), Hw / 2), (.04, .04, Hw), wz, wob=.6))
    parts_w.append(K.hewn_box(f'{pid}_Ridge', (0, 0, Hr), (.05, D_ + .16, .05), wy, wob=.6))
    ang = math.atan2(Hr - Hw, W / 2)
    for sx in (-1, 1):                                                    # roof boards running down the slope
        for i in range(6):
            yy = -(D_ + .16) / 2 + (D_ + .16) / 6 * (i + .5); ln = math.hypot(W / 2 + .1, Hr - Hw + .06)
            c = Vector((sx * (W / 4 + .04), yy, (Hr + Hw) / 2 + .03))
            parts_w.append(K.hewn_box(f'{pid}_R{sx}{i}', c, (ln, (D_ + .16) / 6 - .008, .02), wx, rot=(0, sx * ang, 0), wob=.5))
    parts_w.append(K.hewn_box(f'{pid}_Floor', (0, 0, .03), (W - .05, D_ - .05, .03), wx, wob=.3))
    for o in parts_w: fix(o); tv(o, rr.random())
    sm = M.straw_mat(pid + '_StrawProc'); bm = bmesh.new(); tvs = []
    for i in range(420):
        out = i % 5 == 0
        c = Vector((rr.uniform(-.33, .33), rr.uniform(-.25, .25) if not out else rr.uniform(-.42, -.22), .05 if not out else .006))
        if out: c.x *= .45
        a = rr.uniform(0, 6.283); ln = rr.uniform(.08, .2); dv = Vector((math.cos(a), math.sin(a), rr.uniform(-.05, .2) if not out else 0))
        n0 = len(bm.verts)
        M.tube(bm, [c, c + dv * ln * .5 + Vector((0, 0, rr.uniform(0, .03))), c + dv * ln], .0022, rr, seg=3, wob=.0)
        tvs += [rr.random()] * (len(bm.verts) - n0)
    straw = mesh_of(bm, pid + '_Straw', sm); M.set_attr(straw, 'tv', tvs)
    md = M.mud_skirt(pid + '_Mud', .0, .45, rr, mud(pid, wetness=.3), ztop=.012, dents=3, rx=1.3, ry=.9); md.location = (0, -.42, 0); fix(md); tv(md, .5)
    col = [M_box(pid, 'Body', (0, 0, Hr / 2), (W, D_, Hr))]
    parts = [bake(parts_w, pid, 'Wood', 1024, 9000, d, P), bake([straw], pid, 'Straw', 512, 10000, d, P), bake([md], pid, 'Mud', 512, 2000, d, P)]
    return parts, col, {'size_m': [W, D_, Hr], 'door_m': [.3, .35], 'front': '-Y (doorway)'}, []


# ======================= QM11 carrying pole, buckets, broom, dustpan, sickle =======================
def bucket(bm_w, bm_h, rr, cx, R=.16, H=.33):
    """staved bucket: staves (lathe with stave grooves), two bamboo hoops, two long staves as ears + crossbar"""
    M.lathe(bm_w, [(R * .9, .0), (R * .92, .01), (R, H), (R - .012, H), (R * .9 - .012, .03), (0, .03)], 42, 'Z',
            lambda a, h, r: r * (1 - .012 * max(0, math.cos(a * 14)) ** 40), c=(cx, 0, 0))
    for hz in (.06, H - .07):
        rh = R * .9 + (R * .1) * hz / H + .005
        M.tube(bm_h, [Vector((cx + rh * math.cos(k / 40 * 6.283), rh * math.sin(k / 40 * 6.283), hz)) for k in range(41)], .007, rr, seg=6, wob=0, cap=False)
    for s in (-1, 1):                                                     # ears
        M.tube(bm_w, [Vector((cx, s * (R - .004), H - .05)), Vector((cx, s * (R - .004), H + .17))], .02, rr, seg=4, wob=0)
    M.tube(bm_w, [Vector((cx, -R - .01, H + .14)), Vector((cx, R + .01, H + .14))], .013, rr, seg=8, wob=.02)


def pole_set(pid, P, d):
    """three-view option2: flat split-bamboo carrying pole with rope-and-hook ends, two staved buckets with bamboo hoops and
    bail ears; at rest the pole lies across both bails, ropes slack. The pole's middle is shoulder-polished."""
    rr = random.Random(P['seed']); Lp = 1.6; R, H = .16, .33; bx = .62
    bmat = M.bamboo_mat(pid + '_PoleProc', moss=.05, grey=.4, axis='X')
    N, L, B = M.bsdf(bmat); x, y, z = ocomp(N, L)
    polish(bmat, K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ABSOLUTE', x), .15, .35)), 1.2, (1.25, 1.12, .9))
    zp = H + .14 + .013 + .012
    bm = bmesh.new()
    pts = [Vector((-Lp / 2 + Lp * i / 40, 0, zp + .02 * math.sin(math.pi * i / 40))) for i in range(41)]
    M.strip(bm, pts, [Vector((0, 0, 1))] * 41, .07, .024)
    pole = mesh_of(bm, pid + '_Pole', bmat); M.set_attr(pole, 'tv', [.5] * len(pole.data.vertices)); M.set_attr(pole, 'nd', [0] * len(pole.data.vertices))
    wb = M.wood(pid + '_BucketProc', 'Z', crack=1.0)
    N, L, B = M.bsdf(wb); x, y, z = ocomp(N, L)
    wet(wb, K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, z, .05, .16)), .5, .3)
    bmw = bmesh.new(); bmh = bmesh.new()
    for s in (-1, 1): bucket(bmw, bmh, rr, s * bx, R, H)
    bk = mesh_of(bmw, pid + '_Buckets', wb); tv(bk, .5)
    hoop = mesh_of(bmh, pid + '_Hoops', M.bamboo_mat(pid + '_HoopProc', moss=0, grey=.5)); M.set_attr(hoop, 'tv', [.4] * len(hoop.data.vertices)); M.set_attr(hoop, 'nd', [0] * len(hoop.data.vertices))
    bmr = bmesh.new(); ir = M.iron_mat(pid + '_IronProc')
    for s in (-1, 1):
        e = Vector((s * (Lp / 2 - .05), 0, zp + .01)); hk = Vector((s * bx, 0, H + .14 + .03))
        M.coil(bmr, e, Vector((1, 0, 0)), .03, -.02, .02, 3, rr, .005)
        M.tube(bmr, [e + Vector((0, -.03, -.01)), (e + hk) / 2 + Vector((0, -.04, -.05)), hk + Vector((0, -.015, .02))], .006, rr, seg=6, wob=.05)
    ropes = mesh_of(bmr, pid + '_Ropes', rope_mat(pid)); tv(ropes, .5)
    bmi = bmesh.new()
    for s in (-1, 1):
        hk = Vector((s * bx, 0, H + .14))
        M.tube(bmi, [hk + Vector((0, -.015, .035)), hk + Vector((0, -.02, .0)), hk + Vector((0, 0, -.02)), hk + Vector((0, .02, .0)), hk + Vector((0, .015, .02))], .004, rr, seg=6, wob=0)
    hooks = mesh_of(bmi, pid + '_Hooks', ir); tv(hooks, .5)
    col = [M_box(pid, 'BucketL', (-bx, 0, H / 2), (2 * R, 2 * R, H)), M_box(pid, 'BucketR', (bx, 0, H / 2), (2 * R, 2 * R, H))]
    parts = [bake([bk], pid, 'Wood', 1024, 7000, d, P), bake([pole, hoop], pid, 'Bamboo', 512, 2500, d, P),
             bake([ropes], pid, 'Rope', 256, 2500, d, P), bake([hooks], pid, 'Iron', 64, 300, d, P)]
    return parts, col, {'pole_length_m': Lp, 'bucket_m': [2 * R, H], 'bucket_spacing_m': 2 * bx}, [Q.socket('Socket_Shoulder', (0, 0, zp + .04))]


def broom(pid, P, d):
    """three-view option2: bamboo-twig broom, a culm handle, the twig head bound in three places and fanned out, the tip worn
    short and slanted on the side it sweeps with; leans on a wall at +Y"""
    rr = random.Random(P['seed']); ang = math.radians(72); Lh = 1.25
    up = Vector((0, math.cos(ang), math.sin(ang))); side = Vector((1, 0, 0)); nrm = up.cross(side)
    hm = M.bamboo_mat(pid + '_HandleProc', moss=.0, grey=.5)
    N, L, B = M.bsdf(hm); x, y, z = ocomp(N, L)
    polish(hm, band(N, L, z, .95, 1.15, .1), 1.0, (1.2, 1.1, .95))
    tm = M.straw_mat(pid + '_TwigProc', (.1, .075, .04), (.3, .22, .11))
    head0 = up * .03; Lt = .5
    handle = M.bamboo_obj(pid + '_Handle', hm, [(head0 + up * .2, head0 + up * (Lt + Lh - .1), .016, .014, None, .5)], rr, .28, 10)
    bm = bmesh.new(); tvs = []
    for i in range(260):
        u = rr.uniform(-1, 1); vv = rr.uniform(-1, 1) * .35
        root = head0 + up * (Lt - .02) + side * u * .02 + nrm * vv * .02
        wear = .08 * (u + 1) / 2 + rr.uniform(0, .04)
        tip = head0 + up * wear + side * u * (.17 + .05 * abs(u)) + nrm * vv * .05
        n0 = len(bm.verts)
        M.tube(bm, [root, root.lerp(tip, .5) + side * u * .01, tip], .0025, rr, seg=3, wob=0)
        tvs += [rr.random()] * (len(bm.verts) - n0)
    twigs = mesh_of(bm, pid + '_Twigs', tm); M.set_attr(twigs, 'tv', tvs)
    bmb = bmesh.new()
    for tt in (.32, .4, .47):
        c = head0 + up * tt; rad = .03 + .045 * (.47 - tt) / .15
        M.coil(bmb, c, up, rad, -.012, .012, 3, rr, .004)
    binds = mesh_of(bmb, pid + '_Binding', rope_mat(pid)); tv(binds, .5)
    col = [M_box(pid, 'Broom', up * ((Lt + Lh) / 2), (.3, .06, Lt + Lh), rot=(-(math.pi / 2 - ang), 0, 0))]
    parts = [bake([handle], pid, 'Handle', 256, 1200, d, P, 66), bake([twigs], pid, 'Twigs', 512, 9000, d, P), bake([binds], pid, 'Binding', 128, 1500, d, P)]
    top = up * (Lt + Lh - .1)
    return parts, col, {'length_m': round(Lt + Lh - .07, 2), 'lean_deg': 72, 'top_contact': [0, round(top.y + .02, 3), round(top.z, 3)]}, [Q.socket('Socket_WallTop', (0, top.y + .02, top.z))]


def dustpan(pid, P, d):
    """three-view option2: woven bamboo dustpan - flat floor rising to a high curved back, low sides, open front lip;
    the rim bound with a split-bamboo hoop"""
    rr = random.Random(P['seed']); W, Dp, Hb = .42, .36, .2
    mat = M.weave_mat(pid + '_WeaveProc', scale=110, plane='XY', grey=.7, moss=.05)
    N, L, B = M.bsdf(mat); x, y, z = ocomp(N, L)
    lay(mat, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, y, -Dp / 2 + .03, -Dp / 2 + .12)), .6), (.07, .055, .035))
    bm = bmesh.new(); nu, nv = 24, 20; g = []
    for j in range(nv + 1):
        v = j / nv; row = []
        for i in range(nu + 1):
            u = i / nu * 2 - 1
            yv = -Dp / 2 + Dp * min(1, v * 1.15)
            zb = Hb * max(0, (v - .7) / .3) ** 1.6
            zs = (.03 + .07 * v) * abs(u) ** 6
            wv = W / 2 * (1 - .12 * v)
            row.append(bm.verts.new((u * wv, yv - .03 * max(0, (v - .85) / .15), zb + zs + .004)))
        g.append(row)
    for j in range(nv):
        for i in range(nu): bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
    edge = [Vector(r[0].co) for r in g] + [Vector(v.co) for v in g[-1]] + [Vector(r[-1].co) for r in g[::-1]]
    sh = mesh_of(bm, pid + '_Shell', mat)
    md = sh.modifiers.new('so', 'SOLIDIFY'); md.thickness = .006; Q.sel(sh); bpy.ops.object.modifier_apply(modifier='so')
    bmr = bmesh.new(); M.tube(bmr, edge, .008, rr, seg=6, wob=.02, cap=True)
    hoop = mesh_of(bmr, pid + '_Rim', M.bamboo_mat(pid + '_RimProc', moss=0, grey=.6))
    M.set_attr(hoop, 'tv', [.5] * len(hoop.data.vertices)); M.set_attr(hoop, 'nd', [0] * len(hoop.data.vertices)); tv(sh, .5)
    col = [M_box(pid, 'Pan', (0, 0, Hb / 2), (W, Dp, Hb))]
    parts = [bake([sh], pid, 'Weave', 512, 3000, d, P), bake([hoop], pid, 'Rim', 128, 800, d, P)]
    return parts, col, {'size_m': [W, Dp, Hb], 'front': '-Y (open lip)'}, []


def sickle(pid, P, d):
    """three-view option2: hand sickle - wooden handle polished by the grip, a curved iron blade with a rusty back and a
    bright honed edge; lies on the ground (or hang it by Socket_Hang)"""
    rr = random.Random(P['seed'])
    hm = M.wood(pid + '_HandleProc', 'X', cols=((.07, .045, .025), (.17, .11, .06), (.27, .18, .1)), crack=.4, grey=.1)
    polish(hm, 1.0, .8, (1.15, 1.05, .9))
    bm = bmesh.new()
    M.tube(bm, [Vector((-.31 + .3 * i / 10, 0, .018)) for i in range(11)], [.017, .018, .019, .019, .019, .018, .018, .017, .017, .016, .015], rr, seg=12, wob=.02)
    handle = mesh_of(bm, pid + '_Handle', hm); tv(handle, .5)
    bl = bpy.data.materials.new(pid + '_BladeProc'); N, L, B = K.nodes(bl); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'ed'
    rust = K.mask(N, L, K.nz(N, L, 14, 6, .65, None, ob), .4, .6)
    c = K.mix(N, L, rust, (.05, .045, .04), (.2, .085, .03)); c = K.mix(N, L, at.outputs['Fac'], c, (.5, .5, .48))
    L.new(c, B.inputs['Base Color']); B.inputs['Metallic'].default_value = .85
    L.new(K.mth(N, L, 'SUBTRACT', K.mth(N, L, 'ADD', .45, K.mth(N, L, 'MULTIPLY', rust, .4)), K.mth(N, L, 'MULTIPLY', at.outputs['Fac'], .3)), B.inputs['Roughness'])
    bm = bmesh.new(); n = 30; top = []; bot = []; eds = []
    for i in range(n + 1):                                                # blade: arc from the ferrule, width tapering to the point
        t = i / n; a = math.pi * .95 * t
        c = Vector((.13 * math.sin(a), .13 - .13 * math.cos(a), .018))
        w = .035 * (1 - t) ** .6 + .002; inn = Vector((math.sin(a), -math.cos(a), 0)) * -1
        for (p, lst, e) in ((c, top, 0.), (c + inn * w, bot, 1.)):
            th = .002 if e == 0 else .0005
            lst.append((bm.verts.new(p + Vector((0, 0, th))), bm.verts.new(p - Vector((0, 0, th)))))
            eds += [e, e]
    for i in range(n):
        bm.faces.new((top[i][0], top[i + 1][0], bot[i + 1][0], bot[i][0]))
        bm.faces.new((top[i][1], bot[i][1], bot[i + 1][1], top[i + 1][1]))
        bm.faces.new((top[i][0], top[i][1], top[i + 1][1], top[i + 1][0]))
        bm.faces.new((bot[i][0], bot[i + 1][0], bot[i + 1][1], bot[i][1]))
    bm.faces.new((top[0][0], bot[0][0], bot[0][1], top[0][1]))
    blade = mesh_of(bm, pid + '_Blade', bl); M.set_attr(blade, 'ed', eds); tv(blade, .5)
    bm = bmesh.new(); M.tube(bm, [Vector((-.015, 0, .018)), Vector((.012, 0, .018))], .02, rr, seg=12, wob=0)
    fer = mesh_of(bm, pid + '_Ferrule', M.iron_mat(pid + '_FerruleProc')); tv(fer, .5)
    col = [M_box(pid, 'Sickle', (-.05, .06, .02), (.46, .2, .04))]
    parts = [bake([handle], pid, 'Handle', 256, 1200, d, P), bake([blade, fer], pid, 'Blade', 256, 1200, d, P)]
    return parts, col, {'length_m': .45, 'lies': 'flat on the ground'}, [Q.socket('Socket_Hang', (-.3, 0, .018))]


PIECES.update({
    'QM09_Pipe_A': (pipe, dict(zh='竹筒引水 剖半竹管 A（2 m，直、新一點）', seed=901)),
    'QM09_Pipe_B': (pipe, dict(zh='竹筒引水 剖半竹管 B（2 m，中間微垂、邊上裂、苔多）', seed=907, old=True, sag=.025)),
    'QM09_Support_Y': (support, dict(zh='竹筒引水 Y 字竹架 A（竹柱頂上綁兩根短竹成 Y、下面地濕）', seed=911, kind='Y')),
    'QM09_Support_X': (support, dict(zh='竹筒引水 Y 字竹架 B（兩根竹子交叉綁、下面地濕）', seed=917, kind='X')),
    'QM09_Basin': (basin, dict(zh='竹筒引水 接水的石盆（內壁青苔、水、四周濕地）', seed=921)),
    'QM10_HenCover_New': (hen_cover, dict(zh='竹雞罩 新的（粗竹篾半球、頂上提把）', seed=1001)),
    'QM10_HenCover_Old': (hen_cover, dict(zh='竹雞罩 舊的（灰、苔，側面破一個洞）', seed=1009, old=True)),
    'QM10_Kennel': (kennel, dict(zh='狗窩（木板牆、木板頂、稻草墊、門口一塊沒草的泥）', seed=1021)),
    'QM11_PoleBuckets': (pole_set, dict(zh='挑水扁擔＋兩隻木水桶（扁擔中間磨亮、兩端掛鉤、桶有竹箍）', seed=1101)),
    'QM11_Broom': (broom, dict(zh='竹掃把（枝條散開、尾端磨短，靠牆）', seed=1111)),
    'QM11_Dustpan': (dustpan, dict(zh='竹畚箕（竹編、前緣髒）', seed=1121)),
    'QM11_Sickle': (sickle, dict(zh='鐮刀（木柄握亮、刀背鏽、刃口磨亮）', seed=1131)),
})


# ======================= QM06 eaves drip drain =======================
DW, SW, BED = .18, .12, .015                                            # inner width, edge-stone width, cobble-bed top (below ground)


def path_pts(kind, step=.04):
    """centre line of the drain in XY: list of (point, unit tangent). straight 2 m along X; corner = 0.9 m + r .35 arc + 0.9 m;
    outlet = 1.2 m ending at +X"""
    out = []
    def seg(a, b):
        a, b = Vector(a), Vector(b); n = max(2, int((b - a).length / step)); t = (b - a).normalized()
        return [(a.lerp(b, i / n), t) for i in range(n)]
    if kind == 'straight': out = seg((-1, 0, 0), (1, 0, 0)) + [(Vector((1, 0, 0)), Vector((1, 0, 0)))]
    elif kind == 'outlet': out = seg((-.6, 0, 0), (.6, 0, 0)) + [(Vector((.6, 0, 0)), Vector((1, 0, 0)))]
    else:
        r = .35; out = seg((0, -.9, 0), (0, -r, 0)); c = Vector((r, -r, 0)); n = 14
        for i in range(n):
            a = math.pi - math.pi / 2 * i / n
            out.append((c + Vector((r * math.cos(a), r * math.sin(a), 0)), Vector((math.sin(a), -math.cos(a), 0))))
        out += seg((r, 0, 0), (.9, 0, 0)) + [(Vector((.9, 0, 0)), Vector((1, 0, 0)))]
    return out


def ribbon(bm, pts, cols, rr, nz=.006, sd=0.):
    """surface along the path; cols = [(offset across, z), ...] left to right"""
    rows = []
    for p, t in pts:
        nrm = Vector((-t.y, t.x, 0)); row = []
        for off, z in cols:
            q = p + nrm * off
            row.append(bm.verts.new((q.x, q.y, z + nz * noise.noise(Vector((q.x * 7 + sd, q.y * 7, sd))))))
        rows.append(row)
    for i in range(len(rows) - 1):
        for k in range(len(cols) - 1): bm.faces.new((rows[i][k], rows[i][k + 1], rows[i + 1][k + 1], rows[i + 1][k]))
    return rows


def drain(pid, P, d):
    """three-view QM06b option1: a narrow drain under the eaves drip line - rough granite stones laid lengthwise on edge along
    both sides (tops 2-4 cm above the ground), a bed of small rounded cobbles 7-8 cm down, a film of water, moss in the bed and
    joints, a strip of trodden soil on each side. outlet: the channel ends in a splash of pebbles and wet mud."""
    rr = random.Random(P['seed']); kind = P['kind']; pts = path_pts(kind)
    sm = M.granite(pid + '_StoneProc', moss=.9, reach=.1, lich=.4)
    N, L, B = M.bsdf(sm); x, y, z = ocomp(N, L)
    wet(sm, K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, z, .03, .075)), .6, .3)                 # lower stone and bed always damp
    lay(sm, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, z, BED - .01, BED + .03)), M.broken(N, L, 1.0, 7, .3)), (.04, .06, .015), rough=.5)   # slimy moss on the bed
    cum = [0.]
    for i in range(1, len(pts)): cum.append(cum[-1] + (pts[i][0] - pts[i - 1][0]).length)
    Ltot = cum[-1]

    def at(s):
        i = max(0, min(len(pts) - 2, next((k for k in range(len(cum) - 1) if cum[k + 1] >= s), len(cum) - 2)))
        f = (s - cum[i]) / max(cum[i + 1] - cum[i], 1e-6); p = pts[i][0].lerp(pts[i + 1][0], f); t = pts[i][1].lerp(pts[i + 1][1], f).normalized()
        return p, t
    stones = []
    for side in (-1, 1):                                                 # edge stones, lengthwise, on edge
        s = rr.uniform(0, .06)
        while s < Ltot - .05:
            ln = min(rr.uniform(.3, .42), Ltot - s); h = rr.uniform(.14, .17); w = rr.uniform(.1, .12)
            big = kind == 'outlet' and s + ln > Ltot - .25
            if big: ln, h, w = max(ln, .26), .22, .16
            p, t = at(s + ln / 2); nrm = Vector((-t.y, t.x, 0))
            b = K.rock(f'{pid}_E{len(stones)}', (ln, w, h), sm, seed=rr.randint(1, 999), round_=.15, cuts=10, crack=.3, sub=3)
            top = rr.uniform(.11, .135) + (.02 if big else 0)
            c = p + nrm * side * (DW / 2 + w / 2 - .01)
            b.location = (c.x, c.y, top - h / 2); b.rotation_euler = (rr.uniform(-.04, .04), rr.uniform(-.05, .05), math.atan2(t.y, t.x) + rr.uniform(-.06, .06))
            fix(b); tv(b, rr.random()); stones.append(b)
            s += ln + rr.uniform(-.01, .008)
    cob = []; s = .04                                                    # bed cobbles, two-ish across, packed
    while s < Ltot - .03:
        p, t = at(s); nrm = Vector((-t.y, t.x, 0))
        for off in ((-.045, .045) if rr.random() < .7 else (0,)):
            sz = rr.uniform(.07, .1)
            c_ = K.rock(f'{pid}_C{len(cob)}', (sz, sz * rr.uniform(.75, .95), .05), sm, seed=rr.randint(1, 999), round_=.85, cuts=4, crack=0, sub=2)
            q = p + nrm * (off + rr.uniform(-.01, .01)); c_.location = (q.x, q.y, BED - .02); c_.rotation_euler.z = rr.uniform(0, 3.14)
            fix(c_); tv(c_, rr.random()); cob.append(c_)
        s += rr.uniform(.075, .095)
    md = mud(pid, wetness=.75)
    bm = bmesh.new(); hw = DW / 2 + .015; o2 = DW / 2 + SW + .16
    prof = [(hw, BED - .02), (hw + .003, .03), (DW / 2 + .04, .035), (DW / 2 + SW * .5, .04), (DW / 2 + SW + .02, .03), (o2 - .05, .012), (o2, -.008)]
    ribbon(bm, pts, prof[::-1], rr, .004, 2.)                            # right bank, outer -> inner (normals up)
    ribbon(bm, pts, [(-o, z_) for o, z_ in prof], rr, .004, 1.)          # left bank, inner -> outer
    ribbon(bm, pts, [(hw, BED - .02), (-hw, BED - .02)], rr, .003, 3.)  # soil under the cobbles
    soil = mesh_of(bm, pid + '_Soil', md)
    for poly in soil.data.polygons: poly.use_smooth = True
    tv(soil, .5)
    wm = M.water_mat(pid + '_WaterProc', (.04, .05, .04))
    bm = bmesh.new(); ribbon(bm, pts, [(.06, BED - .006), (-.06, BED - .006)], rr, .0, 0.)
    parts_w = [mesh_of(bm, pid + '_Water', wm)]
    extra = []
    if kind == 'outlet':                                                 # splash: trickle over the lip, pebbles, wet mud fan
        bmw = bmesh.new(); ex = .6
        for k in range(3):
            yy = rr.uniform(-.03, .03)
            M.tube(bmw, [Vector((ex - .01, yy, BED + .002)), Vector((ex + .06, yy * 1.4, BED - .005)), Vector((ex + .16, yy * 2, .004))], [.004, .006, .003], rr, seg=6, wob=.1)
        parts_w.append(mesh_of(bmw, pid + '_Trickle', wm))
        fan = M.mud_skirt(pid + '_Fan', .0, .42, rr, mud(pid, 'FanProc', wetness=1.0), ztop=.008, dents=2, rx=1.2, ry=.9)
        fan.location = (ex + .3, 0, 0); fix(fan); tv(fan, .5); extra.append(fan)
        for k in range(16):
            sz = rr.uniform(.03, .07); a = rr.uniform(-1.1, 1.1); r_ = rr.uniform(.08, .4)
            pb = K.rock(f'{pid}_P{k}', (sz, sz * .8, sz * .55), sm, seed=rr.randint(1, 999), round_=.9, cuts=3, crack=0, sub=2)
            pb.location = (ex + .05 + r_ * math.cos(a), r_ * math.sin(a) * .8, sz * .12); pb.rotation_euler.z = rr.uniform(0, 3); fix(pb); tv(pb, rr.random()); cob.append(pb)
    for o in parts_w: tv(o, .5)
    col = [Q.collision(stones, pid, faces=40)[0]]
    parts = [bake(stones + cob, pid, 'Stone', 2048, 11000, d, P), bake([soil] + extra, pid, 'Soil', 1024, 4000, d, P), bake(parts_w, pid, 'Water', 128, 800, d, P)]
    p0, t0 = pts[0]; p1, t1 = pts[-1]
    return parts, col, {'kind': kind, 'length_m': round(Ltot, 2), 'inner_width_m': DW, 'bed_z_m': BED, 'edge_top_z_m': [.11, .135],
                        'note': 'sits on the ground (soil banks slope down to z=0 about 37 cm out from the centre line); ends join end to end (Socket_In -> Socket_Out)'}, \
        [Q.socket('Socket_In', (p0.x, p0.y, BED)), Q.socket('Socket_Out', (p1.x, p1.y, BED))]


# ======================= QM08 wheelbarrow (雞公車) =======================
WR = .4                                                                  # wheel radius (tyre)


def annulus(bm, c, r0, r1, w, rr, nz=.0, n=72):
    """open ring with a rectangular section in the XZ plane (axis Y) round c: inner r0, outer r1, width w"""
    sec = [(r0, -w / 2), (r1, -w / 2), (r1, w / 2), (r0, w / 2)]; rings = []
    for k in range(n):
        a = k / n * 6.283; j = 1 + nz * noise.noise(Vector((math.cos(a) * 4, math.sin(a) * 4, 0)))
        rings.append([bm.verts.new(c + Vector((r * j * math.cos(a), y_, r * j * math.sin(a)))) for r, y_ in sec])
    for k in range(n):
        A, B_ = rings[k], rings[(k + 1) % n]
        for i in range(4): bm.faces.new((A[i], A[(i + 1) % 4], B_[(i + 1) % 4], B_[i]))


def wheel(bm_w, bm_i, rr):
    """spoked wheel in the XZ plane (axis Y) centred at (0,0,WR): felloe ring, 12 spokes, hub; iron tyre + hub bands + nails"""
    c = Vector((0, 0, WR)); n = 64
    def ring(r, y, rad, bm, seg=8):
        M.tube(bm, [c + Vector((r * math.cos(k / n * 6.283), y, r * math.sin(k / n * 6.283))) for k in range(n + 1)], rad, rr, seg=seg, wob=.02, cap=False)
    annulus(bm_w, c, WR - .085, WR - .015, .065, rr)                      # felloe
    annulus(bm_i, c, WR - .016, WR, .058, rr, .002)                     # iron tyre
    for k in range(12):
        a = k / 12 * 6.283 + .1; dv = Vector((math.cos(a), 0, math.sin(a)))
        M.tube(bm_w, [c + dv * .06, c + dv * (WR - .08)], [.016, .012], rr, seg=8, wob=.03)
    M.lathe(bm_w, [(.0, -.1), (.05, -.1), (.07, -.06), (.075, 0), (.07, .06), (.05, .1), (0, .1)], 24, 'Y', None, c=(0, 0, WR))   # hub
    for yy in (-.075, .075): M.lathe(bm_i, [(.073, yy - .01), (.079, yy - .008), (.079, yy + .008), (.073, yy + .01)], 24, 'Y', None, c=(0, 0, WR))
    M.tube(bm_i, [c + Vector((0, -.2, 0)), c + Vector((0, .2, 0))], .018, rr, seg=10, wob=0)   # axle


def sack(pid, k, rr, c, mat, rope):
    """a full grain sack (burlap) standing on the platform: rounded body, gathered neck tied with rope"""
    w, dpt, h = .34, .26, .42
    s = K.rock(f'{pid}_Sack{k}', (w, dpt, h), mat, seed=rr.randint(1, 999), round_=1.0, cuts=2, crack=0, sub=4)
    for v in s.data.vertices:
        z = v.co.z / (h / 2)
        if z > .55: f = 1 - .75 * (z - .55) / .45; v.co.x *= f; v.co.y *= f
        if z < -.8: v.co.z = max(v.co.z, -h / 2 * .86)                   # flat bottom
        v.co += v.normal * .008 * noise.noise(Vector((v.co.x * 22, v.co.y * 22, v.co.z * 9 + k)))
    s.data.update(); s.location = Vector(c) + Vector((0, 0, h / 2 * .86)); s.rotation_euler.z = rr.uniform(-.2, .2); fix(s); tv(s, rr.random())
    bm = bmesh.new(); top = Vector(c) + Vector((0, 0, h * .86 + .02))
    M.tube(bm, [top + Vector((0, 0, -.03)), top + Vector((.01, 0, .03)), top + Vector((.0, .01, .06))], [.035, .03, .045], rr, seg=10, wob=.3)   # gathered neck + frilled top
    neck = mesh_of(bm, f'{pid}_Neck{k}', mat); tv(neck, .5)
    bmr = bmesh.new(); M.coil(bmr, top + Vector((0, 0, -.01)), Vector((0, 0, 1)), .036, -.012, .012, 3, rr, .005)
    tie = mesh_of(bmr, f'{pid}_Tie{k}', rope); tv(tie, .5)
    return [s, neck], [tie]


def barrow(pid, P, d):
    """three-view QM08b option1: Sichuan-style single-wheel barrow (雞公車) - a big spoked wheel in the middle under a wooden
    arch frame, a flat deck on each side of the wheel, two long handles and two legs at the back. Wheel in front at +X,
    handles to -X. Iron tyre, black greasy hub, grip-polished handles, cracked deck boards. loaded: a sack on each deck."""
    rr = random.Random(P['seed']); load = P.get('load', False); zr = WR + .04
    wx = M.wood(pid + '_WoodXProc', 'X', crack=1.6); wy = M.wood(pid + '_WoodYProc', 'Y', crack=1.3); wz = M.wood(pid + '_WoodZProc', 'Z', crack=1.2)
    N, L, B = M.bsdf(wx); x, y, z = ocomp(N, L)
    polish(wx, K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, x, -1.12, -1.02)), 1.3, (1.25, 1.12, .9))       # grips
    whm = M.wood(pid + '_WheelProc', 'Z', crack=1.0)
    N, L, B = M.bsdf(whm); x, y, z = ocomp(N, L)
    lay(whm, K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, M.length2(N, L, x, z, 0, WR), .09, .16)), (.03, .025, .02), rough=.3)   # black grease round the hub
    M.mud_stain(whm, WR * 2, .6)                                         # mud thrown up the wheel
    ir = M.iron_mat(pid + '_IronProc', .7)
    bmw = bmesh.new(); bmi = bmesh.new(); wheel(bmw, bmi, rr)
    wh = mesh_of(bmw, pid + '_Wheel', whm); tv(wh, .5); iron = mesh_of(bmi, pid + '_Iron', ir); tv(iron, .5)
    W_ = []                                                              # frame (all hewn) - core v002: one pair of long side beams
    for s in (-1, 1):                                                    # that run back into the handles; a deck each side of the wheel
        W_.append(K.hewn_box(f'{pid}_Rail{s}', (-.02, s * .12, zr), (.9, .055, .065), wx, wob=.5))                     # inner rails by the wheel
        for xx in (-.38, -.05, .3):
            W_.append(K.hewn_box(f'{pid}_X{s}{xx}', (xx, s * .23, zr - .04), (.05, .24, .045), wy, wob=.5))            # deck bearers
        for k in range(3):                                               # deck boards
            yy = s * (.165 + .07 * k)
            W_.append(K.hewn_box(f'{pid}_Deck{s}{k}', (-.04 + rr.uniform(-.02, .02), yy, zr + .035), (.82 + rr.uniform(-.04, .02), .064, .022), wx, rot=(rr.uniform(-.02, .02), 0, rr.uniform(-.01, .01)), wob=.6))
        for xx in (-.33, .33):                                           # arch frame over the wheel: uprights
            W_.append(K.hewn_box(f'{pid}_Up{s}{xx}', (xx, s * .085, zr + .27), (.045, .045, .54), wz, rot=(0, -.08 * (1 if xx > 0 else -1), 0), wob=.5))
        W_.append(K.hewn_box(f'{pid}_Top{s}', (0, s * .085, zr + .53), (.86, .05, .055), wx, wob=.5))                   # top rail
    for xx in (-.3, 0, .3):                                              # slats across the top of the arch
        W_.append(K.hewn_box(f'{pid}_Slat{xx}', (xx, 0, zr + .575), (.06, .26, .03), wy, wob=.5))
    for xx in (-.42, .4):
        W_.append(K.hewn_box(f'{pid}_Cross{xx}', (xx, 0, zr - .02), (.05, .7, .05), wy, wob=.5))                       # cross members under the deck
    bm = bmesh.new()                                                     # side beams: along the outer deck edge, then back and up into the grips
    for s in (-1, 1):
        M.tube(bm, [Vector((.45, s * .36, zr + .01)), Vector((-.45, s * .36, zr + .01)), Vector((-.8, s * .3, zr + .12)), Vector((-1.12, s * .25, zr + .24)), Vector((-1.2, s * .245, zr + .26))], [.034, .034, .03, .026, .025], rr, seg=10, wob=.04)
    hand = mesh_of(bm, pid + '_Handles', wx); tv(hand, .5); W_.append(hand)
    bm = bmesh.new()                                                     # legs under the back of the deck, from the side beams
    for s in (-1, 1):
        M.tube(bm, [Vector((-.42, s * .36, zr)), Vector((-.47, s * .38, .02)), Vector((-.48, s * .385, 0))], [.03, .028, .03], rr, seg=8, wob=.05)
    legs = mesh_of(bm, pid + '_Legs', wz); tv(legs, .5); W_.append(legs)
    for o in W_: fix(o); tv(o, rr.random())
    extra = []; ropes = []
    if load:
        bmat = M.burlap_mat(pid + '_BurlapProc'); rope = rope_mat(pid)
        for k, s in enumerate((-1, 1)):
            a, b = sack(pid, k, rr, (rr.uniform(-.1, .05), s * .25, zr + .05), bmat, rope); extra += a; ropes += b
        bmr = bmesh.new()                                                # a rope from each sack to the arch frame
        for s in (-1, 1):
            M.tube(bmr, [Vector((.0, s * .3, zr + .38)), Vector((.0, s * .2, zr + .5)), Vector((.0, s * .1, zr + .54))], .007, rr, seg=6, wob=.05)
        ro = mesh_of(bmr, pid + '_Lash', rope); tv(ro, .5); ropes.append(ro)
    col = [M_box(pid, 'Wheel', (0, 0, WR), (2 * WR, .2, 2 * WR)), M_box(pid, 'Deck', (-.02, 0, zr + .02), (.9, .76, .1)),
           M_box(pid, 'Handles', (-.85, 0, zr + .12), (.75, .62, .16))]
    parts = [bake(W_, pid, 'Wood', 2048, 11000, d, P), bake([wh], pid, 'Wheel', 1024, 5000, d, P), bake([iron], pid, 'Iron', 512, 2500, d, P)]
    if load: parts += [bake(extra, pid, 'Sack', 1024, 4000, d, P), bake(ropes, pid, 'Rope', 256, 1500, d, P)]
    return parts, col, {'length_m': 1.6, 'wheel_diameter_m': 2 * WR, 'deck_height_m': round(zr + .05, 2), 'front': '+X (wheel)', 'loaded': load},\
        [Q.socket('Socket_GripL', (-1.15, -.25, zr + .25)), Q.socket('Socket_GripR', (-1.15, .25, zr + .25))]


PIECES.update({
    'QM06_Drain_Straight': (drain, dict(zh='滴水溝 直段（2 m，兩側立石、溝底卵石、青苔、水）', seed=601, kind='straight')),
    'QM06_Drain_Corner': (drain, dict(zh='滴水溝 轉角（L 形圓轉角）', seed=611, kind='corner')),
    'QM06_Drain_Outlet': (drain, dict(zh='滴水溝 出水口（尾端出水、卵石和濕泥）', seed=621, kind='outlet')),
    'QM08_Barrow_Empty': (barrow, dict(zh='獨輪車（雞公車）空車', seed=801)),
    'QM08_Barrow_Loaded': (barrow, dict(zh='獨輪車（雞公車）載兩袋麻袋', seed=809, load=True)),
})


M.run(PIECES, ONLY, FORCE, OUT, 'A1_QingxiVillage_Yard')
print('QM BAMBOO BUILD DONE')

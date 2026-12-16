# QM01-QM05 yard stone pieces (A, Johnnnny0823) - docs/execution/2026-12-15/A-150h-john.md batch 1.
#   QM01 tethering posts, QM02 whetstones, QM03 stone table + drum stools, QM04 door-pier stones, QM05 stone roller mill.
#   All stone = QS01 warm granite (qs_common.qs01_stone) + orange lichen; every stain placed by position (core method).
#   blender -b --factory-startup -P build_qm_stone.py -- <kit> <qs01 common> <qm common> <out> [ID ...] [--force] [--cfg=json]
import bpy, bmesh, sys, os, math, json, random
from mathutils import Vector, noise
AV = sys.argv[sys.argv.index('--') + 1:]
KIT, COM, QMC, OUT = AV[:4]; ONLY = [a for a in AV[4:] if not a.startswith('--')]; FORCE = '--force' in AV
CFG = json.loads(next((a[6:] for a in AV if a.startswith('--cfg=')), '{}'))
for p in (KIT, COM, QMC): sys.path.insert(0, p)
import ct_mats as K, qs_common as Q, look_v2 as V
import qm_common as M
from qm_common import band, ocomp, lay, polish, wet, fix, tv, setmat, mesh_of


def bake(objs, pid, nm, tex, tgt, d, P, angle=60): return M.bake_group(objs, pid, nm, tex, tgt, d, P['seed'], angle)


def mud(pid, nm='MudProc', wetness=.45): return V.mud(f'{pid}_{nm}', wet=wetness, tint=(.85, .78, .7))


# ======================= QM01 tethering posts =======================
def post_hole(pid, P, d):
    """three-view option2: rough-dressed post, hole front-to-back near the top with a rubbed countersunk bowl round it,
    a rope loop through the hole with a knot, mud up the lower fifth"""
    rr = random.Random(P['seed']); H, B, W = .9, .2, .25; hz = .77
    sm = M.granite(pid + '_StoneProc', moss=.45, reach=.06, lich=.7)
    N, L, Bs = M.bsdf(sm); x, y, z = ocomp(N, L)
    r = M.length2(N, L, x, z, 0, hz)                                     # distance from the hole axis (hole runs along Y)
    ring = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, r, .06, .09)), M.broken(N, L, 1, 18, .25))
    top = K.mask(N, L, z, hz - .01, hz + .03)                            # the rope pulls up: the upper rim is rubbed most
    polish(sm, K.mth(N, L, 'MULTIPLY', ring, K.mth(N, L, 'ADD', .5, K.mth(N, L, 'MULTIPLY', top, .5))), CFG.get('pol1', 1.2), (1.3, 1.22, 1.08))
    lay(sm, K.mth(N, L, 'MULTIPLY', band(N, L, r, .0, .034, .006), .6), (.55, .5, .44), 'MULTIPLY')   # dirt inside the hole
    M.mud_stain(sm, .2, .95)
    s = K.cut_stone(pid + '_Post', (W, W, H + B), sm, seed=rr.randint(1, 999), chip=P.get('chip', 1.1), res=.012)
    for v in s.data.vertices:                                            # slight taper; countersunk bowl round the hole on both faces
        zz = v.co.z + (H + B) / 2 - B
        k = 1 - .06 * (zz + B) / (H + B); v.co.x *= k; v.co.y *= k
        dd = math.hypot(v.co.x, zz - hz)
        if abs(abs(v.co.y) - W * k / 2) < .004 and dd < .085: v.co.y -= math.copysign(.022 * (1 - dd / .085) ** 1.3, v.co.y)
    s.data.update()
    s.location = (0, 0, (H + B) / 2 - B); s.rotation_euler.z = rr.uniform(-.06, .06); fix(s)
    c = M.cyl(.04, .5, (0, 0, hz), (math.pi / 2, 0, 0), 28); M.boolean(s, c)
    tv(s, rr.random()); setmat(s, sm)
    # rope: stopper knot behind, through the hole, a knotted loop hanging on the front face
    bm = bmesh.new(); fy = -W / 2 - .02
    kn = Vector((0, fy - .012, hz - .11))
    M.tube(bm, [Vector((0, W / 2 + .03, hz - .005)), Vector((0, .0, hz - .012)), Vector((0, fy + .01, hz - .02)), Vector((.012, fy - .006, hz - .06)), kn], .013, rr, seg=8, wob=.05)
    loop = [kn, Vector((-.03, fy - .004, hz - .2)), Vector((-.034, fy, hz - .31)), Vector((0, fy - .004, hz - .37)), Vector((.034, fy, hz - .31)), Vector((.03, fy - .004, hz - .2)), kn]
    pts = []
    for i in range(len(loop) - 1):
        for k in range(5): pts.append(loop[i].lerp(loop[i + 1], k / 5))
    pts.append(kn); M.tube(bm, pts, .012, rr, seg=8, wob=.06)
    for kc in (kn, Vector((0, W / 2 + .035, hz - .005))):                 # knots: a few short turns
        for t in range(3):
            a = t * 2.1
            M.tube(bm, [kc + Vector((.022 * math.cos(a + u * .9), .014 * math.sin(a + u * .9) - .004, -.012 + .012 * t + .004 * u)) for u in range(6)], .011, rr, seg=7)
    rope = mesh_of(bm, pid + '_Rope', M.rope_mat(pid + '_RopeProc')); tv(rope, .5)
    md = M.mud_skirt(pid + '_Mud', .14, .55, rr, mud(pid), dents=12); tv(md, .5)
    col = Q.collision([s], pid, faces=60)
    parts = [bake([s], pid, 'Stone', 1024, 5000, d, P), bake([rope], pid, 'Rope', 256, 1200, d, P), bake([md], pid, 'Mud', 512, 2500, d, P)]
    return parts, col, {'height_m': H, 'section_m': [W, W], 'buried_m': B, 'rope_hole': {'z_m': hz, 'diameter_m': .08, 'axis': 'Y'}}, [Q.socket('Socket_Rope', (0, -W / 2, hz))]


def post_natural(pid, P, d):
    rr = random.Random(P['seed']); H, B = .92, .2; gz = .7
    sm = M.granite(pid + '_StoneProc', moss=.7, reach=.1, lich=1.0)
    N, L, Bs = M.bsdf(sm); x, y, z = ocomp(N, L)
    polish(sm, M.broken(N, L, band(N, L, z, gz - .045, gz + .045, .025), 14, .2), CFG.get('pol1', 1.0))   # rope rubs the waist groove
    M.mud_stain(sm, .18, .9)
    s = K.rock(pid + '_Post', (.32, .26, H + B), sm, seed=rr.randint(1, 999), round_=.3, cuts=8, crack=.6, sub=6)
    for v in s.data.vertices:                                            # bottom flat-ish, waist groove worn by the rope
        zz = v.co.z + (H + B) / 2 - B
        k = 1 - .14 * math.exp(-((zz - gz) / .04) ** 2); v.co.x *= k; v.co.y *= k
    s.location = (0, 0, (H + B) / 2 - B); s.rotation_euler = (rr.uniform(-.05, .05), .07, rr.uniform(0, 6)); fix(s); tv(s, rr.random())
    # rope: tied round the groove, knot on the front, a short hanging end
    rad = []
    for k in range(40):
        a = k / 40 * 6.283; best = 0
        for v in s.data.vertices:
            if abs(v.co.z - gz) < .02:
                if abs((math.atan2(v.co.y, v.co.x) - a + 3.1416) % 6.283 - 3.1416) < .1: best = max(best, Vector((v.co.x, v.co.y)).length)
        rad.append(best)
    rad = [r or max(rad) for r in rad]
    bm = bmesh.new(); pts = []
    for k in range(41):
        a = k / 40 * 6.283 - math.pi / 2; r_ = rad[k % 40] + .006
        pts.append(Vector((r_ * math.cos(a), r_ * math.sin(a), gz + .012 * math.sin(a * 3))))
    M.tube(bm, pts, .011, rr, seg=7, wob=.05)
    for off in (.0, .04):                                                # two loops of the knot
        c0 = pts[0] + Vector((0, -.02, -.01 + off * .3))
        M.tube(bm, [c0 + Vector((.025 * math.cos(t / 8 * 6.283), -.012 - .012 * math.sin(t / 8 * 6.283), .022 * math.sin(t / 8 * 6.283))) for t in range(9)], .012, rr, seg=7)
    end = [pts[0] + Vector((.01 * k, -.03 - .012 * k, -.04 - .05 * k)) for k in range(8)]
    M.tube(bm, end, [.011] * 7 + [.008], rr, seg=7, wob=.08)
    rope = mesh_of(bm, pid + '_Rope', M.rope_mat(pid + '_RopeProc')); tv(rope, .5)
    md = M.mud_skirt(pid + '_Mud', .16, .6, rr, mud(pid), dents=14); tv(md, .5)
    col = Q.collision([s], pid, faces=60)
    parts = [bake([s], pid, 'Stone', 1024, 5000, d, P), bake([rope], pid, 'Rope', 256, 900, d, P), bake([md], pid, 'Mud', 512, 2500, d, P)]
    return parts, col, {'height_m': H, 'buried_m': B, 'rope_groove_z_m': gz}, [Q.socket('Socket_Rope', (0, -rad[30], gz))]


# ======================= QM02 whetstones =======================
def whetstone(name, mat, rr, L_, W_, T_, dish, slot=0.):
    """dressed whetstone; top worn hollow along its length (dish m deep), optional narrow sickle slot"""
    s = M.dressed_block(name, (L_, W_, T_), mat, seed=rr.randint(1, 999), bevel=.006, chip=.5, vs=.005)
    for v in s.data.vertices:
        if v.normal.z > .5:
            u = v.co.x / (L_ / 2); w = v.co.y / (W_ / 2)
            v.co.z -= dish * max(0, 1 - u * u) ** .8 * max(0, 1 - (w * .85) ** 4)
            if slot and abs(v.co.y - W_ * .3) < .012 and abs(u) < .8: v.co.z -= slot * (1 - (abs(v.co.y - W_ * .3) / .012) ** 2) * (1 - u * u)
    s.data.update(); return s


def whet_mat(pid, L_, T_, z0):
    m = M.granite(pid + '_WhetProc', moss=0, lich=0, warm=(1.05, 1.0, .92))
    N, L, B = M.bsdf(m); x, y, z = ocomp(N, L)
    top = K.mask(N, L, z, z0 + T_ - .03, z0 + T_ - .012)
    mid = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ABSOLUTE', x), L_ * .3, L_ * .5))
    f = K.mth(N, L, 'MULTIPLY', top, mid)
    wet(m, K.mth(N, L, 'MULTIPLY', f, .9), .55, .12)                    # wet, smooth hollow (slurry dark)
    lay(m, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MULTIPLY', f, K.mask(N, L, K.nz(N, L, 1, 3, .5, (2, 60, 2)), .5, .62)), .5), (.3, .28, .25))  # grey slurry streaks along the stroke
    return m


def whet_bench(pid, P, d):
    """three-view option3: thick-topped low bench, whetstone on a two-batten cradle on the left, hooped wooden water basin
    on the right of the same top; wet stains round both and drips down the front edge"""
    rr = random.Random(P['seed']); BL, BH, BW, TT = .6, .42, .28, .065
    wm = M.wood(pid + '_WoodProc', 'X'); wl = M.wood(pid + '_LegProc', 'Z'); wy = M.wood(pid + '_StrProc', 'Y')
    wsx, bsx = -.13, .155
    for m_ in (wm, wl, wy):
        N, L, B = M.bsdf(m_); x, y, z = ocomp(N, L)
        near = K.mth(N, L, 'MAXIMUM', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, M.length2(N, L, x, y, wsx, 0), .13, .24)),
                     K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, M.length2(N, L, x, y, bsx, 0), .15, .24)))
        st = K.mth(N, L, 'MULTIPLY', M.broken(N, L, near, 5, .2), K.mask(N, L, z, BH - .03, BH - .012))       # wet top round stone and basin
        drip = K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 1, 3, .5, (22, 22, 1.2)), .5, .6), K.mask(N, L, z, BH - .2, BH - .02))
        drip = K.mth(N, L, 'MULTIPLY', drip, K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, y, -BW / 2 + .02, -BW / 2 + .05)))   # runs down the front edge
        foot = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, z, .06, .16))                                                     # damp leg feet
        wet(m_, K.mth(N, L, 'MAXIMUM', K.mth(N, L, 'MAXIMUM', st, drip), K.mth(N, L, 'MULTIPLY', foot, .6)), .3, .2)
    parts_w = []
    top = K.hewn_box(pid + '_Top', (0, 0, BH - TT / 2), (BL, BW, TT), wm, wob=.7); parts_w.append(top)
    for sx in (-1, 1):
        for sy in (-1, 1):                                               # splayed legs
            lg = K.hewn_box(pid + f'_Leg{sx}{sy}', (sx * (BL / 2 - .08) + sx * .015, sy * (BW / 2 - .05) + sy * .01, (BH - TT) / 2), (.05, .05, BH - TT + .02), wl, rot=(sy * .1, -sx * .08, 0), wob=.8)
            parts_w.append(lg)
        parts_w.append(K.hewn_box(pid + f'_Str{sx}', (sx * (BL / 2 - .075), 0, .13), (.035, BW - .02, .035), wy, wob=.6))
    parts_w.append(K.hewn_box(pid + '_StrL', (0, -(BW / 2 - .05), .22), (BL - .12, .035, .035), wm, wob=.6))   # long stretcher
    for k, xx in enumerate((wsx - .11, wsx + .11)):                      # cradle battens under the whetstone
        parts_w.append(K.hewn_box(pid + f'_Bat{k}', (xx, 0, BH + .015), (.035, .15, .03), wy, wob=.5))
    for o in parts_w: fix(o); tv(o, rr.random())
    wsm = whet_mat(pid, .4, .08, BH + .03)                              # core v002: bigger stone, deeper hollow
    ws = whetstone(pid + '_Whet', wsm, rr, .4, .13, .08, .024); ws.location = (wsx, 0, BH + .03 + .04); ws.rotation_euler.z = .05; fix(ws); tv(ws, .4)
    bmm = M.wood(pid + '_BasinProc', 'Z', crack=.8)
    bm = bmesh.new(); bz = BH
    M.lathe(bm, [(.1, .0), (.105, .004), (.122, .165), (.11, .165), (.095, .02), (0.0, .02)], 40, 'Z', lambda a, h, r: r * (1 + .012 * math.cos(a * 16)), c=(bsx, 0, bz))
    basin = mesh_of(bm, pid + '_Basin', bmm)
    bm = bmesh.new()
    for hz_ in (.035, .13):
        rh = .105 + .017 * hz_ / .165 + .004
        M.tube(bm, [Vector((bsx + rh * math.cos(k / 36 * 6.283), rh * math.sin(k / 36 * 6.283), bz + hz_)) for k in range(37)], .006, rr, seg=6, wob=0, cap=False)
    hoops = mesh_of(bm, pid + '_Hoops', M.wood(pid + '_HoopProc', 'X', cols=((.08, .06, .03), (.2, .155, .08), (.3, .24, .13)), crack=.3, grey=.1))
    bm = bmesh.new(); M.lathe(bm, [(0, .125), (.114, .125)], 40, 'Z', c=(bsx, 0, bz)); water = mesh_of(bm, pid + '_Water', M.water_mat(pid + '_WaterProc'))
    for o in (basin, hoops, water): tv(o, .5)
    md = M.mud_skirt(pid + '_Ground', .0, .6, rr, mud(pid, wetness=1.0), ztop=.014, dents=4, rx=1.2, ry=.8); tv(md, .5)   # dark wet earth under the bench
    col = [M_box(pid, 'Bench', (0, 0, BH / 2), (BL, BW + .04, BH)), M_box(pid, 'Top', (0, 0, BH + .08), (BL - .05, BW - .04, .16))]
    parts = [bake(parts_w + [basin, hoops], pid, 'Wood', 1024, 6000, d, P), bake([ws], pid, 'Whet', 512, 1500, d, P),
             bake([water], pid, 'Water', 128, 80, d, P), bake([md], pid, 'Ground', 512, 2000, d, P)]
    return parts, col, {'bench_m': [BL, BW, BH], 'whetstone_m': [.4, .13, .08], 'basin_diameter_m': .25}, []


def M_box(pid, nm, c, s):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); b = bpy.context.object; b.scale = s; Q.apply_all(b)
    bpy.ops.object.transform_apply(location=True); b.name = f'{pid}_Collision_{nm}'; b.data.materials.clear(); return b


def whet_well(pid, P, d):
    """a loose rough slab by the well: split sides, the top worn into a long hollow plus a narrow sickle slot"""
    rr = random.Random(P['seed']); L_, W_, T_ = .62, .36, .3              # core v002: bigger slab, sits higher out of the mud
    m = whet_mat(pid, L_, T_, -.07); M.mud_stain(m, .05, .7)
    s = K.rock(pid + '_Whet', (L_, W_, T_), m, seed=rr.randint(1, 999), round_=.25, cuts=9, crack=.3, sub=6)
    s.data.update()
    for v in s.data.vertices:                                            # flatten the top, then wear the hollow and the slot into it
        if v.co.z > T_ * .25:
            v.co.z = T_ * .25 + (v.co.z - T_ * .25) * .55
    s.data.update()
    for v in s.data.vertices:
        if v.normal.z > .55:
            u = v.co.x / (L_ * .4); w = (v.co.y + .02) / (W_ * .28)
            v.co.z -= .04 * max(0, 1 - u * u) ** .7 * max(0, 1 - w * w) ** .6
            w2 = (v.co.y - W_ * .3) / .014
            if abs(u) < .85: v.co.z -= .01 * max(0, 1 - w2 * w2) * (1 - u * u)
    s.data.update(); s.location = (0, 0, T_ * .25 - .02); s.rotation_euler = (.03, -.04, .15); fix(s); tv(s, .55)
    md = M.mud_skirt(pid + '_Ground', .1, .7, rr, mud(pid, wetness=1.0), ztop=.016, dents=5, rx=1.25, ry=.9); tv(md, .5)
    col = Q.collision([s], pid, faces=40)
    parts = [bake([s], pid, 'Stone', 1024, 3500, d, P), bake([md], pid, 'Ground', 512, 2000, d, P)]
    return parts, col, {'stone_m': [L_, W_, round(T_ * .6, 2)], 'buried_m': .05, 'note': 'main hollow + narrow sickle slot on the top'}, []


# ======================= QM03 stone table + drum stools =======================
def table(pid, P, d):
    rr = random.Random(P['seed']); R, H, TT = .4, .75, .12
    sm = M.granite(pid + '_StoneProc', moss=.12, reach=.03, lich=.35)
    N, L, B = M.bsdf(sm); x, y, z = ocomp(N, L)
    topf = K.mask(N, L, z, H - .02, H - .005)
    rr_ = M.length2(N, L, x, y)
    elbow = K.mth(N, L, 'MULTIPLY', topf, M.broken(N, L, band(N, L, rr_, .2, .41, .05), 3, .2))     # elbows / forearms polish the outer ring
    polish(sm, elbow, CFG.get('pol3', 1.0))
    rings = None
    for (cx, cy, cr) in P['cups']:                                       # tea-bowl ring stains
        f = band(N, L, M.length2(N, L, x, y, cx, cy), cr - .006, cr + .003, .003)
        f = K.mth(N, L, 'MULTIPLY', f, K.mask(N, L, K.nz(N, L, 30, 3, .5), .3, .5))
        rings = f if rings is None else K.mth(N, L, 'MAXIMUM', rings, f)
    lay(sm, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MULTIPLY', rings, topf), .95), (.07, .04, .02), rough=.35)
    M.mud_stain(sm, .1, .8)
    bm = bmesh.new(); sd = rr.uniform(0, 50)

    def chip(a, h, r):                                                   # top slab: uneven dressed edge, a few chips on the rim
        n = noise.noise(Vector((math.cos(a) * 3 + sd, math.sin(a) * 3, h * 4)))
        c = max(0, noise.noise(Vector((math.cos(a) * 6, math.sin(a) * 6 + sd, 0))) - .35) * .06 if r > R - .03 and abs(h - (H - TT / 2)) > .03 else 0
        return r * (1 + .008 * n) - c
    M.lathe(bm, [(R - .03, H - TT), (R, H - TT + .025), (R, H - .02), (R - .012, H - .002), (R - .02, H), (0, H)], 96, 'Z', chip)
    topo = mesh_of(bm, pid + '_Top', sm)
    bm = bmesh.new()
    M.lathe(bm, [(.27, -.08), (.28, .0), (.27, .05), (.24, .11), (.23, .4), (.23, .58), (.24, H - TT + .01)], 56, 'Z',   # option1: stout drum, flared foot
            lambda a, h, r: r * (1 + .01 * noise.noise(Vector((math.cos(a) * 3, math.sin(a) * 3, h * 5 + sd)))))
    ped = mesh_of(bm, pid + '_Pedestal', sm)
    for o in (topo, ped):
        M.remesh(o, .012); M.displace(o, .004, 9, P['seed']); tv(o, rr.random())
    md = M.mud_skirt(pid + '_Soil', .25, .7, rr, mud(pid, wetness=.2), ztop=.04, dents=6); tv(md, .5)
    col = [M_box(pid, 'Top', (0, 0, H - TT / 2), (2 * R * .92, 2 * R * .92, TT)), M_box(pid, 'Pedestal', (0, 0, (H - TT) / 2), (.4, .4, H - TT))]
    parts = [bake([topo, ped], pid, 'Stone', 2048, 9000, d, P), bake([md], pid, 'Soil', 512, 2200, d, P)]
    return parts, col, {'diameter_m': 2 * R, 'height_m': H, 'top_thickness_m': TT, 'buried_m': .08}, []


def stool(pid, P, d):
    rr = random.Random(P['seed']); H = P.get('h', .45); r0 = P.get('r', .16); bul = P.get('bul', .045)
    sm = M.granite(pid + '_StoneProc', moss=P.get('moss', .3), reach=.06, lich=.6)
    N, L, B = M.bsdf(sm); x, y, z = ocomp(N, L)
    polish(sm, K.mth(N, L, 'MULTIPLY', K.mask(N, L, z, H - .025, H - .008), M.broken(N, L, 1, 4, .3)), .8)   # seat polished
    M.mud_stain(sm, .09, .85)
    if P.get('chipped'):
        fr = sm.node_tree.nodes.new('ShaderNodeAttribute'); fr.attribute_name = 'fr'; fr.attribute_type = 'GEOMETRY'
        lay(sm, K.mth(N, L, 'MULTIPLY', fr.outputs['Fac'], .9), (.36, .31, .25), rough=.85)    # fresh break is lighter, no lichen
    sd = rr.uniform(0, 50)
    prof = []
    for i in range(23):                                                  # drum: bulging belly, two shallow rim grooves
        t = i / 22; h = -.06 + (H + .06) * t
        r = r0 + bul * (.5 + .5 * math.sin(math.pi * max(0, min(1, (h + .02) / (H + .02)))))   # option1 barrel: ends stay wide
        for gz in (.07, H - .06):
            r -= .01 * math.exp(-((h - gz) / .009) ** 2)
        if h > H - .02: r -= .012 * (h - (H - .02)) / .02
        prof.append((r, h))
    prof.append((0, H))
    bm = bmesh.new()
    M.lathe(bm, prof, 96, 'Z', lambda a, h, r: r * (1 + .012 * noise.noise(Vector((math.cos(a) * 3 + sd, math.sin(a) * 3, h * 5)))
                                                      - .011 * abs(math.sin(a * 21 + 2 * noise.noise(Vector((a, h * 6, sd))))) ** 3))   # vertical point-chisel tooling (option1)
    s = mesh_of(bm, pid + '_Drum', sm); M.remesh(s, .007)
    if P.get('chipped'):                                                 # a corner broken off the top rim: flat fracture plane
        a = rr.uniform(-2.2, -.9); cpt = Vector((math.cos(a) * (r0 + .02), math.sin(a) * (r0 + .02), H - .07))
        nrm = Vector((math.cos(a), math.sin(a), .9)).normalized(); vals = []
        for v in s.data.vertices:
            k = (v.co - cpt).dot(nrm)
            if k > 0: v.co -= nrm * k
            vals.append(1.0 if k > -.004 else 0.)
        at = s.data.attributes.new('fr', 'FLOAT', 'POINT'); at.data.foreach_set('value', vals)
        s.data.update()
    M.displace(s, .003, 12, P['seed'])
    s.rotation_euler = (P.get('tilt', 0), 0, rr.uniform(0, 6)); fix(s); tv(s, rr.random())
    md = M.mud_skirt(pid + '_Soil', r0, r0 + .22, rr, mud(pid, wetness=.2), ztop=.03, dents=3); tv(md, .5)
    col = Q.collision([s], pid, faces=50)
    parts = [bake([s], pid, 'Stone', 1024, 3500, d, P), bake([md], pid, 'Soil', 256, 1200, d, P)]
    return parts, col, {'height_m': H, 'diameter_m': round(2 * (r0 + bul), 2), 'buried_m': .06, 'chipped': bool(P.get('chipped'))}, []


# ======================= QM04 door-pier stones =======================
def pier_mat(pid, H, front_y, mo=.4):
    m = M.granite(pid + '_StoneProc', moss=mo, reach=.12, lich=.5)
    N, L, B = M.bsdf(m); x, y, z = ocomp(N, L)
    seat = K.mth(N, L, 'MULTIPLY', K.mask(N, L, z, H * .55, H * .85), K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, y, front_y + .12, front_y + .25)))
    polish(m, M.broken(N, L, seat, 3, .25), CFG.get('pol4', 1.1))                # front half sat on by children
    M.mud_stain(m, .07, .7)
    return m


def pier_square(pid, P, d):
    """three-view option3: block on a plinth one step wider, rounded rubbed top edges, a rectangular door-pivot slot in the top
    on the door side; no carving, one incised line under the top"""
    rr = random.Random(P['seed']); Lx, Ly, H = .3, .45, .4; side = P['side']; hb = .085
    sm = pier_mat(pid, H, -Ly / 2)
    N, L, B = M.bsdf(sm); x, y, z = ocomp(N, L)
    sx, sy = side * .07, .07
    lay(sm, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MULTIPLY', band(N, L, x, sx - .04, sx + .04, .01), band(N, L, y, sy - .05, sy + .05, .01)),
                  K.mask(N, L, z, H - .06, H - .03)), (.3, .26, .22), 'MULTIPLY', rough=.45)              # dark greasy pivot slot
    base = M.dressed_block(pid + '_Base', (Lx + .04, Ly + .04, hb + .06), sm, seed=rr.randint(1, 999), bevel=.01, chip=.8); base.location = (0, 0, (hb + .06) / 2 - .06); fix(base)
    body = M.dressed_block(pid + '_Body', (Lx, Ly, H - hb + .01), sm, seed=rr.randint(1, 999), bevel=.008, chip=.5)
    hz = (H - hb + .01) / 2
    for v in body.data.vertices:                                         # rounded, rubbed top edges (seat), incised line 5 cm below
        e = min(Lx / 2 - abs(v.co.x), Ly / 2 - abs(v.co.y)); t = v.co.z - (hz - .05)
        if t > 0 and e < .05: v.co.z -= (t / .05) ** 1.0 * (1 - e / .05) ** 2 * .035
        if abs(v.co.z - (hz - .075)) < .005 and e < .006: v.co -= v.normal * .004
    body.data.update(); body.location = (0, 0, hb + hz - .005); fix(body)
    s = M.fix(Q.join([base, body], pid + '_Pier'))
    bpy.ops.mesh.primitive_cube_add(size=1, location=(sx, sy, H)); c = bpy.context.object; c.scale = (.075, .1, .1); M.boolean(s, c)   # pivot slot 7.5 x 10 x 5 cm
    tv(s, rr.random()); setmat(s, sm)
    col = [M_box(pid, 'Pier', (0, 0, H / 2), (Lx + .03, Ly + .03, H))]
    parts = [bake([s], pid, 'Stone', 1024, 5000, d, P)]
    return parts, col, {'size_m': [Lx, Ly, H], 'side': 'left of door (door at +X)' if side > 0 else 'right of door (door at -X)', 'pivot_slot': {'x': sx, 'y': sy, 'size_m': [.075, .1, .05]}}, [Q.socket('Socket_DoorPivot', (sx, sy, H - .05))]


def pier_drum(pid, P, d):
    """three-view QM04b option1: a stone drum standing on edge, its round face to the front (-Y), seated in a shallow notch
    on a block base with a moulded band; a raised ring on each face, a bead round each rim; door-pivot socket behind it"""
    rr = random.Random(P['seed']); Lx, Ly, hb = .4, .3, .22; side = P['side']; R = .18; W = .2; H = hb + 2 * R - .03
    yc = -.03; zc = hb + R - .03                                         # drum centre (sits 3 cm down into the notch)
    sm = pier_mat(pid, H, -Ly / 2, .3)
    N, L, B = M.bsdf(sm); x, y, z = ocomp(N, L)
    sx = side * .13; sy = Ly / 2 - .055
    lay(sm, K.mth(N, L, 'MULTIPLY', band(N, L, M.length2(N, L, x, y, sx, sy), 0, .035, .01), K.mask(N, L, z, hb - .06, hb - .03)), (.35, .3, .26), 'MULTIPLY', rough=.5)
    lay(sm, K.mth(N, L, 'MULTIPLY', band(N, L, z, hb - .075, hb - .06, .004), K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, z, hb + .01, hb + .02))), (.55, .5, .45), 'MULTIPLY')   # shadow line of the moulding
    base = M.dressed_block(pid + '_Base', (Lx, Ly, hb + .06), sm, seed=rr.randint(1, 999), bevel=.01, chip=.8); base.location = (0, 0, (hb + .06) / 2 - .06); fix(base)
    for v in base.data.vertices:                                         # moulded band: a step out 6-7 cm below the top, the top set back
        if v.co.z > hb - .06: v.co.x *= .965; v.co.y *= .955
        elif v.co.z > hb - .075: v.co.x *= .985; v.co.y *= .98
    base.data.update()
    sd = rr.uniform(0, 50); prof = []
    for i in range(13):                                                  # drum rim: bulging belly, a raised bead 2.5 cm in from each face
        t = i / 12; h = -W / 2 + W * t
        r = R * (.93 + .07 * math.sin(math.pi * t))
        for e in (-W / 2 + .025, W / 2 - .025): r += .011 * math.exp(-((h - e) / .007) ** 2)
        prof.append((r, h))
    def face(sg):                                                        # face: chamfer, raised ring, shallow dome
        f = [(R * .9, .0), (R * .87, .004), (R * .85, .02), (R * .79, .02), (R * .77, .006), (R * .6, .008), (R * .3, .014), (0, .016)]
        return [(r, sg * (W / 2 + dz)) for r, dz in f]
    prof = face(-1)[::-1] + prof + face(1)
    bm = bmesh.new()
    M.lathe(bm, prof, 72, 'Y', lambda a, h, r: r * (1 + .008 * noise.noise(Vector((math.cos(a) * 3 + sd, math.sin(a) * 3, h * 5)))), c=(0, yc, zc))
    dm = M.granite(pid + '_DrumProc', moss=.15, reach=.12, lich=.5)
    drum = mesh_of(bm, pid + '_Drum', dm)
    s = base
    c = M.cyl(.032, .08, (sx, sy, hb), n=24); M.boolean(s, c)
    nc = M.cyl(R + .004, W + .03, (0, yc, zc), rot=(math.pi / 2, 0, 0), n=64); M.boolean(s, nc)   # cradle notch hugging the drum
    M.displace(drum, .0015, 14, P['seed'])
    t0 = rr.random()
    tv(s, t0); setmat(s, sm); tv(drum, t0); setmat(drum, dm)
    col = [M_box(pid, 'Base', (0, 0, hb / 2), (Lx, Ly, hb)), M_box(pid, 'Drum', (0, yc, zc), (2 * R, W + .03, 2 * R))]
    parts = [bake([s], pid, 'Stone', 1024, 4500, d, P), bake([drum], pid, 'Drum', 1024, 5000, d, P, 30)]
    return parts, col, {'size_m': [Lx, Ly, round(H, 2)], 'drum_diameter_m': 2 * R, 'drum_face': '-Y (street side)', 'side': 'left of door (door at +X)' if side > 0 else 'right of door (door at -X)', 'pivot_socket': {'x': sx, 'y': sy}}, [Q.socket('Socket_DoorPivot', (sx, sy, hb - .04))]


# ======================= QM05 stone roller mill =======================
RW, RRAD, RD = .62, .4, .3                                            # roller runs at radius .62 on the bed, radius .4, width .3
TOPZ = .6


def mill(pid, P, d):
    rr = random.Random(P['seed']); R = 1.1; T = .24
    sm = M.granite(pid + '_StoneProc', moss=.25, reach=.12, lich=.7)
    N, L, B = M.bsdf(sm); x, y, z = ocomp(N, L)
    rad = M.length2(N, L, x, y); topf = K.mask(N, L, z, TOPZ - .02, TOPZ - .004)
    track = K.mth(N, L, 'MULTIPLY', topf, band(N, L, rad, RW - RD / 2 - .02, RW + RD / 2 + .02, .06))
    wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'RINGS'; wv.inputs['Scale'].default_value = 9; wv.inputs['Distortion'].default_value = 1.5; wv.inputs['Detail'].default_value = 3
    cxy = N.new('ShaderNodeCombineXYZ'); L.new(x, cxy.inputs[0]); L.new(y, cxy.inputs[1]); L.new(cxy.outputs[0], wv.inputs['Vector'])
    streak = K.mask(N, L, wv.outputs['Fac'], .45, .75)                     # concentric scuffs from the roller
    lay(sm, K.mth(N, L, 'MULTIPLY', track, .6), (.38, .34, .29))                                         # moss and lichen worn off: fresh pale stone
    lay(sm, K.mth(N, L, 'MULTIPLY', topf, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, track), .55)), (.72, .7, .66), 'MULTIPLY')   # weathered, darker off the track
    polish(sm, track, 1.0, (1.25, 1.18, 1.06))
    lay(sm, K.mth(N, L, 'MULTIPLY', track, K.mth(N, L, 'MULTIPLY', streak, .35)), (1.25, 1.2, 1.12), 'MULTIPLY', bump=(K.mth(N, L, 'MULTIPLY', streak, track), .5, .004))
    lay(sm, K.mth(N, L, 'MULTIPLY', topf, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 22, 3, .5), .64, .7), .6)), (.42, .33, .14))   # grain husk dust caught in pits
    M.mud_stain(sm, .12, .8)
    sd = rr.uniform(0, 50)
    chips = [(rr.uniform(0, 6.28), rr.uniform(.05, .12), rr.uniform(.04, .09)) for _ in range(P.get('nchip', 6))]

    def edge(a, h, r):
        rv = r * (1 + .006 * noise.noise(Vector((math.cos(a) * 4 + sd, math.sin(a) * 4, h * 6))))
        if r > R - .05 and h > TOPZ - T:
            for ca, cw, cd in chips:                                     # broken corners on the top rim
                da = abs((a - ca + math.pi) % 6.283 - math.pi) * R
                if da < cw: rv -= cd * (1 - (da / cw) ** 2) * max(0, (h - (TOPZ - T)) / T) ** .7
        return rv
    bm = bmesh.new()
    M.lathe(bm, [(R - .04, TOPZ - T), (R, TOPZ - T + .03), (R, TOPZ - .025), (R - .015, TOPZ - .004), (R - .03, TOPZ), (.1, TOPZ), (.1, TOPZ - .05), (0, TOPZ - .05)], 160, 'Z', edge)
    slab = mesh_of(bm, pid + '_Slab', sm); M.remesh(slab, .014)
    mw = slab.matrix_world.copy(); mi = mw.inverted(); ng = 0           # core v002: the roller's track worn into a real groove
    for v in slab.data.vertices:
        w = mw @ v.co; rv = math.hypot(w.x, w.y); q = (rv - RW) / (RD / 2 + .03)
        if w.z > TOPZ - .02 and abs(q) < 1: w.z -= .03 * (1 - q * q) ** 1.2; v.co = mi @ w; ng += 1
    slab.data.update(); print('MILL GROOVE VERTS', ng); M.displace(slab, .005, 7, P['seed']); tv(slab, .5)
    # base: a course of dressed blocks round a rubble core, set into the ground
    blocks = []; jm = Q.joint_mat(pid + '_JointProc', .7)          # option2: a ring of rough rubble stones under the slab, small chinks between
    a = 0.0; zt = TOPZ - T
    while a < 6.283 - .15:
        sz = rr.uniform(.26, .36); h = zt + .1 + rr.uniform(-.02, .04)
        b = K.rock(f'{pid}_B{len(blocks)}', (sz * .9, sz * 1.15, h), sm, seed=rr.randint(1, 999), round_=.35, cuts=8, crack=.4, sub=4)
        b.location = (.93 * math.cos(a), .93 * math.sin(a), h / 2 - .1); b.rotation_euler.z = a + rr.uniform(-.15, .15); fix(b); tv(b, rr.random()); blocks.append(b)
        ch = rr.uniform(.08, .13)                                        # chink stone in the joint, low down or high up
        c_ = K.rock(f'{pid}_C{len(blocks)}', (ch, ch * 1.2, ch * .8), sm, seed=rr.randint(1, 999), round_=.4, cuts=6, crack=0, sub=3)
        aa = a + sz * .5 / .93 + .02; c_.location = (.99 * math.cos(aa), .99 * math.sin(aa), rr.choice((.02, zt - .07))); fix(c_); tv(c_, rr.random()); blocks.append(c_)
        a += (sz * 1.15) / .93 * .92
    core = M.cyl(.86, TOPZ - T + .08, (0, 0, (TOPZ - T) / 2 - .04), n=40); core.name = pid + '_Core'; fix(core); setmat(core, jm); tv(core, .5)
    # wooden centre post (pivot) in a socket in the slab
    wm = M.wood(pid + '_PostProc', 'Z')
    bm = bmesh.new(); M.tube(bm, [Vector((0, 0, TOPZ - .05 + k * .09)) for k in range(7)], [.085] * 6 + [.075], rr, seg=12, wob=.04)
    postw = mesh_of(bm, pid + '_Post', wm); tv(postw, .4)
    md = M.mud_skirt(pid + '_Soil', 1.05, 1.6, rr, mud(pid, wetness=.15), ztop=.05, dents=12); tv(md, .5)
    col = [Q.collision([slab] + blocks, pid, faces=120)[0]]
    parts = [bake([slab] + blocks, pid, 'Stone', 2048, 14000, d, P), bake([core], pid, 'Joint', 512, 300, d, P),
             bake([postw], pid, 'Wood', 256, 400, d, P), bake([md], pid, 'Soil', 1024, 3000, d, P)]
    return parts, col, {'diameter_m': 2 * R, 'height_m': TOPZ, 'wear_ring_radius_m': [RW - RD / 2, RW + RD / 2], 'pivot_post_top_z_m': TOPZ + .49,
                        'pair': 'QM05_Roller sits on this bed; both share the origin (mill centre), the roller turns about Z'}, [Q.socket('Socket_Pivot', (0, 0, TOPZ))]


def roller(pid, P, d):
    rr = random.Random(P['seed'])
    sm = M.granite(pid + '_StoneProc', moss=.1, reach=.04, lich=.3)
    N, L, B = M.bsdf(sm); x, y, z = ocomp(N, L)
    rim = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, M.length2(N, L, y, z, 0, TOPZ + RRAD), RRAD - .03, RRAD - .01))
    polish(sm, K.mth(N, L, 'SUBTRACT', 1, rim), 1.0, (1.2, 1.14, 1.04))   # rolling face worn smooth
    sd = rr.uniform(0, 50)

    def face(a, h, r):                                                   # chisel grooves across the rolling face, chipped rims
        if r < RRAD - .005: return r * (1 + .01 * noise.noise(Vector((math.cos(a) * 3 + sd, math.sin(a) * 3, h * 5))))
        g = .007 * max(0, math.cos(a * 36)) ** 6
        c = max(0, noise.noise(Vector((math.cos(a) * 5, math.sin(a) * 5 + sd, h * 3))) - .3) * .05 * (abs(h) / (RD / 2)) ** 2
        return r - g - c
    prof = [(0, -RD / 2), (RRAD - .025, -RD / 2), (RRAD - .006, -RD / 2 + .01)] + [(RRAD, -RD / 2 + .02 + (RD - .04) * k / 10) for k in range(11)] + [(RRAD - .006, RD / 2 - .01), (RRAD - .025, RD / 2), (0, RD / 2)]
    bm = bmesh.new(); M.lathe(bm, prof, 120, 'X', face, c=(RW, 0, TOPZ + RRAD))
    wh = mesh_of(bm, pid + '_Wheel', sm); M.remesh(wh, .01); M.displace(wh, .003, 10, P['seed'])
    c = M.cyl(.05, RD + .1, (RW, 0, TOPZ + RRAD), (0, math.pi / 2, 0), 4); M.boolean(wh, c); tv(wh, .5); setmat(wh, sm)   # square axle hole
    # old cracked wooden frame: two side bars from a ring round the pivot post out past the wheel, cross bars, axle, push handle
    wx = M.wood(pid + '_FrameProc', 'X', crack=1.8); wyy = M.wood(pid + '_CrossProc', 'Y', crack=1.8)
    fz = TOPZ + RRAD; parts_w = []; ys = RRAD + .06; xi, xo = RW - RD / 2 - .07, RW + RD / 2 + .07
    for sy in (-1, 1):                                                   # long bars along the axle, in front of and behind the wheel
        parts_w.append(K.hewn_box(f'{pid}_Side{sy}', (RW, sy * ys, fz), (RD + .34, .07, .09), wx, wob=1.0))
    for xx in (xi, xo):                                                  # end bars holding the axle stubs
        parts_w.append(K.hewn_box(f'{pid}_End{xx:.2f}', (xx, 0, fz), (.07, 2 * ys + .14, .09), wyy, wob=1.0))
    parts_w.append(K.hewn_box(f'{pid}_Axle', (RW, 0, fz), (RD + .24, .065, .065), wx, wob=.5))
    parts_w.append(K.hewn_box(f'{pid}_Arm', ((xi + .1) / 2, 0, fz), (xi - .1, .075, .085), wx, wob=1.0))   # arm in to the pivot post
    bm = bmesh.new(); M.tube(bm, [Vector((.11 * math.cos(k / 24 * 6.283), .11 * math.sin(k / 24 * 6.283), fz)) for k in range(25)], .028, rr, seg=8, wob=.05, cap=False)
    collar = mesh_of(bm, pid + '_Collar', wx); parts_w.append(collar)                    # loop round the pivot post
    bm = bmesh.new(); M.tube(bm, [Vector((xo + .03 + .06 * k, 0, fz + .018 * k)) for k in range(14)], [.032] * 13 + [.028], rr, seg=10, wob=.05)
    parts_w.append(mesh_of(bm, pid + '_Handle', wx))                                      # push pole out from the outer end bar
    for o in parts_w: fix(o); tv(o, rr.random())
    for o in parts_w[:2]:                                                # splits along the old long bars (geometry, not only texture)
        for v in o.data.vertices:
            if v.co.z > fz + .03: v.co.z -= .008 * max(0, noise.noise(Vector((v.co.x * 5, v.co.y * 3 + sd, 0))) - .1)
        o.data.update()
    iron = bpy.data.materials.new(pid + '_IronProc'); Ni, Li, Bi = K.nodes(iron); Bi.inputs['Base Color'].default_value = (.05, .04, .035, 1); Bi.inputs['Roughness'].default_value = .6; Bi.inputs['Metallic'].default_value = .7
    bm = bmesh.new()
    for xx in (xi, xo):
        for sy in (-1, 1):
            M.tube(bm, [Vector((xx, sy * ys, fz - .06)), Vector((xx, sy * ys, fz + .06))], .012, rr, seg=6, wob=0)   # iron pins at the joints
    pins = mesh_of(bm, pid + '_Pins', iron); tv(pins, .5)
    col = [Q.collision([wh], pid, faces=80)[0]]
    parts = [bake([wh], pid, 'Stone', 1024, 6000, d, P), bake(parts_w, pid, 'Wood', 1024, 5000, d, P), bake([pins], pid, 'Iron', 64, 200, d, P)]
    return parts, col, {'wheel_diameter_m': 2 * RRAD, 'wheel_width_m': RD, 'run_radius_m': RW, 'frame_length_m': round(xo + .84 - .0, 2),
                        'pair': 'sits on QM05_Mill; origin = mill centre (the pivot post), rotate about Z to animate'}, [Q.socket('Socket_Push', (xo + .81, 0, fz + .23))]


PIECES = {
    'QM01_Post_Hole': (post_hole, dict(zh='拴牛石樁 方柱頂端穿孔（孔邊繩磨亮痕、樁腳踩爛的泥）', seed=101)),
    'QM01_Post_Natural': (post_natural, dict(zh='拴牛石樁 自然長石（腰身被繩子磨出一圈凹痕、綁著舊麻繩）', seed=113)),
    'QM02_Bench': (whet_bench, dict(zh='磨刀石台 擱在矮木凳上，旁邊一盆水（磨刀石中間磨凹、凳面濕水痕）', seed=201)),
    'QM02_Well': (whet_well, dict(zh='磨刀石 單獨一塊在井邊（大凹槽＋一道磨鐮刀的細槽、四周濕地）', seed=211)),
    'QM03_Table': (table, dict(zh='石桌 圓桌（桌面手肘磨亮、茶碗圈印、腳埋進土）', seed=301, cups=[(.18, -.12, .045), (-.05, .22, .04), (-.2, -.08, .042), (.1, .15, .038)])),
    'QM03_Stool_A': (stool, dict(zh='鼓凳 A（瘦高）', seed=311, h=.45, r=.15, bul=.045)),
    'QM03_Stool_B': (stool, dict(zh='鼓凳 B（矮胖）', seed=313, h=.42, r=.17, bul=.055, moss=.45)),
    'QM03_Stool_C': (stool, dict(zh='鼓凳 C（肚大、微微往後沉）', seed=317, h=.46, r=.14, bul=.07, tilt=.05, moss=.6)),
    'QM03_Stool_Chipped': (stool, dict(zh='鼓凳 缺一角（凳面邊上崩掉一塊、斷面淺色）', seed=331, h=.45, r=.155, bul=.05, chipped=True)),
    'QM04_Square_L': (pier_square, dict(zh='門墩石 方墩 左（門在 +X）', seed=401, side=1)),
    'QM04_Square_R': (pier_square, dict(zh='門墩石 方墩 右（門在 −X）', seed=409, side=-1)),
    'QM04_Drum_L': (pier_drum, dict(zh='門墩石 圓鼓形 左（門在 +X）', seed=421, side=1)),
    'QM04_Drum_R': (pier_drum, dict(zh='門墩石 圓鼓形 右（門在 −X）', seed=433, side=-1)),
    'QM05_Mill': (mill, dict(zh='石碾 碾盤（環形磨痕、邊緣崩角、中間木軸柱）', seed=501)),
    'QM05_Roller': (roller, dict(zh='石碾 碾輪＋木架（輪面鑿紋、木架舊而裂）', seed=509)),
}

M.run(PIECES, ONLY, FORCE, OUT, 'A1_QingxiVillage_Yard')
print('QM STONE BUILD DONE')

# A2 stone pieces (A, Johnnnny0823) - docs/execution/2026-12-21/A-96h-john.md: GD01 milestones (a new, b old leaning back,
#   c broken stump in the grass). QS01 warm granite; the incised frame is geometry (normal + height), never a decal.
#   blender -b --factory-startup -P build_gd_stone.py -- <kit> <qs01 common> <qm common> <out> [ID ...] [--force]
import bpy, bmesh, sys, os, math, json, random
from mathutils import Vector, noise
AV = sys.argv[sys.argv.index('--') + 1:]
KIT, COM, QMC, OUT = AV[:4]; ONLY = [a for a in AV[4:] if not a.startswith('--')]; FORCE = '--force' in AV
for p in (KIT, COM, QMC, os.path.dirname(os.path.abspath(__file__))): sys.path.insert(0, p)
import ct_mats as K, qs_common as Q, look_v2 as V
import qm_common as M
import a2_common as A2
from qm_common import band, ocomp, lay, wet, fix, tv, mesh_of, setmat
M.PKG = 'docs/execution/2026-12-21/A-96h-john.md'


def bake(objs, pid, nm, tex, tgt, d, P, angle=60): return M.bake_group(objs, pid, nm, tex, tgt, d, P['seed'], angle)
def mud(pid, nm='MudProc', wetness=.3): return V.mud(f'{pid}_{nm}', wet=wetness, tint=(.85, .78, .7))


def M_box(pid, nm, c, s, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c, rotation=rot); o = bpy.context.object; o.name = f'{pid}_Collision_{nm}'; o.scale = s; Q.apply_all(o); return o


def seg_dist(px, pz, a, b):
    ax, az = a; bx, bz = b; dx, dz = bx - ax, bz - az; L2 = dx * dx + dz * dz
    t = max(0, min(1, ((px - ax) * dx + (pz - az) * dz) / L2)) if L2 else 0
    return math.hypot(px - ax - t * dx, pz - az - t * dz)


# ======================= GD01 milestone =======================
def milestone(pid, P, d):
    """three-view GD01 option2: a dressed granite slab, top shoulders rounded, a sunk line frame on the front (-Y) with small
    square notches cut into its corners, no text. a: new; b: old, leaning back, moss on the top and the shady side;
    c: snapped, only the lower half left, the break rough and lighter, sunk into the grass."""
    rr = random.Random(P['seed']); kind = P['kind']
    W, T, H, B = .42, .2, 1.0, .22                                       # width, thickness, height above ground, buried
    old = kind in ('b', 'c')
    sm = M.granite(pid + '_StoneProc', moss=1.1 if old else .25, reach=.14 if old else .05, lich=1.0 if old else .3)
    N, L, Bs = M.bsdf(sm); x, y, z = ocomp(N, L)
    M.mud_stain(sm, .16 if old else .1, .85)
    if old: lay(sm, K.mth(N, L, 'MULTIPLY', K.mask(N, L, z, .55, .95), M.broken(N, L, 1.0, 5, .35)), (.05, .07, .02), rough=.8)   # moss creeping down from the top
    ga_ = sm.node_tree.nodes.new('ShaderNodeAttribute'); ga_.attribute_name = 'gr'; ga_.attribute_type = 'GEOMETRY'
    lay(sm, K.mth(N, L, 'MULTIPLY', ga_.outputs['Fac'], .75), (.45, .42, .38), 'MULTIPLY', rough=.9)   # r2: grime settled in the incised line
    if kind == 'c':
        at = sm.node_tree.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'fr'; at.attribute_type = 'GEOMETRY'
        lay(sm, K.mth(N, L, 'MULTIPLY', at.outputs['Fac'], .7), (.27, .24, .2), rough=.9)        # break: lighter, rougher, little moss
    s = M.dressed_block(pid + '_Stone', (W, T, H + B), sm, seed=rr.randint(1, 999), bevel=.012, chip=1.4 if old else .35, noise_amp=.003, vs=.005)
    zc = (H + B) / 2; r = .085; m = .045; zb = -zc + B + .1; zt = zc - .06   # local: block centred; frame from 10 cm above ground to 6 cm under the top
    fx0 = W / 2 - m; n_ = .022                                           # frame half width, corner notch size
    frame = [(-fx0 + n_, zt), (fx0 - n_, zt), (fx0 - n_, zt - n_), (fx0, zt - n_), (fx0, zb + n_), (fx0 - n_, zb + n_), (fx0 - n_, zb),
             (-fx0 + n_, zb), (-fx0 + n_, zb + n_), (-fx0, zb + n_), (-fx0, zt - n_), (-fx0 + n_, zt - n_), (-fx0 + n_, zt)]
    if kind == 'c': cut = lambda vx, vy: -zc + B + .5 + .06 * noise.noise(Vector((vx * 6 + P['seed'], vy * 6, 1))) + .1 * vx / W   # jagged, falls to -X
    vals = []; gvals = []
    for v in s.data.vertices:
        c = v.co
        for sx in (-1, 1):                                               # rounded shoulders
            cx, cz = sx * (W / 2 - r), zc - r
            if c.x * sx > abs(cx) and c.z > cz:
                dv = Vector((c.x - cx, c.z - cz));
                if dv.length > r: dv = dv.normalized() * r; c.x, c.z = cx + dv.x, cz + dv.y
        if c.y < -T / 2 + .004:                                          # incised frame on the front face
            dd = min(seg_dist(c.x, c.z, frame[i], frame[i + 1]) for i in range(len(frame) - 1))
            if dd < .011: c.y += .009 * (1 - (dd / .011) ** 2) ** .7; gv = max(0., 1 - dd / .013)   # r2: wider, deeper groove
            else: gv = 0.
        else: gv = 0.
        f_ = 0.
        if kind == 'c':
            h = cut(c.x, c.y)
            if c.z > h: c.z = h + .015 * noise.noise(Vector((c.x * 30, c.y * 30, 5))); f_ = 1.
            elif c.z > h - .012: f_ = .5
        vals.append(f_); gvals.append(gv)
    ga = s.data.attributes.new('gr', 'FLOAT', 'POINT'); ga.data.foreach_set('value', gvals)
    if kind == 'c':
        at_ = s.data.attributes.new('fr', 'FLOAT', 'POINT'); at_.data.foreach_set('value', vals)
    s.data.update()
    s.location = (0, 0, zc - B)
    if kind == 'b': s.rotation_euler = (-.27, .05, rr.uniform(-.1, .1)); s.location.z -= .03        # leans back ~9 deg, sinking at the front
    elif kind == 'c': s.location.z -= .06; s.rotation_euler = (.05, -.04, rr.uniform(-.2, .2))
    else: s.rotation_euler.z = rr.uniform(-.04, .04)
    fix(s); tv(s, rr.random())
    md = M.mud_skirt(pid + '_Soil', .18, .55 if kind != 'c' else .6, rr, mud(pid, wetness=.15), ztop=.035, dents=3, rx=1.1, ry=.85); tv(md, .5)
    hz = .55 if kind == 'c' else H
    col = [M_box(pid, 'Stone', (0, -.08 if kind == 'b' else 0, hz / 2), (W, T + (.16 if kind == 'b' else 0), hz))]
    parts = [bake([s], pid, 'Stone', 1024, 14000, d, P), bake([md], pid, 'Soil', 512, 1500, d, P)]
    return parts, col, {'size_m': [W, T, hz], 'buried_m': B, 'front': '-Y (frame face, to the road)', 'variant': {'a': 'new', 'b': 'old, leaning back', 'c': 'snapped stump'}[kind]}, []

# ======================= GD05 roadside drain =======================
DW5, BED5 = .4, .02                                                       # inner width, cobble-bed top


def path5(kind, step=.05):
    """centre line, starts at the origin heading +X so segments chain end to end. straight 3 m; curve 45 deg on r 2.5 (turns
    left, ends heading +45 deg); outlet 1.5 m, the field side beyond +X"""
    def seg(a, b):
        a, b = Vector(a), Vector(b); n = max(2, int((b - a).length / step)); t = (b - a).normalized()
        return [(a.lerp(b, i / n), t) for i in range(n + 1)]
    if kind == 'straight': return seg((0, 0, 0), (3, 0, 0))
    if kind == 'outlet': return seg((0, 0, 0), (1.5, 0, 0))
    R = 2.5; n = int(R * math.pi / 4 / step)
    return [(Vector((R * math.sin(a), R - R * math.cos(a), 0)), Vector((math.cos(a), math.sin(a), 0))) for a in [math.pi / 4 * i / n for i in range(n + 1)]]


def roadside_drain(pid, P, d):
    """three-view GD05 option1: a road drain walled with two courses of rough warm-granite blocks each side (tops ~10 cm above
    the road), a bed of rounded cobbles 20 cm down, a film of water, slimy moss in the bed and joints, a strip of trodden soil
    each side. straight has one top block fallen into the bed; outlet ends in flared wing stones, a sill and a wet mud fan
    with pebbles where it spills into the field."""
    rr = random.Random(P['seed']); kind = P['kind']; pts = path5(kind)
    sm = M.granite(pid + '_StoneProc', moss=1.0, reach=.12, lich=.5)
    N, L, B = M.bsdf(sm); x, y, z = ocomp(N, L)
    wet(sm, K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, z, -.08, .0)), .6, .3)
    lay(sm, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, z, BED5 - .01, BED5 + .05)), M.broken(N, L, 1.0, 7, .3)), (.04, .06, .015), rough=.5)
    cum = [0.]
    for i in range(1, len(pts)): cum.append(cum[-1] + (pts[i][0] - pts[i - 1][0]).length)
    Lt = cum[-1]

    def at(s_):
        i = max(0, min(len(pts) - 2, next((k for k in range(len(cum) - 1) if cum[k + 1] >= s_), len(cum) - 2)))
        f = (s_ - cum[i]) / max(cum[i + 1] - cum[i], 1e-6); return pts[i][0].lerp(pts[i + 1][0], f), pts[i][1].lerp(pts[i + 1][1], f).normalized()
    stones = []; cob = []; endw = Lt - (.35 if kind == 'outlet' else 0)
    pm = M.granite(pid + '_PebbleProc', moss=.3, reach=.05, lich=.2); M.wet(pm, 1.0, .55, .25)
    def put(nm, size, c, zc, yaw, tilt=(0, 0), rnd=.2, cuts=10, sub=3, block=False, mat=None):
        if block: b = M.dressed_block(f'{pid}_{nm}{len(stones) + len(cob)}', size, sm, seed=rr.randint(1, 9999), bevel=.015, chip=1.6, noise_amp=.004, vs=.018)
        else: b = K.rock(f'{pid}_{nm}{len(stones) + len(cob)}', size, mat or sm, seed=rr.randint(1, 9999), round_=rnd, cuts=cuts, crack=.4, sub=sub)
        b.location = (c.x, c.y, zc); b.rotation_euler = (tilt[0], tilt[1], yaw); fix(b); tv(b, rr.random()); return b
    for side in (-1, 1):
        for crs, (zb, h0) in enumerate(((-.07, .19), (.125, .2))):
            s_ = 0. if crs == 0 else rr.uniform(.1, .17)
            if crs == 1:                                                    # top course starts flush with the end
                ln = s_; p, t = at(ln / 2); nrm = Vector((-t.y, t.x, 0)); w = rr.uniform(.19, .22); h = h0 + rr.uniform(-.01, .02)
                stones.append(put('W', (ln - .01, w, h), p + nrm * side * (DW5 / 2 + w / 2), zb + h / 2, math.atan2(t.y, t.x), block=True))
            while s_ < endw - .02:
                ln = rr.uniform(.28, .38)
                if endw - s_ - ln < .14: ln = endw - s_
                w = rr.uniform(.19, .23); h = h0 + rr.uniform(-.012, .025)
                p, t = at(s_ + ln / 2); nrm = Vector((-t.y, t.x, 0)); yaw = math.atan2(t.y, t.x)
                c = p + nrm * side * (DW5 / 2 + w / 2 + rr.uniform(-.008, .008))
                if kind == 'straight' and crs == 1 and side == 1 and 1.6 < s_ < 2.0:      # fallen block: gap in the top course, block in the bed
                    q = p + nrm * .04; stones.append(put('F', (ln * .9, w, h), q, BED5 + w / 2 - .01, yaw + .35, (1.3, .1), block=True))
                else:
                    stones.append(put('W', (ln - .012, w, h), c, zb + h / 2, yaw + rr.uniform(-.03, .03), (rr.uniform(-.03, .03), rr.uniform(-.03, .03) - side * (.04 if crs else 0)), block=True))
                s_ += ln + .012
    s_ = .05                                                               # bed cobbles, 3-4 across
    while s_ < endw - .04:
        p, t = at(s_); nrm = Vector((-t.y, t.x, 0))
        offs = (-.14, -.047, .047, .14) if rr.random() < .6 else (-.12, 0, .12)
        for off in offs:
            sz = rr.uniform(.08, .12)
            q = p + nrm * (off + rr.uniform(-.012, .012))
            cob.append(put('C', (sz, sz * rr.uniform(.75, .95), .06), q, BED5 - .02, rr.uniform(0, 3.14), rnd=.85, cuts=4, sub=2))
        s_ += rr.uniform(.085, .105)
    md = mud(pid, wetness=.55)
    bm = bmesh.new(); hw = DW5 / 2 + .01; wo = DW5 / 2 + .22; o2 = wo + .28
    prof = [(wo - .03, .07), (wo + .04, .05), (wo + .14, .02), (o2, -.01)]
    M_ribbon(bm, pts, prof[::-1], rr, .005, 2.)
    M_ribbon(bm, pts, [(-o, z_) for o, z_ in prof], rr, .005, 1.)
    M_ribbon(bm, pts, [(hw, BED5 - .025), (-hw, BED5 - .025)], rr, .003, 3.)
    soil = mesh_of(bm, pid + '_Soil', md)
    for poly in soil.data.polygons: poly.use_smooth = True
    tv(soil, .5); extra = []
    wm = M.water_mat(pid + '_WaterProc', (.04, .05, .04))
    bm = bmesh.new(); M_ribbon(bm, [q for q in pts if cum[pts.index(q)] <= endw + .01] if kind == 'outlet' else pts, [(.13, BED5 - .008), (-.13, BED5 - .008)], rr, .0, 0.)
    parts_w = [mesh_of(bm, pid + '_Water', wm)]
    if kind == 'outlet':                                                   # sill, flared wing stones, trickle, mud fan, pebbles
        ex = endw
        stones.append(put('S', (.3, DW5 + .1, .12), Vector((ex + .12, 0, 0)), BED5 - .05, rr.uniform(-.04, .04), block=True))
        for side in (-1, 1):
            stones.append(put('G', (.42, .2, .42), Vector((ex + .14, side * (DW5 / 2 + .17), 0)), .02, side * .5, (0, 0), block=True))
        bmw = bmesh.new()
        for k in range(4):
            yy = rr.uniform(-.1, .1)
            M.tube(bmw, [Vector((ex + .24, yy, BED5 + .015)), Vector((ex + .34, yy * 1.3, BED5 - .005)), Vector((ex + .5, yy * 1.6, .006))], [.006, .009, .004], rr, seg=6, wob=.1)
        parts_w.append(mesh_of(bmw, pid + '_Trickle', wm))
        fan = M.mud_skirt(pid + '_Fan', .0, .6, rr, mud(pid, 'FanProc', wetness=1.0), ztop=.01, dents=3, rx=1.1, ry=1.2)
        fan.location = (ex + .7, 0, -.005); fix(fan); tv(fan, .5); extra.append(fan)
        for k in range(22):
            sz = rr.uniform(.04, .09); a = rr.uniform(-1.1, 1.1); r_ = rr.uniform(.1, .55)
            cob.append(put('P', (sz, sz * .8, sz * .55), Vector((ex + .35 + r_ * math.cos(a), r_ * math.sin(a) * .9, 0)), sz * .15, rr.uniform(0, 3), rnd=.9, cuts=3, sub=2, mat=pm))
    for o in parts_w: tv(o, .5)
    col = [Q.collision(stones, pid, faces=60)[0]]
    parts = [bake(stones + cob, pid, 'Stone', 2048, 30000, d, P), bake([soil] + extra, pid, 'Soil', 1024, 5000, d, P), bake(parts_w, pid, 'Water', 128, 900, d, P)]
    p1, t1 = pts[-1]
    return parts, col, {'kind': kind, 'length_m': round(Lt, 2), 'size_m': [round(Lt, 2), .8, .4], 'inner_width_m': DW5, 'bed_z_m': BED5, 'wall_top_z_m': .33, 'note': 'sits on the ground: bed at road level, walls 33 cm high; outlet spills onto a wet mud fan at ground level',
                        'connect': {'start': [0, 0, 0, 'heading +X'], 'end': [round(p1.x, 3), round(p1.y, 3), 0, f'heading {round(math.degrees(math.atan2(t1.y, t1.x)))} deg']}}, []


def M_ribbon(bm, pts, cols, rr, nz=.006, sd=0.):
    rows = []
    for p, t in pts:
        nrm = Vector((-t.y, t.x, 0)); row = []
        for off, z_ in cols:
            q = p + nrm * off
            row.append(bm.verts.new((q.x, q.y, z_ + nz * noise.noise(Vector((q.x * 7 + sd, q.y * 7, sd))))))
        rows.append(row)
    for i in range(len(rows) - 1):
        for k in range(len(cols) - 1): bm.faces.new((rows[i][k], rows[i][k + 1], rows[i + 1][k + 1], rows[i + 1][k]))

# ======================= GD09 sluice gate =======================
def drop_bits(o, keep=.1): return A2.drop_bits(o, keep)


def sluice(pid, P, d):
    """three-view GD09 option1: where the irrigation channel enters a terrace field - two tall warm-granite uprights with a
    vertical slot chiselled in each inner face, a stone-slab floor between them, a gate of three vertical old-wood planks
    and two battens with a wooden lift handle on top. flow runs -Y (upstream canal behind at +Y, field in front at -Y).
    a: gate lifted, water pours under it; b: gate down, water held back behind, a seep at the foot. The gate is its own object
    (GD09_*_Gate, origin at its bottom centre) so the engine can slide it along Z."""
    rr = random.Random(P['seed']); opened = P['open']
    G, UW, UD, UH, BUR = .3, .2, .3, .62, .16                             # gap, upright width / depth / height above ground, buried
    sm = M.granite(pid + '_StoneProc', moss=.8, reach=.12, lich=.7)
    N, L, B = M.bsdf(sm); x, y, z = ocomp(N, L)
    hw = .24 if not opened else .13                                     # upstream water line
    wet(sm, K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, z, hw - .02, hw + .04)), .55, .3)
    lay(sm, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, z, .02, .08)), M.broken(N, L, 1.0, 7, .3)), (.04, .06, .015), rough=.45)
    stones = []
    for sx in (-1, 1):
        u = M.dressed_block(f'{pid}_Upright{sx}', (UW, UD, UH + BUR), sm, seed=rr.randint(1, 999), bevel=.015, chip=1.3, noise_amp=.004, vs=.007)
        for v in u.data.vertices:                                       # slight taper to the top, top falling to the outside
            c = v.co; f = (c.z + (UH + BUR) / 2) / (UH + BUR)
            c.x *= 1 - .06 * f; c.y *= 1 - .05 * f
            w_ = max(0., min(1., (c.z - (UH + BUR) / 2 + .14) / .14)); c.z -= .035 * w_ * w_ * (3 - 2 * w_) * max(0., c.x * sx / UW + .5)   # smooth, no fold
        u.data.update()
        bpy.ops.mesh.primitive_cube_add(size=1); ct = bpy.context.object; ct.scale = (.06, .055, UH + BUR + .1); Q.apply_all(ct)
        ct.location = (-sx * (UW / 2), 0, .04); M.boolean(u, ct)          # the gate slot on the inner face
        M.remesh(u, .007); drop_bits(u)                                  # remesh closes the slivers the slot cut leaves at the top
        u.data.materials.clear(); u.data.materials.append(sm)
        for poly in u.data.polygons: poly.material_index = 0
        u.location = (sx * (G / 2 + UW / 2), rr.uniform(-.01, .01), (UH + BUR) / 2 - BUR); u.rotation_euler = (rr.uniform(-.02, .02), sx * rr.uniform(.0, .03), rr.uniform(-.04, .04))
        fix(u); tv(u, rr.random()); stones.append(u)
    fl = M.dressed_block(pid + '_Floor', (G + .04, .62, .08), sm, seed=rr.randint(1, 999), bevel=.01, chip=1.0, vs=.008)
    fl.location = (0, 0, -.045); fix(fl); tv(fl, .3); stones.append(fl)
    for sx in (-1, 1):                                                  # channel walls: dry-stone blocks, high behind (holds the canal), low in front
        for sy, hh in ((1, .3), (-1, .13)):
            for k in range(2 if sy > 0 else 1):
                h = hh / (2 if sy > 0 else 1) + rr.uniform(-.01, .015); ln = rr.uniform(.15, .17)
                b = M.dressed_block(f'{pid}_B{len(stones)}', (.2, ln, h), sm, seed=rr.randint(1, 999), bevel=.012, chip=1.6, noise_amp=.004, vs=.012)
                b.location = (sx * (G / 2 + .1 + rr.uniform(-.005, .01)), sy * (UD / 2 + ln / 2 + .005), k * hh / 2 + h / 2 - .02)
                b.rotation_euler = (rr.uniform(-.03, .03), rr.uniform(-.03, .03), rr.uniform(-.05, .05)); fix(b); tv(b, rr.random()); stones.append(b)
    wm = M.wood(pid + '_WoodProc', 'Z', crack=1.8, grey=.8)
    N2, L2, B2 = M.bsdf(wm); x2, y2, z2 = ocomp(N2, L2)
    wet(wm, K.mth(N2, L2, 'SUBTRACT', 1, K.mask(N2, L2, z2, .1, .18)), .5, .3)                 # the lower gate is always soaked (gate-local z)
    lay(wm, K.mth(N2, L2, 'MULTIPLY', K.mth(N2, L2, 'SUBTRACT', 1, K.mask(N2, L2, z2, .02, .09)), M.broken(N2, L2, 1.0, 8, .3)), (.03, .045, .012), rough=.5)
    GW, GH, GT = G + .036, .56, .034; parts_g = []
    for k in range(3):
        pw = GW / 3 - .004; cx = -GW / 2 + (k + .5) * GW / 3
        parts_g.append(K.hewn_box(f'{pid}_Plank{k}', (cx, 0, GH / 2 + rr.uniform(-.006, .006)), (pw, GT, GH), wm, wob=.35))
    for zb in (.1, .4):
        parts_g.append(K.hewn_box(f'{pid}_Batten{zb}', (0, -GT / 2 - .012, zb), (GW - .03, .024, .05), wm, wob=.4))
    for sx in (-1, 1): parts_g.append(K.hewn_box(f'{pid}_HPost{sx}', (sx * .09, 0, GH + .05), (.035, .03, .12), wm, wob=.3))
    bmh = bmesh.new(); M.tube(bmh, [Vector((-.13, 0, GH + .1)), Vector((0, 0, GH + .108)), Vector((.13, 0, GH + .1))], [.02, .021, .02], rr, seg=10, wob=.04)
    parts_g.append(mesh_of(bmh, pid + '_HBar', wm))
    for o in parts_g: fix(o); tv(o, rr.random())
    gz = .27 if opened else .0
    wtr = M.water_mat(pid + '_WaterProc', (.04, .05, .04)); bm = bmesh.new()
    def sheet(y0, y1, z0, z1, w):
        n = 8
        vs_ = [[bm.verts.new((xx, y0 + (y1 - y0) * i / n, z0 + (z1 - z0) * (i / n) ** .6)) for xx in (-w, w)] for i in range(n + 1)]
        for i in range(n): bm.faces.new((vs_[i][0], vs_[i][1], vs_[i + 1][1], vs_[i + 1][0]))
    sheet(.31, .03, hw, hw, G / 2 - .006)                               # held water behind the gate
    if opened: sheet(-.01, -.3, .06, .008, G / 2 - .03)                   # pouring out under the lifted gate
    else: sheet(-.02, -.3, .006, .004, .06)                              # a seep along the floor
    water = mesh_of(bm, pid + '_Water', wtr); tv(water, .5)
    md = M.mud_skirt(pid + '_Soil', .3, .62, rr, mud(pid, wetness=.7), ztop=.03, dents=4, rx=1.15, ry=.9); tv(md, .5)
    for v in md.data.vertices:                                          # keep the mud out of the channel
        if abs(v.co.x) < G / 2 + .02 and abs(v.co.y) < .4: v.co.z = min(v.co.z, -.06)
    col = [M_box(pid, f'Upright{sx}', (sx * (G / 2 + UW / 2), 0, UH / 2), (UW, UD, UH)) for sx in (-1, 1)]
    gate = Q.join(parts_g, f'{pid}_Gate'); gate.location.z += gz; fix(gate)
    gb = bake([gate], pid, 'Wood', 1024, 5000, d, P)
    parts = [bake(stones, pid, 'Stone', 2048, 16000, d, P), gb,
             bake([water], pid, 'Water', 128, 200, d, P), bake([md], pid, 'Soil', 512, 1800, d, P)]
    return parts, col, {'size_m': [.8, .62, UH + .17], 'gap_m': G, 'gate': {'object': f'{pid}_Gate', 'origin': 'bottom centre of the gate', 'z_m': gz, 'slides_along': 'Z', 'travel_m': [0, .27], 'size_m': [round(GW, 3), GT, GH]},
                        'flow': '-Y (upstream +Y, field -Y)', 'state': 'open' if opened else 'closed',
                        '_movable': [(gb, 'Gate', (0, 0, gz))]}, []


PIECES = {
    'GD01_Milestone_A': (milestone, dict(zh='里程石 a 新的（正面淺刻線框、頂兩肩圓）', seed=101, kind='a')),
    'GD01_Milestone_B': (milestone, dict(zh='里程石 b 舊、往後傾、苔從頂上往下長', seed=113, kind='b')),
    'GD01_Milestone_C': (milestone, dict(zh='里程石 c 斷剩半截、斷口粗而淺色、埋在草裡', seed=127, kind='c')),
    'GD05_Drain_Straight': (roadside_drain, dict(zh='路邊石溝 直段 3 m（頂層掉了一塊石頭在溝裡）', seed=501, kind='straight')),
    'GD05_Drain_Curve': (roadside_drain, dict(zh='路邊石溝 彎段 45 度（半徑 2.5 m）', seed=511, kind='curve')),
    'GD09_Sluice_Open': (sluice, dict(zh='渠口閘板 a 開（閘板提起、水從下面流出）', seed=901, open=True)),
    'GD09_Sluice_Closed': (sluice, dict(zh='渠口閘板 b 關（閘板放下、水擋在後面、底下滲一點）', seed=901, open=False)),
    'GD05_Drain_Outlet': (roadside_drain, dict(zh='路邊石溝 出水口（翼石、石檻、水流進田邊的泥）', seed=521, kind='outlet')),
}
A2.run2(PIECES, ONLY, FORCE, OUT, 'A2_RoadOutsideVillage')
print('GD STONE BUILD DONE')

# GD04 dragon-bone water wheel / treadle chain pump (A, Johnnnny0823) - docs/execution/2026-12-21/A-96h-john.md
#   three-view option1: a dry-stone platform on the canal bank carrying the treadle frame (two posts, a hand rail), the
#   treadle axle with four pedal hubs and the big head sprocket; a long wooden trough on trestles running down into the
#   canal, a chain of wooden links and paddles round the head sprocket and a small tail sprocket standing in the water.
#   Moving parts are their own objects, origin on their axle (Y axis): GD04_*_HeadSprocket, _TreadleAxle, _TailSprocket.
#   z=0 = canal side ground / water level; front -Y; the head (frame) end at +X, the tail in the canal at -X.
#   blender -b --factory-startup -P build_gd04.py -- <kit> <qs01 common> <qm common> <out> [--grey] [--force]
import bpy, bmesh, sys, os, math, json, random
from mathutils import Vector, Matrix, noise
AV = sys.argv[sys.argv.index('--') + 1:]
KIT, COM, QMC, OUT = AV[:4]; ONLY = [a for a in AV[4:] if not a.startswith('--')]; FORCE = '--force' in AV; GREY = '--grey' in AV
for p in (KIT, COM, QMC, os.path.dirname(os.path.abspath(__file__))): sys.path.insert(0, p)
import ct_mats as K, qs_common as Q, look_v2 as V
import qm_common as M
import a2_common as A2
from qm_common import band, ocomp, lay, wet, fix, tv, mesh_of, setmat
M.PKG = 'docs/execution/2026-12-21/A-96h-john.md'

PLAT = .6                                   # stone platform height under the frame
H = Vector((0, 0, PLAT + .9)); RH = .2        # head axle centre, head sprocket pitch radius
T = Vector((-5.45, 0, .32)); RT = .14         # tail axle centre (in the canal), tail pitch radius
PITCH = .17


def bake(objs, pid, nm, tex, tgt, d, P, angle=60):
    if GREY:                                                             # grey-box: join, keep the clay material, no bake
        o = Q.join(objs, f'{pid}_{nm}') if len(objs) > 1 else objs[0]
        g = bpy.data.materials.get('GREY') or bpy.data.materials.new('GREY'); g.diffuse_color = (.5, .5, .5, 1)
        o.data.materials.clear(); o.data.materials.append(g); return o
    return M.bake_group(objs, pid, nm, tex, tgt, d, P['seed'], angle)


def bm_v(bm, p): return bm.verts.new(p)


def box(bm, c, s, R=Matrix.Identity(3)):
    """oriented box into a bmesh: centre c, size s, rotation R (3x3)"""
    vs = []
    for dx in (-1, 1):
        for dy in (-1, 1):
            for dz in (-1, 1): vs.append(bm.verts.new(Vector(c) + R @ Vector((dx * s[0] / 2, dy * s[1] / 2, dz * s[2] / 2))))
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)): bm.faces.new([vs[i] for i in f])


def rot_y(a): return Matrix.Rotation(a, 3, 'Y')


def ring(bm, ri, ro, y0, y1, n):
    """open ring (rim) around the Y axis: four loops bridged all round, no end caps (M.lathe caps a closed profile with
    two overlapping centre discs: they baked black and showed as a solid disc in Unity, r4)"""
    rs = [[bm.verts.new(Vector((r * math.cos(6.2832 * k / n), y, r * math.sin(6.2832 * k / n)))) for k in range(n)]
          for r, y in ((ri, y0), (ro, y0), (ro, y1), (ri, y1))]
    for i in range(4):
        j = (i + 1) % 4
        for k in range(n): bm.faces.new((rs[i][k], rs[i][(k + 1) % n], rs[j][(k + 1) % n], rs[j][k]))


def belt():
    """closed chain path round the tail (T, RT) and head (H, RH) sprockets in the XZ plane: list of (point, tangent, outward)"""
    d = (H - T).length; u = (H - T) / d; n = Vector((-u.z, 0, u.x)); sb = (RH - RT) / d; cb = math.sqrt(1 - sb * sb)
    vu = n * cb - u * sb; vl = -n * cb - u * sb
    ang = lambda v: math.atan2(v.z, v.x)
    seg = []
    seg.append(('L', T + vl * RT, H + vl * RH))                                         # lower run, inside the trough, going up
    a0, a1 = ang(vl), ang(vu)
    if a1 < a0: a1 += 2 * math.pi
    seg.append(('A', H, RH, a0, a1))                                                     # round the head, over the top
    seg.append(('L', H + vu * RH, T + vu * RT))                                         # upper (return) run, going down
    b0, b1 = ang(vu), ang(vl)
    if b1 < b0: b1 += 2 * math.pi
    seg.append(('A', T, RT, b0, b1))                                                     # round the tail, through the water
    lens = [(s[2] - s[1]).length if s[0] == 'L' else s[2] * (s[4] - s[3]) for s in seg]
    tot = sum(lens); N = int(round(tot / PITCH)); step = tot / N; out = []
    for i in range(N):
        s_ = i * step; k = 0
        while s_ > lens[k]: s_ -= lens[k]; k += 1
        sg = seg[k]
        if sg[0] == 'L':
            p = sg[1].lerp(sg[2], s_ / lens[k]); t = (sg[2] - sg[1]).normalized(); c = (H + T) / 2
            o = (p - c - t * (p - c).dot(t)).normalized()
        else:
            a = sg[3] + s_ / sg[2]; o = Vector((math.cos(a), 0, math.sin(a))); p = sg[1] + o * sg[2]; t = Vector((-math.sin(a), 0, math.cos(a)))
        out.append((p, t, o))
    return out, u, n, vl, vu


def sprocket(name, mat, R, teeth, w=.1, spokes=8, rr=None):
    """wooden sprocket at the origin, axis Y: hub, spokes, rim, radial teeth pegs reaching past the pitch radius"""
    bm = bmesh.new(); rim_o = R - .03; rim_i = max(.045, rim_o - .05)
    M.lathe(bm, [(.06 * R / .39 + .02, -w * .8), (.06 * R / .39 + .02, w * .8)], 24, 'Y')
    ring(bm, rim_i, rim_o, -w / 2, w / 2, 48)
    for k in range(spokes):
        a = 2 * math.pi * k / spokes; R_ = rot_y(-a); r0, r1 = .06, rim_i + .01
        box(bm, R_ @ Vector(((r0 + r1) / 2, 0, 0)), ((r1 - r0), w * .55, .045 * max(1, R / .39)), R_)
    for k in range(teeth):
        a = 2 * math.pi * (k + .5) / teeth; R_ = rot_y(-a)
        box(bm, R_ @ Vector((R + .01, 0, 0)), (.08, w * .9, .055), R_)
    o = mesh_of(bm, name, mat, smooth=False); return o


def big_wheel(bm, R, y, w=.06, spokes=10):
    """the big spoked wheel either side of the head sprocket (three-view: the wheel you see from the road): hub, spokes, rim with felloe joints"""
    M.lathe(bm, [(.09, y - w), (.09, y + w)], 20, 'Y')
    ring(bm, R - .07, R, y - w / 2, y + w / 2, 64)
    for k in range(spokes):
        a = 2 * math.pi * k / spokes; R_ = rot_y(-a)
        box(bm, R_ @ Vector(((.08 + R - .06) / 2, y, 0)), (R - .14, w * .7, .045), R_)
    for k in range(spokes):                                                       # felloe joint pegs on the rim face
        a = 2 * math.pi * (k + .5) / spokes; R_ = rot_y(-a)
        box(bm, R_ @ Vector((R - .035, y + (w / 2 + .006) * (1 if y > 0 else -1), 0)), (.05, .014, .035), R_)


def pump(pid, P, d):
    rr = random.Random(P['seed'])
    path, u, n, vl, vu = belt()
    wd = M.wood(pid + '_WoodProc', 'X', cols=K.WOOD_GREY, crack=2.0, grey=.7)
    N_, L_, B_ = M.bsdf(wd); x_, y_, z_ = ocomp(N_, L_)
    wet(wd, K.mth(N_, L_, 'SUBTRACT', 1, K.mask(N_, L_, z_, .25, .6)), .5, .35)                                     # soaked low down
    K.mossify(wd, .45, .2, 0)
    wz = M.wood(pid + '_WoodZ', 'Z', cols=K.WOOD_GREY, crack=1.8, grey=.7); K.mossify(wz, .3, .15, 0)
    wy = M.wood(pid + '_WoodY', 'Y', cols=K.WOOD_GREY, crack=1.6, grey=.6)
    # ---- trough: a deep two-deck box - the lower run scrapes water up the bottom deck, the chain comes back down
    #      over the middle board; the box tapers from the big head sprocket to the small tail one ----
    LB, LH = T + vl * RT, H + vl * RH; UB, UH = T + vu * RT, H + vu * RH
    Lr = (LH - LB).length; ul = (LH - LB) / Lr; nl = Vector((-ul.z, 0, ul.x)); ang = math.atan2(ul.z, ul.x)
    gap = lambda s_: ((UB + (UH - UB) * (s_ / Lr)) - (LB + ul * s_)).dot(nl)              # lower run -> upper run
    IW, BT, FL = .2, .03, .19                                                             # inner width, boards, chain above the floor
    TL0, TL1 = .22, Lr - .3
    def along(s_, h, y): return LB + ul * s_ + nl * (h - FL) + Vector((0, y, 0))          # h = height above the trough floor
    Rt = Matrix.Rotation(-ang, 3, 'Y')
    tr = bmesh.new()
    def slab(s0, s1, h0a, h0b, h1a, h1b, y0, y1):
        """board between stations s0..s1, bottom h?a top h?b (heights above the floor), across y0..y1"""
        vs = [bm_v(tr, along(ss, hh, yy)) for ss, ha, hb in ((s0, h0a, h0b), (s1, h1a, h1b)) for hh in (ha, hb) for yy in (y0, y1)]
        for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)): tr.faces.new([vs[k] for k in f])
    top = lambda s_: FL + gap(s_) - .03                                      # the cover the return run slides on
    mid = lambda s_: FL + gap(s_) / 2
    slab(TL0, TL1, -BT, 0, -BT, 0, -IW / 2 - BT, IW / 2 + BT)                             # floor
    for sy in (-1, 1):
        y0, y1 = (IW / 2, IW / 2 + BT) if sy > 0 else (-IW / 2 - BT, -IW / 2)
        hm0, hm1 = top(TL0) * .5, top(TL1) * .5                                           # each side is two planks, a seam between
        slab(TL0, TL1, -BT, hm0 - .003, -BT, hm1 - .003, y0, y1)
        slab(TL0, TL1, hm0 + .003, top(TL0), hm1 + .003, top(TL1), y0 + (.004 if sy > 0 else -.004), y1 + (.004 if sy > 0 else -.004))
    slab(TL0, TL1 + .04, top(TL0) - .025, top(TL0), top(TL1) - .025, top(TL1), -IW / 2 - BT - .01, IW / 2 + BT + .01)   # cover board
    for k in range(9):                                                                    # straps round the box + ties across the top
        s_ = TL0 + .15 + k * (TL1 - TL0 - .3) / 8
        for sy in (-1, 1): slab(s_ - .025, s_ + .025, -BT - .012, top(s_) - .02, -BT - .012, top(s_) - .02, sy * (IW / 2 + BT) - (.018 if sy < 0 else 0), sy * (IW / 2 + BT) + (.018 if sy > 0 else 0))
        slab(s_ - .025, s_ + .025, -BT - .034, -BT - .012, -BT - .034, -BT - .012, -IW / 2 - BT - .02, IW / 2 + BT + .02)
    trough = mesh_of(tr, pid + '_Trough', wd, smooth=False); fl_c = (TL0 + TL1) / 2; Lt = TL1 - TL0; SD = top(fl_c)
    # ---- chain: links + paddles ----
    ch = bmesh.new()
    for i, (p, t, o) in enumerate(path):
        R_ = Matrix((t, Vector((0, 1, 0)), o)).transposed()                              # columns: tangent, Y, outward
        box(ch, p, (PITCH * .8, .05, .035), R_)
        box(ch, p + o * (.0175 + .075), (.025, IW - .012, .15), R_)                          # paddle across the trough, standing out from the chain
        for sy in (-1, 1): box(ch, p + R_ @ Vector((PITCH / 2, sy * .03, 0)), (.03, .012, .03), R_)   # pins
    chain = mesh_of(ch, pid + '_Chain', wd, smooth=False)
    # ---- trestles under the trough, on the ground ----
    wood = [trough, chain]; tre = bmesh.new()
    for s_ in (1.2, 2.3, 3.4, 4.5):
        top = along(s_, -BT - .034, 0)
        if top.z < .25: continue
        for sy in (-1, 1):
            box(tre, (top.x, sy * (IW / 2 + BT + .06), top.z / 2), (.075, .075, top.z), Matrix.Rotation(rr.uniform(-.03, .03), 3, 'X'))
        box(tre, (top.x, 0, top.z - .03), (.07, IW + 2 * BT + .22, .06))
        box(tre, (top.x, 0, top.z * .35), (.05, IW + 2 * BT + .18, .05))
    hd = along(TL1 - .05, -BT - .034, 0)                                            # head-end post on the platform
    for sy in (-1, 1): box(tre, (hd.x, sy * (IW / 2 + BT + .06), (hd.z + PLAT) / 2), (.08, .08, hd.z - PLAT), Matrix.Identity(3))
    box(tre, (hd.x, 0, hd.z - .03), (.08, IW + 2 * BT + .22, .06))
    tres = mesh_of(tre, pid + '_Trestles', wz, smooth=False); wood.append(tres)
    tb = T + Vector((0, 0, 0))                                                            # tail bearing blocks on the trough sides
    tlb = bmesh.new()
    for sy in (-1, 1): box(tlb, (tb.x, sy * (IW / 2 + BT + .03), tb.z), (.12, .05, .12), Matrix.Rotation(-ang, 3, 'Y'))
    box(tlb, (tb.x, 0, tb.z), (.04, IW + 2 * BT + .1, .04))                                # its axle stub (static; the sprocket turns on it)
    tl = mesh_of(tlb, pid + '_TailBearings', wy, smooth=False); wood.append(tl)
    # ---- treadle frame on the platform ----
    PY = .66; bf = bmesh.new()
    for sy in (-1, 1):
        M.tube(bf, [Vector((.0 + .01 * math.sin(i), sy * PY, PLAT - .02 + i * .295)) for i in range(7)], [.075 - .002 * i for i in range(7)], rr, seg=12, wob=.06)
        box(bf, (0, sy * (PY - .07), H.z), (.16, .1, .14))                                 # bearing block the treadle axle turns in
        M.tube(bf, [Vector((.0, sy * PY, PLAT + 1.05)), Vector((.42, sy * PY, PLAT + .02))], .04, rr, seg=8, wob=.05)    # brace to the platform
    M.tube(bf, [Vector((.0, -PY - .1, PLAT + 1.67)), Vector((.01, 0, PLAT + 1.685)), Vector((.0, PY + .1, PLAT + 1.67))], .05, rr, seg=12, wob=.05)   # hand rail
    frame = mesh_of(bf, pid + '_Frame', wz); wood.append(frame)
    rope = M.rope_mat(pid + '_RopeProc'); rb = bmesh.new()
    for sy in (-1, 1): M.coil(rb, Vector((0, sy * PY, PLAT + 1.67)), Vector((0, 1, 0)), .065, -.05, .05, 4, rr)
    ropes = mesh_of(rb, pid + '_Lash', rope)
    # ---- moving parts ----
    head = sprocket(pid + '_Head', wy, RH, 7, .11, 7, rr); wb = bmesh.new()
    for sy in (-1, 1): big_wheel(wb, .5, sy * .19)
    M.lathe(wb, [(.06, -.25), (.06, .25)], 16, 'Y')                                       # the axle through both wheels
    head = Q.join([head, mesh_of(wb, pid + '_HeadWheels', wy, smooth=False)], pid + '_Head'); head.location = H; fix(head)
    tail = sprocket(pid + '_Tail', wy, RT, 5, .08, 5, rr); tail.location = T; fix(tail)
    tb_ = bmesh.new()
    M.tube(tb_, [Vector((0, -PY + .03, 0)), Vector((0, PY - .03, 0))], .055, rr, seg=14, wob=.04)                    # axle log
    for hy in (-.52, -.32, .32, .52):                                                     # four pedal hubs, 4 arms each, staggered 45 deg
        M.lathe(tb_, [(.085, hy - .06), (.085, hy + .06)], 16, 'Y')
        off = (math.pi / 4) * (1 if hy in (-.32, .52) else 0)
        for k in range(4):
            a = off + math.pi / 2 * k; R_ = rot_y(-a)
            box(tb_, R_ @ Vector((.25, hy, 0)), (.34, .045, .05), R_)
            box(tb_, R_ @ Vector((.43, hy, 0)), (.05, .12, .11), R_)                          # the pedal: a mallet head you step on
    treadle = mesh_of(tb_, pid + '_Treadle', wy, smooth=False); treadle.location = H; fix(treadle)
    # ---- stone platform + steps + footings ----
    sm = M.granite(pid + '_StoneProc', moss=.9, reach=.12, lich=.6)
    stones = []; X0, X1, Y0 = -.72, .62, .78
    for c, z0 in enumerate((0, .2, .4)):
        for side in ('x0', 'x1', 'y0', 'y1'):
            if side in ('x0', 'x1'):
                xx = X0 if side == 'x0' else X1; a, b = -Y0, Y0; s0 = rr.uniform(0, .15) if c % 2 else 0
                s_ = a + s0
                while s_ < b - .05:
                    ln = min(rr.uniform(.3, .42), b - s_); h = .2 + rr.uniform(-.01, .015)
                    bl = M.dressed_block(f'{pid}_P{len(stones)}', (.24, ln - .012, h), sm, seed=rr.randint(1, 999), bevel=.014, chip=1.5, noise_amp=.004, vs=.02)
                    bl.location = (xx + (.12 if side == 'x0' else -.12), s_ + ln / 2, z0 + h / 2); bl.rotation_euler.z = rr.uniform(-.03, .03); fix(bl); stones.append(bl); s_ += ln
            else:
                yy = -Y0 if side == 'y0' else Y0; a, b = X0 + .24, X1 - .24; s_ = a + (rr.uniform(0, .15) if c % 2 == 0 else 0)
                while s_ < b - .05:
                    ln = min(rr.uniform(.3, .42), b - s_); h = .2 + rr.uniform(-.01, .015)
                    bl = M.dressed_block(f'{pid}_P{len(stones)}', (ln - .012, .24, h), sm, seed=rr.randint(1, 999), bevel=.014, chip=1.5, noise_amp=.004, vs=.02)
                    bl.location = (s_ + ln / 2, yy + (.12 if side == 'y0' else -.12), z0 + h / 2); bl.rotation_euler.z = rr.uniform(-.03, .03); fix(bl); stones.append(bl); s_ += ln
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=12, y_segments=14, size=1)   # packed earth top of the platform
    for v in bm.verts: v.co = Vector(((X0 + X1) / 2 + v.co.x * (X1 - X0) / 2 * .96, v.co.y * Y0 * .96, PLAT - .015 + .01 * noise.noise(v.co * 4)))
    soil = mesh_of(bm, pid + '_PlatSoil', V.mud(pid + '_MudProc', wet=.2, tint=(.85, .78, .7))); tv(soil, .5)
    for k, sx in enumerate((X1 + .2, X1 + .42)):                                          # two steps up on the +X side
        st = M.dressed_block(f'{pid}_Step{k}', (.26, .7, .4 - k * .2), sm, seed=rr.randint(1, 999), bevel=.014, chip=1.4, vs=.02)
        st.location = (sx - .07, 0, (.4 - k * .2) / 2); fix(st); stones.append(st)
    for s_ in (1.2, 2.3, 3.4, 4.5):                                                       # flat footing stones under the trestles
        top = along(s_, -BT, 0)
        for sy in (-1, 1):
            f_ = K.rock(f'{pid}_F{len(stones)}', (.2, .18, .08), sm, seed=rr.randint(1, 999), round_=.4, cuts=6, crack=.2, sub=3)
            f_.location = (top.x, sy * (IW / 2 + BT + .06), .02); fix(f_); stones.append(f_)
    for o in stones: tv(o, rr.random())
    for o in wood + [ropes, head, tail, treadle]: tv(o, rr.random())
    col = [M_box(pid, 'Platform', ((X0 + X1) / 2, 0, PLAT / 2), (X1 - X0, 2 * Y0, PLAT)),
           M_box(pid, 'Trough', tuple(along(fl_c, SD / 2, 0)), (Lt, IW + 2 * BT + .06, SD + .05), (0, -ang, 0))]
    socks = [Q.socket(f'{pid}_Socket_Tread{k}', (.42, sy * .35, PLAT)) for k, sy in enumerate((-1, 1))] + [Q.socket(f'{pid}_Socket_Spout', tuple(along(TL1 + .05, FL, 0)))]
    hp = bake([head], pid, 'HeadSprocket', 1024, 4000, d, P); tp = bake([tail], pid, 'TailSprocket', 512, 2000, d, P); trp = bake([treadle], pid, 'TreadleAxle', 1024, 5000, d, P)
    parts = [bake(wood, pid, 'Wood', 2048, 24000, d, P, 66), bake(stones + [soil], pid, 'Stone', 2048, 20000, d, P), bake([ropes], pid, 'Rope', 256, 1200, d, P),
             hp, tp, trp]
    info = {'size_m': [round(X1 + .55 - (T.x - RT - .12), 2), round(2 * max(Y0, PY + .17), 2), round(PLAT + 1.8, 2)], 'trough_angle_deg': round(math.degrees(ang), 1),
            'z0': 'canal bed; the canal water (scene, not in this asset) should sit near z 0.3 round the tail sprocket; the frame stands on a 0.6 m stone platform', 'front': '-Y',
            'rotation': {'axis': 'Y (Blender) for all three', 'head_and_treadle_turn_together': True,
                         'tail_turns_at': round(RH / RT, 2), 'chain': 'static mesh (links + paddles); scroll or leave still'},
            'links': len(path), 'greybox': GREY,
            '_movable': [(hp, 'HeadSprocket', tuple(H)), (trp, 'TreadleAxle', tuple(H)), (tp, 'TailSprocket', tuple(T))]}
    return parts, col, info, socks


def M_box(pid, nm, c, s, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c, rotation=rot); o = bpy.context.object; o.name = f'{pid}_Collision_{nm}'; o.scale = s; Q.apply_all(o); return o


def place(o, loc, rot=(0, 0, 0)): o.location = loc; o.rotation_euler = rot; fix(o); return o


if GREY:                                                                  # grey-box goes to its own folder, textures dir still expected
    OUT = os.path.join(OUT, '_greybox')
    os.makedirs(os.path.join(OUT, 'GD04_ChainPump', 'Textures'), exist_ok=True)
PIECES = {'GD04_ChainPump': (pump, dict(zh='龍骨水車（腳踏翻車：石台、踩踏架、四組踏板、大小鏈輪、木槽與刮板鏈）', seed=401))}
A2.run2(PIECES, ONLY, FORCE, OUT, 'A2_RoadOutsideVillage')
print('GD04 BUILD DONE')

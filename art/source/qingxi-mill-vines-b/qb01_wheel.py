"""QB01b water wheel and flume (work pack 2026-12-04 B, batch 1): an old overshot wheel about 2.9 m across, two rims, twelve spokes a
side, a ring of 24 buckets, a timber axle on a rubble pier, a plank flume over the top. Timber soaked black, moss on the bucket lips.

Origin at the axle centre; the wheel turns about its own X axis (the axle), which runs along X: -X goes into the mill wall (QB01a's
Socket_Wheel_Axle sits where this origin goes, this X along the house's -Y, out of the wall), +X to the pier. The ground is z = -1.75.
The flume comes from -Y (upstream, the mill's north end; it stops at the house's corner, the core team carries the water on) over the wheel's top, held on two arms out of the mill wall, and ends just past it; the water (the core team's) falls
from its end onto the buckets, between the wheel and the pier side: Socket_WaterFall at the spout, Socket_WaterUp at the upstream end.

Export objects (village-houses-b pipeline): QB01b_WheelHouse..._Wheel (the turning part: axle, hubs, spokes, rims, buckets, straps; its
pivot is the origin) and the static rest (pier and bearing, flume and its trestles) merged per LOD; Detail_Small: moss and weeds.
After creek-repair-b cr_wm.wm02 (WM02, a 4.6 m undershot wheel), scaled to this wheel and made overshot (buckets instead of paddles).
"""
import math, random
from mathutils import Vector
from ti_core import S, box, cyl, socket, xf, T, RY
from cr_parts import rbox, rope
import cr_mats as cm
import mk_mats as mm
import fr_parts as FP
import qx_h04 as H4
import qx_h05 as H5
import qx_stone as QS
from vh_court import along

R_TIP, R_RIM, R_IN = 1.45, 1.33, 1.08      # bucket lips, rim (felloe) centre, bucket soles
HALF = .3                                  # half the wheel's width (rims at +-.27)
GROUND = -1.75
N_SPOKE, N_BUCKET = 12, 24
AX_IN, AX_OUT = -1.42, .98                 # the axle: into the wall bearing, out over the pier
PIER_X = .68
FL_Z, FL_W, FL_Y0, FL_Y1 = R_TIP + .14, .4, -2.2, .2    # flume: bottom, inside width, upstream end, spout end


def palette():
    P = {'oak': cm.wood('QB_Wet_Oak', (.03, .022, .014), (.12, .08, .048), ground_h=0, grey=.5, moss=True, moss_amt=.55),
         'bucket': cm.wood('QB_Bucket_Oak', (.036, .025, .015), (.14, .09, .052), ground_h=0, grey=.4, moss=True, moss_amt=.4),
         'algae': cm.wood('QB_Bucket_Algae', (.02, .028, .013), (.07, .09, .04), ground_h=0, grey=.15, moss=True, moss_amt=.9),
         'axle': cm.wood('QB_Axle_Oak', (.04, .025, .014), (.15, .09, .048), ground_h=0, polish=.3, grey=.1),
         'plank': cm.wood('QB_Flume_Plank', (.045, .03, .018), (.16, .105, .06), ground_h=0, grey=.45, moss=True, moss_amt=.5),
         'post': cm.wood('QB_Trestle', (.05, .033, .02), (.17, .11, .065), ground_h=.4, grey=.45, moss=True, moss_amt=.35),
         'iron': mm.cast_iron('QB_Band_Iron'), 'hemp': mm.hemp('QB_Hemp', (.09, .06, .032), twist=40.0),
         'grass': cm.weed_leaf('QB_Grass', (.04, .07, .02), (.11, .17, .05), (.19, .22, .08)),
         'moss': cm.weed_leaf('QB_Moss', (.025, .04, .012), (.06, .1, .025), (.1, .13, .04))}
    P['stone'] = [QS.stone(f'QB_Pier_Stone_{i}', light=l, dark=d, ochre=(.34, .25, .15), moss=m_, lichen=.7, crack=.5)
                  for i, (l, d, m_) in enumerate((((.4, .345, .27), (.19, .16, .125), 1.1), ((.36, .3, .22), (.165, .135, .1), 1.0), ((.3, .27, .22), (.13, .115, .09), 1.2)))]
    return P


def ring_pos(a, r, x=0.):
    """A point on the wheel at angle a (0 = top, turning towards +Y), radius r, across the wheel at x."""
    return (x, math.sin(a) * r, math.cos(a) * r)


def wheel(P, R):
    G = dict(group='Wheel')
    cyl('Axle', ((AX_IN + AX_OUT) / 2, 0, 0), .11, AX_OUT - AX_IN, P['axle'], axis='x', verts=24, bevel=.006, grain='x', **G)
    for x in (AX_IN + .05, AX_OUT - .05):
        cyl('Axle_Band', (x, 0, 0), .118, .04, P['iron'], axis='x', verts=24, bevel=.004, grain='x', **G)
    for sx in (-1, 1):
        x = sx * .27
        cyl('Hub', (x, 0, 0), .22, .16, P['oak'], axis='x', verts=24, bevel=.012, grain='x', **G)
        with xf(T(x, 0, 0) @ RY(math.pi / 2)):
            for dz in (-.07, .07): H4.torus('Hub_Band', (0, 0, dz), .218, .01, P['iron'], major=32, minor=6, group='Wheel', grain='z')
        for i in range(N_SPOKE):                                       # felloes: twelve segments round each rim
            a = (i + .5) / N_SPOKE * math.tau
            L = 2 * R_RIM * math.tan(math.pi / N_SPOKE) + .03
            rbox('Felloe', ring_pos(a, R_RIM, x), (.09, L, .17), P['oak'], r=.01, amp=.003, seed=i + int(sx * 5 + 5), div=.1, rot=(-a, 0, 0), grain='y', **G)
            cyl('Rim_Bolt', ring_pos(a + math.pi / N_SPOKE, R_RIM, x + sx * .048), .014, .016, P['iron'], axis='x', verts=8, bevel=.003, detail=1, grain='x', **G)
        for i in range(N_SPOKE):                                       # twelve spokes a side, hub to rim
            a = i / N_SPOKE * math.tau
            L = R_RIM - .26; c = .22 + L / 2 - .02
            rbox('Spoke', ring_pos(a, c, x), (.07, .085, L), P['oak'], r=.01, amp=.004, chips=2, seed=i * 3 + sx, div=.12, rot=(-a, 0, 0), grain='z', **G)
            rbox('Spoke_Strap', ring_pos(a, .4, x), (.08, .098, .045), P['iron'], r=.003, div=.1, rot=(-a, 0, 0), detail=1, **G)
            q = Vector(ring_pos(a, R_RIM - .1, x + sx * .05)); tg = Vector((0, math.cos(a), -math.sin(a))); rd = Vector((0, math.sin(a), math.cos(a)))
            for d in (tg + rd, tg - rd):                              # a rope X where the spoke meets the rim
                rope('Joint_X', [tuple(q - d * .06), tuple(q + d * .06)], .006, P['hemp'], ply=1, tw=0., seg=5, amp=0., detail=1, **G)
        for i in range(4):
            a = (i + .25) / 4 * math.tau
            rbox('Rim_Strap', ring_pos(a, R_RIM, x + sx * .048), (.008, .26, .18), P['iron'], r=.003, div=.1, rot=(-a, 0, 0), detail=1, **G)
    # 24 buckets between the rims: a sole board round the inside, a blade leaning forward from it to the lip, cheeks on both sides
    for i in range(N_BUCKET):
        a = i / N_BUCKET * math.tau
        mat = P['algae'] if R.random() < .3 else P['bucket']
        b = a + math.pi / N_BUCKET; Ls = 2 * R_IN * math.tan(math.pi / N_BUCKET) * 1.02
        rbox('Bucket_Sole', ring_pos(b, R_IN, 0.), (2 * HALF - .1, Ls, .035), mat, r=.005, amp=.002, seed=i + 70, div=.12, rot=(-b, 0, 0), grain='y', **G)
        p0 = Vector(ring_pos(a, R_IN, 0.)); p1 = Vector(ring_pos(a + .13, R_TIP, 0.))      # the blade leans forward (overshot buckets)
        d = p1 - p0; mid = (p0 + p1) / 2; ang = math.atan2(d.y, d.z)
        rbox('Bucket_Blade', tuple(mid), (2 * HALF - .1, .03, d.length), mat, r=.005, amp=.003, freq=8., seed=i * 2, div=.1, rot=(-ang, 0, 0), grain='x', **G)
        for sx in (-1, 1):
            rbox('Bucket_Cheek', ring_pos(a + .06, (R_IN + R_TIP) / 2, sx * (HALF - .035)), (.03, .2, R_TIP - R_IN), P['oak'], r=.004, seed=i + sx * 3, div=.1, rot=(-(a + .06), 0, 0), grain='z', **G)
        if R.random() < .55:                                           # moss on the bucket lip
            n0 = len(S['parts'])
            FP.grass_tuft('Lip_Moss', tuple(Vector(ring_pos(a + .13, R_TIP + .005, R.uniform(-.2, .2)))), R.randint(3, 6), R.uniform(.03, .06), P['moss'], R, lean=.6, detail=1, spread=.02)
            for o in S['parts'][n0:]: o['group'] = 'Wheel'                # it turns with the wheel
    for sx in (-1, 1):                                                 # the outer shroud ring: thin boards over the cheeks
        for i in range(N_BUCKET):
            a = (i + .5) / N_BUCKET * math.tau; L = 2 * R_TIP * math.tan(math.pi / N_BUCKET) + .01
            rbox('Shroud', ring_pos(a, R_TIP - .02, sx * HALF), (.028, L, .05), P['oak'], r=.004, seed=i + 90 + sx, div=.1, rot=(-a, 0, 0), grain='y', detail=1, **G)


def pier(P, R):
    """A rubble pier under the outer end of the axle, a timber bearing block on it, moss at its foot."""
    z_top = -.17
    z = GROUND; k = 0
    while z < z_top - .05:
        h = min(R.uniform(.2, .3), z_top - z); taper = .06 * (z - GROUND) / (z_top - GROUND)
        for j, (y0, y1) in enumerate(((-.42 + taper, -.02), (.02, .42 - taper)) if k % 2 == 0 else ((-.42 + taper, -.15), (-.11, .17), (.21, .42 - taper))):
            with xf(T(0, 0, GROUND)):                                     # corner_stone clamps to z = 0: build it on the ground's own level
                H4.corner_stone((PIER_X + R.uniform(-.03, .03), (y0 + y1) / 2 + R.uniform(-.02, .02), z - GROUND + h / 2), (.56 - taper * 2 + R.uniform(-.05, .03), y1 - y0 - .03, h - .02),
                                R.choice(P['stone']), random.Random(300 + k * 5 + j))
        z += h; k += 1
    box('Bearing_Block', (PIER_X, 0, z_top + .07), (.42, .36, .14), P['post'], bevel=.012, seg=2, group='Wood', grain='y')
    for y in (-.13, .13): box('Bearing_Cheek', (PIER_X, y, z_top + .2), (.36, .08, .16), P['post'], bevel=.01, seg=2, group='Wood', grain='z')
    for y in (-.13, .13): cyl('Bearing_Peg', (PIER_X + .19, y, z_top + .22), .018, .05, P['iron'], axis='x', verts=8, bevel=.003, group='Wood', detail=1)
    for _ in range(26):
        FP.grass_tuft('Pier_Weed', (PIER_X + R.uniform(-.4, .4), R.choice((-1, 1)) * R.uniform(.43, .6), GROUND), R.randint(4, 8), R.uniform(.12, .3), P['grass'], R, lean=.3, detail=1, spread=.025)


def flume(P, R):
    """A plank flume on two trestles: sides and floor of boards, cross ties, a spout board at the end; it carries the water from -Y."""
    zb = FL_Z; L = FL_Y1 - FL_Y0; yc = (FL_Y0 + FL_Y1) / 2
    box('Flume_Floor', (0, yc, zb + .02), (FL_W + .1, L, .04), P['plank'], bevel=.006, seg=1, group='Wood', grain='y')
    for sx in (-1, 1):
        for j, z in enumerate((zb + .1,)):
            rbox('Flume_Side', (sx * (FL_W / 2 + .025), yc, z + .02), (.04, L, .2), P['plank'], r=.006, amp=.003, freq=4., seed=500 + j + sx, div=.25, group='Wood', grain='y')
    n = 6
    for i in range(n):
        y = FL_Y0 + .15 + (L - .3) * i / (n - 1)
        box('Flume_Tie', (0, y, zb + .26), (FL_W + .14, .05, .04), P['plank'], bevel=.005, seg=1, group='Wood', grain='x')
        for sx in (-1, 1): box('Flume_Cleat', (sx * (FL_W / 2 + .055), y, zb + .13), (.035, .06, .24), P['plank'], bevel=.004, seg=1, group='Wood', grain='z')
    box('Flume_Spout', (0, FL_Y1 + .12, zb + .01), (FL_W - .04, .26, .03), P['plank'], bevel=.004, seg=1, rot=(-.35, 0, 0), group='Wood', grain='y')
    box('Flume_End', (0, FL_Y0 + .02, zb + .17), (FL_W + .1, .04, .3), P['plank'], bevel=.004, seg=1, group='Wood', grain='x')
    # held off the mill wall, not on trestles (a trestle north of the wheel stands between K4 and the wheel): two arms out of the
    # plank wall under the flume, each with a brace back down to the wall
    for yy in (-.7, -1.4):                                           # on the plank wall (house x -2.25, -2.95), clear of the wheel's top
        x0, x1 = AX_IN + .02, FL_W / 2 + .2
        box('Flume_Arm', ((x0 + x1) / 2, yy, zb - .07), (x1 - x0, .11, .12), P['post'], bevel=.01, seg=2, group='Wood', grain='x')
        along('Flume_Arm_Brace', (AX_IN + .02, yy, zb - 1.0), (-.45, yy, zb - .12), .04, P['post'], verts=8, group='Wood', grain='z')
        box('Flume_Arm_Pad', (AX_IN + .05, yy, zb - 1.02), (.08, .14, .22), P['post'], bevel=.006, seg=1, group='Wood', grain='z', detail=1)
        for sx in (-1, 1): cyl('Flume_Arm_Peg', (sx * (FL_W / 2 + .1), yy, zb - .005), .016, .05, P['iron'], axis='z', verts=8, bevel=.003, group='Wood', detail=1)
    for _ in range(14):
        FP.grass_tuft('Flume_Moss', (R.uniform(-.2, .2), R.uniform(FL_Y0 + .2, FL_Y1 - .1), zb + .04), R.randint(3, 5), R.uniform(.03, .06), P['moss'], R, lean=.6, detail=1, spread=.02)


def collision():
    import fr_parts as FP_
    V, F = [], []
    def prism(x0, x1, y0, y1, z0, z1): FP_.hull_loft(V, F, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)])
    prism(PIER_X - .3, PIER_X + .3, -.45, .45, GROUND, -.03)
    prism(-FL_W / 2 - .1, FL_W / 2 + .1, FL_Y0, FL_Y1, FL_Z, FL_Z + .36)
    return V, F


def build(P):
    R = random.Random('QB01b')
    wheel(P, R); pier(P, R); flume(P, R)
    socket('Socket_WaterFall', (0., FL_Y1 + .22, FL_Z - .02), rot=(math.radians(-60), 0, 0))
    socket('Socket_WaterUp', (0., FL_Y0 + .05, FL_Z + .2))
    socket('Socket_Wall', (AX_IN, 0., 0.))                          # where the axle enters QB01a's bearing
    ring = [(sx * (HALF + .02), math.sin(k / 24 * math.tau) * R_TIP, math.cos(k / 24 * math.tau) * R_TIP) for sx in (-1, 1) for k in range(24)]
    S['collision_mesh'] = collision()
    S['wheel_collision'] = (ring, [(k, (k + 1) % 24, 24 + (k + 1) % 24, 24 + k) for k in range(24)] + [tuple(range(23, -1, -1)), tuple(range(24, 48))])
    S['prop'] = dict(kind='qbwheel')


NOTE = ('青溪村水磨坊 QB01b 水輪和木水槽（工作包 2026-12-04 B 第一批）：上擊式舊木水輪，直徑 2.9 m、寬 0.6 m；兩圈輪圈、每側十二根輻條、一圈 24 個水斗，木軸一端進磨坊牆、一端架在亂石墩的木軸承上。'
        '水輪是單獨物件（_Wheel），原點在軸心、繞自己的 X 軸轉；石墩、軸承和木水槽是不轉的部分。水槽從上游（-Y）由兩支從磨坊牆伸出的木臂撐著（不用落地木架，免得在 K4 擋住水輪），越過輪頂、在輪頂稍後出水；上游端停在房子轉角。'
        '水由核心組做：Socket_WaterFall 在出水口、Socket_WaterUp 在水槽上游端。地面 z = -1.75。參考 creek-repair-b WM02 的做法，改成上擊式水斗。')


def register(ASSETS):
    common = {k: v for k, v in ASSETS['QB01a_MillHouse'].items() if k in ('cond', 'minTier', 'clamp_max', 'uv_shape', 'hidden_uvw_scale')}
    ASSETS['QB01b_WaterWheel'] = dict(common, kind='qbwheel', ver='v001', zh='青溪村水磨坊 QB01b 水輪和水槽', palette=palette, build=build, tex=2048,
                                      atlases={'Main': ['Wheel'], 'Stone': ['Stone'], 'Wood': ['Main', 'Wood', 'Detail_Small']},
                                      limit=(2.7, 3.9, 3.8), box=((-1.45, -2.3, -1.76), (1.25, 1.55, 1.95)), base_z=GROUND, slot='A1_QingxiVillage_WaterMill',
                                      origin='axle centre (the wheel pivot, it turns about X); ground at z = -1.75; -X into the mill wall (QB01a Socket_Wheel_Axle)',
                                      ref='QB01a/QB01a-cand-2', reference='art/references/QB01a/ (AI three-view, Codex image_gen; the wheel at the left of the front view)',
                                      slot_xy=(-61., 70.), rot_z_deg=-70., note=NOTE,
                                      method='procedural mesh construction (art/source/qingxi-mill-vines-b/qb01_wheel.py, after creek-repair-b cr_wm.wm02); '
                                             'procedural shaders baked to three 2048 atlases (Main = the turning wheel, Stone = the pier, Wood = flume and bearing)',
                                      based_on='new piece (work pack 2026-12-04 QB01b)')


def qb_checks(aid, check, cfg):
    from vl_checks import _bvh
    import ti_pipeline as pl
    wh = S['lods'][0].get('Wheel')
    check('wheel_is_own_object', wh is not None, {'groups': list(S['lods'][0])})
    if wh is None: return {}
    lo, hi = pl.eval_bounds([wh]); dims = hi - lo
    check('wheel_diameter_2_6_to_3', 2.6 <= dims.z <= 3.0 and 2.6 <= dims.y <= 3.0, {'wheel_dims_m': [round(v, 3) for v in dims]})
    c = (lo + hi) / 2
    check('wheel_pivot_on_origin', abs(c.y) < .03 and abs(c.z) < .03, {'wheel_centre_yz_m': [round(c.y, 3), round(c.z, 3)]})
    check('two_water_sockets', 'Socket_WaterFall' in S['sockets'] and 'Socket_WaterUp' in S['sockets'], {'sockets': list(S['sockets'])})
    rest = _bvh([o for g, o in S['lods'][0].items() if g not in ('Wheel',) and not g.startswith('Detail_')])
    clear = []
    for k in range(48):                                                # the turning wheel never meets the pier or the flume
        a = k / 48 * math.tau
        for x in (-HALF, 0., HALF):
            for r in (R_TIP + .02,):
                p = Vector((x, math.sin(a) * r, math.cos(a) * r)); h = rest(p + Vector((0, 0, 0)), Vector((0, 0, 1)))
                if h and (h[0] - p).length < .015: clear.append((round(x, 2), k))
    check('wheel_turns_clear', not clear, {'touching_at': clear[:8]})
    return {'wheel_dims_m': [round(v, 3) for v in dims]}

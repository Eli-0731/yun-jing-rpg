# GD24 field-watch hut (A, Johnnnny0823) - docs/execution/2026-12-21/A-96h-john.md, placed at (5) the southern terrace farm.
#   Four bamboo posts, woven bamboo walls on three sides (front -Y open), a thick old single-pitch thatch roof falling to the
#   front, a low bamboo bed with a worn straw mat inside, trodden ground. Three-view: GD24_option1. Thatch as core ST11.
#   blender -b --factory-startup -P build_gd24.py -- <kit> <qs01 common> <qm common> <out> [ID ...] [--force]
import bpy, bmesh, sys, os, math, json, random
from mathutils import Vector, noise
AV = sys.argv[sys.argv.index('--') + 1:]
KIT, COM, QMC, OUT = AV[:4]; ONLY = [a for a in AV[4:] if not a.startswith('--')]; FORCE = '--force' in AV
for p in (KIT, COM, QMC): sys.path.insert(0, p)
import ct_mats as K, qs_common as Q, look_v2 as V
import qm_common as M
from qm_common import band, ocomp, lay, wet, fix, tv, mesh_of
M.PKG = 'docs/execution/2026-12-21/A-96h-john.md'

OLD_LO, OLD_HI = (.19 * .62, .15 * .62, .08 * .62), (.40 * .62, .32 * .62, .17 * .62)      # core old bamboo (doc s.4), sun-bleached like v002


def bake(objs, pid, nm, tex, tgt, d, P, angle=60): return M.bake_group(objs, pid, nm, tex, tgt, d, P['seed'], angle)
def mud(pid, nm='MudProc', wetness=.3): return V.mud(f'{pid}_{nm}', wet=wetness, tint=(.85, .78, .7))


def bake_grid(objs, pid, nm, tex, d, P):
    """r6: bake for thousands of thin stems - smart UV made islands under a pixel (black, glossy texels). Instead every quad
    gets its own cell of a regular UV grid, no decimation."""
    o = Q.join(objs, f'{pid}_{nm}') if len(objs) > 1 else objs[0]
    bpy.ops.object.select_all(action='DESELECT'); Q.sel(o); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    me = o.data; uv = me.uv_layers.new(name='UVMap'); n = len(me.polygons); cols = math.ceil(math.sqrt(n * 4)); rows = math.ceil(n / cols)
    cw, ch = 1 / cols, 1 / rows; pad = .12
    for i, poly in enumerate(me.polygons):
        cx, cy = (i % cols) * cw, (i // cols) * ch
        cs = [(cx + cw * pad, cy + ch * pad), (cx + cw * (1 - pad), cy + ch * pad), (cx + cw * (1 - pad), cy + ch * (1 - pad)), (cx + cw * pad, cy + ch * (1 - pad))]
        for k, li in enumerate(poly.loop_indices): uv.data[li].uv = cs[k % 4]
    print('GRID', nm, n, 'faces', cols, 'x', rows)
    Q.bake(o, os.path.join(d, 'Textures', f'{pid}_{nm}'), tex, off=(P['seed'] % 23, len(nm) * 3, 0)); return o


def M_box(pid, nm, c, s):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.object; o.name = f'{pid}_Collision_{nm}'; o.scale = s; Q.apply_all(o); return o


def thatch_mat(name):
    """core ST11_Thatch: stems along the slope (Y), rain-greyed patches, moss; a bit older and darker for a field hut"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    st = K.nz(N, L, 1, 6, .7, (60, 2.5, 60), ob)
    c = K.ramp(N, L, st, [(.2, (.035, .027, .016)), (.5, (.14, .105, .055)), (.8, (.3, .235, .125))])   # r4: darker, more contrast
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, .9, 3, .5, None, ob), .35, .65), .5), c, (.55, .5, .42), 'MULTIPLY')   # patchy older / newer bundles
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 2, 5, .6, None, ob), .45, .68), .8), c, (.085, .08, .068))    # rain grey-black
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 5, 5, .6, None, ob), .6, .72), .7), c, (.05, .07, .025))      # moss
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .9
    L.new(K.bump(N, L, st, .8, .012), B.inputs['Normal']); m.use_backface_culling = False
    return m


def panel(name, mat, pts, th=.014):
    """flat woven wall panel: polygon pts (in a vertical plane) extruded th inward, subdivided so the bake has room"""
    bm = bmesh.new(); vs = [bm.verts.new(p) for p in pts]; f = bm.faces.new(vs); bm.normal_update(); nrm = f.normal.copy()
    ex = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
    bmesh.ops.translate(bm, vec=-nrm * th, verts=[e for e in ex['geom'] if isinstance(e, bmesh.types.BMVert)])
    o = mesh_of(bm, name, mat); return o


def hut(pid, P, d):
    rr = random.Random(P['seed'])
    W, DF, DB, HF, HB = 1.8, -1.35, 1.35, 2.15, 2.8                        # half width, front / back post y, front / back post heights
    SLP = (HB - HF) / (DB - DF)
    def rz(y): return HF + .12 + (y - DF) * SLP                            # underside of the thatch over the purlins
    bam = M.bamboo_mat(pid + '_BambooProc', lo=OLD_LO, hi=OLD_HI, moss=.35, grey=.9)
    N, L, B = M.bsdf(bam); x, y, z = ocomp(N, L)
    lay(bam, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, z, .05, .4)), .75), (.07, .055, .035), rough=.8)   # muddy post feet
    rope = M.rope_mat(pid + '_RopeProc', ((.09, .07, .045), (.27, .215, .14)))
    specs = []
    def cul(p0, p1, r0, r1=None): specs.append((Vector(p0), Vector(p1), r0, r1 or r0 * .9, None, rr.random()))
    for sx in (-1, 1):                                                     # four posts, set 25 cm into the ground
        for yy, h in ((DF, HF), (DB, HB)):
            cul((sx * W + rr.uniform(-.02, .02), yy, -.25), (sx * W, yy + rr.uniform(-.02, .02), h + .08), .06, .052)
    for sx in (-1, 1):                                                     # mid posts in the side walls (wall frame)
        cul((sx * W, 0, -.2), (sx * W, 0, rz(0) - .1), .045, .04)
    for yy, h in ((DF, HF), (DB, HB)):                                     # head beams front and back
        cul((-W - .3, yy, h - .03), (W + .3, yy, h - .04), .048)
    for sx in (-1, 1):                                                     # side rafters, past the posts at both ends
        cul((sx * W, DF - .55, HF + .04 - .55 * SLP), (sx * W, DB + .3, HB + .04 + .3 * SLP), .042)
    for k in range(6):                                                     # purlins
        xx = -W + 2 * W * (k + .5) / 6 + rr.uniform(-.04, .04)
        cul((xx, DF - .55, HF + .1 - .55 * SLP), (xx, DB + .3, HB + .1 + .3 * SLP), .026)
    for zz in (.35, 1.15):                                                 # wall rails: back + sides, outside the weave
        cul((-W - .15, DB + .05, zz), (W + .15, DB + .05, zz + rr.uniform(-.02, .02)), .028)
        for sx in (-1, 1): cul((sx * (W + .05), DF - .12, zz), (sx * (W + .05), DB + .15, zz + rr.uniform(-.02, .02)), .028)
    for sx in (-1, 1): cul((sx * (W + .05), DF - .12, 1.85), (sx * (W + .05), DB + .15, 1.85 + rr.uniform(-.02, .02)), .028)
    cul((-W - .15, DB + .05, 1.95), (W + .15, DB + .05, 1.95), .028)
    # bed: bamboo frame on four short legs, split-bamboo slats across, set against the back wall
    BX, BY, BW, BD, BH = -.35, .75, 1.9, .95, .45
    for sx in (-1, 1):
        for sy in (-1, 1): cul((BX + sx * (BW / 2 - .06), BY + sy * (BD / 2 - .06), -.05), (BX + sx * (BW / 2 - .06), BY + sy * (BD / 2 - .06), BH), .035)
    for sy in (-1, 1): cul((BX - BW / 2, BY + sy * (BD / 2 - .06), BH - .03), (BX + BW / 2, BY + sy * (BD / 2 - .06), BH - .03), .035)
    for sx in (-1, 1): cul((BX + sx * (BW / 2 - .06), BY - BD / 2, BH - .08), (BX + sx * (BW / 2 - .06), BY + BD / 2, BH - .08), .03)
    poles = M.bamboo_obj(pid + '_Poles', bam, specs, rr, node=.36, nu=12)
    sl = []                                                                # slats: half culms across the bed, open side down
    for k in range(13):
        xx = BX - BW / 2 + .1 + (BW - .2) * k / 12
        sl.append((Vector((xx, BY - BD / 2 + .02, BH + .015)), Vector((xx, BY + BD / 2 - .02, BH + .015)), .028, .027, None, rr.random()))
    slats = M.bamboo_obj(pid + '_Slats', bam, sl, rr, node=.4, nu=8)
    for o in (poles, slats): fix(o)
    # woven walls: back + two sides (trapezoids under the slope), 8 cm off the ground, rotten ragged bottom
    wv = M.weave_mat(pid + '_WeaveProc', lo=OLD_LO, hi=OLD_HI, scale=58, plane='XZ', grey=.8, moss=.35)
    N, L, B = M.bsdf(wv); x, y, z = ocomp(N, L)
    lay(wv, K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', z, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 6, 4, .6), .12)), .1, .35)), (.06, .045, .03), rough=.85)   # splashed mud low
    walls = []
    walls.append(panel(pid + '_WallB', wv, [Vector((-W, DB, .08)), Vector((W, DB, .08)), Vector((W, DB, HB - .05)), Vector((-W, DB, HB - .05))]))
    for sx in (-1, 1):
        pts = [Vector((sx * W, DF + .05, .08)), Vector((sx * W, DB, .08)), Vector((sx * W, DB, HB - .05)), Vector((sx * W, DF + .05, HF - .05))]
        walls.append(panel(f'{pid}_Wall{sx}', wv, pts if sx < 0 else pts[::-1]))
    for o in walls:
        sub = o.modifiers.new('s', 'SUBSURF'); sub.subdivision_type = 'SIMPLE'; sub.levels = 4; Q.sel(o); bpy.ops.object.modifier_apply(modifier='s')
        for v in o.data.vertices:                                          # bottom edge chewed and bulging a little
            if v.co.z < .2: v.co.z += .05 * max(0, noise.noise(Vector((v.co.x * 4 + v.co.y * 4, 0, 1))))
        fix(o); tv(o, rr.random())
    # thatch (round 2): six overlapping courses laid from the back eave down to the front, each a thick strip with a ragged,
    # drooping lower lip and short bundle ends hanging off it; a long heavy fringe at the front eave, ragged sides
    th = thatch_mat(pid + '_ThatchProc')
    y0, y1, x0, x1 = DF - .62, DB + .35, -W - .38, W + .38
    sd = rr.uniform(0, 40); NC = 6; cl = (y1 - y0) / NC + .22                # course depth incl. overlap
    def lip(xx, k): return .07 * noise.noise(Vector((xx * 2.2 + sd + k * 7, k, 0))) + .03 * noise.noise(Vector((xx * 9 + k * 3, sd, 0)))
    def ztop(xx, yy): return rz(yy) + .36 + .035 * noise.noise(Vector((xx * 1.6 + sd, yy * 1.6, 0)))
    courses = []
    for k in range(NC):                                                    # k = 0 at the back (laid first, lowest), NC-1 at the front eave
        ya = y1 - (y1 - y0) * k / NC; yb = ya - cl if k < NC - 1 else y0
        b = bmesh.new(); NX, NY = 110, 10; g = []
        for j in range(NY + 1):
            t = j / NY; row = []
            for i in range(NX + 1):
                xx = x0 - .03 + (x1 - x0 + .06) * i / NX + (.03 * noise.noise(Vector((i, k, 5))) if i in (0, NX) else 0)
                yy = ya + (yb - ya) * t + (lip(xx, k) if j == NY else 0)
                zz = rz(yy) + .1 + .16 * (NC - 1 - k) / NC + .03 * noise.noise(Vector((xx * 1.6 + sd, yy * 1.6, k)))
                zz += .028 * noise.noise(Vector((xx * 16 + k * 5, yy * 1.2, sd))) + .012 * noise.noise(Vector((xx * 45, yy * 3, k)))   # r3: combed grooves down the slope
                if k == 0 and j <= 1: zz -= .1 * (1 - j)                     # r4: back eave tucked down
                zz += (.03 + .025 * noise.noise(Vector((xx * 3, k, 9)))) * max(0, 1 - abs(t - .82) / .18) - .09 * max(0, (t - .9) / .1) ** 1.3   # r5: lower, uneven lip        # r3: fat rounded lip, then tucks under
                row.append(b.verts.new((xx, yy, zz)))
            g.append(row)
        for j in range(NY):
            for i in range(NX): b.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
        o = mesh_of(b, f'{pid}_Course{k}', th); so = o.modifiers.new('t', 'SOLIDIFY'); so.thickness = .13; so.offset = 1
        Q.sel(o); bpy.ops.object.modifier_apply(modifier='t'); fix(o); courses.append(o)
    roof = Q.join(courses, pid + '_Thatch')
    smat = M.straw_mat(pid + '_StrawProc', lo=(.08, .062, .035), hi=(.3, .24, .13))
    bs = bmesh.new(); tvs = []
    def straw(p0, p1, r):                                               # r3: a stem bundle - tapered, slightly bowed, 5 sides
        n0 = len(bs.verts); dv = (p1 - p0).normalized(); u = dv.orthogonal().normalized() * r; v = dv.cross(u.normalized()) * r   # r5: 3-sided, 6 tris
        A = [bs.verts.new(p0 + u), bs.verts.new(p0 - .5 * u + .87 * v), bs.verts.new(p0 - .5 * u - .87 * v)]
        Bv = [bs.verts.new(p1 + u * .6), bs.verts.new(p1 + (-.5 * u + .87 * v) * .6), bs.verts.new(p1 + (-.5 * u - .87 * v) * .6)]
        for q in range(3): bs.faces.new((A[q], A[(q + 1) % 3], Bv[(q + 1) % 3], Bv[q]))
        tvs.extend([rr.random() * .8 + (.2 if rr.random() < .3 else 0)] * (len(bs.verts) - n0))
    def bundle(p0, dv, ln, n, spread, r):                                 # a hanging tuft: stems from one spot fanning a little
        for q in range(n):
            o_ = Vector((rr.uniform(-spread, spread), rr.uniform(-spread, spread) * .5, rr.uniform(-.02, .02)))
            d_ = (dv + Vector((rr.uniform(-.25, .25), rr.uniform(-.15, .15), 0))).normalized()
            straw(p0 + o_, p0 + o_ + d_ * ln * rr.uniform(.6, 1.15), r * rr.uniform(.8, 1.3))
    xx = x0
    while xx < x1:                                                         # front eave: heavy fringe, tufts 25-45 cm
        zz = rz(y0) + .1; bundle(Vector((xx, y0 + lip(xx, NC - 1) + .05, zz + .07)), Vector((0, -.35, -1)), rr.uniform(.26, .46), 4, .035, .007)
        xx += rr.uniform(.025, .04)
    for k in range(NC - 1):                                                # each course lip: short tufts
        ya = y1 - (y1 - y0) * k / NC; yb = ya - cl; xx = x0
        while xx < x1:
            if rr.random() < .7:
                yy = yb + lip(xx, k); bundle(Vector((xx, yy + .02, rz(yy) + .1 + .16 * (NC - 1 - k) / NC + .06)), Vector((0, -1, -SLP - .6)), rr.uniform(.1, .2), 3, .03, .007)
            xx += rr.uniform(.04, .07)
    for sx in (-1, 1):                                                     # ragged sides
        yy = y0
        while yy < y1:
            bundle(Vector((sx * (x1 - .02), yy, rz(yy) + .2)), Vector((sx * .5, 0, -1)), rr.uniform(.14, .32), 3, .03, .008)
            yy += rr.uniform(.04, .07)
    xx = x0
    while xx < x1:                                                         # back eave
        bundle(Vector((xx, y1 - .02, rz(y1) + .15)), Vector((0, .4, -1)), rr.uniform(.14, .28), 3, .03, .008); xx += rr.uniform(.04, .07)
    for k in range(0):                                                     # (r4: loose bundles on the roof dropped - read as dark spikes)
        xx = rr.uniform(x0, x1); yy = rr.uniform(y0 + .1, y1 - .05); p0 = Vector((xx, yy, ztop(xx, yy) - .03))
        straw(p0, p0 + Vector((rr.uniform(-.15, .15), -1, -SLP + rr.uniform(-.03, .06))).normalized() * rr.uniform(.2, .4), .008)
    bmesh.ops.recalc_face_normals(bs, faces=bs.faces[:]); print('STRAW TRIS', len(bs.faces) * 2)
    straws = mesh_of(bs, pid + '_Straws', smat); M.set_attr(straws, 'tv', tvs)
    for k in range(1):                                                     # r3: one binding pole along the top edge (option1)
        yy = y1 - .25
        roof_pole = [Vector((x0 + .05, yy, ztop(x0, yy) + .01)), Vector((x1 - .05, yy, ztop(x1, yy) + .01))]
        specs2 = [(roof_pole[0], roof_pole[1], .03, .028, None, rr.random())]
        po = M.bamboo_obj(f'{pid}_RoofPole{k}', bam, specs2, rr, node=.4, nu=10); fix(po)
        poles = Q.join([poles, po], pid + '_Poles')
    # lashings: every post-beam joint and the roof poles to the rafters
    lash = bmesh.new()
    for sx in (-1, 1):
        for yy, h in ((DF, HF), (DB, HB)):
            M.coil(lash, Vector((sx * W, yy, 0)), (0, 0, 1), .068, h - .12, h + .02, 4, rr, .006)
        M.coil(lash, Vector((sx * W, 0, 0)), (0, 0, 1), .052, rz(0) - .2, rz(0) - .1, 3, rr, .005)
    for k in range(1):
        yy = y1 - .25
        for xx in (-W, W):
            M.coil(lash, Vector((xx, yy, 0)), (0, 0, 1), .05, ztop(xx, yy) - .25, ztop(xx, yy) + .04, 3, rr, .005)
    lo = mesh_of(lash, pid + '_Lashing', rope); fix(lo); tv(lo, .5)
    # straw mat on the bed: a frayed sheet sagging between the slats, one corner turned up, worn dark in the middle
    mm = M.weave_mat(pid + '_MatProc', lo=(.17, .13, .07), hi=(.36, .29, .16), scale=110, plane='XY', grey=.5, moss=0)
    N, L, B = M.bsdf(mm); x, y, z = ocomp(N, L)
    lay(mm, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, M.length2(N, L, x, y, BX - .2, BY), .25, .6)), .55), (.6, .55, .5), 'MULTIPLY', rough=.5)   # body-worn patch
    bm = bmesh.new(); nx, ny = 30, 16; gm = []; MW, MD = BW - .14, BD - .1
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            u, v = i / nx, j / ny; xx = BX - MW / 2 + MW * u; yy = BY - MD / 2 + MD * v
            zz = BH + .05 + .004 * math.sin(u * nx * math.pi) + .006 * noise.noise(Vector((xx * 5, yy * 5, 3)))
            if u > .85 and v < .2: zz += .09 * ((u - .85) / .15) * ((.2 - v) / .2)            # corner turned up
            if v < .03 or u < .02 or u > .98 or v > .97: zz -= .01                              # edges flop over the frame
            row.append(bm.verts.new((xx, yy, zz)))
        gm.append(row)
    for j in range(ny):
        for i in range(nx): bm.faces.new((gm[j][i], gm[j][i + 1], gm[j + 1][i + 1], gm[j + 1][i]))
    mat_o = mesh_of(bm, pid + '_Mat', mm); so = mat_o.modifiers.new('t', 'SOLIDIFY'); so.thickness = .008; Q.sel(mat_o); bpy.ops.object.modifier_apply(modifier='t'); fix(mat_o); tv(mat_o, .5)
    # ground: trodden bare earth under the hut, spreading out of the open front
    gr = M.mud_skirt(pid + '_Ground', .0, 2.2, rr, mud(pid, wetness=.25), ztop=.02, dents=10, rx=1.15, ry=1.0)
    gr.location = (0, -.25, 0); fix(gr); tv(gr, .5)
    col = [M_box(pid, 'Back', (0, DB, HB / 2), (2 * W + .1, .1, HB)), M_box(pid, 'SideL', (-W, 0, HF / 2), (.1, DB - DF + .1, HF)),
           M_box(pid, 'SideR', (W, 0, HF / 2), (.1, DB - DF + .1, HF)), M_box(pid, 'Bed', (BX, BY, BH / 2 + .03), (BW, BD, BH + .06)),
           M_box(pid, 'Roof', (0, (y0 + y1) / 2, (rz(y0) + rz(y1)) / 2 + .2), (x1 - x0, y1 - y0, .45))]
    parts = [bake([poles, slats], pid, 'Bamboo', 2048, 16000, d, P, 66), bake(walls, pid, 'Weave', 2048, 3000, d, P),
             bake([roof], pid, 'Thatch', 2048, 9000, d, P), bake_grid([straws], pid, 'Straw', 2048, d, P), bake([mat_o], pid, 'Mat', 512, 1200, d, P),
             bake([lo], pid, 'Rope', 512, 5000, d, P), bake([gr], pid, 'Ground', 1024, 2500, d, P)]
    return parts, col, {'size_m': [round(x1 - x0, 2), round(y1 - y0, 2), round(ztop(0, y1), 2)], 'front': '-Y (open side)',
                        'bed_m': [BW, BD, BH], 'note': 'posts set 25 cm into the ground; the ground skirt slopes to z=0 at its rim'}, \
        [Q.socket('Socket_Bed', (BX, BY, BH + .06))]


PIECES = {'GD24_FieldHut': (hut, dict(zh='看田寮（四根竹柱、三面竹編牆、單坡茅草頂、竹床和舊草蓆）', seed=2401))}
M.run(PIECES, ONLY, FORCE, OUT, 'A2_RoadOutsideVillage')
print('GD24 BUILD DONE')

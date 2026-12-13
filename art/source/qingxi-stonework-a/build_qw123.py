# QW01 slab bridge, QW02 stepping stones, QW03 washing steps (A, Johnnnny0823) - docs/execution/2026-12-12/A-104h-creek-stonework.md batch 1.
#   Common frame: bank top z = 0, creek bed z = BED, water surface z = WATER (Socket_WaterSurface). Creek runs along Y, crossings along X.
#   QW01: long slabs 0.25 m thick resting on dry-laid abutments; top worn into a shallow dip down the middle and polished; sides chisel-marked,
#         chipped; abutments dark and mossy below the waterline. Single (2.5 m span, sample), Double (5 m, middle pier), Broken (one slab snapped).
#   QW02: 3 sets of 7-9 flat-topped stones, a step apart (0.55-0.7 m); tops clean and polished, sides wet and mossy, every stone different.
#   QW03: washing steps (straight down / side down) with a beating slab; Mallet x2 and Basin x2 as separate small props.
#   blender -b --factory-startup -P build_qw123.py -- <kit> <common> <out> [ID ...] [--force] [--cfg=json]
import bpy, bmesh, sys, os, math, json, random
from mathutils import Vector, noise
AV = sys.argv[sys.argv.index('--') + 1:]
KIT, COM, OUT = AV[:3]; ONLY = [a for a in AV[3:] if not a.startswith('--')]; FORCE = '--force' in AV
CFG = json.loads(next((a[6:] for a in AV if a.startswith('--cfg=')), '{}'))
sys.path.insert(0, KIT); sys.path.insert(0, COM)
import ct_mats as K, qs_common as Q
import look_v2 as V
src = open(os.path.join(COM, 'build_qr02.py'), encoding='utf-8').read()
exec(src[src.index('def frame(t):'):src.index('def piece(pid, P):')])          # frame(), tube(), path()
src = open(os.path.join(COM, 'build_qr0708.py'), encoding='utf-8').read()
NEW_STONE = None
exec(src[src.index('def mesh_of('):src.index('def rammer_stone(')])
PKG = 'docs/execution/2026-12-12/A-104h-creek-stonework.md'
BED, WATER = -.7, -.4


def worn_stone(name, moss=1.0, wear=1.0, wl=WATER):
    """creek stone + foot polish: tops near the walking line (|y| small or tagged by tv) lighter, smoother, no moss"""
    m = Q.work_stone(name, moss=moss, reach=CFG.get('reach', .18), wl=wl)
    N, L = m.node_tree.nodes, m.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    geo = N.new('ShaderNodeNewGeometry'); sn = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'], sn.inputs[0])
    up = K.mask(N, L, sn.outputs['Z'], .82, .95)
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'Worn'; at.attribute_type = 'GEOMETRY'
    w = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MULTIPLY', up, at.outputs['Fac']), wear)
    w = K.mth(N, L, 'MINIMUM', 1, K.mth(N, L, 'MULTIPLY', w, K.mth(N, L, 'ADD', .75, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 6, 4, .6), .5))))
    c = B.inputs['Base Color'].links[0].from_socket
    L.new(K.mix(N, L, w, c, CFG.get('polish', (.2, .185, .16))), B.inputs['Base Color'])
    if CFG.get('chis', 1):                                          # chisel marks on the dressed sides (not on rough rocks: tagged by Worn attribute only at use)
        wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'DIAGONAL'; wv.inputs['Scale'].default_value = 9
        wv.inputs['Distortion'].default_value = .8; L.new(N.new('ShaderNodeTexCoord').outputs['Object'], wv.inputs['Vector'])
        side = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ABSOLUTE', sn.outputs['Z']), .45, .7))
        g = K.mth(N, L, 'MULTIPLY', K.mask(N, L, wv.outputs['Fac'], .12, .3), side)
        on = B.inputs['Normal'].links[0].from_node
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = CFG.get('chs', 1.1); bp.inputs['Distance'].default_value = .014
        L.new(K.mth(N, L, 'SUBTRACT', 1, g), bp.inputs['Height']); L.new(on.outputs['Normal'], bp.inputs['Normal']); L.new(bp.outputs['Normal'], B.inputs['Normal'])
    r = B.inputs['Roughness'].links[0].from_socket if B.inputs['Roughness'].links else B.inputs['Roughness'].default_value
    L.new(K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', r, K.mth(N, L, 'SUBTRACT', 1, w)), K.mth(N, L, 'MULTIPLY', w, .42)), B.inputs['Roughness'])
    return m


def set_worn(o, fn):
    a = o.data.attributes.get('Worn') or o.data.attributes.new('Worn', 'FLOAT', 'POINT')
    mw = o.matrix_world
    for i, v in enumerate(o.data.vertices): a.data[i].value = fn(mw @ v.co)


def slab(name, L_, W, T, mat, rr, dip=.025):
    o = K.cut_stone(name, (L_, W, T), mat, seed=rr.randint(1, 999), chip=CFG.get('chip', 1.6), res=.035)
    for v in o.data.vertices:                                       # worn dip down the middle of the top
        if v.co.z > T / 2 - .03:
            v.co.z -= dip * math.exp(-(v.co.y / (W * .35)) ** 2) * (1 - (2 * v.co.x / L_) ** 4)
    o.data.update(); return o


def split_face(o, rr, k=1.0):
    """v002: dressed-but-rough blocks - the faces bulge and dip like split granite, not sawn"""
    sd = Vector((rr.uniform(0, 50), rr.uniform(0, 50), 0))
    for v in o.data.vertices: v.co += v.normal * k * (.022 * noise.noise(v.co * 2.6 + sd) + .008 * noise.noise(v.co * 9 + sd))
    o.data.update()


def abutment(name, x0, x1, ytop, W, mat, rr, ztop=0):
    """v002 (three-view option1): big rough-split blocks, 3-4 courses from the bed up to ztop, two blocks deep, wider than
    the deck (|y| <= W/2 + .35..45), each course stepped back a little from the channel; x1 = channel side if x1 > 0"""
    parts = []; z = BED - .12; k = 0; ch = 1 if x1 > 0 else -1; depth = x1 - x0
    while z < ztop - .03:
        h = min(rr.uniform(.22, .44), ztop - z); y = -(W / 2 + .35) - rr.uniform(0, .2)
        while y < W / 2 + .35:
            ln = rr.uniform(.35, .95); b = min(y + ln, W / 2 + .45); ln = b - y
            if ln < .2: break
            dp = rr.uniform(.45, .7) if depth > .9 else depth
            for d0, d1 in ((0, dp),) + (((dp, depth),) if depth - dp > .2 else ()):
                sx = d1 - d0 - .015
                st = K.cut_stone(f'{name}_{len(parts)}', (sx, ln - .02, h - .02), mat, seed=rr.randint(1, 999), chip=rr.uniform(2.4, 3.4), res=.035)
                split_face(st, rr)
                cx = (x0 + .06 * k + d0 + sx / 2 if ch > 0 else x1 - .06 * k - d0 - sx / 2) + rr.uniform(-.04, .04)   # channel face steps back per course
                st.location = (cx, y + ln / 2, z + h / 2); st.rotation_euler = (rr.uniform(-.02, .02), 0, rr.uniform(-.03, .03))
                Q.apply_all(st); bpy.ops.object.transform_apply(location=True); K.set_tv(st, [rr.random()] * len(st.data.vertices)); parts.append(st)
            y = b
        z += h; k += 1
    return parts


def bank_rocks(name, xc, W, mat, rr, n=6):
    out = []
    for i in range(n):
        s = rr.uniform(.18, .38); r = K.rock(f'{name}_{i}', (s * 1.3, s, s * .7), mat, seed=rr.randint(1, 999), round_=.6, cuts=6, crack=.4, sub=2)
        r.location = (xc + rr.uniform(-.3, .3), rr.choice((-1, 1)) * (W / 2 + rr.uniform(.2, .55)), rr.uniform(BED, -.05)); r.rotation_euler = (rr.uniform(0, .4), rr.uniform(0, .4), rr.uniform(0, 6))
        Q.apply_all(r); bpy.ops.object.transform_apply(location=True); K.set_tv(r, [rr.random()] * len(r.data.vertices)); out.append(r)
    return out


def finish(pid, P, d, parts, mat, tgt, tex, cols, info, socks=(), details=()):
    for o in parts: o.data.materials.clear(); o.data.materials.append(mat)
    o = Q.join(parts, pid); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    Q.decimate(o, min(1, tgt / Q.tris(o))); Q.uv_unwrap(o, margin=.004, angle=50)
    Q.bake(o, os.path.join(d, 'Textures', pid), tex, off=(P['seed'] % 37, P['seed'] % 19, 0))
    Ls = Q.lods(o, pid)
    info.update({'package': PKG, 'texture_resolution_px': {f'{pid}_{s}.png': [tex, tex] for s in ('Albedo', 'Normal', 'ORM', 'MaskURP')},
                 'frame': {'bank_top_z': 0, 'creek_bed_z': BED, 'water_surface_z': WATER}})
    Q.export(d, pid, info, Ls, cols, details=details, sockets=list(socks) + [Q.socket('Socket_WaterSurface', (0, 0, WATER))], blend_dir=os.path.join(OUT, '_blend'))


def box_col(pid, nm, c, s, rot=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); b = bpy.context.object; b.scale = s; b.rotation_euler.y = rot; Q.apply_all(b)
    bpy.ops.object.transform_apply(location=True); b.name = f'{pid}_Collision_{nm}'; return b


def bridge(pid, P, d):
    rr = random.Random(P['seed']); span = P['span']; W = P.get('W', 1.0); T = .25
    mat = worn_stone(pid + '_Proc', moss=CFG.get('moss', 1.0))
    parts = []; cols = []
    xa = span / 2                                                  # inner faces of the abutments at ±xa
    AD = 1.1                                                       # v002: abutments 1.1 m deep (three-view: big stacked blocks)
    for s in (-1, 1):
        ab = abutment(f'{pid}_Ab{s}', xa if s > 0 else -xa - AD, xa + AD if s > 0 else -xa, 0, W, mat, rr)
        parts += ab; parts += bank_rocks(f'{pid}_Bk{s}', s * (xa + .1), W, mat, rr, 4)
        cols.append(box_col(pid, f'Abutment{s}', (s * (xa + AD / 2 + .1), 0, (BED + 0) / 2), (AD + .2, W + .8, -BED)))
    if P.get('pier'):
        parts += abutment(f'{pid}_Pier', -.35, .35, 0, W * .9, mat, rr); cols.append(box_col(pid, 'Pier', (0, 0, BED / 2), (.7, W, -BED)))
    slabs = []
    if P.get('pier'):
        for s in (-1, 1):
            for j, yy in enumerate((-W / 4, W / 4)):
                ln = xa + .35 - .02; sl = slab(f'{pid}_S{s}{j}', ln, W / 2 - .02, T, mat, rr)
                sl.location = (s * ln / 2 + s * .01, yy, T / 2); sl.rotation_euler.z = rr.uniform(-.015, .015); slabs.append(sl)
    else:
        ln = span + .7
        for j, yy in enumerate((-W / 4, W / 4)):
            sl = slab(f'{pid}_S{j}', ln, W / 2 - .02, T, mat, rr)
            if P.get('broken') and j == 0:                         # snapped in the middle, both halves tilted down into the creek
                for half in (-1, 1):
                    hl = ln / 2 - .03; h = slab(f'{pid}_Br{half}', hl, W / 2 - .02, T, mat, rr, dip=.015)
                    th = math.radians(P.get('tilt', 24)); px, pz = half * (ln / 2), 0      # pivot: outer bottom edge, still on the abutment
                    for v in h.data.vertices:
                        wx = half * (ln / 2 - hl / 2) + v.co.x; wz = T / 2 + v.co.z; u = (wx - px) * half; dz = wz - pz
                        v.co.x = px + half * (u * math.cos(th) - dz * math.sin(th)); v.co.z = pz + dz * math.cos(th) + u * math.sin(th)
                    h.data.update(); h.location = (0, yy, 0); slabs.append(h)
                bpy.data.objects.remove(sl); continue
            sl.location = (0, yy, T / 2); sl.rotation_euler.z = rr.uniform(-.01, .01); slabs.append(sl)
    for sl in slabs:
        Q.apply_all(sl); bpy.ops.object.transform_apply(location=True); K.set_tv(sl, [rr.uniform(.3, .7)] * len(sl.data.vertices))
    parts += slabs
    for o in parts: set_worn(o, lambda p: max(0, 1 - abs(p.y) / (W * .45)) if p.z > T * .6 else 0)
    if P.get('broken'):
        for s in (-1, 1): cols.append(box_col(pid, f'Slab{s}', (s * (xa + .7) / 2, W / 4 - .0, T / 2), (xa + .7, W / 2, T)))
    else:
        cols.append(box_col(pid, 'Deck', (0, 0, T / 2), (span + .7 * 2 if not P.get('pier') else span + 1.4, W, T)))
    socks = [Q.socket('Socket_PathA', (-(xa + .7), 0, T)), Q.socket('Socket_PathB', (xa + .7, 0, T))]
    info = {'name_zh': P['zh'], 'slot': 'A1_QingxiCreek_SlabBridge (replaces K5 block)', 'size_m': {'span': span, 'width': W, 'slab_thickness': T, 'deck_top_z': T},
            'orientation': 'crosses along X; creek runs along Y'}
    spots = []
    for s in (-1, 1):                                              # ferns at the abutment corners and in the joints (three-view)
        for (xx, yy, zz, k) in ((AD - .1, -(W / 2 + .45), 0, 1.2), (AD, W / 2 + .4, 0, 1.1), (.8, -(W / 2 + .5), -.3, .85), (.05, rr.choice((-1, 1)) * (W / 2 + .2), WATER + .1, .65)):
            spots.append(((s * (xa + xx), yy, zz), k * rr.uniform(.9, 1.1)))
    fern = V.ferns(f'{pid}_Detail_Fern', spots, rr, tex_dir=os.path.join(d, 'Textures'))
    finish(pid, P, d, parts, mat, CFG.get('tris', 14000) * (2 if P.get('pier') else 1), 2048, cols, info, socks, details=[fern])


def flat_rock(name, sx, sy, h, top, mat, rr):
    """creek stone whose top was flattened by feet: rock, then everything above `top` pressed to a gently domed plane"""
    o = K.rock(name, (sx, sy, h), mat, seed=rr.randint(1, 999), round_=rr.uniform(.45, .75), cuts=rr.randint(5, 8), crack=.4, sub=3)
    zs = [v.co.z for v in o.data.vertices]; z0, z1 = min(zs), max(zs); cut = z0 + (z1 - z0) * top
    for v in o.data.vertices:
        if v.co.z > cut: v.co.z = cut + .012 * (1 - (v.co.x / (sx / 2)) ** 2 - (v.co.y / (sy / 2)) ** 2) + .004 * noise.noise(v.co * 9)
    o.data.update(); return o, cut - z0


def stepping(pid, P, d):
    rr = random.Random(P['seed']); mat = worn_stone(pid + '_Proc', moss=CFG.get('moss2', 1.4)); parts = []; cx = 0; pts = []
    for i in range(P['n']):
        sx, sy = rr.uniform(.4, .7), rr.uniform(.38, .62); h = rr.uniform(.55, .75)
        o, ht = flat_rock(f'{pid}_St{i}', sx, sy, h, rr.uniform(.72, .85), mat, rr)
        zs = [v.co.z for v in o.data.vertices]; z0 = min(zs)
        topz = WATER + rr.uniform(.14, .22)
        o.location = (cx, rr.uniform(-.12, .12) + P.get('curve', 0) * math.sin(i / P['n'] * math.pi), topz - (ht + z0) - .0)
        o.rotation_euler.z = rr.uniform(-.4, .4); Q.apply_all(o); bpy.ops.object.transform_apply(location=True)
        K.set_tv(o, [rr.random()] * len(o.data.vertices)); parts.append(o); pts.append((cx, 0, topz))
        cx += rr.uniform(.55, .7) + max(0, sx - .55)
    for o in parts: set_worn(o, lambda p: 1.0)
    off = -(pts[0][0] + pts[-1][0]) / 2
    for o in parts:
        for v in o.data.vertices: v.co.x += off
        o.data.update()
    cols = Q.collision(None, pid, hulls=[[o] for o in parts], faces=40)
    info = {'name_zh': P['zh'], 'slot': 'A1_QingxiCreek_SteppingStones', 'stones': P['n'], 'step_m': '0.55-0.7 centre to centre',
            'size_m': {'length': round(pts[-1][0] - pts[0][0] + .6, 2)}, 'orientation': 'crosses along X'}
    finish(pid, P, d, parts, mat, 1600 * P['n'], 2048, cols, info,
           [Q.socket('Socket_PathA', (pts[0][0] + off - .5, 0, 0)), Q.socket('Socket_PathB', (pts[-1][0] + off + .5, 0, 0))])


def washing(pid, P, d):
    rr = random.Random(P['seed']); mat = worn_stone(pid + '_Proc', moss=CFG.get('moss3', 1.3)); parts = []; W = P.get('W', 1.8); RISE, RUN = .18, .34
    side = P.get('side')
    nstep = 4
    for i in range(nstep):                                            # steps going down towards -Y (creek), or along +X for the side variant
        ztop = -RISE * (i + 1) + RISE                                  # first step top at bank level 0
        x = -W / 2
        while x < W / 2 - .1:
            ln = min(rr.uniform(.45, .9), W / 2 - x)
            if ln < .2: break
            b = K.cut_stone(f'{pid}_St{i}_{x:.2f}', (ln - .012, RUN + .06, RISE + .25), mat, seed=rr.randint(1, 999), chip=1.6, res=.035)
            c = Vector((x + ln / 2, -i * RUN - RUN / 2, ztop - (RISE + .25) / 2 + rr.uniform(-.01, .01)))
            if side: c = Vector((-i * RUN - RUN / 2 + W / 2, -(x + ln / 2) - W / 2 - .3, c.z)); b.rotation_euler.z = math.pi / 2
            b.location = c; Q.apply_all(b); bpy.ops.object.transform_apply(location=True); K.set_tv(b, [rr.random()] * len(b.data.vertices)); parts.append(b)
            x += ln
    # cheek walls / foundation below the steps down to the bed
    if not side:
        for sg in (-1, 1):
            rw = K.rubble_wall(f'{pid}_Cheek{sg}', nstep * RUN + .3, -BED + .1, mat, seed=rr.randint(1, 999), t=.3, lo=.14, hi=.3)
            rw.rotation_euler.z = math.pi / 2 * sg; rw.location = (sg * (W / 2 + (.3 if sg > 0 else 0)), (-(nstep * RUN + .3)) if sg > 0 else 0, BED - .05)
            Q.apply_all(rw); bpy.ops.object.transform_apply(location=True); parts.append(rw)
    else:
        rw = K.rubble_wall(f'{pid}_Face', W + .4, -BED + .05, mat, seed=rr.randint(1, 999), t=.3, lo=.14, hi=.3)
        rw.location = (-W / 2 - .2, -W - .3 - .3, BED - .05); Q.apply_all(rw); bpy.ops.object.transform_apply(location=True); parts.append(rw)
    # beating slab: thick flat stone jutting out over the water beside the lowest dry step
    bx = (W / 2 + .55) if not side else (W / 2 - nstep * RUN - .6)
    sl = K.cut_stone(f'{pid}_Beat', (.9, .65, .22), mat, seed=rr.randint(1, 999), chip=1.1, res=.03)
    sl.location = (bx, -(nstep - 1) * RUN - .1, -2 * RISE + .11); sl.rotation_euler.z = rr.uniform(-.06, .06)
    Q.apply_all(sl); bpy.ops.object.transform_apply(location=True); K.set_tv(sl, [.5] * len(sl.data.vertices)); parts.append(sl)
    for i in range(3):
        r = K.cut_stone(f'{pid}_BeatBase{i}', (.4, .4, .35), mat, seed=rr.randint(1, 999), chip=1.5, res=.04)
        r.location = (bx + (i - 1) * .3, -(nstep - 1) * RUN - .1 + rr.uniform(-.1, .1), -2 * RISE - .2 - i * .05); Q.apply_all(r); bpy.ops.object.transform_apply(location=True); parts.append(r)
    for o in parts: set_worn(o, (lambda p: 0.0) if ('Cheek' in o.name or 'Face' in o.name) else (lambda p: .8 if p.z > WATER else 0))
    cols = [box_col(pid, 'Steps', (0 if not side else W / 2 - nstep * RUN / 2, -nstep * RUN / 2 if not side else -W / 2 - .3, BED / 2), (W + .6 if not side else nstep * RUN, nstep * RUN if not side else W, -BED)),
            box_col(pid, 'BeatSlab', (bx, -(nstep - 1) * RUN - .1, -2 * RISE), (.9, .65, .3))]
    info = {'name_zh': P['zh'], 'slot': 'A1_QingxiCreek_WashingSteps', 'size_m': {'width': W, 'steps': nstep, 'rise': RISE, 'run': RUN},
            'orientation': 'bank at +Y, creek at -Y; steps go down towards -Y' + (' (side variant: down along -X, parallel to the bank)' if side else '')}
    finish(pid, P, d, parts, mat, 16000, 2048, cols, info)


def polish_band(m, axis, lo, hi, col, rough, inner=False):
    """Hand-worn / scale band: blend col and rough into the material where object coord `axis` is in [lo, hi] (inner walls only if inner)."""
    N, L = m.node_tree.nodes, m.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sp.inputs[0])
    mr = N.new('ShaderNodeMapRange'); L.new(sp.outputs['XYZ'.index(axis)], mr.inputs['Value'])
    mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = lo, hi
    sm = N.new('ShaderNodeMath'); sm.operation = 'SINE'; mm = N.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = math.pi
    L.new(mr.outputs[0], mm.inputs[0]); L.new(mm.outputs[0], sm.inputs[0]); fac = sm.outputs[0]           # 0 at the band edges, 1 in the middle
    nzt = N.new('ShaderNodeTexNoise'); nzt.inputs['Scale'].default_value = 40; L.new(tc.outputs['Object'], nzt.inputs['Vector'])
    f2 = N.new('ShaderNodeMath'); f2.operation = 'MULTIPLY'; L.new(fac, f2.inputs[0]); L.new(nzt.outputs['Fac'], f2.inputs[1])
    f3 = N.new('ShaderNodeMath'); f3.operation = 'MULTIPLY'; f3.inputs[1].default_value = 1.8; f3.use_clamp = True; L.new(f2.outputs[0], f3.inputs[0]); fac = f3.outputs[0]
    if inner:
        gm = N.new('ShaderNodeNewGeometry'); dp = N.new('ShaderNodeVectorMath'); dp.operation = 'DOT_PRODUCT'
        mk = N.new('ShaderNodeCombineXYZ'); L.new(sp.outputs['X'], mk.inputs['X']); L.new(sp.outputs['Y'], mk.inputs['Y'])
        L.new(gm.outputs['Normal'], dp.inputs[0]); L.new(mk.outputs[0], dp.inputs[1])
        lt = N.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = 0; L.new(dp.outputs['Value'], lt.inputs[0])
        f4 = N.new('ShaderNodeMath'); f4.operation = 'MULTIPLY'; L.new(fac, f4.inputs[0]); L.new(lt.outputs[0], f4.inputs[1]); fac = f4.outputs[0]
    for sock, val in (('Base Color', col), ('Roughness', rough)):
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA' if sock == 'Base Color' else 'FLOAT'
        a_in, b_in, o_out = (mx.inputs[6], mx.inputs[7], mx.outputs[2]) if sock == 'Base Color' else (mx.inputs[2], mx.inputs[3], mx.outputs[0])
        if B.inputs[sock].links: L.new(B.inputs[sock].links[0].from_socket, a_in)
        else: a_in.default_value = B.inputs[sock].default_value
        b_in.default_value = (*val, 1) if sock == 'Base Color' else val
        L.new(fac, mx.inputs[0]); L.new(o_out, B.inputs[sock])


def mallet(pid, P, d):
    rr = random.Random(P['seed']); wm = K.old_wood(pid + '_Proc', axis='X', cols=CFG.get('wcols', K.WOOD_GREY), crack=.6)
    bm = bmesh.new(); L_ = P.get('L', .5); hl = L_ * .45
    ox = P['seed'] % 13                                                   # Q.bake shifts object x by this
    polish_band(wm, 'X', ox - L_ / 2 - .02, ox - L_ / 2 + hl * .85, CFG.get('grip', (.05, .038, .027)), .32)      # hand-worn dark shiny grip
    tube(bm, [Vector((-L_ / 2 + hl * k / 8, 0, 0)) for k in range(9)], [.017] * 8 + [.02], rr, seg=10, broken=(False, False), wob=.03)
    o = mesh_of(bm, pid + '_H', wm)
    pad = K.hewn_box(pid + '_Pad', (-L_ / 2 + hl + (L_ - hl) / 2, 0, 0), (L_ - hl, .065, .035 if P.get('flat') else .05), wm, wob=.4)
    Q.apply_all(pad); bpy.ops.object.transform_apply(location=True); pad.data.materials.clear(); pad.data.materials.append(wm)
    o = Q.join([o, pad], pid + '_M'); bpy.ops.object.transform_apply(location=True)
    for v in o.data.vertices: v.co.z += .035
    o.data.update()
    cols = Q.collision([o], pid, faces=40)
    Q.decimate(o, min(1, 900 / Q.tris(o))); Q.uv_unwrap(o, angle=60); Q.bake(o, os.path.join(d, 'Textures', pid), 512, off=(P['seed'] % 13, 2, 0))
    Ls = Q.lods(o, pid)
    Q.export(d, pid, {'name_zh': P['zh'], 'package': PKG, 'size_m': {'length': L_}, 'texture_resolution_px': {f'{pid}_*.png': [512, 512]}}, Ls, cols, blend_dir=os.path.join(OUT, '_blend'))


def basin(pid, P, d):
    rr = random.Random(P['seed']); wm = K.old_wood(pid + '_Proc', axis='Z', cols=CFG.get('wcols', K.WOOD_GREY), crack=.8)
    R, H = P.get('R', .3), P.get('H', .2)
    polish_band(wm, 'Z', H * .5, H * .66, CFG.get('scale', (.3, .29, .26)), .8, inner=True)              # pale scale line inside
    polish_band(wm, 'Z', .01, H * .5, (.07, .06, .045), .35, inner=True)                                  # dark wet inner bottom
    bpy.ops.mesh.primitive_cylinder_add(radius=R, depth=H, vertices=40, location=(0, 0, H / 2)); o = bpy.context.object
    bpy.ops.object.transform_apply(location=True)                     # object z = 0..H so the inner bands line up
    sv = o.modifiers.new('sol', 'SOLIDIFY'); sv.thickness = .022
    bm = bmesh.new(); bm.from_mesh(o.data)
    top = [f for f in bm.faces if f.normal.z > .9 and f.calc_center_median().z > H / 2 - .001]; bmesh.ops.delete(bm, geom=top, context='FACES')
    for v in bm.verts:                                        # staves: slight bulge + per-stave jitter
        a = math.atan2(v.co.y, v.co.x); st = int((a + math.pi) / (2 * math.pi) * 20)
        k = 1 + .04 * math.sin(math.pi * v.co.z / H) + .006 * random.Random(st).uniform(-1, 1)
        v.co.x *= k; v.co.y *= k
    bm.to_mesh(o.data); bm.free(); bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='sol')
    o.data.materials.append(wm); parts = [o]
    bmb = bmesh.new()
    for zz in (H * .25, H * .78):                             # two bamboo/iron hoops
        pts = [Vector(((R * (1 + .04 * math.sin(math.pi * zz / H)) + .008) * math.cos(t / 48 * 6.283), (R * (1 + .04 * math.sin(math.pi * zz / H)) + .008) * math.sin(t / 48 * 6.283), zz)) for t in range(49)]
        tube(bmb, pts, [.008] * 49, rr, seg=6, broken=(False, False), wob=.01)
    hp = mesh_of(bmb, pid + '_Hoops', iron_mat(pid + '_IronProc'))
    cols = Q.collision([o], pid, faces=60)
    b1 = bake_group([o], pid, 'Wood', 512, 1500, d, P['seed']); b2 = bake_group([hp], pid, 'Iron', 128, 500, d, P['seed'])
    o = Q.join([b1, b2], pid); Ls = Q.lods(o, pid)
    Q.export(d, pid, {'name_zh': P['zh'], 'package': PKG, 'size_m': {'diameter': 2 * R, 'height': H}, 'materials': ['Wood', 'Iron'],
                      'texture_resolution_px': {f'{pid}_Wood_*.png': [512, 512], f'{pid}_Iron_*.png': [128, 128]}}, Ls, cols, blend_dir=os.path.join(OUT, '_blend'))


PIECES = {
    'QW01_Single': (bridge, dict(zh='石板小橋 單跨（2.5 m、兩塊長石板並排）', seed=1101, span=2.5)),
    'QW01_Double': (bridge, dict(zh='石板小橋 雙跨（5 m、中間一個石墩）', seed=1117, span=5.0, pier=True)),
    'QW01_Broken': (bridge, dict(zh='石板小橋 斷了一塊（一塊石板從中間斷開往下歪）', seed=1129, span=2.5, broken=True)),
    'QW02_Set_A': (stepping, dict(zh='溪中踏腳石 A（7 塊、直直過溪）', seed=1201, n=7)),
    'QW02_Set_B': (stepping, dict(zh='溪中踏腳石 B（8 塊、微微彎）', seed=1217, n=8, curve=.35)),
    'QW02_Set_C': (stepping, dict(zh='溪中踏腳石 C（9 塊、彎得多）', seed=1229, n=9, curve=-.6)),
    'QW03_Straight': (washing, dict(zh='洗衣石埠 直下（四級石階正對溪、旁邊搗衣石板）', seed=1301, W=1.8)),
    'QW03_Side': (washing, dict(zh='洗衣石埠 側下（石階順著岸邊往下、搗衣石板在末端）', seed=1319, W=1.6, side=True)),
    'QW03_Mallet_A': (mallet, dict(zh='搗衣木槌 A（扁頭）', seed=1331, L=.5, flat=True)),
    'QW03_Mallet_B': (mallet, dict(zh='搗衣木槌 B（方頭、短）', seed=1343, L=.42)),
    'QW03_Basin_A': (basin, dict(zh='木盆 A（大、淺）', seed=1351, R=.32, H=.18)),
    'QW03_Basin_B': (basin, dict(zh='木盆 B（小、深）', seed=1367, R=.24, H=.22)),
}

for pid, (fn, P) in PIECES.items():
    if ONLY and pid not in ONLY: continue
    d = os.path.join(OUT, pid)
    if os.path.exists(os.path.join(d, f'{pid}_{Q.VER}.fbx')) and not FORCE: print('SKIP', pid); continue
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.world = bpy.data.worlds.new('W')
    fn(pid, P, d)
print('QW123 BUILD DONE')

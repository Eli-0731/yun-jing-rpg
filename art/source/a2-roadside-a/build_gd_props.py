# A2 props (A, Johnnnny0823) - docs/execution/2026-12-21/A-96h-john.md: GD31 tea stove set, GD32 tea table and bowls,
#   GD36 shrine offerings, GD38 roadside bench + carrying-pole rack. Pottery / stove / soot follow the core ST10 tea set
#   (clay, celadon crackle, unglazed foot, soot round the mouth); copper follows the ST11 bronze (patina in hollows, rubbed
#   bright on edges); wood is old wood (K.old_wood via M.wood).
#   blender -b --factory-startup -P build_gd_props.py -- <kit> <qs01 common> <qm common> <out> [ID ...] [--force]
import bpy, bmesh, sys, os, math, json, random
from mathutils import Vector, Matrix, noise
AV = sys.argv[sys.argv.index('--') + 1:]
KIT, COM, QMC, OUT = AV[:4]; ONLY = [a for a in AV[4:] if not a.startswith('--')]; FORCE = '--force' in AV
for p in (KIT, COM, QMC, os.path.dirname(os.path.abspath(__file__))): sys.path.insert(0, p)
import ct_mats as K, qs_common as Q, look_v2 as V
import qm_common as M
import a2_common as A2
from qm_common import band, ocomp, lay, wet, fix, tv, mesh_of, setmat
M.PKG = 'docs/execution/2026-12-21/A-96h-john.md'


def bake(objs, pid, nm, tex, tgt, d, P, angle=60): return M.bake_group(objs, pid, nm, tex, tgt, d, P['seed'], angle)


def M_box(pid, nm, c, s, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c, rotation=rot); o = bpy.context.object; o.name = f'{pid}_Collision_{nm}'; o.scale = s; Q.apply_all(o); return o


# ---------------- geometry ----------------
def lathe(name, prof, mat, n=40, rfn=None):
    """core ST10 lathe: prof [(r, z)] from the outer foot up and back down the inside; r=0 points become one vertex.
    rfn(a, z, r) -> r for lumps. Stores the local height as attribute 'lz' (glaze foot / soot masks survive placement)."""
    b = bmesh.new(); rings = []
    for r, z in prof:
        if r < 1e-5: rings.append([b.verts.new((0, 0, z))]); continue
        ring = []
        for k in range(n):
            a = 2 * math.pi * k / n; rr_ = rfn(a, z, r) if rfn else r
            ring.append(b.verts.new((rr_ * math.cos(a), rr_ * math.sin(a), z)))
        rings.append(ring)
    for a_, c_ in zip(rings, rings[1:]):
        if len(a_) == 1 and len(c_) == 1: continue
        for k in range(n):
            if len(a_) == 1: b.faces.new((a_[0], c_[k], c_[(k + 1) % n]))
            elif len(c_) == 1: b.faces.new((a_[k], a_[(k + 1) % n], c_[0]))
            else: b.faces.new((a_[k], a_[(k + 1) % n], c_[(k + 1) % n], c_[k]))
    o = mesh_of(b, name, mat); lz(o); return o


def A2_drop(o): return A2.drop_bits(o)


def lz(o):
    M.set_attr(o, 'lz', [v.co.z for v in o.data.vertices]); return o


def tube_o(name, pts, rad, mat, rr, seg=10, wob=.03, cap=True):
    bm = bmesh.new(); M.tube(bm, [Vector(p) for p in pts], rad, rr, seg=seg, wob=wob, cap=cap); o = mesh_of(bm, name, mat); lz(o); return o


def place(o, loc, rot=(0, 0, 0)):
    o.location = loc; o.rotation_euler = rot; fix(o); return o


def attr(N, L, name):
    a = N.new('ShaderNodeAttribute'); a.attribute_name = name; a.attribute_type = 'GEOMETRY'; return a.outputs['Fac']


# ---------------- materials ----------------
def clay(name, lo, hi, coat=.15, rough=.5):
    """core ST10 clay: two-tone noise, fine grains, rubbed-light edges"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    c = K.ramp(N, L, K.nz(N, L, 9, 6, .6, None, ob), [(.3, lo), (.7, hi)])
    c = K.mix(N, L, 1, c, K._grains(N, L, ob, 900, .82, 1.12), 'MULTIPLY')
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, N.new('ShaderNodeNewGeometry').outputs['Pointiness'], .5, .56), .5), c, tuple(v * 1.35 for v in hi))
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = rough
    B.inputs['Coat Weight'].default_value = coat; B.inputs['Coat Roughness'].default_value = .4
    L.new(K.bump(N, L, K.nz(N, L, 260, 3, .6, None, ob), .15, .0006), B.inputs['Normal']); return m


def glaze(name, lo, hi, foot=.012, crackle=.45, pool=(.0, .0, .0), body=(.30, .22, .15), drip=True):
    """coarse glaze: uneven tone (two big noises), glaze pooling darker low down, fine crackle, drips stopping short of a
    bare clay foot (local height 'lz'), slightly matt where the glaze runs thin over edges"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    z = attr(N, L, 'lz')
    c = K.ramp(N, L, K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', K.nz(N, L, 5, 4, .6, None, ob), .6), K.mth(N, L, 'MULTIPLY', K.nz(N, L, 22, 3, .6, None, ob), .4)), [(.32, lo), (.68, hi)])
    vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 140; L.new(ob, vo.inputs['Vector'])
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, vo.outputs['Distance'], .0, .03)), crackle), c, tuple(v * .45 for v in lo))
    edge = K.mask(N, L, N.new('ShaderNodeNewGeometry').outputs['Pointiness'], .52, .6)
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', edge, .55), c, body)                                      # glaze thin on rims: body shows through
    dr = K.mth(N, L, 'ADD', z, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 1, 3, .5, (30, 30, 1), ob), .012 if drip else .002))
    ft = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, dr, foot, foot + .006))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, dr, foot + .004, foot + .016), K.mth(N, L, 'SUBTRACT', 1, ft)), c, tuple(v * .6 for v in lo))  # pooled glaze line above the foot
    c = K.mix(N, L, ft, c, body)
    L.new(c, B.inputs['Base Color']); L.new(K.mix(N, L, ft, (.14, .14, .14), (.85, .85, .85)), B.inputs['Roughness'])
    L.new(K.bump(N, L, K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, vo.outputs['Distance'], .0, .03)), .1, .0004), B.inputs['Normal']); return m


def soot(m, top_z, mouth=None, amt=.9):
    """core soot_stove: blackened round the top rim (lz above top_z) and round the fire mouth (mouth = (y_front, half_w, z_top))"""
    N, L, B = M.bsdf(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']; z = attr(N, L, 'lz'); x, y, _ = ocomp(N, L)
    so = K.mask(N, L, K.mth(N, L, 'ADD', z, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 18, 4, .6, None, ob), .05)), top_z - .04, top_z + .01)
    if mouth:
        yf, hw, zt = mouth
        fr = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, y, yf, yf + .06)),
                   K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ABSOLUTE', x), hw, hw + .05)),
                         K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', z, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 14, 4, .6, None, ob), .05)), zt, zt + .09))))
        so = K.mth(N, L, 'MAXIMUM', so, fr)
    lay(m, K.mth(N, L, 'MULTIPLY', so, amt), (.025, .02, .017), rough=.9)
    vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 9; L.new(ob, vo.inputs['Vector'])
    cr = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, vo.outputs['Distance'], 0, .012)), K.mask(N, L, K.nz(N, L, 4, 3, .5, None, ob), .55, .62))
    lay(m, K.mth(N, L, 'MULTIPLY', cr, .8), (.05, .035, .025), bump=(K.mth(N, L, 'SUBTRACT', 1, cr), .5, .002))
    return m


def soot_low(m, zmax, amt=.85):
    """pot / kettle bottoms blackened by the fire (lz below zmax, ragged edge)"""
    N, L, B = M.bsdf(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']; z = attr(N, L, 'lz')
    f = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', z, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 12, 4, .6, None, ob), .03)), zmax - .015, zmax + .02))
    lay(m, K.mth(N, L, 'MULTIPLY', f, amt), (.02, .017, .015), rough=.85); return m


def copper(name):
    """ST11 bronze recoloured: rubbed copper on raised edges, dark brown oxide on the body, green-grey patina in hollows"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    pt = N.new('ShaderNodeNewGeometry').outputs['Pointiness']
    rub = K.mask(N, L, K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', K.nz(N, L, 7, 6, .65, None, ob), .5), K.mth(N, L, 'MULTIPLY', pt, 1.2)), .93, 1.03)
    hol = K.mask(N, L, K.mth(N, L, 'ADD', K.nz(N, L, 9, 6, .65, None, ob), K.mth(N, L, 'MULTIPLY', pt, -1.2)), -.25, -.08)
    c = K.ramp(N, L, K.nz(N, L, 14, 5, .6, None, ob), [(.3, (.1, .055, .032)), (.7, (.21, .11, .055))])                      # oxide
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', hol, .8), c, (.12, .17, .13))
    c = K.mix(N, L, rub, c, (.55, .27, .12))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 3, 4, .6, None, ob), .5, .62), .5), c, (.32, .16, .075))   # handled patches, warmer
    L.new(c, B.inputs['Base Color']); L.new(K.mix(N, L, rub, (.62, .62, .62), (.3, .3, .3)), B.inputs['Roughness'])
    B.inputs['Metallic'].default_value = .35                          # a linked Metallic bakes the albedo black (bake_set only zeroes the default)
    L.new(K.bump(N, L, K.nz(N, L, 60, 4, .6, None, ob), .3, .001), B.inputs['Normal']); return m


def flat(name, col, rough=.9, bump=0.):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    L.new(K.ramp(N, L, K.nz(N, L, 30, 4, .6, None, ob), [(.3, tuple(v * .7 for v in col)), (.7, tuple(v * 1.2 for v in col))]), B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = rough
    if bump: L.new(K.bump(N, L, K.nz(N, L, 90, 4, .6, None, ob), .4, bump), B.inputs['Normal'])
    return m


def cloth(name, base=(.30, .06, .05), fade=(.42, .22, .17)):
    """faded red cotton: sun-faded patches, plain-weave threads in the bump, grime at the edges that touch the ground"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    x, y, z = ocomp(N, L)
    wa = K.mth(N, L, 'ABSOLUTE', K.mth(N, L, 'SINE', K.mth(N, L, 'MULTIPLY', x, 700)))
    wb = K.mth(N, L, 'ABSOLUTE', K.mth(N, L, 'SINE', K.mth(N, L, 'MULTIPLY', y, 700)))
    h = K.mth(N, L, 'MAXIMUM', wa, wb)
    c = K.ramp(N, L, K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', K.nz(N, L, 3, 4, .6, None, ob), .7), K.mth(N, L, 'MULTIPLY', K.nz(N, L, 14, 3, .6, None, ob), .3)), [(.35, base), (.75, fade)])
    c = K.mix(N, L, 1, c, K.ramp(N, L, h, [(.0, (.8, .8, .8)), (.7, (1, 1, 1))]), 'MULTIPLY')
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .88; B.inputs['Sheen Weight'].default_value = .3
    L.new(K.bump(N, L, h, .35, .0008), B.inputs['Normal'])
    lay(m, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, z, .004, .02)), M.broken(N, L, 1.0, 9, .35)), (.07, .05, .035))   # ground grime
    return m


def orange_mat(name):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    c = K.ramp(N, L, K.nz(N, L, 6, 4, .6, None, ob), [(.3, (.42, .13, .015)), (.7, (.62, .24, .025))])
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 40, 3, .6, None, ob), .62, .7), .6), c, (.18, .09, .03))   # small dark blemishes
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .45
    L.new(K.bump(N, L, K.nz(N, L, 320, 2, .5, None, ob), .5, .0006), B.inputs['Normal']); return m


# ======================= GD31 tea stove set =======================
def tea_stove(pid, P, d):
    """three-view GD31 option4: a hand-plastered mud stove (lumpy, arched fire mouth at the front blackened by smoke, dry
    cracks), a dark-glazed pottery teapot with a bail handle sitting on it, a big old copper kettle beside it on the ground,
    a bamboo basket of charcoal. front -Y."""
    rr = random.Random(P['seed'])
    sm = clay(pid + '_StoveProc', (.1, .065, .04), (.2, .135, .085), coat=0, rough=.95); soot(sm, .3, (-.2, .055, .15))
    N, L, B = M.bsdf(sm); L.new(K.bump(N, L, K.nz(N, L, 22, 5, .65), .5, .004, B.inputs['Normal'].links[0].from_socket), B.inputs['Normal'])   # hand-smeared mud
    sd = rr.uniform(0, 50)
    lump = lambda a, z, r: r * (1 + .035 * noise.noise(Vector((math.cos(a) * 3 + sd, math.sin(a) * 3, z * 9))) + .012 * noise.noise(Vector((math.cos(a) * 14, math.sin(a) * 14 + sd, z * 30))))
    st = lathe(pid + '_Stove', [(.0, 0), (.18, 0), (.186, .03), (.178, .2), (.168, .3), (.15, .325), (.125, .33), (.118, .31), (.13, .2), (.13, .1), (.0, .09)], sm, 48, lump)
    bpy.ops.mesh.primitive_cube_add(size=1); cb = bpy.context.object; cb.scale = (.11, .2, .07); Q.apply_all(cb); cb.location = (0, -.15, .125); M.boolean(st, cb)
    M.cyl(.055, .2, (0, -.15, .16), (math.pi / 2, 0, 0), n=24); cy = bpy.context.object; M.boolean(st, cy)
    M.remesh(st, .006); A2_drop(st)
    for v in st.data.vertices:                                          # plastered by hand: lumps, smears running round
        q = v.co; v.co = q + v.normal * (.007 * noise.noise(Vector((q.x * 14 + sd, q.y * 14, q.z * 5))) + .003 * noise.noise(q * 45))
    setmat(st, sm); lz(st); tv(st, .5)
    chm = flat(pid + '_CharProc', (.025, .022, .02), .92, .0015)
    N, L, B = M.bsdf(chm); lay(chm, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 25, 3, .6), .58, .66), .8), (.32, .3, .28))   # white ash on the coals
    coals = []
    for k in range(14):
        c = K.rock(f'{pid}_Coal{k}', (rr.uniform(.035, .055), rr.uniform(.03, .045), rr.uniform(.022, .032)), chm, seed=rr.randint(1, 999), round_=.4, cuts=4, crack=0, sub=2)
        c.location = (rr.uniform(-.08, .08), rr.uniform(-.09, .08), .1 + rr.uniform(0, .04)); c.rotation_euler = (rr.uniform(0, 1), rr.uniform(0, 1), rr.uniform(0, 3)); fix(c); coals.append(c)
    # teapot with a bail handle, on the stove rim
    pm = glaze(pid + '_PotProc', (.05, .03, .018), (.2, .11, .05), foot=.014, crackle=.25, body=(.24, .16, .1)); soot_low(pm, .045)
    M.bsdf(pm)[2].inputs['Coat Weight'].default_value = 0
    Z0 = .328; pot = lathe(pid + '_Pot', [(.0, 0), (.05, 0), (.056, .006), (.083, .028), (.098, .062), (.094, .095), (.074, .118), (.05, .128), (.05, .136), (.044, .136),
                                          (.044, .126), (.07, .112), (.088, .092), (.092, .062), (.078, .03), (.0, .012)], pm, 40)
    lid = lathe(pid + '_PotLid', [(.0, .13), (.047, .13), (.047, .134), (.036, .143), (.014, .147), (.012, .152), (.016, .16), (.01, .166), (.0, .167)], pm, 32)
    spt = tube_o(pid + '_PotSpout', [(.08 + .011 * i, 0, .045 + .007 * i + .0012 * i * i) for i in range(9)], [.016 - .0011 * i for i in range(9)], pm, rr, 12, .02)
    bail = tube_o(pid + '_PotBail', [(.085 * math.cos(a), 0, .118 + .1 * math.sin(a)) for a in [math.pi * k / 18 for k in range(19)]], .0065, pm, rr, 8, .04)
    lugs = [tube_o(pid + f'_Lug{s}', [(s * .072, 0, .108), (s * .085, 0, .122)], .009, pm, rr, 8, .0) for s in (-1, 1)]
    potp = [pot, lid, spt, bail] + lugs
    for o in potp: place(o, (0, 0, Z0), (0, 0, -1.25))
    # copper kettle on the ground
    cm = copper(pid + '_CopperProc'); soot_low(cm, .03, .7)
    KX = -.265; ket = lathe(pid + '_Kettle', [(.0, 0), (.11, 0), (.13, .015), (.142, .05), (.14, .12), (.125, .165), (.09, .19), (.06, .198), (.06, .21), (.054, .21), (.054, .2), (.0, .19)], cm, 48)
    kl = lathe(pid + '_KettleLid', [(.0, .2), (.062, .2), (.062, .205), (.04, .215), (.012, .22), (.012, .228), (.02, .232), (.0, .236)], cm, 32)
    ks = tube_o(pid + '_KettleSpout', [(.12 + .014 * i, 0, .05 + .012 * i + .0015 * i * i) for i in range(9)], [.022 - .0016 * i for i in range(9)], cm, rr, 12, .0)
    kb = tube_o(pid + '_KettleBail', [(.1 * math.cos(a), 0, .17 + .13 * math.sin(a)) for a in [math.pi * k / 20 for k in range(21)]], .0075, cm, rr, 8, .03)
    ketp = [ket, kl, ks, kb]
    for o in ketp: place(o, (KX, .03, 0), (0, 0, 2.6))
    # charcoal basket
    wm = M.weave_mat(pid + '_WeaveProc', scale=190, plane='XZ', grey=.7, moss=0)
    BX = .29; bsk = lathe(pid + '_Basket', [(.0, 0), (.095, 0), (.108, .03), (.115, .17), (.118, .19), (.11, .19), (.107, .17), (.1, .03), (.0, .012)], wm, 40,
                          lambda a, z, r: r * (1 + .025 * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, z * 6)))))
    rim = tube_o(pid + '_BasketRim', [(.116 * math.cos(a), .116 * math.sin(a), .19) for a in [2 * math.pi * k / 40 for k in range(41)]], .008, M.bamboo_mat(pid + '_RimProc'), rr, 8, .05, cap=False)
    for o in (bsk, rim): place(o, (BX, .05, 0), (0, 0, rr.uniform(0, 3)))
    for k in range(16):
        c = K.rock(f'{pid}_BCoal{k}', (rr.uniform(.04, .07), rr.uniform(.03, .05), rr.uniform(.025, .04)), chm, seed=rr.randint(1, 999), round_=.3, cuts=5, crack=0, sub=2)
        a = rr.uniform(0, 6.28); r_ = rr.uniform(0, .08); c.location = (BX + r_ * math.cos(a), .05 + r_ * math.sin(a), .17 + rr.uniform(0, .04) * (1 - r_ / .1))
        c.rotation_euler = (rr.uniform(0, 1), rr.uniform(0, 1), rr.uniform(0, 3)); fix(c); coals.append(c)
    for o in potp + ketp + coals: tv(o, rr.random())
    col = [M_box(pid, 'Stove', (0, 0, .23), (.37, .37, .46)), M_box(pid, 'Kettle', (KX, .03, .12), (.3, .3, .24)), M_box(pid, 'Basket', (BX, .05, .1), (.24, .24, .2))]
    socks = [Q.socket(f'{pid}_Socket_Fire', (0, -.17, .13)), Q.socket(f'{pid}_Socket_Steam', (math.cos(-1.25) * .17, math.sin(-1.25) * .17, Z0 + .11))]
    parts = [bake([st] + coals[:14], pid, 'Stove', 1024, 12000, d, P), bake(potp, pid, 'Pot', 512, 4000, d, P), bake(ketp, pid, 'Copper', 1024, 5000, d, P),
             bake([bsk, rim] + coals[14:], pid, 'Basket', 1024, 4500, d, P)]
    return parts, col, {'size_m': [.8, .42, round(Z0 + .27, 2)], 'front': '-Y (fire mouth)', 'items': ['mud stove', 'teapot with bail handle', 'copper kettle', 'charcoal basket']}, socks


# ======================= GD32 tea table =======================
def tea_table(pid, P, d):
    """three-view GD32 option1: an old square table (three top planks with gaps, aprons and spandrel brackets, low
    stretchers), the top rubbed glossy in the middle with tea rings; a wooden tray with two bowls of tea, two more bowls
    turned upside down beside it. Coarse oatmeal-brown glaze, crackle, bare foot rings."""
    rr = random.Random(P['seed']); TH = .78; T = .9
    wx = M.wood(pid + '_WoodX', 'X', crack=1.4, grey=.45); wz = M.wood(pid + '_WoodZ', 'Z', crack=1.2, grey=.35); wy = M.wood(pid + '_WoodY', 'Y', crack=1.2, grey=.35)
    N, L, B = M.bsdf(wx); x, y, z = ocomp(N, L)
    rings = None
    for cx, cy, r in ((.05, -.22, .045), (-.27, .2, .05), (.28, .24, .044), (.31, -.12, .046), (-.05, .08, .047)):
        rg = band(N, L, M.length2(N, L, x, y, cx, cy), r - .005, r + .002, .004)
        rings = rg if rings is None else K.mth(N, L, 'MAXIMUM', rings, rg)
    top = K.mask(N, L, z, TH - .01, TH)
    lay(wx, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MULTIPLY', rings, top), .9), (.035, .02, .01), rough=.35)
    M.polish(wx, K.mth(N, L, 'MULTIPLY', top, K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, M.length2(N, L, x, y), .15, .42))), .8, (1.25, 1.15, 1.0))
    wood = []
    for k in range(3):
        w_ = T / 3 - .006; wood.append(K.hewn_box(f'{pid}_Top{k}', (-T / 2 + (k + .5) * T / 3, 0, TH - .022), (w_, T, .044), wy, wob=.25))
    LG = .068; inset = .04
    for sx in (-1, 1):
        for sy in (-1, 1):
            wood.append(K.hewn_box(f'{pid}_Leg{sx}{sy}', (sx * (T / 2 - inset - LG / 2), sy * (T / 2 - inset - LG / 2), (TH - .044) / 2), (LG, LG, TH - .044), wz, wob=.3))
    ia = T / 2 - inset - LG / 2
    for s in (-1, 1):
        wood.append(K.hewn_box(f'{pid}_ApX{s}', (0, s * ia, TH - .044 - .045), (2 * ia - LG, .024, .09), wx, wob=.25))
        wood.append(K.hewn_box(f'{pid}_ApY{s}', (s * ia, 0, TH - .044 - .045), (.024, 2 * ia - LG, .09), wy, wob=.25))
        wood.append(K.hewn_box(f'{pid}_StX{s}', (0, s * ia, .16), (2 * ia - LG, .03, .035), wx, wob=.35))
        wood.append(K.hewn_box(f'{pid}_StY{s}', (s * ia, 0, .2), (.03, 2 * ia - LG, .035), wy, wob=.35))
        for t in (-1, 1):                                                 # spandrel brackets under the aprons
            ab = TH - .044 - .09                                          # apron bottom: a 45-degree brace from the leg up to the apron
            wood.append(K.hewn_box(f'{pid}_BrX{s}{t}', (t * (ia - LG / 2 - .03), s * ia, ab - .03), (.1, .02, .025), wx, (0, t * .785, 0), .15))
            wood.append(K.hewn_box(f'{pid}_BrY{s}{t}', (s * ia, t * (ia - LG / 2 - .03), ab - .03), (.02, .1, .025), wy, (-t * .785, 0, 0), .15))
    tw = M.wood(pid + '_TrayWood', 'X', cols=K.WOOD_DARK, crack=1.0, grey=.2)
    TX, TY = -.1, .1
    tray = [K.hewn_box(f'{pid}_Tray', (TX, TY, TH + .011), (.4, .27, .022), tw, wob=.2)]
    for xx in (-.19, .19): tray.append(K.hewn_box(f'{pid}_TRimX', (TX + xx, TY, TH + .03), (.02, .27, .02), tw, wob=.2))
    for yy in (-.125, .125): tray.append(K.hewn_box(f'{pid}_TRimY', (TX, TY + yy, TH + .03), (.4, .018, .02), tw, wob=.2))
    gm = glaze(pid + '_GlazeProc', (.18, .11, .06), (.4, .28, .16), foot=.013, crackle=.4, body=(.33, .23, .15))
    tea = flat(pid + '_TeaProc', (.09, .04, .012), .04)
    bowl = [(.0, 0), (.032, 0), (.034, .012), (.03, .014), (.044, .022), (.062, .048), (.068, .066), (.065, .068), (.06, .052), (.042, .028), (.0, .02)]
    pots = []; teas = []
    for bx, by, up in ((TX - .09, TY + .01, True), (TX + .08, TY - .03, True), (.27, -.13, False), (.31, .02, False)):
        o = lathe(f'{pid}_Bowl', bowl, gm, 40)
        if up:
            place(o, (bx, by, TH + .022), (0, 0, rr.uniform(0, 6)))
            bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=32, radius=.054); t_ = mesh_of(bm, f'{pid}_Tea', tea)
            place(t_, (bx, by, TH + .022 + .056)); teas.append(t_)
        else: place(o, (bx, by, TH + .068), (math.pi + rr.uniform(-.03, .03), 0, rr.uniform(0, 6)))
        pots.append(o)
    for o in wood + tray: fix(o); tv(o, rr.random())
    col = [M_box(pid, 'Top', (0, 0, TH - .022), (T, T, .044))] + [M_box(pid, f'Leg{i}', (sx * ia, sy * ia, (TH - .044) / 2), (LG, LG, TH - .044)) for i, (sx, sy) in enumerate(((-1, -1), (-1, 1), (1, -1), (1, 1)))]
    socks = [Q.socket(f'{pid}_Socket_TableTop', (0, 0, TH))]
    parts = [bake(wood + tray, pid, 'Wood', 2048, 9000, d, P, 66), bake(pots, pid, 'Pottery', 1024, 5000, d, P), bake(teas, pid, 'Tea', 64, 200, d, P)]
    return parts, col, {'size_m': [T, T, round(TH + .07, 2)], 'table_top_z_m': TH, 'bowls': '2 with tea on the tray, 2 upside down'}, socks


# ======================= GD36 shrine offerings =======================
def offerings(pid, P, d):
    """three-view GD36 option4 (offerings only - the shrine is FS01): a faded red cloth runner laid on the ground with
    folds and a bunched end, a small stone censer full of ash with burnt-down incense sticks, a glazed dish with three
    oranges, two small white wine cups. Goes in front of FS01; front -Y."""
    rr = random.Random(P['seed'])
    cm = cloth(pid + '_ClothProc', (.2, .035, .03), (.34, .13, .1))
    nx, ny, LX, LY = 70, 22, .74, .22; bm = bmesh.new(); grid = []
    for i in range(nx + 1):
        row = []
        for j in range(ny + 1):
            u, v = i / nx, j / ny; xx = -LX / 2 + LX * u; yy = -LY / 2 + LY * v
            if i == 0 or i == nx: yy += .008 * noise.noise(Vector((u * 9, v * 40, 3)))               # frayed, uneven ends
            zz = .003 + .006 * max(0, math.sin(u * 23 + .7 * math.sin(v * 5))) * (.5 + .5 * noise.noise(Vector((u * 6, v * 3, 1))))
            if u > .82:                                                                              # bunched right end
                f = (u - .82) / .18; zz += .028 * f * max(0, math.sin(v * 9 + u * 30)) + .01 * f; xx -= .05 * f * f
            row.append(bm.verts.new((xx, yy, zz)))
        grid.append(row)
    for i in range(nx):
        for j in range(ny): bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    cl = mesh_of(bm, pid + '_Cloth', cm); sol = cl.modifiers.new('s', 'SOLIDIFY'); sol.thickness = .003; sol.offset = -1; Q.sel(cl); bpy.ops.object.modifier_apply(modifier='s')
    cl.rotation_euler.z = rr.uniform(-.04, .04); fix(cl); tv(cl, .5)
    zc = lambda x_: .006                                                                             # items sit on the cloth
    # stone censer
    sm = M.granite(pid + '_StoneProc', moss=.2, reach=.03, lich=.2); M.mud_stain(sm, .02, .5)
    cz = zc(0); cen = lathe(pid + '_Censer', [(.0, .0), (.07, .0), (.072, .012), (.085, .03), (.092, .065), (.098, .075), (.098, .085), (.086, .085), (.082, .07), (.0, .058)], sm, 40,
                            lambda a, z, r: r * (1 + .015 * noise.noise(Vector((math.cos(a) * 4, math.sin(a) * 4, z * 20)))))
    feet = [lathe(pid + f'_Foot{k}', [(.0, -.012), (.016, -.012), (.019, .0), (.0, .004)], sm, 12) for k in range(3)]
    for k, f in enumerate(feet): f.location = (.055 * math.cos(2.09 * k + .5), .055 * math.sin(2.09 * k + .5), .012)
    stone = [cen] + feet
    for o in stone: o.location = (o.location.x, o.location.y + .045, o.location.z + cz + .012); fix(o); tv(o, rr.random())
    ash = flat(pid + '_AshProc', (.2, .19, .18), .95, .0012)
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=32, radius=.083); asho = mesh_of(bm, pid + '_Ash', ash)
    for v in asho.data.vertices: v.co.z += .004 * noise.noise(Vector((v.co.x * 60, v.co.y * 60, 2)))
    place(asho, (0, .045, cz + .012 + .074))
    stick = flat(pid + '_StickProc', (.22, .06, .04), .8); burnt = flat(pid + '_BurntProc', (.08, .075, .07), .95)
    inc = []
    for k in range(5):
        a = rr.uniform(0, 6.28); r_ = rr.uniform(0, .045); h = rr.uniform(.06, .17); tl = (rr.uniform(-.12, .12), rr.uniform(-.12, .12))
        base = Vector((r_ * math.cos(a), .045 + r_ * math.sin(a), cz + .08)); dirv = Vector((math.sin(tl[1]), -math.sin(tl[0]), 1)).normalized()
        inc.append(place(tube_o(f'{pid}_Inc{k}', [base, base + dirv * h], .0015, stick, rr, 6, .0), (0, 0, 0)))
        inc.append(place(tube_o(f'{pid}_IncTip{k}', [base + dirv * h, base + dirv * (h + .008)], [.0017, .0012], burnt, rr, 6, .0), (0, 0, 0)))
    for k in range(4):                                                  # old stubs burnt right down
        a = rr.uniform(0, 6.28); r_ = rr.uniform(.01, .06); base = Vector((r_ * math.cos(a), .045 + r_ * math.sin(a), cz + .082)); h = rr.uniform(.008, .025)
        inc.append(place(tube_o(f'{pid}_Stub{k}', [base, base + Vector((rr.uniform(-.004, .004), rr.uniform(-.004, .004), h))], .0015, burnt, rr, 6, .0), (0, 0, 0)))
    # dish + oranges, cups
    gm = glaze(pid + '_DishProc', (.24, .27, .22), (.38, .4, .33), foot=.006, crackle=.5, body=(.33, .25, .17))
    DX = -.2; dish = lathe(pid + '_Dish', [(.0, 0), (.05, 0), (.052, .006), (.048, .008), (.09, .018), (.112, .03), (.109, .032), (.088, .022), (.0, .012)], gm, 48)
    place(dish, (DX, 0, cz)); om = orange_mat(pid + '_OrangeProc'); fruit = []
    for k, (ox, oy, oz) in enumerate(((-.033, -.01, .012 + .034), (.034, .006, .012 + .034), (0, -.002, .012 + .034 + .052))):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, radius=.036); o = bpy.context.object; o.name = f'{pid}_Orange{k}'; o.scale = (1, 1, .9); Q.apply_all(o)
        for v in o.data.vertices: v.co *= 1 + .015 * noise.noise(v.co * 40 + Vector((k, 0, 0)))
        setmat(o, om); place(o, (DX + ox, oy, cz + oz), (rr.uniform(-.3, .3), rr.uniform(-.3, .3), rr.uniform(0, 6))); fruit.append(o)
        st_ = tube_o(f'{pid}_Stem{k}', [(0, 0, 0), (.002, 0, .007)], .003, flat(pid + f'_StemProc{k}', (.06, .08, .03), .7), rr, 6, 0)
        place(st_, (DX + ox, oy, cz + oz + .032)); fruit.append(st_)
    wg = glaze(pid + '_CupProc', (.5, .49, .44), (.62, .6, .54), foot=.005, crackle=.55, body=(.38, .3, .22), drip=False)
    cups = []
    for cx_, cy_ in ((.17, -.05), (.25, -.02)):
        c = lathe(f'{pid}_Cup', [(.0, 0), (.014, 0), (.015, .005), (.013, .006), (.022, .012), (.029, .03), (.027, .031), (.02, .013), (.0, .008)], wg, 32)
        place(c, (cx_, cy_, cz), (0, 0, rr.uniform(0, 6))); cups.append(c)
    for o in [dish] + cups + fruit + inc: tv(o, rr.random())
    col = [M_box(pid, 'Censer', (0, .045, .06), (.2, .2, .12)), M_box(pid, 'Dish', (DX, 0, .06), (.23, .23, .12))]
    socks = [Q.socket(f'{pid}_Socket_IncenseSmoke', (0, .045, cz + .25))]
    parts = [bake([cl], pid, 'Cloth', 1024, 4000, d, P), bake(stone + [asho], pid, 'Stone', 512, 3000, d, P), bake([dish] + cups, pid, 'Pottery', 512, 3000, d, P),
             bake(fruit + inc, pid, 'Fruit', 512, 7000, d, P)]
    return parts, col, {'size_m': [.76, .24, .27], 'front': '-Y', 'place': 'on the ground in front of FS01 (the shrine is not part of this set)'}, socks


# ======================= GD38 bench + pole rack =======================
def bench_rack(pid, P, d):
    """three-view GD38 option1: a rough thick plank bench on two slab legs (arch cut in each foot), its top rubbed bright
    where people sit; beside it a rack of two crossed branch legs at each end with a top bar, a split-bamboo carrying pole
    leaning on it and a bamboo rain hat hung from the bar on a cord."""
    rr = random.Random(P['seed'])
    wx = M.wood(pid + '_WoodX', 'X', cols=K.WOOD_GREY, crack=2.2, grey=.7); wz = M.wood(pid + '_WoodZ', 'Z', cols=K.WOOD_GREY, crack=2.0, grey=.6)
    N, L, B = M.bsdf(wx); x, y, z = ocomp(N, L)
    M.polish(wx, K.mth(N, L, 'MULTIPLY', K.mask(N, L, z, .44, .46), K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ABSOLUTE', K.mth(N, L, 'SUBTRACT', x, -.25)), .35, .7))), .7, (1.2, 1.12, 1.0))
    BXc, BL, BH = -.25, 1.55, .46
    wood = [K.hewn_box(f'{pid}_Seat', (BXc, 0, BH - .045), (BL, .3, .09), wx, wob=.6)]
    for s in (-1, 1):
        lg = K.hewn_box(f'{pid}_Leg{s}', (BXc + s * (BL / 2 - .25), 0, (BH - .09) / 2), (.08, .27, BH - .09), wz, wob=.4)
        M.cyl(.07, .2, (BXc + s * (BL / 2 - .25), 0, 0), (0, math.pi / 2, 0), n=24); cy = bpy.context.object; M.boolean(lg, cy); setmat(lg, wz); wood.append(lg)
    gm_ = M.granite(pid + '_ShimProc', moss=.3, reach=.04, lich=.3)
    shim = K.rock(f'{pid}_Shim', (.14, .2, .035), gm_, seed=rr.randint(1, 999), round_=.4, cuts=6, crack=.2, sub=3)
    shim.location = (BXc + (BL / 2 - .25), .0, .012); shim.rotation_euler.z = .3; fix(shim); tv(shim, .4)   # a flat stone shims the short leg
    wood[-1].location.z += .02
    bk = M.wood(pid + '_BranchProc', 'Z', cols=K.WOOD_GREY, crack=1.0, grey=.8); rack = []
    RX, RY, CZ = .78, .24, 1.22
    for sy in (-1, 1):
        for sx in (-1, 1):                                               # two crossed legs per end, crossing at CZ
            p0 = Vector((RX + sx * .2, sy * RY + rr.uniform(-.02, .02), 0)); p1 = Vector((RX - sx * .07, sy * RY, CZ + .17))
            pts = [p0.lerp(p1, t) + Vector((.012 * math.sin(t * 7 + sx), .01 * math.sin(t * 5), 0)) for t in [i / 8 for i in range(9)]]
            rack.append(tube_o(f'{pid}_RLeg{sy}{sx}', pts, [.03 - .008 * i / 8 for i in range(9)], bk, rr, 10, .08))
    rack.append(tube_o(f'{pid}_RBar', [(RX, -RY - .07, CZ + .02), (RX + .01, 0, CZ + .03), (RX, RY + .07, CZ + .02)], .026, M.wood(pid + '_BarProc', 'Y', cols=K.WOOD_GREY, crack=1.0, grey=.8), rr, 10, .06))
    rope = M.rope_mat(pid + '_RopeProc'); ropes = []
    for sy in (-1, 1):                                                   # lashing where the legs cross
        bm = bmesh.new(); M.coil(bm, Vector((RX, sy * RY, CZ - .01)), Vector((0, 1, 0)), .04, -.025, .025, 4, rr); ropes.append(mesh_of(bm, f'{pid}_Lash{sy}', rope))
    bam = M.bamboo_mat(pid + '_PoleProc', lo=(.09, .075, .05), hi=(.24, .2, .14), moss=.05, grey=.9, axis='Z')
    bm = bmesh.new(); PL, PW, PT = 1.62, .065, .028; n = 24; rows = []
    for i in range(n + 1):                                               # split-bamboo carrying pole: flat strip, bowed, tapered ends, curved back
        t = i / n; w = PW * (1 - .35 * abs(2 * t - 1) ** 3); bow = .03 * math.sin(math.pi * t)
        ring = []
        for k in range(10):
            a = math.pi * k / 9; ring.append(Vector((w / 2 * math.cos(a), bow + PT * math.sin(a) * .9, t * PL)))
        rows.append([bm.verts.new(v) for v in ring])
    for i in range(n):
        for k in range(9): bm.faces.new((rows[i][k], rows[i][k + 1], rows[i + 1][k + 1], rows[i + 1][k]))
    for r_ in (rows[0], rows[-1]): bm.faces.new(r_)
    pole = mesh_of(bm, f'{pid}_Pole', bam); lz(pole)
    ang = math.atan2(.36, CZ + .04); pole.location = (RX - .36 - .02, -RY - .11, 0); pole.rotation_euler = (0, ang, 0); fix(pole)
    hm = M.weave_mat(pid + '_HatProc', scale=230, plane='XY', grey=.65, moss=.05)
    hat = lathe(f'{pid}_Hat', [(.0, .13), (.03, .125), (.12, .07), (.24, .012), (.255, .0), (.25, -.006), (.235, .004), (.12, .062), (.03, .117), (.0, .122)], hm, 56,
                lambda a, z, r: r * (1 + .01 * noise.noise(Vector((math.cos(a) * 3, math.sin(a) * 3, 1)))))
    hr = tube_o(f'{pid}_HatRim', [(.252 * math.cos(a), .252 * math.sin(a), .0) for a in [2 * math.pi * k / 56 for k in range(57)]], .007, M.bamboo_mat(pid + '_HRimProc'), rr, 8, .05, cap=False)
    hz = CZ - .3
    for o in (hat, hr): place(o, (RX + .02, RY + .1, hz), (-(math.pi / 2 - .2), 0, .1))   # hangs outside the end, crown against the legs
    ropes.append(tube_o(f'{pid}_HatCord', [(RX + .01, RY + .07, CZ + .045), (RX + .02, RY + .12, CZ - .02), (RX + .02, RY + .14, hz + .2)], .004, rope, rr, 6, .1))
    for o in wood: fix(o); tv(o, rr.random())
    for o in rack + ropes: tv(o, rr.random())
    col = [M_box(pid, 'Bench', (BXc, 0, BH / 2), (BL, .3, BH)), M_box(pid, 'Rack', (RX, 0, (CZ + .2) / 2), (.45, 2 * RY + .1, CZ + .2))]
    socks = [Q.socket(f'{pid}_Socket_Sit{k}', (BXc + o_, 0, BH)) for k, o_ in enumerate((-.4, .4))]
    parts = [bake(wood + [shim], pid, 'Bench', 2048, 6500, d, P, 66), bake(rack, pid, 'Rack', 1024, 4000, d, P), bake([pole], pid, 'Pole', 512, 800, d, P),
             bake([hat, hr], pid, 'Hat', 1024, 3000, d, P), bake(ropes, pid, 'Rope', 256, 2500, d, P)]
    return parts, col, {'size_m': [round(RX + .25 - (BXc - BL / 2), 2), .62, round(CZ + .2, 2)], 'seat_height_m': BH, 'front': '-Y'}, socks


PIECES = {
    'GD31_TeaStove': (tea_stove, dict(zh='茶爐組（泥糊風爐、提梁陶壺、銅水壺、木炭竹簍）', seed=3101)),
    'GD32_TeaTable': (tea_table, dict(zh='茶桌茶碗（舊方桌、木茶盤、四個粗陶茶碗兩個倒扣）', seed=3201)),
    'GD36_Offerings': (offerings, dict(zh='土地祠供品（褪色紅布、石香爐燒剩的香、三顆橘子、兩個小酒杯）', seed=3601)),
    'GD38_BenchRack': (bench_rack, dict(zh='歇腳條凳＋扁擔架（粗木條凳、交叉木腳架、竹扁擔、斗笠）', seed=3801)),
}
A2.run2(PIECES, ONLY, FORCE, OUT, 'A2_RoadOutsideVillage')
print('GD PROPS BUILD DONE')

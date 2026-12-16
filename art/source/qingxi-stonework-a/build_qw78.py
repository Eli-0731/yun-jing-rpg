# QW07 stone roller, QW08 stone trough (A, Johnnnny0823) - docs/execution/2026-12-12/A-104h-creek-stonework.md batch 3.
#   QW07: stone drum 0.7 m long, 0.4 m diameter, straight chiselled grooves along its length. Framed (two old timber uprights on sole
#         plates, cross rail, wooden axle; ring round the axle hole worn black) and Alone (a single roller lying on its side on the ground - v002c review, never upright).
#   QW08: one block hollowed out, 1.5 x 0.5 x 0.5 m; inner walls with a scale line and green below it; rim worn round.
#         Full (sample), Cracked (a crack across one wall, the ground under it wet), Spout (a notch cut in one end to let water out).
#   blender -b --factory-startup -P build_qw78.py -- <kit> <common> <out> [ID ...] [--force] [--cfg=json]
import bpy, bmesh, sys, os, math, json, random
from mathutils import Vector, noise
AV = sys.argv[sys.argv.index('--') + 1:]
KIT, COM, OUT = AV[:3]; ONLY = [a for a in AV[3:] if not a.startswith('--')]; FORCE = '--force' in AV
CFG = json.loads(next((a[6:] for a in AV if a.startswith('--cfg=')), '{}'))
sys.path.insert(0, KIT); sys.path.insert(0, COM)
import ct_mats as K, qs_common as Q
import look_v2 as V
src = open(os.path.join(COM, 'build_qr0708.py'), encoding='utf-8').read()
NEW_STONE = None
exec(src[src.index('def mesh_of('):src.index('def rammer_stone(')])          # mesh_of, iron_mat, bake_group ...
PKG = 'docs/execution/2026-12-12/A-104h-creek-stonework.md'


def place(o, loc, rot=(0, 0, 0)):
    o.location = loc; o.rotation_euler = rot; Q.apply_all(o); bpy.ops.object.transform_apply(location=True); return o


def roller_mesh(name, mat, rr, L=.7, R=.2, grooves=12):            # core v002 (12/17): fewer, shallower grooves - 18-20 deep ones read as a bundle of logs
    bpy.ops.mesh.primitive_cylinder_add(vertices=grooves * 8, radius=R, depth=L); o = bpy.context.object; o.name = name
    md = o.modifiers.new('b', 'BEVEL'); md.width = .025; md.segments = 2; md.limit_method = 'ANGLE'; md.angle_limit = math.radians(50)
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='b')
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs((e.verts[0].co - e.verts[1].co).normalized().z) > .95], cuts=8, use_grid_fill=False)
    sd = rr.uniform(0, 50)
    for v in bm.verts:
        r = math.hypot(v.co.x, v.co.y)
        if r > R * .8:
            a = math.atan2(v.co.y, v.co.x); g = (a / (2 * math.pi) * grooves) % 1
            groove = .018 * max(0, 1 - abs(g - .5) / .22) ** .9                # v002d review: deep V groove; ribs keep a worn, rounded crest
            groove += .004 * (abs(g - .5) / .5) ** 2
            wob = .006 * noise.noise(Vector((a * 3, v.co.z * 6, sd))) + .004 * noise.noise(v.co * 25)
            k = (r - groove + wob) / r; v.co.x *= k; v.co.y *= k
        else:
            v.co.z += .004 * noise.noise(v.co * 20)
    bm.to_mesh(o.data); bm.free(); o.data.materials.append(mat); return o


def roller_stone_mat(name):
    m = Q.qs01_stone(name, moss=CFG.get('moss7', .3), reach=.06)          # v002d review: QS01 granite, fine grain (no camouflage blotches)
    N, L = m.node_tree.nodes, m.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    ob = N.new('ShaderNodeTexCoord').outputs['Object']; sp = N.new('ShaderNodeSeparateXYZ'); L.new(ob, sp.inputs[0])
    rad = K.mth(N, L, 'SQRT', K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', sp.outputs['X'], sp.outputs['X']), K.mth(N, L, 'MULTIPLY', sp.outputs['Y'], sp.outputs['Y'])))
    hole = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, rad, .035, .07))                 # axle ring worn black on the end faces
    c = B.inputs['Base Color'].links[0].from_socket
    L.new(K.mix(N, L, K.mth(N, L, 'MULTIPLY', hole, .9), c, (.02, .018, .016)), B.inputs['Base Color']); return m


def roller(pid, P, d):
    rr = random.Random(P['seed']); sm = roller_stone_mat(pid + '_StoneProc'); parts = {}
    st = roller_mesh(pid + '_Roller', sm, rr)
    K.set_tv(st, [.5] * len(st.data.vertices))
    if P.get('framed'):
        # v002b review (three-view option4): two thick square posts + one crossbeam under the roller, axle through the post tops; weathered
        # grey-brown wood with cracks and moss at the feet - not dark and smooth
        bpy.data.objects.remove(st); RL, RR = .8, .29
        st = roller_mesh(pid + '_Roller', sm, rr, L=RL, R=RR, grooves=14); K.set_tv(st, [.5] * len(st.data.vertices))
        wm = K.old_wood(pid + '_WoodProc', axis='Z', cols=CFG.get('wood7', ((.045, .033, .022), (.12, .09, .06), (.22, .17, .11))), crack=1.4)   # core v002: darker warm brown, not birch-white
        K.mossify(wm, CFG.get('wmoss', .2), reach=.15, lichen=.05, col=Q.QS01_MOSS)
        N_, L_ = wm.node_tree.nodes, wm.node_tree.links; B_ = next(n for n in N_ if n.type == 'BSDF_PRINCIPLED')
        foot = K.mth(N_, L_, 'MULTIPLY', K.mth(N_, L_, 'SUBTRACT', 1, K.mask(N_, L_, K.mth(N_, L_, 'ADD', K.obj_z(N_, L_), K.mth(N_, L_, 'MULTIPLY', K.nz(N_, L_, 6, 4, .6), .12)), .08, .3)), K.mask(N_, L_, K.nz(N_, L_, 30, 5, .6), .4, .55))
        L_.new(K.mix(N_, L_, K.mth(N_, L_, 'MULTIPLY', foot, .9), B_.inputs['Base Color'].links[0].from_socket, Q.QS01_MOSS[1]), B_.inputs['Base Color'])   # moss creeping up the post feet
        if B_.inputs['Roughness'].links: L_.new(K.mth(N_, L_, 'MAXIMUM', .78, B_.inputs['Roughness'].links[0].from_socket), B_.inputs['Roughness'])
        else: B_.inputs['Roughness'].default_value = max(.78, B_.inputs['Roughness'].default_value)
        hz = RR + .01                                                         # v002d review: roller on the threshing floor, frame round it
        place(st, (0, 0, hz), (0, math.pi / 2, 0))
        wood = []; ex = RL / 2 + .07; ey = RR + .13; fz = hz + .02
        for sx in (-1, 1):                                                    # both ends: a cross timber with the axle pin through it
            wood.append(place(K.hewn_box(f'{pid}_End{sx}', (0, 0, 0), (.1, 2 * ey + .12, .15), wm, wob=1.0), (sx * ex, 0, fz), (rr.uniform(-.02, .02), 0, rr.uniform(-.02, .02))))
            bpc = bmesh.new(); bmesh.ops.create_cone(bpc, cap_ends=True, segments=12, radius1=.045, radius2=.045, depth=.24)
            for v in bpc.verts: v.co = Vector((v.co.z + sx * (ex - .02), v.co.y, v.co.x + hz))
            wood.append(mesh_of(bpc, f'{pid}_Pin{sx}', wm))                       # axle pin into the end of the roller
            wood.append(place(K.hewn_box(f'{pid}_Wedge{sx}', (0, 0, 0), (.04, .05, .1), wm, wob=.3), (sx * (ex + .08), 0, hz)))
        for sy in (-1, 1):                                                    # side rails joining the two end timbers
            wood.append(place(K.hewn_box(f'{pid}_Rail{sy}', (0, 0, 0), (2 * ex + .2, .1, .12), wm, wob=1.0), (0, sy * ey, fz + .1), (0, 0, rr.uniform(-.015, .015))))
        PL, PZ = CFG.get('pole_len', 1.9), CFG.get('pole_z', .78)               # pull pole (draught pole) forward from the front rail, rising to the yoke
        pitch = math.atan2(PZ - (fz + .1), PL)
        pc = Vector((0, -ey - PL / 2, (fz + .1 + PZ) / 2))
        wood.append(place(K.hewn_box(pid + '_Pole', (0, 0, 0), (.09, PL + .1, .09), wm, wob=1.0), pc, (pitch, 0, 0)))
        wood.append(place(K.hewn_box(pid + '_Yoke', (0, 0, 0), (.7, .08, .08), wm, wob=1.0), (0, -ey - PL + .02, PZ + .02)))
        for sx in (-1, 1):                                                    # two braces from the pole to the front-rail ends
            a_, b_ = Vector((sx * ex * .9, -ey, fz + .1)), Vector((0, -ey - .7, fz + .1 + .7 * math.tan(pitch)))
            m_ = (a_ + b_) / 2; dv = b_ - a_
            br = K.hewn_box(f'{pid}_Brace{sx}', (0, 0, 0), (.06, dv.length, .06), wm, wob=.6)
            wood.append(place(br, m_, (math.atan2(dv.z, math.hypot(dv.x, dv.y)), 0, math.atan2(-dv.x, dv.y))))
        for w in wood: w.data.materials.clear(); w.data.materials.append(wm)
        col = Q.collision(None, pid, hulls=[[st], wood], faces=60)
        parts = [bake_group([st], pid, 'Stone', 1024, 4000, d, P['seed']), bake_group(wood, pid, 'Wood', 1024, 2500, d, P['seed'])]
        size = {'roller_length': RL, 'roller_diameter': 2 * RR, 'frame_x': round(2 * ex + .2, 2), 'frame_y': round(2 * ey + .12, 2), 'pull_pole_m': PL, 'axle_z': round(hz, 2)}
    else:
        place(st, (0, 0, .2 - .012), (rr.uniform(-.3, .3), math.pi / 2, rr.uniform(-.08, .08)))  # v002c review: lying on its side, axis along X, sunk a little into the ground
        col = Q.collision([st], pid, faces=60)
        parts = [bake_group([st], pid, 'Stone', 1024, 4000, d, P['seed'])]
        size = {'roller_length': .7, 'roller_diameter': .4, 'axis': 'X, lying on the ground'}
    o = Q.join(parts, pid); Ls = Q.lods(o, pid)
    Q.export(d, pid, {'name_zh': P['zh'], 'package': PKG, 'slot': 'A1_QingxiVillage_ThreshingFloor', 'size_m': size,
                      'materials': ['Stone', 'Wood'] if P.get('framed') else ['Stone'],
                      'texture_resolution_px': {f'{pid}_Stone_*.png': [1024, 1024]} | ({f'{pid}_Wood_*.png': [1024, 1024]} if P.get('framed') else {})},
             Ls, col, blend_dir=os.path.join(OUT, '_blend'))


def trough_mat(name, scale_z):
    m = Q.qs01_granite(name, moss=CFG.get('moss8', 1.1), reach=.35, lichen=.7)          # v002b: moss + lichen outside
    N, L = m.node_tree.nodes, m.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'Inner'; at.attribute_type = 'GEOMETRY'
    oz = K.obj_z(N, L); wob = K.mth(N, L, 'MULTIPLY', K.nz(N, L, 8, 3, .5), .015)
    zz = K.mth(N, L, 'ADD', oz, wob)
    line = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', K.mask(N, L, zz, scale_z - .03, scale_z - .015), K.mask(N, L, zz, scale_z + .005, scale_z + .02)), at.outputs['Fac'])
    below = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, zz, scale_z - .04, scale_z - .02)), at.outputs['Fac'])
    c = B.inputs['Base Color'].links[0].from_socket
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', below, .85), c, (.035, .055, .028))          # green slime under the water line
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', line, .9), c, (.36, .34, .3))                # pale scale line
    L.new(c, B.inputs['Base Color'])
    r = B.inputs['Roughness'].links[0].from_socket if B.inputs['Roughness'].links else B.inputs['Roughness'].default_value
    L.new(K.mth(N, L, 'SUBTRACT', r, K.mth(N, L, 'MULTIPLY', below, .35)), B.inputs['Roughness']); return m


def water_plane(pid, lx, wy, z):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, z)); o = bpy.context.object; o.name = pid + '_Detail_Water'
    o.scale = (lx, wy, 1); Q.apply_all(o)
    m = bpy.data.materials.new(pid + '_Water'); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = CFG.get('wcol', (.05, .085, .045, 1)); b.inputs['Roughness'].default_value = .05; b.inputs['Alpha'].default_value = .88   # greenish
    try: m.surface_render_method = 'BLENDED'
    except Exception: m.blend_method = 'BLEND'
    o.data.materials.append(m); return o


def floating_leaves(pid, lx, wy, z, rr):
    """a few fallen leaves on the water (review): leaf litter cards clamped inside the trough, flat on the surface"""
    at = os.path.join(OUT, '_shared', 'QS_LeafAtlas.png'); os.makedirs(os.path.dirname(at), exist_ok=True); Q.leaf_atlas(at)
    pts = [(rr.uniform(-lx / 2 + .1, lx / 2 - .1), 0, z) for _ in range(6)]
    o = Q.ground_detail(pid + '_Detail_Leaves', pts, rr, at, leaves=CFG.get('nleaf', 7), tufts=0)
    for v in o.data.vertices:
        v.co.x = max(-lx / 2 + .02, min(lx / 2 - .02, v.co.x)); v.co.y = max(-wy / 2 + .02, min(wy / 2 - .02, v.co.y)); v.co.z = z + .003
    o.data.update(); return o


def trough(pid, P, d):
    rr = random.Random(P['seed']); Lx, Wy, Hz = P.get('L', 1.5), .56, .5; wall, floor = .1, .1; sz = Hz * .68
    mat = trough_mat(pid + '_Proc', sz)
    o = K.cut_stone(pid + '_Block', (Lx, Wy, Hz), mat, seed=rr.randint(1, 999), chip=CFG.get('chip8', .6), res=.025)
    place(o, (0, 0, Hz / 2))
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, floor + Hz)); cav = bpy.context.object; cav.scale = (Lx - 2 * wall, Wy - 2 * wall, 2 * Hz)
    bv = cav.modifiers.new('b', 'BEVEL'); bv.width = .05; bv.segments = 4; bpy.context.view_layer.objects.active = cav; bpy.ops.object.modifier_apply(modifier='b')
    cuts = [cav]
    if P.get('spout'):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(Lx / 2, 0, Hz - .03)); n_ = bpy.context.object; n_.scale = (.3, .09, .1); cuts.append(n_)
    if P.get('crack'):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(.25, -Wy / 2 + wall / 2, Hz / 2 + .05)); c_ = bpy.context.object; c_.scale = (.006, wall * 3, Hz * 1.1)
        c_.rotation_euler = (0, math.radians(12), math.radians(6)); cuts.append(c_)
    for c in cuts:
        md = o.modifiers.new('x', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = c; md.solver = 'EXACT'
        bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='x'); bpy.data.objects.remove(c)
    bv = o.modifiers.new('rim', 'BEVEL'); bv.width = CFG.get('rim', .03); bv.segments = 4; bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(55)
    bv.harden_normals = False; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='rim')   # v002b: rounded rims
    for v in o.data.vertices:                                                 # rim worn round: pull top edge verts down a touch
        if v.co.z > Hz - .035: v.co.z -= .008 * (1 + noise.noise(v.co * 10))
    o.data.update()
    a = o.data.attributes.new('Inner', 'FLOAT', 'POINT')
    for i, v in enumerate(o.data.vertices):
        a.data[i].value = 1.0 if (abs(v.co.x) < Lx / 2 - wall + .01 and abs(v.co.y) < Wy / 2 - wall + .01 and v.co.z > floor - .01) else 0.0
    K.set_tv(o, [.5] * len(o.data.vertices)); parts = [o]
    if P.get('crack'):                                                        # wet ground patch below the crack
        bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=24, radius=1)
        for v in bm.verts:
            ang = math.atan2(v.co.y, v.co.x); r = .3 + .1 * noise.noise(Vector((ang * 2, 0, 3)))
            v.co = Vector((.25 + v.co.x * r * 1.2, -Wy / 2 - .22 + v.co.y * r * .8, .004))
        wmud = bpy.data.materials.new(pid + '_WetProc'); N2, L2, B2 = K.nodes(wmud)
        L2.new(K.ramp(N2, L2, K.nz(N2, L2, 9, 5, .6), [(.3, (.035, .028, .02)), (.7, (.07, .055, .04))]), B2.inputs['Base Color']); B2.inputs['Roughness'].default_value = .4
        wet = mesh_of(bm, pid + '_Wet', wmud)
    col = Q.collision([o], pid, faces=80)
    o.data.materials.clear(); o.data.materials.append(mat)
    Q.decimate(o, min(1, 6000 / Q.tris(o))); Q.uv_unwrap(o, margin=.004, angle=55)
    Q.bake(o, os.path.join(d, 'Textures', pid), 1024, off=(P['seed'] % 37, 3, 0))
    if P.get('crack'): o = Q.join([o, bake_group([wet], pid, 'Wet', 256, 200, d, P['seed'])], pid)
    oo = o; Ls = Q.lods(oo, pid)
    Q.export(d, pid, {'name_zh': P['zh'], 'package': PKG, 'slot': 'A1_QingxiVillage_StoneTrough', 'size_m': {'length': Lx, 'width': Wy, 'height': Hz, 'wall': wall},
                      'water_line_z': round(sz, 2), 'note': 'water surface is <ID>_Detail_Water (alpha blended quad at water_line_z); swap in the shared water material in Unity',
                      'texture_resolution_px': {f'{pid}_{s}.png': [1024, 1024] for s in ('Albedo', 'Normal', 'ORM', 'MaskURP')}},
             Ls, col, details=([water_plane(pid, Lx - 2 * wall - .012, Wy - 2 * wall - .012, sz), floating_leaves(pid, Lx - 2 * wall, Wy - 2 * wall, sz, rr)] if CFG.get('water', 1) else []),
             sockets=[Q.socket('Socket_WaterSurface', (0, 0, sz))], blend_dir=os.path.join(OUT, '_blend'))


PIECES = {
    'QW07_Framed': (roller, dict(zh='石滾（橫躺在地上，四邊木框夾住兩端軸心，前面一根拉桿和軛木）', seed=7011, framed=True)),
    'QW07_Alone': (roller, dict(zh='石滾 單獨一顆（橫躺在曬穀場地上，不是直立）', seed=7027)),
    'QW08_Full': (trough, dict(zh='石水槽 完整（1.5 m）', seed=8011)),
    'QW08_Cracked': (trough, dict(zh='石水槽 裂一道縫（縫下地面濕）', seed=8027, crack=True, L=1.4)),
    'QW08_Spout': (trough, dict(zh='石水槽 一端有出水口（1.7 m）', seed=8039, spout=True, L=1.7)),
}

for pid, (fn, P) in PIECES.items():
    if ONLY and pid not in ONLY: continue
    d = os.path.join(OUT, pid)
    if os.path.exists(os.path.join(d, f'{pid}_{Q.VER}.fbx')) and not FORCE: print('SKIP', pid); continue
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.world = bpy.data.worlds.new('W')
    fn(pid, P, d)
print('QW78 BUILD DONE')

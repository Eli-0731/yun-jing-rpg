"""PV01 hexagonal tiled-roof pavilion, C's 11/28 A1 pack batch A. Grey model (blockout) stage: shapes and proportions only.

  blender -b --factory-startup -P art/source/a1-pavilion-cottage-c/build_pv.py -- [PV01_01 PV01_02] [--out DIR]

Sizes (pack: 4 m across the corners, 4.5 m to the finial): platform 4.0 m across the corners and 0.42 m tall, eave tips
about 4.9 m across, columns on a 3.24 m ring, eave line 2.85 m, apex 3.98 m, finial to 4.50 m. Origin at the bottom centre, z = 0 on the ground.
The entrance faces -Y (front). PV01_01 is the creekside pavilion (round stone table, three drum stools); PV01_02 is the
tea pavilion on the exit road (two steps, a long tea table and a small clay stove).
"""
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = 'art/previews/a1-pavilion-cottage-c'
if '--out' in argv:
    OUT = argv[argv.index('--out') + 1]
IDS = [a for a in argv if a.startswith('PV01')] or ['PV01_01', 'PV01_02']

R_PLAT = 2.0      # platform circumradius
H_PLAT = 0.42
R_COL = 1.62      # column ring circumradius
COL_R = 0.135
BASE_R, BASE_H = 0.24, 0.28
Z_EAVE = 2.85     # where the roof meets the column ring
R_EAVE = 2.15     # eave circumradius before the corner sweep
TIP_OUT, TIP_UP = 0.14, 0.22
Z_APEX = 3.98
Z_TOP = 4.50
ENTRY = 4         # side index facing -Y (sides are numbered from +X, counter-clockwise; side k spans corners k..k+1)


def corner(i, r, z=0.):
    a = math.radians(60 * i)
    return Vector((r * math.cos(a), r * math.sin(a), z))


def side_mid_angle(k):
    return math.radians(60 * k + 30)


def new_obj(name, bm):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob


def prism(name, r, z0, z1, n=6, rot=0., bevel=0.):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r, depth=z1 - z0,
                          matrix=Matrix.Translation((0, 0, (z0 + z1) / 2)) @ Matrix.Rotation(rot, 4, 'Z'))
    ob = new_obj(name, bm)
    if bevel:
        m = ob.modifiers.new('bev', 'BEVEL'); m.width = bevel; m.segments = 2; m.limit_method = 'ANGLE'
    return ob


def cyl(name, p, r, h, n=16, r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=h,
                          matrix=Matrix.Translation(p + Vector((0, 0, h / 2))))
    return new_obj(name, bm)


def beam(name, a, b, w, h, up=Vector((0, 0, 1))):
    """box from a to b (centre line), w wide, h tall"""
    d = (b - a); L = d.length; x = d.normalized(); y = up.cross(x).normalized(); z = x.cross(y)
    M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = (a + b) / 2
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1., matrix=M @ Matrix.Diagonal((L, w, h, 1)))
    return new_obj(name, bm)


def box(name, c, sx, sy, sz, rot=0.):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1., matrix=Matrix.Translation(c) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Diagonal((sx, sy, sz, 1)))
    return new_obj(name, bm)


def roof_point(theta, t):
    """theta: plan angle; t: 0 at eave, 1 at apex. Hexagon plan, concave profile, swept corners."""
    k = math.floor(theta / (math.pi / 3)); mid = math.radians(60 * k + 30)
    dphi = theta - mid                                  # -30°..30° inside the side
    s = abs(dphi) / math.radians(30)                    # 0 mid-side .. 1 corner
    apo = R_EAVE * math.cos(math.radians(30))
    r_edge = apo / math.cos(dphi)
    sweep = s ** 4.0
    r0 = r_edge + TIP_OUT * sweep
    z0 = Z_EAVE - 0.08 + TIP_UP * sweep
    r = r0 * (1 - t)
    # concave: shallow near the eave, steep near the apex; the corner lift fades out going up
    zt = Z_EAVE - 0.08 + (Z_APEX - Z_EAVE + 0.08) * (t ** 1.12)
    z = zt + (z0 - (Z_EAVE - 0.08)) * (1 - t) ** 2.2
    return Vector((r * math.cos(theta), r * math.sin(theta), z))


def roof(name, thick=0.14, nu=144, nv=18):
    bm = bmesh.new(); rows = []
    for j in range(nv + 1):
        t = j / nv * 0.985
        rows.append([bm.verts.new(roof_point(2 * math.pi * i / nu, t)) for i in range(nu)])
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((rows[j][i], rows[j][(i + 1) % nu], rows[j + 1][(i + 1) % nu], rows[j + 1][i]))
    cap = bm.verts.new(Vector((0, 0, Z_APEX)))
    for i in range(nu):
        bm.faces.new((rows[nv][i], rows[nv][(i + 1) % nu], cap))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = new_obj(name, bm)
    m = ob.modifiers.new('thick', 'SOLIDIFY'); m.thickness = thick; m.offset = -1.
    return ob


def fascia(name, nu=144, drop=.2, inset=.05):
    """eave board following the swept eave line, plus rafter ends under it"""
    bm = bmesh.new(); top = []; bot = []
    for i in range(nu):
        th = 2 * math.pi * i / nu
        p = roof_point(th, .0); n = Vector((p.x, p.y, 0)).normalized()
        q = p - n * inset - Vector((0, 0, .08))
        top.append(bm.verts.new(q)); bot.append(bm.verts.new(q - Vector((0, 0, drop))))
    for i in range(nu):
        j = (i + 1) % nu
        bm.faces.new((top[i], top[j], bot[j], bot[i]))
    ob = new_obj(name, bm)
    m = ob.modifiers.new('thick', 'SOLIDIFY'); m.thickness = .06
    for i in range(0, 120):
        th = 2 * math.pi * (i + .5) / 120
        p = roof_point(th, .0); n = Vector((p.x, p.y, 0)).normalized()
        a = p - n * (inset + .02) - Vector((0, 0, .14 + drop)); b = n * (p.xy.length - R_COL - .25) * -1
        beam(f'{name}_Rafter{i}', a, a + b.normalized() * .55 + Vector((0, 0, .12)), .07, .07)
    return ob


def ridges(prefix):
    obs = []
    for i in range(6):
        th = math.radians(60 * i)
        pts = [roof_point(th, t) for t in [x / 14 * 0.985 for x in range(15)]]
        for a, b in zip(pts[:-1], pts[1:]):
            obs.append(beam(f'{prefix}_Ridge{i}', a + Vector((0, 0, .15)), b + Vector((0, 0, .15)), .16, .16))
        # upturned tip ornament
        tip = pts[0] + Vector((0, 0, .15)); out = (pts[0] - pts[1]).normalized()
        obs.append(beam(f'{prefix}_RidgeTip{i}', tip, tip + out * .15 + Vector((0, 0, .12)), .12, .12))
    return obs


def tile_ribs(prefix, per_side=13):
    """barrel tile rows as low ribs running down the roof (grey model shows the tile rhythm)"""
    obs = []
    for k in range(6):
        mid = math.radians(60 * k + 30)
        for n in range(per_side):
            f = (n + .5) / per_side * 2 - 1                    # -1..1 across the side
            if abs(f) > .92:
                continue
            th = mid + f * math.radians(30)
            pts = [roof_point(th, t) for t in [x / 10 * 0.9 for x in range(11)]]
            bm = bmesh.new(); vs = []
            for p in pts:
                n_out = Vector((math.cos(th), math.sin(th), 0))
                tan = n_out.cross(Vector((0, 0, 1)))
                w = .07 * (1 - .5 * (p.xy.length < .6))
                vs.append([bm.verts.new(p + tan * w), bm.verts.new(p + Vector((0, 0, .06))), bm.verts.new(p - tan * w)])
            for a, b in zip(vs[:-1], vs[1:]):
                bm.faces.new((a[0], b[0], b[1], a[1])); bm.faces.new((a[1], b[1], b[2], a[2]))
            obs.append(new_obj(f'{prefix}_Tiles{k}_{n}', bm))
    return obs


def build(ID):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    tea = ID == 'PV01_02'
    P = ID
    # platform with a chamfered stone lip
    prism(f'{P}_Platform', R_PLAT, 0, H_PLAT - .09, 6, 0, .03)
    prism(f'{P}_PlatformCap', R_PLAT + .04, H_PLAT - .09, H_PLAT, 6, 0, .02)
    # steps at the entrance (-Y)
    mid = side_mid_angle(ENTRY); n_out = Vector((math.cos(mid), math.sin(mid), 0))
    apo = R_PLAT * math.cos(math.radians(30))
    nsteps = 3 if tea else 2
    for s in range(nsteps):
        h = H_PLAT * (nsteps - s) / (nsteps + 1)
        c = n_out * (apo + .17 + .32 * s); c.z = h / 2
        box(f'{P}_Step{s}', c, 1.25 - .0 * s, .34, h, mid - math.pi / 2)
    # column bases, columns
    for i in range(6):
        c = corner(i, R_COL, H_PLAT)
        cyl(f'{P}_ColBase{i}', c, BASE_R, BASE_H, 20, BASE_R * .82)
        cyl(f'{P}_Col{i}', c + Vector((0, 0, BASE_H)), COL_R, Z_EAVE - H_PLAT - BASE_H - .02, 16, COL_R * .92)
    # ring beams at the column tops, a lower tie beam, hanging fretwork panel (gua luo) as a thin board
    for i in range(6):
        a = corner(i, R_COL); b = corner(i + 1, R_COL)
        beam(f'{P}_RingBeam{i}', a + Vector((0, 0, 2.70)), b + Vector((0, 0, 2.68)), .2, .26)
        beam(f'{P}_TieBeam{i}', a + Vector((0, 0, 2.42)), b + Vector((0, 0, 2.42)), .10, .10)
        beam(f'{P}_Fret{i}', a.lerp(b, .08) + Vector((0, 0, 2.27)), a.lerp(b, .92) + Vector((0, 0, 2.24)), .05, .30)
        # a plate under the eave carrying the rafters
        beam(f'{P}_EavePlate{i}', corner(i, R_COL + .12) + Vector((0, 0, 2.86)), corner(i + 1, R_COL + .12) + Vector((0, 0, 2.86)), .26, .08)
    # railing + bench seat on five sides
    for k in range(6):
        if k == ENTRY:
            continue
        a = corner(k, R_COL); b = corner(k + 1, R_COL)
        inward = -Vector((math.cos(side_mid_angle(k)), math.sin(side_mid_angle(k)), 0))
        a1, b1 = a.lerp(b, .06), a.lerp(b, .94)
        beam(f'{P}_RailTop{k}', a1 + Vector((0, 0, H_PLAT + .52)), b1 + Vector((0, 0, H_PLAT + .52)), .07, .06)
        beam(f'{P}_RailLow{k}', a1 + Vector((0, 0, H_PLAT + .08)), b1 + Vector((0, 0, H_PLAT + .08)), .06, .06)
        for q in range(7):
            p = a1.lerp(b1, (q + .5) / 7)
            beam(f'{P}_Baluster{k}_{q}', p + Vector((0, 0, H_PLAT + .1)), p + Vector((0, 0, H_PLAT + .5)), .035, .035, up=Vector((1, 0, 0)))
        seat_a = a1 + inward * .2; seat_b = b1 + inward * .2
        beam(f'{P}_Seat{k}', seat_a + Vector((0, 0, H_PLAT + .44)), seat_b + Vector((0, 0, H_PLAT + .44)), .32, .05)
    # roof, ridges, tile ribs, finial
    roof(f'{P}_Roof')
    ridges(P)
    tile_ribs(P)
    cyl(f'{P}_FinialBase', Vector((0, 0, Z_APEX - .1)), .2, .2, 16, .15)
    cyl(f'{P}_FinialNeck', Vector((0, 0, Z_APEX + .1)), .1, .06, 16, .1)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=.17, matrix=Matrix.Translation((0, 0, Z_APEX + .3)))
    new_obj(f'{P}_FinialBall', bm)
    cyl(f'{P}_FinialTip', Vector((0, 0, Z_APEX + .45)), .04, Z_TOP - Z_APEX - .45, 8, .012)
    fascia(f'{P}_Fascia')
    # furniture
    z = H_PLAT
    if not tea:
        cyl(f'{P}_TableFoot', Vector((0, 0, z)), .22, .66, 20, .16)
        cyl(f'{P}_TableTop', Vector((0, 0, z + .66)), .45, .09, 24)
        for q in range(3):
            a = math.radians(120 * q + 90)
            cyl(f'{P}_Stool{q}', Vector((.72 * math.cos(a), .72 * math.sin(a), z)), .17, .42, 16, .19)
    else:
        box(f'{P}_TeaTable', Vector((0, .35, z + .36)), 1.3, .5, .07)
        for sx in (-.55, .55):
            box(f'{P}_TeaTableLeg{sx>0}', Vector((sx, .35, z + .16)), .08, .42, .32)
        cyl(f'{P}_Stove', Vector((-.9, -.4, z)), .2, .42, 16, .16)
        cyl(f'{P}_Kettle', Vector((-.9, -.4, z + .42)), .11, .14, 12, .07)
    # merge into one mesh per role is left for the textured stage; the grey model is one object for the review
    bpy.ops.object.select_all(action='SELECT')
    bpy.context.view_layer.objects.active = bpy.context.selected_objects[0]
    for o in bpy.context.selected_objects:
        for m in o.modifiers:
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.context.view_layer.objects.active = bpy.data.objects[f'{P}_Platform']
    bpy.ops.object.join()
    ob = bpy.context.active_object; ob.name = f'{P}_Clay'
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    lo = [min(v.co[i] for v in ob.data.vertices) for i in range(3)]
    hi = [max(v.co[i] for v in ob.data.vertices) for i in range(3)]
    d = os.path.join(OUT, ID, 'clay'); os.makedirs(d, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(d, f'{ID}-clay.glb'), export_format='GLB', use_selection=False, export_apply=True)
    print(f'PV_CLAY {ID} tris={tris} size=({hi[0]-lo[0]:.2f},{hi[1]-lo[1]:.2f},{hi[2]-lo[2]:.2f}) z0={lo[2]:.3f}')


if __name__ == '__main__':
    for ID in IDS:
        build(ID)

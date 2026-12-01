"""VH06 single-room cottage with a lean-to woodshed eave, C's 11/28 A1 pack batch A. Grey model (blockout) stage.

  blender -b --factory-startup -P art/source/a1-pavilion-cottage-c/build_vh.py -- [VH06_01 VH06_02 VH06_03] [--out DIR]

Sizes (pack: 6 x 5 x 5 m including the lean-to): walls 4.2 m (x) by 4.3 m (y) on a 0.5 m rubble plinth, wall top 3.1 m,
two-slope roof about 36 degrees with the ridge along x, ridge 4.58 m and its raised ends 5.03 m; roof 4.7 x 5.0 m with the
overhangs. A single-slope lean-to 1.35 m deep on one gable end, on two rough posts, firewood stacked under it. Door and
window on the front (-y) long wall. Origin at the bottom centre of the whole footprint, z = 0 on the ground.
VH06_01 follows three-view cand-2 (lean-to on the +x gable). VH06_02 is the mirror (lean-to on -x) with the door on the
other side of the window and a bamboo drying pole along the lean-to. VH06_03 has the door in the middle and a small gable
window (the walls are the freshly patched ones in the textured stage).
"""
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_pv import new_obj, cyl, beam, box

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = 'art/previews/a1-pavilion-cottage-c'
if '--out' in argv:
    OUT = argv[argv.index('--out') + 1]
IDS = [a for a in argv if a.startswith('VH06')] or ['VH06_01', 'VH06_02', 'VH06_03']

WX, WY = 4.2, 4.3          # wall outer size
T = 0.32                   # wall thickness
Z_PL = 0.5                 # plinth top
Z_WALL = 3.1               # eave / wall top
OV_E, OV_G = 0.38, 0.26    # eave and gable overhangs
Z_RIDGE = 4.58
LEAN = 1.35                # lean-to depth


def roof_z(y):
    """concave two-slope profile: z at distance |y| from the ridge (Josh's VL roofs sag a little)"""
    half = WY / 2 + OV_E; u = min(abs(y) / half, 1.)
    z_e = Z_WALL - 0.1
    return z_e + (Z_RIDGE - z_e) * (1 - u) ** 1.12


def roof(P, x0, x1, thick=.16, ny=24, nx=2):
    bm = bmesh.new(); half = WY / 2 + OV_E; grid = []
    for j in range(ny + 1):
        y = -half + 2 * half * j / ny
        grid.append([bm.verts.new(Vector((x0 + (x1 - x0) * i / nx, y, roof_z(y) + .02))) for i in range(nx + 1)])
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    ob = new_obj(f'{P}_Roof', bm)
    m = ob.modifiers.new('thick', 'SOLIDIFY'); m.thickness = thick; m.offset = -1.
    # roll tiles: ribs running down each slope
    n = int((x1 - x0) / .24)
    for k in range(n):
        x = x0 + (k + .5) * (x1 - x0) / n
        for sgn in (-1, 1):
            pts = [Vector((x, sgn * half * q / 10, roof_z(half * q / 10) + .06)) for q in range(11)]
            for a, b in zip(pts[:-1], pts[1:]):
                beam(f'{P}_Tile{k}_{sgn}', a, b, .1, .07, up=Vector((0, 0, 1)))
    # ridge with raised ends, eave boards
    beam(f'{P}_Ridge', Vector((x0 + .25, 0, Z_RIDGE + .12)), Vector((x1 - .25, 0, Z_RIDGE + .12)), .3, .28)
    for xe, s in ((x0, -1), (x1, 1)):
        beam(f'{P}_RidgeEnd{s}', Vector((xe - s * .45, 0, Z_RIDGE + .12)), Vector((xe + s * .02, 0, Z_RIDGE + .33)), .26, .26)
    for sgn in (-1, 1):
        beam(f'{P}_Fascia{sgn}', Vector((x0, sgn * (half - .04), Z_WALL - .2)), Vector((x1, sgn * (half - .04), Z_WALL - .2)), .05, .18)


def walls(P, cx, door_x, win_x, gable_win, lean_side):
    x0, x1 = cx - WX / 2, cx + WX / 2; y0, y1 = -WY / 2, WY / 2
    # plinth, slightly proud of the wall
    box(f'{P}_Plinth', Vector((cx, 0, Z_PL / 2)), WX + .08, WY + .08, Z_PL)
    # long walls with openings: build from pieces around the door and the window
    door_w, door_h = .92, 2.0; win_w, win_h, sill = .62, .62, 1.45
    zb = Z_PL; h = Z_WALL - zb

    def long_wall(y, openings):
        xs = [x0]
        for (ox, w, z0, z1) in sorted(openings):
            xs += [ox - w / 2, ox + w / 2]
        xs.append(x1)
        for a, b in zip(xs[0::2], xs[1::2]):
            box(f'{P}_Wall', Vector(((a + b) / 2, y, zb + h / 2)), b - a, T, h)
        for (ox, w, z0, z1) in openings:
            if z0 > zb:
                box(f'{P}_WallUnder', Vector((ox, y, (zb + z0) / 2)), w, T, z0 - zb)
            box(f'{P}_WallOver', Vector((ox, y, (z1 + Z_WALL) / 2)), w, T, Z_WALL - z1)
    long_wall(y0 + T / 2, [(door_x, door_w, zb, zb + door_h), (win_x, win_w, sill, sill + win_h)])
    long_wall(y1 - T / 2, [])
    # gable walls up to the roof line (stepped pentagon prism)
    for xg, s in ((x0 + T / 2, -1), (x1 - T / 2, 1)):
        bm = bmesh.new(); pts = []
        n = 12
        prof = [(-WY / 2, zb), (WY / 2, zb)] + [(WY / 2 - WY * q / n, roof_z(WY / 2 - WY * q / n) - .02) for q in range(n + 1)]
        for (y, z) in prof:
            pts.append((y, z))
        vs_a = [bm.verts.new(Vector((xg - T / 2, y, z))) for (y, z) in pts]
        vs_b = [bm.verts.new(Vector((xg + T / 2, y, z))) for (y, z) in pts]
        bm.faces.new(vs_a); bm.faces.new(list(reversed(vs_b)))
        m = len(pts)
        for i in range(m):
            j = (i + 1) % m
            bm.faces.new((vs_a[i], vs_a[j], vs_b[j], vs_b[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        new_obj(f'{P}_Gable{s}', bm)
        if gable_win and s == -lean_side:
            box(f'{P}_GableWin', Vector((xg + s * .02, 0, 3.55)), T + .06, .5, .4)
    # door leaf (closed, set back), threshold, frame; window frame with bars
    box(f'{P}_Door', Vector((door_x, y0 + .12, zb + door_h / 2)), door_w - .04, .06, door_h)
    box(f'{P}_DoorHead', Vector((door_x, y0 + .02, zb + door_h + .07)), door_w + .3, .14, .14)
    for sx in (-1, 1):
        box(f'{P}_DoorJamb', Vector((door_x + sx * (door_w / 2 + .05), y0 + .02, zb + door_h / 2)), .1, .14, door_h)
    box(f'{P}_Threshold', Vector((door_x, y0 - .2, Z_PL - .1)), door_w + .5, .45, .2)
    box(f'{P}_DoorStep', Vector((door_x, y0 - .45, .12)), door_w + .4, .4, .24)
    for (dx, dz, sx, sz) in ((0, win_h / 2 + .05, win_w + .2, .1), (0, -win_h / 2 - .05, win_w + .3, .12), (-win_w / 2 - .05, 0, .1, win_h), (win_w / 2 + .05, 0, .1, win_h)):
        box(f'{P}_WinFrame', Vector((win_x + dx, y0 - .02, sill + win_h / 2 + dz)), sx, .12, sz)
    box(f'{P}_WinBack', Vector((win_x, y0 + .26, sill + win_h / 2)), win_w, .04, win_h)
    for q in range(4):
        box(f'{P}_WinBar', Vector((win_x - win_w / 2 + win_w * (q + 1) / 5, y0 + .04, sill + win_h / 2)), .04, .07, win_h)
        box(f'{P}_WinBarH', Vector((win_x, y0 + .04, sill + win_h * (q + 1) / 5)), win_w, .07, .04)
    # eave beam (dark timber band under the roof)
    for y in (y0, y1):
        box(f'{P}_EaveBand', Vector((cx, y, Z_WALL - .12)), WX + .1, T + .06, .2)


def lean_to(P, xw, s, pole):
    """single-slope shed against the gable at x = xw, growing in direction s"""
    xo = xw + s * LEAN
    z_hi, z_lo = 2.65, 1.95
    yl = WY / 2 - .25
    for y in (-yl + .15, yl - .15):
        cyl(f'{P}_LeanPost', Vector((xo - s * .1, y, 0)), .085, z_lo - .05, 10, .075)
        cyl(f'{P}_LeanPostStone', Vector((xo - s * .1, y, 0)), .16, .1, 8, .14)
    beam(f'{P}_LeanBeam', Vector((xo - s * .1, -yl, z_lo - .02)), Vector((xo - s * .1, yl, z_lo - .02)), .14, .14)
    beam(f'{P}_LeanWallPlate', Vector((xw + s * .06, -yl, z_hi - .05)), Vector((xw + s * .06, yl, z_hi - .05)), .1, .14)
    for q in range(6):
        y = -yl + 2 * yl * q / 5
        beam(f'{P}_LeanRafter', Vector((xw + s * .05, y, z_hi + .04)), Vector((xo + s * .2, y, z_lo + .02)), .07, .09)
    # board-and-tile roof as a slab with roll tile ribs
    a = Vector((xw, 0, z_hi + .12)); b = Vector((xo + s * .25, 0, z_lo + .1))
    beam(f'{P}_LeanRoof', a, b, 2 * yl + .3, .08)
    n = int((2 * yl + .3) / .24)
    for k in range(n):
        y = -yl - .15 + (k + .5) * (2 * yl + .3) / n
        beam(f'{P}_LeanTile', a + Vector((0, y, .07)), b + Vector((0, y, .07)), .1, .06)
    # a chopping stump and a basket (the firewood stack is logs())
    cyl(f'{P}_Stump', Vector((xw + s * .6, -1.48, 0)), .2, .45, 14)
    cyl(f'{P}_Basket', Vector((xw + s * .55, 1.48, 0)), .2, .45, 14, .25)
    if pole:
        beam(f'{P}_DryPole', Vector((xo - s * .05, -yl, z_lo - .3)), Vector((xo - s * .05, yl, z_lo - .3)), .05, .05)


def logs(P, xw, s):
    """firewood: horizontal logs along x, log ends facing out under the lean-to, stacked in rows"""
    x_mid = xw + s * .62; L = .95
    for row in range(6):
        for c in range(10):
            y = -1.2 + c * .27 + (row % 2) * .13
            if abs(y) > 1.15:
                continue
            z = .145 + row * .21
            bm = bmesh.new()
            bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=.1 + .015 * ((c * 7 + row) % 3), radius2=.1, depth=L,
                                  matrix=Matrix.Translation((x_mid, y, z)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'))
            new_obj(f'{P}_Log', bm)


def build(ID):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    P = ID
    v2, v3 = ID == 'VH06_02', ID == 'VH06_03'
    s = -1 if v2 else 1                                  # lean-to side
    cx = -s * (LEAN / 2)                                 # centre the whole footprint on the origin
    door_x = cx + (.9 if v2 else -.9) * (0 if v3 else 1)
    win_x = cx + (-1.05 if v2 else 1.05)
    walls(P, cx, door_x, win_x, v3, s)
    roof(P, cx - WX / 2 - OV_G, cx + WX / 2 + OV_G)
    xw = cx + s * WX / 2
    lean_to(P, xw, s, v2)
    logs(P, xw, s)
    for o in list(bpy.context.scene.objects):
        o.select_set(True)
        for m in o.modifiers:
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.context.view_layer.objects.active = bpy.data.objects[f'{P}_Plinth']
    bpy.ops.object.join()
    ob = bpy.context.active_object; ob.name = f'{P}_Clay'
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    lo = [min(v.co[i] for v in ob.data.vertices) for i in range(3)]
    hi = [max(v.co[i] for v in ob.data.vertices) for i in range(3)]
    d = os.path.join(OUT, ID, 'clay'); os.makedirs(d, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(d, f'{ID}-clay.glb'), export_format='GLB', use_selection=False, export_apply=True)
    print(f'VH_CLAY {ID} tris={tris} size=({hi[0]-lo[0]:.2f},{hi[1]-lo[1]:.2f},{hi[2]-lo[2]:.2f}) x=({lo[0]:.2f},{hi[0]:.2f}) z0={lo[2]:.3f}')


if __name__ == '__main__':
    for ID in IDS:
        build(ID)

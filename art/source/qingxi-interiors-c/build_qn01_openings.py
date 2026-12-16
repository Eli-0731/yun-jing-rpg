"""QN01 doors, windows and roof frames (12-09 rewrite), built to the chosen three-views:
  door   art/references/QN01/door-three-view-cand-3.png
  window art/references/QN01/window-three-view-cand-3.png
  roof   art/references/QN01/truss-three-view-cand-2.png (the posts in that sheet are not used: the walls carry the beams)

Called from build_qn01.py (build_module_to_scene). Materials come from the shared kit (docs/standards/material-kit/ct_mats.py).
Units metres, Z up, front -Y. Every function returns (main_objs, detail_objs) with transforms still on the objects;
build_qn01 applies them.

Door: origin at the bottom centre of the 1.0 x 2.1 m opening (floor level), the leaves closed. build_door also returns
the two hinge points; the export joins each leaf into its own object with its origin on the hinge, so the game can
swing it inward (+Y).
Window: origin at the bottom centre of the 0.9 x 0.9 m opening (the sill); mount at z = 1.0 in the window wall.
Roof: origin on the wall top at the room centre (mount at z = 3.2); the lowest point (the tie-beam bottoms) is z = 0 and
the ridge purlin's underside is z = 1.4 (4.6 m in the room). The two gable infills are part of it.
"""
import math
import random
import sys
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'docs/standards/material-kit'))
import ct_mats as ct   # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_qn01_lib as lib   # noqa: E402

_MATS = {}


def mats():
    try:
        _MATS and _MATS['wz'].name
    except ReferenceError:   # a reset_scene between items removed them
        _MATS.clear()
    if not _MATS:
        # 12-13 r2 (#166): grey-brown old wood with the Wood062 scan along the grain, per-piece tv, floor grime, hand wear
        # (build_qn01_lib.wood_mat); doors and windows a little greyer (street side), the roof timbers the darkest
        for ax in 'XYZ':
            _MATS['w' + ax.lower()] = lib.wood_mat(f'QN01_Wood{ax}', ax, lib.WOOD_DOOR_R2)
            _MATS['b' + ax.lower()] = lib.wood_mat(f'QN01_Beam{ax}', ax, lib.WOOD_BEAM_R2, rough=0.84)
        _MATS['stone'] = ct.stone('QN01_PivotStone', moss=0)
        _MATS['iron'] = _iron()
        _MATS['tile'] = ct.tile_mat('QN01_TileUnder', moss=0)
        _MATS['plaster'] = lib.get_material_suite('old')['plaster']   # the gables age like the walls under them
    return _MATS


def _iron():
    m = bpy.data.materials.new('QN01_Iron')
    N, L, B = ct.nodes(m)
    c = ct.ramp(N, L, ct.nz(N, L, 30, 6, .7), [(.35, (.035, .03, .028)), (.65, (.12, .085, .06))])
    L.new(c, B.inputs['Base Color'])
    B.inputs['Metallic'].default_value = .55
    B.inputs['Roughness'].default_value = .7
    return m


def box(name, c, s, mat, wob=0.5):
    """hewn timber (ct.hewn_box): long side = grain direction; geometry local, object at c"""
    return ct.hewn_box(name, c, s, mat, wob=wob)


def plain_box(name, c, s, mat, bevel=0.002):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2]))
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=1, affect='EDGES', clamp_overlap=True)
    o = ct.mesh_obj(bm, name, mat, False)
    o.location = c
    return o


def torus(name, c, R, r, mat, axis='Y', seg=16, sec=6):
    bm = bmesh.new()
    rings = []
    for a in range(seg):
        t = math.tau * a / seg
        ring = []
        for b in range(sec):
            p = math.tau * b / sec
            q = Vector((math.cos(t) * (R + r * math.cos(p)), r * math.sin(p), math.sin(t) * (R + r * math.cos(p))))
            if axis == 'Z':
                q = Vector((q.x, q.z, q.y))
            ring.append(bm.verts.new(q))
        rings.append(ring)
    for a in range(seg):
        for b in range(sec):
            bm.faces.new((rings[a][b], rings[(a + 1) % seg][b], rings[(a + 1) % seg][(b + 1) % sec], rings[a][(b + 1) % sec]))
    o = ct.mesh_obj(bm, name, mat, True)
    o.location = c
    return o


def log(name, p0, p1, r, mat, seg=10):
    """round log between two points (purlins, tie beams, posts)"""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    n = max(3, int(d.length / 0.25))
    axis = d.normalized()
    ref = Vector((0, 0, 1)) if abs(axis.z) < 0.9 else Vector((1, 0, 0))
    u = axis.cross(ref).normalized()
    w = axis.cross(u).normalized()
    sd = Vector((p0.x * 1.7, p0.y * 2.3, p0.z * 3.1))
    bm = bmesh.new()
    rings = []
    for k in range(n + 1):
        t = k / n
        rr = r * (1 + 0.06 * math.sin(t * 7 + p0.x) + 0.04 * ct.fb(sd + Vector((t * 4, 0, 0)), 1.0, 2))
        c = d * t
        rings.append([bm.verts.new(c + (u * math.cos(math.tau * j / seg) + w * math.sin(math.tau * j / seg)) * rr) for j in range(seg)])
    for k in range(n):
        for j in range(seg):
            bm.faces.new((rings[k][j], rings[k][(j + 1) % seg], rings[k + 1][(j + 1) % seg], rings[k + 1][j]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    o = ct.mesh_obj(bm, name, mat, True)
    o.location = p0
    return o


# ------------------------------------------------------------------ doors
def build_door(prefix, variant='A'):
    M = mats()
    main, det = [], []
    W, H = 1.00, 2.10
    jw, jd = 0.085, 0.16          # jamb width (x) and depth (y), centred in the 0.35 m wall
    head_h = 0.12
    th_h, th_d = 0.11, 0.18       # wooden threshold
    for s in (-1, 1):
        main.append(box(f'{prefix}_Jamb{"L" if s < 0 else "R"}', (s * (W / 2 - jw / 2), 0.0, (H - 0.002) / 2), (jw, jd, H - 0.002), M['wz'], wob=0.35))
        main.append(plain_box(f'{prefix}_PivotStone{"L" if s < 0 else "R"}', (s * (W / 2 - jw - 0.055), 0.075, 0.06), (0.11, 0.15, 0.12), M['stone'], bevel=0.012))
    main.append(box(f'{prefix}_Head', (0.0, 0.0, H - head_h / 2), (W - 2 * jw + 0.024, jd + 0.012, head_h), M['wx'], wob=0.35))
    main.append(box(f'{prefix}_Threshold', (0.0, -0.015, th_h / 2 + 0.0015), (W - 2 * jw + 0.024, th_d, th_h - 0.003), M['wx'], wob=0.4))   # off the floor plane and the jambs' faces

    clear = W - 2 * jw
    lw = clear / 2 - 0.004
    lh = H - head_h - th_h - 0.008
    lt = 0.05
    z0 = th_h + 0.004
    leaf_y = jd / 2 - lt / 2 + 0.002 + 0.03   # leaves sit toward the inside face of the frame (they swing inward)
    hinges = {}
    for side in (-1, 1):
        tag = 'L' if side < 0 else 'R'
        hinge = Vector((side * (clear / 2 - 0.002), leaf_y, z0))
        hinges[tag] = tuple(hinge)
        parts = []
        dx = -side   # from the hinge toward the meeting stile
        cx = dx * lw / 2
        if variant == 'A':   # plank-and-batten with iron straps and a ring pull (cand-3 left door)
            n = 4
            pw = lw / n
            for i in range(n):
                parts.append(box(f'{prefix}_Leaf{tag}_Plank{i}', (dx * (i + 0.5) * pw, 0.0, lh / 2), (pw - 0.003, lt * 0.7, lh), M['wz'], wob=0.3))
            for j, bz in enumerate((0.30, lh / 2, lh - 0.30)):
                parts.append(box(f'{prefix}_Leaf{tag}_Batten{j}', (cx, lt * 0.35 + 0.012, bz), (lw - 0.04, 0.028, 0.09), M['wx'], wob=0.3))
            for j, bz in enumerate((0.30, lh - 0.30)):   # iron straps on the street face, 1 mm into the planks
                det.append(plain_box(f'Detail_{prefix}_Strap{tag}{j}', (cx + dx * 0.02, -lt * 0.35 - 0.002, bz), (lw - 0.06, 0.006, 0.032), M['iron'], bevel=0.0012))
        else:   # framed panel door with a slatted vent and a wooden bar on the back (cand-3 right door)
            st = 0.075
            for k, sx in enumerate((dx * st / 2, dx * (lw - st / 2))):
                parts.append(box(f'{prefix}_Leaf{tag}_Stile{k}', (sx, 0.0, lh / 2), (st, lt, lh), M['wz'], wob=0.25))
            inner = lw - 2 * st + 0.012
            rails = ((0.093, 0.18), (0.95, 0.10), (lh - 0.40, 0.08), (lh - 0.063, 0.12))   # 3 mm inside the stiles' ends
            for k, (rz, rh) in enumerate(rails):
                parts.append(box(f'{prefix}_Leaf{tag}_Rail{k}', (cx, 0.0, rz), (inner, lt * 0.92, rh), M['wx'], wob=0.25))
            for k, (z_lo, z_hi) in enumerate(((0.18, 0.90), (1.00, lh - 0.44))):   # raised panels
                parts.append(box(f'{prefix}_Leaf{tag}_Panel{k}', (cx, 0.004, (z_lo + z_hi) / 2), (inner - 0.004, 0.024, z_hi - z_lo + 0.02), M['wz'], wob=0.2))
            vz_lo, vz_hi = lh - 0.36, lh - 0.12   # vent with 5 slats
            for k in range(5):
                sx = cx + dx * (-inner / 2 + inner * (k + 1) / 6)
                parts.append(box(f'{prefix}_Leaf{tag}_Slat{k}', (sx, 0.0, (vz_lo + vz_hi) / 2), (0.016, 0.022, vz_hi - vz_lo + 0.02), M['wz'], wob=0.15))
            parts.append(box(f'{prefix}_Leaf{tag}_Bar', (cx * 0.55, lt / 2 + 0.016, 1.02), (lw * 0.7, 0.03, 0.05), M['wx'], wob=0.3))
        face = lt * 0.35 if variant == 'A' else lt / 2   # leaf face (A's planks are thinner than the leaf)
        for k, sy in enumerate((-1, 1)):   # ring pulls both faces near the meeting stile
            rx = dx * (lw - 0.09)
            if variant == 'A' and sy > 0:
                face_k = lt * 0.35 + 0.012 + 0.014   # back face of the middle batten the pull sits on
            else:
                face_k = face
            parts.append(plain_box(f'{prefix}_Leaf{tag}_Plate{k}', (rx, sy * (face_k + 0.002), 1.06), (0.05, 0.006, 0.06), M['iron'], bevel=0.0015))
            parts.append(torus(f'{prefix}_Leaf{tag}_Ring{k}', (rx, sy * (face_k + 0.009), 1.02), 0.032, 0.005, M['iron']))
        for p in parts + [d for d in det if f'Strap{tag}' in d.name]:
            p.location = Vector(p.location) + hinge   # leaf parts are laid out from the hinge
        main.extend(parts)
    return main, det, hinges


# ------------------------------------------------------------------ windows
def _bars_from_segments(prefix, segs, unit, depth, bar, M, y=0.0, z0=0.0):
    out = []
    for k, (x0, z0_, x1, z1) in enumerate(segs):
        if abs(z0_ - z1) < 1e-6:   # horizontal
            out.append(box(f'{prefix}_BarH{k}', ((x0 + x1) / 2 * unit, y, z0 + z0_ * unit), (abs(x1 - x0) * unit + 0.012, depth, bar), M['wx'], wob=0.12))   # ends 6 mm into the bar it meets, never flush with its faces
        else:   # verticals 4 mm shallower, so crossings never share a face plane
            out.append(box(f'{prefix}_BarV{k}', (x0 * unit, y, z0 + (z0_ + z1) / 2 * unit), (bar, depth - 0.004, abs(z1 - z0_) * unit + 0.012), M['wz'], wob=0.12))
    return out


def _step_lattice_segments():
    """interlocking step lattice (bubujin) in units, centre (0,0), frame at +-4; built from one quadrant mirrored"""
    q = [  # (x0, z0, x1, z1) in the +x +z quadrant
        (0, 1, 1, 1), (1, 0, 1, 1),            # centre square quarter
        (0, 2.5, 2.5, 2.5), (2.5, 0, 2.5, 2.5),  # middle ring quarter
        (0, 1, 0, 2.5), (1, 0, 2.5, 0),        # connectors centre -> ring (staggered)
        (1.5, 2.5, 1.5, 4), (2.5, 1.5, 4, 1.5),  # ring -> frame
        (3.25, 3.25, 3.25, 4), (2.5, 3.25, 4, 3.25),  # corner step: an L tied to the ring corner and the frame
    ]
    out = set()
    for sx in (1, -1):
        for sz in (1, -1):
            for x0, z0, x1, z1 in q:
                a = (round(sx * x0, 3), round(sz * z0, 3), round(sx * x1, 3), round(sz * z1, 3))
                a = (min(a[0], a[2]), min(a[1], a[3]), max(a[0], a[2]), max(a[1], a[3]))
                out.add(a)
    merged = []   # join collinear bars that touch (the mirrored halves of the centre-line bars)
    for horiz in (True, False):
        lines = {}
        for x0, z0, x1, z1 in out:
            if (abs(z0 - z1) < 1e-6) == horiz:
                key, lo, hi = (z0, x0, x1) if horiz else (x0, z0, z1)
                lines.setdefault(key, []).append([lo, hi])
        for key, iv in lines.items():
            iv.sort()
            cur = iv[0]
            for lo, hi in iv[1:]:
                if lo <= cur[1] + 1e-6:
                    cur[1] = max(cur[1], hi)
                else:
                    merged.append((cur[0], key, cur[1], key) if horiz else (key, cur[0], key, cur[1])); cur = [lo, hi]
            merged.append((cur[0], key, cur[1], key) if horiz else (key, cur[0], key, cur[1]))
    return sorted(merged)


def build_window(prefix, variant='A'):
    M = mats()
    main, det = [], []
    W = H = 0.90
    fw, fd = 0.07, 0.12   # frame member width and depth
    for s in (-1, 1):
        main.append(box(f'{prefix}_Stile{"L" if s < 0 else "R"}', (s * (W / 2 - fw / 2), 0.0, H / 2), (fw, fd, H), M['wz'], wob=0.3))
    main.append(box(f'{prefix}_Head', (0.0, 0.0, H - fw / 2 - 0.003), (W - 2 * fw + 0.02, fd - 0.008, fw - 0.006), M['wx'], wob=0.3))   # shallower and shorter than the stiles: no shared face planes
    main.append(box(f'{prefix}_Sill', (0.0, 0.0, fw / 2 + 0.003), (W - 2 * fw + 0.02, fd - 0.008, fw - 0.006), M['wx'], wob=0.3))
    main.append(box(f'{prefix}_SillBoard', (0.0, 0.10, 0.0135), (W + 0.10, 0.12, 0.021), M['wx'], wob=0.35))   # inside sill board, 3 mm above the stiles' feet
    inner = W - 2 * fw
    bar, depth = 0.018, 0.034
    if variant == 'A':
        unit = (inner - 0.01) / 8
        segs = _step_lattice_segments()
        main += _bars_from_segments(f'{prefix}_Lattice', segs, unit, depth, bar, M, z0=H / 2)
    else:
        for k in range(7):
            x = -inner / 2 + inner * (k + 1) / 8
            main.append(box(f'{prefix}_BarV{k}', (x, 0.0, H / 2), (bar, depth, inner + 0.01), M['wz'], wob=0.12))
        for k, z in enumerate((fw + inner / 3, fw + 2 * inner / 3)):
            main.append(box(f'{prefix}_BarH{k}', (0.0, 0.012, z), (inner + 0.01, 0.022, 0.024), M['wx'], wob=0.12))   # rails behind the bars
    return main, det


# ------------------------------------------------------------------ roof frame
def build_roof(prefix, ext_w=8.0, ext_d=6.0, wall_t=0.35):
    M = mats()
    main, det = [], []
    hw, hd = ext_w / 2, ext_d / 2
    yw = hd - wall_t / 2             # wall centre line (front/back)
    xg = hw - wall_t / 2             # gable wall centre line
    r_tie, r_pur, r_ridge = 0.12, 0.085, 0.095
    z_wall_pur = 2 * r_tie + r_pur   # purlin on the tie-beam ends over the walls
    z_ridge = 1.40 + r_ridge         # ridge purlin centre: its underside at 1.40
    slope = lambda y: z_wall_pur + (z_ridge - z_wall_pur) * (1 - abs(y) / yw)
    n_tr = 2 if ext_w <= 8.5 else 3
    xs = [(-hw + wall_t) + (ext_w - 2 * wall_t) * (k + 1) / (n_tr + 1) for k in range(n_tr)]
    y_q = yw / 2
    for k, x in enumerate(xs):   # trusses: tie beam, king post, queen posts, struts
        main.append(log(f'{prefix}_TieBeam{k}', (x, -yw - 0.12, r_tie), (x, yw + 0.12, r_tie), r_tie, M['by']))
        main.append(log(f'{prefix}_KingPost{k}', (x, 0.0, r_tie * 1.6), (x, 0.0, z_ridge - r_ridge * 0.4), 0.07, M['bz']))
        for s in (-1, 1):
            main.append(log(f'{prefix}_QueenPost{k}{s}', (x, s * y_q, r_tie * 1.6), (x, s * y_q, slope(y_q) - r_pur * 0.4), 0.06, M['bz']))
            main.append(log(f'{prefix}_Strut{k}{s}', (x, s * y_q, slope(y_q) * 0.45), (x, s * 0.10, z_ridge * 0.62), 0.045, M['bz']))
    for y, z, r, nm in ((0.0, z_ridge, r_ridge, 'Ridge'), (y_q, slope(y_q), r_pur, 'PurlinB'), (-y_q, slope(y_q), r_pur, 'PurlinF'),
                        (yw, z_wall_pur, r_pur, 'PlateB'), (-yw, z_wall_pur, r_pur, 'PlateF')):
        main.append(log(f'{prefix}_{nm}', (-xg, y, z), (xg, y, z), r, M['bx']))
    # rafters: hewn, 0.06 x 0.045, every 0.24 m, from the ridge out past the wall by 0.45 m
    n_r = int((2 * xg) / 0.24)
    y_out = yw + 0.45
    rise = (z_ridge - z_wall_pur) / yw
    ang = math.atan(rise)
    for s in (-1, 1):
        y_in = 0.04   # rafters stop 4 cm short of the ridge line (on the ridge purlin), the two slopes never meet face to face
        L = math.hypot(y_out - y_in, rise * (y_out - y_in))
        for k in range(n_r + 1):
            x = -xg + 2 * xg * k / n_r
            yc = s * (y_out + y_in) / 2
            zc = z_ridge + r_ridge + 0.022 - rise * (y_out + y_in) / 2
            o = box(f'{prefix}_Rafter{"F" if s < 0 else "B"}{k}', (x, yc, zc), (0.045, L, 0.06), M['by'], wob=0.25)
            o.rotation_euler = (s * -ang, 0.0, 0.0)
            main.append(o)
        # tile underside: one closed slab per slope with a gentle wave across the rafters (tiles sag between them)
        main.append(_tile_slab(f'{prefix}_Tiles{"F" if s < 0 else "B"}', s, xg + 0.02, y_out, z_ridge + r_ridge + 0.055, rise, M['tile']))
    for s in (-1, 1):   # gable infills above the 3.2 m walls, their top edge just under the tiles
        main.append(_gable(f'{prefix}_Gable{"L" if s < 0 else "R"}', s * xg, yw + wall_t / 2, z_ridge + r_ridge + 0.03, rise, wall_t, M['plaster']))
        main.append(_eave_infill(f'{prefix}_EaveWall{"F" if s < 0 else "B"}', s, xg - wall_t / 2 - 0.002, yw, wall_t, z_ridge + r_ridge + 0.03, rise, M['plaster']))
    return main, det


def _tile_slab(name, s, half_x, y_out, z_top_ridge, rise, mat, step=0.24, nx=None):
    nx = int(2 * half_x / (step / 4))
    ny = 24
    bm = bmesh.new()
    grid = []
    for layer, dz in ((0, 0.0), (1, 0.035)):
        g = []
        for j in range(ny + 1):
            y = s * y_out * j / ny
            row = []
            for i in range(nx + 1):
                x = -half_x + 2 * half_x * i / nx
                wave = 0.012 * (0.5 - 0.5 * math.cos(math.tau * x / step)) if layer == 0 else 0.0
                row.append(bm.verts.new((x, y, z_top_ridge - rise * abs(y) + wave + dz)))
            g.append(row)
        grid.append(g)
    for layer in (0, 1):
        g = grid[layer]
        for j in range(ny):
            for i in range(nx):
                f = (g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i])
                bm.faces.new(f if (layer == 1) == (s > 0) else f[::-1])
    for j in range(ny):   # close the sides
        for i in (0, nx):
            bm.faces.new((grid[0][j][i], grid[0][j + 1][i], grid[1][j + 1][i], grid[1][j][i]))
    for i in range(nx):
        for j in (0, ny):
            bm.faces.new((grid[0][j][i], grid[0][j][i + 1], grid[1][j][i + 1], grid[1][j][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return ct.mesh_obj(bm, name, mat, False)


def _gable(name, x, half_y, z_top, rise, t, mat):
    bm = bmesh.new()
    pts = [(-half_y, 0.0), (half_y, 0.0), (half_y, z_top - rise * half_y), (0.0, z_top), (-half_y, z_top - rise * half_y)]
    vs = [[bm.verts.new((x + dx, y, z)) for y, z in pts] for dx in (-t / 2, t / 2)]
    bm.faces.new(vs[0][::-1]); bm.faces.new(vs[1])
    for k in range(5):
        bm.faces.new((vs[0][k], vs[0][(k + 1) % 5], vs[1][(k + 1) % 5], vs[1][k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return ct.mesh_obj(bm, name, mat, False)


def _eave_infill(name, s, x_half, yw, t, z_top, rise, mat):
    """Seal the wall-top to roof-slope gap along the front (-Y) and back (+Y) eaves."""
    y0 = s * (yw - t / 2)
    y1 = s * (yw + t / 2)
    if y0 > y1:
        y0, y1 = y1, y0
    pts = [(y0, 0.0), (y1, 0.0), (y1, z_top - rise * abs(y1)), (y0, z_top - rise * abs(y0))]
    bm = bmesh.new()
    vs = [[bm.verts.new((x, y, z)) for y, z in pts] for x in (-x_half, x_half)]
    bm.faces.new(vs[0][::-1]); bm.faces.new(vs[1])
    for k in range(4):
        bm.faces.new((vs[0][k], vs[0][(k + 1) % 4], vs[1][(k + 1) % 4], vs[1][k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return ct.mesh_obj(bm, name, mat, False)

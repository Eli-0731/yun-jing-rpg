# Shared helpers for John's 12/15 QM items (A, Johnnnny0823): small yard props of QS01 warm granite, old wood, bamboo.
#   Pipeline from qs_common (bake procedural ct_mats materials to Albedo/Normal/ORM/MaskURP, LOD1 50 %, LOD2 15 %,
#   convex collision, FBX + GLB, model_info.json). Every material group of a piece is baked on its own and joined into
#   one mesh with several materials (build_qr0708 method).
import bpy, bmesh, os, math, json, random
from mathutils import Vector, noise
import ct_mats as K, qs_common as Q
import look_v2 as V

PKG = 'docs/execution/2026-12-15/A-150h-john.md'
Q.VER = 'v001'                                                   # new items: first version


# ---------------- geometry ----------------
def frame(t):
    t = t.normalized(); a = Vector((0, 0, 1)) if abs(t.z) < .9 else Vector((1, 0, 0))
    n = t.cross(a).normalized(); return n, t.cross(n).normalized()


def tube(bm, pts, rad, rr, seg=10, wob=.05, cap=True, twist=0.0):
    """bmesh tube along pts with radii rad (list or float); light wobble; flat caps"""
    if not isinstance(rad, (list, tuple)): rad = [rad] * len(pts)
    sd = Vector((rr.uniform(0, 99), rr.uniform(0, 99), 0)); rings = []
    n0, b0 = frame(pts[1] - pts[0])
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        n = (n0 - t * n0.dot(t)); n = n.normalized() if n.length > 1e-4 else frame(t)[0]; b = t.cross(n); n0 = n
        ring = []
        for k in range(seg):
            a = k / seg * 6.283 + twist * i
            w = 1 + wob * noise.noise(sd + Vector((i * .7, k * .9, 0)))
            ring.append(bm.verts.new(p + (n * math.cos(a) + b * math.sin(a)) * rad[i] * w))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for k in range(seg): bm.faces.new((rings[i][k], rings[i][(k + 1) % seg], rings[i + 1][(k + 1) % seg], rings[i + 1][k]))
    if cap:
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    return rings


def lathe(bm, prof, n=48, axis='Z', rfn=None, c=(0, 0, 0)):
    """revolve profile [(r, h), ...] (bottom to top) around axis through c. rfn(a, h, r) -> r' for chips / noise.
    Closed with centre fans at both ends if the end radius > 0."""
    c = Vector(c); rings = []
    for (r, h) in prof:
        ring = []
        for k in range(n):
            a = k / n * 6.283; rr_ = rfn(a, h, r) if rfn else r
            u, v = rr_ * math.cos(a), rr_ * math.sin(a)
            p = Vector((u, v, h)) if axis == 'Z' else (Vector((h, u, v)) if axis == 'X' else Vector((u, h, v)))
            ring.append(bm.verts.new(c + p))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for k in range(n): bm.faces.new((rings[i][k], rings[i][(k + 1) % n], rings[i + 1][(k + 1) % n], rings[i + 1][k]))
    for ring, (r, h), top in ((rings[0], prof[0], False), (rings[-1], prof[-1], True)):
        if r <= 1e-4: continue
        p = Vector((0, 0, h)) if axis == 'Z' else (Vector((h, 0, 0)) if axis == 'X' else Vector((0, h, 0)))
        ct = bm.verts.new(c + p)
        for k in range(n):
            f = (ring[k], ring[(k + 1) % n], ct) if top else (ring[(k + 1) % n], ring[k], ct)
            bm.faces.new(f)
    return rings


def mesh_of(bm, name, mat, smooth=True):
    me = bpy.data.meshes.new(name); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = smooth
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if mat: o.data.materials.append(mat)
    return o


def fix(o):
    Q.apply_all(o); bpy.ops.object.select_all(action='DESELECT'); Q.sel(o); bpy.ops.object.transform_apply(location=True)
    return o


def setmat(o, m):
    o.data.materials.clear(); o.data.materials.append(m); return o


def tv(o, v): K.set_tv(o, [v] * len(o.data.vertices)); return o


def boolean(o, cutter, op='DIFFERENCE'):
    md = o.modifiers.new('bo', 'BOOLEAN'); md.operation = op; md.object = cutter; md.solver = 'EXACT'
    Q.sel(o); bpy.ops.object.modifier_apply(modifier='bo'); bpy.data.objects.remove(cutter, do_unlink=True); return o


def cyl(r, depth, loc, rot=(0, 0, 0), n=32):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, vertices=n, location=loc, rotation=rot); return bpy.context.object


def displace(o, amp, scale, seed=0, fn=None):
    """push verts along normal by fbm noise (amp m, scale 1/m). fn(co) -> weight multiplier"""
    o.data.update(); sd = Vector((seed * 3.1, seed * 1.7, seed * .9))
    for v in o.data.vertices:
        w = fn(v.co) if fn else 1
        if w: v.co += v.normal * amp * w * K.fb(v.co + sd, scale, 4)
    o.data.update()


def remesh(o, vs):
    md = o.modifiers.new('rm', 'REMESH'); md.mode = 'VOXEL'; md.voxel_size = vs; Q.sel(o); bpy.ops.object.modifier_apply(modifier='rm')
    for p in o.data.polygons: p.use_smooth = True
    return o


def mud_skirt(name, r0, r1, rr, mat, ztop=.025, fp=None, dents=10, rx=1.0, ry=1.0):
    """trampled mud apron round a foot: polar disc out to r1 (scaled rx, ry), raised lip near r0, sinks below 0 at the rim.
    fp: list of (x, y, r) hoof / foot dents."""
    bm = bmesh.new(); nr, na = 18, 56; sd = rr.uniform(0, 50); rings = []
    if fp is None:
        fp = [(math.cos(a) * rr.uniform(r0 + .05, r1 * .85) * rx, math.sin(a) * rr.uniform(r0 + .05, r1 * .85) * ry, rr.uniform(.035, .06))
              for a in [rr.uniform(0, 6.28) for _ in range(dents)]]
    ct = bm.verts.new((0, 0, ztop * .6))
    for i in range(1, nr + 1):
        t = i / nr; r = r1 * t; ring = []
        for k in range(na):
            a = k / na * 6.283; rw = r * (1 + .18 * noise.noise(Vector((math.cos(a) * 2 + sd, math.sin(a) * 2, 0))))
            x, y = rw * math.cos(a) * rx, rw * math.sin(a) * ry
            z = ztop * (1 - max(0, (t - .35) / .65) ** 1.4) - .03 * max(0, t - .8) / .2
            z += .008 * noise.noise(Vector((x * 9 + sd, y * 9, 0))) + .004 * noise.noise(Vector((x * 30, y * 30 + sd, 0)))
            z0_ = max(z, 0)
            for fx, fy, fr in fp:
                d = math.hypot(x - fx, y - fy)
                if d < fr * 1.4: z -= min(z0_ * .8, .018 * max(0, 1 - (d / fr) ** 2)) - .006 * max(0, 1 - abs(d - fr * 1.15) / (fr * .3)) * min(1, z0_ / ztop)
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)
    for k in range(na): bm.faces.new((ct, rings[0][k], rings[0][(k + 1) % na]))
    for i in range(nr - 1):
        for k in range(na): bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][(k + 1) % na], rings[i][(k + 1) % na]))
    return mesh_of(bm, name, mat)


# ---------------- materials ----------------
def ocomp(N, L):
    s = N.new('ShaderNodeSeparateXYZ'); L.new(N.new('ShaderNodeTexCoord').outputs['Object'], s.inputs[0]); return s.outputs['X'], s.outputs['Y'], s.outputs['Z']


def length2(N, L, a, b, ca=0., cb=0.):
    """sqrt((a-ca)^2 + (b-cb)^2) of two scalar sockets"""
    da = K.mth(N, L, 'SUBTRACT', a, ca); db = K.mth(N, L, 'SUBTRACT', b, cb)
    return K.mth(N, L, 'SQRT', K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', da, da), K.mth(N, L, 'MULTIPLY', db, db)))


def band(N, L, v, lo, hi, soft):
    """1 inside [lo, hi], soft edges"""
    return K.mth(N, L, 'MULTIPLY', K.mask(N, L, v, lo - soft, lo), K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, v, hi, hi + soft)))


def broken(N, L, fac, scale=6, amt=.35, vec=None):
    """break up a mask edge with noise"""
    return K.mth(N, L, 'MULTIPLY', fac, K.mask(N, L, K.nz(N, L, scale, 4, .6, None, vec), .5 - amt, .5 + amt * .3), True)


def bsdf(m):
    N, L = m.node_tree.nodes, m.node_tree.links; return N, L, next(n for n in N if n.type == 'BSDF_PRINCIPLED')


def base_sock(N, L, B, name):
    i = B.inputs[name]; return i.links[0].from_socket if i.links else (tuple(i.default_value)[:3] if name == 'Base Color' else i.default_value)


def lay(m, fac, col=None, mode='MIX', rough=None, bump=None):
    """layer on top of a material: colour (MIX / MULTIPLY / SCREEN with col) and roughness toward `rough`, by mask fac"""
    N, L, B = bsdf(m)
    if col is not None:
        L.new(K.mix(N, L, fac, base_sock(N, L, B, 'Base Color'), col, mode), B.inputs['Base Color'])
    if rough is not None:
        r0 = base_sock(N, L, B, 'Roughness')
        L.new(K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', r0, K.mth(N, L, 'SUBTRACT', 1, fac)), K.mth(N, L, 'MULTIPLY', fac, rough)), B.inputs['Roughness'])
    if bump is not None:
        h, s, d = bump; nrm = B.inputs['Normal'].links[0].from_socket if B.inputs['Normal'].links else None
        L.new(K.bump(N, L, h, s, d, nrm), B.inputs['Normal'])


def orange_lichen(m, amt=1.0):
    """orange-yellow crustose lichen spots (QS06 review): small round patches on up- and outward faces"""
    if not amt: return
    N, L, B = bsdf(m)
    gm = N.new('ShaderNodeNewGeometry'); sz = N.new('ShaderNodeSeparateXYZ'); L.new(gm.outputs['Normal'], sz.inputs[0])
    face = K.mask(N, L, sz.outputs['Z'], -.5, .3)
    spots = K.mask(N, L, K.nz(N, L, 26, 3, .55), .62, .66)
    clus = K.mask(N, L, K.nz(N, L, 2.2, 3, .5), .42, .6)
    fac = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MULTIPLY', spots, clus), K.mth(N, L, 'MULTIPLY', face, .7 * amt))
    tone = K.mix(N, L, K.mask(N, L, K.nz(N, L, 30, 2, .5), .4, .6), (.42, .23, .06), (.5, .34, .1))
    L.new(K.mix(N, L, fac, base_sock(N, L, B, 'Base Color'), tone), B.inputs['Base Color'])


def granite(name, moss=.6, reach=.08, lich=.6, warm=(1, 1, 1)):
    """QS01 warm granite (qs_common.qs01_stone) + orange lichen: the one stone of the 12/15 package"""
    m = Q.qs01_stone(name, moss=moss, reach=reach, warm=warm); orange_lichen(m, lich); return m


def mud_stain(m, zmax=.12, amt=.85, scale=7):
    """splashed / trodden mud on the foot of a stone: object z below zmax, edge broken by noise"""
    N, L, B = bsdf(m); x, y, z = ocomp(N, L)
    f = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', z, K.mth(N, L, 'MULTIPLY', K.nz(N, L, scale, 5, .6), .09)), zmax - .02, zmax + .05))
    lay(m, K.mth(N, L, 'MULTIPLY', f, amt), (.085, .06, .038), rough=.7)
    lay(m, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, z, zmax * .25, zmax * .6)), amt * .7), (.05, .036, .022), rough=.55)


def polish(m, fac, amt=1.0, tint=(1.18, 1.12, 1.02)):
    """hand / rope / sitting polish: a little lighter and much smoother (granite goes glossy where rubbed)"""
    N, L, B = bsdf(m)
    f = K.mth(N, L, 'MULTIPLY', fac, amt)
    lay(m, f, tint, 'MULTIPLY', rough=.26)


def wet(m, fac, dark=.5, rough=.22):
    N, L, B = bsdf(m); lay(m, fac, (dark, dark * .97, dark * .92), 'MULTIPLY', rough=rough)


def rope_mat(name, cols=((.10, .075, .04), (.30, .23, .13))):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    w = N.new('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = 'DIAGONAL'; w.inputs['Scale'].default_value = 60; w.inputs['Distortion'].default_value = 2
    L.new(ob, w.inputs['Vector'])
    c = K.ramp(N, L, w.outputs['Fac'], [(.2, cols[0]), (.8, cols[1])])
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 4, 4, .6, None, ob), .45, .6), .5), c, (.08, .065, .045))
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .92
    L.new(K.bump(N, L, w.outputs['Fac'], .8, .004), B.inputs['Normal']); return m


def water_mat(name, col=(.035, .045, .038)):
    """still water surface in a basin: dark, glossy, faint ripples (baked: Albedo dark, roughness ~.05)"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m)
    B.inputs['Base Color'].default_value = (*col, 1); B.inputs['Roughness'].default_value = .05
    L.new(K.bump(N, L, K.nz(N, L, 14, 3, .5), .08, .004), B.inputs['Normal']); return m


OLD_WOOD = ((.045, .03, .018), (.12, .082, .048), (.21, .15, .095))      # weathered dark brown (QR07 review)


def wood(name, axis='X', cols=OLD_WOOD, crack=1.2, grey=.35):
    """K.old_wood + what it lacks at prop scale: open splits along the grain (dark, sunk), stronger grain relief,
    sun-greyed patches on up faces, grime in the lower 10 cm. axis = the timber's long direction in world space."""
    m = K.old_wood(name, axis=axis, cols=cols, crack=crack)
    N, L, B = bsdf(m); i = 'XYZ'.index(axis)
    st = [40, 40, 40]; st[i] = .7
    sp = K.nz(N, L, 1, 3, .5, tuple(st))
    split = K.mth(N, L, 'MULTIPLY', band(N, L, sp, .495, .505, .006), K.mask(N, L, K.nz(N, L, 3, 3, .5), .45, .55))   # sparse long checks
    g = [9, 9, 9]; g[i] = .35; fine = K.nz(N, L, 1, 6, .7, tuple(g))
    lay(m, K.mth(N, L, 'MULTIPLY', split, crack), (.015, .011, .008), bump=(K.mth(N, L, 'SUBTRACT', fine, K.mth(N, L, 'MULTIPLY', split, 1.5)), .7, .008))
    lay(m, K.mth(N, L, 'MULTIPLY', K.mask(N, L, fine, .56, .72), .55), (.5, .47, .44), 'MULTIPLY')                  # darker late-wood streaks
    up = K.mask(N, L, normal_z(N, L), .3, .9)
    lay(m, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 2.5, 4, .6), .4, .65), K.mth(N, L, 'ADD', .4, up)), grey), (.21, .2, .18))
    x, y, z = ocomp(N, L)
    lay(m, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', z, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 8, 3, .5), .05)), .04, .14)), .7), (.06, .045, .03))
    return m


def normal_z(N, L): return K.normal_z(N, L)


# ---------------- bake / export ----------------
def bake_group(objs, pid, nm, tex, tgt, d, seed, angle=60):
    o = Q.join(objs, f'{pid}_{nm}') if len(objs) > 1 else objs[0]
    bpy.ops.object.select_all(action='DESELECT'); Q.sel(o); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    Q.decimate(o, min(1, tgt / max(Q.tris(o), 1))); Q.uv_unwrap(o, angle=angle)
    Q.bake(o, os.path.join(d, 'Textures', f'{pid}_{nm}'), tex, off=(seed % 23, len(nm) * 3, 0)); return o


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.world = bpy.data.worlds.new('W')


def run(PIECES, ONLY, FORCE, OUT, slot):
    """PIECES: pid -> (fn, P); fn(pid, P, d) -> (baked parts, collision objs, info dict, sockets)"""
    for pid, (fn, P) in PIECES.items():
        if ONLY and pid not in ONLY and pid.split('_')[0] not in ONLY: continue
        d = os.path.join(OUT, pid)
        if os.path.exists(os.path.join(d, f'{pid}_{Q.VER}.fbx')) and not FORCE: print('SKIP', pid); continue
        reset()
        parts, col, info, socks = fn(pid, P, d)
        mats = [p.name[len(pid) + 1:] for p in parts]
        o = Q.join(parts, pid) if len(parts) > 1 else parts[0]
        Ls = Q.lods(o, pid)
        info = dict({'name_zh': P['zh'], 'package': PKG, 'slot': slot, 'materials': mats,
                     'texture_files': sorted(os.listdir(os.path.join(d, 'Textures')))}, **info)
        Q.export(d, pid, info, Ls, col, sockets=socks, blend_dir=os.path.join(OUT, '_blend'))


def dressed_block(name, size, mat, seed=1, bevel=.012, chip=.6, noise_amp=.0025, vs=.008):
    """cleanly dressed stone block: bevelled box, remeshed, fine tooling noise and a few edge chips (cut_stone reads too
    lumpy on blocks under half a metre)"""
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.name = name; o.scale = size; Q.apply_all(o)
    md = o.modifiers.new('bv', 'BEVEL'); md.width = bevel; md.segments = 3; Q.sel(o); bpy.ops.object.modifier_apply(modifier='bv')
    remesh(o, vs)
    sd = Vector((seed * 5.1, seed * 2.7, seed)); h = Vector(size) / 2
    for v in o.data.vertices:
        p = v.co; d = sorted(h[q] - abs(p[q]) for q in range(3))
        edge = max(0, 1 - (d[0] + d[1]) / .03)
        c = max(0, K.fb(p + sd, 4, 3) - .25) * chip * .05 * edge
        v.co = p + v.normal * (noise_amp * K.fb(p + sd, 14, 3) - c - .0015 * abs(K.fb(p + sd, 40, 2)))
    o.data.update(); o.data.materials.append(mat); return o


# ---------------- bamboo ----------------
BAM_LO, BAM_HI = (.13, .1, .05), (.29, .23, .12)      # core bamboo_mat colours x.7: the v002 sun bleaches them (like old_wood)                      # old bamboo, grey-yellow-brown (core doc), not green


def bamboo_mat(name, lo=BAM_LO, hi=BAM_HI, moss=.2, grey=.7, axis=None):
    """ST11 bamboo_mat generalised: fibres stretched along the culm (attribute-free: uses the 'ax' stretch per axis or
    a fine isotropic fibre when the pieces run every which way), per-culm shade from 'tv', node bands from 'nd',
    rain-grey patches, mildew spots, moss low down."""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tv'
    nd = N.new('ShaderNodeAttribute'); nd.attribute_name = 'nd'
    st = (30, 30, 1) if axis in (None, 'Z') else ((1, 30, 30) if axis == 'X' else (30, 1, 30))
    fib = K.nz(N, L, 1, 6, .6, st, ob) if axis else K.nz(N, L, 60, 4, .6, None, ob)
    c = K.ramp(N, L, K.mth(N, L, 'ADD', fib, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', at.outputs['Fac'], .5), .6)), [(.25, lo), (.75, hi)])
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 2.5, 5, .65, None, ob), .55, .72), grey), c, (.10, .095, .08))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 9, 4, .6, None, ob), .62, .75), .5), c, (.05, .06, .02))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', nd.outputs['Fac'], .85), c, (.05, .04, .022))                # darker node rings
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .5
    L.new(K.bump(N, L, K.mth(N, L, 'ADD', K.nz(N, L, 1, 4, .5, (90, 90, 1) if axis in (None, 'Z') else ((1, 90, 90) if axis == 'X' else (90, 1, 90)), ob),
                         K.mth(N, L, 'MULTIPLY', nd.outputs['Fac'], .4)), .25, .0015), B.inputs['Normal'])
    if moss: K.mossify(m, moss, .3, 0)
    return m


def culm(bm, p0, p1, r0, r1, rr, node=.3, nu=12, nd_list=None, split=None, cap=True, ph=None):
    """bamboo culm p0 -> p1, radius r0 -> r1, a slight bulge + ridge at every node. nd_list collects a per-vertex node
    weight (for the 'nd' attribute, appended in vertex creation order). split: None, or 'half' = keep the upper half
    (open trough, thin wall .006, the node diaphragms cut away)."""
    p0, p1 = Vector(p0), Vector(p1); Ln = (p1 - p0).length; n = max(3, int(Ln / .02)); ph = rr.uniform(0, node) if ph is None else ph
    dv = (p1 - p0).normalized(); u = Vector((0, 0, 1)).cross(dv); u = u.normalized() if u.length > 1e-3 else dv.orthogonal().normalized(); v = dv.cross(u)
    rings = []
    if split == 'half':                                                  # cross-section: outer half-circle + inner half-circle (U trough)
        segs = nu
        for i in range(n + 1):
            t = i / n; d = (t * Ln + ph) % node; w = math.exp(-((min(d, node - d)) / .01) ** 2); r = (r0 + (r1 - r0) * t) * (1 + .07 * w)
            ring = []
            for k in range(segs + 1):
                a = math.pi + math.pi * k / segs
                ring.append(bm.verts.new(p0 + dv * t * Ln + (u * math.cos(a) + (-v if v.z < 0 else v) * math.sin(a)) * r))
            for k in range(segs, -1, -1):
                a = math.pi + math.pi * k / segs
                ring.append(bm.verts.new(p0 + dv * t * Ln + (u * math.cos(a) + (-v if v.z < 0 else v) * math.sin(a)) * (r - .007)))
            if nd_list is not None: nd_list.extend([w] * len(ring))
            rings.append(ring)
        m_ = len(rings[0])
        for i in range(n):
            for k in range(m_): bm.faces.new((rings[i][k], rings[i][(k + 1) % m_], rings[i + 1][(k + 1) % m_], rings[i + 1][k]))
        if cap: bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
        return rings
    for i in range(n + 1):
        t = i / n; d = (t * Ln + ph) % node; w = math.exp(-((min(d, node - d)) / .01) ** 2)
        r = (r0 + (r1 - r0) * t) * (1 + .08 * w + .015 * noise.noise(Vector((t * 9, ph * 7, 0))))
        ring = [bm.verts.new(p0 + dv * t * Ln + (u * math.cos(2 * math.pi * k / nu) + v * math.sin(2 * math.pi * k / nu)) * r) for k in range(nu)]
        if nd_list is not None: nd_list.extend([w] * nu)
        rings.append(ring)
    for i in range(n):
        for k in range(nu): bm.faces.new((rings[i][k], rings[i][(k + 1) % nu], rings[i + 1][(k + 1) % nu], rings[i + 1][k]))
    if cap:
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
        if nd_list is not None: pass
    return rings


def set_attr(o, name, vals):
    a = o.data.attributes.new(name, 'FLOAT', 'POINT'); import numpy as np
    vals = list(vals) + [0.] * (len(o.data.vertices) - len(vals)); a.data.foreach_set('value', np.array(vals[:len(o.data.vertices)], np.float32))


def bamboo_obj(name, mat, specs, rr, node=.3, nu=12):
    """several culms in one object; specs = [(p0, p1, r0, r1, split, tv)]; writes 'nd' and 'tv'"""
    bm = bmesh.new(); nds = []; tvs = []
    for (p0, p1, r0, r1, split, t) in specs:
        before = len(nds); culm(bm, p0, p1, r0, r1, rr, node, nu, nds, split); tvs.extend([t] * (len(nds) - before))
    bm.verts.index_update()
    o = mesh_of(bm, name, mat); set_attr(o, 'nd', nds); set_attr(o, 'tv', tvs); return o


def coil(bm, centre, axis, r, z0, z1, turns, rr, rr_=.005, seg=6):
    axis = Vector(axis).normalized(); n, b = frame(axis); pts = []; steps = max(6, int(turns * 14))
    for i in range(steps + 1):
        t = i / steps; a = t * turns * 6.283
        pts.append(Vector(centre) + axis * (z0 + (z1 - z0) * t) + (n * math.cos(a) + b * math.sin(a)) * (r + rr.uniform(-.0015, .0015)))
    tube(bm, pts, rr_, rr, seg=seg, wob=.05)


def iron_mat(name, rust=.6):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    r = K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 9, 6, .65, None, ob), .45, .62), rust)
    L.new(K.mix(N, L, r, (.035, .033, .032), (.16, .075, .03)), B.inputs['Base Color'])
    L.new(K.mth(N, L, 'ADD', .45, K.mth(N, L, 'MULTIPLY', r, .45)), B.inputs['Roughness'])
    B.inputs['Metallic'].default_value = .8; L.new(K.bump(N, L, K.nz(N, L, 40, 4, .6, None, ob), .5, .003), B.inputs['Normal']); return m


def strip(bm, pts, nrms, w, t):
    """flat ribbon (bamboo splint) along pts; nrms = face normal per point (the flat side faces it); w width, t thickness"""
    rings = []
    for i, p in enumerate(pts):
        tg = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); n = Vector(nrms[i]).normalized()
        s = tg.cross(n).normalized()
        rings.append([bm.verts.new(p + s * sx * w / 2 + n * sy * t / 2) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for i in range(len(rings) - 1):
        for k in range(4): bm.faces.new((rings[i][k], rings[i][(k + 1) % 4], rings[i + 1][(k + 1) % 4], rings[i + 1][k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    return rings


def weave_mat(name, lo=BAM_LO, hi=BAM_HI, scale=60, plane='XY', grey=.6, moss=.15):
    """core st11 weave_mat (over-under checker, each splint its own shade) on old-bamboo colours + rain grey + moss"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    sx = N.new('ShaderNodeSeparateXYZ'); L.new(ob, sx.inputs[0])
    a = sx.outputs['X'] if plane == 'XY' else K.mth(N, L, 'ADD', sx.outputs['X'], sx.outputs['Y'])
    bb = sx.outputs['Y'] if plane == 'XY' else sx.outputs['Z']
    pa = K.mth(N, L, 'ABSOLUTE', K.mth(N, L, 'SINE', K.mth(N, L, 'MULTIPLY', a, scale)))
    pb = K.mth(N, L, 'ABSOLUTE', K.mth(N, L, 'SINE', K.mth(N, L, 'MULTIPLY', bb, scale)))
    ck = K.mth(N, L, 'MODULO', K.mth(N, L, 'ADD', K.mth(N, L, 'FLOOR', K.mth(N, L, 'MULTIPLY', a, scale / math.pi)), K.mth(N, L, 'FLOOR', K.mth(N, L, 'MULTIPLY', bb, scale / math.pi))), 2)
    h = K.mix(N, L, ck, pa, pb)
    wn = N.new('ShaderNodeTexWhiteNoise'); cx = N.new('ShaderNodeCombineXYZ')
    L.new(K.mix(N, L, ck, K.mth(N, L, 'FLOOR', K.mth(N, L, 'MULTIPLY', bb, scale / math.pi)), K.mth(N, L, 'FLOOR', K.mth(N, L, 'MULTIPLY', a, scale / math.pi))), cx.inputs[0]); L.new(cx.outputs[0], wn.inputs['Vector'])
    c = K.ramp(N, L, K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', wn.outputs['Value'], .6), K.mth(N, L, 'MULTIPLY', K.nz(N, L, 4, 4, .6, None, ob), .4)), [(.2, lo), (.8, hi)])
    c = K.mix(N, L, 1, c, K.ramp(N, L, h, [(.0, (.35, .35, .35)), (.6, (1, 1, 1))]), 'MULTIPLY')
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 2.5, 5, .65, None, ob), .55, .72), grey), c, (.10, .095, .08))
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .6
    L.new(K.bump(N, L, h, .6, .002), B.inputs['Normal'])
    if moss: K.mossify(m, moss, .3, 0)
    return m


def straw_mat(name, lo=(.16, .12, .06), hi=(.42, .34, .17)):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m)
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tv'
    c = K.ramp(N, L, K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', at.outputs['Fac'], .7), K.mth(N, L, 'MULTIPLY', K.nz(N, L, 30, 3, .5), .3)), [(.15, lo), (.85, hi)])
    c = K.mix(N, L, K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.obj_z(N, L), .01, .06)), c, (.06, .045, .025), 'MIX')   # rotting / dirty at the ground
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .75; return m


def burlap_mat(name, cols=((.16, .12, .07), (.36, .28, .17))):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    sx = N.new('ShaderNodeSeparateXYZ'); L.new(ob, sx.inputs[0]); s = 260
    wa = K.mth(N, L, 'ABSOLUTE', K.mth(N, L, 'SINE', K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'ADD', sx.outputs['X'], sx.outputs['Z']), s)))
    wb = K.mth(N, L, 'ABSOLUTE', K.mth(N, L, 'SINE', K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'ADD', sx.outputs['Y'], sx.outputs['Z']), s)))
    h = K.mth(N, L, 'MAXIMUM', wa, wb)
    c = K.ramp(N, L, K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', h, .5), K.mth(N, L, 'MULTIPLY', K.nz(N, L, 6, 4, .6, None, ob), .5)), [(.25, cols[0]), (.8, cols[1])])
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 2, 4, .6, None, ob), .55, .7), .6), c, (.07, .055, .035))     # grime patches
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .95
    L.new(K.bump(N, L, h, .5, .002), B.inputs['Normal']); return m

# Shared pipeline for John's QS / QR / QW items (A, Johnnnny0823): bake procedural ct_mats materials to textures,
# LOD1/LOD2, convex collision, sockets, FBX + GLB export, model_info.json. Blender 5.2, run inside the item build scripts.
import bpy, os, math, json, random
import numpy as np
from mathutils import Vector
import ct_mats as K

VER = 'v002'


def gpu():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'GPU'
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'CUDA'; p.get_devices()
    for x in p.devices: x.use = True


def sel(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def decimate(o, ratio):
    if ratio >= 1: return
    md = o.modifiers.new('dec', 'DECIMATE'); md.ratio = ratio; sel(o); bpy.ops.object.modifier_apply(modifier='dec')


def join(objs, name):
    """join meshes (attributes must already be written); keeps materials as slots"""
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join(); o = bpy.context.object; o.name = name
    return o


def apply_all(o):
    sel(o)
    for m in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)


def uv_unwrap(o, margin=.006, angle=55):
    sel(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=margin); bpy.ops.object.mode_set(mode='OBJECT')


def _px(path):
    im = bpy.data.images.load(path); im.colorspace_settings.name = 'Non-Color'
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    return a.reshape(-1, 4)[:, 0]


def _save(path, chans, size):
    im = bpy.data.images.new('pk', size, size, alpha=True); im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(np.stack(chans, 1).astype(np.float32).ravel()); im.filepath_raw = path; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)


def baked_mat(name, base):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m)
    for suf, cs in (('Albedo', 'sRGB'), ('Normal', 'Non-Color'), ('ORM', 'Non-Color')):
        t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{base}_{suf}.png'); t.image.colorspace_settings.name = cs
        if suf == 'Normal':
            nm = N.new('ShaderNodeNormalMap'); L.new(t.outputs[0], nm.inputs['Color']); L.new(nm.outputs[0], B.inputs['Normal'])
        elif suf == 'ORM':
            sp = N.new('ShaderNodeSeparateColor'); L.new(t.outputs[0], sp.inputs[0]); L.new(sp.outputs[1], B.inputs['Roughness'])
        else:
            L.new(t.outputs[0], B.inputs['Base Color'])
    return m


def bake(o, base, size, off=(0, 0, 0)):
    """o: one mesh with non-overlapping UVs, procedural material(s). off shifts object coords in x/y so noise differs per piece.
    writes <base>_Albedo/_Normal/_ORM/_MaskURP.png and replaces o's materials with one baked material"""
    gpu()
    off = Vector(off)
    for v in o.data.vertices: v.co += off
    K.bake_set(o, base, size, samples=16, margin=8)
    for v in o.data.vertices: v.co -= off
    ao, rg = _px(base + '_AO.png'), _px(base + '_Roughness.png'); z0 = np.zeros_like(ao); one = np.ones_like(ao)
    _save(base + '_ORM.png', (ao, rg, z0, one), size)
    _save(base + '_MaskURP.png', (z0, ao, z0, 1 - rg), size)
    os.remove(base + '_AO.png'); os.remove(base + '_Roughness.png')
    m = baked_mat(os.path.basename(base) + '_Mat', base)
    o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.material_index = 0
    return m


def lods(o, sid, ratios=((1, .5), (2, .15))):
    out = {'LOD0': o}; o.name = f'{sid}_LOD0'
    for k, r in ratios:
        c = o.copy(); c.data = o.data.copy(); c.name = f'{sid}_LOD{k}'; bpy.context.scene.collection.objects.link(c); decimate(c, r); out[f'LOD{k}'] = c
    return out


def collision(src_objs, sid, faces=180, hulls=None):
    """convex hull(s). hulls: list of lists of objects, one hull each (for L-shaped pieces); default one hull of all src"""
    res = []
    groups = hulls or [src_objs]
    for i, g in enumerate(groups):
        cs = []
        for s in g:
            c = s.copy(); c.data = s.data.copy(); bpy.context.scene.collection.objects.link(c); cs.append(c)
        c = join(cs, f'{sid}_Collision' + (f'_{i}' if len(groups) > 1 else ''))
        sel(c); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.convex_hull(); bpy.ops.object.mode_set(mode='OBJECT')
        decimate(c, min(1, faces / max(tris(c), 1))); c.data.materials.clear(); res.append(c)
    return res


def socket(name, loc):
    e = bpy.data.objects.new(name, None); e.location = loc; e.empty_display_size = .2; bpy.context.scene.collection.objects.link(e); return e


def export(d, sid, info, lod_objs, cols, details=(), sockets=(), blend_dir=None):
    os.makedirs(d, exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in list(lod_objs.values()) + list(cols) + list(details) + list(sockets): o.select_set(True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(d, f'{sid}_{VER}.fbx'), use_selection=True, apply_scale_options='FBX_SCALE_UNITS',
                             axis_forward='-Z', axis_up='Y', path_mode='RELATIVE', mesh_smooth_type='FACE', add_leaf_bones=False, colors_type='LINEAR')
    bpy.ops.export_scene.gltf(filepath=os.path.join(d, f'{sid}_{VER}.glb'), use_selection=True, export_apply=True)
    o = lod_objs['LOD0']
    info.setdefault('asset', sid); info.setdefault('version', VER); info.setdefault('author', 'A (Johnnnny0823)')
    info.setdefault('origin', 'bottom centre at ground z=0; front -Y (Blender) / -Z (FBX)')
    info['budget_per_lod'] = {k: {'triangles': tris(v), 'materials': len(v.data.materials)} for k, v in lod_objs.items()}
    if details: info['detailObjects'] = [x.name for x in details]; info['detail_triangles'] = sum(tris(x) for x in details)
    info['collision'] = {'objects': [c.name for c in cols], 'type': 'convex MeshCollider', 'triangles': sum(tris(c) for c in cols)}
    info['sockets'] = [s.name for s in sockets]
    info.setdefault('textures', 'Albedo sRGB; Normal OpenGL (Unity: Normal map); ORM = R AO, G roughness, B metallic; MaskURP = R metallic, G AO, A smoothness')
    json.dump(info, open(os.path.join(d, 'model_info.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    if blend_dir:
        os.makedirs(blend_dir, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(blend_dir, f'{sid}_{VER}.blend'), compress=True)
    print('BUILT', sid, info['budget_per_lod'], flush=True)


# ---------- small plants / leaf litter (Detail_): one shared 512 leaf atlas, wind weight in vertex colour alpha ----------
def leaf_atlas(path, size=512):
    """left half: grass blade, right half: broad leaf (dry brown + green via vertex Tint)"""
    if os.path.exists(path): return
    gpu()
    sc = bpy.context.scene
    objs = []
    cells = [(0, 0, 0, (.05, .08, .02), (.16, .20, .06)), (1, 0, 6, (.06, .07, .02), (.20, .22, .07)),        # row 0 green: blade, leaf
             (0, 1, 0, (.16, .12, .06), (.42, .34, .18)), (1, 1, 6, (.14, .08, .03), (.40, .24, .10))]        # row 1 dry: straw blade, brown leaf
    for i, (cx, cy, veins, dark, light) in enumerate(cells):
        me = bpy.data.meshes.new('q'); me.from_pydata([(i * 2, 0, 0), (i * 2 + 1, 0, 0), (i * 2 + 1, 1, 0), (i * 2, 1, 0)], [], [(0, 1, 2, 3)])
        uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1])          # leaf space (u along, v across)
        x0, y0 = cx * .5, cy * .5
        bk = me.uv_layers.new(name='Bake'); bk.data.foreach_set('uv', [x0, y0, x0 + .5, y0, x0 + .5, y0 + .5, x0, y0 + .5])
        ca = me.color_attributes.new('Tint', 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set('color', [1.0] * 16)
        m = K.leaf_mat(f'leafatlas{i}', dark, light, veins=veins, trans=0)
        me.materials.append(m); o = bpy.data.objects.new('q', me); sc.collection.objects.link(o); objs.append(o)
        me.uv_layers.active = bk
    im = bpy.data.images.new('atlas', size, size, alpha=True)
    for o in objs:
        t = o.data.materials[0].node_tree.nodes.new('ShaderNodeTexImage'); t.image = im; o.data.materials[0].node_tree.nodes.active = t
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    sc.cycles.samples = 8; sc.render.bake.margin = 4
    for o in objs:                                   # bake target = 'Bake' UV, shading reads 'UVMap' (set render/active)
        o.data.uv_layers['UVMap'].active_render = True; o.data.uv_layers.active = o.data.uv_layers['Bake']
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'})
    im.filepath_raw = path; im.file_format = 'PNG'; im.save()
    for o in objs: bpy.data.objects.remove(o)


def detail_mat(name, atlas):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m)
    t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(atlas)
    vc = N.new('ShaderNodeVertexColor'); vc.layer_name = 'Tint'
    L.new(K.mix(N, L, 1, t.outputs[0], vc.outputs[0], 'MULTIPLY'), B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = .7
    return m


def ground_detail(name, pts, rr, atlas, leaves=40, tufts=6, radius_fn=None, h=.22, tuft_dry=.18, blades=(14, 26)):
    """leaf litter + grass tufts around a footprint. pts: list of (x, y, z) ring points on the ground; returns one object.
    vertex colour Tint rgb = tint, alpha = wind weight (0 at root -> 1 at tip)"""
    buf = K.LeafBuf(); kinds = []
    for _ in range(leaves):
        p = Vector(rr.choice(pts)) + Vector((rr.uniform(-.18, .18), rr.uniform(-.18, .18), .004))
        az = rr.uniform(0, 6.283); d = Vector((math.cos(az), math.sin(az), rr.uniform(-.05, .08))).normalized(); side = Vector((-d.y, d.x, 0))
        g = rr.uniform(.72, 1.0); dry = rr.random() < .75
        t0 = (g, g * rr.uniform(.9, 1), g * rr.uniform(.8, 1))
        n0 = len(buf.V); buf.leaf(p, d, side, Vector((0, 0, 1)), rr.uniform(.05, .09), rr.uniform(.018, .03), K.OVAL, .25, rr.uniform(-.2, .2), 0, t0, t0, 4, 2)
        kinds.append((n0, len(buf.V), 1, 1 if dry else 0))
    for _ in range(tufts):
        p = rr.choice(pts); n0 = len(buf.V)
        K.grass(buf, (p[0], p[1], p[2]), rr, h=h * rr.uniform(.6, 1.2), n=rr.randint(*blades), spread=.05, dry=tuft_dry, w=.005)
        kinds.append((n0, len(buf.V), 0, None))
    # remap UV into atlas halves and write wind weight
    UV = list(buf.UV)
    for a, b, k, dry in kinds:
        for i in range(a, b):
            u, v = UV[i]; r, g_, bb, _ = buf.C[i]
            dr = dry if dry is not None else (1 if r > 1.5 else 0)                # K.grass marks dry blades with tint > 1.5
            UV[i] = (k * .5 + u * .49 + .005, dr * .5 + v * .49 + .005)        # atlas 2x2: x = type, y = green/dry
            mx = max(r, g_, bb, 1e-3); f = min(1, .75 + .25 * g_ / mx)            # keep tint <= 1 (glTF/FBX clamp)
            buf.C[i] = (f, f, f * .95, u if k == 0 else 0.)
    buf.UV = UV
    return buf.build(name, detail_mat(name + '_Mat', atlas))


# ---------- stonework material shared by QS04-07 / QR / QW (same family as QS01: grey-brown granite) ----------
STONE_COLS = ((.050, .044, .036), (.15, .13, .107))
MOSS_COL = ((.022, .028, .009), (.075, .08, .03))


def work_stone(name, cols=STONE_COLS, moss=.8, reach=.1, wl=None, lichen=.1, tv=True, speck=.11, grain=110):
    """K.stone + per-stone shade from vertex attribute 'tv' + moss on top faces + optional waterline band at object z = wl
    (below wl soaked darker/glossier, thin algae just under it, brown stain line at the edge)"""
    m = K.stone(name, cols, speck=speck, moss=0, streak=.45, grain=grain)
    N, L = m.node_tree.nodes, m.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    if tv:
        at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tv'
        src = B.inputs['Base Color'].links[0].from_socket
        L.new(K.mix(N, L, 1, src, K.ramp(N, L, at.outputs['Fac'], [(0, (.72, .70, .66)), (.5, (1, 1, 1)), (1, (1.22, 1.18, 1.10))]), 'MULTIPLY'), B.inputs['Base Color'])
    if moss: K.mossify(m, moss, reach=reach, lichen=lichen, col=MOSS_COL)
    if wl is not None:
        ob = N.new('ShaderNodeTexCoord').outputs['Object']; oz = K.obj_z(N, L)
        src = B.inputs['Base Color'].links[0].from_socket
        edge = K.mth(N, L, 'ADD', oz, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 4, 5, .6, None, ob), .06))
        wet = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, edge, wl + .01, wl + .10))
        c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', wet, .75), src, (.30, .27, .22), 'MULTIPLY')
        stain = K.mth(N, L, 'MULTIPLY', K.mask(N, L, edge, wl - .02, wl + .04), K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, edge, wl + .05, wl + .10)))
        c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', stain, .35), c, (.16, .11, .06))
        alg = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, edge, wl - .03, wl + .02)), K.mask(N, L, oz, wl - .14, wl - .06))
        alg = K.mth(N, L, 'MULTIPLY', alg, K.mask(N, L, K.nz(N, L, 3.5, 4, .6, None, ob), .40, .60))
        c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', alg, .7), c, K.ramp(N, L, K.nz(N, L, 40, 5, .6, None, ob), [(.3, (.016, .022, .008)), (.7, (.040, .052, .018))]))
        L.new(c, B.inputs['Base Color'])
        L.new(K.mth(N, L, 'SUBTRACT', .88, K.mth(N, L, 'MULTIPLY', wet, .40)), B.inputs['Roughness'])
    return m


def cap_row(name, x0, x1, y, z, mat, rr, w=.42, h=.16, lo=.45, hi=.95, gap=.012):
    """a line of long dressed capstones of mixed length along x (each its own cut_stone, joined), tv per stone"""
    objs = []; x = x0; i = 0
    while x < x1 - .05:
        ln = min(rr.uniform(lo, hi), x1 - x)
        if x1 - (x + ln) < .25: ln = x1 - x
        o = K.cut_stone(f'{name}_{i}', (ln - gap, w * rr.uniform(.92, 1.05), h * rr.uniform(.9, 1.1)), mat, seed=rr.randint(1, 999), chip=rr.uniform(.6, 1.3), res=.03)
        o.location = (x + ln / 2, y + rr.uniform(-.015, .015), z + rr.uniform(-.008, .012)); o.rotation_euler.z = rr.uniform(-.02, .02)
        apply_all(o); K.set_tv(o, [rr.random()] * len(o.data.vertices)); objs.append(o); x += ln; i += 1
    return objs


def bend_obj(o, ang, L):
    """bend a straight piece lying along x in [-L/2, L/2] onto an arc of angle ang (rad, + = towards +Y); start face stays at x=-L/2"""
    mw = o.matrix_world.copy(); inv = mw.inverted()
    for v in o.data.vertices:
        w = mw @ v.co; a = abs(ang); R = L / a; t = (w.x + L / 2) / L * a
        s = 1 if ang > 0 else -1; r = R - s * w.y
        v.co = inv @ Vector((-L / 2 + r * math.sin(t), s * (R - r * math.cos(t)), w.z))
    o.data.update()


def soil_mat(name='QS_Soil'):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m)
    ob = N.new('ShaderNodeTexCoord').outputs['Object']
    c = K.ramp(N, L, K.nz(N, L, 6, 6, .65, None, ob), [(.35, (.028, .020, .013)), (.65, (.075, .055, .036))])
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 40, 3, .5, None, ob), .66, .70), .8), c, (.16, .14, .11))   # small grit
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .96
    L.new(K.bump(N, L, K.nz(N, L, 22, 8, .7, None, ob), .8, .01), B.inputs['Normal'])
    return m


def soil_block(name, x0, x1, y0, y1, ztop, rr, res=.05):
    """lumpy soil slab: grid top with noise, flat bottom at z=-.05"""
    import bmesh
    from mathutils import noise
    nx, ny = max(2, int((x1 - x0) / res)), max(2, int((y1 - y0) / res))
    bm = bmesh.new(); sd = Vector((rr.uniform(0, 50), rr.uniform(0, 50), 0))
    top = [[bm.verts.new((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, ztop + .025 * noise.noise(sd + Vector((i * res * 3, j * res * 3, 0))) + .01 * noise.noise(sd + Vector((i * res * 12, j * res * 12, 5)))))
            for j in range(ny + 1)] for i in range(nx + 1)]
    for i in range(nx):
        for j in range(ny): bm.faces.new((top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    sd_ = o.modifiers.new('s', 'SOLIDIFY'); sd_.thickness = ztop + .05; sd_.offset = -1; apply_all(o)
    return o


# ---------- v002 look (2026-12-13, approved QW01 direction): scanned stone / mud replace the procedural ones ----------
import look_v2 as V
work_stone_v1, soil_mat_v1, k_stone_v1 = work_stone, soil_mat, K.stone


def work_stone(name, cols=STONE_COLS, moss=.8, reach=.1, wl=None, lichen=.1, tv=True, speck=.11, grain=110):
    return V.stone(name, cols, moss=moss * .6, reach=reach, wl=wl, tv=tv)


def _k_stone(name, cols=K.GRANITE, speck=.10, moss=.5, streak=.55, grain=110):
    return V.stone(name, cols, moss=moss * .6, fresh=(moss == 0 and streak < .2))


def soil_mat(name='QS_Soil'):
    return V.mud(name, wet=.2, tint=(.8, .75, .7))


K.stone = _k_stone

# v002: kit wood palettes read bone-white under the warm v002 sun; darken every old_wood palette (scale .62)
k_old_wood_v1 = K.old_wood
def _k_old_wood(name, axis='Z', cols=K.WOOD_DARK, crack=1.0):
    return k_old_wood_v1(name, axis=axis, cols=tuple(tuple(c * (.45 if tuple(cols) == tuple(K.WOOD_GREY) else .62) for c in col) for col in cols), crack=crack)   # sun-bleached grey palette needs more
K.old_wood = _k_old_wood


# ---------- v002b (review 2026-12-14): the QS01 creek-boulder granite, shared by QS04-07 / QW / QR stone fixes ----------
QS01_COLS = ((.046, .041, .034), (.135, .118, .097))            # build_qs01.COLS
QS01_MOSS = ((.022, .028, .009), (.075, .08, .03))               # build_qs01.MOSS_COL


def qs01_granite(name, moss=1.0, reach=.12, warm=(1, 1, 1), wl=None, lichen=.35, scale=1.0, flat=.68, grain=150, speck=.12, cols=None):
    """QS01's stone (scan stone on QS01 colours + QS01 moss) plus fine mineral grain (reads as granite on small dressed
    pieces instead of big scan blotches). wl = water level for wet band / damp; warm tints the colours (QS07 grey-brown)."""
    cols = tuple(tuple(c[i] * warm[i] for i in range(3)) for c in (cols or QS01_COLS))
    m = V.stone(name, cols, moss=0, lichen=lichen, scale=scale, flat=flat, grain=grain, speck=speck, wl=wl,
                sat=.12 * (1.6 if tuple(warm) != (1, 1, 1) else 1))
    if moss: K.mossify(m, moss, reach=reach, lichen=.08, col=QS01_MOSS)
    return m


QS01_WARM = (1.22, 1.1, .88)                                          # v002c reviews: read as warm beige-grey in the sheets, not cold


def qs01_stone(name, moss=1.0, reach=.12, wl=None, warm=(1, 1, 1), wet=.35):
    """v002c (reviews #173 / #174): exactly QS01's own stone (build_qs01.creek_stone: K.stone on QS01 colours, speck .11,
    streak .35, grain 95, QS01 moss) - warm beige-grey granite. qs01_granite (scan based) read too cold / blue-grey.
    wl: soft damp band below the water line (light, so a channel interior still reads as stone, not black)."""
    cols = tuple(tuple(c[i] * warm[i] * QS01_WARM[i] for i in range(3)) for c in QS01_COLS)
    m = K.stone(name, cols, speck=.11, moss=0, streak=.35, grain=95)
    if moss: K.mossify(m, moss, reach=reach, lichen=.08, col=QS01_MOSS)
    if wl is not None and wet:
        N, L = m.node_tree.nodes, m.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
        ob = N.new('ShaderNodeTexCoord').outputs['Object']; oz = K.obj_z(N, L)
        edge = K.mth(N, L, 'ADD', oz, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 4, 5, .6, None, ob), .06))
        dmp = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, edge, wl - .02, wl + .08))
        c = B.inputs['Base Color'].links[0].from_socket
        c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', dmp, wet), c, (.55, .5, .42), 'MULTIPLY')
        line = K.mth(N, L, 'MULTIPLY', K.mask(N, L, edge, wl - .05, wl + .01), K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, edge, wl + .02, wl + .06)))
        c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', line, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 3.5, 4, .6, None, ob), .4, .6), .7)), c, QS01_MOSS[1])   # moss along the water line
        L.new(c, B.inputs['Base Color'])
    return m


def joint_mat(name, moss=.75):
    """what shows in the joints between stones: dark soil with moss"""
    m = V.mud(name, wet=.1, tint=(.55, .5, .45)); K.mossify(m, moss, reach=.5, col=QS01_MOSS); return m

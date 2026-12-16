# ---------- 6. 門口（v003）：石砌牆＋剝落灰泥、門框、兩扇拼板舊門（門環）、下一級石階。參考 scene.png ----------
#   門木：灰褐老杉（曬了幾十年、雨水沖過：不是新木的橘色）；牆：下半露石、上半灰泥一塊塊剝掉看得見裡面的石頭；石階：灰色老石，不要花崗石那種黑白芝麻點
DOOR_COLS = ((.020, .017, .014), (.066, .055, .045), (.150, .128, .102))
def door_wood(name, axis):
    m = K.old_wood(name, axis, DOOR_COLS, 1.4)
    N, L = m.node_tree.nodes, m.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    src = B.inputs['Base Color'].links[0].from_socket
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tv'                                   # 每片板子深淺、冷暖都差一點
    c = K.mix(N, L, 1, src, K.ramp(N, L, at.outputs['Fac'], [(0, (.78, .80, .84)), (.5, (1, 1, 1)), (1, (1.22, 1.12, 1.0))]), 'MULTIPLY')
    wz = K._sep_z(N, L, N.new('ShaderNodeNewGeometry').outputs['Position'])
    low = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', wz, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 3, 4, .6), .25)), .25, .6)), .7)
    c = K.mix(N, L, low, c, (.028, .024, .02))                                                     # 門腳：雨水濺、發黑
    st = K.mask(N, L, K.nz(N, L, 1, 6, .6, (6, 6, .35)), .55, .7)                                    # 直向雨痕
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', st, .45), c, (.20, .185, .165))
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .9
    return m
DWZ = door_wood('ST7_DoorWood_Z', 'Z'); DWX = door_wood('ST7_DoorWood_X', 'X')
IR = bpy.data.materials.new('ST7_Iron'); N, L, B = K.nodes(IR)
rs = K.mask(N, L, K.nz(N, L, 40, 6, .65), .5, .62)
L.new(K.mix(N, L, rs, K.ramp(N, L, K.nz(N, L, 120, 4, .6), [(.3, (.018, .017, .016)), (.7, (.05, .045, .04))]), (.15, .07, .03)), B.inputs['Base Color'])
L.new(K.mth(N, L, 'ADD', .45, K.mth(N, L, 'MULTIPLY', rs, .4)), B.inputs['Roughness']); B.inputs['Metallic'].default_value = .7
L.new(K.bump(N, L, K.nz(N, L, 90, 5, .6), .5, .002), B.inputs['Normal'])

for x in (-.52, .52): K.hewn_box('ST07_Jamb', (x, -.02, 1.17), (.17, .22, 2.34), DWZ, wob=.5)
K.hewn_box('ST07_Head', (0, -.02, 2.42), (1.40, .24, .18), DWX, wob=.5)

def leaf(name, x0, w, hinge_side):
    """一扇門：4 片直板（寬窄不一、板縫 4 mm、有一點翹）＋背面兩根橫帶＋正面門環。x0＝靠中間那邊的 x"""
    bm = bmesh.new(); tv = []; n = 4; ws = [R.uniform(.8, 1.2) for _ in range(n)]; ws = [w * a / sum(ws) for a in ws]
    xs = x0
    for i, bw in enumerate(ws):
        k = R.random(); sd = R.uniform(0, 99)
        r = bmesh.ops.create_cube(bm, size=1)['verts']
        for v in r:
            p = v.co.copy(); z = (p.z + .5) * 2.06
            v.co = Vector((xs + hinge_side * ((p.x + .5) * (bw - .004) + .002), p.y * (.045 + .006 * K.fb((sd, z, 0), 1, 2)), .02 + z))
            tv.append(k)
        xs += hinge_side * bw
    o = K.mesh_obj(bm, name, DWZ, smooth=False); K.set_tv(o, tv)
    m = o.modifiers.new('sub', 'SUBSURF'); m.levels = m.render_levels = 0
    for (vv, prop) in ((o, None),):
        pass
    # 細分出面再扭一下，板面不平
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=6, use_grid_fill=True)
    tvl = bm.verts.layers.float.get('tv')
    for v in bm.verts:
        v.co.y += .004 * K.fb(v.co * 3, 1, 3) + .0015 * K.fb(v.co * 25, 1, 2)
        if abs(v.co.z - 2.08) < .01 or v.co.z < .03: v.co.y += .003 * K.fb(v.co * 40, 1, 2)
    bm.to_mesh(o.data); bm.free(); o.modifiers.remove(m)
    for p in o.data.polygons: p.use_smooth = True
    o.location.y = -.13
    xc = x0 + hinge_side * w / 2
    for z in (.45, 1.65): K.hewn_box(name + '_Batten', (xc, -.13 - .045, z), (w - .04, .035, .11), DWX, wob=.3)     # 背面橫帶
    # 門環：圓形鐵座＋環＋頂釘
    cx = x0 + hinge_side * .085; cz = 1.12; y = -.13 + .024
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=.055, depth=.008, location=(cx, y + .004, cz), rotation=(math.pi / 2, 0, 0)); p = bpy.context.object; p.name = name + '_RingPlate'; p.data.materials.append(IR)
    bm = bmesh.new(); bmesh.ops.create_circle(bm, segments=10, radius=.045); bm.to_mesh(p.data) if False else None; bm.free()
    bpy.ops.mesh.primitive_torus_add(major_radius=.042, minor_radius=.0055, major_segments=32, minor_segments=8, location=(cx, y + .016, cz - .05), rotation=(math.pi / 2 - .12, 0, 0)); r = bpy.context.object; r.name = name + '_Ring'; r.data.materials.append(IR)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=.016, location=(cx, y + .01, cz)); s = bpy.context.object; s.name = name + '_RingBoss'; s.scale.y = .6; s.data.materials.append(IR)
    for zz in (.45, 1.65):                                                                         # 釘橫帶的鐵釘頭
        for xx in (.06, w - .06):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=5, radius=.009, location=(x0 + hinge_side * xx, y + .001, zz)); s = bpy.context.object; s.name = name + '_Nail'; s.scale.y = .5; s.data.materials.append(IR)
    return o
leaf('ST07_LeafL', -.028, .42, -1); leaf('ST07_LeafR', .028, .42, 1)

# 牆：石砌牆身（K.rubble_wall，正面原本朝 −Y → 轉 180° 朝屋外 +Y）＋外面一層會剝落的灰泥殼（K.plaster_shell，真的有厚度和缺口）
WS = K.wallstone_mat('ST7_WallStone'); K.mossify(WS, .35, .2, .2)
PL = K.plaster_mat('ST7_Plaster', tint=(.70, .66, .57)); K.mossify(PL, .15, .3, .4)
def wall(name, x0, x1, z0, z1, peel, seed):
    w = x1 - x0
    o = K.rubble_wall(name + '_Stone', w, z1 - z0, WS, seed, t=.3); o.rotation_euler.z = math.pi; o.location = (x1, -.035, z0)
    s = K.plaster_shell(name + '_Plaster', w, z1 - max(z0, .5), PL, seed + 3, .022, .025, (), peel, -.02); s.rotation_euler.z = math.pi; s.location = (x1, -.035, max(z0, .5))
wall('ST07_WallL', -2.4, -.62, 0, 3.0, .02, 4); wall('ST07_WallR', .62, 2.4, 0, 3.0, .05, 9); wall('ST07_WallTop', -.62, .62, 2.52, 3.0, -.05, 13)

# 石階：灰色老石（低對比、顆粒細、有坑和苔），門枕石、門前石板一起換掉花崗石的芝麻點
OLD_GREY = ((.105, .100, .092), (.235, .228, .212))
GS = K.stone('ST7_StepStone', OLD_GREY, .08, .65, .55, 70); K.mossify(GS, .55, .15, .55)
for nm in ('ST07_Slab', 'ST07_PierL', 'ST07_PierR'):
    bpy.data.objects[nm].data.materials[0] = GS
o = K.cut_stone('ST07_Step', (1.9, .55, .2), GS, 5, 1.4, .03); bpy.context.view_layer.update(); o.location = (0, .7, -.16 - max((o.matrix_world @ Vector(c)).z for c in o.bound_box))
bpy.data.objects['ST07_LetterOpen'].hide_render = True                                              # 信先不做（12/12 使用者：先做門口）


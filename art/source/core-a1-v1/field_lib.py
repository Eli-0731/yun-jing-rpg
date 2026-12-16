# 12/07 田的共用做法（從 field_test.py 抽出）：掃描泥土／乾土材質、掃描草葉稻叢、田埂草、Poly Haven 花草
#   village_fields_yard.py 用 exec 到自己的 namespace 裡（避免和村子的 M_SOIL 等名字撞到）
import bpy, bmesh, math, random, os
from mathutils import Vector, Matrix
TX = 'D:/chengtian/tooling/textures/'
R = random.Random(7)
sc = bpy.context.scene
def pbr(name, pre, scale=1.0, tint=(1, 1, 1), disp=0.0, rough_add=0.0):
    """ambientCG 掃描材質（物件座標貼，scale = 每公尺幾張）"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    def img(suf, cs):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(TX + pre + suf + '.jpg'); t.image.colorspace_settings.name = cs
        t.projection = 'BOX'; t.projection_blend = .3      # 12/07 田埂端頭、畦邊垂直面不再拉長
        nt.links.new(mp.outputs['Vector'], t.inputs['Vector']); return t
    c = img('Color', 'sRGB'); ao = img('AmbientOcclusion', 'Non-Color'); rg = img('Roughness', 'Non-Color'); nm_ = img('NormalGL', 'Non-Color')
    mu = nt.nodes.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs['Factor'].default_value = 1
    ci = [i for i in mu.inputs if i.type == 'RGBA']; nt.links.new(c.outputs['Color'], ci[0]); nt.links.new(ao.outputs['Color'], ci[1])
    tn = nt.nodes.new('ShaderNodeMix'); tn.data_type = 'RGBA'; tn.blend_type = 'MULTIPLY'; tn.inputs['Factor'].default_value = 1
    ti = [i for i in tn.inputs if i.type == 'RGBA']; nt.links.new(next(o for o in mu.outputs if o.type == 'RGBA'), ti[0]); ti[1].default_value = (*tint, 1)
    nt.links.new(next(o for o in tn.outputs if o.type == 'RGBA'), b.inputs['Base Color'])
    ma = nt.nodes.new('ShaderNodeMath'); ma.operation = 'ADD'; ma.inputs[1].default_value = rough_add; ma.use_clamp = True
    nt.links.new(rg.outputs['Color'], ma.inputs[0]); nt.links.new(ma.outputs[0], b.inputs['Roughness'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(nm_.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m


def disp_tex(pre):
    t = bpy.data.textures.new(pre + 'D', 'IMAGE'); t.image = bpy.data.images.load(TX + pre + 'Displacement.jpg'); t.image.colorspace_settings.name = 'Non-Color'; return t


def ground_patch(name, size, loc, mat, pre, strength, tile, sub=7):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=int(size[0] * sub * 4), y_subdivisions=int(size[1] * sub * 4), size=1, location=loc)
    o = bpy.context.object; o.name = name; o.scale = (size[0], size[1], 1); bpy.ops.object.transform_apply(scale=True)
    uv = o.data.uv_layers.new(name='UVMap')
    uv.data.foreach_set('uv', [c for l in o.data.loops for c in ((o.data.vertices[l.vertex_index].co.x + loc[0]) * tile, (o.data.vertices[l.vertex_index].co.y + loc[1]) * tile)])
    d = o.modifiers.new('d', 'DISPLACE'); d.texture = disp_tex(pre); d.texture_coords = 'UV'; d.strength = strength; d.mid_level = .5
    o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth = True
    return o


# ---------------- 材質 ----------------
TILE = 1 / 1.6     # 一張貼圖 1.6 m
M_MUD = pbr('Mud', 'Ground036/Ground036_2K-JPG_', TILE, (.55, .48, .4))
M_SOIL = pbr('Soil', 'Ground104/Ground104_2K-JPG_', TILE, (.5, .4, .3))
M_WATER = bpy.data.materials.new('PaddyWater'); M_WATER.use_nodes = True
_b = next(n for n in M_WATER.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
_b.inputs['Base Color'].default_value = (.03, .035, .025, 1); _b.inputs['Roughness'].default_value = .04; _b.inputs['Transmission Weight'].default_value = .85; _b.inputs['IOR'].default_value = 1.33


def card_mat(name, pre, tint, trans=.3, has_opacity=True):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    def img(suf, cs):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(TX + pre + suf + '.jpg'); t.image.colorspace_settings.name = cs; return t
    c = img('Color', 'sRGB'); op = img('Opacity', 'Non-Color'); nmt = img('NormalGL', 'Non-Color')
    vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Tint'
    mu = nt.nodes.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs['Factor'].default_value = 1
    ci = [i for i in mu.inputs if i.type == 'RGBA']; nt.links.new(c.outputs['Color'], ci[0]); nt.links.new(vc.outputs['Color'], ci[1])
    col = next(o for o in mu.outputs if o.type == 'RGBA')
    nt.links.new(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .6; b.inputs['Specular IOR Level'].default_value = .3
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = .6; nt.links.new(nmt.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    tl = nt.nodes.new('ShaderNodeBsdfTranslucent'); nt.links.new(col, tl.inputs['Color'])
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = trans; nt.links.new(b.outputs['BSDF'], mx.inputs[1]); nt.links.new(tl.outputs['BSDF'], mx.inputs[2])
    tp = nt.nodes.new('ShaderNodeBsdfTransparent'); m2 = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(op.outputs['Color'], m2.inputs['Fac']); nt.links.new(tp.outputs['BSDF'], m2.inputs[1]); nt.links.new(mx.outputs['Shader'], m2.inputs[2])
    nt.links.new(m2.outputs['Shader'], out.inputs['Surface'])
    return m


M_BLADE = card_mat('RiceBlade', 'Foliage005/Foliage005_2K-JPG_', None)
M_GRASS = card_mat('GrassBlade', 'Foliage006/Foliage006_2K-JPG_', None)
M_GRAIN = bpy.data.materials.new('RiceGrain'); M_GRAIN.use_nodes = True
_g = next(n for n in M_GRAIN.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); _g.inputs['Roughness'].default_value = .55
_g.inputs['Base Color'].default_value = (.42, .27, .05, 1)   # 穀粒固定金黃（合併後頂點色會丟，f2 穗變白就是這原因）

# Foliage005 圖集：三片橫放的長葉（上＝綠、中＝深綠、下＝枯黃），u 沿葉長
F5 = [(.10, .96, .66, .76), (.11, .94, .44, .52), (.11, .90, .18, .27)]
# Foliage006 圖集：上排四根直立草葉
F6 = [(.07, .11, .03, .97), (.20, .25, .55, .97), (.37, .42, .55, .96), (.51, .56, .54, .97)]


def blade(bm, uvl, tl, base, d_out, h, w, curl, cell, vertical_atlas, tint, nseg=7):
    """一片彎曲的長葉：從 base 往上長，越上越往 d_out 彎垂"""
    u0, u1, v0, v1 = cell; side = Vector((-d_out.y, d_out.x, 0)).normalized()
    vs = []
    for j in range(nseg + 1):
        t = j / nseg
        p = base + Vector((0, 0, h * math.sin(t * math.pi / 2 * (1 - curl * .5)))) + d_out * (h * curl * t * t)
        ww = w * (1 - t * .85)
        vs.append((p - side * ww, p + side * ww, t))
    for j in range(nseg):
        a0, a1, t0 = vs[j]; b0, b1, t1 = vs[j + 1]
        f = bm.faces.new([bm.verts.new(a0), bm.verts.new(a1), bm.verts.new(b1), bm.verts.new(b0)])
        for lp, (s, t) in zip(f.loops, ((0, t0), (1, t0), (1, t1), (0, t1))):
            lp[uvl].uv = (u0 + (u1 - u0) * s, v0 + (v1 - v0) * t) if vertical_atlas else (u0 + (u1 - u0) * t, v0 + (v1 - v0) * s)
            lp[tl] = tint


def mesh_obj(name, bm, mat):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(mat); return o


def rice_hill(seed):
    """一叢稻（一株秧插下去分櫱成的一叢）：18 片金黃葉＋6 根垂穗"""
    rr = random.Random(seed)
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); tl = bm.loops.layers.color.new('Tint')
    for k in range(18):
        a = rr.uniform(0, 6.283); d = Vector((math.cos(a), math.sin(a), 0))
        g = rr.uniform(.85, 1.15)
        tint = (1.05 * g, 1.0 * g, .32 * g, 1) if rr.random() < .6 else (.75 * g, .9 * g, .4 * g, 1)   # 熟稻葉＝黃綠，不是沙色
        cell = F5[2] if rr.random() < .3 else F5[rr.randrange(2)]
        blade(bm, uvl, tl, d * .02, d, rr.uniform(.45, .75), rr.uniform(.008, .012), rr.uniform(.3, .7), cell, False, tint)
    leaves = mesh_obj('RiceLeaves', bm, M_BLADE)
    bm = bmesh.new(); tl = bm.verts.layers.float_color.new('Tint') if False else None
    gb = bmesh.new()
    for k in range(5):
        a = rr.uniform(0, 6.283); d = Vector((math.cos(a), math.sin(a), 0)); hh = rr.uniform(.7, .85)
        pts = []
        for j in range(13):
            t = j / 12
            ang = (math.pi / 2) * max(0, (t - .5) / .5) ** 1.3 * 1.25   # 上半段彎成鉤，穗頭朝下
            pts.append(Vector((0, 0, 0)) if j == 0 else pts[-1] + (d * math.sin(ang) + Vector((0, 0, math.cos(ang)))) * hh / 12)
        for j in range(12):
            m = Matrix.Translation((pts[j] + pts[j + 1]) / 2) @ (pts[j + 1] - pts[j]).to_track_quat('Z', 'Y').to_matrix().to_4x4()
            bmesh.ops.create_cone(gb, cap_ends=False, segments=4, radius1=.0025, radius2=.002, depth=(pts[j + 1] - pts[j]).length, matrix=m)
        for j in range(7, 13):    # 穗：沿垂下那段長出小枝梗掛穀粒
            p = pts[min(12, j)]
            seg = (pts[min(12, j)] - pts[j - 1]).normalized()
            for q in range(11):   # f6：穀粒改細長（長 7 mm、寬 2.5 mm），沿穗軸貼著排、朝下垂，不再像一顆顆圓珠
                o_ = p + Vector((rr.uniform(-.012, .012), rr.uniform(-.012, .012), rr.uniform(-.02, .0)))
                ax = (seg + Vector((rr.uniform(-.4, .4), rr.uniform(-.4, .4), -.3))).normalized()
                m_ = Matrix.Translation(o_) @ ax.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((1, .8, 2.8, 1))
                bmesh.ops.create_icosphere(gb, subdivisions=1, radius=.0025, matrix=m_)
    me = bpy.data.meshes.new('RicePanicle'); gb.to_mesh(me); gb.free()
    po = bpy.data.objects.new('RicePanicle', me); sc.collection.objects.link(po); me.materials.append(M_GRAIN)
    bm.free()
    bpy.ops.object.select_all(action='DESELECT'); leaves.select_set(True); po.select_set(True); bpy.context.view_layer.objects.active = leaves; bpy.ops.object.join()
    return leaves


def grass_tuft(seed, n=26, h=(.12, .3), tint=(.42, .5, .26)):
    rr = random.Random(seed)
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); tl = bm.loops.layers.color.new('Tint')
    for k in range(n):
        a = rr.uniform(0, 6.283); d = Vector((math.cos(a), math.sin(a), 0)); g = rr.uniform(.8, 1.2)
        blade(bm, uvl, tl, d * rr.uniform(0, .06), d, rr.uniform(*h), rr.uniform(.006, .01), rr.uniform(.1, .5), F6[rr.randrange(4)], True, (tint[0] * g, tint[1] * g, tint[2] * g, 1), 5)
    return mesh_obj('Tuft', bm, M_GRASS)


def scatter_copies(src, pts):
    for (p, rz, s) in pts:
        o = bpy.data.objects.new(src.name + 'I', src.data); sc.collection.objects.link(o)
        o.location = p; o.rotation_euler = (0, 0, rz); o.scale = (s, s, s)
    src.hide_render = True; src.location.z = -50



def load_ph(pid):
    """載入 Poly Haven 植物，只回傳 LOD0 網格（藏起來當實例來源）"""
    with bpy.data.libraries.load(TX + f'polyhaven/{pid}/{pid}_2k.blend', link=False) as (src_, dst_):
        dst_.objects = list(src_.objects)
    obs = [o for o in dst_.objects if o and o.type == 'MESH']
    keep = [o for o in obs if o.name.endswith('LOD0') and 'geonodes' not in o.name]
    for o in keep:
        sc.collection.objects.link(o); o.hide_render = True; o.location.z = -50
    return keep

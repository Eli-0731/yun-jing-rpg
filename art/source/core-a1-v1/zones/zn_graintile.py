# 12/14 稻穀貼圖：用真的穀粒模型堆一塊 16 cm 見方（四邊接得起來），從正上方拍出 顏色(含縫隙陰影)、法線、高度 三張
#   blender -b --factory-startup -P zn_graintile.py → zones/tex/Grain_Color.png / Grain_NormalGL.png / Grain_Height.png
import bpy, bmesh, math, random, os
from mathutils import Vector, Matrix
OUT = 'D:/chengtian/4-素材與快取/a1-scene/zones/tex/'; os.makedirs(OUT, exist_ok=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene; R = random.Random(77); T = .16

# 一粒稻穀（帶殼）：長 7.5–8.5 mm、寬 3.2、厚 2.2，兩頭收尖，一側有一條縱溝
bm = bmesh.new()
bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=8, radius=1)
for v in bm.verts:
    x, y, z = v.co
    t = abs(x); sh = (1 - t ** 2.2) ** .55 if t < 1 else 0          # 兩頭收尖
    v.co = Vector((x, y * sh, z * sh))
    if y > .5 * sh and abs(x) < .8: v.co.y -= .12 * sh              # 縱溝
proto = bpy.data.meshes.new('grain'); bm.to_mesh(proto); bm.free()
PV = [v.co.copy() for v in proto.vertices]; PF = [tuple(p.vertices) for p in proto.polygons]

verts, faces, tone = [], [], []
def add(c, rz, tilt, roll, s, tn):
    M = Matrix.Translation(c) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(tilt, 4, 'Y') @ Matrix.Rotation(roll, 4, 'X') @ Matrix.Diagonal((s * .0040, s * .0016, s * .0011, 1))
    b = len(verts); verts.extend(M @ v for v in PV); faces.extend(tuple(i + b for i in f) for f in PF); tone.extend([tn] * len(PV))
N = 0
for layer, cnt in ((0, 2200), (1, 2000), (2, 1300)):              # 三層，越上層越稀
    for _ in range(cnt):
        x, y = R.uniform(0, T), R.uniform(0, T); z = layer * .0019 + R.uniform(0, .0012)
        rz = R.uniform(0, 6.283); tilt = R.gauss(0, .25); roll = R.gauss(0, .5); s = R.uniform(.92, 1.08)
        r_ = R.random(); tn = R.uniform(.55, 1.0) if r_ < .82 else (R.uniform(.15, .35) if r_ < .965 else R.uniform(1.2, 1.4))   # 1.2+＝偏青、<.4＝深褐
        for dx in (-T, 0, T):
            for dy in (-T, 0, T):
                px, py = x + dx, y + dy
                if -.006 < px < T + .006 and -.006 < py < T + .006: add(Vector((px, py, z)), rz, tilt, roll, s, tn)
        N += 1
me = bpy.data.meshes.new('Grains'); me.from_pydata(verts, [], faces); me.update()
at = me.attributes.new('tone', 'FLOAT', 'POINT'); at.data.foreach_set('value', tone)
for p in me.polygons: p.use_smooth = True
go = bpy.data.objects.new('Grains', me); sc.collection.objects.link(go)
bpy.ops.mesh.primitive_plane_add(size=1, location=(T / 2, T / 2, -.0008)); base = bpy.context.object; base.scale = (T * 1.2, T * 1.2, 1)
print('GRAINS', N, len(faces))

# 三種「拍法」用的材質（都用 emission，不受光影響）
def emat(name, build):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); em = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(build(nt), em.inputs['Color']); nt.links.new(em.outputs[0], out.inputs['Surface']); return m


def col_build(nt):
    a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'tone'
    cr = nt.nodes.new('ShaderNodeValToRGB'); E = cr.color_ramp.elements
    E[0].position = .15; E[0].color = (.10, .055, .015, 1); E[1].position = 1.0; E[1].color = (.62, .44, .11, 1)
    e = E.new(.4); e.color = (.30, .18, .045, 1); e2 = E.new(.75); e2.color = (.52, .36, .08, 1)
    g = E.new(1.0); g.position = 1.0
    cg = nt.nodes.new('ShaderNodeValToRGB'); cg.color_ramp.elements[0].color = (0, 0, 0, 1); cg.color_ramp.elements[0].position = 1.15; cg.color_ramp.elements[1].position = 1.25
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 1.15; mr.inputs['From Max'].default_value = 1.3; nt.links.new(a.outputs['Fac'], mr.inputs['Value'])
    nt.links.new(a.outputs['Fac'], cr.inputs['Fac'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(mr.outputs['Result'], mx.inputs['Factor'])
    ci = [i for i in mx.inputs if i.type == 'RGBA']; nt.links.new(cr.outputs['Color'], ci[0]); ci[1].default_value = (.36, .38, .14, 1)
    # 殼上的縱紋
    w = nt.nodes.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = 3; w.inputs['Distortion'].default_value = 2
    gc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(gc.outputs['Object'], w.inputs['Vector'])
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .0035; ao.samples = 16
    m1 = nt.nodes.new('ShaderNodeMix'); m1.data_type = 'RGBA'; m1.blend_type = 'MULTIPLY'; m1.inputs['Factor'].default_value = 1
    c1 = [i for i in m1.inputs if i.type == 'RGBA']; nt.links.new(next(o for o in mx.outputs if o.type == 'RGBA'), c1[0]); nt.links.new(ao.outputs['AO'], c1[1])
    pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 1.6
    return next(o for o in m1.outputs if o.type == 'RGBA')


def nrm_build(nt):
    g = nt.nodes.new('ShaderNodeNewGeometry'); vm = nt.nodes.new('ShaderNodeVectorMath'); vm.operation = 'MULTIPLY_ADD'
    nt.links.new(g.outputs['Normal'], vm.inputs[0]); vm.inputs[1].default_value = (.5, .5, .5); vm.inputs[2].default_value = (.5, .5, .5); return vm.outputs[0]


def hgt_build(nt):
    g = nt.nodes.new('ShaderNodeNewGeometry'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(g.outputs['Position'], sp.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -.001; mr.inputs['From Max'].default_value = .0062; nt.links.new(sp.outputs['Z'], mr.inputs['Value'])
    cb = nt.nodes.new('ShaderNodeCombineXYZ')
    for k in 'XYZ': nt.links.new(mr.outputs['Result'], cb.inputs[k])
    return cb.outputs[0]


MC, MN, MH = emat('C', col_build), emat('N', nrm_build), emat('H', hgt_build)
def bc_build(nt):
    n = nt.nodes.new('ShaderNodeRGB'); n.outputs[0].default_value = (.035, .02, .008, 1); return n.outputs[0]
MB = {'C': emat('BC', bc_build), 'N': MN, 'H': MH}
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = T; cam.location = (T / 2, T / 2, .5)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.use_denoising = False; sc.render.resolution_x = sc.render.resolution_y = 1024
sc.cycles.filter_width = 1.0; sc.world = bpy.data.worlds.new('w')
try:
    pf = bpy.context.preferences.addons['cycles'].preferences; pf.compute_device_type = 'OPTIX'; pf.get_devices()
    for x in pf.devices: x.use = True
    sc.cycles.device = 'GPU'
except Exception as e: print(e)
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_depth = '16'
for key, m in (('Color', MC), ('NormalGL', MN), ('Height', MH)):
    for o in (go, base):
        o.data.materials.clear(); o.data.materials.append(m if o is go else MB['C' if key == 'Color' else key[0]])
    vt = 'Standard' if key == 'Color' else 'Raw'
    try: sc.view_settings.view_transform = vt
    except TypeError: sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    if key != 'Color':
        try: sc.display_settings.display_device = 'sRGB'
        except Exception: pass
    sc.render.filepath = OUT + f'Grain_{key}.png'; bpy.ops.render.render(write_still=True); print('TEX', key, sc.view_settings.view_transform, flush=True)
print('GRAINTILE DONE')

# ZN14 村口土地公小廟（核心組 12/15，村子缺「進村的感覺」）：約 2 m 寬，方石砌三面牆、兩柱、雙坡小瓦頂
# 裡面一塊石供桌、一塊沒刻字的石牌（照規定不刻名字）、銅香爐插著香、兩個供碗；柱上貼褪色的空白紅紙；基座長苔、四周雜草
# blender -b --factory-startup -P zn14_shrine.py -- <tag> [save] [norender]
import bpy, bmesh, math, random, sys
from mathutils import Vector
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
from ct_mats import *

AV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TAG = AV[0] if AV else 't0'
OUT = 'D:/chengtian/4-素材與快取/a1-scene/zones/'
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
rr = random.Random(1414)
WARM = ((.1, .08, .055), (.31, .26, .19))
M_ST = mossify(stone('ZN14_Stone', WARM, speck=.1, moss=.45, streak=.7), .6, .1, .3)
M_BASE = mossify(stone('ZN14_Base', WARM, speck=.1, moss=.4, streak=.3), .45, .1)
M_TILE = tile_mat('ZN14_Tile', .8)
objs = []


def blk(name, size, c, mat=M_ST, rz=0., res=.03, chip=1.0):
    o = cut_stone(name, size, mat, seed=rr.uniform(1, 99), chip=chip, res=res)
    o.location = c; o.rotation_euler = (rr.uniform(-.01, .01), rr.uniform(-.01, .01), rz + rr.uniform(-.012, .012)); objs.append(o); return o


# 基座：兩層台
blk('ZN14_Plinth', (2.3, 1.9, .2), (0, 0, .1), M_BASE, chip=1.4)
blk('ZN14_Plinth2', (2.0, 1.6, .16), (0, .05, .28), M_BASE)
Z0, WD, DP, H = .36, 1.7, 1.25, 1.15
# 後牆、側牆：一層層錯縫方石
for wall in ('back', 'left', 'right'):
    z = Z0; row = 0
    while z < Z0 + H - .05:
        h = rr.uniform(.2, .27) if z + .27 < Z0 + H else Z0 + H - z
        Lw = WD if wall == 'back' else DP
        s = -rr.uniform(0, .2) if row % 2 else 0
        while s < Lw:
            L_ = rr.uniform(.32, .6); s2 = min(Lw, s + L_); a = max(0, s)
            if s2 - a > .08:
                m = (a + s2) / 2
                if wall == 'back': c, sz, rz = (m - WD / 2, DP / 2 - .1, z + h / 2), (s2 - a - .01, .2, h - .008), 0
                else:
                    sx = -1 if wall == 'left' else 1
                    c, sz, rz = (sx * (WD / 2 - .1), m - DP / 2 + .0, z + h / 2), (s2 - a - .01, .2, h - .008), math.pi / 2
                blk(f'ZN14_W{wall}', sz, c, rz=rz)
            s = s2
        z += h; row += 1
# 牆心：石縫後面一層深色灰泥，從石縫看進去不會透光
M_MORT = bpy.data.materials.new('ZN14_Mortar'); M_MORT.use_nodes = True
next(n for n in M_MORT.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.05, .045, .035, 1)
for c, sz in (((0, DP / 2 - .1, Z0 + H / 2), (WD - .1, .12, H)), ((-(WD / 2 - .1), 0, Z0 + H / 2), (.12, DP - .1, H)), (((WD / 2 - .1), 0, Z0 + H / 2), (.12, DP - .1, H))):
    bpy.ops.mesh.primitive_cube_add(location=c); o = bpy.context.object; o.scale = (sz[0] / 2, sz[1] / 2, sz[2] / 2); o.data.materials.append(M_MORT); objs.append(o)
# 前面兩根方石柱＋橫樑
for sx in (-1, 1):
    blk('ZN14_Pillar', (.2, .2, H), (sx * (WD / 2 - .1), -DP / 2 + .1, Z0 + H / 2), res=.025)
blk('ZN14_Lintel', (WD + .1, .26, .2), (0, -DP / 2 + .12, Z0 + H + .1), res=.025)
blk('ZN14_BackBeam', (WD + .1, .26, .2), (0, DP / 2 - .1, Z0 + H + .1), res=.025)
# 屋頂：兩面瓦、屋脊壓一條
RZ = Z0 + H + .2 + .42
for side, rot in ((1, 0), (-1, math.pi)):
    rf = tile_roof(f'ZN14_Roof{side}', 2.3, 1.0, 26, M_TILE, seed=7 + side, pitch=.2, expo=.09, TL=.22)
    rf.location = (-1.15 if side == 1 else 1.15, 0, RZ); rf.rotation_euler.z = rot; objs.append(rf)
rg = blk('ZN14_Ridge', (2.45, .16, .14), (0, 0, RZ + .06), M_ST, res=.025)
for sx in (-1, 1):                                                      # 屋脊兩端微微翹起的小石塊
    e = blk('ZN14_RidgeEnd', (.16, .16, .14), (sx * 1.27, 0, RZ + .12), M_ST, res=.02); e.rotation_euler.y = -sx * .35
# 供桌、石牌、香爐、供碗
blk('ZN14_AltarLegL', (.12, .3, .42), (-.32, .12, Z0 + .21))
blk('ZN14_AltarLegR', (.12, .3, .42), (.32, .12, Z0 + .21))
blk('ZN14_Altar', (.95, .4, .09), (0, .12, Z0 + .465), res=.02)
blk('ZN14_Tablet', (.34, .09, .55), (0, .42, Z0 + .51 + .27), res=.018, chip=.5)
blk('ZN14_TabletBase', (.46, .2, .12), (0, .42, Z0 + .57))
M_BR = bpy.data.materials.new('ZN14_Bronze'); M_BR.use_nodes = True
N, L, B = nodes(M_BR)
c = ramp(N, L, nz(N, L, 8, 6, .6), [(.4, (.05, .045, .03)), (.6, (.12, .11, .07))])
c = mix(N, L, mask(N, L, nz(N, L, 3, 4, .5), .55, .62), c, (.12, .2, .16))                  # 銅綠
L.new(c, B.inputs['Base Color']); B.inputs['Metallic'].default_value = .6; B.inputs['Roughness'].default_value = .55
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=.07, radius2=.1, depth=.11)
for v in bm.verts: v.co.z += Z0 + .51 + .07
for k in range(3):                                                      # 三隻短腳
    a = 6.283 * k / 3
    r_ = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=.012, radius2=.015, depth=.04)
    for v in r_['verts']: v.co += Vector((.055 * math.cos(a), .055 * math.sin(a), Z0 + .51 + .01))
burner = mesh_obj(bm, 'ZN14_Burner', M_BR); burner.location.y = .05; objs.append(burner)
M_ASH = bpy.data.materials.new('ZN14_Ash'); M_ASH.use_nodes = True
next(n for n in M_ASH.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.35, .33, .3, 1)
M_STK = bpy.data.materials.new('ZN14_Incense'); M_STK.use_nodes = True
next(n for n in M_STK.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.35, .04, .02, 1)
bpy.ops.mesh.primitive_cylinder_add(radius=.092, depth=.01, location=(0, .05, Z0 + .51 + .12)); ash = bpy.context.object; ash.data.materials.append(M_ASH); objs.append(ash)
sticks = []
for k in range(9):                                                      # 燒到長短不一的香
    a = rr.uniform(0, 6.283); r_ = rr.uniform(0, .06); h = rr.uniform(.05, .22)
    bpy.ops.mesh.primitive_cylinder_add(radius=.0022, depth=h, vertices=6, location=(r_ * math.cos(a), .05 + r_ * math.sin(a), Z0 + .51 + .12 + h / 2))
    o = bpy.context.object; o.rotation_euler = (rr.uniform(-.12, .12), rr.uniform(-.12, .12), 0); sticks.append(o)
bpy.ops.object.select_all(action='DESELECT')
for o in sticks: o.select_set(True)
bpy.context.view_layer.objects.active = sticks[0]; bpy.ops.object.join(); sticks[0].name = 'ZN14_Incense'; sticks[0].data.materials.append(M_STK); objs.append(sticks[0])
M_CER = bpy.data.materials.new('ZN14_Bowl'); M_CER.use_nodes = True
b_ = next(n for n in M_CER.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b_.inputs['Base Color'].default_value = (.55, .52, .45, 1); b_.inputs['Roughness'].default_value = .3
M_OR = bpy.data.materials.new('ZN14_Orange'); M_OR.use_nodes = True
b_ = next(n for n in M_OR.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b_.inputs['Base Color'].default_value = (.7, .22, .02, 1); b_.inputs['Roughness'].default_value = .45
for sx in (-1, 1):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=.04, radius2=.075, depth=.05)
    bowl = mesh_obj(bm, 'ZN14_Bowl', M_CER); bowl.location = (sx * .28, .1, Z0 + .51 + .03); objs.append(bowl)
    for q in range(3):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.032, segments=14, ring_count=8, location=(sx * .28 + .03 * math.cos(q * 2.1), .1 + .03 * math.sin(q * 2.1), Z0 + .51 + .085 + (.03 if q == 2 else 0)))
        o = bpy.context.object; o.scale.z = .85; o.data.materials.append(M_OR); objs.append(o)
# 柱上貼的紅紙：褪色、空白、邊角翹起剝落
M_PAPER = bpy.data.materials.new('ZN14_Paper'); N, L, B = nodes(M_PAPER)
_uv = N.new('ShaderNodeTexCoord').outputs['UV']
_c = ramp(N, L, nz(N, L, 6, 6, .6, None, _uv), [(.35, (.22, .035, .025)), (.7, (.42, .1, .07))])
_c = mix(N, L, mask(N, L, nz(N, L, 3, 4, .55, None, _uv), .6, .7), _c, (.55, .45, .38))            # 雨水沖淡發白的斑
L.new(_c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .85
pbuf = LeafBuf()
for sx in (-1, 1):
    pbuf.leaf(Vector((sx * (WD / 2 - .1), -DP / 2 - .002, Z0 + H - .08)), Vector((0, 0, -1)), Vector((1, 0, 0)), Vector((0, -1, 0)), .72, .075,
              lambda u: 1 if u < .85 else .7, .0, .02, 0, (1, 1, 1), (.85, .9, .9), 8, 2)
objs.append(pbuf.build('ZN14_RedPaper', M_PAPER))
# 四周雜草
M_G = leaf_mat('ZN14_Grass', (.035, .075, .012), (.10, .17, .03), (.2, .26, .07), 0, .25, .5)
gb = LeafBuf()
for k in range(45):
    a = rr.uniform(0, 6.283); r_ = rr.uniform(1.05, 1.5)
    grass(gb, (r_ * 1.15 * math.cos(a), r_ * math.sin(a), 0), rr, h=rr.uniform(.15, .35), n=rr.randint(14, 30), spread=.05, dry=.15)
objs.append(gb.build('ZN14_Weeds', M_G))

root = bpy.data.objects.new('ZN14_EarthShrine', None); sc.collection.objects.link(root)
for o in objs:
    if o.parent is None: o.parent = root
print('TRIS', sum(len(o.data.polygons) * 2 for o in objs if o.type == 'MESH'))
if 'save' in AV:
    bpy.ops.wm.save_as_mainfile(filepath=OUT + f'ZN14_Shrine_{TAG}.blend')
if 'norender' not in AV:
    bpy.ops.mesh.primitive_plane_add(size=40); gp = bpy.context.object
    gm = bpy.data.materials.new('G'); gm.use_nodes = True
    next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.12, .1, .07, 1)
    gp.data.materials.append(gm)
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.62, .76, .95, 1)
    sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); sc.collection.objects.link(sun)
    sun.data.energy = 4.5; sun.data.color = (1, .95, .86); sun.data.angle = .012; sun.rotation_euler = (math.radians(47), 0, math.radians(-34))
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 64; sc.cycles.use_denoising = True
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
        for d in pr.devices: d.use = True
        sc.cycles.device = 'GPU'
    except Exception: pass
    sc.view_settings.view_transform = 'AgX'; sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam
    for k, (loc, tg, lens) in {'A': ((2.8, -5.2, 1.9), (0, 0, 1.0), 32), 'B': ((.5, -2.0, 1.2), (0, .2, .95), 32)}.items():
        cam.location = loc; cam.data.lens = lens; cam.rotation_euler = (Vector(tg) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = OUT + f'zn14_{TAG}_{k}.png'; bpy.ops.render.render(write_still=True); print('SHOT', k, flush=True)
print('ZN14 DONE')

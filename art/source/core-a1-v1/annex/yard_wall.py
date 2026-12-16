# 12/16 院牆（核心自製，跟村裡房子同一套材質）：石砌牆腳＋灰泥牆身（灰泥殼、零星剝落）＋雙坡瓦牆頭
#   blender -b --factory-startup -P yard_wall.py -- [save]
import bpy, sys, math
from mathutils import Vector
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
QUICK = False; sc = bpy.context.scene; TEXD = None
exec(open('D:/chengtian/4-素材與快取/a1-scene/qx_house_lib.py', encoding='utf-8').read()); load_lib(globals(), seed=216)
def wall_piece(tag, L, x0=0.0):
    a, b = x0 - L / 2, x0 + L / 2
    stone_course(a, b, -.24, .24, 0, .55, tag + '_Plinth')
    wall_slab(tag + '_WallF', [(a + .02, .5), (b - .02, .5), (b - .02, 1.62), (a + .02, 1.62)], -.2, 'y', thick=.2, outer=-1)
    wall_slab(tag + '_WallB', [(a + .02, .5), (b - .02, .5), (b - .02, 1.62), (a + .02, 1.62)], 0.0, 'y', thick=.2, outer=1)
    for sgn in (1, -1):
        tile_roof_plane((x0, 0, 1.86), L + .2, .42, (0, sgn, 0), 27, tag + '_Cap%d' % (sgn > 0), sag=.01)
    ridge((a - .05, 0, 0), (b + .05, 0, 0), 1.66, tag + '_Ridge')
wall_piece('YW_S', 2.0, 0)
build_plaster(cell=.05, seed=216, peel_lo=-.04, peel_hi=-.3, thr=.66)
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name.startswith(('YW_A', 'QX_PlasterShell')) and o.location.x < 2.9: pass
ms_ = [o for o in bpy.data.objects if o.type == 'MESH']
for o in ms_:
    for m in o.modifiers:
        bpy.context.view_layer.objects.active = o
        try: bpy.ops.object.modifier_apply(modifier=m.name)
        except Exception as e: print('MOD', o.name, e)
bpy.ops.object.select_all(action='DESELECT')
for o in ms_: o.select_set(True)
bpy.context.view_layer.objects.active = ms_[0]; bpy.ops.object.join(); ms_[0].name = 'YW_Seg'
print('WALL DONE', len([o for o in bpy.data.objects if o.type == 'MESH']), flush=True)
if 'save' in sys.argv: bpy.ops.wm.save_as_mainfile(filepath='D:/chengtian/4-素材與快取/a1-scene/annex/YW_Seg_v001.blend')

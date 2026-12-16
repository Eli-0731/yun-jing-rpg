# 12/07 GT02 重烘前置：把 village_camphor.py 裡 12/05 的「根鑽進土裡、根尖斷口埋進土」套到 camphor 檔本身（高模與 lo0/1/2），
#   另存 <name>_draped.blend，給 camphor_bake.py（GT_SUFFIX=_draped）用。樹台 PZ01_Top 從村子場景取。
#   blender -b --factory-startup -P camphor_drape.py -- camphor_hi
import bpy, sys, math, time, textwrap
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

NAME = sys.argv[sys.argv.index('--') + 1]
SRC = 'D:/chengtian/4-素材與快取/bark-sample/'
A1 = 'D:/chengtian/4-素材與快取/a1-scene/'
bpy.ops.wm.open_mainfile(filepath=SRC + NAME + '.blend')
sc = bpy.context.scene
with bpy.data.libraries.load(A1 + 'village/A1_village.blend', link=False) as (a, b):
    b.objects = ['PZ01_Top']
tp = b.objects[0]; sc.collection.objects.link(tp)
GCO = bpy.data.collections.new('GT_CamphorHi')
for o in bpy.data.objects:
    if o.type == 'MESH' and o is not tp: GCO.objects.link(o)
_ct0 = time.time()
src = open(A1 + 'village_camphor.py', encoding='utf-8').read()
i0 = src.index('    # 露在土面上的空心斷口'); i1 = src.index("    print('ROOT TIPS'")
blk = textwrap.dedent(src[i0:i1]) + "print('ROOT TIPS', nt, flush=True)\n"
exec(compile(blk, 'village_camphor_rootblock', 'exec'), globals())
bpy.data.objects.remove(tp, do_unlink=True)
bpy.data.collections.remove(GCO)
bpy.ops.wm.save_as_mainfile(filepath=SRC + NAME + '_draped.blend')
print('DRAPED', NAME, flush=True)

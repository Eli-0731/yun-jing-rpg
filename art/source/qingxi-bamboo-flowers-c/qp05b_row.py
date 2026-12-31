"""The four QP05 sheds as exported, side by side in one daylight.

  blender -b --factory-startup -P qp05b_row.py -- <out dir> <LOD0|LOD1|LOD2> [name of the picture]
"""
from pathlib import Path
import sys
import bpy
from mathutils import Matrix

HERE = Path(__file__).resolve().parent
for p in (HERE, HERE.parent / 'qingxi-interiors-c'):
    sys.path.insert(0, str(p))
import qn_gpu              # noqa: E402
from qp06b_view import daylight, shoot   # noqa: E402

EXPORTS = HERE.parents[1] / 'exports/qingxi-bamboo-flowers-c/QP05'
ROW = (('QP05_Board_A', -3.95), ('QP05_Tile_A', -1.20), ('QP05_Lean_A', 1.35), ('QP05_Half_A', 3.75))

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    out, lod = Path(a[0]), a[1]
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    for k, x in ROW:
        with bpy.data.libraries.load(str(EXPORTS / k / f'{k}.blend')) as (src, dst):
            dst.objects = [n for n in src.objects if n.endswith('_' + lod)]
        for o in dst.objects:
            sc.collection.objects.link(o)
            o.parent = None
            o.matrix_world = Matrix.Translation((x, 0, 0))
    qn_gpu.use_gpu(sc)
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    daylight(sc)
    for n, v in (('row', dict(loc=(-1.3, -11.6, 2.45), look=(-0.18, 0, 0.72), lens=36, res=(2400, 900))),
                 ('row_front', dict(loc=(0, -26, 1.0), look=(0, 0, 0.78), lens=92, res=(2400, 700)))):
        shoot(sc, f'{a[2] if len(a) > 2 else "QP05"}_{n}', v, out, 64)

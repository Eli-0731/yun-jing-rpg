"""Look at the QP05 sheds in one daylight, before the bake or as exported.

  blender -b --factory-startup -P qp05b_view.py -- <file.blend[,file.blend..]> <out dir> <prefix[,prefix..]> <mat|clay|LOD0|LOD1|LOD2> <view,view|all>
mat, clay: a model file of build_qp05b.py (all its meshes); LODn: an exported file. Views front, side (from the right, the low eave on the
left) and back are those of the three-view drawings; design is the slanting view of the design pictures; the others are close.
"""
from pathlib import Path
import math
import sys
import bpy
from mathutils import Vector as V

HERE = Path(__file__).resolve().parent
for p in (HERE, HERE.parent / 'qingxi-interiors-c'):
    sys.path.insert(0, str(p))
import qn_gpu              # noqa: E402
from qp06b_view import daylight, shoot   # noqa: E402

c = V((0, 0, 0.78))
far = dict(look=c, lens=195, res=(1300, 900))
VIEWS = {
    'front': dict(loc=(0, -14, 0.95), **far), 'side': dict(loc=(14, 0, 0.95), look=c, lens=195, res=(620, 900)), 'back': dict(loc=(0, 14, 0.95), **far),
    'design': dict(loc=(-2.5, -3.6, 1.55), look=(0.05, 0, 0.72), lens=42, res=(1300, 1000)), 'eye': dict(loc=(1.5, -2.7, 1.62), look=(-0.05, 0, 0.74), lens=32, res=(1300, 1000)),
    'roof': dict(loc=(-0.9, -1.9, 2.55), look=(0.05, 0.05, 1.30), lens=40, res=(1300, 950)), 'roof_near': dict(loc=(0.55, -1.0, 1.95), look=(0.28, 0.0, 1.32), lens=50, res=(1200, 900)),
    'pile': dict(loc=(0.15, -1.35, 0.85), look=(0.0, 0, 0.60), lens=45, res=(1300, 950)), 'near': dict(loc=(-0.35, -0.85, 0.62), look=(-0.30, 0, 0.55), lens=50, res=(1200, 900)),
    'corner': dict(loc=(-1.55, -1.25, 1.25), look=(-0.72, -0.10, 0.98), lens=50, res=(1100, 950)), 'corner_r': dict(loc=(1.55, -1.25, 1.25), look=(0.72, -0.10, 0.98), lens=50, res=(1100, 950)),
    'foot': dict(loc=(-1.0, -1.5, 0.55), look=(-0.62, -0.2, 0.16), lens=45, res=(1200, 850)), 'foot_r': dict(loc=(1.05, -1.5, 0.60), look=(0.55, -0.2, 0.16), lens=45, res=(1200, 850)),
    'under': dict(loc=(0.85, -1.35, 0.95), look=(0.25, 0.1, 1.28), lens=35, res=(1200, 850)), 'fork': dict(loc=(1.25, -1.05, 1.12), look=(0.63, -0.26, 0.92), lens=60, res=(1000, 950)), 'left': dict(loc=(-14, 0, 0.95), look=c, lens=195, res=(620, 900)), 'backq': dict(loc=(2.3, 2.9, 1.6), look=(0, 0, 0.75), lens=38, res=(1200, 950)),
}

if __name__ == '__main__':
    files, out, pre, mode, names = sys.argv[sys.argv.index('--') + 1:][:5]
    Path(out).mkdir(parents=True, exist_ok=True)
    for f, q in zip(files.split(','), pre.split(',')):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        with bpy.data.libraries.load(str(Path(f).resolve())) as (src, dst):
            dst.objects = [k for k in src.objects if not mode.startswith('LOD') or k.endswith('_' + mode)]
        for o in dst.objects:
            if o.type == 'MESH' and not o.name.startswith('_Tmp'):
                sc.collection.objects.link(o)
                o.parent = None
                if mode == 'clay':
                    m = bpy.data.materials.get('Clay') or bpy.data.materials.new('Clay')
                    m.use_nodes = True
                    next(k for k in m.node_tree.nodes if k.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (0.42, 0.40, 0.37, 1)
                    o.data.materials.clear(); o.data.materials.append(m)
        qn_gpu.use_gpu(sc)
        sc.cycles.use_denoising = True
        sc.view_settings.view_transform = 'AgX'
        sc.view_settings.look = 'AgX - Medium High Contrast'
        daylight(sc)
        for n, v in VIEWS.items():
            if names == 'all' or n in names.split(','):
                shoot(sc, f'{q}_{n}', v, out, 32 if mode == 'clay' else 48)

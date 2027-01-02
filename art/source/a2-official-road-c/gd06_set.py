"""The three paving patches on one stretch of road, with the handcart VG05 standing in the tracks of GD06c: only for looking.
  blender -b --factory-startup -P gd06_set.py -- <out.blend>          puts the exported pieces together (LOD0)
  blender -b --factory-startup -P gd_view.py -- gd06_set <out> <out.blend> all LOD0 standin"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
LAID = (('GD06a_Paving_Whole', -3.0), ('GD06b_Paving_Remains', 0.0), ('GD06c_Paving_Crushed', 3.0))
STANDIN = ('VG05_v001.glb', (0.0, 4.25, 0.008), 90)
VIEWS = {
    'road': dict(loc=(0.95, -6.6, 1.62), look=(0.02, -1.2, 0.0), lens=35, res=(1600, 1000)),
    'roadS1': dict(warm=True, loc=(-0.75, -6.5, 1.62), look=(0.05, -1.3, 0.0), lens=35, res=(1600, 1000)),
    'high': dict(loc=(6.2, -5.6, 5.4), look=(0.0, 0.1, 0.0), lens=36, res=(1600, 1100)),
    'wheel': dict(loc=(0.95, 1.45, 0.85), look=(0.20, 3.55, 0.08), lens=40, res=(1600, 1000)),
}


def VIEW_GROUND(sc):
    import gd06
    return gd06.view_ground(sc)


if __name__ == '__main__' and '--' in sys.argv:
    import bpy
    out = sys.argv[sys.argv.index('--') + 1]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for a, y in LAID:
        f = ROOT / 'art/exports/a2-official-road-c' / a / f'{a}.blend'
        with bpy.data.libraries.load(str(f), link=False) as (src, dst):
            dst.objects = [n for n in src.objects if n.endswith('_LOD0')]
        for o in dst.objects:
            bpy.context.scene.collection.objects.link(o)
            o.parent = None
            o.location.y += y
    bpy.ops.file.make_paths_absolute()
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print('SET', [o.name for o in bpy.context.scene.objects])

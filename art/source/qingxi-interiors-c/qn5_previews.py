"""Preview pictures of the exported QN05-QN07 pieces, rendered from the delivered .blend files.

  blender -b --factory-startup -P qn5_previews.py -- <folder for the single renders> <ID/Asset> ...
  python qn5_previews.py <folder for the single renders> <ID/Asset> ...        puts them together in art/previews/<set>/<ID>/:
      <asset>_views.jpg            front, from above right, back, close-up (LOD0 with the baked textures)
      <asset>_LOD0_LOD1_LOD2.jpg   the three levels from the same place
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SET = 'qingxi-interiors-c'


def render(out, names):
    import bpy
    sys.path.insert(0, str(HERE))
    import qn5_kit as K
    for n in names:
        pid, asset = n.split('/')
        item = asset[len(pid) + 1:]
        for lod, only in (('LOD0', None), ('LOD1', ('over',)), ('LOD2', ('over',))):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            K.view(pid, item, None, Path(out) / asset / lod, 'file', lod, only)


def sheets(out, names):
    from PIL import Image
    for n in names:
        pid, asset = n.split('/')
        item = asset[len(pid) + 1:]
        d = Path(out) / asset
        dst = ROOT / 'art/previews' / SET / pid
        dst.mkdir(parents=True, exist_ok=True)
        rows = {'views': [d / 'LOD0' / f'{item}_{k}.png' for k in ('front', 'over', 'back', 'close0')],
                'LOD0_LOD1_LOD2': [d / k / f'{item}_over.png' for k in ('LOD0', 'LOD1', 'LOD2')]}
        for k, fs in rows.items():
            ims = [Image.open(f).convert('RGB') for f in fs]
            s = Image.new('RGB', (sum(i.width for i in ims), ims[0].height))
            x = 0
            for i in ims:
                s.paste(i, (x, 0)); x += i.width
            s.save(dst / f'{asset}_{k}.jpg', quality=88)
        print(asset)


if __name__ == '__main__':
    blender = 'bpy' in sys.modules
    a = sys.argv[sys.argv.index('--') + 1:] if blender else sys.argv[1:]
    (render if blender else sheets)(a[0], a[1:])

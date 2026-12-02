"""C's 11/28 A1 pack, batch C (yard props: YP01 vegetable plot, YP04 stone mortar, YP05 wooden bench, YP06 drying mat, YP07 potted
plants, YP17 water dippers and basins, WT01 washing stone): build, bake and export on Josh's
village-houses-b pipeline, with the batch-A texture outputs (Albedo / Normal / ORM / MaskURP) from a1-pavilion-cottage-c/build_a1.py.

  blender -b --factory-startup -P art/source/a1-yard-props-c/build_c.py -- YP01_01_VegBed [...] [--force]
  ... -- <ID> --preview <dir>        procedural look only (no bake, no export)

Nothing in village-houses-b or a1-pavilion-cottage-c is copied or changed: build_a1 is imported (its bake / export_materials_multi
swap stays in force) and the asset list is replaced by this batch's.
Outputs go to art/exports/a1-yard-props-c/<ID>/, art/previews/a1-yard-props-c/<ID>/, art/source/a1-yard-props-c/blend/.
"""
import sys, json
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'a1-pavilion-cottage-c')); sys.path.insert(0, str(HERE))
import build_a1
bvh = build_a1.bvh
from ti_core import S

PKG = 'a1-yard-props-c'
MODS = ('yp01', 'yp04', 'yp05', 'yp06', 'yp07', 'yp17', 'wt01')
bvh.KIT = PKG; build_a1.PKG = PKG
bvh.ASSETS.clear()
for mod in MODS:
    try:
        __import__(mod).register(bvh.ASSETS)
    except ImportError as e:
        if mod not in str(e): raise
for mod in MODS:
    m = sys.modules.get(mod)
    if m and hasattr(m, 'checks'): setattr(bvh, f'{mod}_checks', m.checks)


def tidy_info(aid):
    build_a1.tidy_info(aid)
    f = bvh.ART / 'exports' / PKG / aid / 'model_info.json'
    if not f.exists(): return
    d = json.loads(f.read_text(encoding='utf-8'))
    d['textures_note'] = 'baked atlas: Albedo (sRGB), Normal (OpenGL +Y), ORM (R AO, G roughness, B metallic), MaskURP (R metallic, G AO, A smoothness)' + \
        ('; roof tiles: shared VL_RoofTiles_* (Josh)' if any('RoofTiles' in m for m in d.get('materials', [])) else '')
    f.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    force = '--force' in argv; ids = [a for a in argv if a in bvh.ASSETS] or list(bvh.ASSETS)
    if '--preview' in argv:
        out = Path(argv[argv.index('--preview') + 1])
        for aid in ids: bvh.preview(aid, out)
    else:
        for aid in ids:
            bvh.run(aid, force); tidy_info(aid)

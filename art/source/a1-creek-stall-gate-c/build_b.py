"""C's 11/28 A1 pack, batch B (DK01 creekside platform, MS04 bamboo rack stall, GT01 yard gate): build, bake and export on Josh's
village-houses-b pipeline, with the batch-A texture outputs (Albedo / Normal / ORM / MaskURP) from a1-pavilion-cottage-c/build_a1.py.

  blender -b --factory-startup -P art/source/a1-creek-stall-gate-c/build_b.py -- DK01_01_CreekPlatform [...] [--force]
  ... -- <ID> --preview <dir>        procedural look only (no bake, no export)

Nothing in village-houses-b or a1-pavilion-cottage-c is copied or changed: build_a1 is imported (its bake / export_materials_multi
swap stays in force) and the asset list is replaced by this batch's.
Outputs go to art/exports/a1-creek-stall-gate-c/<ID>/, art/previews/a1-creek-stall-gate-c/<ID>/, art/source/a1-creek-stall-gate-c/blend/.
"""
import sys, json
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'a1-pavilion-cottage-c')); sys.path.insert(0, str(HERE))
import build_a1
bvh = build_a1.bvh
from ti_core import S

PKG = 'a1-creek-stall-gate-c'
bvh.KIT = PKG; build_a1.PKG = PKG
bvh.ASSETS.clear()
for mod in ('dk01', 'ms04', 'gt01'):
    try:
        __import__(mod).register(bvh.ASSETS)
    except ImportError as e:
        if mod not in str(e): raise
for mod in ('dk01', 'ms04', 'gt01'):
    m = sys.modules.get(mod)
    if m and hasattr(m, 'checks'): setattr(bvh, f'{mod}_checks', m.checks)


_bake = bvh.pl.bake
def bake(tex_dir, size, objs=None, prefix=None):
    if prefix == 'MS04_01_HerbRack':
        import herb_cells
        return herb_cells.bake(_bake,tex_dir,size,objs,prefix)
    return _bake(tex_dir,size,objs=objs,prefix=prefix)
bvh.pl.bake = bake


_merge = bvh.merge_per_lod
def merge_per_lod():
    _merge()
    if (S.get('prop') or {}).get('kind') == 'gt01': sys.modules['gt01'].place_leaves()
bvh.merge_per_lod = merge_per_lod


def tidy_info(aid):
    build_a1.tidy_info(aid)
    f = bvh.ART / 'exports' / PKG / aid / 'model_info.json'
    if not f.exists(): return
    d = json.loads(f.read_text(encoding='utf-8'))
    d['textures_note'] = 'baked atlas: Albedo (sRGB), Normal (OpenGL +Y), ORM (R AO, G roughness, B metallic), MaskURP (R metallic, G AO, A smoothness)' + \
        ('; roof tiles: shared VL_RoofTiles_* (Josh)' if any('RoofTiles' in m for m in d.get('materials', [])) else '')
    if (aid == 'GT01_01_YardGate' and d.get('version') in ('v003', 'v004')) or (aid.startswith('GT01_') and d.get('version') == 'v002' and aid != 'GT01_01_YardGate'):
        d['textures_note'] = d['textures_note'].replace('shared VL_RoofTiles_* (Josh)', 'local matte grey clay VL_RoofTiles_* variant (pores from Bricks058), moss cushions in the channels')
        d['modeling_method'] = bvh.ASSETS[aid]['method']
        d['unity']['materials']['M_' + aid + '_RoofTiles']['uv'] = 'own (tile cells, local dark variant)'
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

"""C's 11/28 A1 pack, batch A (PV01 pavilion, VH06 cottage): build, bake and export on Josh's village-houses-b pipeline.

  blender -b --factory-startup -P art/source/a1-pavilion-cottage-c/build_a1.py -- VH06_01_WoodshedCottage [...] [--force]
  ... -- <ID> --preview <dir>        procedural look only (no bake, no export)

The house kit (ti_core, ti_mats, cr_mats, vl_mats, vh_wood, vl_roof, vh_roof, vh_court, ti_pipeline) is imported from
art/source/village-houses-b/ and not copied or changed; build_village_houses_b.run() does join, UV atlas, bake, LODs, collision,
FBX/GLB, ten views and validation. Two things are swapped in from here, because the 11/28 standard asks for
Albedo / Normal / ORM / MaskURP textures:
  bake()                    as ti_pipeline.bake, plus an AO pass; writes <set>_Albedo, _Normal, _ORM (R AO, G rough, B metal),
                            _MaskURP (R metal, G AO, A smoothness) instead of BaseColor / Roughness / Metallic / MetallicSmoothness.
  export_materials_multi()  the baked materials read those files.
The shared roof-tile texture (VL_Shared VL_RoofTiles_*) is Josh's and keeps its own names.
Outputs go to art/exports/a1-pavilion-cottage-c/<ID>/, art/previews/a1-pavilion-cottage-c/<ID>/, art/source/a1-pavilion-cottage-c/blend/.
"""
import bpy, sys, json
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
KIT_DIR = HERE.parent / 'village-houses-b'
sys.path.insert(0, str(KIT_DIR)); sys.path.insert(0, str(HERE))
import build_village_houses_b as bvh
import ti_pipeline as pl
from ti_core import S
from ti_mats import MAT_INFO

PKG = 'a1-pavilion-cottage-c'
bvh.KIT = PKG
bvh.ASSETS.clear()
import vh06
vh06.register(bvh.ASSETS)
try:
    import pv01
    pv01.register(bvh.ASSETS)
    import pv01r
    pv01r.register(bvh.ASSETS)
except ImportError:
    pass


def bake(tex_dir, size, objs=None, prefix=None):
    scene = bpy.context.scene; scene.render.engine = 'CYCLES'
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
        for d in prefs.devices: d.use = True
        scene.cycles.device = 'GPU'
    except Exception:
        scene.cycles.device = 'CPU'
    scene.render.bake.margin = 0; scene.render.bake.use_clear = False
    objs = objs or list(S['lod0'].values())
    mats = {m for o in objs for m in o.data.materials if not MAT_INFO[m.name]['own_uv']}
    own = {m for o in objs for m in o.data.materials if MAT_INFO[m.name]['own_uv']}
    a = prefix or S['asset']; imgs = {}
    passes = [('BaseColor', 'OUT_COLOR', True, 16), ('Roughness', 'OUT_ROUGH', False, 4), ('Metallic', 'OUT_METAL', False, 4),
              ('Normal', None, False, 4), ('AO', 'AO', False, 64)]
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    dummy = pl._img('Bake_Dummy', 16)
    for label, node_name, color, samples in passes:
        img = pl._img(f'{a}_{label}_work', size, color, True); img.pixels.foreach_set(np.zeros(size * size * 4, np.float32))
        scene.cycles.samples = samples
        for m in mats | own:
            nt = m.node_tree; tn = nt.nodes.new('ShaderNodeTexImage'); tn.name = 'BAKE_TARGET'
            tn.image = img if m in mats else dummy; nt.nodes.active = tn
            if node_name and node_name != 'AO':
                em = nt.nodes.new('ShaderNodeEmission'); em.name = 'BAKE_EMIT'; em.inputs['Strength'].default_value = 1
                src = nt.nodes[node_name].outputs[0]
                if src.type == 'VALUE':
                    cmb = nt.nodes.new('ShaderNodeCombineColor'); cmb.name = 'BAKE_CMB'
                    for i in range(3): nt.links.new(src, cmb.inputs[i])
                    src = cmb.outputs[0]
                nt.links.new(src, em.inputs['Color']); nt.links.new(em.outputs[0], nt.nodes['OUTPUT'].inputs['Surface'])
        if node_name == 'AO':
            scene.world = scene.world or bpy.data.worlds.new('W'); scene.world.light_settings.distance = .6
            bpy.ops.object.bake(type='AO')
        elif node_name: bpy.ops.object.bake(type='EMIT')
        else: bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT')
        for m in mats | own:
            nt = m.node_tree
            for nm in ('BAKE_TARGET', 'BAKE_EMIT', 'BAKE_CMB'):
                if nm in nt.nodes: nt.nodes.remove(nt.nodes[nm])
            bs = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
            nt.links.new(bs.outputs[0], nt.nodes['OUTPUT'].inputs['Surface'])
        imgs[label] = pl.fill_gaps(img, f'{a}_{label}', size, color, (.5, .5, 1.) if label == 'Normal' else (1., 1., 1.) if label == 'AO' else (0., 0., 0.))
        print('BAKED', a, label, flush=True)
    tex_dir.mkdir(parents=True, exist_ok=True)
    px = lambda im: np.array(im.pixels[:], dtype=np.float32).reshape(size, size, 4)
    files = {}
    def save(label, im):
        im.filepath_raw = str(tex_dir / f'{a}_{label}.png'); im.file_format = 'PNG'; im.save(); files[label] = im.filepath_raw
    alb = imgs['BaseColor']; alb.name = f'{a}_Albedo'; save('Albedo', alb)
    save('Normal', imgs['Normal'])
    ao = np.clip(px(imgs['AO'])[..., 0], 0, 1); ao = .35 + .65 * ao                    # soft: the colour already carries the shader's cavity AO
    rough = px(imgs['Roughness'])[..., 0]; met = px(imgs['Metallic'])[..., 0]; one = np.ones_like(ao)
    for label, arr in (('ORM', np.dstack([ao, rough, met, one])), ('MaskURP', np.dstack([met, ao, 0 * one, 1 - rough]))):
        im = pl._img(f'{a}_{label}', size, False, True); im.pixels.foreach_set(arr.astype(np.float32).ravel()); save(label, im)
    for label in ('Roughness', 'Metallic', 'AO'):
        bpy.data.images.remove(imgs[label])
    S['tex'] = {k: Path(v) for k, v in files.items()}
    S.setdefault('tex_sets', {})[a] = S['tex']
    return S['tex']


def export_materials_multi(cfg):
    a = S['asset']; mats = {}
    atlas_of = {g: name for name, groups in cfg['atlases'].items() for g in groups}
    def load(p, color):
        im = bpy.data.images.load(str(p), check_existing=True); im.colorspace_settings.name = 'sRGB' if color else 'Non-Color'; return im
    def baked(name):
        if name in mats: return mats[name]
        tex = S['tex_sets'][a if name == 'Main' else f'{a}_{name}']
        m = bpy.data.materials.new(f'M_{a}_{name}'); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
        def t(im):
            n = nt.nodes.new('ShaderNodeTexImage'); n.image = im; return n
        nt.links.new(t(load(tex['Albedo'], True)).outputs['Color'], bs.inputs['Base Color'])
        sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(t(load(tex['ORM'], False)).outputs['Color'], sp.inputs['Color'])
        nt.links.new(sp.outputs['Green'], bs.inputs['Roughness']); nt.links.new(sp.outputs['Blue'], bs.inputs['Metallic'])
        nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t(load(tex['Normal'], False)).outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs[0], bs.inputs['Normal'])
        bs.inputs['Specular IOR Level'].default_value = .35
        m['unity'] = {'shader': 'Universal Render Pipeline/Lit', 'BaseColor': Path(tex['Albedo']).name, 'Normal': Path(tex['Normal']).name,
                      'MetallicSmoothness': Path(tex['MaskURP']).name, 'Occlusion': Path(tex['MaskURP']).name + ' (G)', 'ORM': Path(tex['ORM']).name}
        mats[name] = m; return m
    roofm = None
    for lv, groups in S['lods'].items():
        for g, o in groups.items():
            me = o.data
            if g == 'Roof':
                m = me.materials[0]
                if not m.name.startswith('M_'):
                    m.name = f'M_{a}_RoofTiles'
                    m['unity'] = {'shader': 'Universal Render Pipeline/Lit', 'BaseColor': 'VL_RoofTiles_BaseColor.png', 'Normal': 'VL_RoofTiles_Normal.png',
                                  'MetallicSmoothness': 'VL_RoofTiles_MetallicSmoothness.png', 'uv': 'own (tile cells, shared VL texture)'}
                roofm = m; continue
            me.materials.clear(); me.materials.append(baked(atlas_of[g]))
            me.polygons.foreach_set('material_index', [0] * len(me.polygons)); me.update()
    if roofm: mats['RoofTiles'] = roofm
    return mats


pl.bake = bake
bvh.export_materials_multi = export_materials_multi


def vh06_checks(aid, check, cfg):
    from vl_checks import _bvh
    body = _bvh([o for g, o in S['lods'][0].items() if not g.startswith('Detail_')])
    down = lambda x, y: (lambda h: round(h[0].z, 3) if h else None)(body((x, y, 12.), (0, 0, -1)))
    lo, hi = pl.eval_bounds(list(S['lods'][0].values()))
    c = vh06.HC(); s = vh06.V['side']
    ridge = down(c, 0.); eave = down(c, -vh06.YH - .3); shed = down(c + s * (vh06.XH + .15 + vh06.LEAN / 2), 0.)
    check('ridge_along_x_over_front', ridge and eave and ridge > eave + .8 and hi.z <= 5.1, {'ridge_m': ridge, 'front_eave_m': eave, 'top_m': round(hi.z, 3)})
    check('lean_to_lower_than_eave', shed and eave and shed < eave - .3 and shed > 1.6, {'lean_to_roof_m': shed, 'main_eave_m': eave})
    return {'ridge_m': ridge, 'lean_to_m': shed}


bvh.vh06_checks = vh06_checks


def tidy_info(aid):
    """model_info: the reference line names the picked three-view, the Unity line points to this package's check."""
    f = bvh.ART / 'exports' / PKG / aid / 'model_info.json'
    if not f.exists(): return
    d = json.loads(f.read_text(encoding='utf-8')); cfg = bvh.ASSETS[aid]
    d['reference'] = f"art/references/{cfg['ref'].split('/')[0]}/prompt.txt (three-view {cfg['ref'].split('/')[1]}; sizes from the work pack)"
    d['unity_import_verified'] = f'see art/previews/{PKG}/unity/report.txt'
    d['textures_note'] = 'baked atlases: Albedo (sRGB), Normal (OpenGL +Y), ORM (R AO, G roughness, B metallic), MaskURP (R metallic, G AO, A smoothness); roof tiles: shared VL_RoofTiles_* (Josh)'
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

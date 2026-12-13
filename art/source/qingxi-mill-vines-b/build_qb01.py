"""QB01 water mill (work pack 2026-12-04 B, batch 1): builds on the village-houses-b pipeline (build_village_houses_b.py), exports to
art/exports/qingxi-mill-vines-b/<ID>/ (blend in art/source/qingxi-mill-vines-b/blend/, previews in art/previews/qingxi-mill-vines-b/<ID>/).

  blender -b -P art/source/qingxi-mill-vines-b/build_qb01.py -- QB01a_MillHouse --force          full build: bake, LODs, export, checks
  blender -b -P art/source/qingxi-mill-vines-b/build_qb01.py -- QB01a_MillHouse look=<dir> tag=m1   procedural look only, at the K4 slot
Do not add --factory-startup (it switches the installed extensions off on this machine).
"""
import sys, os, math, json
import bpy
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'art', 'source', 'village-houses-b'))
sys.path.insert(0, HERE)
import build_village_houses_b as B
import ti_core
from ti_core import S
import qb01_mill, qb01_wheel

qb01_mill.register(B.ASSETS)
qb01_wheel.register(B.ASSETS)
B.KIT = 'qingxi-mill-vines-b'
B.qbmill_checks = qb01_mill.qb_checks
B.qbwheel_checks = qb01_wheel.qb_checks
_export_materials_multi = B.export_materials_multi


def export_materials_multi(cfg):
    """The shared pipeline's baked materials, plus the Emission map where an atlas baked one (QB01a: the lit window paper and the
    lantern). v001 left the map unconnected, so the exported window and lantern did not glow. Same set-up as ti_pipeline.export_materials:
    the map on Emission Color, strength from a Value node EMIT_STRENGTH (qb01_mill.LIT; the map holds each paper's share, the papers about half each; the game sets its own)."""
    mats = _export_materials_multi(cfg)
    a = S['asset']
    for name, m in mats.items():
        tex = S['tex_sets'].get(a if name == 'Main' else f'{a}_{name}')
        if not tex or 'Emission' not in tex: continue
        nt = m.node_tree; bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        im = bpy.data.images.load(str(tex['Emission']), check_existing=True); im.colorspace_settings.name = 'sRGB'
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; nt.links.new(t.outputs['Color'], bs.inputs['Emission Color'])
        v = nt.nodes.new('ShaderNodeValue'); v.name = 'EMIT_STRENGTH'; v.outputs[0].default_value = qb01_mill.LIT
        nt.links.new(v.outputs[0], bs.inputs['Emission Strength'])
        u = dict(m['unity'].to_dict() if hasattr(m['unity'], 'to_dict') else m['unity'])
        u.update(Emission=os.path.basename(str(tex['Emission'])), emission_strength=round(qb01_mill.LIT, 3), emissive_slot=True); m['unity'] = u
        print('EMISSION_WIRED', m.name, os.path.basename(str(tex['Emission'])), flush=True)
    return mats


B.export_materials_multi = export_materials_multi
CAMS = json.load(open(os.path.join(REPO, 'docs/execution/2026-12-01/a1_houses_cameras.json'), encoding='utf-8'))['cameras']


def look(aid, out, tag, samples=48, with_wheel=True, light='test'):
    """Procedural materials (no bake), every part at LOD0, placed at the slot; K4, K4 near, front, back, and a close-up of the K4 wall."""
    cfg = B.build(aid)
    if aid == 'QB01a_MillHouse' and with_wheel:                         # the wheel (QB01b) on the house's axle socket, for the K4 look only
        from ti_core import xf, T, RZ
        with xf(T(qb01_mill.WHEEL_X, qb01_mill.YF - qb01_mill.WHEEL_OUT, qb01_mill.AXLE_Z) @ RZ(-math.pi / 2)):
            qb01_wheel.build(qb01_wheel.palette())
    ti_core.write_grain_attributes()
    S['cut'].hide_render = True
    for o in S['parts']:
        if '_LOD1' in o.name or '_LOD2' in o.name: o.hide_render = True; o.hide_viewport = True
    parts = [o for o in S['parts'] if not o.hide_render]
    dg = bpy.context.evaluated_depsgraph_get(); tris = 0
    for o in parts:
        e = o.evaluated_get(dg); m = e.to_mesh(); tris += sum(len(p.vertices) - 2 for p in m.polygons); e.to_mesh_clear()
    print('LOOK_TRIS', aid, tris, len(parts), flush=True)
    sc = bpy.context.scene
    root = bpy.data.objects.new('SLOT_ROOT', None); sc.collection.objects.link(root)
    for o in parts:
        if o.parent is None: o.parent = root
    sx, sy = cfg['slot_xy']; root.location = (sx, sy, 0.); root.rotation_euler.z = math.radians(cfg['rot_z_deg'])
    bpy.ops.mesh.primitive_plane_add(size=200, location=(sx, sy, -.005))
    g = bpy.context.object; gm = bpy.data.materials.new('Ground'); gm.use_nodes = True
    next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.16, .13, .085, 1); g.data.materials.append(gm)
    k4 = CAMS['K4']
    bpy.ops.object.light_add(type='SUN'); s = bpy.context.object; s.data.energy = 4.5; s.data.color = (1, .8, .58); s.data.angle = math.radians(2)
    az = math.atan2(k4['loc'][1] - sy, k4['loc'][0] - sx) + math.radians(55); el = math.radians(30)
    if light == 'dusk':                                                 # the concept's low warm sun, for comparing with it (not a game light)
        s.data.energy = 5.5; s.data.color = (1, .66, .4); az = math.atan2(k4['loc'][1] - sy, k4['loc'][0] - sx) + math.radians(35); el = math.radians(16)
    s.rotation_euler = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))).to_track_quat('Z', 'Y').to_euler()
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs['Color'].default_value = (.55, .62, .72, 1) if light != 'dusk' else (.62, .55, .56, 1); bg.inputs['Strength'].default_value = .8 if light != 'dusk' else .55
    sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'
    os.makedirs(out, exist_ok=True)
    M = root.matrix_world.copy()
    Pw = lambda v: tuple(M @ Vector(v))
    def shoot(name, loc, target, lens, res=(1536, 1024)):
        bpy.ops.object.camera_add(location=loc); c = bpy.context.object; c.data.lens = lens; c.data.sensor_width = 36; c.data.clip_end = 2000
        c.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.camera = c
        sc.render.resolution_x, sc.render.resolution_y = res
        sc.render.filepath = os.path.join(out, f'{aid}_{name}_{tag}.png'); bpy.ops.render.render(write_still=True); print('RENDERED', sc.render.filepath, flush=True)
    shoot('K4', k4['loc'], k4['target'], k4['lens_mm'])
    m = Vector((sx, sy, 0.)); k = Vector(k4['loc']); near = m + (k - m) * .62; near.z = 2.2
    shoot('K4near', tuple(near), tuple(m + Vector((0, 0, 3.0)) + Vector((-1.2, 0, 0))), 26)
    shoot('front', Pw((-8.5, -13., 3.5)), Pw((0., 0., 3.)), 35)
    shoot('back', Pw((9., 12.5, 4.5)), Pw((0., 0., 3.)), 35)
    shoot('north_close', Pw((-5.2, -2.2, 1.65)), Pw((-3., -.6, 1.9)), 30)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, f'{aid}_look_{tag}.blend'))


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    kv = {a.split('=')[0]: a.split('=', 1)[1] for a in argv if '=' in a}
    ids = [a for a in argv if a in B.ASSETS and a.startswith('QB')]
    for aid in ids:
        if 'look' in kv: look(aid, kv['look'], kv.get('tag', 'm1'), int(kv.get('samples', 48)), light=kv.get('light', 'test'))
        else: B.run(aid, '--force' in argv)

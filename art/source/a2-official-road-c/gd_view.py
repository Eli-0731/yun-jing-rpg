"""Look at a piece before it is baked, or at the exported .blend: always the same daylight, cameras given by the piece.

  blender -b --factory-startup -P gd_view.py -- <module> <out dir> [clay|mat|<exported .blend>] [view,view...|all] [LOD0|LOD1|LOD2] [nodetail] [standin]
A view with warm=True gets the concept picture's low morning sun instead of the midday light. The module has VIEWS = {name: dict(loc, look | (yaw, pitch), lens, res, border=None)}.
"""
from pathlib import Path
import importlib
import math
import sys
import bpy
from mathutils import Vector, Euler, Matrix

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (HERE, HERE.parent / 'qingxi-interiors-c', ROOT / 'docs/standards/material-kit'):
    sys.path.insert(0, str(p))
import qn_gpu  # noqa: E402


def daylight(sc, sun=(52, 0, -38), strength=4.2, sky=0.85, ground=True):
    w = bpy.data.worlds.new('Day'); w.use_nodes = True; sc.world = w
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); r = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sp.inputs[0]); nt.links.new(sp.outputs['Z'], r.inputs[0]); nt.links.new(r.outputs[0], bg.inputs[0])
    e = r.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.16, 0.17, 0.11, 1)
    e[1].position, e[1].color = 0.75, (0.30, 0.48, 0.85, 1)
    x = e.new(0.02); x.color = (0.80, 0.84, 0.86, 1)
    bg.inputs[1].default_value = sky
    d = bpy.data.lights.new('Sun', 'SUN'); d.energy = strength; d.angle = 0.012; d.color = (1.0, 0.94, 0.84)
    o = bpy.data.objects.new('Sun', d); o.rotation_euler = [math.radians(a) for a in sun]; sc.collection.objects.link(o)
    if ground:
        bpy.ops.mesh.primitive_plane_add(size=120, location=(0, 0, -0.003))
        g = bpy.context.object; g.name = 'ViewGround'
        m = bpy.data.materials.new('ViewGround'); m.use_nodes = True
        N, L = m.node_tree.nodes, m.node_tree.links
        B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
        t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 60; t.inputs['Detail'].default_value = 8
        c = N.new('ShaderNodeTexCoord'); L.new(c.outputs['Object'], t.inputs['Vector']); t.inputs['Scale'].default_value = 2.2
        q = N.new('ShaderNodeValToRGB'); q.color_ramp.elements[0].color = (0.045, 0.060, 0.016, 1); q.color_ramp.elements[1].color = (0.150, 0.165, 0.055, 1)
        q.color_ramp.elements[0].position, q.color_ramp.elements[1].position = 0.35, 0.68
        L.new(t.outputs['Fac'], q.inputs[0]); L.new(q.outputs[0], B.inputs['Base Color']); B.inputs['Roughness'].default_value = 0.95
        g.data.materials.append(m)


def shoot(sc, name, v, out, samples):
    cd = bpy.data.cameras.new(name); cd.lens = v.get('lens', 35); cd.clip_start = 0.02
    co = bpy.data.objects.new(name, cd); sc.collection.objects.link(co); sc.camera = co
    co.location = v['loc']
    if 'look' in v:
        co.rotation_euler = (Vector(v['look']) - Vector(v['loc'])).to_track_quat('-Z', 'Y').to_euler()
    else:
        yaw, pit = v['yaw_pitch']
        co.rotation_euler = Euler((math.pi / 2 + pit, 0, -yaw), 'XYZ')
    r = sc.render
    r.resolution_x, r.resolution_y = v.get('res', (1600, 1000)); r.resolution_percentage = v.get('pct', 100)
    b = v.get('border')
    r.use_border = r.use_crop_to_border = bool(b)
    if b:
        r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = b
    sc.cycles.samples = samples
    sc.view_settings.exposure = v.get('exposure', 0.0)
    s = bpy.data.objects['Sun']
    s.rotation_euler = [math.radians(q) for q in ((66, 0, v.get('sun', -62)) if v.get('warm') else (52, 0, v.get('sun', -38)))]
    s.data.color, s.data.energy = ((1.0, 0.72, 0.42), 5.2) if v.get('warm') else ((1.0, 0.94, 0.84), 4.2)
    r.filepath = str(Path(out) / f'{name}.png')
    bpy.ops.render.render(write_still=True)
    print('VIEW', r.filepath)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    lod = next((x for x in a if x in ('LOD0', 'LOD1', 'LOD2')), 'LOD0')
    mod, out, mode = a[0], a[1], a[2] if len(a) > 2 else 'mat'
    names = a[3].split(',') if len(a) > 3 and a[3] != 'all' else None
    m = importlib.import_module(mod)
    if mode.endswith('.blend'):
        bpy.ops.wm.open_mainfile(filepath=mode)
        for o in bpy.context.scene.objects:
            if o.type == 'MESH' and (not o.name.endswith('_' + lod) or ('nodetail' in a and '_Detail_' in o.name)):
                o.hide_render = True
            cn = o.data.attributes.get('custom_normal') if o.type == 'MESH' and ('_Detail_Grass' in o.name or hasattr(m, 'LIT_THROUGH')) else None
            if cn:   # the blades' upward normals (and a thin cloth's, lit through) are for the engine; Cycles paints such faces black
                o.data.attributes.remove(cn)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        d = m.build()
        tri = {}
        for g, objs in list(d['groups'].items()) + [('Tiles' + s, [d['explicit_lod'][g][i]] if s else [o]) for g, o in d.get('explicit', {}).items() for i, s in ((0, ''), (0, '_L1'), (1, '_L2'))] + [('Detail_' + k, v) for k, v in d.get('detail', {}).items()]:
            tri[g] = sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)
        print('TRIS', tri, 'LOD0', sum(v for k, v in tri.items() if k not in ('Tiles_L1', 'Tiles_L2')))
        if mode == 'clay':
            c = bpy.data.materials.new('Clay'); c.use_nodes = True
            next(n for n in c.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (0.42, 0.40, 0.37, 1)
            for o in bpy.context.scene.objects:
                if o.type == 'MESH':
                    o.data.materials.clear(); o.data.materials.append(c)
    sc = bpy.context.scene
    if 'standin' in a and hasattr(m, 'STANDIN'):   # a lamp post is looked at with the lantern it will carry (m.STANDIN: file in workspaces/tooling/refs, where its loop hangs)
        f, at, *turn = m.STANDIN                    # (file, where, degrees about the vertical)
        old = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(ROOT.parent / 'tooling' / 'refs' / f))
        for o in set(bpy.data.objects) - old:
            if o.parent is None:
                o.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn[0] if turn else 0), 4, 'Z') @ o.matrix_world
            o.hide_render = any(k in o.name for k in ('LOD1', 'LOD2', '_Collision'))
    qn_gpu.use_gpu(sc)
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    daylight(sc)
    if hasattr(m, 'VIEW_GROUND'):   # a piece that lies in the road is looked at on the road
        g = bpy.data.objects['ViewGround']
        g.data.materials.clear(); g.data.materials.append(m.VIEW_GROUND(sc))
    Path(out).mkdir(parents=True, exist_ok=True)
    for n, v in m.VIEWS.items():
        if names is None or n in names:
            shoot(sc, n, v, out, 48 if mode == 'clay' else 96)

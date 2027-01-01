"""Look at the QP06b posts before they are baked, or at the exported .blend files: always the same daylight.

  blender -b --factory-startup -P qp06b_view.py -- <out dir> <clay|mat|LOD0|LOD1|LOD2> <A,B,..|row> <view,view|all>
clay / mat: built on the spot; LOD0..2: the exported file. Views: front, side, back (long lens, 2.45 m high, same scale), top, hollow, foot, rope, eye.
"""
from pathlib import Path
import math
import sys
import bpy
from mathutils import Vector as V

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (HERE, HERE.parent / 'qingxi-interiors-c'):
    sys.path.insert(0, str(p))
import qn_gpu   # noqa: E402
import qp06b    # noqa: E402


def daylight(sc, white=False):
    w = bpy.data.worlds.new('Day'); w.use_nodes = True; sc.world = w
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); r = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sp.inputs[0]); nt.links.new(sp.outputs['Z'], r.inputs[0]); nt.links.new(r.outputs[0], bg.inputs[0])
    e = r.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.30, 0.25, 0.18, 1)
    e[1].position, e[1].color = 0.75, (0.30, 0.48, 0.85, 1)
    e.new(0.02).color = (0.80, 0.84, 0.86, 1)
    bg.inputs[1].default_value = 0.85
    d = bpy.data.lights.new('Sun', 'SUN'); d.energy = 4.2; d.angle = 0.012; d.color = (1.0, 0.94, 0.84)
    o = bpy.data.objects.new('Sun', d); o.rotation_euler = [math.radians(a) for a in (52, 0, -38)]; sc.collection.objects.link(o)
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, -0.0006))
    g = bpy.context.object; g.name = 'ViewGround'
    g.data.materials.append(qp06b.MT.ground('ViewGround'))


def views(s):
    H, R = s['H'], s['R']
    h = s['hollows'][0]
    up, lo = s['bands'][0], s['bands'][1]
    far = 9.0 * (H + 0.35) / 2.25
    base = dict(lens=132, res=(620, 1240))
    ctr = V((0, 0, H / 2 + 0.02))
    from math import sin, cos
    d = lambda a: V((sin(a), -cos(a), 0))
    kn = max(s['knots'], key=lambda k: k[2])
    return {
        'front': dict(loc=ctr + d(0) * far, look=ctr, **base), 'side': dict(loc=ctr + d(math.pi / 2) * far, look=ctr, **base), 'back': dict(loc=ctr + d(math.pi) * far, look=ctr, **base),
        'quarter': dict(loc=ctr + d(-0.75) * far + V((0, 0, 1.2)), look=ctr, **base),
        'top': dict(loc=V((0, 0, H)) + d(0.35) * 0.95 + V((0, 0, 0.55)), look=(0, 0, H - 0.10), lens=50, res=(1100, 900)),
        'hollow': dict(loc=V((0, 0, h['z'])) + d(h['a'] - 0.55) * 1.35 + V((0, 0, 0.12)), look=(0, 0, h['z']), lens=50, res=(900, 1100)),
        'hollow2': dict(loc=V((0, 0, h['z'])) + d(h['a'] + 1.05) * 0.85 + V((0, 0, 0.10)), look=V((0, 0, h['z'])) + d(h['a']) * 0.08, lens=50, res=(1000, 1000)),
        'foot': dict(loc=d(-0.30) * 1.45 + V((0, 0, 0.75)), look=(0, 0, 0.13), lens=50, res=(1200, 900)),
        'rope': dict(loc=V((0, 0, up['z'])) + d(up.get('a', 0) if abs(up.get('a', 0)) > .5 else 0.3) * 0.90 + V((0, 0, 0.12)), look=(0, 0, up['z'] + 0.02), lens=50, res=(1100, 900)),
        'plan': dict(loc=(0, -0.01, 3.6), look=(0, 0, 0), lens=100, res=(1000, 1000)),
        'knot': dict(loc=V((0, 0, kn[1])) + d(kn[0] - 0.35) * 0.72 + V((0, 0, 0.10)), look=(0, 0, kn[1]), lens=50, res=(900, 900)),
        'eye': dict(loc=d(-0.45) * 2.6 + V((0, 0, 1.60)), look=(0, 0, 0.95), lens=30, res=(1000, 1300)),
    }


def shoot(sc, name, v, out, samples):
    cd = bpy.data.cameras.new(name); cd.lens = v['lens']; cd.clip_start = 0.02
    if v['res'][1] > v['res'][0]:
        cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36 if v['lens'] < 100 else 36
    co = bpy.data.objects.new(name, cd); sc.collection.objects.link(co); sc.camera = co
    co.location = v['loc']
    co.rotation_euler = (V(v['look']) - V(v['loc'])).to_track_quat('-Z', 'Y').to_euler()
    r = sc.render
    r.resolution_x, r.resolution_y = v['res']; r.resolution_percentage = 100
    sc.cycles.samples = samples
    s = bpy.data.objects['Sun']                                                    # the sun stays at the camera's left shoulder in the three straight views
    d = V(v['look']) - V(v['loc'])
    s.rotation_euler = [math.radians(52), 0, math.atan2(-d.x, d.y) - math.radians(38)]
    r.filepath = str(Path(out) / f'{name}.png')
    bpy.ops.render.render(write_still=True)
    print('VIEW', r.filepath)


if __name__ == '__main__':
    out, mode, which, names = sys.argv[sys.argv.index('--') + 1:][:4]
    Path(out).mkdir(parents=True, exist_ok=True)
    row = which == 'row'
    for w in (['ABCDE'] if row else which.split(',')):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        for i, k in enumerate(w):
            at = V(((i - 2) * 0.95, 0, 0)) if row else V((0, 0, 0))
            if mode.startswith('LOD'):
                a = qp06b.SPECS[k]['name']
                with bpy.data.libraries.load(str(ROOT / f'art/exports/qingxi-bamboo-flowers-c/QP06b/{a}/{a}.blend')) as (src, dst):
                    dst.objects = [n for n in src.objects if n.endswith('_' + mode)]
                objs = dst.objects
                for o in objs:
                    sc.collection.objects.link(o)
                    o.parent = None
                    cn = o.data.attributes.get('custom_normal') if '_Detail_Grass' in o.name else None
                    if cn:                                                          # the blades' upward normals are for the engine
                        o.data.attributes.remove(cn)
            else:
                d = qp06b.build(k)
                objs = d['main'] + d['grass']
                print('TRIS', k, {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs}, sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons))
                if mode == 'clay':
                    c = bpy.data.materials.new('Clay'); c.use_nodes = True
                    next(n for n in c.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (0.42, 0.40, 0.37, 1)
                    for o in objs:
                        o.data.materials.clear(); o.data.materials.append(c)
            for o in objs:
                o.location = at
        qn_gpu.use_gpu(sc)
        sc.cycles.use_denoising = True
        sc.view_settings.view_transform = 'AgX'
        sc.view_settings.look = 'AgX - Medium High Contrast'
        daylight(sc)
        if row:
            vs = {'row': dict(loc=(0, -9.5, 1.5), look=(0, 0, 1.03), lens=62, res=(1900, 1050)), 'row_eye': dict(loc=(-3.6, -4.4, 1.62), look=(0.1, 0, 0.95), lens=32, res=(1900, 1050))}
        else:
            vs = views(qp06b.SPECS[w])
        for n, v in vs.items():
            if names == 'all' or n in names.split(','):
                shoot(sc, n if row else f'{w}_{n}', v, out, 32 if mode == 'clay' else 44)

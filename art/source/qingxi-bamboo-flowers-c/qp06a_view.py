"""Look at the QP06a fence before it is baked, or at the exported .blend files: always the same daylight.

  blender -b --factory-startup -P qp06a_view.py -- <out dir> <clay|mat|LOD0|LOD1|LOD2> <scene> <view,view|all>
Scenes: any piece (Post_A .. Gate_A) by itself; bay (two posts and a rail as in the three-view drawing); posts (all five side by side); run (gate, bays
round a bend and the corner, set up as on the training ground); yard (exported files only: the wood shed QP05 against a grey wall, the fence in front of
it, two training posts QP06b between them).
"""
from pathlib import Path
import math
import sys
import bpy
from mathutils import Vector as V, Matrix

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (HERE, HERE.parent / 'qingxi-interiors-c'):
    sys.path.insert(0, str(p))
import qn_gpu              # noqa: E402
import qp06a               # noqa: E402
from qp06b_view import daylight, shoot   # noqa: E402
PI = math.pi


def d(a):
    return V((math.sin(a), -math.cos(a), 0))


def views(scene):
    if scene in ('bay', 'bay2', 'bay3'):
        c = V((1.25, 0, 0.50))
        far = dict(lens=135, res=(1500, 640))
        return {'front': dict(loc=c + d(0) * 11.2, look=c, **far), 'back': dict(loc=c + d(PI) * 11.2, look=c, **far), 'side': dict(loc=c + d(-PI / 2) * 11.2, look=c, lens=135, res=(400, 640)),
                'joint': dict(loc=(-0.25, -0.85, 0.92), look=(0.06, 0, 0.72), lens=50, res=(1100, 900)), 'joint_r': dict(loc=(2.72, -0.85, 0.92), look=(2.44, 0, 0.72), lens=50, res=(1100, 900)),
                'low': dict(loc=(-0.30, -0.80, 0.42), look=(0.05, 0, 0.27), lens=50, res=(1100, 900)), 'low_r': dict(loc=(2.80, -0.80, 0.42), look=(2.45, 0, 0.27), lens=50, res=(1100, 900)),
                'mid': dict(loc=(1.0, -1.35, 1.05), look=(1.25, 0, 0.50), lens=50, res=(1300, 800)), 'inside': dict(loc=(0.35, 0.90, 1.0), look=(0.0, 0, 0.70), lens=50, res=(1100, 900)),
                'eye': dict(loc=(-0.7, -2.3, 1.62), look=(0.85, 0, 0.45), lens=30, res=(1500, 950))}
    if scene == 'posts':
        return {'front': dict(loc=(0, -11, 0.55), look=(0, 0, 0.55), lens=100, res=(1700, 800)), 'back': dict(loc=(0, 11, 0.55), look=(0, 0, 0.55), lens=100, res=(1700, 800)), 'tops': dict(loc=(0, -4.6, 3.3), look=(0, 0, 0.80), lens=62, res=(1800, 700))}
    if scene == 'yard':
        return {'eye': dict(loc=(-2.9, -4.3, 1.62), look=(0.35, 1.2, 0.72), lens=27, res=(1900, 1000)), 'high': dict(loc=(3.6, -5.6, 2.7), look=(-0.6, 1.6, 0.5), lens=27, res=(1900, 1000))}
    if scene == 'run':
        return {'design': dict(loc=(4.2, -4.9, 2.35), look=(4.6, 0.6, 0.55), lens=24, res=(1900, 900)), 'eye': dict(loc=(1.1, -2.8, 1.62), look=(5.2, 0.9, 0.55), lens=26, res=(1900, 950)), 'inside': dict(loc=(4.5, 6.2, 1.62), look=(4.4, 0.4, 0.5), lens=24, res=(1900, 900)),
                'gate': dict(loc=(-3.1, -3.7, 1.62), look=(-1.2, 0.4, 0.62), lens=28, res=(1500, 1000)), 'corner': dict(loc=(8.2, -2.6, 1.55), look=(10.0, 1.2, 0.55), lens=30, res=(1500, 1000)), 'far': dict(loc=(3.5, -16, 2.6), look=(4.5, 0.6, 0.5), lens=38, res=(1700, 800))}
    if scene.startswith('Gate'):
        c = V((0, 0, 0.68))
        return {'front': dict(loc=c + d(0) * 11.2, look=c, lens=120, res=(1300, 760)), 'back': dict(loc=c + d(PI) * 11.2, look=c, lens=120, res=(1300, 760)), 'side': dict(loc=V((0, 1.15, 0.68)) + d(PI / 2) * 11.2, look=(0, 1.15, 0.68), lens=120, res=(1300, 760)),
                'quarter': dict(loc=(-2.75, -3.3, 1.62), look=(-0.20, 0.55, 0.62), lens=34, res=(1400, 1000)), 'fork': dict(loc=(-1.70, -0.95, 1.62), look=(-1.25, 0, 1.12), lens=50, res=(1000, 1000)), 'fork2': dict(loc=(1.70, -0.90, 1.62), look=(1.25, 0, 1.12), lens=50, res=(1000, 1000)),
                'fork3': dict(loc=(-0.50, 0.80, 1.50), look=(-1.25, 0, 1.08), lens=50, res=(1000, 1000)), 'foot': dict(loc=(-1.85, -1.0, 0.6), look=(-1.25, 0, 0.15), lens=50, res=(1000, 800))}
    if scene.startswith('Rail'):
        c = V((0, 0, 0.5))
        return {'front': dict(loc=c + d(0) * 11.2, look=c, lens=135, res=(1500, 640)), 'back': dict(loc=c + d(PI) * 11.2, look=c, lens=135, res=(1500, 640)), 'end': dict(loc=(-1.75, -0.6, 0.95), look=(-1.15, 0, 0.72), lens=50, res=(1100, 900)), 'mid': dict(loc=(-0.25, -1.0, 0.95), look=(0, 0, 0.5), lens=45, res=(1200, 900)),
                'mid2': dict(loc=(0.45, -0.75, 0.62), look=(0.1, 0, 0.32), lens=50, res=(1200, 800))}
    c = V((0, 0, 0.52))
    b = dict(lens=182, res=(560, 1000))
    return {'front': dict(loc=c + d(0) * 6.4, look=c, **b), 'right': dict(loc=c + d(PI / 2) * 6.4, look=c, **b), 'back': dict(loc=c + d(PI) * 6.4, look=c, **b), 'left': dict(loc=c + d(-PI / 2) * 6.4, look=c, **b),
            'top': dict(loc=V((0, 0, 1)) + d(0.35) * 0.72 + V((0, 0, 0.46)), look=(0, 0, 0.90), lens=50, res=(1100, 900)), 'rope': dict(loc=V((0, 0, 0.74)) + d(-0.45) * 0.80 + V((0, 0, 0.10)), look=(0, 0, 0.73), lens=50, res=(1000, 900)),
            'rope_b': dict(loc=V((0, 0, 0.74)) + d(PI - 0.45) * 0.80 + V((0, 0, 0.10)), look=(0, 0, 0.73), lens=50, res=(1000, 900)), 'seat': dict(loc=V((0, 0, 0.72)) + d(PI / 2 - 0.5) * 0.62 + V((0, 0, 0.12)), look=(0, 0, 0.72), lens=50, res=(900, 900)),
            'near': dict(loc=V((0, 0, 0.47)) + d(-0.35) * 0.40, look=V((0, 0, 0.45)) + d(0.1) * 0.10, lens=50, res=(1100, 900)), 'foot': dict(loc=d(-0.30) * 1.05 + V((0, 0, 0.55)), look=(0, 0, 0.14), lens=50, res=(1100, 900))}


def place(scene):
    """[(piece, position, turn in degrees)]"""
    if scene in qp06a.PIECES:
        return [(scene, (0, 0, 0), 0)]
    if scene in ('bay', 'bay2', 'bay3'):
        a, r, b = {'bay': ('Post_A', 'Rail_A', 'Post_B'), 'bay2': ('Post_C', 'Rail_B', 'Post_D'), 'bay3': ('Post_B', 'Rail_C', 'Post_A')}[scene]
        return [(a, (0, 0, 0), 0), (r, (1.25, 0, 0), 0), (b, (2.5, 0, 0), 0)]
    if scene == 'posts':
        return [(n, ((i - 2) * 0.62, 0, 0), 0) for i, n in enumerate(('Post_A', 'Post_B', 'Post_C', 'Post_D', 'Corner_A'))]
    if scene == 'yard':
        return [('Gate_A', (0, 0, 0), 0), ('Rail_A', (2.5, 0, 0), 0), ('Post_A', (3.75, 0, 0), 0), ('Rail_B', (5.0, 0, 0), 0), ('Post_D', (6.25, 0, 0), 0), ('Rail_C', (-2.5, 0, 0), 0), ('Post_B', (-3.75, 0, 0), 0),
                ('Rail_A', (-5.0, 0, 0), 180), ('Corner_A', (-6.25, 0, 0), 0), ('Rail_B', (-6.25, 1.25, 0), 90), ('Post_C', (-6.25, 2.5, 0), 90),
                ('QP05/QP05_Board_A', (0.9, 4.0, 0), 0), ('QP06b/QP06b_Post_A', (2.6, 2.1, 0), 20), ('QP06b/QP06b_Post_D', (-1.9, 2.5, 0), -15)]
    return qp06a.run_layout()


def wall(sc):
    """The grey wall behind the shed, only for the picture."""
    tex = ROOT.parent / 'tooling/textures/MossyPlaster'
    for name, (x0, x1), (y0, y1), (z0, z1), col in (('Wall', (-9, 9), (4.36, 4.62), (0, 2.35), None), ('Coping', (-9.05, 9.05), (4.26, 4.72), (2.35, 2.45), (0.045, 0.045, 0.047))):
        bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
        o = bpy.context.object; o.name = name; o.scale = (x1 - x0, y1 - y0, z1 - z0)
        m = bpy.data.materials.new(name); m.use_nodes = True
        N, L = m.node_tree.nodes, m.node_tree.links
        b = next(k for k in N if k.type == 'BSDF_PRINCIPLED'); b.inputs['Roughness'].default_value = 0.92
        if col:
            b.inputs['Base Color'].default_value = (*col, 1)
        else:
            g = N.new('ShaderNodeNewGeometry'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.42, 0.42, 0.42); mp.inputs['Rotation'].default_value = (-PI / 2, 0, 0)
            t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(tex / 'MossyPlaster_2K-JPG_Color.jpg'))
            h = N.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value = 0.45; h.inputs['Value'].default_value = 1.5
            L.new(g.outputs['Position'], mp.inputs[0]); L.new(mp.outputs[0], t.inputs[0]); L.new(t.outputs[0], h.inputs['Color']); L.new(h.outputs[0], b.inputs['Base Color'])
        o.data.materials.append(m)


if __name__ == '__main__':
    out, mode, scenes, names = sys.argv[sys.argv.index('--') + 1:][:4]
    Path(out).mkdir(parents=True, exist_ok=True)
    for scene in scenes.split(','):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        made = {}
        for n, at, deg in place(scene):
            if n not in made:
                if mode.startswith('LOD'):
                    a = n.split('/')[-1] if '/' in n else f'QP06a_{n}'
                    with bpy.data.libraries.load(str(next((ROOT / 'art/exports/qingxi-bamboo-flowers-c' / (n if '/' in n else f'QP06a/{a}')).glob('*.blend')))) as (src, dst):
                        dst.objects = [k for k in src.objects if k.endswith('_' + mode)]
                    objs = dst.objects
                    for o in objs:
                        o.parent = None
                        cn = o.data.attributes.get('custom_normal') if '_Detail_Grass' in o.name else None
                        if cn:
                            o.data.attributes.remove(cn)
                else:
                    q = qp06a.build(n)
                    objs = q['main'] + q.get('pole', []) + q['grass'] + q.get('earth', [])
                    print('TRIS', n, {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs}, sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons))
                    if mode == 'clay':
                        c = bpy.data.materials.new('Clay'); c.use_nodes = True
                        next(k for k in c.node_tree.nodes if k.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (0.42, 0.40, 0.37, 1)
                        for o in objs:
                            o.data.materials.clear(); o.data.materials.append(c)
                    for o in objs:
                        sc.collection.objects.unlink(o)
                made[n] = [(o, o.matrix_basis.copy()) for o in objs]
            M = Matrix.Translation(at) @ Matrix.Rotation(math.radians(deg), 4, 'Z')
            for o, own in made[n]:
                k = bpy.data.objects.new(o.name, o.data); sc.collection.objects.link(k); k.matrix_world = M @ own
        qn_gpu.use_gpu(sc)
        sc.cycles.use_denoising = True
        sc.view_settings.view_transform = 'AgX'
        sc.view_settings.look = 'AgX - Medium High Contrast'
        daylight(sc)
        if scene == 'yard':
            wall(sc)
        for n, v in views(scene).items():
            if names == 'all' or n in names.split(','):
                shoot(sc, f'{scene}_{n}', v, out, 32 if mode == 'clay' else 44)

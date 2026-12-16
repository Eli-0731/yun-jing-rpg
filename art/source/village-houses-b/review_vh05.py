"""VH05 review renders in daylight (the lighting, sky and ground of review_vh04.py), with the R01 dry-stone wall pieces stood on the
asset's R01 sockets so the yard reads closed as it will in the village. The R01 pieces are imported from their exports for the render
only (they are not part of VH05); straights that do not fill a run exactly are stretched along their length here, in the village the
layout uses the kit's own pieces (a 3 m straight, the corner, end caps).

  blender -b <VH05 blend> --python art/source/village-houses-b/review_vh05.py -- <out_dir> [shot ...] [--samples N] [--no-walls]
Shots: lane (from the lane, three-quarter), yard (eye height in the yard), high (concept 1's elevated view), back.
"""
import bpy, sys, math
from pathlib import Path
from mathutils import Vector, Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
import review_vh04 as RV

HERE = Path(__file__).resolve().parent
R01 = HERE.parents[1] / 'exports/qingxi-world-ruins-b'


def shots(m):
    S = {
        'lane': ((9.5, -13.5, 2.0), (0., -1., 2.0), 30),
        'yard': ((3.6, -4.1, 1.6), (-1.6, 1.5, 1.9), 22),
        'high': ((7., -17., 11.), (0., 0., 1.5), 32),
        'back': ((-8.5, 12.5, 3.), (0., 0., 2.4), 32),
    }
    return {k: ((m * l[0], l[1], l[2]), (m * t[0], t[1], t[2]), f) for k, (l, t, f) in S.items()}


def import_piece(kind):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(R01 / f'R01_DryStoneWall_{kind}' / f'R01_DryStoneWall_{kind}_v001.fbx'))
    new = [o for o in bpy.data.objects if o not in before]
    keep = [o for o in new if o.type == 'MESH' and 'LOD0' in o.name]
    for o in new:
        if o not in keep: bpy.data.objects.remove(o, do_unlink=True)
    for o in keep:
        o.parent = None
    return keep


def place(src, M, sx=1.):
    for o in src:
        c = o.copy(); bpy.context.scene.collection.objects.link(c)
        c.matrix_world = M @ Matrix.Diagonal((sx, 1., 1., 1.))


def walls():
    so = {o.name: o.matrix_world.translation.copy() for o in bpy.data.objects if o.name.startswith('Socket_R01_')}
    if len(so) < 5: return 0
    m = 1 if so['Socket_R01_Corner'].x > 0 else -1
    straight, corner = import_piece('Straight'), import_piece('Corner')
    def run(a, b):
        d = b - a; L = d.length; n = max(1, round(L / 3.))
        for k in range(n):
            c = a + d * ((k + .5) / n)
            place(straight, Matrix.Translation((c.x, c.y, 0.)) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, 'Z'), L / n / 3.)
    C = so['Socket_R01_Corner']
    place(corner, Matrix.Translation((C.x, C.y, 0.)) @ Matrix.Rotation(0. if m > 0 else -math.pi / 2, 4, 'Z'))
    run(so['Socket_R01_Lane_Start'], so['Socket_R01_Gate_Near'])
    run(so['Socket_R01_Gate_Far'], C - Vector((m * 1.5, 0, 0)))
    run(C + Vector((0, 1.5, 0)), so['Socket_R01_Side_End'])
    for o in straight + corner: bpy.data.objects.remove(o, do_unlink=True)
    return m


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    out = Path(a[0]).resolve(); out.mkdir(parents=True, exist_ok=True)
    samples = int(a[a.index('--samples') + 1]) if '--samples' in a else 64
    m = walls() if '--no-walls' not in a else 0
    m = m or (-1 if any(o.name.startswith('VH05_YardHouse_B') for o in bpy.data.objects) else 1)
    SH = shots(m)
    names = [x for x in a[1:] if x in SH] or list(SH)
    RV.setup(samples)
    for k in names:
        RV.shot(out / f'review_{k}.png', *SH[k])
        print('REVIEW', k, flush=True)

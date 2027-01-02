"""Validation of one exported QP piece: writes validation.json next to its model_info.json.

  blender -b art/exports/qingxi-bamboo-flowers-c/<QPxx>/<asset>/<asset>.blend -P art/source/qingxi-interiors-c/validate_qp.py [-- --qa <dir of qa_check.py>]

Checks (all must pass): origin on the floor (lowest LOD0 point z = 0, centred in x), every LOD present with LOD1 about 50% and LOD2 about 15%
of LOD0 (model_info "off_the_ground": rails that hang between posts, nothing below z = 0), the <asset>_Collision object, one material per atlas with its Albedo / Normal / ORM / MaskURP files at the size model_info lists,
normal and data maps not tagged sRGB, no unapplied or negative scale. With --qa, also the mesh QA (qa_check.py, game profile) over the LOD0
objects: z-fighting (1 mm; 0.2 mm among the millimetre-scale Detail_* parts), floating parts, inverted normals, degenerate faces, UVs;
its warnings are listed, not failed.
"""
import bpy, json, re, sys
from pathlib import Path
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
blend = Path(bpy.data.filepath); d = blend.parent
info = json.loads((d / 'model_info.json').read_text(encoding='utf-8'))
asset = info['asset']
checks = []


def check(ok, name, detail):
    checks.append({'check': name, 'pass': bool(ok), 'detail': detail})


meshes = [o for o in bpy.data.objects if o.type == 'MESH']
lod = {i: [o for o in meshes if o.name.endswith(f'_LOD{i}')] for i in range(3)}
pts = [o.matrix_world @ v.co for o in lod[0] for v in o.data.vertices]
if 'earth_below_ground_m' in info:   # 12-30: the edge of the trodden earth goes on below the ground on purpose, by model_info; everything else stands on z = 0
    low = min((o.matrix_world @ v.co).z for o in lod[0] if '_Detail_Earth' in o.name for v in o.data.vertices)
    check(abs(low + info['earth_below_ground_m']) < 1e-3, 'earth', f'the edge of _Detail_Earth goes on to z = {low:.4f} m (model_info: {info["earth_below_ground_m"]} m below the ground)')
    pts = [p for o in lod[0] for v in o.data.vertices for p in [o.matrix_world @ v.co] if '_Detail_Earth' not in o.name or p.z >= 0]
lo = [min([p[i] for p in pts] + [0.0] * (i == 2 and bool(info.get('off_the_ground')))) for i in range(3)]; hi = [max(p[i] for p in pts) for i in range(3)]
xc = info.get('origin_x_centre_m', 0.0)   # 12-09: a corner piece's origin is on its grid, not the bbox centre (model_info says where)
check(abs(lo[2]) < 1e-3 and abs((lo[0] + hi[0]) / 2 - xc) < .02, 'origin',
      f'LOD0 z from {lo[2]:.4f} to {hi[2]:.4f} m, x centre {(lo[0] + hi[0]) / 2:.4f} m (floor at z = 0, x centre {xc} by model_info)')


def tris(objs):
    return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)


t = [tris(lod[i]) for i in range(3)]
check(all(lod[i] for i in range(3)) and .4 <= t[1] / t[0] <= .6 and .1 <= t[2] / t[0] <= .2, 'lods',
      f'triangles LOD0/1/2 = {t[0]} / {t[1]} / {t[2]} ({t[1] / t[0]:.0%} / {t[2] / t[0]:.0%}); objects {len(lod[0])} / {len(lod[1])} / {len(lod[2])}')
col = [o for o in meshes if o.name.endswith('_Collision')]
if info.get('collision') is False:   # 12-09: pieces that never block a path (herbs hung from a beam) carry none, by model_info
    check(not col, 'collision', 'none, as model_info says (does not block the way)')
else:
    check(len(col) == 1 and len(col[0].data.polygons) > 0, 'collision', f'{[o.name for o in col]}')
bad_scale = [o.name for o in meshes if any(abs(s - 1) > 1e-4 for s in o.scale)]
check(not bad_scale, 'scale', f'unapplied scale on {bad_scale}' if bad_scale else 'all scales 1')

mats = sorted({m.name for o in lod[0] for m in o.data.materials if m})
sizes = info.get('texture_size_px'); res = info.get('texture_resolution_px') or {}
problems = []
for m in mats:
    p = m[2:] if m.startswith('M_') else m
    for suf in ('Albedo', 'Normal', 'ORM', 'MaskURP'):
        f = next((x for x in (d / info.get('texture_folder', '.')).rglob(f'{p}_{suf}.png') if '.fbm' not in str(x)), None)
        if f is None:
            problems.append(f'{p}_{suf}.png missing'); continue
        im = bpy.data.images.load(str(f), check_existing=True); w, h = im.size
        want = res.get(f.name, [None])[0] if res else (sizes.get(p.split('_')[-1]) if isinstance(sizes, dict) else sizes)
        if want and (w, h) != (want, want):
            problems.append(f'{f.name} is {w}x{h}, model_info says {want}')
for m in bpy.data.materials:
    for n in (m.node_tree.nodes if m.use_nodes else []):
        if n.type == 'TEX_IMAGE' and n.image and any(k in n.image.name for k in ('_Normal', '_ORM', '_MaskURP')) \
                and n.image.colorspace_settings.name not in ('Non-Color', 'Raw', 'Linear Rec.709'):
            problems.append(f'{n.image.name} tagged {n.image.colorspace_settings.name}')
check(not problems, 'textures', '; '.join(problems) if problems else f'{len(mats)} material(s) {mats}, 4 maps each at the model_info size')

qa = None
if '--qa' in a:
    sys.path.insert(0, a[a.index('--qa') + 1])
    import qa_check
    body = [o.name for o in lod[0] if '_Detail_' not in o.name and not o.name.startswith('Detail_')]
    small = [o.name for o in lod[0] if o.name not in body]
    qa = qa_check.run(objects=[o.name for o in lod[0]], profile='game')   # z-fighting at 1 mm across everything
    if small:   # Detail_* parts are millimetre-scale (scale beam, pins): z-fighting among them is judged at 0.2 mm, as for jewellery
        qa['errors'] = [e for e in qa['errors'] if not (e.startswith('z-fighting') and all(n in small for n in e.split(': ', 1)[1].split(' (')[0].split('<->')))]
        fine = qa_check.run(objects=small, profile='game', eps=0.0002)
        qa['errors'] += [e for e in fine['errors'] if e.startswith('z-fighting')]
        qa['pass'] = not qa['errors']
    if info.get('rail_end_x_m'):   # QP06a: a pair of rails has nothing between them, the posts hold both: one of the two may count as loose
        def rail(e):
            m = re.search(r'floating/detached part in \S+_LOD0 \((\d+) verts at \[(-?[\d.]+), (-?[\d.]+), (-?[\d.]+)\]', e)
            return bool(m) and int(m[1]) > 1500 and abs(float(m[2])) < 0.05 and any(abs(float(m[4]) - z) < 0.07 for z in info['rail_axis_heights_m'])
        loose = [e for e in qa['errors'] if rail(e)]
        if len(loose) == 1:
            qa['errors'].remove(loose[0]); qa['pass'] = not qa['errors']
    check(qa['pass'], 'mesh_qa', f"qa_check game profile over LOD0 (Detail_* z-fighting at 0.2 mm): {len(qa['errors'])} error(s): {qa['errors'][:6]}")

out = {'asset': asset, 'pass': all(c['pass'] for c in checks), 'checks': checks,
       'mesh_qa_warnings': (qa or {}).get('warnings', [])}
(d / 'validation.json').write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
print('QP_VALIDATION', asset, 'PASS' if out['pass'] else 'FAIL', json.dumps([c for c in checks if not c['pass']], ensure_ascii=False))

# A2 package helpers (A, Johnnnny0823): run2 = qm_common.run + movable parts kept as their own objects.
#   fn(pid, P, d) -> (parts, col, info, socks); info['_movable'] = [(baked_obj, name, pivot_xyz), ...] - those objects are
#   left out of the join, renamed {pid}_{name}, origin moved to pivot, given their own LOD1/LOD2 and exported beside LOD0.
import bpy, os
from mathutils import Vector
import bmesh
import qs_common as Q, qm_common as M


def set_origin(o, pivot):
    pv = Vector(pivot); o.data.transform(__import__('mathutils').Matrix.Translation(-(pv - o.location))); o.location = pv


def run2(PIECES, ONLY, FORCE, OUT, slot):
    for pid, (fn, P) in PIECES.items():
        if ONLY and pid not in ONLY and pid.split('_')[0] not in ONLY: continue
        d = os.path.join(OUT, pid)
        if os.path.exists(os.path.join(d, f'{pid}_{Q.VER}.fbx')) and not FORCE: print('SKIP', pid); continue
        M.reset()
        parts, col, info, socks = fn(pid, P, d)
        mov = info.pop('_movable', [])
        mats = [p.name[len(pid) + 1:] for p in parts]
        mo = [m for m, _, _ in mov]; stat = [p for p in parts if p not in mo]
        o = Q.join(stat, pid) if len(stat) > 1 else stat[0]
        Ls = Q.lods(o, pid); extra = []; mi = []
        for m, nm, pv in mov:
            m.name = f'{pid}_{nm}'; set_origin(m, pv)
            ml = Q.lods(m, f'{pid}_{nm}')
            for k, v in ml.items():
                if k != 'LOD0': v.parent = None
            ml['LOD0'].name = f'{pid}_{nm}'; extra += list(ml.values())
            mi.append({'object': f'{pid}_{nm}', 'lods': [x.name for x in ml.values()], 'pivot_blender_m': [round(c, 4) for c in pv],
                       'triangles_LOD0': Q.tris(ml['LOD0']), 'materials': len(ml['LOD0'].data.materials)})
        info = dict({'name_zh': P['zh'], 'package': M.PKG, 'slot': slot, 'materials': mats,
                     'texture_files': sorted(os.listdir(os.path.join(d, 'Textures')))}, **info)
        if mi: info['movable'] = mi
        Q.export(d, pid, info, Ls, col, details=extra, sockets=socks, blend_dir=os.path.join(OUT, '_blend'))


def drop_bits(o, keep=.1):
    """delete loose slivers a boolean leaves behind (islands under keep x the biggest island's vertex count)"""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); seen = set(); isl = []
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; comp = []; seen.add(v.index)
        while st:
            a = st.pop(); comp.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in seen: seen.add(b.index); st.append(b)
        isl.append(comp)
    big = max(len(c) for c in isl); bad = [v for c in isl if len(c) < big * keep for v in c]
    if bad: bmesh.ops.delete(bm, geom=bad, context='VERTS')
    print('DROP', o.name, len(isl), 'islands', len(bad), 'verts'); bm.to_mesh(o.data); bm.free()

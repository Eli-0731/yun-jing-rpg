"""VH04 review renders in daylight: a warm low sun from the street side (as in A1_concept_2_entry), a sky, a packed-earth ground.
Used while modelling (the preview blend) and for the delivered previews (the LOD0 of the exported blend); studio renders (ti_pipeline)
light a building evenly and leave the open shop front black, which says nothing about how it reads in the village.

  blender -b <blend> --python art/source/village-houses-b/review_vh04.py -- <out_dir> [shot ...] [--samples N] [--glow] [--fit]
Shots: street (concept 2's angle: eye height, along the street, the near gable on the right), front, inside, high, back, gable.
"""
import bpy, sys, math
from pathlib import Path
from mathutils import Vector

SHOTS = {
    'street': ((7.2, -9.6, 1.65), (-.9, .3, 2.3), 30),
    'front': ((.4, -10.5, 1.7), (0., 0., 2.6), 32),
    'inside': ((1.0, -4.3, 1.6), (-.1, 1.2, 1.3), 24),
    'high': ((8.5, -10.5, 7.5), (0., 0., 2.4), 34),
    'back': ((-7.5, 9.5, 2.6), (0., 0., 2.6), 32),
    'gable': ((11.5, .6, 1.8), (0., .4, 2.8), 32),
    'shed': ((5.6, -6.8, 3.9), (-.3, .2, 1.1), 35),          # FG01: concept 1's elevated three-quarter from the front right
    'forge': ((.9, -3.3, 1.45), (-1.45, .8, .75), 40),       # FG01: the forge mouth and the anvil at eye height
    'roof': ((3.4, -4.6, 4.1), (.9, -1.4, 2.9), 45),         # FG01: the moss on the front slope, close
    'stall': ((4.3, -5.4, 1.75), (-.1, 0., 1.3), 30),       # MS01: eye height, three-quarter from the front right (concept 3's left stall)
    'stall_front': ((.3, -6.4, 1.6), (0., 0., 1.25), 30),   # MS01: a customer's view
    'stall_top': ((3.6, -4.4, 4.3), (0., .1, 1.7), 32),     # MS01: the canvas from above
    'stall_back': ((-3.4, 4.8, 1.7), (0., 0., 1.2), 30),    # MS01: the stallholder's side
    'hang': ((.85, -2.0, .8), (0., 0., .48), 40),          # YP08: a hanging string, three-quarter from the front right, framed whole
    'hang_close': ((.18, -.42, .78), (0., 0., .66), 40),    # YP08: close on the top whorls (wrinkles, calyx, binding)
    'prop': ((.95, -1.35, .85), (0., 0., .2), 35),          # BK01 / ST01: a small piece on the ground, three-quarter from the front right
    'prop_close': ((.38, -.6, .6), (0., 0., .14), 40),      # BK01 / ST01: close, looking into it
    'goods': ((.4, -.58, .34), (0., 0., .05), 35),            # ST01: stall goods, three-quarter from the front right
    'goods_close': ((.2, -.3, .22), (0., 0., .04), 40),       # ST01: close on the grains, leaves, skins
    'rack': ((3.3, -4.8, 1.9), (0., 0., 1.12), 35),          # YP02: the whole drying rack, three-quarter from the front right
    'rack_close': ((1.05, -1.6, 1.85), (.15, 0., 1.72), 40),  # YP02: close on the clothes over the bar and a lashed crotch
    'hang_below': ((.42, -.95, .05), (0., 0., .62), 40),     # YP08: from low down, looking up at it as if hung from an eave
}


def setup(samples=64):
    sc = bpy.context.scene
    for o in sc.objects:
        n = o.name
        if o.type == 'MESH':
            o.hide_render = ('_LOD1' in n or '_LOD2' in n or 'Collision' in n or o.hide_render and 'LOD0' not in n)
        if o.type == 'LIGHT': o.hide_render = True
    for c in bpy.data.collections:
        if c.name.startswith('80_') or c.name.startswith('90_'): c.hide_render = True
    g = bpy.data.objects.get('REV_Ground')
    if not g:
        me = bpy.data.meshes.new('REV_Ground'); me.from_pydata([(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [], [(0, 1, 2, 3)])
        g = bpy.data.objects.new('REV_Ground', me); sc.collection.objects.link(g)
        m = bpy.data.materials.new('REV_Ground'); m.use_nodes = True
        bs = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        bs.inputs['Base Color'].default_value = (.16, .125, .085, 1); bs.inputs['Roughness'].default_value = .95
        me.materials.append(m)
        g.location.z = -.002
    sun = bpy.data.objects.get('REV_Sun')
    if not sun:
        L = bpy.data.lights.new('REV_Sun', 'SUN'); L.energy = 4.2; L.color = (1., .86, .68); L.angle = math.radians(1.5)
        sun = bpy.data.objects.new('REV_Sun', L); sc.collection.objects.link(sun)
        d = Vector((.55, .95, -.48)).normalized()            # light travels into the shop front from the south-west, low
        sun.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    w = bpy.data.worlds.new('REV_Sky'); w.use_nodes = True; sc.world = w
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (.55, .66, .82, 1); bg.inputs[1].default_value = .9
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1536, 1024; sc.render.resolution_percentage = 50 if "--half" in sys.argv else 100
    sc.render.image_settings.file_format = 'PNG'; sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = 0.
    sc.render.film_transparent = False
    if '--glow' in sys.argv:          # FG01: the baked emission starts at strength 0 (the game sets it); light the coal for the review only
        for m in bpy.data.materials:
            if m.node_tree and 'EMIT_STRENGTH' in m.node_tree.nodes: m.node_tree.nodes['EMIT_STRENGTH'].outputs[0].default_value = 3.
        # the LOD objects carry the baked M_<ID>_* materials, which have no emission input wired: hook up the atlas's
        # <atlas>_Emission.png next to its BaseColor at x 3, the gain the Unity check uses (VillageHousesModelCheck.EmissionGain)
        import os
        for m in bpy.data.materials:
            if not (m.name.startswith('M_') and m.node_tree): continue
            nt = m.node_tree; bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            base = next((n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.name.endswith('_BaseColor')), None)
            if not (bsdf and base): continue
            p = bpy.path.abspath(base.image.filepath).replace('_BaseColor', '_Emission')
            if not os.path.exists(p): continue
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p, check_existing=True)
            nt.links.new(t.outputs['Color'], bsdf.inputs['Emission Color']); bsdf.inputs['Emission Strength'].default_value = 3.
            print('GLOW', m.name, os.path.basename(p), flush=True)


def shot(path, loc, tgt, lens):
    sc = bpy.context.scene
    cam = bpy.data.objects.get('REV_Cam') or bpy.data.objects.new('REV_Cam', bpy.data.cameras.new('REV_Cam'))
    if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
    cam.data.lens = lens; cam.data.clip_start = .05; cam.data.clip_end = 200
    cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam; sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    out = Path(a[0]).resolve(); out.mkdir(parents=True, exist_ok=True)
    samples = int(a[a.index('--samples') + 1]) if '--samples' in a else 64
    names = [x for x in a[1:] if x in SHOTS] or list(SHOTS)
    setup(samples)
    fit = gfit = 1.
    if '--fit' in a:   # YP08: the hang shots are framed on a 0.97 m chili string; shorter strings, sieves and hats are framed the same way, scaled
        ps = [o.matrix_world @ Vector(c) for o in bpy.context.scene.objects if o.type == 'MESH' and not o.hide_render and not o.name.startswith('REV_')
              for c in o.bound_box]
        if ps:
            fit = max(p.z for p in ps) / .974
            span = max(max(p.x for p in ps) - min(p.x for p in ps), max(p.y for p in ps) - min(p.y for p in ps))
            gfit = max(1., max(p.z for p in ps) / .2, span / .55)   # ST01: goods taller than 0.2 m or wider than 0.55 m are framed from further off
    for k in names:
        loc, tgt, lens = SHOTS[k]
        if k.startswith('hang'): loc, tgt = tuple(c * fit for c in loc), tuple(c * fit for c in tgt)
        if k.startswith('goods'): loc, tgt = tuple(c * gfit for c in loc), tuple(c * gfit for c in tgt)
        shot(out / f'review_{k}.png', loc, tgt, lens)
        print('REVIEW', k, flush=True)

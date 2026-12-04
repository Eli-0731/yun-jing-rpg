"""Same-camera comparison for the A1 16 houses (work pack 2026-12-01), after docs/execution/2026-12-01/tools/match_house.py.

Differences from the pack's tool:
  - renders each view at the size of its concept image (E1-E3 are 1672 x 941, the others 1536 x 1024; the pack's tool assumes
    1536 x 1024 for all, so its crop boxes on E views fall off the right of the render);
  - no --factory-startup (it switches the installed extensions off on this machine);
  - a sheet with the box padded so the house is seen in its setting, left the concept, right the model.

  blender -b --python art/source/village-houses-b/qx_match.py -- slot=H08 file=<.blend|.fbx> tag=v1
  uv run --no-project --with pillow python art/source/village-houses-b/qx_match.py sheet H08 v1    -> docs/execution/2026-12-01/match/H08_v1.jpg
"""
import sys, os, math, json
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
PACK = os.path.join(ROOT, 'docs', 'execution', '2026-12-01')
DATA = json.load(open(os.path.join(PACK, 'a1_houses_cameras.json'), encoding='utf-8'))
OUT = os.path.join(PACK, 'match')
PAD = .35


def view_size(v):
    f = os.path.join(PACK, 'views', f'view_{v}.jpg')
    try:
        import bpy                                       # inside Blender (no PIL there)
        im = bpy.data.images.load(f, check_existing=True); return tuple(im.size)
    except ImportError:
        from PIL import Image
        return Image.open(f).size


def padded(box, W, H):
    x0, y0, x1, y1 = box; w, h = x1 - x0, y1 - y0
    return [max(0, int(x0 - w * PAD)), max(0, int(y0 - h * PAD)), min(W, int(x1 + w * PAD)), min(H, int(y1 + h * PAD))]


def render(arg):
    import bpy
    from mathutils import Vector
    SLOT, TAG, PATH = arg['slot'], arg.get('tag', 'v1'), arg['file']
    Hs = DATA['houses'][SLOT]; os.makedirs(OUT, exist_ok=True)
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    sc = bpy.context.scene; before = set(bpy.data.objects)
    if PATH.lower().endswith('.fbx'): bpy.ops.import_scene.fbx(filepath=PATH)
    else:
        with bpy.data.libraries.load(PATH, link=False) as (s_, d_): d_.objects = [n for n in s_.objects]
        for o in d_.objects:
            if o is not None and o.type in ('MESH', 'CURVE', 'EMPTY'): sc.collection.objects.link(o)
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new('ROOT', None); sc.collection.objects.link(root)
    for o in new:
        if any(k in o.name for k in ('LOD1', 'LOD2', 'UCX', 'Collision', 'Cutter')) or o.type in ('CAMERA', 'LIGHT') or o.hide_render:
            bpy.data.objects.remove(o, do_unlink=True); continue
        if o.parent is None: o.parent = root
    if arg.get('glow'):             # light the baked Emission map (<atlas>_Emission.png next to the BaseColor), or a preview's source materials, at this strength
        for m in bpy.data.materials:
            if not m.node_tree: continue
            nt = m.node_tree
            if 'EMIT_STRENGTH' in nt.nodes: nt.nodes['EMIT_STRENGTH'].outputs[0].default_value = float(arg['glow'])
            bs = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            base = next((n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image and '_BaseColor' in n.image.filepath), None)
            if not (m.name.startswith('M_') and bs and base): continue
            f = bpy.path.abspath(base.image.filepath).replace('_BaseColor', '_Emission')
            if not os.path.exists(f): continue
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f, check_existing=True)
            nt.links.new(t.outputs['Color'], bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = float(arg['glow'])
            print('GLOW', m.name)
    root.location = (Hs['x'], Hs['y'], 0); root.rotation_euler.z = math.radians(Hs['rot_z_deg'])
    bpy.ops.mesh.primitive_plane_add(size=160, location=(Hs['x'], Hs['y'], -.01))
    g = bpy.context.object; gm = bpy.data.materials.new('Ground'); gm.use_nodes = True
    next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.2, .14, .09, 1); g.data.materials.append(gm)
    bpy.ops.object.light_add(type='SUN'); s = bpy.context.object; s.data.energy = 4.5; s.data.color = (1, .78, .55)
    # v5 on: the concept views are front-lit by a low warm sun, so the sun stands 55 degrees round from the mean camera direction, 32 degrees high
    # (v0-v4 used a fixed sun behind the house: every visible side of H08 was in shade)
    mx = sum(DATA['cameras'][v['view']]['loc'][0] for v in Hs['views']) / len(Hs['views']) - Hs['x']
    my = sum(DATA['cameras'][v['view']]['loc'][1] for v in Hs['views']) / len(Hs['views']) - Hs['y']
    az = math.atan2(my, mx) + math.radians(float(arg.get('sun', 55))); el = math.radians(32)
    s.rotation_euler = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))).to_track_quat('Z', 'Y').to_euler()
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs['Color'].default_value = (.55, .62, .72, 1); bg.inputs['Strength'].default_value = .9
    sc.render.engine = 'CYCLES'; sc.cycles.samples = int(arg.get('samples', 64)); sc.cycles.use_denoising = True
    sc.view_settings.view_transform = 'AgX'
    for v in Hs['views']:
        W, H = view_size(v['view'])
        sc.render.resolution_x, sc.render.resolution_y = W, H
        sc.render.use_border = True; sc.render.use_crop_to_border = False
        cam = DATA['cameras'][v['view']]
        bpy.ops.object.camera_add(location=cam['loc']); c = bpy.context.object; c.data.lens = cam['lens_mm']; c.data.sensor_width = cam.get('sensor_mm', 36)
        if arg.get('sun_per_view'):     # a house seen from both its front and its back: the same 55-degree sun taken from each camera
            az = math.atan2(cam['loc'][1] - Hs['y'], cam['loc'][0] - Hs['x']) + math.radians(float(arg.get('sun', 55)))
            s.rotation_euler = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))).to_track_quat('Z', 'Y').to_euler()
        c.data.sensor_fit = 'HORIZONTAL'; c.data.clip_end = 2000
        c.rotation_euler = (Vector(cam['target']) - Vector(cam['loc'])).to_track_quat('-Z', 'Y').to_euler(); sc.camera = c
        x0, y0, x1, y1 = padded(v['box'], W, H)
        sc.render.border_min_x, sc.render.border_max_x = x0 / W, x1 / W
        sc.render.border_min_y, sc.render.border_max_y = 1 - y1 / H, 1 - y0 / H
        sc.render.filepath = os.path.join(OUT, f'_{SLOT}_{v["view"]}_{TAG}.png')
        bpy.ops.render.render(write_still=True)
    print('RENDERED', SLOT, TAG)


def sheet(slot, tag):
    from PIL import Image, ImageDraw, ImageFont
    Hs = DATA['houses'][slot]; TH = 420; rows = []
    try: F = ImageFont.truetype('C:/Windows/Fonts/msjh.ttc', 22)
    except OSError: F = None
    for v in Hs['views']:
        fn = os.path.join(OUT, f'_{slot}_{v["view"]}_{tag}.png')
        if not os.path.exists(fn): continue
        ref = Image.open(os.path.join(PACK, 'views', f'view_{v["view"]}.jpg')).convert('RGB'); W, H = ref.size
        b = padded(v['box'], W, H); ref = ref.crop(b); our = Image.open(fn).convert('RGB').crop(b)
        k = TH / ref.height; ref = ref.resize((int(ref.width * k), TH)); our = our.resize((int(our.width * k), TH))
        for im in (ref, our):     # the work pack's box (the house's projected bounds) drawn on both
            d = ImageDraw.Draw(im); bx = [(v['box'][0] - b[0]) * k, (v['box'][1] - b[1]) * k, (v['box'][2] - b[0]) * k, (v['box'][3] - b[1]) * k]
            d.rectangle(bx, outline=(255, 60, 40), width=2)
        row = Image.new('RGB', (ref.width * 2 + 8, TH + 34), (20, 20, 20)); row.paste(ref, (0, 34)); row.paste(our, (ref.width + 8, 34))
        d = ImageDraw.Draw(row)
        d.text((8, 4), f'{v["view"]} {v["side"]} 設計圖', fill=(255, 230, 0), font=F); d.text((ref.width + 16, 4), f'{slot} 模型 {tag}', fill=(120, 255, 120), font=F)
        rows.append(row)
    S = Image.new('RGB', (max(r.width for r in rows), sum(r.height + 6 for r in rows)), (20, 20, 20)); y = 0
    for r in rows: S.paste(r, (0, y)); y += r.height + 6
    out = os.path.join(OUT, f'{slot}_{tag}.jpg'); S.save(out, quality=88); print(out)


if __name__ == '__main__':
    if 'sheet' in sys.argv[1:2]:
        sheet(sys.argv[2], sys.argv[3])
    else:
        argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
        render({a.split('=')[0]: a.split('=', 1)[1] for a in argv if '=' in a})

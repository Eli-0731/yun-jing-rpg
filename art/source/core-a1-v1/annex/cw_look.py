import bpy, sys
a = sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
x = 0
for p in a[1:]:
    bpy.ops.import_scene.gltf(filepath=p)
    for o in list(bpy.context.selected_objects):
        if o.type == 'MESH' and ('LOD1' in o.name or 'LOD2' in o.name or 'Collision' in o.name): bpy.data.objects.remove(o, do_unlink=True)
    for o in bpy.context.scene.objects:
        if o.parent is None and o.get('_placed') is None: o.location.x += x; o['_placed'] = 1
    x += 5
exec(open('D:/chengtian/4-素材與快取/a1-scene/annex/annex_look.py', encoding='utf-8').read().replace("a = sys.argv[sys.argv.index('--') + 1:]; out = a[0]", "out = a[0]"))

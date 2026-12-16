import bpy, os, json
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
p=os.path.join(os.path.dirname(os.path.abspath(__file__)),'H15_EntranceShop_v002.glb')
bpy.ops.import_scene.gltf(filepath=p)
mesh=[o for o in bpy.data.objects if o.type=='MESH']
print('GLB_VERIFY',json.dumps({'objects':[o.name for o in mesh],
    'tris':{o.name:sum(len(f.vertices)-2 for f in o.data.polygons) for o in mesh},
    'images':[(i.name,list(i.size),bool(i.packed_file)) for i in bpy.data.images],
    'materials':len(bpy.data.materials)}))

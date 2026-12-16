import bpy, os, json
ROOT=os.path.dirname(os.path.abspath(__file__))
out={}
for key in ('PR11','PR12','PR13','PR14'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    path=os.path.join(ROOT,'out',key+'_SceneProp_v001.glb')
    bpy.ops.import_scene.gltf(filepath=path)
    meshes=[o for o in bpy.data.objects if o.type=='MESH']
    mats=[m for m in bpy.data.materials if m.use_nodes]
    out[key]={'imported_meshes':len(meshes),'imported_images':len(bpy.data.images),
              'imported_materials':len(mats),'mesh_names':[o.name for o in meshes],
              'tris':sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in meshes)}
    print('ROUNDTRIP',key,out[key],flush=True)
with open(os.path.join(ROOT,'out','roundtrip.json'),'w') as f:json.dump(out,f,indent=2)

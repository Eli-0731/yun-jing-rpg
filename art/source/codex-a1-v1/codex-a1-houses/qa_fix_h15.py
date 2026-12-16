import bpy, bmesh, os, json
ROOT=os.path.dirname(os.path.abspath(__file__))
for name in ('H15_EntranceShop_LOD0','H15_EntranceShop_LOD1'):
    ob=bpy.data.objects[name]
    bm=bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    if name.endswith('LOD1'):
        bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method='BEAUTY',ngon_method='BEAUTY')
        bmesh.ops.dissolve_degenerate(bm,dist=.0001,edges=list(bm.edges))
    bm.to_mesh(ob.data); bm.free(); ob.data.update()
    ob.data.validate(verbose=False,clean_customdata=False)
    ob.hide_set(False)
    ob.hide_render=name.endswith('LOD1')
    print(name,'tris',sum(len(p.vertices)-2 for p in ob.data.polygons))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT,'H15_EntranceShop_v001.blend'))
bpy.ops.object.select_all(action='DESELECT')
for name in ('H15_EntranceShop_LOD0','H15_EntranceShop_LOD1'):
    bpy.data.objects[name].select_set(True)
bpy.context.view_layer.objects.active=bpy.data.objects['H15_EntranceShop_LOD0']
bpy.ops.export_scene.gltf(filepath=os.path.join(ROOT,'H15_EntranceShop_v001.glb'),export_format='GLB',use_selection=True,export_yup=True,export_normals=True,export_materials='EXPORT')

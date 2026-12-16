"""Validate the decimated PR01 mesh and refresh its GLB after visual round 3."""
import bpy, os

out=os.path.join(os.path.dirname(os.path.abspath(__file__)),'out')
ob=bpy.data.objects['PR01_LOD0']
lod=bpy.data.objects['PR01_LOD1']
changed=lod.data.validate(verbose=True)
lod.data.update()
tris=lambda o:sum(len(p.vertices)-2 for p in o.data.polygons)
print('LOD1_VALIDATED',changed,'LOD0',tris(ob),'LOD1',tris(lod),flush=True)
bpy.ops.object.select_all(action='DESELECT')
ob.hide_set(False);lod.hide_set(False);ob.hide_render=False;lod.hide_render=False
ob.select_set(True);lod.select_set(True);bpy.context.view_layer.objects.active=ob
bpy.ops.export_scene.gltf(filepath=os.path.join(out,'PR01_MarketProp_v002.glb'),export_format='GLB',use_selection=True,export_image_format='AUTO',export_materials='EXPORT',export_normals=True,export_tangents=False,export_apply=True)
lod.hide_set(True);lod.hide_render=True
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out,'A1_MarketProps_v002.blend'))

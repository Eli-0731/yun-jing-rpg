import bpy,glob,struct,json,os,sys
sys.dont_write_bytecode=True
import numpy as np
def summary(ob):
    me=ob.data
    return {'name':ob.name,'tri':len(me.loop_triangles),'dimensions':[round(float(x),4) for x in ob.dimensions],'origin':list(ob.location),'colors':list(me.color_attributes.keys()),'uv':len(me.uv_layers),'materials':len(ob.material_slots)}
results={}
with open('work/qa_v006.json') as file:qa=json.load(file)
for path in sorted(glob.glob('out/*_v006.glb')):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with open(path,'rb') as f:raw=f.read()
    magic,version,total,n,chunk=struct.unpack_from('<4sIII4s',raw)
    assert magic==b'glTF' and version==2 and total==len(raw)
    js=json.loads(raw[20:20+n])
    assert len(js['images'])==6 and all('bufferView' in i for i in js['images'])
    assert len(js['nodes'])==2 and len(js['meshes'])==2
    assert all('baseColorTexture' in m['pbrMetallicRoughness'] and 'normalTexture' in m and m['pbrMetallicRoughness']['roughnessFactor']>.8 for m in js['materials'])
    for acc in js['accessors']:
        if acc['componentType']!=5126:continue
        view=js['bufferViews'][acc['bufferView']]
        arr=np.frombuffer(raw,dtype='<f4',count=acc['count']*dict(SCALAR=1,VEC2=2,VEC3=3,VEC4=4)[acc['type']],offset=28+n+view.get('byteOffset',0)+acc.get('byteOffset',0))
        assert np.isfinite(arr).all()
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
    bpy.context.view_layer.update()
    meshes=[o for o in bpy.data.objects if o.type=='MESH']
    results[path]=[summary(o) for o in meshes]
    for ob in meshes:
        assert len(ob.data.loop_triangles)==qa[ob.name]['objects'][ob.name]['tris']
        assert len(ob.data.loop_triangles)<=(26000 if ob.name.endswith('LOD0') else 8000)
    assert js['scene']==0 and len(js['scenes'])==2 and js['nodes'][js['scenes'][0]['nodes'][0]]['extensions']['MSFT_lod']['ids']==js['scenes'][1]['nodes']
    print('RELOAD',results[path],flush=True)
    assert len(meshes)==2 and all(len(o.data.color_attributes) and len(o.data.uv_layers) and len(o.material_slots)==3 and o.location.length<.0001 for o in meshes)
assert len(results)==3
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('out/A1_Laundry_v006.blend'))
assert all(i.packed_file for i in bpy.data.images if i.source=='FILE')
assert len([o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith('LF01')])==6
with open('work/reload_v006.json','w') as file:json.dump(results,file,indent=2)
print('Verified .blend and all GLBs',flush=True)
scene=bpy.context.scene
mat=bpy.data.materials.new('Inspection edges');mat.use_nodes=True
N=mat.node_tree.nodes;L=mat.node_tree.links
w=N.new('ShaderNodeWireframe');w.inputs[0].default_value=.00048
mix=N.new('ShaderNodeMixRGB');mix.inputs[1].default_value=(.54,.65,.75,1);mix.inputs[2].default_value=(.003,.009,.026,1)
L.new(w.outputs[0],mix.inputs[0])
em=N.new('ShaderNodeEmission');L.new(mix.outputs[0],em.inputs[0]);L.new(em.outputs[0],next(n for n in N if n.type=='OUTPUT_MATERIAL').inputs[0])
bpy.context.view_layer.material_override=mat
scene.camera=bpy.data.objects['close'];scene.cycles.samples=2;scene.cycles.use_denoising=False;scene.cycles.device='CPU'
scene.render.resolution_x=1100;scene.render.resolution_y=830;scene.render.resolution_percentage=100;scene.render.filepath=os.path.abspath('work/wire_v006.png')
bpy.ops.render.render(write_still=True)

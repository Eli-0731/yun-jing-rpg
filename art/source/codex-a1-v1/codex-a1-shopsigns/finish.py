def material(k):
    m=bpy.data.materials.new('M_'+k);m.use_nodes=True
    N=m.node_tree.nodes;L=m.node_tree.links;B=next(n for n in N if n.type=='BSDF_PRINCIPLED');B.location=(170,270)
    next(n for n in N if n.type=='OUTPUT_MATERIAL').location=(530,250)
    def texture(label,y):
        t=N.new('ShaderNodeTexImage');t.location=(-600,y);t.image=bpy.data.images.load(str(out/'textures'/(k+'_'+label+'.png')))
        if y!=360:t.image.colorspace_settings.name='Non-Color'
        return t.outputs[0]
    L.new(texture('BaseColor',360),B.inputs['Base Color'])
    s=N.new('ShaderNodeSeparateColor');s.location=(-240,60);L.new(texture('ORM',40),s.inputs[0]);L.new(s.outputs[1],B.inputs['Roughness']);L.new(s.outputs[2],B.inputs['Metallic'])
    g=bpy.data.node_groups.get('glTF Material Output')
    if not g:
        g=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree');g.interface.new_socket(name='Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
    node=N.new('ShaderNodeGroup');node.node_tree=g;node.location=(-35,40);L.new(s.outputs[0],node.inputs[0])
    n=N.new('ShaderNodeNormalMap');n.location=(-220,-225);L.new(texture('Normal',-275),n.inputs[1]);L.new(n.outputs[0],B.inputs['Normal'])
    return m
def make(name):
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(vs,[],fs);mesh.update()
    uvmap=mesh.uv_layers.new(name='UVMap');uvmap.data.foreach_set('uv',[a for p in us for a in p])
    mesh.polygons.foreach_set('use_smooth',smooth)
    bm=bmesh.new();bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(mesh);bm.free();mesh.update()
    mesh.transform(Matrix.Translation((.024 if K=="LF06c" else 0,0,-(max if K!='LF06a' else min)(v.co.z for v in mesh.vertices))))
    obj=bpy.data.objects.new(name,mesh);col.objects.link(obj)
    mesh.materials.append(material(K))
    return obj
def select(o):
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
def lod(o):
    a=o.copy();a.data=o.data.copy();a.name=a.data.name=o.name[:-1]+'1';col.objects.link(a);select(a)
    if K=='LF06a':
        bm=bmesh.new();bm.from_mesh(a.data);bm.verts.ensure_lookup_table()
        trim=bm.copy();keep=set(teeth)
        bmesh.ops.delete(trim,geom=[v for v in trim.verts if v.index not in keep],context='VERTS')
        bmesh.ops.delete(bm,geom=[bm.verts[i] for i in teeth],context='VERTS')
        bm.to_mesh(a.data);bm.free()
    m=a.modifiers.new('Distance','DECIMATE');m.ratio=.311 if K=="LF06a" else .337;m.use_collapse_triangulate=True
    bpy.ops.object.modifier_apply(modifier=m.name)
    if K=='LF06a':
        trim.from_mesh(a.data);trim.to_mesh(a.data);trim.free()
    return a
def export(o,a):
    select(o);a.select_set(True)
    f=out/(o.name[:-5]+'.glb')
    bpy.ops.export_scene.gltf(filepath=str(f),use_selection=True,export_format='GLB',export_animations=False,export_yup=True,export_tangents=True,export_image_format='AUTO')
    buf=f.read_bytes();z=struct.unpack_from('<I',buf,12)[0];d=json.loads(buf[20:20+z]);tail=buf[20+z:]
    i,j=[next(i for i,n in enumerate(d['nodes']) if n['name']==x.name) for x in (o,a)]
    d['nodes'][i].setdefault('extensions',{})['MSFT_lod']={'ids':[j]};d.setdefault('extensionsUsed',[]).append('MSFT_lod');d['scenes'][0]['nodes']=[i]
    info=d['materials'][0];assert 'occlusionTexture' in info and 'normalTexture' in info,info
    data=json.dumps(d,separators=(',',':')).encode();data+=b' '*(-len(data)%4);f.write_bytes(struct.pack('<4sIII4s',b'glTF',2,20+len(data)+len(tail),len(data),b'JSON')+data+tail)
exec((root/'inspect_geo.py').read_text(encoding='utf-8-sig'))
def qa(o):
    orient(o)
    bpy.context.view_layer.update()
    q=qa_check.run(objects=[o.name],profile='game',eps=.000025,tol=.003)
    if q['zfighting']:zdetail(o,.000025)
    print(o.name,len(o.data.polygons),list(o.dimensions),str(q['errors'])[:550],str(q['warnings'])[:260],flush=True)
    return q
def main():
    global col,vs,fs,us,smooth,K,R
    report={}
    for k,label,fn,x,z in [('LF06a','Wine',lambda:cloth(True),-1.96,0),('LF06b','Tea',lambda:cloth(False),-.54,3.8),('LF06c','Gourd',gourd,.21,3.74),('LF06d','Sundries',shop,1.02,3.77),('LF07','Swing',swing,2,3.72)]:
        K=k;R=random.Random(ord(k[-1])+128)
        vs=[];fs=[];us=[];smooth=[]
        col=bpy.data.collections.new(k+'_'+label);sc.collection.children.link(col)
        fn();o=make(k+'_'+label+'_LOD0');a=lod(o)
        report[k]=[qa(o),qa(a)]
        if 'export' in sys.argv:export(o,a)
        a.hide_render=True;a.hide_set(True);o.location=a.location=(x,0,z)
    (work/'qa.json').write_text(json.dumps(report,indent=2))
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.preferences.filepaths.save_version=0
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active;sp.region_3d.view_distance=6.6;sp.region_3d.view_location=(0,0,2.05);sp.region_3d.view_rotation=V((0,1,-.10)).to_track_quat('-Z','Y');sp.region_3d.view_perspective='ORTHO';sp.shading.color_type='TEXTURE';sp.overlay.show_overlays=False
    if 'export' in sys.argv:
        bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(out/'A1_ShopSigns_v001.blend'),compress=True)
    else:bpy.ops.wm.save_as_mainfile(filepath=str(work/'test.blend'))
main()



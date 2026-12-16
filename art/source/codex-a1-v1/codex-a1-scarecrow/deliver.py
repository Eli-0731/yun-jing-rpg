from pathlib import Path
for file in ['loom.py','village.py']:exec(compile(Path(file).read_text(encoding='utf-8-sig'),file,'exec'))

sys.path.insert(0,'C:/Users/User/.agents/skills/blender-asset-qa/scripts')
import qa_check
def qc(o):
    bpy.context.view_layer.update()
    qa=qa_check.run(objects=[o.name],eps=.000001,tol=.003,uv=True)
    print(o.name,len(qa['errors']),qa['errors'][:4],qa['warnings'][:3],flush=True)
    (wk/(o.name+'.json')).write_text(json.dumps(qa,indent=1))
    return qa

def lod(o):
    low=o.copy();low.data=o.data.copy();low.name=o.name[:-1]+'1';low.data.name=low.name
    sc.collection.objects.link(low)
    bpy.context.view_layer.objects.active=low
    bm=bmesh.new();bm.from_mesh(low.data);bm.verts.ensure_lookup_table()
    ids=qa_check._islands(bm);groups={}
    for v,i in zip(bm.verts,ids):groups.setdefault(i,[]).append(v)
    keep=[]
    for i,group in groups.items():
        if len(group)<=12 and i%7>=3 and o.name[4] in 'abc' and all(v.is_boundary for v in group):keep.extend(group)
    bmesh.ops.delete(bm,geom=keep,context='VERTS')
    bm.to_mesh(low.data);bm.free()
    mod=low.modifiers.new('Distance','DECIMATE')
    mod.ratio=len(o.data.polygons)/3/len(low.data.polygons);mod.use_collapse_triangulate=True
    assert 'FINISHED' in bpy.ops.object.modifier_apply(modifier=mod.name)
    return low

from mathutils.bvhtree import BVHTree
def clean(o):
    me=o.data
    bm=bmesh.new();bm.from_mesh(me)
    bmesh.ops.delete(bm,geom=[e for e in bm.edges if not e.link_faces],context='EDGES')
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    bm.verts.ensure_lookup_table();bm.verts.index_update()
    isl=qa_check._islands(bm);pieces={}
    for v,i in zip(bm.verts,isl):pieces.setdefault(i,[]).append(v)
    # Remove minuscule, disconnected fragments left by edge collapse.
    tree=BVHTree.FromBMesh(bm);bm.faces.ensure_lookup_table()
    spare=[]
    if o.name.endswith('1'):
        for g,group in pieces.items():
            if len(group)>5:continue
            if not any(isl[bm.faces[k].verts[0].index]!=g for v in group for _,_,k,_ in tree.find_nearest_range(v.co,.003)):spare+=group
        bmesh.ops.delete(bm,geom=spare,context='VERTS')
    bm.verts.ensure_lookup_table();bm.verts.index_update();bm.faces.ensure_lookup_table();bm.faces.index_update()
    # Separate locally coincident fibres. Leave the cut ends and the base fixed.
    for iteration in range(5):
        bm.normal_update();tree=BVHTree.FromBMesh(bm)
        adjust={}
        for f in bm.faces:
            cen=f.calc_center_median()
            if cen.z<.02:continue
            for p in [cen]+[cen.lerp(v.co,.6) for v in f.verts]:
                for q,n,k,d in tree.find_nearest_range(p,.000003):
                    if k==f.index or abs(f.normal.dot(n))<.999:continue
                    b=bm.faces[k]
                    if any(v in b.verts for v in f.verts):continue
                    v=min(f.verts,key=lambda v:(v.co-p).length)
                    if any(u in adjust for u in b.verts):continue
                    adjust[v]=f.normal*(.00038 if (p-q).dot(f.normal)>=0 else -.00038)
        if not adjust:break
        for v,d in adjust.items():v.co+=d
    uv=bm.loops.layers.uv.active
    for f in bm.faces:
        for lp in f.loops:
            for axis in (0,1):
                if not 0<=lp[uv].uv[axis]<=1:lp[uv].uv[axis]=max(.00575,min(.99425,lp[uv].uv[axis]))
        a,b,c=[l[uv].uv for l in f.loops]
        if abs((b-a).cross(c-a))<1e-11:
            p=(a+b+c)/3
            for l,d in zip(f.loops,[(0,0),(.0008,0),(0,.0008)]):l[uv].uv=p+V(d)
    bottom=min(v.co.z for v in bm.verts)
    for v in bm.verts:v.co.z-=bottom
    bm.normal_update();bm.to_mesh(me);bm.free();me.update();print("validating",o.name,me.validate(verbose=True),flush=True);me.update()
    bpy.context.view_layer.update()

def saveglb(pair):
    o,l=pair
    path=out/(o.name.split('_')[0]+'.glb')
    bpy.ops.object.select_all(action='DESELECT')
    for obj in pair:obj.select_set(True)
    bpy.context.view_layer.objects.active=o
    assert 'FINISHED' in bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,export_tangents=True,export_animations=False,export_yup=True,export_image_format='AUTO',export_vertex_color='ACTIVE')
    raw=path.read_bytes()
    length=struct.unpack_from('<I',raw,12)[0]
    data=json.loads(raw[20:20+length])
    print('GLB',path.name,data['materials'],data['meshes'][0]['primitives'][0]['attributes'],flush=True)
    ids=[next(i for i,n in enumerate(data['nodes']) if n['name']==obj.name) for obj in pair]
    data['scenes'][0]['nodes']=ids[:1]
    data['nodes'][ids[0]].setdefault('extensions',{})['MSFT_lod']={'ids':ids[1:]}
    data.setdefault('extensionsUsed',[]).append('MSFT_lod')
    data['materials'][0]['doubleSided']=True
    js=json.dumps(data,separators=(',',':')).encode();js+=b' '*(-len(js)%4)
    rest=raw[20+length:]
    path.write_bytes(struct.pack('<4sIII4s',b'glTF',2,20+len(js)+len(rest),len(js),b'JSON')+js+rest)
    return data

assets=[];stats={}
for ch in 'abcde':
    o=make(ch);clean(o);l=lod(o);clean(l)
    for obj in [o,l]:
        q=qc(obj);stats[obj.name]=dict(tris=len(obj.data.polygons),dims=list(obj.dimensions),check=q)
    assert q['pass'] and stats[o.name]['check']['pass'],stats[o.name]['check']['errors']
    assets.append((o,l))
    saveglb([o,l])
(wk/'metrics.json').write_text(json.dumps(stats,indent=2))

# Layout for inspection, using the same meshes as the standalone exports.
renderconfig()
sc.cycles.samples=15;sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.035
layout=[-4.43,-2.55,-.90,.89,3.57]
hi=bpy.data.collections.new('01  |  QC01     LOD0');lo=bpy.data.collections.new('02  |  QC01     LOD1')
studio=bpy.data.collections.new('03  |  Review studio')
for coll in (hi,lo,studio):sc.collection.children.link(coll)
for j,pair in enumerate(assets):
    for i,obj in enumerate(pair):
        sc.collection.objects.unlink(obj);[hi,lo][i].objects.link(obj);obj.location.x=layout[j]
        obj['LOD']=i;obj['Asset']='QC01'+'abcde'[j];obj['Triangles']=len(obj.data.polygons)
        obj['Placement']='Local origin on ground. X offset for lineup only.'
for obj in list(sc.collection.objects):
    sc.collection.objects.unlink(obj);studio.objects.link(obj)
lo.hide_viewport=True;lo.hide_render=True
# Wider key and fill for an eleven-metre lineup
for o in studio.objects:
    if o.type=='LIGHT':
        o.data.shape='RECTANGLE';o.data.size=10.5;o.data.size_y=4
        o.data.energy*=1.62
        o.rotation_euler.rotate_axis('Z',pi/2)
def camera(w,h,width,tgt,direction):
    sc.render.resolution_x=w;sc.render.resolution_y=h;sc.camera.data.ortho_scale=width
    sc.camera.location=V(tgt)+V(direction).normalized()*12
    sc.camera.rotation_euler=(-V(direction)).to_track_quat('-Z','Y').to_euler()
camera(4000,1200,11.66,(.135,0,1.25),(.046,-1,.167))
sc.render.filepath='//check.png'
for im in bpy.data.images:
    if im.source=='FILE' and im.filepath:im.pack();im.filepath='//'+Path(im.filepath).name
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active=assets[0][0]
for obj in studio.objects:obj.hide_set(True)
for screen in bpy.data.screens:
    for ar in screen.areas:
        if ar.type=='VIEW_3D':
            sp=ar.spaces.active;sp.overlay.show_overlays=False;sp.shading.type='SOLID';sp.shading.color_type='TEXTURE'
            sp.shading.show_cavity=True;sp.shading.cavity_type='BOTH'
            sp.region_3d.view_distance=7.65;sp.region_3d.view_location=(.12,0,1.22)
            sp.region_3d.view_rotation=V((-.08,1,-.16)).to_track_quat('-Z','Y');sp.region_3d.view_perspective='ORTHO'
for n in mat.node_tree.nodes:
    if n.type=='TEX_IMAGE' and 'BaseColor' in n.image.name:mat.node_tree.nodes.active=n
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(out/'A1_Scarecrow_v001.blend'),compress=True)
for obj in studio.objects:obj.hide_set(False)
bpy.ops.render.render(write_still=True)
for o in studio.objects:
    if o.type=='LIGHT':
        o.data.shape='DISK';o.data.size=3.48;o.data.energy/=1.62
for p in assets[1:]:p[0].hide_render=True
hero=assets[0][0];hero.location=O
sc.cycles.samples=22
shot(out/'close',2200,1900,1.516,(.01,0,1.018),(.318,-1,.139))
for i in range(1,4):
    ob=hero.copy();hi.objects.link(ob);ob.location.x=(i-1.5)*1.758;ob.rotation_euler.z=i*pi*.5
hero.location.x=-1.5*1.758
sc.cycles.samples=14
shot(out/'turn',3400,1024,7.21,(0,0,.875),(0,-1,.116))



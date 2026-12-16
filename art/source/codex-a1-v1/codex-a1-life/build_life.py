"""Build, render, bake, and verify A1 life props with Blender 5.2.

Run blender -b --factory-startup --python-exit-code 1 -P build_life.py -- COMMAND.
Set BLENDER_USER_RESOURCES and TEMP to a local work directory when running.
"""
import argparse
from collections import Counter
from math import cos, radians, sin
from pathlib import Path
import json
import os
import struct
import sys

import bmesh
import bpy
from mathutils import Vector, Quaternion

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out"
WORK = ROOT / ".work"
VERSION = "v001"
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT), r"D:\chengtian\4-素材與快取\material-kit"]
import ct_mats as ct
from life_geometry import Model, laundry, lamps, dried
from life_materials import make_materials, rgb

GROUPS = {
    "LF01": ("LAUNDRY RACKS", laundry, 25000, [
        ("Full","Laundry","Full rack"), ("Sheet","Laundry","Sheet and jacket"),
        ("Towels","Laundry","Two cloths")]),
    "LF02": ("EAVE LANTERNS", lamps, 8000, [
        ("Red","Lantern","Red paper"), ("Torn","Lantern","Faded and torn"),
        ("White","Lantern","White paper"), ("String","Lantern","Triple string")]),
    "LF03": ("HANGING PRODUCE", dried, 15000, [
        ("Corn","DriedGoods","Corn"), ("Chili","DriedGoods","Chili"),
        ("Garlic","DriedGoods","Garlic braid"), ("Greens","DriedGoods","Dried greens")]),
}
POSITIONS = {"LF01":[3.49,0,-3.49], "LF02":[.78,.26,-.26,-.78], "LF03":[.98,.36,-.14,-.90]}


def configure(revision):
    global VERSION, WORK, make_materials, Model
    if revision == 3:
        from life_geometry_v003 import Model, laundry, lamps, dried
        from life_materials_v003 import make_materials
    elif revision == 2:
        from life_geometry_v002 import laundry, lamps, dried
        from life_materials_v002 import make_materials
    if revision in (2, 3):
        VERSION = f"v{revision:03d}"
        WORK = ROOT / ".work" / VERSION
        for group, factory in zip(GROUPS, (laundry, lamps, dried)):
            title, _, budget, variants = GROUPS[group]
            GROUPS[group] = (title, factory, budget, variants)


def select(ob):
    bpy.ops.object.select_all(action='DESELECT')
    ob.hide_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active=ob


def gpu(scene, render=False):
    # CPU baking avoids depending on OptiX kernel support for the native bake passes.
    scene.cycles.device='CPU'
    if not render or os.getenv("LIFE_CPU"):
        return
    prefs=bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type='OPTIX'
        prefs.refresh_devices()
        available=[d for d in prefs.devices if d.type=='OPTIX']
        if available:
            for d in prefs.devices:
                d.use=d in available
            scene.cycles.device='GPU'
            print("CYCLES DEVICE:",available[0].name,flush=True)
    except (RuntimeError,TypeError):
        print("Cycles OptiX unavailable, using CPU",flush=True)


def triangles(mesh):
    return sum(len(poly.vertices)-2 for poly in mesh.polygons)


def bounds(mesh):
    return [[round(fn(v.co[i] for v in mesh.vertices),6) for i in range(3)]
            for fn in (min,max)]


def triangulate(ob):
    m=ob.modifiers.new("Consistent bake and export triangulation",'TRIANGULATE')
    m.quad_method='SHORTEST_DIAGONAL'
    select(ob)
    bpy.ops.object.modifier_apply(modifier=m.name)


def decimate(ob, ratio=.40):
    select(ob)
    m=ob.modifiers.new("LOD1 - collapse at 40 percent",'DECIMATE')
    m.ratio=ratio
    m.use_collapse_triangulate=True
    if VERSION in ("v002","v003") and ratio==.40 and ob.name.startswith(("LF02","LF03")):
        # Preserve suspension and fine hanging extremities during collapse.
        bottom, top = bounds(ob.data)
        tip = ob.vertex_groups.new(name="Hanging silhouette")
        tip.add([v.index for v in ob.data.vertices if
                 v.co.z<bottom[2]+.032 or v.co.z>top[2]-.012],1,'REPLACE')
        m.vertex_group=tip.name
        m.invert_vertex_group=True
        m.vertex_group_factor=20
    bpy.ops.object.modifier_apply(modifier=m.name)
    # Collapse can reduce a tiny closed stitch or kernel to coincident opposing
    # triangles. Remove those collapsed islands before the exporter validates.
    mesh=bmesh.new()
    mesh.from_mesh(ob.data)
    duplicate=set()
    faces={}
    for face in mesh.faces:
        key=frozenset(face.verts)
        if key in faces:
            duplicate.update((faces[key],face))
        else:
            faces[key]=face
    if duplicate:
        bmesh.ops.delete(mesh,geom=list(duplicate),context='FACES')
        empty=[v for v in mesh.verts if not v.link_faces]
        if empty:
            bmesh.ops.delete(mesh,geom=empty,context='VERTS')
        boundaries=[e for e in mesh.edges if e.is_boundary]
        if boundaries:
            filled=bmesh.ops.holes_fill(mesh,edges=boundaries,sides=8)['faces']
            bmesh.ops.triangulate(mesh,faces=filled)
        bmesh.ops.recalc_face_normals(mesh,faces=list(mesh.faces))
        mesh.to_mesh(ob.data)
    mesh.free()


def orient_components(ob):
    bm=bmesh.new()
    bm.from_mesh(ob.data)
    remaining=set(bm.faces)
    inverted=0
    while remaining:
        first=remaining.pop()
        island=[first]
        volume=0
        origin=first.verts[0].co
        for face in island:
            a=face.verts[0].co-origin
            for i in range(1,len(face.verts)-1):
                b=face.verts[i].co-origin
                c=face.verts[i+1].co-origin
                volume+=a.dot(b.cross(c))
            for edge in face.edges:
                for adjacent in edge.link_faces:
                    if adjacent in remaining:
                        remaining.remove(adjacent)
                        island.append(adjacent)
        if volume < -6e-9:
            bmesh.ops.reverse_faces(bm,faces=island)
            inverted+=1
    if inverted:
        print("ORIENT CLOSED COMPONENTS",ob.name,inverted,flush=True)
        bm.to_mesh(ob.data)
    bm.free()


def setup_scene(scene):
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=1
    scene.render.engine='CYCLES'
    scene.render.resolution_x=1600
    scene.render.resolution_y=900
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.cycles.samples=96
    scene.cycles.adaptive_threshold=.035
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=6
    scene.render.threads_mode='AUTO'
    scene.render.use_file_extension=True
    if hasattr(scene.render,'use_auto_generate_texture_cache'):
        scene.render.use_auto_generate_texture_cache=False
    if hasattr(scene.render,'use_texture_cache'):
        scene.render.use_texture_cache=False


def camera(scene,name,target,offset,scale=0,lens=35):
    data=bpy.data.cameras.new(name)
    ob=bpy.data.objects.new(name,data)
    scene.collection.objects.link(ob)
    ob.location=Vector(target)+Vector(offset)
    ob.rotation_euler=(-Vector(offset)).to_track_quat('-Z','Y').to_euler()
    if scale:
        data.type='ORTHO'
        data.ortho_scale=scale
    else:
        data.lens=lens
        data.clip_start=.02
    return ob


def add_sun(scene):
    world=bpy.data.worlds.new(scene.name+" | Blue daylight")
    world.use_nodes=True
    bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs[0].default_value=(.62,.76,.95,1)
    bg.inputs[1].default_value=1
    scene.world=world
    key=bpy.data.lights.new("Sun | 47 degrees",'SUN')
    key.color=(1,.95,.86)
    key.energy=4.5
    key.angle=radians(5)
    sun=bpy.data.objects.new(key.name,key)
    angle=radians(47)
    ray=Vector((-cos(angle)*.59,cos(angle)*.807,sin(angle)))
    sun.rotation_euler=(-ray).to_track_quat('-Z','Y').to_euler()
    scene.collection.objects.link(sun)


def flat_material(name, color, emissive=False):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    n=m.node_tree.nodes
    if emissive:
        emitter=n.new('ShaderNodeEmission')
        emitter.inputs[0].default_value=(*rgb(color),1)
        output=next(x for x in n if x.type=='OUTPUT_MATERIAL')
        m.node_tree.links.new(emitter.outputs[0],output.inputs[0])
    else:
        p=next(x for x in n if x.type=='BSDF_PRINCIPLED')
        p.inputs['Base Color'].default_value=(*rgb(color),1)
        p.inputs['Roughness'].default_value=.91
    return m


def stage(scene,group,camera_ob,labels):
    if group=="LF01":
        za=-.012
        mesh=bpy.data.meshes.new("Packed earth")
        mesh.from_pydata([(-1000,-1000,za),(1000,-1000,za),(1000,1000,za),(-1000,1000,za)],[],[(0,1,2,3)])
        ob=bpy.data.objects.new("Review floor",mesh)
        scene.collection.objects.link(ob)
        mat=flat_material("Review | Dusty lime earth","988a72")
        n,l,p=ct.nodes(mat)
        dirt=ct.nz(n,l,1.6,4,.67)
        color=ct.ramp(n,l,dirt,[(.14,rgb("796d59")),(.60,rgb("a3957d")),(.85,rgb("b0a084"))])
        l.new(color,p.inputs['Base Color'])
        l.new(ct.bump(n,l,ct.nz(n,l,82,3,.7),.28,.019),p.inputs['Normal'])
        mesh.materials.append(mat)
    else:
        # The matte card is visible to the camera only, preserving sky and sun on thin paper.
        mesh=bpy.data.meshes.new("Slate review card")
        mesh.from_pydata([(-10,-.75,-8),(10,-.75,-8),(10,-.75,8),(-10,-.75,8)],[],[(0,1,2,3)])
        ob=bpy.data.objects.new("Review backdrop",mesh)
        scene.collection.objects.link(ob)
        for attr in ('visible_diffuse','visible_glossy','visible_transmission','visible_shadow','visible_volume_scatter'):
            setattr(ob,attr,False)
        mesh.materials.append(flat_material("Review | Slate","131d22",True))

    label_collection=bpy.data.collections.new("Overview typography")
    scene.collection.children.link(label_collection)
    mat=flat_material("Review | Ink","211a13" if group=="LF01" else "f6e7d1",True)
    tone=flat_material("Review | Secondary ink","413428" if group=="LF01" else "d6c8b4",True)
    scale=camera_ob.data.ortho_scale

    def title(body, x,y,size, align, material):
        t=bpy.data.curves.new(body,'FONT')
        t.body=body
        t.size=size*scale
        t.align_x=align
        t.space_character=1.13
        t.materials.append(material)
        obj=bpy.data.objects.new(body,t)
        label_collection.objects.link(obj)
        obj.parent=camera_ob
        obj.location=(x*scale,y*scale,-1.1)
        obj.visible_shadow=False
        obj.visible_diffuse=False
        obj.visible_glossy=False

    title("Q I N G X I   V I L L A G E   /   A 1",-.462,.222,.0091,'LEFT',tone)
    title(GROUPS[group][0],-.464,.183,.0265,'LEFT',mat)
    title(group+"   /   LOD0",.462,.222,.011,'RIGHT',tone)
    for i,(x,label) in enumerate(zip(POSITIONS[group],labels)):
        panel_x=(camera_ob.location.x-x)/scale
        title(group+chr(97+i),panel_x,-.218,.0097,'CENTER',tone)
        title(label,panel_x,-.244,.0153,'CENTER',mat)
    return label_collection


def close_settings(group):
    return {
        "LF01":((2.373,.035,1.684),(-.28,.85,.091),27),
        "LF02":((.299,.025,-.224),(-.16,.865,.055),36),
        "LF03":((.999,.024,-.314),(-.19,.82,.065),36),
    }[group]


def build(revision, save):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats=make_materials(ct,revision)
    stats={}
    for i,(group,(_,factory,budget,variants)) in enumerate(GROUPS.items()):
        scene=bpy.context.scene if i==0 else bpy.data.scenes.new(group)
        scene.name=group+" | Daylight review"
        bpy.context.window.scene=scene
        setup_scene(scene)
        add_sun(scene)
        for j,(variant,kind,label) in enumerate(variants):
            asset=f"{group}{chr(97+j)}_{kind}_{variant}"
            bucket=bpy.data.collections.new(asset)
            scene.collection.children.link(bucket)
            common=bpy.data.objects.new(asset,None)
            common.empty_display_type='PLAIN_AXES'
            common.empty_display_size=.10
            common.location=(POSITIONS[group][j],0,0)
            common["pivot"]="Ground between uprights" if group=="LF01" else "Top of suspension"
            common["front_axis"]="+Y"
            bucket.objects.link(common)
            model=Model()
            factory(model,j,revision)
            ob=model.mesh(asset+"_LOD0",bucket,mats)
            ob.parent=common
            if revision>=2:
                orient_components(ob)
            if revision >= 2 and asset.startswith("LF03a"):
                triangulate(ob)
                if triangles(ob.data)>14880:
                    decimate(ob, 14880/triangles(ob.data))
            axis_z=[v.co.z for v in ob.data.vertices]
            fixed=(min if group=="LF01" else max)(axis_z)
            for vertex in ob.data.vertices:
                vertex.co.z-=fixed
                if asset.startswith("LF03b"):
                    vertex.co.z*=.80/(max(axis_z)-min(axis_z))
            box=bounds(ob.data)
            count=triangles(ob.data)
            stats[asset]={"LOD0":count,"budget":budget,"bounds_blender":box}
            print(asset,count,box,flush=True)
            if save:
                copy=ob.copy()
                copy.data=ob.data.copy()
                copy.name=asset+"_LOD1"
                bucket.objects.link(copy)
                triangulate(copy)
                decimate(copy)
                copy.hide_render=True
                copy.hide_set(True)
                stats[asset]["LOD1"]=triangles(copy.data)
        cam_info={
            "LF01":((0,0,1.035),(0,18,3.067),10.94),
            "LF02":((0,0,-.420),(0,2.60,.115),2.30),
            "LF03":((-.072,0,-.375),(0,2.55,.14),2.78),
        }[group]
        overview=camera(scene,"check_"+group,*cam_info)
        target,offset,lens=close_settings(group)
        if revision >= 2:
            target,offset,lens = {
                "LF01": ((2.54,.015,1.65),(-.36,.79,.22),26),
                "LF02": ((.263,.025,-.245),(-.09,.863,.05),37),
                "LF03": ((.986,.023,-.290),(-.16,.78,.056),40),
            }[group]
        if revision == 3 and group == "LF01":
            target,lens=(2.54,.015,1.60),23
        if revision == 3 and group == "LF02":
            target = (.784,.025,-.245)
        camera(scene,"close_"+group,target,offset,lens=lens)
        stage(scene,group,overview,[entry[2] for entry in variants])
        scene.camera=overview
        for area in bpy.context.screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.region_3d.view_perspective='CAMERA'
    bpy.context.window.scene=bpy.data.scenes["LF01 | Daylight review"]
    bpy.ops.object.select_all(action='DESELECT')
    if save:
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT/f"A1_LifeProps_{VERSION}.blend"))
    return stats


def render_images(destination, mode, filters=()):
    for group in GROUPS:
        if filters and group not in filters:
            continue
        scene=bpy.data.scenes[group+" | Daylight review"]
        bpy.context.window.scene=scene
        gpu(scene,True)
        if mode=="preview":
            scene.cycles.samples=20
            scene.render.resolution_percentage=55
        for kind in ('check','close'):
            labels=next(c for c in scene.collection.children if c.name.startswith("Overview typography"))
            labels.hide_render=kind=='close'
            scene.camera=bpy.data.objects[kind+"_"+group]
            suffix = f"_{VERSION}" if VERSION!="v001" else ""
            scene.render.filepath=str(destination/(kind+"_"+group+suffix+".png"))
            print("RENDERING",mode,group,kind,flush=True)
            result=bpy.ops.render.render(write_still=True)
            if result!={'FINISHED'}:
                raise RuntimeError((result,scene.render.filepath))


def local_uv(ob):
    select(ob)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    result=bpy.ops.uv.smart_project(angle_limit=radians(67),island_margin=.0037,
                                   area_weight=.17, margin_method='FRACTION',
                                   rotate_method='AXIS_ALIGNED')
    bpy.ops.object.mode_set(mode='OBJECT')
    if result!={'FINISHED'} or not ob.data.uv_layers:
        raise RuntimeError(f"Could not unwrap {ob.name}")
    ob.data.uv_layers.active.name="Atlas"


def atlas(ob, dest):
    scene=bpy.context.scene
    gpu(scene)
    scene.cycles.samples=2
    scene.render.bake.use_selected_to_active=False
    scene.render.bake.margin=5
    scene.render.bake.margin_type='EXTEND'
    scene.render.bake.normal_space='TANGENT'
    for axis in ("R","G","B"):
        setattr(scene.render.bake,"normal_"+axis.lower(),"POS_"+"XYZ"["RGB".index(axis)])
    bakes={}
    graph=[]
    for i,material in enumerate(ob.data.materials[:]):
        material=material.copy()
        ob.data.materials[i]=material
        n,l,p=ct.nodes(material)
        target=n.new('ShaderNodeTexImage')
        n.active=target
        output=next(x for x in n if x.type=='OUTPUT_MATERIAL')
        emit=n.new('ShaderNodeEmission')
        graph.append((n,l,p,target,output,emit))
    for name,kind in (("BaseColor","EMIT"),("Normal","NORMAL"),("Roughness","EMIT")):
        if name in dest:
            image=bpy.data.images.load(str(dest[name]))
        else:
            image=bpy.data.images.new(ob.name+"_T_"+name,2048,2048,alpha=False,float_buffer=False)
            if name!="BaseColor":
                image.colorspace_settings.name='Non-Color'
            for n,l,p,target,output,emit in graph:
                target.image=image
                n.active=target
                if kind=="NORMAL":
                    l.new(p.outputs['BSDF'],output.inputs['Surface'])
                else:
                    slot=p.inputs['Base Color' if name=="BaseColor" else "Roughness"]
                    for old in list(emit.inputs[0].links):
                        l.remove(old)
                    if slot.is_linked:
                        l.new(slot.links[0].from_socket,emit.inputs[0])
                    elif name=="BaseColor":
                        emit.inputs[0].default_value=slot.default_value
                    else:
                        v=slot.default_value
                        emit.inputs[0].default_value=(v,v,v,1)
                    l.new(emit.outputs[0],output.inputs['Surface'])
            print("BAKE",ob.name,name,flush=True)
            select(ob)
            result=bpy.ops.object.bake(type=kind)
            if result!={'FINISHED'}:
                raise RuntimeError((ob.name,name,result))
            image.filepath_raw=str(WORK/(ob.name.removesuffix("_export")+"_T_"+name+".png"))
            image.file_format='PNG'
            image.save()
            image.pack()
        if name!="BaseColor":
            image.colorspace_settings.name='Non-Color'
        bakes[name]=image
    return bakes


def baked_material(name,images,transmission,metal,specular):
    m=bpy.data.materials.new(name)
    n,l,p=ct.nodes(m)
    for slot,image in images.items():
        node=n.new('ShaderNodeTexImage')
        node.image=image
        if slot=="Normal":
            nm=n.new('ShaderNodeNormalMap')
            nm.uv_map="Atlas"
            l.new(node.outputs['Color'],nm.inputs['Color'])
            l.new(nm.outputs['Normal'],p.inputs['Normal'])
        else:
            l.new(node.outputs['Color'],p.inputs['Base Color' if slot=="BaseColor" else "Roughness"])
    p.inputs['Transmission Weight'].default_value=transmission
    p.inputs['Metallic'].default_value=metal
    p.inputs['Specular IOR Level'].default_value=specular
    return m


def read_glb(path):
    contents=path.read_bytes()
    magic,version,length=struct.unpack_from('<4sII',contents)
    if (magic,version,length)!=(b'glTF',2,len(contents)):
        raise ValueError(path)
    jsize, tag=struct.unpack_from('<I4s',contents,12)
    if tag!=b'JSON':
        raise ValueError(path)
    return json.loads(contents[20:20+jsize]),contents[20+jsize:]


def set_lod(path,asset):
    doc,body=read_glb(path)
    names={n.get('name'):i for i,n in enumerate(doc['nodes'])}
    high=names[asset+"_LOD0"]
    low=names[asset+"_LOD1"]
    doc['nodes'][high].setdefault('extensions',{})['MSFT_lod']={'ids':[low]}
    doc.setdefault('extensionsUsed',[]).append('MSFT_lod')
    scene=next(s for s in doc['scenes'] if high in s.get('nodes',[]))
    scene['nodes']=[high]
    scene['name']=asset
    doc['scenes']=[scene]
    doc['scene']=0
    data=json.dumps(doc,separators=(',',':'),ensure_ascii=True).encode()
    data+=b' '*(-len(data)%4)
    path.write_bytes(struct.pack('<4sIII4s',b'glTF',2,20+len(data)+len(body),len(data),b'JSON')+data+body)


def mesh_audit(ob):
    bm=bmesh.new()
    bm.from_mesh(ob.data)
    result={"open_edges":sum(e.is_boundary for e in bm.edges),
            "non_manifold_edges":sum(not e.is_manifold for e in bm.edges),
            "zero_faces":sum(f.calc_area()<1e-10 for f in bm.faces),
            "loose_verts":sum(not v.link_edges for v in bm.verts)}
    bm.free()
    return result


def export_assets(prefixes, reuse=False):
    stats={}
    for group,(_,_,budget,variants) in GROUPS.items():
        for i,(variant,category,_) in enumerate(variants):
            asset=f"{group}{chr(i+97)}_{category}_{variant}"
            if prefixes and not any(asset.startswith(prefix) for prefix in prefixes):
                continue
            source=bpy.data.objects[asset+"_LOD0"]
            scene=bpy.data.scenes.new("Bake "+asset)
            bpy.context.window.scene=scene
            setup_scene(scene)
            high=source.copy()
            high.data=source.data.copy()
            high.parent=None
            high.location=(0,0,0)
            high.name=asset+"_export"
            scene.collection.objects.link(high)
            high.hide_render=False
            high.hide_viewport=False
            triangulate(high)
            local_uv(high)
            before=mesh_audit(high)
            dest={}
            if reuse:
                dest={slot:WORK/(asset+"_T_"+slot+".png") for slot in ("BaseColor","Normal","Roughness")}
                dest={slot:p for slot,p in dest.items() if p.is_file()}
            images=atlas(high,dest)
            slots=[]
            for m in high.data.materials:
                slots.append((round(m.get('export_transmission',0),2),
                              .72 if m.name.startswith("M_iron") else 0,
                              m.get('export_specular',.5)))
            materials=list(dict.fromkeys(slots))
            poly_indices=[materials.index(slots[p.material_index]) for p in high.data.polygons]
            high.data.materials.clear()
            for idx,(trans,metal,specular) in enumerate(materials):
                mat=baked_material(f"{asset}_Atlas_{idx}",images,trans,metal,specular)
                high.data.materials.append(mat)
            high.data.polygons.foreach_set("material_index",poly_indices)
            # Name the temporary export meshes without changing asset IDs in the source file on disk.
            source.name=asset+"_Source"
            src_low=bpy.data.objects.get(asset+"_LOD1")
            if src_low:
                src_low.name=asset+"_SourceLOD1"
            high.name=asset+"_LOD0"
            high["lod"]=0
            high["blender_forward"]="+Y"
            low=high.copy()
            low.data=high.data.copy()
            low.name=asset+"_LOD1"
            low["lod"]=1
            scene.collection.objects.link(low)
            decimate(low)
            after=mesh_audit(low)
            if any(before.values()) or any(after.values()):
                raise ValueError((asset,before,after))
            n0,n1=triangles(high.data),triangles(low.data)
            if n0>budget or abs(n1/n0-.40)>.035:
                raise ValueError((asset,n0,n1,budget))
            select(high)
            low.select_set(True)
            path=OUT/(asset+f"_{VERSION}.glb")
            print("EXPORT",asset,n0,n1,before,after,flush=True)
            status=bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',
                                           use_selection=True,export_yup=True,export_extras=True,
                                           export_tangents=True,export_animations=False,
                                           export_image_format='AUTO')
            if status!={'FINISHED'}:
                raise RuntimeError((asset,status))
            set_lod(path,asset)
            stats[asset]={"LOD0":n0,"LOD1":n1,"bounds_blender":bounds(high.data),
                          "geometry_LOD0":before,"geometry_LOD1":after}
            (WORK/(asset+"_qa.json")).write_text(json.dumps(stats[asset],indent=2),encoding="utf-8")
            bpy.context.window.scene=bpy.data.scenes[group+" | Daylight review"]
            bpy.data.objects.remove(high,do_unlink=True)
            bpy.data.objects.remove(low,do_unlink=True)
            bpy.data.scenes.remove(scene)
            source.name=asset+"_LOD0"
            if src_low:
                src_low.name=asset+"_LOD1"
            bpy.data.orphans_purge(do_recursive=True)
    return stats


def verify():
    result={}
    for path in sorted(OUT.glob(f"LF*_{VERSION}.glb")):
        name=path.stem.removesuffix(f"_{VERSION}")
        doc,body=read_glb(path)
        n0,n1=[next(i for i,n in enumerate(doc['nodes']) if n.get("name")==name+f"_LOD{lod}") for lod in range(2)]
        assert doc['nodes'][n0]['extensions']['MSFT_lod']['ids']==[n1], path
        assert all(n1 not in s["nodes"] for s in doc["scenes"]), path
        assert n0 in doc["scenes"][doc.get("scene",0)]["nodes"], path
        counts=[]
        for i in (n0,n1):
            n=doc['nodes'][i]
            assert not n.get("translation") and not n.get("scale"), n
            prims=doc['meshes'][n['mesh']]['primitives']
            assert all(p.get("mode",4)==4 for p in prims)
            assert all({'POSITION','NORMAL','TANGENT','TEXCOORD_0'}<=p["attributes"].keys() for p in prims)
            counts.append(sum(doc["accessors"][p['indices']]['count']//3 for p in prims))
        assert len(doc["images"])==3,path
        size_bin,kind=struct.unpack_from("<I4s",body)
        assert kind==b'BIN\0' and size_bin==len(body)-8
        for img in doc['images']:
            view=doc['bufferViews'][img['bufferView']]
            start=view.get('byteOffset',0)+8
            assert body[start:start+8]==b'\x89PNG\r\n\x1a\n',path
            assert struct.unpack_from('>II',body,start+16)==(2048,2048),path
        for m in doc['materials']:
            p=m['pbrMetallicRoughness']
            assert len({m['normalTexture']['index'],p['baseColorTexture']['index'],
                        p['metallicRoughnessTexture']['index']})==3, path
        result[name]={"LOD0":counts[0],"LOD1":counts[1],"bytes":path.stat().st_size,
                      "extensions":doc.get('extensionsUsed',[])}
    assert len(result)==11,result
    print(json.dumps(result,indent=2),flush=True)
    return result


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("command",choices=("preview","build","pilot","render","export","verify"))
    cli.add_argument("filters",nargs="*")
    cli.add_argument("--revision",type=int,default=1)
    cli.add_argument("--reuse",action="store_true")
    args=cli.parse_args(sys.argv[sys.argv.index("--")+1:])
    configure(args.revision)
    OUT.mkdir(exist_ok=True)
    WORK.mkdir(exist_ok=True,parents=True)
    if args.command=="preview":
        dest=WORK/f"round{args.revision+1}"
        dest.mkdir(exist_ok=True)
        build(args.revision,False)
        render_images(dest,"preview",args.filters)
    elif args.command=="build":
        stats=build(args.revision,True)
        (WORK/"build_qa.json").write_text(json.dumps(stats,indent=2),encoding="utf-8")
    elif args.command in {"render","pilot","export"}:
        bpy.ops.wm.open_mainfile(filepath=str(OUT/f"A1_LifeProps_{VERSION}.blend"))
        if args.command=="render":
            render_images(OUT,"final",args.filters)
        elif args.command=="pilot":
            render_images(WORK,"preview",args.filters)
        else:
            export_assets(args.filters,args.reuse)
    else:
        (WORK/"glb_qa.json").write_text(json.dumps(verify(),indent=2),encoding="utf-8")


if __name__=="__main__":
    main()





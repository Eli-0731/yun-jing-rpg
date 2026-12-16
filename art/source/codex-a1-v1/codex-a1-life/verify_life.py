"""Round-trip both LODs of every exported prop and review three baked surfaces."""
import json
from pathlib import Path
import struct
import sys

import bpy

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build_life as pipeline
from build_life import WORK, OUT, read_glb, verify, gpu, triangles


def only_lod(path, doc, data, i):
    node=next(n for n,defn in enumerate(doc['nodes']) if defn['name'].endswith(f"_LOD{i}"))
    doc['scenes'][0]['nodes']=[node]
    for defn in doc['nodes']:
        defn.get('extensions',{}).pop('MSFT_lod',None)
        if not defn.get('extensions'):
            defn.pop('extensions',None)
    doc['extensionsUsed'].remove('MSFT_lod')
    payload=json.dumps(doc,separators=(',',':')).encode()
    payload+=b' '*(-len(payload)%4)
    temporary=WORK/(path.stem+f"_qa_LOD{i}.glb")
    temporary.write_bytes(struct.pack('<4sIII4s',b'glTF',2,20+len(payload)+len(data),
                                     len(payload),b'JSON')+payload+data)
    return temporary


def imported(path, scene, expected):
    before=set(scene.objects[:])
    status=bpy.ops.import_scene.gltf(filepath=str(path),import_pack_images=True)
    assert status=={'FINISHED'},(path,status)
    objs=[o for o in scene.objects if o not in before and o.type=='MESH']
    selected=[o for o in objs if o.name.startswith(expected)]
    assert len(selected)==1,(path,[o.name for o in objs],expected)
    return selected[0],objs


def main():
    global WORK
    revision = int(sys.argv[-1]) if "--" in sys.argv else 1
    pipeline.configure(revision)
    WORK = pipeline.WORK
    version = pipeline.VERSION
    summary=verify()
    bpy.ops.wm.open_mainfile(filepath=str(OUT/f"A1_LifeProps_{version}.blend"))
    review={"LF01a":"LF01","LF02a" if revision == 3 else "LF02b":"LF02","LF03a":"LF03"}
    for name,row in summary.items():
        path=OUT/(name+f"_{version}.glb")
        with (WORK/(name+"_qa.json")).open(encoding="utf-8") as f:
            source=json.load(f)
        test=bpy.data.scenes.new("Round trip "+name)
        bpy.context.window.scene=test
        for i in (0,1):
            if i:
                temporary=only_lod(path,*read_glb(path),i)
                selected,objs=imported(temporary,test,name+f"_LOD{i}")
                temporary.unlink()
            else:
                selected,objs=imported(path,test,name+f"_LOD{i}")
            all_world=[selected.matrix_world @ v.co for v in selected.data.vertices]
            box=[[round(fn(v[a] for v in all_world),6) for a in range(3)] for fn in (min,max)]
            allowed=.00006 if i==0 else .027
            maxdiff=max(abs(a-b) for lo,hi in zip(box,source['bounds_blender']) for a,b in zip(lo,hi))
            assert maxdiff<allowed,(name,i,maxdiff,box)
            assert triangles(selected.data)==row[f"LOD{i}"], (name,i)
            row[f"roundtrip_LOD{i}"]={"bounds":box,"max_bounds_delta_m":round(maxdiff,6)}
            for ob in objs:
                bpy.data.objects.remove(ob,do_unlink=True)
        bpy.context.window.scene=bpy.data.scenes["LF01 | Daylight review"]
        bpy.data.scenes.remove(test)
        bpy.data.orphans_purge(do_recursive=True)
        group=review.get(name[:5])
        if group:
            scene=bpy.data.scenes[group+" | Daylight review"]
            bpy.context.window.scene=scene
            procedural=bpy.data.objects[name+"_LOD0"]
            for i in (0,1):
                temporary=only_lod(path,*read_glb(path),i)
                selected,objs=imported(temporary,scene,name+f"_LOD{i}")
                temporary.unlink()
                selected.location=procedural.parent.location
                procedural.hide_render=True
                camera_kind="close" if not i else "check"
                scene.camera=bpy.data.objects[camera_kind+"_"+group]
                for col in scene.collection.children:
                    if col.name.startswith("Overview typography"):
                        col.hide_render=not i
                scene.cycles.samples=24
                scene.render.resolution_percentage=60
                scene.render.filepath=str(WORK/(f"baked_{group}_LOD{i}.png"))
                gpu(scene,True)
                assert bpy.ops.render.render(write_still=True)=={'FINISHED'}
                for ob in objs:
                    bpy.data.objects.remove(ob,do_unlink=True)
                procedural.hide_render=False
    (WORK/"roundtrip_qa.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")


if __name__=="__main__":
    main()


# 12/23 本來就有貼圖的東西：用原圖＋原本的 UV 匯出，不重烘 → A1T_<圖>_<格>.fbx ＋ A1T_<圖>.png（_N 法線）＋ tex.json
import bpy,bmesh,sys,math,collections,json,os,time,numpy as np
from mathutils import Vector
P='D:/chengtian/4-素材與快取/a1-scene/pave-trial/'; sys.path.insert(0,P[:-1])
from matfamlib import fam
CE=set(open(P+'vc.txt').read().strip().split(',')); OUT=P+('tex_vc/' if 'onlyvc' in sys.argv else 'tex3/'); os.makedirs(OUT,exist_ok=True); t0=time.time()
sc=bpy.context.scene; vl=bpy.context.view_layer; dg=bpy.context.evaluated_depsgraph_get()
def ck(o): c=sum((o.matrix_world@Vector(b) for b in o.bound_box),Vector())/8; return f'{math.floor(c.x/50)}_{math.floor(c.y/50)}'
own={}; use=collections.defaultdict(list); obj={}
for i in dg.object_instances:
    o=i.object
    if o.type!='MESH': continue
    ms=[s.material for s in o.material_slots] or list(o.data.materials); fs=[fam(m) for m in ms]
    if not any(f and f.get('tex') for f in fs): continue
    ow=i.parent.original if (i.is_instance and i.parent) else o.original
    if ow.name not in own: own[ow.name]=None if (ow.name=='V_Hills' or ow.hide_render or not ow.visible_get()) else ck(ow)
    c=own[ow.name]
    if c is None or c not in CE: continue
    k=(o.data.as_pointer(),tuple(m.name if m else '' for m in ms))
    if k not in obj: obj[k]=(o.data.copy(),fs,o.name,max(o.dimensions))
    use[k].append((c,np.array(i.matrix_world,'f')))
print('TX sources',len(obj),'uses',sum(map(len,use.values())),flush=True)
buf=collections.defaultdict(list); T={}; tot=0
for k,us in use.items():
    me0,fs,nm,dim=obj[k]
    for s,f in enumerate(fs):
        if not f or not f.get('tex'): continue
        t=f['tex']
        if 'onlyvc' in sys.argv and t.get('vc') is None: continue
        bm=bmesh.new(); bm.from_mesh(me0); bmesh.ops.delete(bm,geom=[x for x in bm.faces if min(x.material_index,len(fs)-1)!=s],context='FACES'); bmesh.ops.triangulate(bm,faces=bm.faces)
        if not bm.faces or not me0.uv_layers: bm.free(); continue
        n=len(bm.faces); me=bpy.data.meshes.new('t'); bm.to_mesh(me); bm.free()
        lim=1500 if dim<.6 else 3000 if dim<1.5 else 6000 if dim<4 else 16000
        if len(us)<=2: lim*=2.5
        ob=bpy.data.objects.new('t',me); sc.collection.objects.link(ob)
        d=None; A0=sum(x.area for x in me.polygons)
        if n>lim and not t['cut']: d=ob.modifiers.new('d','DECIMATE'); d.ratio=max(.04,lim/n)
        while True:   # 12/23 細竹條、編織物減太多會整片不見 → 表面積少超過 15% 就少減一點
            vl.update(); e=bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); A1=sum(x.area for x in e.polygons)
            if d is None or A1>=A0*.85 or d.ratio>=.6: break
            bpy.data.meshes.remove(e); d.ratio=min(1,d.ratio*1.8)
        if d is not None and d.ratio>lim/n*1.5: print('TX keep',nm,t['key'],n,'ratio',round(d.ratio,2),'uses',len(us),'area',round(A1/max(A0,1e-9),2),flush=True)
        bpy.data.objects.remove(ob); e.calc_loop_triangles()
        N=len(e.loop_triangles); tr=np.empty(N*3,'i'); e.loop_triangles.foreach_get('vertices',tr); lo=np.empty(N*3,'i'); e.loop_triangles.foreach_get('loops',lo)
        co=np.empty(len(e.vertices)*3,'f'); e.vertices.foreach_get('co',co); co=co.reshape(-1,3); sm=np.empty(N,bool); e.loop_triangles.foreach_get('use_smooth',sm)
        ul=next((u for u in e.uv_layers if u.active_render),e.uv_layers[0]); uv=np.empty(len(e.loops)*2,'f'); ul.data.foreach_get('uv',uv); uv=uv.reshape(-1,2)[lo].reshape(-1,3,2); tr=tr.reshape(-1,3)
        cv=None
        if t.get('vc') is not None:
            ca=e.color_attributes.get(t['vc']) if t['vc'] else (e.color_attributes[e.color_attributes.render_color_index] if len(e.color_attributes) else None)
            if ca is None: print('TX novc',nm,t['key'],t['vc'],[c.name for c in e.color_attributes],flush=True)
            else:
                q=np.empty(len(ca.data)*4,'f'); ca.data.foreach_get('color',q); q=q.reshape(-1,4)[:,:3]; q=q[lo] if ca.domain=='CORNER' else q[tr.ravel()]
                cv=(1+(q-1)*t['vf']).reshape(-1,3,3)
                if tot%7==0: print('TX vc',nm,t['key'],np.round(cv.reshape(-1,3).mean(0),3),np.round(cv.max(),2),flush=True)
        for c,M in us:
            w=co@M[:3,:3].T+M[:3,3]; fl=np.linalg.det(M[:3,:3])<0
            buf[(t['key'],c)].append((w,tr[:,::-1] if fl else tr,uv[:,::-1] if fl else uv,sm,None if cv is None else (cv[:,::-1] if fl else cv))); tot+=N
        T.setdefault(t['key'],dict(t,mats=[],dim=0)); T[t['key']]['dim']=max(T[t['key']]['dim'],dim); bpy.data.meshes.remove(e)
print('TX tris',tot,'textures',len(T),'files',len(buf),f'{time.time()-t0:.0f}s',flush=True)
def sv(name,path,mx,mul=None):
    im=bpy.data.images[name]; c=im.copy()
    if max(c.size)>mx: r=mx/max(c.size); c.scale(max(1,int(c.size[0]*r)),max(1,int(c.size[1]*r)))
    c.filepath_raw=path; c.file_format='PNG'; c.save(); bpy.data.images.remove(c)
for k,t in T.items():
    mx=1024 if t['dim']<.8 else 2048
    try: sv(t['img'],OUT+f'A1T_{k}.png',mx)
    except Exception as x: print('TX img fail',k,t['img'],x)
    if t['nrm']:
        try: sv(t['nrm'],OUT+f'A1T_{k}_N.png',mx)
        except Exception as x: print('TX nrm fail',k,x)
json.dump({'tex':[dict(key=k,cut=int(t['cut']),nrm=int(bool(t['nrm'])),mul=list(t['mul']),vc=int(t.get('vc') is not None)) for k,t in T.items()]},open(OUT+'A1T_tex.json','w'))
for (k,c),L in sorted(buf.items()):
    off=0;F=[]
    for x in L: F.append(x[1]+off); off+=len(x[0])
    V=np.concatenate([x[0] for x in L]); F=np.concatenate(F); U=np.concatenate([x[2] for x in L]); S=np.concatenate([x[3] for x in L])
    me=bpy.data.meshes.new(f'A1T_{k}_{c}'); me.vertices.add(len(V)); me.vertices.foreach_set('co',V.ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index',F.ravel().astype('i'))
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(0,F.size,3)); me.polygons.foreach_set('use_smooth',S); me.update(calc_edges=True)
    me.uv_layers.new(name='UVMap').data.foreach_set('uv',U.astype('f').ravel())
    if any(x[4] is not None for x in L):
        C=np.concatenate([np.ones((len(x[1]),3,3),'f') if x[4] is None else x[4] for x in L]).reshape(-1,3); C=np.concatenate([np.clip(C/1.25,0,1)**(1/2.2),np.ones((len(C),1),'f')],1)
        me.color_attributes.new('Col','FLOAT_COLOR','CORNER').data.foreach_set('color',C.astype('f').ravel())
    ob=bpy.data.objects.new(me.name,me); sc.collection.objects.link(ob)
    vl.update(); bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True); vl.objects.active=ob
    if S.any(): bpy.ops.object.shade_smooth_by_angle(angle=math.radians(50))
    bpy.ops.export_scene.fbx(filepath=OUT+me.name+'.fbx',use_selection=True,object_types={'MESH'},mesh_smooth_type='FACE',use_mesh_modifiers=True,add_leaf_bones=False,bake_anim=False,path_mode='STRIP',colors_type='LINEAR',apply_scale_options='FBX_SCALE_ALL')
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
print('TX DONE',f'{time.time()-t0:.0f}s')

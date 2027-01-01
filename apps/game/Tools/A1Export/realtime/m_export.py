# 12/23 即時材質匯出：UV0=(物件座標 x,y) UV1=(z,種類) 頂點色=每塊深淺色 → A1H_M_<組>_<格>.fbx
import bpy, sys, math, collections, numpy as np, time
from mathutils import Vector
sys.path.insert(0,'D:/chengtian/4-素材與快取/a1-scene/pave-trial')
from matfamlib import fam, ev
AV=sys.argv[sys.argv.index('--')+1:]
CE=None; ONLY=next((set(a[5:].split(',')) for a in AV if a.startswith('only=')),None)
for a in AV:
    if a.startswith('cells=') and a!='cells=all': CE=set(a[6:].split(','))
OUT=next((a[4:] for a in AV if a.startswith('out=')),'D:/chengtian/4-素材與快取/a1-scene/pave-trial/m/')
sc=bpy.context.scene; vl=bpy.context.view_layer; t0=time.time()
dg=bpy.context.evaluated_depsgraph_get()
def ck(o):
    c=sum((o.matrix_world@Vector(b) for b in o.bound_box),Vector())/8; return f'{math.floor(c.x/50)}_{math.floor(c.y/50)}'
own={}; src={}; use=collections.defaultdict(list); cnt=collections.Counter(); gnmix=set()
for i in dg.object_instances:
    o=i.object
    if o.type!='MESH': continue
    ms=[s.material for s in o.material_slots] or list(o.data.materials)
    fs=[fam(m) for m in ms]; fs=[None if f and f['g'][:2]=='T_' else f for f in fs]
    if i.is_instance and i.parent and i.parent.original.name.startswith(('V_RoadStones','ZONE_EAST_RoadStones','V_CreekCobbles','ZONE_ISL_Cobbles','V_BankWall')): continue   # 重複擺放系統（A1Scatter）負責
    if ONLY: fs=[f if f and f['g'] in ONLY else None for f in fs]
    _pl=next((f for f in fs if f and f['g']=='Plaster'),None)
    if _pl: fs=[_pl if m is None else f for m,f in zip(ms,fs)]   # 牆的背面／邊緣沒有材質 → 同一種灰泥
    if not any(fs): continue
    ow=i.parent.original if (i.is_instance and i.parent) else o.original
    if ow.name not in own: own[ow.name]=None if (ow.hide_render or not ow.visible_get()) else ck(ow)
    c=own[ow.name]
    if c is None or (CE and c not in CE and not any(f and f.get('src') for f in fs)): continue
    if i.is_instance: gnmix.add(ow.name)
    me=o.data; key=(me.as_pointer(),tuple(m.name if m else '' for m in ms))
    if key not in src:
        n=len(me.vertices); co=np.empty(n*3,'f'); me.vertices.foreach_get('co',co)
        tv=np.full(n,.5,'f'); a=me.attributes.get('tv')
        if a and a.data_type=='FLOAT':
            b=np.empty(len(a.data),'f'); a.data.foreach_get('value',b)
            if a.domain=='POINT': tv=b
            elif a.domain in('FACE','CORNER'):
                li=np.empty(len(me.loops),'i'); me.loops.foreach_get('vertex_index',li)
                if a.domain=='CORNER': tv[li]=b
                else:
                    lt=np.empty(len(me.polygons),'i'); me.polygons.foreach_get('loop_total',lt); tv[li]=np.repeat(b,lt)
        sp=next((f['src'] for f in fs if f and f.get('src')),None); ex=None
        if sp:
            ex=np.zeros((n,3),'f'); li=np.empty(len(me.loops),'i'); me.loops.foreach_get('vertex_index',li)
            if sp=='col':
                a=me.color_attributes['Col']; b=np.empty(len(a.data)*4,'f'); a.data.foreach_get('color',b); b=b.reshape(-1,4)[:,:3]
                if a.domain=='POINT': ex=b
                else:
                    ct=np.bincount(li,minlength=n)
                    for j in range(3): ex[:,j]=np.bincount(li,b[:,j],n)/np.maximum(ct,1)
            elif sp=='wde':
                for j,an in enumerate(('wet','dry','edge')):
                    b=np.empty(n,'f'); me.attributes[an].data.foreach_get('value',b); ex[:,j]=b
            else:   # 凸角程度（Blender pointiness 同算法：鄰邊平均方向與法線夾角／π）
                E=np.empty(len(me.edges)*2,'i'); me.edges.foreach_get('vertices',E); E=E.reshape(-1,2); c3=co.reshape(-1,3); d=c3[E[:,1]]-c3[E[:,0]]; d/=np.maximum(np.linalg.norm(d,axis=1,keepdims=True),1e-9)
                no=np.empty(n*3,'f'); me.vertices.foreach_get('normal',no); no=no.reshape(-1,3); ct=np.maximum(np.bincount(E.ravel(),minlength=n),1)
                ac=np.stack([(np.bincount(E[:,0],d[:,j],n)-np.bincount(E[:,1],d[:,j],n))/ct for j in range(3)],1)
                pt=np.arccos(np.clip((ac*no).sum(1),-1,1))/math.pi; pt=(pt+np.bincount(E[:,0],pt[E[:,1]],n)+np.bincount(E[:,1],pt[E[:,0]],n))/(ct+1)
                ex[:,0]=tv; ex[:,1]=pt-.018; print('ME pave tv',np.percentile(tv,[1,50,99]).round(3),'pt',np.percentile(pt,[1,50,99]).round(3))
        me.calc_loop_triangles(); T=len(me.loop_triangles)
        tr=np.empty(T*3,'i'); me.loop_triangles.foreach_get('vertices',tr); mi=np.empty(T,'i'); me.loop_triangles.foreach_get('material_index',mi)
        sm=np.empty(T,bool); me.loop_triangles.foreach_get('use_smooth',sm)
        src[key]=(co.reshape(-1,3),tv,tr.reshape(-1,3),np.clip(mi,0,len(fs)-1),sm,fs,o.name,ex)
    use[key].append((c,np.array(i.matrix_world,'f'),(i.random_id&0xffffffff)/0xffffffff))
print('ME sources',len(src),'uses',sum(map(len,use.values())),'gn owners',len(gnmix),sorted(gnmix)[:8],f'{time.time()-t0:.0f}s',flush=True)
buf=collections.defaultdict(list)
def dec(co,tv,tr,sm,ratio):
    me=bpy.data.meshes.new('d'); me.from_pydata(co.tolist(),[],tr.tolist()); at=me.attributes.new('tv','FLOAT','POINT'); at.data.foreach_set('value',tv)
    ob=bpy.data.objects.new('d',me); sc.collection.objects.link(ob); md=ob.modifiers.new('d','DECIMATE'); md.ratio=ratio
    vl.update(); e=bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); e.calc_loop_triangles()
    c=np.empty(len(e.vertices)*3,'f'); e.vertices.foreach_get('co',c); t=np.empty(len(e.loop_triangles)*3,'i'); e.loop_triangles.foreach_get('vertices',t)
    v=np.full(len(e.vertices),.5,'f'); a=e.attributes.get('tv'); a and a.data.foreach_get('value',v)
    bpy.data.objects.remove(ob); return c.reshape(-1,3),v,t.reshape(-1,3),np.full(len(t)//3,bool(sm.mean()>.5))
def dec3(w,e,t,ratio):
    me=bpy.data.meshes.new('d'); me.vertices.add(len(w)); me.vertices.foreach_set('co',w.astype('f').ravel()); me.loops.add(t.size); me.loops.foreach_set('vertex_index',t.ravel().astype('i')); me.polygons.add(len(t)); me.polygons.foreach_set('loop_start',np.arange(0,t.size,3)); me.update(calc_edges=True)
    at=me.attributes.new('ex','FLOAT_VECTOR','POINT'); at.data.foreach_set('vector',e.astype('f').ravel())
    ob=bpy.data.objects.new('d',me); sc.collection.objects.link(ob); md=ob.modifiers.new('d','DECIMATE'); md.ratio=ratio
    vl.update(); q=bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); q.calc_loop_triangles(); bpy.data.objects.remove(ob)
    c=np.empty(len(q.vertices)*3,'f'); q.vertices.foreach_get('co',c); x=np.empty(len(q.vertices)*3,'f'); q.attributes['ex'].data.foreach_get('vector',x); tt=np.empty(len(q.loop_triangles)*3,'i'); q.loop_triangles.foreach_get('vertices',tt)
    return c.reshape(-1,3),x.reshape(-1,3),tt.reshape(-1,3),None
for key,us in use.items():
    co,tv,tr,mi,sm,fs,nm,ex=src[key]
    for k,f in enumerate(fs):
        if not f: continue
        q=mi==k
        if not q.any(): continue
        t=tr[q]; s=sm[q]; u,inv=np.unique(t,return_inverse=True); c=co[u]; v=tv[u]; t=inv.reshape(-1,3)
        if f.get('src'):   # 整片大地面：依面的中心分到各格
            t_,e_=t,np.clip(ex[u],0,1.25)
            for _c,M,_r in us:
                t=t_; w=c@M[:3,:3].T+M[:3,3]; e=e_
                if f['g']=='Pave' and len(t)>1500000:
                    c2,e2,t,_=dec3(w,e,t,.3); w,e=c2,e2; s=np.ones(len(t),bool)
                cc=np.floor(w[t].mean(1)[:,:2]/50).astype(int)
                for a,b in np.unique(cc,axis=0):
                    cell=f'{a}_{b}'
                    if CE and cell not in CE: continue
                    tq=t[(cc[:,0]==a)&(cc[:,1]==b)]; sq=np.ones(len(tq),bool); uu,iv=np.unique(tq,return_inverse=True)
                    buf[(f['g'],cell)].append((w[uu],iv.reshape(-1,3),w[uu],np.full(len(uu),float(f['kind'])),e[uu],sq)); cnt[f['g']]+=len(tq)
            continue
        lim=60000 if f['g']=='Plaster' else 2500 if f['g']=='Rock' and len(us)>12 else 30000 if f['g']=='Rock' else 12000
        if len(t)>lim and not nm.startswith('V_DryWall'): c,v,t,s=dec(c,v,t,s,max(.1 if f['g']=='Rock' else .25,lim/len(t)))
        kz=np.full(len(c),float(f['kind']))
        if f.get('aux')=='genz': kz=kz+(c[:,2]-c[:,2].min())/max(np.ptp(c[:,2]),1e-6)*.95
        r=f['ramp']; tx=np.linspace(0,1,65); tab=np.array([ev(r,x) for x in tx]); col=np.stack([np.interp(v,tx,tab[:,j]) for j in range(3)],1)
        p=c
        if f['g']=='Fibre': ax=f['axis']; p=c[:,[ax]+[j for j in range(3) if j!=ax]]
        for cell,M,rid in us:
            cl=col*np.array(ev(f['rand'],rid)) if f.get('rand') else col
            w=c@M[:3,:3].T+M[:3,3]; tt=t if np.linalg.det(M[:3,:3])>0 else t[:,::-1]
            buf[(f['g'],cell)].append((w,tt,p,kz,cl,s)); cnt[f['g']]+=len(t)
print('ME tris',dict(cnt),f'{time.time()-t0:.0f}s',flush=True)
for (g,cell),L in sorted(buf.items()):
    off=0; F=[]
    for x in L: F.append(x[1]+off); off+=len(x[0])
    V=np.concatenate([x[0] for x in L]); F=np.concatenate(F); P=np.concatenate([x[2] for x in L]); K=np.concatenate([x[3] for x in L]); C=np.concatenate([x[4] for x in L]); S=np.concatenate([x[5] for x in L])
    me=bpy.data.meshes.new(f'A1H_M_{g}_{cell}'); me.vertices.add(len(V)); me.vertices.foreach_set('co',V.ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index',F.ravel().astype('i'))
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(0,F.size,3)); me.polygons.foreach_set('use_smooth',S); me.update(calc_edges=True)
    li=F.ravel(); a=me.uv_layers.new(name='ObjXY'); a.data.foreach_set('uv',P[li][:,:2].ravel().astype('f')); a=me.uv_layers.new(name='ObjZK'); a.data.foreach_set('uv',np.stack([P[li,2],K[li]],1).ravel().astype('f'))
    ca=me.color_attributes.new('Tint','FLOAT_COLOR','CORNER'); e=np.ones((len(li),4),'f'); e[:,:3]=np.clip(C[li]/1.25,0,1)**(1/2.2); ca.data.foreach_set('color',e.ravel())
    ob=bpy.data.objects.new(me.name,me); sc.collection.objects.link(ob)
    if S.any():   # 圓角石頭：超過 40 度才當硬邊
        for o in sc.objects: o.select_set(False)
        ob.select_set(True); vl.objects.active=ob; bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
    for o in sc.objects: o.select_set(False)
    ob.select_set(True); vl.objects.active=ob
    bpy.ops.export_scene.fbx(filepath=OUT+me.name+'.fbx',use_selection=True,object_types={'MESH'},mesh_smooth_type='FACE',use_mesh_modifiers=True,add_leaf_bones=False,bake_anim=False,path_mode='STRIP',apply_scale_options='FBX_SCALE_ALL',colors_type='LINEAR')
    print('ME out',me.name,len(F),f'{time.time()-t0:.0f}s',flush=True); bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
print('ME DONE')

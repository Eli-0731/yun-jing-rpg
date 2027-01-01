# 12/23 發光面（窗紙、燈籠、爐火）→ A1H_Glow.fbx，頂點色 = 畫面上的發光顏色；炊煙位置 → A1_smoke.json
import bpy,json,re,numpy as np
from mathutils import Vector
O='D:/chengtian/4-素材與快取/a1-scene/pave-trial/m2/'; sc=bpy.context.scene; dg=bpy.context.evaluated_depsgraph_get()
def glow(m):
    b=m.name.split('.')[0]
    if b in('LT_Paper',): c,s=(1,.6,.25),.85
    elif b in('QX_WinLit','QX_WindowGlow'):
        c,s=(1,.5,.14),.55
        if m.name=='QX_WindowGlow.007': s=2
    elif b in('V_LampGlow',): c,s=(1,.55,.2),2
    elif b=='MS02_Lamp': c,s=(.95,.56,.2),1
    elif b=='HA_Fire': c,s=(1,.42,.08),2
    elif b=='MS02_Ember': c,s=(.9,.18,.03),1.5
    elif b in('ST10_Ember','ST11_Ember'): c,s=(1,.24,.035),.5
    elif b=='ST3_Paper': c,s=(1,.5,.18),.5
    else: return None
    c=np.array(c)*s*1.6; k=c.max(); return c if k<=1 else c/k*.85+.15
V=[];F=[];C=[];off=0;n=0;sm=[]
for i in dg.object_instances:
    o=i.object; ow=(i.parent if i.is_instance and i.parent else o).original
    if ow.hide_render or not ow.visible_get(): continue
    vol=o.type=='VOLUME' or (o.type=='MESH' and any(s.material and s.material.node_tree and any(x.type in('PRINCIPLED_VOLUME','VOLUME_SCATTER') for x in s.material.node_tree.nodes) for s in o.material_slots))
    if vol or 'moke' in o.name:
        b=[i.matrix_world@Vector(c) for c in o.bound_box]; lo=[min(p[j] for p in b) for j in range(3)]; hi=[max(p[j] for p in b) for j in range(3)]; print('SM',o.name,o.type,[round(x,1) for x in lo],[round(x,1) for x in hi])
        if hi[0]-lo[0]<30 and 'moke' in o.name: sm.append(dict(name=o.name,lo=[lo[0],lo[2],lo[1]],hi=[hi[0],hi[2],hi[1]]))
    if o.type!='MESH': continue
    g=[glow(s.material) if s.material else None for s in o.material_slots]
    if not any(x is not None for x in g): continue
    me=o.data; M=np.array(i.matrix_world); co=np.array([v.co for v in me.vertices]); no=np.array([v.normal for v in me.vertices]); N=np.linalg.inv(M[:3,:3]).T; w=co@M[:3,:3].T+M[:3,3]; nw=no@N.T; nw/=np.maximum(np.linalg.norm(nw,axis=1,keepdims=True),1e-9); w=w+nw*.0025
    me.calc_loop_triangles(); n+=1
    for t in me.loop_triangles:
        c=g[min(t.material_index,len(g)-1)]
        if c is None: continue
        a=[w[k] for k in t.vertices]; V+=a; F.append((off,off+1,off+2)); C+=[c]*3; off+=3
me=bpy.data.meshes.new('A1H_Glow'); me.from_pydata([tuple(v) for v in V],[],F); ca=me.color_attributes.new('Col','FLOAT_COLOR','CORNER')
ca.data.foreach_set('color',np.concatenate([np.clip(np.array(C),0,1)**(1/2.2),np.ones((len(C),1))],1).astype('f').ravel())
ob=bpy.data.objects.new('A1H_Glow',me); sc.collection.objects.link(ob)
for o in sc.objects: o.select_set(False)
ob.select_set(True); bpy.context.view_layer.objects.active=ob
bpy.ops.export_scene.fbx(filepath=O+'A1H_Glow.fbx',use_selection=True,object_types={'MESH'},mesh_smooth_type='FACE',add_leaf_bones=False,bake_anim=False,path_mode='STRIP',apply_scale_options='FBX_SCALE_ALL',colors_type='LINEAR')
json.dump({'smoke':sm},open(O+'../A1_smoke.json','w')); print('GL objects',n,'tris',len(F),'smoke',len(sm))

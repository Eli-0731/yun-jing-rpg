# 從村子總檔拿出石壩周圍的東西 → ctx.blend（快速試做用）；順便列清單、存地面高度
import bpy, math, struct, numpy as np
from mathutils import Matrix, Vector
O='D:/chengtian/4-素材與快取/a2-plan/weir/'; WM=Matrix.Translation((-37.5,-62,0))@Matrix.Rotation(math.radians(-20),4,'Z'); WI=WM.inverted()
dg=bpy.context.evaluated_depsgraph_get(); keep=[]; rows=[]
for o in bpy.data.objects:
    if o.type!='MESH' or o.hide_render: continue
    b=[WI@(o.matrix_world@Vector(c)) for c in o.bound_box]; lo=[min(p[i] for p in b) for i in range(3)]; hi=[max(p[i] for p in b) for i in range(3)]
    if hi[0]<-14 or lo[0]>13 or hi[1]<-11 or lo[1]>9 or lo[2]>6: continue
    big=max(hi[i]-lo[i] for i in range(3)); rows.append((o.name,big,lo,hi,len(o.data.polygons),[m.name if m else None for m in o.data.materials][:4],len(o.modifiers))); 
    if len(o.data.polygons)<3_000_000: keep.append(o)
rows.sort(); 
with open(O+'ctx.txt','w',encoding='utf-8') as f:
    for r in rows: f.write(f"{r[0]} | {r[1]:.1f} | x {r[2][0]:.1f}..{r[3][0]:.1f} y {r[2][1]:.1f}..{r[3][1]:.1f} z {r[2][2]:.2f}..{r[3][2]:.2f} | {r[4]} | {r[5]} | mod {r[6]}\n")
print('CTX',len(rows),'keep',len(keep),flush=True)
bpy.data.libraries.write(O+'ctx.blend',set(keep),fake_user=True,compress=False)
# 舊壩、舊水、舊閘的頂點（Unity 端照這個位置刪舊的）
V=[]
for o in bpy.data.objects:
    if o.type=='MESH' and not o.hide_render and (o.name.startswith('ZN03_') or o.name in ('ZONE_W2_Fall','ZONE_W2_Foam')):
        e=o.evaluated_get(dg); m=e.to_mesh(); a=np.empty(len(m.vertices)*3,'f'); m.vertices.foreach_get('co',a); a=a.reshape(-1,3); M=np.array(o.matrix_world); a=a@M[:3,:3].T+M[:3,3]; V.append(a); print('CTX old',o.name,len(a),[m_.name for m_ in o.data.materials if m_],a.min(0).round(2),a.max(0).round(2),flush=True); e.to_mesh_clear()
np.concatenate(V).astype('f').tofile(O+'old_verts.bin')
